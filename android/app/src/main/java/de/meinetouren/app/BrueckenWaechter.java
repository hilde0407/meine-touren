package de.meinetouren.app;

import java.util.Locale;
import java.util.Map;

/**
 * 3.113.1 (Sicherheitsbericht 2026-12, MT-06, Härtung): Die JavaScript-Brücken (MTApp, MTCast) gehören nur eigenen Seiten.
 * Reines Java ohne Android-Klassen, geprüft mit tests/android/BrueckenWaechterCheck.java.
 *  - {@link #beurteile}: ist die oberste Seite eine eigene (Server der App, setup.html, error.html), eine fremde oder neutral (about:blank)?
 *  - Zustand je WebView: {@link #gestartet}/{@link #fertig} entscheiden beim Seitenwechsel, ob die Brücken entfernt, wieder angebracht
 *    und die Seite einmal neu geladen werden müssen; {@link #fremd} sperrt in der Zwischenzeit jede Brückenmethode.
 *  - {@link #fremdesDokument}: Dokument-Anfrage eines Unterframes (iframe) an einen fremden Ursprung wird nicht geladen.
 *  - {@link #externOk}/{@link #openUrlOk}: nur diese Schemata dürfen an andere Apps gehen (nie file:, content:, intent: …).
 */
final class BrueckenWaechter {
    /** Die einzigen Assets, die mit Brücke laufen (Einrichtung und Fehlerseite). */
    private static final String[] ASSETS = {"file:///android_asset/setup.html", "file:///android_asset/error.html"};

    enum Seite { EIGEN, FREMD, NEUTRAL }

    enum Aktion { KEINE, ENTFERNEN, ANBRINGEN }

    private volatile boolean bruecke = true;
    private boolean nachladen;

    /** Eigene Seite des Servers (Schema, Host, Port, Pfadgrenze; http→https beim selben Host) oder eine der zwei Asset-Seiten? */
    static Seite beurteile(String url, String base) {
        if (url == null || url.isEmpty() || url.equals("about:blank")) return Seite.NEUTRAL;
        if (assetSeite(url)) return Seite.EIGEN;
        if (base != null && base.length() > 0 && (UrlScope.inScope(url, base) || UrlScope.httpsUmstellung(url, base))) return Seite.EIGEN;
        return Seite.FREMD;
    }

    /** setup.html oder error.html aus den Assets (mit beliebiger Abfrage/Fragment, aber genau dieser Pfad). */
    static boolean assetSeite(String url) {
        if (url == null) return false;
        int e = url.length();
        int q = url.indexOf('?'), h = url.indexOf('#');
        if (q >= 0) e = Math.min(e, q);
        if (h >= 0) e = Math.min(e, h);
        String pfad = url.substring(0, e);
        for (String a : ASSETS) if (a.equals(pfad)) return true;
        return false;
    }

    /** Eine oberste Seite beginnt zu laden. ENTFERNEN: Brücken abnehmen; ANBRINGEN: wieder anbringen (danach in fertig() einmal neu laden). */
    Aktion gestartet(String url, String base) {
        Seite s = beurteile(url, base);
        if (s == Seite.FREMD && bruecke) { bruecke = false; return Aktion.ENTFERNEN; }
        if (s == Seite.EIGEN && !bruecke) { bruecke = true; nachladen = true; return Aktion.ANBRINGEN; }
        return Aktion.KEINE;
    }

    /** Eine oberste Seite ist fertig geladen: true = einmal neu laden (die Brücken waren beim Laden nicht angebracht). */
    boolean fertig(String url, String base) {
        if (nachladen && beurteile(url, base) == Seite.EIGEN) { nachladen = false; return true; }
        return false;
    }

    /** Läuft gerade eine fremde oberste Seite? Dann liefert jede Brückenmethode nichts und tut nichts. */
    boolean fremd() { return !bruecke; }

    /**
     * Dokument-Anfrage eines Unterframes (nicht der obersten Seite) an einen fremden http(s)-Ursprung: nicht laden.
     * Ein iframe schickt „Accept: text/html …“, Bilder, Skripte, Kacheln und Abrufe nicht; im Zweifel (kein Accept) wird geladen.
     */
    static boolean fremdesDokument(boolean hauptframe, Map<String, String> kopf, String url, String base) {
        if (hauptframe || url == null || kopf == null) return false;
        String accept = null;
        for (Map.Entry<String, String> e : kopf.entrySet()) if (e.getKey() != null && e.getKey().equalsIgnoreCase("Accept")) accept = e.getValue();
        if (accept == null || !accept.toLowerCase(Locale.ROOT).contains("text/html")) return false;
        String l = url.toLowerCase(Locale.ROOT);
        if (!l.startsWith("http://") && !l.startsWith("https://")) return false;
        return beurteile(url, base) == Seite.FREMD;
    }

    private static String schema(String u) {
        if (u == null) return "";
        int i = u.indexOf(':');
        if (i <= 0) return "";
        String s = u.substring(0, i);
        if (!s.matches("[A-Za-z][A-Za-z0-9+.\\-]*")) return "";
        return s.toLowerCase(Locale.ROOT);
    }

    private static boolean sauber(String u) {
        if (u == null || u.length() == 0 || u.length() > 4096) return false;
        for (int i = 0; i < u.length(); i++) if (u.charAt(i) <= 0x20 || u.charAt(i) == 0x7f) return false;
        return true;
    }

    private static boolean webAdresse(String u) {
        return u.matches("(?i)https?://[^/\\s\\\\?#@]+.*") || u.matches("(?i)https?://[^/\\s\\\\?#@]*@[^/\\s\\\\?#@]+.*");
    }

    /** Links der Seite an andere Apps: nur Web-Adressen, mailto, tel, geo, sms. */
    static boolean externOk(String u) {
        if (!sauber(u)) return false;
        String s = schema(u);
        if (s.equals("http") || s.equals("https")) return webAdresse(u);
        return s.equals("mailto") || s.equals("tel") || s.equals("geo") || s.equals("sms");
    }

    /** MTApp.openUrl: wie externOk, dazu ntfy:// (Push-Dienst). */
    static boolean openUrlOk(String u) {
        if (!sauber(u)) return false;
        return externOk(u) || schema(u).equals("ntfy");
    }
}
