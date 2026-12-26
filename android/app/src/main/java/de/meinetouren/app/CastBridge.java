package de.meinetouren.app;

import android.app.Activity;
import android.content.Context;
import android.os.Handler;
import android.os.Looper;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;

import androidx.appcompat.view.ContextThemeWrapper;
import androidx.mediarouter.app.MediaRouteChooserDialog;
import androidx.mediarouter.media.MediaRouteSelector;
import androidx.mediarouter.media.MediaRouter;

import com.google.android.gms.cast.CastDevice;
import com.google.android.gms.cast.CastMediaControlIntent;
import com.google.android.gms.cast.MediaInfo;
import com.google.android.gms.cast.MediaLoadRequestData;
import com.google.android.gms.cast.MediaMetadata;
import com.google.android.gms.cast.MediaStatus;
import com.google.android.gms.cast.framework.CastContext;
import com.google.android.gms.cast.framework.CastSession;
import com.google.android.gms.cast.framework.SessionManager;
import com.google.android.gms.cast.framework.SessionManagerListener;
import com.google.android.gms.cast.framework.media.RemoteMediaClient;
import com.google.android.gms.common.ConnectionResult;
import com.google.android.gms.common.GoogleApiAvailability;

import java.util.List;
import java.util.function.Supplier;

/**
 * 3.81.0 „Auf Fernseher streamen“: Brücke zwischen der Diashow-Seite und Google Cast (window.MTCast in der WebView).
 * Die Seite bestimmt den Takt (Weiter, Zurück, Pause, Tempo); diese Klasse schickt je Foto die vom Server signierte Adresse an den Chromecast,
 * der das Bild selbst lädt, und meldet Zustand und Fehler als Ereignis „mtcast“ (detail: {zustand, geraet, fehler}) an die Seite.
 *
 * Methoden für die Seite (alle ohne Ausnahme, geben nie null zurück):
 *   verfuegbar()          3.128.0: immer true (DLNA geht auch ohne Google Play Services; Cast nur mit)
 *   status()              aktueller Zustand als JSON (siehe CastRegeln.status)
 *   start()               öffnet die Geräteauswahl (verbunden: meldet nur den Zustand)
 *   basis(basis, quelle)  3.82.1: Heimnetz-Adresse des Servers für den Fernseher setzen (quelle "einstellung" = vom Benutzer eingestellt, sonst automatisch); "ok" | "adresse:<Grund>";
 *                         "" setzt zurück (dann gilt die Server-Adresse der App wie bis 3.82.0). Der Fernseher bekommt nur /cast/<Nr>.jpg?…-Adressen unter dieser Basis.
 *   senden(url, titel)    zeigt das Foto auf dem Fernseher: "ok" | "nicht-verbunden" | "nicht-verfuegbar" | "ungueltig" | "adresse:<localhost|vpn|linklokal|ungueltig|nicht-privat>"
 *   3.82.5: Geräteauswahl strenger: ohne „Telefon“ (eingebaute Route) und ohne Einträge ohne Geräteangaben; Rückfall auf die alte Regel, wenn sonst nichts übrig bliebe.
 *   3.82.4: Nur Geräte mit Bildschirm (CAPABILITY_VIDEO_OUT): Lautsprecher/Audio-Gruppen fehlen in der Geräteauswahl (onFilterRoutes); wird doch eines verbunden,
 *                         endet die Sitzung sofort mit Fehler "kein-bildschirm".
 *   stop()                beendet die Sitzung (der Fernseher schließt den Empfänger)
 * Hinweis: Alles hier läuft nur auf einem Gerät mit Google Play Services und einem Chromecast im selben WLAN; es ist ohne Gerät nicht prüfbar.
 */
public class CastBridge {
    /** 3.113.1: gesetzt von MainActivity – true, solange eine fremde oberste Seite läuft (dann tut keine Brückenmethode etwas). */
    volatile java.util.function.BooleanSupplier sperre;
    private boolean gesperrt() { java.util.function.BooleanSupplier s = sperre; return s != null && s.getAsBoolean(); }

    private final Activity act;
    private final WebView web;
    private final Supplier<String> server;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private CastContext cast;
    private SessionManager sm;
    private volatile boolean ok;
    private volatile boolean connected;
    private volatile String zustand = "aus";
    private volatile String geraet = "";
    /** 3.128.0: DLNA-Gerät, wenn der Fernseher per DLNA/UPnP verbunden ist (statt Google Cast). */
    private volatile DlnaRegeln.Geraet dlna;
    private final Relais relais = new Relais();      // 3.129.0: DLNA-Fotos laufen über dieses Gerät
    private final java.util.concurrent.ExecutorService dlnaPool = java.util.concurrent.Executors.newSingleThreadExecutor();
    private final java.util.concurrent.atomic.AtomicReference<String[]> dlnaOffen = new java.util.concurrent.atomic.AtomicReference<>();
    private volatile String basis = "";                  // 3.82.1: vom Server gelieferte Heimnetz-Adresse für den Fernseher ("" = nicht gesetzt: dann gilt die Server-Adresse der App)
    private volatile boolean basisAusdruecklich;         // vom Benutzer in der Verwaltung eingestellt (nicht automatisch ermittelt)

    CastBridge(Activity act, WebView web, Supplier<String> server) {
        this.act = act;
        this.web = web;
        this.server = server;
    }

    /** Auf dem Hauptfaden aufrufen (onCreate). Fehlt Google Play oder scheitert Cast, bleibt verfuegbar() false und die Seite zeigt keinen Knopf. */
    @SuppressWarnings("deprecation")
    void init() {
        try {
            if (GoogleApiAvailability.getInstance().isGooglePlayServicesAvailable(act) != ConnectionResult.SUCCESS) {
                AppLog.log("Cast: Google Play Services fehlen");
                return;
            }
            cast = CastContext.getSharedInstance(act);
            sm = cast.getSessionManager();
            sm.addSessionManagerListener(listener, CastSession.class);
            CastSession s = sm.getCurrentCastSession();
            if (s != null && s.isConnected()) verbunden(s);
            ok = true;
        } catch (Throwable t) {
            ok = false;
            AppLog.log("Cast nicht verfügbar: " + t.getClass().getSimpleName());
        }
    }

    /** Beim Schließen der App: Sitzung beenden (der Fernseher kehrt zum Startbild zurück). */
    void ende() {
        dlnaBeenden();
        try {
            if (sm != null) {
                sm.removeSessionManagerListener(listener, CastSession.class);
                sm.endCurrentSession(true);
            }
        } catch (Throwable t) { /* beim Beenden egal */ }
    }

    private final SessionManagerListener<CastSession> listener = new SessionManagerListener<CastSession>() {
        @Override public void onSessionStarting(CastSession s) { melde("verbinde", "", ""); }
        @Override public void onSessionStarted(CastSession s, String id) { verbunden(s); }
        @Override public void onSessionStartFailed(CastSession s, int error) { connected = false; melde("fehler", "", "verbinden"); }
        @Override public void onSessionEnding(CastSession s) { }
        @Override public void onSessionEnded(CastSession s, int error) { ohneVerbindung(s); melde("aus", "", ""); }
        @Override public void onSessionResuming(CastSession s, String id) { melde("verbinde", "", ""); }
        @Override public void onSessionResumed(CastSession s, boolean wasSuspended) { verbunden(s); }
        @Override public void onSessionResumeFailed(CastSession s, int error) { connected = false; melde("aus", "", ""); }
        @Override public void onSessionSuspended(CastSession s, int reason) { }
    };

    /** Der Empfänger meldet Ladefehler (Bild nicht erreichbar) über den Medienstatus: Leerlauf mit Grund „Fehler“. 3.82.2: mit Code/Detail (Seite und App-Diagnose). */
    private volatile String letzterFehler = "";
    private final RemoteMediaClient.Callback medien = new RemoteMediaClient.Callback() {
        @Override
        public void onStatusUpdated() {
            try {
                CastSession s = sm == null ? null : sm.getCurrentCastSession();
                RemoteMediaClient rc = s == null ? null : s.getRemoteMediaClient();
                MediaStatus ms = rc == null ? null : rc.getMediaStatus();
                if (ms != null && ms.getPlayerState() == MediaStatus.PLAYER_STATE_IDLE && ms.getIdleReason() == MediaStatus.IDLE_REASON_ERROR) {
                    String d = detail(0, null, ms.getCustomData(), ms.getIdleReason());
                    if (!d.equals(letzterFehler)) { letzterFehler = d; AppLog.log("Cast: Empfänger meldet Fehler (" + d + ")"); }
                    melde("verbunden", geraet, "laden", d);
                }
            } catch (Throwable t) { /* nur Hinweis */ }
        }
    };

    /** 3.82.2: Fehlerursache als kurzer harmloser Text: Status-Code, Meldung, detailedErrorCode/reason aus den Zusatzdaten des Empfängers (soweit vorhanden), Leerlauf-Grund. */
    private static String detail(int code, String text, org.json.JSONObject extra, int idle) {
        int ec = 0;
        String er = "";
        try {
            if (extra != null) {
                ec = extra.optInt("detailedErrorCode", 0);
                er = extra.optString("reason", extra.optString("type", ""));
            }
        } catch (Throwable t) { /* Zusatzdaten sind nur Hinweis */ }
        return CastRegeln.ladeDetail(code, text, ec, er, idle);
    }

    /** 3.82.4: Hat dieses Cast-Gerät keinen Bildschirm? Nur bei sicherer Angabe „nein“ (Gerät bekannt, ohne VIDEO_OUT). */
    private static boolean ohneBildschirm(CastDevice d) {
        try {
            return d != null && !CastRegeln.zeigeGeraet(true, d.hasCapability(CastDevice.CAPABILITY_VIDEO_OUT));
        } catch (Throwable t) {
            return false;
        }
    }

    /** Zweite Sicherung (3.82.4): trotz Filter mit einem Gerät ohne Bildschirm verbunden → Sitzung beenden und der Seite „kein-bildschirm“ melden. */
    private boolean keinBildschirm(CastSession s) {
        CastDevice d = null;
        try { d = s.getCastDevice(); } catch (Throwable t) { /* unbekannt = behalten */ }
        if (!ohneBildschirm(d)) return false;
        String n = "";
        try { if (d.getFriendlyName() != null) n = d.getFriendlyName(); } catch (Throwable t) { /* nur Anzeige */ }
        AppLog.log("Cast: Gerät ohne Bildschirm (" + DeviceInfo.clean(n, 60) + "), Sitzung beendet");
        ohneVerbindung(s);
        try { sm.endCurrentSession(true); } catch (Throwable t) { /* schon beendet */ }
        melde("fehler", "", "kein-bildschirm");
        return true;
    }

    private void verbunden(CastSession s) {
        if (keinBildschirm(s)) return;
        dlna = null;
        connected = true;
        String n = "";
        try { if (s.getCastDevice() != null && s.getCastDevice().getFriendlyName() != null) n = s.getCastDevice().getFriendlyName(); } catch (Throwable t) { /* Name ist nur Anzeige */ }
        geraet = n;
        try {
            RemoteMediaClient rc = s.getRemoteMediaClient();
            if (rc != null) { rc.unregisterCallback(medien); rc.registerCallback(medien); }
        } catch (Throwable t) { /* ohne Fehlermeldung vom Empfänger weiter möglich */ }
        AppLog.log("Cast: verbunden mit " + n);
        melde("verbunden", n, "");
    }

    private void ohneVerbindung(CastSession s) {
        if (dlna == null) relais.stop();                // 3.130.0: nichts mehr ausliefern
        connected = false;
        geraet = "";
        try {
            RemoteMediaClient rc = s == null ? null : s.getRemoteMediaClient();
            if (rc != null) rc.unregisterCallback(medien);
        } catch (Throwable t) { /* egal */ }
    }

    /** Zustand merken und der Seite als Ereignis melden (immer auf dem Hauptfaden). */
    private void melde(String z, String g, String fehler) { melde(z, g, fehler, ""); }

    private void melde(String z, String g, String fehler, String detail) {
        if (!"fehler".equals(z) && fehler.isEmpty()) zustand = z;
        final String json = CastRegeln.status(z, g, fehler, detail);
        act.runOnUiThread(() -> web.evaluateJavascript("window.dispatchEvent(new CustomEvent('mtcast',{detail:" + json + "}))", null));
    }

    /** 3.130.0: Die Fotos laufen über dieses Gerät (für die passende Meldung auf der Seite). */
    @JavascriptInterface public boolean weitergabe() { if (gesperrt()) return false; return true; }

    @JavascriptInterface public boolean verfuegbar() { if (gesperrt()) return false; return true; }      // 3.128.0: DLNA geht auch ohne Google Play Services

    @JavascriptInterface public String status() { if (gesperrt()) return ""; return CastRegeln.status(zustand, geraet, ""); }

    @JavascriptInterface
    public void start() {
        if (gesperrt()) return;
        act.runOnUiThread(() -> {
            try {
                if (dlna != null && connected) { melde("verbunden", geraet, ""); return; }
                if (ok) {
                    CastSession s = sm.getCurrentCastSession();
                    if (s != null && s.isConnected()) { verbunden(s); return; }
                }
                fernseherWaehlen();
            } catch (Throwable t) {
                AppLog.log("Cast: Geräteauswahl " + CastRegeln.fehlerText(t));
                melde("fehler", "", "nicht-verfuegbar", CastRegeln.klassenname(t));
            }
        });
    }

    /** Google-Cast-Geräteauswahl (wie bisher; bei Fehlern mit dem reinen AppCompat-Theme noch einmal). */
    private void castAuswahl() {
        try {
            try {
                auswahl(R.style.MTCastTheme);
            } catch (Throwable t1) {
                // Eigenes Theme unbrauchbar (z. B. Ressourcenfehler): mit dem reinen AppCompat-Theme noch einmal versuchen
                AppLog.log("Cast: Geräteauswahl (MTCastTheme) " + CastRegeln.fehlerText(t1));
                auswahl(androidx.appcompat.R.style.Theme_AppCompat_Light_NoActionBar);
            }
        } catch (Throwable t) {
            AppLog.log("Cast: Geräteauswahl " + CastRegeln.fehlerText(t));
            melde("fehler", "", "nicht-verfuegbar", CastRegeln.klassenname(t));
        }
    }

    /** Heimnetz-Adresse (IPv4) des Handys für die Suche: WLAN vor Kabel, nur private Adressen; null = kein Heimnetz. */
    private static String heimnetzAdresse() {
        try {
            String best = null, bestName = "";
            for (java.util.Enumeration<java.net.NetworkInterface> e = java.net.NetworkInterface.getNetworkInterfaces(); e.hasMoreElements(); ) {
                java.net.NetworkInterface n = e.nextElement();
                if (!n.isUp() || n.isLoopback()) continue;
                String name = n.getName() == null ? "" : n.getName();
                if (!(name.startsWith("wlan") || name.startsWith("eth") || name.startsWith("en"))) continue;      // keine Mobilfunk-, VPN-, Hotspot-Schnittstellen
                for (java.util.Enumeration<java.net.InetAddress> ad = n.getInetAddresses(); ad.hasMoreElements(); ) {
                    java.net.InetAddress a = ad.nextElement();
                    if (a instanceof java.net.Inet4Address && CastRegeln.istPrivat(a.getHostAddress()) && (best == null || (name.startsWith("wlan") && !bestName.startsWith("wlan")))) { best = a.getHostAddress(); bestName = name; }
                }
            }
            return best;
        } catch (Throwable t) {
            return null;
        }
    }

    /** Bildschirm spiegeln (Miracast/Smart View bzw. Googles Übertragen): öffnet die Android-Seite dafür; der Fernseher zeigt dann alles, was auf dem Gerät zu sehen ist. */
    private void spiegeln() {
        String hinweis = "Fernseher wählen und zur App zurückkehren.";
        try {
            act.startActivity(new android.content.Intent("android.settings.CAST_SETTINGS"));
        } catch (Throwable t) {
            AppLog.log("Spiegeln: " + CastRegeln.klassenname(t));
            hinweis = "Bitte oben in den Schnelleinstellungen „Smart View“ oder „Bildschirm übertragen“ antippen.";
        }
        android.widget.Toast.makeText(act, hinweis, android.widget.Toast.LENGTH_LONG).show();
    }

    /**
     * 3.128.0 Auswahl des Fernsehers: eine Liste mit „Google Cast (Chromecast) …“ (nur mit Google Play Services) und den im WLAN gefundenen DLNA-Geräten.
     * Die Suche läuft, solange die Liste offen ist (höchstens 8 s); gefundene Geräte erscheinen sofort.
     */
    private void fernseherWaehlen() {
        final java.util.List<DlnaRegeln.Geraet> liste = new java.util.ArrayList<>();
        final android.widget.ArrayAdapter<String> ad = new android.widget.ArrayAdapter<>(act, android.R.layout.simple_list_item_1, new java.util.ArrayList<String>());
        final int castZeilen = ok ? 1 : 0;
        if (ok) ad.add("Google Cast (Chromecast) …");
        final java.util.concurrent.atomic.AtomicBoolean abbruch = new java.util.concurrent.atomic.AtomicBoolean(false);
        final boolean[] gewaehlt = {false};
        final android.app.AlertDialog d = new android.app.AlertDialog.Builder(act)
                .setTitle("Fernseher suchen …")
                .setAdapter(ad, (dlg, which) -> {
                    gewaehlt[0] = true;
                    abbruch.set(true);
                    if (which < castZeilen) { castAuswahl(); return; }
                    int i = which - castZeilen;
                    if (i >= 0 && i < liste.size()) dlnaVerbinden(liste.get(i));
                })
                .setNeutralButton("Bildschirm spiegeln …", (dlg, which) -> {
                    gewaehlt[0] = true;
                    abbruch.set(true);
                    melde("aus", "", "");
                    spiegeln();
                })
                .setNegativeButton("Abbrechen", null)
                .create();
        d.setOnDismissListener(x -> {
            abbruch.set(true);
            if (!gewaehlt[0]) melde("aus", "", "");
        });
        d.show();
        final String ip = heimnetzAdresse();
        if (ip == null) { d.setTitle(ok ? "Kein WLAN – nur Google Cast" : "Kein WLAN"); return; }
        Thread t = new Thread(() -> {
            android.net.wifi.WifiManager.MulticastLock lock = null;
            try {
                try {
                    android.net.wifi.WifiManager wm = (android.net.wifi.WifiManager) act.getApplicationContext().getSystemService(Context.WIFI_SERVICE);
                    if (wm != null) { lock = wm.createMulticastLock("meinetouren-dlna"); lock.setReferenceCounted(false); lock.acquire(); }
                } catch (Throwable e) { AppLog.log("DLNA: Multicast-Sperre " + CastRegeln.klassenname(e)); }
                Dlna.suchen(ip, 8000, g -> act.runOnUiThread(() -> {
                    for (DlnaRegeln.Geraet b : liste) if (b.steuerUrl.equals(g.steuerUrl)) return;
                    liste.add(g);
                    ad.add(g.name + "  (DLNA)");
                }), abbruch);
            } catch (Throwable e) {
                AppLog.log("DLNA: Suche " + CastRegeln.fehlerText(e));
            } finally {
                try { if (lock != null && lock.isHeld()) lock.release(); } catch (Throwable e) { /* egal */ }
                act.runOnUiThread(() -> { if (d.isShowing()) d.setTitle(liste.isEmpty() ? (ok ? "Kein DLNA-Gerät gefunden" : "Kein Gerät gefunden") : "Fernseher wählen"); });
            }
        }, "dlna-suche");
        t.setDaemon(true);
        t.start();
    }

    private void dlnaVerbinden(DlnaRegeln.Geraet g) {
        dlna = g;      // start() kehrt bei laufender Cast-Sitzung vorher zurück: hier gibt es keine, die beendet werden müsste
        connected = true;
        geraet = g.name;
        AppLog.log("DLNA: verbunden mit " + g.name);
        melde("verbunden", g.name, "");
    }

    /** DLNA-Verbindung lösen: Wiedergabe am Fernseher beenden (so gut es geht) und nichts mehr senden. */
    private void dlnaBeenden() {
        final DlnaRegeln.Geraet g = dlna;
        dlna = null;
        dlnaOffen.set(null);
        relais.stop();
        if (g == null) return;
        dlnaPool.execute(() -> {
            try { Dlna.aufrufen(g, "Stop", DlnaRegeln.stopArgs()); } catch (Throwable t) { /* der Fernseher zeigt das Foto dann weiter; kein Fehler */ }
        });
    }

    /** Zeigt das nächste Foto am Fernseher. Staut sich etwas, zählt nur das neueste. */
    private void dlnaLaden(String url, String titel) {
        dlnaOffen.set(new String[]{url, titel});
        dlnaPool.execute(() -> {
            final String[] a = dlnaOffen.getAndSet(null);
            final DlnaRegeln.Geraet g = dlna;
            if (a == null || g == null) return;
            String stelle = "dlna-holen";
            try {
                final String ip = heimnetzAdresse();
                byte[] jpg = Relais.holen(Relais.quelle(a[0], server.get()));
                if (dlna != g) return;                    // inzwischen beendet
                stelle = "dlna-wlan";
                if (ip == null) throw new java.io.IOException("kein WLAN");
                final String foto = relais.bereitstellen(ip, jpg);
                stelle = "dlna";
                try {
                    Dlna.aufrufen(g, "SetAVTransportURI", DlnaRegeln.setUriArgs(foto, a[1]));
                } catch (java.io.IOException e1) {
                    // Manche Fernseher wollen vor einer neuen Adresse ein Stopp (Fehler 701/716): einmal so noch einmal
                    try { Dlna.aufrufen(g, "Stop", DlnaRegeln.stopArgs()); } catch (java.io.IOException e2) { /* egal */ }
                    Dlna.aufrufen(g, "SetAVTransportURI", DlnaRegeln.setUriArgs(foto, a[1]));
                }
                try {
                    Dlna.aufrufen(g, "Play", DlnaRegeln.playArgs());
                } catch (java.io.IOException ep) {
                    // Das Foto ist gesetzt; viele Fernseher spielen von selbst und melden bei Play einen Fehler (z. B. 701/714): kein Grund zur Meldung
                    AppLog.log("DLNA: Play nicht angenommen (" + CastRegeln.fehlerText(ep) + "), Foto ist gesetzt");
                }
            } catch (Throwable t) {
                AppLog.log("DLNA: Laden nicht möglich (" + stelle + " " + CastRegeln.klassenname(t) + ") " + CastRegeln.urlOhneAbfrage(a[0]));
                String m = String.valueOf(t.getMessage());
                melde("verbunden", geraet, "laden", m.matches("(upnp:|HTTP)[A-Za-z0-9]{1,8}") ? stelle + ":" + m.replace("upnp:", "") : stelle);
            }
        });
    }

    /**
     * Geräteauswahl öffnen. Der Dialog ist ein AppCompatDialog und verlangt ein Theme.AppCompat im Kontext; die Activity selbst hat ein Material-Theme
     * (android:Theme.Material…) und würde „You need to use a Theme.AppCompat theme“ werfen. Darum wird sie mit einem AppCompat-Theme umhüllt (nur für den Dialog).
     */
    private void auswahl(int themeRes) {
        final Context ctx = new ContextThemeWrapper(act, themeRes);
        MediaRouteChooserDialog d = new NurBildschirme(ctx);
        MediaRouteSelector sel = cast.getMergedSelector();
        if (sel == null) sel = new MediaRouteSelector.Builder().addControlCategory(CastMediaControlIntent.categoryForCast(CastMediaControlIntent.DEFAULT_MEDIA_RECEIVER_APPLICATION_ID)).build();
        d.setRouteSelector(sel);
        // Auswahl abgebrochen (kein Gerät gewählt): nach kurzer Zeit zurück auf „aus“, sonst bliebe der Knopf auf „suche“
        d.setOnDismissListener(x -> ui.postDelayed(() -> {
            com.google.android.gms.cast.framework.Session cur = sm.getCurrentSession();
            if (cur == null || !(cur.isConnected() || cur.isConnecting() || cur.isResuming())) melde("aus", "", "");
        }, 1500));
        d.show();
    }

    /**
     * 3.82.4 Geräteauswahl nur mit Bildschirm: MediaRouteChooserDialog ruft beim Aufbauen der Liste onFilterRoutes(List) auf (öffentlich, überschreibbar);
     * 3.82.5: Es bleiben nur echte Cast-Geräte mit Bildschirm (CastRegeln.zeigeRoute): die eingebaute Route (RouteInfo.isDefault(), das Telefon selbst), Routen ohne Geräteangaben (CastDevice.getFromBundle(route.getExtras()) = null) und Geräte ohne CAPABILITY_VIDEO_OUT werden entfernt.
     * Sicherheitsnetz: bliebe die Liste dadurch leer, gilt die alte Regel (unbekannte zeigen), nur isDefault() bleibt verborgen (CastRegeln.zeigeListe).
     * super.onFilterRoutes behält die Standardfilter (Geräte-Lautsprecher/Bluetooth, nicht passende Routen). Nicht auf dem Gerät und nicht mit dem SDK gebaut: greift der Filter nicht, bleibt die Prüfung nach dem Verbinden.
     */
    private static final class NurBildschirme extends MediaRouteChooserDialog {
        NurBildschirme(Context c) { super(c); }

        public void onFilterRoutes(List<MediaRouter.RouteInfo> routes) {
            super.onFilterRoutes(routes);
            try {
                int n = routes.size();
                boolean[] standard = new boolean[n], bekannt = new boolean[n], schirm = new boolean[n];
                for (int i = 0; i < n; i++) {
                    MediaRouter.RouteInfo ri = routes.get(i);
                    try { standard[i] = ri.isDefault(); } catch (Throwable t) { /* unbekannt = keine eingebaute Route */ }
                    try {
                        CastDevice cd = CastDevice.getFromBundle(ri.getExtras());
                        if (cd != null) { bekannt[i] = true; schirm[i] = cd.hasCapability(CastDevice.CAPABILITY_VIDEO_OUT); }
                    } catch (Throwable t) { /* ohne Geräteangaben */ }
                }
                boolean[] zeige = CastRegeln.zeigeListe(standard, bekannt, schirm);
                for (int i = n - 1; i >= 0; i--) if (!zeige[i]) routes.remove(i);
            } catch (Throwable t) { /* Filter ist nur Komfort: lieber alle zeigen */ }
        }
    }

    @JavascriptInterface
    public String basis(String b, String quelle) {
        if (gesperrt()) return "";
        try {
            String n = b == null ? "" : b.trim();
            if (n.isEmpty()) { basis = ""; basisAusdruecklich = false; return "ok"; }
            boolean aus = "einstellung".equals(quelle);
            String g = CastRegeln.basisGrund(n, aus);
            if (!g.isEmpty()) { basis = ""; basisAusdruecklich = false; return "adresse:" + g; }
            basis = CastRegeln.basisNormal(n);
            basisAusdruecklich = aus;
            return "ok";
        } catch (Throwable t) {
            return "adresse:ungueltig";
        }
    }

    @JavascriptInterface
    public String senden(String url, String titel) {
        if (gesperrt()) return "";
        try {
            if (!ok && dlna == null) return "nicht-verfuegbar";
            // 3.130.0: Das Gerät holt das Foto selbst (DLNA wie Google Cast); der Fernseher braucht den Server nicht zu erreichen
            if (Relais.quelle(url, server.get()) == null) return "ungueltig";
            if (!connected) return "nicht-verbunden";
            final String t = titel == null ? "" : titel;
            if (dlna != null) dlnaLaden(url, t);
            else castLaden(url, t);
            return "ok";
        } catch (Throwable t) {
            return "nicht-verfuegbar";
        }
    }

    /** Holt das Foto vom Server und gibt dem Chromecast die Adresse auf diesem Gerät. Staut sich etwas, zählt nur das neueste. */
    private void castLaden(String url, String titel) {
        dlnaOffen.set(new String[]{url, titel});
        dlnaPool.execute(() -> {
            final String[] a = dlnaOffen.getAndSet(null);
            if (a == null || !connected) return;
            String stelle = "holen";
            try {
                final String ip = heimnetzAdresse();
                byte[] jpg = Relais.holen(Relais.quelle(a[0], server.get()));
                if (!connected || dlna != null) return;
                stelle = "wlan";
                if (ip == null) throw new java.io.IOException("kein WLAN");
                final String foto = relais.bereitstellen(ip, jpg);
                act.runOnUiThread(() -> laden(foto, a[1]));
            } catch (Throwable t) {
                AppLog.log("Cast: Foto nicht bereit (" + stelle + " " + CastRegeln.klassenname(t) + ") " + CastRegeln.urlOhneAbfrage(a[0]));
                melde("verbunden", geraet, "laden", stelle);
            }
        });
    }

    private void laden(String url, String titel) {
        try {
            CastSession s = sm.getCurrentCastSession();
            RemoteMediaClient rc = s == null ? null : s.getRemoteMediaClient();
            if (rc == null || !s.isConnected()) return;
            MediaMetadata md = new MediaMetadata(MediaMetadata.MEDIA_TYPE_PHOTO);
            String t = DeviceInfo.clean(titel, 120);
            if (!t.isEmpty()) md.putString(MediaMetadata.KEY_TITLE, t);
            MediaInfo mi = new MediaInfo.Builder(url).setStreamType(MediaInfo.STREAM_TYPE_NONE).setContentType("image/jpeg").setMetadata(md).build();
            MediaLoadRequestData rq = new MediaLoadRequestData.Builder().setMediaInfo(mi).setAutoplay(true).build();
            AppLog.log("Cast: Laden " + CastRegeln.urlOhneAbfrage(url));          // ohne Abfrage: die Signatur gehört nicht ins Protokoll
            rc.load(rq).setResultCallback(r -> {
                int c = r.getStatus().getStatusCode();
                // 2002 = abgebrochen, 2103 = durch das nächste Foto ersetzt (schnelles Weiterschalten): kein Fehler
                if (!r.getStatus().isSuccess() && c != 2002 && c != 2103) {
                    String txt = null;
                    try { txt = com.google.android.gms.cast.CastStatusCodes.getStatusCodeString(c); } catch (Throwable x) { /* nur Name */ }
                    String d;
                    try {
                        int idle = 0;
                        MediaStatus ms = rc.getMediaStatus();
                        if (ms != null) idle = ms.getIdleReason();
                        d = detail(c, txt, r.getCustomData(), idle);
                    } catch (Throwable x) { d = CastRegeln.ladeDetail(c, txt, 0, "", 0); }
                    letzterFehler = d;
                    AppLog.log("Cast: Laden fehlgeschlagen (" + d + ") " + CastRegeln.urlOhneAbfrage(url));
                    melde("verbunden", geraet, "laden", d);
                }
            });
        } catch (Throwable t) {
            AppLog.log("Cast: Laden " + CastRegeln.fehlerText(t));
            melde("verbunden", geraet, "laden", CastRegeln.klassenname(t));
        }
    }

    @JavascriptInterface
    public void stop() {
        if (gesperrt()) return;
        act.runOnUiThread(() -> {
            dlnaBeenden();
            try {
                if (sm != null) sm.endCurrentSession(true);
            } catch (Throwable t) { /* schon beendet */ }
            connected = false;
            geraet = "";
            melde("aus", "", "");
        });
    }
}
