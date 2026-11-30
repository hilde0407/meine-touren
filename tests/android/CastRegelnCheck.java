package de.meinetouren.app;

/** Prüft die Regeln für „Auf Fernseher streamen“ (reines Java). Aufruf: java -cp <out> de.meinetouren.app.CastRegelnCheck */
public class CastRegelnCheck {
    static void check(boolean ok, String what) {
        if (!ok) throw new AssertionError(what);
    }

    public static void main(String[] a) {
        for (String u : new String[]{"http://192.168.1.20:8080/cast/1.jpg?u=&z=1920", "https://touren.example.org", "http://meinserver.local:8080", "http://nas", "http://10.0.0.5", "http://172.16.3.4", "https://100.63.1.1", "https://100.128.0.1"})
            check(CastRegeln.grund(u).isEmpty(), "erreichbar: " + u);
        check(CastRegeln.grund("http://localhost:8080").equals("localhost") && CastRegeln.grund("http://127.0.0.1:8080").equals("localhost") && CastRegeln.grund("http://127.9.9.9").equals("localhost"), "localhost");
        check(CastRegeln.grund("http://[::1]:8080").equals("localhost") && CastRegeln.grund("http://0.0.0.0").equals("localhost") && CastRegeln.grund("http://LOCALHOST").equals("localhost"), "localhost 2");
        check(CastRegeln.grund("http://100.64.0.1:8080").equals("vpn") && CastRegeln.grund("http://100.100.5.5").equals("vpn") && CastRegeln.grund("http://100.127.255.255").equals("vpn"), "Tailscale-Bereich");
        check(CastRegeln.grund("https://rechner.tail1234.ts.net").equals("vpn"), "ts.net");
        check(CastRegeln.grund("http://169.254.3.4").equals("linklokal"), "link-lokal");
        for (String u : new String[]{null, "", "ftp://192.168.1.2", "192.168.1.2", "http://", "javascript:alert(1)", "http://a b"})
            check(CastRegeln.grund(u).equals("ungueltig"), "ungültig: " + u);
        check(CastRegeln.host("HTTP://Host.Example:80/x").equals("host.example"), "Rechnername klein");

        String s = "http://192.168.1.20:8080";
        check(CastRegeln.eigeneFotoAdresse(s + "/cast/12.jpg?u=max&z=1920&e=1&s=ab", s) && CastRegeln.eigeneFotoAdresse(s + "/cast/12.jpg", s + "/"), "eigene Adresse");
        check(!CastRegeln.eigeneFotoAdresse("http://evil.example/cast/1.jpg", s) && !CastRegeln.eigeneFotoAdresse(s + ".evil.example/cast/1.jpg", s), "fremder Server");
        check(!CastRegeln.eigeneFotoAdresse(s + "/api/tours", s) && !CastRegeln.eigeneFotoAdresse(s + "/pic/1", s) && !CastRegeln.eigeneFotoAdresse(null, s) && !CastRegeln.eigeneFotoAdresse(s + "/cast/1.jpg", ""), "nur /cast/");
        check(!CastRegeln.eigeneFotoAdresse(s + "/cast/1.jpg x", s) && !CastRegeln.eigeneFotoAdresse(s + "/cast/1.jpg\n", s), "Leerzeichen/Zeilenumbruch");

        check(CastRegeln.status("verbunden", "Wohnzimmer", "").equals("{\"zustand\":\"verbunden\",\"geraet\":\"Wohnzimmer\",\"fehler\":\"\",\"detail\":\"\"}"), CastRegeln.status("verbunden", "Wohnzimmer", ""));
        check(CastRegeln.status("fehler", "TV \"1\"", "laden").equals("{\"zustand\":\"fehler\",\"geraet\":\"TV \\\"1\\\"\",\"fehler\":\"laden\",\"detail\":\"\"}"), CastRegeln.status("fehler", "TV \"1\"", "laden"));
        check(CastRegeln.status(null, null, null).equals("{\"zustand\":\"\",\"geraet\":\"\",\"fehler\":\"\",\"detail\":\"\"}"), "null");
        check(CastRegeln.status("fehler", "", "nicht-verfuegbar", "IllegalStateException").equals("{\"zustand\":\"fehler\",\"geraet\":\"\",\"fehler\":\"nicht-verfuegbar\",\"detail\":\"IllegalStateException\"}"), "detail");
        check(CastRegeln.klassenname(new IllegalStateException("x")).equals("IllegalStateException") && CastRegeln.klassenname(null).isEmpty(), "Klassenname");
        check(CastRegeln.fehlerText(new IllegalStateException("You need\nTheme")).equals("IllegalStateException: You need Theme") && CastRegeln.fehlerText(new RuntimeException()).equals("RuntimeException"), "Fehlertext");
        check(CastRegeln.fehlerText(new RuntimeException("a".repeat(300))).length() == "RuntimeException: ".length() + 120, "Fehlertext gekürzt");
        System.out.println("OK CastRegeln");
    }
}
