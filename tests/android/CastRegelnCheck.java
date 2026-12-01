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

        // 3.82.1 Heimnetz-Basis
        for (String h : new String[]{"192.168.178.230", "10.1.2.3", "172.16.0.1", "172.31.255.254", "tv-server.local"}) check(CastRegeln.istPrivat(h), "privat: " + h);
        for (String h : new String[]{"172.15.0.1", "172.32.0.1", "100.64.0.1", "8.8.8.8", "touren.example.org", "local", "x.localhost", "192.169.1.1", ""}) check(!CastRegeln.istPrivat(h), "nicht privat: " + h);
        check(CastRegeln.basisNormal("http://192.168.178.230:8080/").equals("http://192.168.178.230:8080") && CastRegeln.basisNormal(" http://nas.local ").equals("http://nas.local"), "Basis normalisiert");
        for (String b : new String[]{null, "", "192.168.1.2:8080", "ftp://192.168.1.2", "http://192.168.1.2/x", "http://u:p@192.168.1.2", "http://192.168.1.2?a=1", "http://192.168.1.2#x", "http://a b", "javascript:alert(1)", "http://192.168.1.2\\@evil.example"})
            check(CastRegeln.basisNormal(b).isEmpty(), "Basis ungültig: " + b);
        check(CastRegeln.basisGrund("http://192.168.178.230:8080", false).isEmpty() && CastRegeln.basisGrund("http://10.0.0.5", false).isEmpty() && CastRegeln.basisGrund("http://meinnas.local:8080", false).isEmpty(), "LAN-Basis ok");
        check(CastRegeln.basisGrund("https://touren.example.org", false).equals("nicht-privat") && CastRegeln.basisGrund("http://nas", false).equals("nicht-privat"), "automatisch: nur privat");
        check(CastRegeln.basisGrund("https://touren.example.org", true).isEmpty() && CastRegeln.basisGrund("http://nas:8080", true).isEmpty(), "eingestellt: auch anderer Name");
        for (boolean aus : new boolean[]{false, true}) {
            check(CastRegeln.basisGrund("http://meine-touren.tail8f0e25.ts.net", aus).equals("vpn") && CastRegeln.basisGrund("http://100.101.102.103:8080", aus).equals("vpn"), "Tailscale nie");
            check(CastRegeln.basisGrund("http://localhost:8080", aus).equals("localhost") && CastRegeln.basisGrund("http://127.0.0.1", aus).equals("localhost"), "localhost nie");
            check(CastRegeln.basisGrund("http://169.254.1.1", aus).equals("linklokal"), "link-lokal nie");
            check(CastRegeln.basisGrund("http://192.168.1.2/pfad", aus).equals("ungueltig") && CastRegeln.basisGrund("", aus).equals("ungueltig"), "Form");
        }
        String hb = "http://192.168.178.230:8080";
        check(CastRegeln.fotoAdresse(hb + "/cast/12.jpg?u=max&z=1920&e=1790000000&s=0123abcd", hb) && CastRegeln.fotoAdresse(hb + "/cast/12.jpg", hb + "/") && CastRegeln.fotoAdresse(hb + "/cast/7.jpg?u=&z=1920&e=1&s=ab", hb), "Foto-Adresse unter der Basis");
        for (String u : new String[]{"http://meine-touren.tail8f0e25.ts.net/cast/1.jpg?u=&z=1920", hb + "/api/photos", hb + "/cast/../api/x.jpg", hb + "/cast/1.png", hb + "/cast/x.jpg", hb + "/cast/1.jpg/../../x", hb + "/cast/1.jpg?a=1#f", hb + "/cast/1.jpg?u=<x>",
                hb + ".evil.example/cast/1.jpg", "http://192.168.178.2301/cast/1.jpg", hb + "/cast/1.jpg?x=" + "a".repeat(600), hb + "/cast/", hb + "/cast//1.jpg"})
            check(!CastRegeln.fotoAdresse(u, hb), "abgelehnt: " + u);
        check(!CastRegeln.fotoAdresse(hb + "/cast/1.jpg", "") && !CastRegeln.fotoAdresse(hb + "/cast/1.jpg", null) && !CastRegeln.fotoAdresse(null, hb), "ohne Basis nichts");

        // 3.82.2 Fehlerursache beim Laden
        check(CastRegeln.idleGrund(4).equals("ERROR") && CastRegeln.idleGrund(1).equals("FINISHED") && CastRegeln.idleGrund(0).isEmpty() && CastRegeln.idleGrund(9).equals("I9"), "Leerlauf-Grund");
        check(CastRegeln.harmlos("Load failed: <x> \"y\"\n", 40).equals("Load_failed:_x_y"), CastRegeln.harmlos("Load failed: <x> \"y\"\n", 40));
        check(CastRegeln.harmlos(null, 5).isEmpty() && CastRegeln.harmlos("abcdefgh", 5).equals("abcde"), "harmlos null/kurz");
        check(CastRegeln.ladeDetail(2100, "FAILED", 905, "LOAD_FAILED", 4).equals("S2100/FAILED/E905/LOAD_FAILED/ERROR"), CastRegeln.ladeDetail(2100, "FAILED", 905, "LOAD_FAILED", 4));
        check(CastRegeln.ladeDetail(2100, null, 0, "", 0).equals("S2100") && CastRegeln.ladeDetail(0, null, 0, null, 4).equals("ERROR") && CastRegeln.ladeDetail(0, null, 0, null, 0).isEmpty(), "Detail nur Code / nur Leerlauf / leer");
        check(CastRegeln.ladeDetail(2100, "x".repeat(100), 1, "y".repeat(100), 4).length() <= 60, "Detail höchstens 60");
        check(CastRegeln.ladeDetail(2100, "a<b>\"c\\", 0, "", 0).matches("[A-Za-z0-9_./:\\-]+"), "Detail nur harmlose Zeichen");
        check(CastRegeln.urlOhneAbfrage(hb + "/cast/12.jpg?u=max&z=1920&e=1&s=0123abcd").equals("192.168.178.230:8080/cast/12.jpg"), CastRegeln.urlOhneAbfrage(hb + "/cast/12.jpg?u=max&z=1920&e=1&s=0123abcd"));
        check(CastRegeln.urlOhneAbfrage("http://u:p@192.168.1.2/cast/1.jpg#f").equals("192.168.1.2/cast/1.jpg") && CastRegeln.urlOhneAbfrage(null).isEmpty() && !CastRegeln.urlOhneAbfrage(hb + "/cast/1.jpg?s=geheim").contains("geheim"), "URL ohne Abfrage/Benutzer/Fragment");
        check(CastRegeln.status("verbunden", "TV", "laden", "S2100/E905").equals("{\"zustand\":\"verbunden\",\"geraet\":\"TV\",\"fehler\":\"laden\",\"detail\":\"S2100/E905\"}"), "status mit Code");

        check(CastRegeln.status("verbunden", "Wohnzimmer", "").equals("{\"zustand\":\"verbunden\",\"geraet\":\"Wohnzimmer\",\"fehler\":\"\",\"detail\":\"\"}"), CastRegeln.status("verbunden", "Wohnzimmer", ""));
        check(CastRegeln.status("fehler", "TV \"1\"", "laden").equals("{\"zustand\":\"fehler\",\"geraet\":\"TV \\\"1\\\"\",\"fehler\":\"laden\",\"detail\":\"\"}"), CastRegeln.status("fehler", "TV \"1\"", "laden"));
        check(CastRegeln.status(null, null, null).equals("{\"zustand\":\"\",\"geraet\":\"\",\"fehler\":\"\",\"detail\":\"\"}"), "null");
        check(CastRegeln.status("fehler", "", "nicht-verfuegbar", "IllegalStateException").equals("{\"zustand\":\"fehler\",\"geraet\":\"\",\"fehler\":\"nicht-verfuegbar\",\"detail\":\"IllegalStateException\"}"), "detail");
        check(CastRegeln.klassenname(new IllegalStateException("x")).equals("IllegalStateException") && CastRegeln.klassenname(null).isEmpty(), "Klassenname");
        check(CastRegeln.fehlerText(new IllegalStateException("You need\nTheme")).equals("IllegalStateException: You need Theme") && CastRegeln.fehlerText(new RuntimeException()).equals("RuntimeException"), "Fehlertext");
        check(CastRegeln.fehlerText(new RuntimeException("a".repeat(300))).length() == "RuntimeException: ".length() + 120, "Fehlertext gekürzt");
        // 3.82.4 nur Geräte mit Bildschirm
        check(CastRegeln.VIDEO_OUT == 1, "VIDEO_OUT = CastDevice.CAPABILITY_VIDEO_OUT");
        check(CastRegeln.hatBildschirm(1) && CastRegeln.hatBildschirm(1 | 4 | 2) && CastRegeln.hatBildschirm(1 | 4 | 8), "Fernseher (Video+Audio)");
        check(!CastRegeln.hatBildschirm(4) && !CastRegeln.hatBildschirm(4 | 8) && !CastRegeln.hatBildschirm(4 | 8 | 32) && !CastRegeln.hatBildschirm(0), "Lautsprecher/Audio-Gruppe");
        check(CastRegeln.zeigeGeraet(true, true) && !CastRegeln.zeigeGeraet(true, false) && CastRegeln.zeigeGeraet(false, false), "Gerät zeigen: nur bekannt ohne Bildschirm ausblenden");
        // 3.82.5 strenge Regel: alle 8 Kombinationen (standard, bekannt, Bildschirm); nur "nicht standard, bekannt, Bildschirm" bleibt
        boolean ok = true;
        for (int m = 0; m < 8; m++) {
            boolean st = (m & 1) != 0, bk = (m & 2) != 0, bs = (m & 4) != 0;
            ok &= CastRegeln.zeigeRoute(st, bk, bs) == (!st && bk && bs);
            ok &= CastRegeln.zeigeRouteRueckfall(st, bk, bs) == (!st && (!bk || bs));
        }
        check(ok, "zeigeRoute/zeigeRouteRueckfall: alle Kombinationen");
        check(!CastRegeln.zeigeRoute(true, true, true) && CastRegeln.zeigeRoute(false, true, true) && !CastRegeln.zeigeRoute(false, false, false) && !CastRegeln.zeigeRoute(false, true, false), "Telefon (standard), unbekannt, ohne Bildschirm: ausgeblendet");
        // Liste: Telefon + zwei Fernseher + Lautsprecher + Bluetooth(unbekannt) -> nur die Fernseher
        boolean[] l1 = CastRegeln.zeigeListe(new boolean[]{true, false, false, false, false}, new boolean[]{false, true, true, true, false}, new boolean[]{false, true, true, false, false});
        check(java.util.Arrays.equals(l1, new boolean[]{false, true, true, false, false}), "Liste streng: nur Fernseher");
        // Rückfall: nichts bekannt -> unbekannte zeigen, Telefon (standard) bleibt verborgen
        boolean[] l2 = CastRegeln.zeigeListe(new boolean[]{true, false, false}, new boolean[]{false, false, false}, new boolean[]{false, false, false});
        check(java.util.Arrays.equals(l2, new boolean[]{false, true, true}), "Liste Rückfall: unbekannte zeigen, Telefon nie");
        // Rückfall: nur bekannte ohne Bildschirm + Telefon -> alles weg (kein Gerät wählbar ist dann richtig, nichts Unbekanntes da)
        boolean[] l3 = CastRegeln.zeigeListe(new boolean[]{true, false}, new boolean[]{false, true}, new boolean[]{false, false});
        check(java.util.Arrays.equals(l3, new boolean[]{false, false}), "Liste: nur Telefon und Lautsprecher bleibt leer");
        check(CastRegeln.zeigeListe(new boolean[0], new boolean[0], new boolean[0]).length == 0, "Leere Liste");
        check(java.util.Arrays.equals(CastRegeln.zeigeListe(new boolean[]{true, false}, new boolean[]{true}, new boolean[]{true, true}), new boolean[]{true, true}), "Ungleiche Längen: alles behalten");
        System.out.println("OK CastRegeln");
    }
}
