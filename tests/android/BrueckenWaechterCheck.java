package de.meinetouren.app;

import java.util.HashMap;
import java.util.Map;

/** Prüft BrueckenWaechter (3.113.1): eigene/fremde Seiten, Zustandswechsel, Unterframes, erlaubte Schemata. Aufruf: java -cp <out> de.meinetouren.app.BrueckenWaechterCheck */
public class BrueckenWaechterCheck {
    static void check(boolean ok, String what) {
        if (!ok) throw new AssertionError(what);
    }

    static Map<String, String> acc(String a) {
        Map<String, String> m = new HashMap<>();
        if (a != null) m.put("accept", a);
        return m;
    }

    public static void main(String[] x) {
        String b = "https://touren.example.com";
        BrueckenWaechter.Seite E = BrueckenWaechter.Seite.EIGEN, F = BrueckenWaechter.Seite.FREMD, N = BrueckenWaechter.Seite.NEUTRAL;
        check(BrueckenWaechter.beurteile("https://touren.example.com/#/tour/1", b) == E, "Server");
        check(BrueckenWaechter.beurteile("file:///android_asset/setup.html", b) == E && BrueckenWaechter.beurteile("file:///android_asset/error.html?u=https%3A%2F%2Fx", "") == E, "Assets");
        check(BrueckenWaechter.beurteile("file:///android_asset/../x.html", b) == F && BrueckenWaechter.beurteile("file:///android_asset/other.html", b) == F
                && BrueckenWaechter.beurteile("file:///android_asset/setup.html/../../x", b) == F && BrueckenWaechter.beurteile("file:///data/data/x/setup.html", b) == F, "andere Dateien fremd");
        check(BrueckenWaechter.beurteile("https://touren.example.com.evil.net/", b) == F && BrueckenWaechter.beurteile("https://touren.example.com@evil.net/", b) == F, "Fremdhost");
        check(BrueckenWaechter.beurteile("https://evil.net/", "") == F && BrueckenWaechter.beurteile("https://touren.example.com/", "") == F, "ohne Server nie eigen");
        check(BrueckenWaechter.beurteile("about:blank", b) == N && BrueckenWaechter.beurteile(null, b) == N && BrueckenWaechter.beurteile("", b) == N, "neutral");
        check(BrueckenWaechter.beurteile("javascript:alert(1)", b) == F && BrueckenWaechter.beurteile("data:text/html,x", b) == F && BrueckenWaechter.beurteile("blob:https://touren.example.com/x", b) == F, "Schemata fremd");
        check(BrueckenWaechter.beurteile("https://h.example.com/x", "http://h.example.com") == E, "http->https beim selben Host");

        // Zustand: eigene Seite, fremde Seite, zurück
        BrueckenWaechter w = new BrueckenWaechter();
        check(!w.fremd(), "Anfang offen");
        check(w.gestartet("https://touren.example.com/", b) == BrueckenWaechter.Aktion.KEINE && !w.fremd(), "eigene Seite ändert nichts");
        check(!w.fertig("https://touren.example.com/", b), "kein Neuladen ohne Wechsel");
        check(w.gestartet("about:blank", b) == BrueckenWaechter.Aktion.KEINE && !w.fremd(), "about:blank ändert nichts");
        check(w.gestartet("https://evil.net/", b) == BrueckenWaechter.Aktion.ENTFERNEN && w.fremd(), "fremd: abnehmen und sperren");
        check(w.gestartet("https://evil.net/2", b) == BrueckenWaechter.Aktion.KEINE && w.fremd(), "nur einmal abnehmen");
        check(w.gestartet("about:blank", b) == BrueckenWaechter.Aktion.KEINE && w.fremd(), "neutral hebt die Sperre nicht auf");
        check(!w.fertig("https://evil.net/2", b), "kein Neuladen auf fremder Seite");
        check(w.gestartet("https://touren.example.com/", b) == BrueckenWaechter.Aktion.ANBRINGEN && !w.fremd(), "zurück: anbringen, offen");
        check(!w.fertig("https://evil.net/", b), "Neuladen nur für eigene Seite");
        check(w.fertig("https://touren.example.com/", b) && !w.fertig("https://touren.example.com/", b), "genau einmal neu laden");

        // Unterframes
        String H = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8";
        check(BrueckenWaechter.fremdesDokument(false, acc(H), "https://evil.net/x", b), "fremder iframe");
        check(!BrueckenWaechter.fremdesDokument(true, acc(H), "https://evil.net/x", b), "oberste Seite regelt shouldOverrideUrlLoading");
        check(!BrueckenWaechter.fremdesDokument(false, acc(H), "https://touren.example.com/x", b), "eigener Unterframe");
        check(!BrueckenWaechter.fremdesDokument(false, acc("image/avif,image/webp,*/*;q=0.8"), "https://tile.openstreetmap.org/1/1/1.png", b), "Kachel/Bild");
        check(!BrueckenWaechter.fremdesDokument(false, acc("*/*"), "https://tile.openstreetmap.org/1.png", b) && !BrueckenWaechter.fremdesDokument(false, acc(null), "https://evil.net/", b) && !BrueckenWaechter.fremdesDokument(false, null, "https://evil.net/", b), "ohne text/html nie");
        Map<String, String> g = new HashMap<>();
        g.put("Accept", H);
        check(BrueckenWaechter.fremdesDokument(false, g, "http://evil.net/", b), "Accept groß geschrieben");
        check(!BrueckenWaechter.fremdesDokument(false, acc(H), "data:text/html,x", b) && !BrueckenWaechter.fremdesDokument(false, acc(H), "blob:https://touren.example.com/x", b), "nur http(s)");

        // Links an andere Apps
        for (String u : new String[]{"https://example.com/a", "http://example.com", "HTTPS://example.com:8443/x?y#z", "mailto:a@b.de", "tel:+49123", "geo:48.1,11.6", "sms:+49123", "https://u:p@example.com/"})
            check(BrueckenWaechter.externOk(u), "erlaubt " + u);
        for (String u : new String[]{null, "", "file:///data/data/x/databases/a", "content://x/y", "intent://x#Intent;scheme=a;end", "android-app://x", "javascript:alert(1)", "data:text/html,x", "market://details?id=x", "ntfy://h/t", "https://", "https:///x", "http://\\evil", "https://a b.de/", "https://x.de/\n", "x", "://x"})
            check(!BrueckenWaechter.externOk(u), "abgelehnt " + u);
        check(BrueckenWaechter.openUrlOk("ntfy://ntfy.sh/abc?secure=false") && BrueckenWaechter.openUrlOk("https://ntfy.sh/app") && !BrueckenWaechter.openUrlOk("file:///x") && !BrueckenWaechter.openUrlOk("intent://x") && !BrueckenWaechter.openUrlOk(null), "openUrl");
        System.out.println("OK BrueckenWaechterCheck");
    }
}
