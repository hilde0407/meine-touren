package de.meinetouren.app;

import java.net.URI;
import java.util.Locale;

/**
 * Zugehörigkeit einer Adresse zum eigenen Server (reines Java, ohne Android-Klassen, getestet in tests/android/UrlScopeCheck.java).
 * 3.112.1 (Sicherheitsbericht MT-06): statt eines Präfix-Vergleichs ("https://touren.example.com.evil.net/" beginnt mit der Serveradresse)
 * werden Schema, Host und Port verglichen; der Pfad muss an einer Pfadgrenze beginnen. Adressen, die sich nicht eindeutig lesen lassen
 * (Backslash, Leerzeichen, fehlender Host …), gelten als fremd.
 */
final class UrlScope {
    private UrlScope() {}

    private static final java.util.regex.Pattern AUTH = java.util.regex.Pattern.compile("(?:([^@/\\\\]*)@)?([A-Za-z0-9._-]+)(?::([0-9]{1,5}))?");

    private static final class Ursprung {
        String schema, host, userinfo, pfad;
        int port;
    }

    private static Ursprung lesen(String u) {
        if (u == null) return null;
        try {
            URI x = new URI(u.trim()).normalize();
            String s = x.getScheme();
            String h = x.getHost();
            int p = x.getPort();
            String ui = x.getRawUserInfo();
            if (h == null && x.getRawAuthority() != null) {                  // Rechnername mit Unterstrich: java.net.URI liefert dann keinen Host
                java.util.regex.Matcher m = AUTH.matcher(x.getRawAuthority());
                if (m.matches()) {
                    ui = m.group(1);
                    h = m.group(2);
                    p = m.group(3) == null ? -1 : Integer.parseInt(m.group(3));
                }
            }
            if (s == null || h == null || h.length() == 0) return null;
            s = s.toLowerCase(Locale.ROOT);
            if (!s.equals("http") && !s.equals("https")) return null;
            Ursprung o = new Ursprung();
            o.schema = s;
            o.host = h.toLowerCase(Locale.ROOT);
            o.userinfo = ui;
            o.port = p >= 0 ? p : (s.equals("https") ? 443 : 80);
            String pf = x.getRawPath();
            if (pf == null) pf = "";
            while (pf.endsWith("/")) pf = pf.substring(0, pf.length() - 1);
            o.pfad = pf;
            return o;
        } catch (Exception e) {
            return null;
        }
    }

    private static boolean gleicherUrsprung(Ursprung a, Ursprung b) {
        if (!a.schema.equals(b.schema) || !a.host.equals(b.host) || a.port != b.port) return false;
        return a.userinfo == null || a.userinfo.equals(b.userinfo);       // Zugangsdaten in einer fremden Adresse nie zulassen; aus der eigenen Serveradresse schon
    }

    /** Liegt url beim Server base (gleiches Schema, gleicher Host, gleicher Port, Pfad unterhalb des Serverpfads)? */
    static boolean inScope(String url, String base) {
        Ursprung a = lesen(url), b = lesen(base);
        if (a == null || b == null || !gleicherUrsprung(a, b)) return false;
        String bp = b.pfad;
        if (bp.length() == 0) return true;
        // Pfadgrenze: /mt gehört zu /mt und /mt/x, nicht zu /mtx
        return a.pfad.equals(bp) || a.pfad.startsWith(bp + "/");
    }

    /** Weiterleitung von http nach https beim selben Host (Standardport 443): in der App bleiben und den Server auf https umstellen. */
    static boolean httpsUmstellung(String url, String base) {
        Ursprung a = lesen(url), b = lesen(base);
        if (a == null || b == null) return false;
        if (!a.schema.equals("https") || !b.schema.equals("http") || !a.host.equals(b.host) || a.port != 443) return false;
        return a.userinfo == null || a.userinfo.equals(b.userinfo);
    }
}
