package de.meinetouren.app;

import android.Manifest;
import android.app.Activity;
import android.app.DownloadManager;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.Settings;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.CookieManager;
import android.webkit.GeolocationPermissions;
import android.webkit.JavascriptInterface;
import android.webkit.URLUtil;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayList;
import java.util.UUID;

/** Hülle um die Meine-Touren-Weboberfläche: WebView, GPS-Aufzeichnung, Teilen-Ziel, PDF-Downloads. */
public class MainActivity extends Activity {
    private static final int REQ_PERM = 11, REQ_FILE = 12, REQ_PHOTO = 13;
    private WebView web;
    private Raender raender;
    private Bridge bridge;
    private final BrueckenWaechter waechter = new BrueckenWaechter();      // 3.113.1: Brücken nur für eigene Seiten (Härtung zu MT-06)
    private CastBridge cast;
    private SharedPreferences prefs;
    private ValueCallback<Uri[]> fileCb;
    private GeolocationPermissions.Callback geoCb;
    private String geoOrigin;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        prefs = getSharedPreferences("app", MODE_PRIVATE);
        AppLog.init(this);
        Navi.initLang(this);
        AppLog.log("App gestartet, Server: " + prefs.getString("server", "-"));
        web = new WebView(this);
        raender = new Raender(this, web);      // 3.116.0: Rand-zu-Rand ab Android 15 (targetSdk 35/36): Leisten als Rand um die Seite, Optik wie vorher
        setContentView(raender.wurzel(), new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setGeolocationEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(false);                                   // 3.113.1: file:///android_asset/ (setup.html, error.html) bleibt davon unberührt
        s.setAllowFileAccessFromFileURLs(false);
        s.setAllowUniversalAccessFromFileURLs(false);
        s.setSupportMultipleWindows(false);
        s.setJavaScriptCanOpenWindowsAutomatically(false);
        s.setUserAgentString(s.getUserAgentString() + " MeineTourenApp/" + appVersion());
        CookieManager.getInstance().setAcceptCookie(true);
        CookieManager.getInstance().setAcceptThirdPartyCookies(web, false);
        bridge = new Bridge();
        web.addJavascriptInterface(bridge, "MTApp");
        cast = new CastBridge(this, web, this::server);      // 3.81.0: „Auf Fernseher streamen“ (Chromecast) – window.MTCast; ohne Google Play bleibt verfuegbar() false
        cast.init();
        web.addJavascriptInterface(cast, "MTCast");
        cast.sperre = waechter::fremd;                          // 3.113.1: Brücke nur für eigene Seiten
        web.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                try {
                    if (BrueckenWaechter.fremdesDokument(r.isForMainFrame(), r.getRequestHeaders(), r.getUrl().toString(), server())) {      // 3.113.1: kein fremder Unterframe
                        AppLog.log("Fremder Unterframe nicht geladen");
                        return new WebResourceResponse("text/plain", "UTF-8", 403, "Forbidden", new java.util.HashMap<String, String>(), new java.io.ByteArrayInputStream(new byte[0]));
                    }
                    if (OfflineCache.wanted(server(), r)) return OfflineCache.serve(MainActivity.this, r);
                } catch (Throwable t) { AppLog.log("Offline-Speicher: " + t.getClass().getSimpleName()); }
                return null;
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                String u = r.getUrl().toString();
                String base = server();
                if (base.length() > 0 && UrlScope.inScope(u, base)) return false;      // 3.112.1 (MT-06): Schema, Host und Port, nicht nur der Anfang der Adresse
                if (BrueckenWaechter.assetSeite(u)) return false;                       // 3.113.1: nur setup.html und error.html aus den Assets
                if (base.length() > 0 && UrlScope.httpsUmstellung(u, base)) {                       // Weiterleitung http -> https beim selben Host: in der App bleiben
                    if (r.isForMainFrame()) {
                        prefs.edit().putString("server", u.replaceAll("^(https://[^/]+).*$", "$1")).apply();
                        AppLog.log("Server auf HTTPS umgestellt: " + server());
                    }
                    return false;
                }
                if (!r.isForMainFrame()) return true;                                   // 3.113.1: ein Unterframe startet keine andere App
                if (!BrueckenWaechter.externOk(u)) { AppLog.log("Link abgelehnt (Schema)"); return true; }
                try { startActivity(new Intent(Intent.ACTION_VIEW, r.getUrl())); } catch (Exception e) { /* keine App */ }
                return true;
            }

            /* 3.113.1: Wächter – bei einer fremden obersten Seite die Brücken abnehmen, bei Rückkehr wieder anbringen (und einmal neu laden) */
            @Override
            public void onPageStarted(WebView v, String url, android.graphics.Bitmap icon) {
                BrueckenWaechter.Aktion a = waechter.gestartet(url, server());
                if (a == BrueckenWaechter.Aktion.ENTFERNEN) {
                    v.removeJavascriptInterface("MTApp");
                    v.removeJavascriptInterface("MTCast");
                    AppLog.log("Fremde Seite: Brücken abgenommen");
                } else if (a == BrueckenWaechter.Aktion.ANBRINGEN) {
                    v.addJavascriptInterface(bridge, "MTApp");
                    v.addJavascriptInterface(cast, "MTCast");
                    AppLog.log("Eigene Seite: Brücken wieder angebracht");
                }
            }

            @Override
            public void onPageFinished(WebView v, String url) {
                if (waechter.fertig(url, server())) v.reload();
                zurueckRegeln();
                String sv = server();
                if (url != null && !sv.isEmpty() && url.startsWith(sv)) raender.farbeAusSeite(v);      // Leistenfarbe = Kopfzeile der eigenen Seite
            }

            @Override
            public void doUpdateVisitedHistory(WebView v, String url, boolean isReload) {      // 3.116.0: Verlauf geändert (auch Seitenwechsel innerhalb der App) – Zurück-Rückruf nachführen
                zurueckRegeln();
            }

            @Override
            public void onReceivedError(WebView v, WebResourceRequest r, WebResourceError e) {
                if (r.isForMainFrame()) AppLog.log("Ladefehler: " + e.getDescription());
                if (r.isForMainFrame()) v.loadUrl("file:///android_asset/error.html?u=" + Uri.encode(server()));
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onGeolocationPermissionsShowPrompt(String origin, GeolocationPermissions.Callback cb) {
                if (hasLoc()) { cb.invoke(origin, true, false); return; }
                geoCb = cb;
                geoOrigin = origin;
                requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION}, REQ_PERM);
            }

            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
                if (fileCb != null) fileCb.onReceiveValue(null);
                fileCb = cb;
                try {
                    startActivityForResult(p.createIntent(), REQ_FILE);
                } catch (Exception e) {
                    fileCb = null;
                    return false;
                }
                return true;
            }

            /* Vollbild aus der Seite (Diashow, Video): WebView zeigt es nur, wenn die Hülle die Ansicht selbst einblendet */
            @Override
            public void onShowCustomView(View v, CustomViewCallback cb) {
                if (customView != null) { cb.onCustomViewHidden(); return; }
                customView = v; customCb = cb;
                ((ViewGroup) getWindow().getDecorView()).addView(v, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
                web.setVisibility(View.GONE);
                immersive(true);
                zurueckRegeln();
            }

            @Override
            public void onHideCustomView() {
                if (customView == null) return;
                ((ViewGroup) getWindow().getDecorView()).removeView(customView);
                customView = null;
                web.setVisibility(View.VISIBLE);
                immersive(false);
                if (customCb != null) customCb.onCustomViewHidden();
                customCb = null;
                zurueckRegeln();
            }
        });
        web.setDownloadListener((url, ua, cd, mime, len) -> {
            try {
                DownloadManager.Request r = new DownloadManager.Request(Uri.parse(url));
                r.addRequestHeader("Cookie", CookieManager.getInstance().getCookie(url));
                r.addRequestHeader("User-Agent", ua);
                String fn = URLUtil.guessFileName(url, cd, mime);
                r.setTitle(fn);
                r.setMimeType(mime);
                r.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
                r.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, fn);
                ((DownloadManager) getSystemService(DOWNLOAD_SERVICE)).enqueue(r);
                Toast.makeText(this, getString(R.string.download, fn), Toast.LENGTH_SHORT).show();
            } catch (Exception e) {
                Toast.makeText(this, getString(R.string.download_failed), Toast.LENGTH_LONG).show();
            }
        });
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED)
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, REQ_PERM + 1);
        if (b != null) web.restoreState(b);
        else start(getIntent());
    }

    /** Ohne Schema: Adressen im Heimnetz (IP, .local, localhost) mit http, alles andere (z. B. Tailscale/Funnel) mit https. */
    static String normalizeServer(String u) {
        u = u == null ? "" : u.trim();
        while (u.endsWith("/")) u = u.substring(0, u.length() - 1);
        if (u.length() == 0 || u.startsWith("http://") || u.startsWith("https://")) return u;
        String h = u.split("[/:]")[0];
        boolean local = h.matches("\\d{1,3}(\\.\\d{1,3}){3}") || h.endsWith(".local") || h.equals("localhost") || !h.contains(".");
        return (local ? "http://" : "https://") + u;
    }

    @Override
    public void onConfigurationChanged(android.content.res.Configuration nc) {
        super.onConfigurationChanged(nc);
        web.evaluateJavascript("window.dispatchEvent(new Event('mtsystem'))", null);      // 3.134.0: die Seite liest den Modus neu (systemDunkel)
        web.postDelayed(() -> raender.farbeAusSeite(web), 400);      // Hell/Dunkel gewechselt: Leistenfarbe der Kopfzeile nachführen
    }

    private String server() {
        return prefs.getString("server", "");
    }

    private boolean hasLoc() {
        return checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED;
    }

    /** Versionsname der installierten App (android/app/build.gradle leitet ihn aus app/config.py ab); leer, falls er sich nicht lesen lässt. */
    private String appVersion() {
        try {
            String v = getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
            return v == null ? "" : v;
        } catch (Exception e) {
            return "";
        }
    }

    /** Zufällige Kennung dieser Installation: einmalig erzeugt und in den App-Einstellungen gemerkt. Keine Hardware-Kennung (Android-ID, IMEI, Seriennummer). */
    private synchronized String installId() {
        String id = prefs.getString("install_id", "");
        if (!DeviceInfo.validId(id)) {
            id = UUID.randomUUID().toString();
            prefs.edit().putString("install_id", id).apply();
        }
        return id;
    }

    private void start(Intent in) {
        String act = in == null ? null : in.getAction();
        if (server().length() == 0) {
            web.loadUrl("file:///android_asset/setup.html");
            return;
        }
        if (Intent.ACTION_SEND.equals(act) || Intent.ACTION_SEND_MULTIPLE.equals(act)) {
            share(in);
            return;
        }
        String cur = web.getUrl();
        if (cur == null || !UrlScope.inScope(cur, server())) web.loadUrl(server() + "/");
    }

    @Override
    protected void onNewIntent(Intent in) {
        super.onNewIntent(in);
        setIntent(in);
        start(in);
    }

    @Override
    protected void onSaveInstanceState(Bundle o) {
        super.onSaveInstanceState(o);
        web.saveState(o);
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.onResume();
        web.evaluateJavascript("window.dispatchEvent(new Event('mtresume'))", null);
        zurueckRegeln();
    }

    @Override
    protected void onDestroy() {
        if (cast != null) cast.ende();      // 3.81.0: App schließt – Cast-Sitzung beenden, der Fernseher kehrt zum Startbild zurück
        super.onDestroy();
    }

    private View customView;
    private WebChromeClient.CustomViewCallback customCb;

    /** Status- und Navigationsleiste für das Vollbild aus-/einblenden (neue und klassische Steuerung). */
    @SuppressWarnings("deprecation")
    private void immersive(boolean on) {
        try {
            android.view.Window w = getWindow();
            if (Build.VERSION.SDK_INT >= 28) {
                w.getAttributes().layoutInDisplayCutoutMode = on
                        ? android.view.WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES
                        : android.view.WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_DEFAULT;
                w.setAttributes(w.getAttributes());
            }
            if (Build.VERSION.SDK_INT >= 30) {
                w.setDecorFitsSystemWindows(!on);
                android.view.WindowInsetsController c = w.getInsetsController();
                if (c != null) {
                    if (on) {
                        c.setSystemBarsBehavior(android.view.WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
                        c.hide(android.view.WindowInsets.Type.systemBars());
                    } else c.show(android.view.WindowInsets.Type.systemBars());
                }
            }
            int fl = View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                    | View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION;
            w.getDecorView().setSystemUiVisibility(on ? fl : 0);
        } catch (Exception e) { /* Vollbild ist nur Komfort */ }
    }

    /** Bis Android 12 (und ohne Rückruf) die Zurück-Taste; ab Android 13 ruft der Rückruf unten diese Methode auf. */
    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (customView != null) { web.getWebChromeClient().onHideCustomView(); return; }
        if (web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }

    /* 3.116.0: Zurück-Rückruf (Vorhersage-Zurück). Ab targetSdk 36 ruft Android onBackPressed() nicht mehr auf. Der Rückruf ist nur eingetragen,
       solange die App selbst zurückgehen muss (Vollbild-Ansicht oder Seitenverlauf); sonst gilt die Systemgeste mit Vorschau (Zurück zum Startbildschirm). */
    private android.window.OnBackInvokedCallback zurueckRueckruf;
    private boolean zurueckAktiv;

    private void zurueckRegeln() {
        if (Build.VERSION.SDK_INT < 33 || web == null) return;
        try {
            boolean noetig = RandRegeln.rueckrufNoetig(customView != null, web.canGoBack());
            if (noetig == zurueckAktiv) return;
            android.window.OnBackInvokedDispatcher d = getOnBackInvokedDispatcher();
            if (noetig) {
                if (zurueckRueckruf == null) zurueckRueckruf = () -> onBackPressed();
                d.registerOnBackInvokedCallback(android.window.OnBackInvokedDispatcher.PRIORITY_DEFAULT, zurueckRueckruf);
            } else if (zurueckRueckruf != null) {
                d.unregisterOnBackInvokedCallback(zurueckRueckruf);
            }
            zurueckAktiv = noetig;
        } catch (Exception e) { AppLog.log("Zurück-Rückruf: " + e); }
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        if (req == REQ_PHOTO) {
            final String pf = prefs.getString("pend_file", "");
            final double la = Double.longBitsToDouble(prefs.getLong("pend_lat", Double.doubleToLongBits(Double.NaN)));
            final double lo = Double.longBitsToDouble(prefs.getLong("pend_lon", Double.doubleToLongBits(Double.NaN)));
            final long ts = prefs.getLong("pend_ts", System.currentTimeMillis());
            prefs.edit().remove("pend_file").apply();
            final java.io.File f = new java.io.File(RecPhotos.dir(this), pf);
            if (res == RESULT_OK && !pf.isEmpty() && f.length() > 0) {
                prefs.edit().putInt("photos_taken", prefs.getInt("photos_taken", 0) + 1).apply();
                new Thread(() -> {
                    RecPhotos.finish(getApplicationContext(), f, la, lo, ts);
                    runOnUiThread(() -> web.evaluateJavascript("window.dispatchEvent(new Event('mtphoto'))", null));
                }).start();
            } else if (!pf.isEmpty()) {
                f.delete();
            }
            return;
        }
        if (req == REQ_FILE && fileCb != null) {
            Uri[] r = null;
            if (res == RESULT_OK && data != null) {
                if (data.getClipData() != null) {
                    r = new Uri[data.getClipData().getItemCount()];
                    for (int i = 0; i < r.length; i++) r[i] = data.getClipData().getItemAt(i).getUri();
                } else if (data.getData() != null) r = new Uri[]{data.getData()};
            }
            fileCb.onReceiveValue(r);
            fileCb = null;
        }
    }

    @Override
    public void onRequestPermissionsResult(int req, String[] perms, int[] res) {
        boolean ok = res.length > 0 && res[0] == PackageManager.PERMISSION_GRANTED;
        if (geoCb != null) {
            geoCb.invoke(geoOrigin, hasLoc(), false);
            geoCb = null;
        }
        web.evaluateJavascript("window.dispatchEvent(new CustomEvent('mtperm',{detail:" + (hasLoc() ? "true" : "false") + "}))", null);
    }

    /* ---------- Teilen: Dateien an /api/share-target schicken ---------- */
    private void share(Intent in) {
        final ArrayList<Uri> uris = new ArrayList<>();
        if (Intent.ACTION_SEND.equals(in.getAction())) {
            Uri u = in.getParcelableExtra(Intent.EXTRA_STREAM);
            if (u != null) uris.add(u);
        } else {
            ArrayList<Uri> l = in.getParcelableArrayListExtra(Intent.EXTRA_STREAM);
            if (l != null) uris.addAll(l);
        }
        for (java.util.Iterator<Uri> it = uris.iterator(); it.hasNext(); ) {       // 3.112.1 (MT-13): nur content:-Adressen; file:-Adressen anderer Apps würden eigene Dateien der App an den Server senden
            Uri x = it.next();
            if (x == null || !"content".equals(x.getScheme())) it.remove();
        }
        if (uris.isEmpty()) {
            web.loadUrl(server() + "/");
            return;
        }
        Toast.makeText(this, R.string.sending, Toast.LENGTH_SHORT).show();
        new Thread(() -> {
            String target = null;
            try {
                target = upload(uris);
            } catch (Exception e) {
                // fällt unten auf Fehlermeldung zurück
            }
            final String go = target;
            runOnUiThread(() -> {
                if (go == null) {
                    Toast.makeText(this, getString(R.string.send_failed), Toast.LENGTH_LONG).show();
                    web.loadUrl(server() + "/");
                } else if (UrlScope.inScope(go, server()) || UrlScope.httpsUmstellung(go, server())) web.loadUrl(go);      // 3.113.1: Ziel aus der Serverantwort nur im eigenen Ursprung
                else web.loadUrl(server() + "/");
            });
        }).start();
    }

    private String upload(ArrayList<Uri> uris) throws Exception {
        String boundary = "----mt" + UUID.randomUUID().toString().replace("-", "");
        URL url = new URL(server() + "/api/share-target");
        HttpURLConnection c = (HttpURLConnection) url.openConnection();
        c.setInstanceFollowRedirects(false);
        c.setDoOutput(true);
        c.setConnectTimeout(15000);
        c.setReadTimeout(300000);
        c.setChunkedStreamingMode(64 * 1024);
        c.setRequestMethod("POST");
        c.setRequestProperty("Content-Type", "multipart/form-data; boundary=" + boundary);
        String ck = CookieManager.getInstance().getCookie(server());
        if (ck != null) c.setRequestProperty("Cookie", ck);
        OutputStream o = c.getOutputStream();
        byte[] buf = new byte[64 * 1024];
        for (Uri u : uris) {
            String name = "datei";
            try (android.database.Cursor cur = getContentResolver().query(u, new String[]{android.provider.OpenableColumns.DISPLAY_NAME}, null, null, null)) {
                if (cur != null && cur.moveToFirst()) name = cur.getString(0);
            } catch (Exception e) { /* Name aus Pfad */ }
            if (name == null || name.isEmpty()) name = "datei";
            String type = getContentResolver().getType(u);
            if (!name.contains(".") && type != null) {
                if (type.contains("gpx")) name += ".gpx";
                else if (type.startsWith("image/")) name += ".jpg";
            }
            String head = "--" + boundary + "\r\nContent-Disposition: form-data; name=\"files\"; filename=\"" + name.replace("\"", "_") + "\"\r\nContent-Type: application/octet-stream\r\n\r\n";
            o.write(head.getBytes("UTF-8"));
            try (InputStream in = getContentResolver().openInputStream(u)) {
                int n;
                while (in != null && (n = in.read(buf)) > 0) o.write(buf, 0, n);
            }
            o.write("\r\n".getBytes("UTF-8"));
        }
        o.write(("--" + boundary + "--\r\n").getBytes("UTF-8"));
        o.close();
        int code = c.getResponseCode();
        String loc = c.getHeaderField("Location");
        c.disconnect();
        if (code >= 300 && code < 400 && loc != null) return loc.startsWith("http") ? loc : server() + (loc.startsWith("/") ? "" : "/") + loc;
        if (code >= 200 && code < 300) return server() + "/";
        return null;
    }

    /* ---------- Brücke zur Weboberfläche ---------- */
    public class Bridge {
        /** Ab 3.134.0: Ist das Handy dunkel eingestellt? (Die Activity läuft beim Wechsel weiter, die Webansicht merkt ihn dann nicht.) */
        @JavascriptInterface public boolean systemDunkel() { if (waechter.fremd()) return false; return (getResources().getConfiguration().uiMode & android.content.res.Configuration.UI_MODE_NIGHT_MASK) == android.content.res.Configuration.UI_MODE_NIGHT_YES; }
        /** Ab 3.134.0: Die Seite hat zwischen hell und dunkel gewechselt: Leistenfarbe nachführen. */
        @JavascriptInterface public void themaGeaendert() { if (waechter.fremd()) return; runOnUiThread(() -> web.postDelayed(() -> raender.farbeAusSeite(web), 100)); }
        @JavascriptInterface public String version() { if (waechter.fremd()) return ""; return appVersion(); }
        /** Ab 3.49.0: Geräteangaben für „Meine Geräte“ (zufällige Installationskennung, Hersteller, Modell, Android- und App-Version) als JSON. */
        @JavascriptInterface public String deviceInfo() { if (waechter.fremd()) return ""; return DeviceInfo.json(installId(), Build.MANUFACTURER, Build.MODEL, Build.VERSION.RELEASE, appVersion()); }
        @JavascriptInterface public String serverUrl() { if (waechter.fremd()) return ""; return server(); }

        @JavascriptInterface
        public void setServer(String u) {
            if (waechter.fremd()) return;
            final String v = normalizeServer(u);
            prefs.edit().putString("server", v).apply();
            runOnUiThread(() -> web.loadUrl(v.length() == 0 ? "file:///android_asset/setup.html" : v + "/"));
        }

        @JavascriptInterface
        public void changeServer() {
            if (waechter.fremd()) return;
            prefs.edit().remove("server").apply();
            runOnUiThread(() -> web.loadUrl("file:///android_asset/setup.html"));
        }

        @JavascriptInterface public void startRecording(String sport, String name) { if (waechter.fremd()) return; prefs.edit().putInt("photos_taken", 0).apply(); Recorder.get(MainActivity.this).start(sport, name); }
        @JavascriptInterface public boolean addWaypoint(String note) { if (waechter.fremd()) return false; return Recorder.get(MainActivity.this).addWaypoint(note); }
        @JavascriptInterface public String waypoints() { if (waechter.fremd()) return ""; return Recorder.get(MainActivity.this).store().waypointsJson(); }
        @JavascriptInterface public void pauseRecording() { if (waechter.fremd()) return; Recorder.get(MainActivity.this).pause(); }
        @JavascriptInterface public void resumeRecording() { if (waechter.fremd()) return; Recorder.get(MainActivity.this).resume(); }
        @JavascriptInterface public void stopRecording(String name) { if (waechter.fremd()) return; Recorder.get(MainActivity.this).stop(name); }
        @JavascriptInterface public String status() { if (waechter.fremd()) return ""; return Recorder.get(MainActivity.this).statusJson(); }
        @JavascriptInterface public String points(int max) { if (waechter.fremd()) return ""; return Recorder.get(MainActivity.this).store().pointsJson(max); }
        @JavascriptInterface public String takeFinished() { if (waechter.fremd()) return ""; return Recorder.get(MainActivity.this).finishedGpx(); }
        @JavascriptInterface
        public boolean takePhoto() {
            if (waechter.fremd()) return false;
            Recorder r = Recorder.get(MainActivity.this);
            String st = r.state();
            if (!"recording".equals(st) && !"paused".equals(st)) return false;
            final java.io.File f = RecPhotos.newFile(MainActivity.this);
            try { f.createNewFile(); } catch (Exception e) { return false; }
            prefs.edit().putString("pend_file", f.getName())
                    .putLong("pend_lat", Double.doubleToLongBits(r.store().lastLat()))
                    .putLong("pend_lon", Double.doubleToLongBits(r.store().lastLon()))
                    .putLong("pend_ts", System.currentTimeMillis()).apply();
            runOnUiThread(() -> {
                try {
                    Uri u = PhotoProvider.uriFor(f);
                    Intent i = new Intent(android.provider.MediaStore.ACTION_IMAGE_CAPTURE);
                    i.putExtra(android.provider.MediaStore.EXTRA_OUTPUT, u);
                    i.setClipData(android.content.ClipData.newRawUri("", u));
                    i.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_READ_URI_PERMISSION);
                    startActivityForResult(i, REQ_PHOTO);
                } catch (Exception e) {
                    prefs.edit().remove("pend_file").apply();
                    f.delete();
                    Toast.makeText(MainActivity.this, getString(R.string.no_camera), Toast.LENGTH_LONG).show();
                }
            });
            return true;
        }
        @JavascriptInterface public String photoMode() { if (waechter.fremd()) return ""; return RecPhotos.mode(MainActivity.this); }
        @JavascriptInterface public void setPhotoMode(String m) { if (waechter.fremd()) return; prefs.edit().putString("photo_mode", "end".equals(m) ? "end" : "now").apply(); }
        @JavascriptInterface public void setRoute(String pts, String name) { if (waechter.fremd()) return; Navi.setRoute(MainActivity.this, pts, name); }
        @JavascriptInterface public String routePoints() { if (waechter.fremd()) return ""; return Navi.points(MainActivity.this); }
        @JavascriptInterface public void clearRoute() { if (waechter.fremd()) return; Navi.clear(MainActivity.this); }
        @JavascriptInterface public String routeInfo() { if (waechter.fremd()) return ""; return Navi.info(MainActivity.this); }
        @JavascriptInterface public boolean offlineServed() { if (waechter.fremd()) return false; return OfflineCache.offline(); }
        @JavascriptInterface public String offlineStats() { if (waechter.fremd()) return ""; return OfflineCache.stats(MainActivity.this); }
        @JavascriptInterface public void clearOffline() { if (waechter.fremd()) return; OfflineCache.clear(MainActivity.this); }
        @JavascriptInterface public boolean weatherOn() { if (waechter.fremd()) return false; return WeatherWatch.enabled(MainActivity.this); }
        @JavascriptInterface public void setWeather(boolean on) { if (waechter.fremd()) return; WeatherWatch.setEnabled(MainActivity.this, on); }
        @JavascriptInterface public String weatherInfo() { if (waechter.fremd()) return ""; return WeatherWatch.info(); }
        @JavascriptInterface public String lang() { if (waechter.fremd()) return ""; return GuideText.lang; }
        @JavascriptInterface public void setLang(String l) { if (waechter.fremd()) return; Navi.setLang(MainActivity.this, l); }
        @JavascriptInterface public void setGuide(boolean on) { if (waechter.fremd()) return; Navi.setEnabled(MainActivity.this, on); }
        @JavascriptInterface public void guideTest() { if (waechter.fremd()) return; Navi.speak(MainActivity.this, GuideText.test()); }
        @JavascriptInterface public void uploadPhotos() { if (waechter.fremd()) return; RecPhotos.flushAsync(MainActivity.this); }
        @JavascriptInterface
        public String photoInfo() {
            if (waechter.fremd()) return "";
            try {
                return new org.json.JSONObject().put("taken", prefs.getInt("photos_taken", 0)).put("pending", RecPhotos.pending(MainActivity.this).length)
                        .put("busy", RecPhotos.busy()).put("error", RecPhotos.error()).toString();
            } catch (Exception e) { return "{}"; }
        }
        @JavascriptInterface public String backups() { if (waechter.fremd()) return ""; return Recorder.get(MainActivity.this).backupsJson(); }
        @JavascriptInterface public String backupGpx(String f) { if (waechter.fremd()) return ""; return Recorder.get(MainActivity.this).backupGpx(f); }
        @JavascriptInterface public void markUploaded() { if (waechter.fremd()) return; Recorder.get(MainActivity.this).discard(); }
        @JavascriptInterface public void discardRecording() { if (waechter.fremd()) return; Recorder.get(MainActivity.this).discard(); }
        @JavascriptInterface
        public String diagnose() {
            if (waechter.fremd()) return "";
            org.json.JSONObject o = new org.json.JSONObject();
            try {
                android.os.PowerManager pm = (android.os.PowerManager) getSystemService(POWER_SERVICE);
                android.location.LocationManager lm = (android.location.LocationManager) getSystemService(LOCATION_SERVICE);
                o.put("version", appVersion());
                o.put("android", Build.VERSION.RELEASE + " (API " + Build.VERSION.SDK_INT + ")");
                o.put("device", Build.MANUFACTURER + " " + Build.MODEL);
                o.put("server", server());
                o.put("loc_perm", hasLoc());
                o.put("notif_perm", Build.VERSION.SDK_INT < 33 || checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED);
                o.put("gps_on", lm != null && lm.isProviderEnabled(android.location.LocationManager.GPS_PROVIDER));
                o.put("battery_free", pm != null && pm.isIgnoringBatteryOptimizations(getPackageName()));
                o.put("status", new org.json.JSONObject(Recorder.get(MainActivity.this).statusJson()));
            } catch (Exception e) {
                // unvollständig ist besser als nichts
            }
            return o.toString();
        }

        @JavascriptInterface
        public void openUrl(String u) {
            if (waechter.fremd()) return;
            if (!BrueckenWaechter.openUrlOk(u)) { AppLog.log("openUrl abgelehnt (Schema)"); return; }      // 3.113.1: nie file:, content:, intent: …
            runOnUiThread(() -> {
                try { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(u)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); }
                catch (Exception e) { Toast.makeText(MainActivity.this, R.string.no_app, Toast.LENGTH_LONG).show(); }
            });
        }

        @JavascriptInterface public String logText() { if (waechter.fremd()) return ""; return AppLog.tail(30000); }
        @JavascriptInterface public void clearLog() { if (waechter.fremd()) return; AppLog.clear(); }
        @JavascriptInterface public void appLog(String m) { if (waechter.fremd()) return; AppLog.log("[Web] " + m); }

        @JavascriptInterface
        public void shareText(String text) {
            if (waechter.fremd()) return;
            runOnUiThread(() -> {
                Intent i = new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text).putExtra(Intent.EXTRA_SUBJECT, text.split("\n")[0].length() > 80 ? "Meine Touren" : text.split("\n")[0]);
                startActivity(Intent.createChooser(i, getString(R.string.send_with)));
            });
        }

        @JavascriptInterface public boolean hasPermission() { if (waechter.fremd()) return false; return hasLoc(); }

        @JavascriptInterface
        public void requestPermission() {
            if (waechter.fremd()) return;
            runOnUiThread(() -> requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION}, REQ_PERM));
        }

        @JavascriptInterface
        public void openBatterySettings() {
            if (waechter.fremd()) return;
            runOnUiThread(() -> {
                try { startActivity(new Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS)); }
                catch (Exception e) { startActivity(new Intent(Settings.ACTION_SETTINGS)); }
            });
        }
    }
}
