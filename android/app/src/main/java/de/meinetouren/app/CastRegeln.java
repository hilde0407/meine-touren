package de.meinetouren.app;

import java.net.URI;
import java.util.Locale;

/**
 * 3.81.0 Regeln für „Auf Fernseher streamen“ (reines Java, ohne Android-Klassen, damit sie in GitHub Actions mit javac geprüft werden können).
 * Der Chromecast lädt die Bilder selbst vom Server: Die Adresse muss für ein anderes Gerät im Heimnetz erreichbar sein.
 * 3.82.1: Die Adresse dafür (Heimnetz-Basis) liefert der Server; sie muss nicht die sein, mit der die App verbunden ist (z. B. Tailscale).
 */
final class CastRegeln {
    private CastRegeln() {}

    /** Rechnername aus einer Adresse (klein geschrieben, ohne Klammern bei IPv6); leer, wenn keine gültige http(s)-Adresse. */
    static String host(String url) {
        try {
            if (url == null) return "";
            URI u = new URI(url.trim());
            String s = u.getScheme() == null ? "" : u.getScheme().toLowerCase(Locale.ROOT);
            if (!s.equals("http") && !s.equals("https")) return "";
            String h = u.getHost();
            if (h == null) return "";
            h = h.toLowerCase(Locale.ROOT);
            if (h.startsWith("[") && h.endsWith("]")) h = h.substring(1, h.length() - 1);
            return h;
        } catch (Exception e) {
            return "";
        }
    }

    /**
     * Leer = Adresse kann für den Fernseher taugen. Sonst ein Stichwort: "ungueltig" (keine http-Adresse), "localhost" (dieses Gerät selbst),
     * "vpn" (Tailscale/CGNAT 100.64.0.0/10 oder *.ts.net: nur im VPN erreichbar, der Fernseher ist nicht im VPN), "linklokal" (169.254.x.x).
     */
    static String grund(String url) {
        String h = host(url);
        if (h.isEmpty()) return "ungueltig";
        if (h.equals("localhost") || h.endsWith(".localhost") || h.equals("::1") || h.equals("0.0.0.0") || h.equals("::")) return "localhost";
        if (h.endsWith(".ts.net")) return "vpn";
        int[] ip = ipv4(h);
        if (ip != null) {
            if (ip[0] == 127) return "localhost";
            if (ip[0] == 100 && ip[1] >= 64 && ip[1] <= 127) return "vpn";
            if (ip[0] == 169 && ip[1] == 254) return "linklokal";
        }
        return "";
    }

    private static int[] ipv4(String h) {
        String[] p = h.split("\\.", -1);
        if (p.length != 4) return null;
        int[] r = new int[4];
        for (int i = 0; i < 4; i++) {
            if (p[i].isEmpty() || p[i].length() > 3) return null;
            for (int k = 0; k < p[i].length(); k++) if (p[i].charAt(k) < '0' || p[i].charAt(k) > '9') return null;
            r[i] = Integer.parseInt(p[i]);
            if (r[i] > 255) return null;
        }
        return r;
    }

    /** Heimnetz-Adressen: 10/8, 172.16/12, 192.168/16 oder ein .local-Name (mDNS). */
    static boolean istPrivat(String host) {
        if (host == null) return false;
        if (host.endsWith(".local") && host.length() > 6) return true;
        int[] ip = ipv4(host);
        if (ip == null) return false;
        return ip[0] == 10 || (ip[0] == 172 && ip[1] >= 16 && ip[1] <= 31) || (ip[0] == 192 && ip[1] == 168);
    }

    /**
     * 3.82.1 Form einer Heimnetz-Basis: nur "http(s)://Rechner[:Port]" (kein Benutzername, kein Pfad, keine Abfrage, kein Fragment, keine Leerzeichen). Rückgabe ohne Schrägstrich am Ende, "" wenn ungültig.
     */
    static String basisNormal(String basis) {
        try {
            if (basis == null) return "";
            String b = basis.trim();
            if (b.isEmpty() || b.length() > 200) return "";
            for (int i = 0; i < b.length(); i++) if (b.charAt(i) <= ' ' || b.charAt(i) == '\\') return "";
            if (b.endsWith("/")) b = b.substring(0, b.length() - 1);
            URI u = new URI(b);
            String sch = u.getScheme() == null ? "" : u.getScheme().toLowerCase(Locale.ROOT);
            if (!sch.equals("http") && !sch.equals("https")) return "";
            if (u.getHost() == null || u.getUserInfo() != null || u.getQuery() != null || u.getFragment() != null) return "";
            if (u.getRawPath() != null && !u.getRawPath().isEmpty()) return "";
            return b;
        } catch (Exception e) {
            return "";
        }
    }

    /**
     * Leer = die Basis darf für den Fernseher benutzt werden. Sonst Stichwort wie bei grund(), dazu "nicht-privat": Ohne ausdrückliche Einstellung (ausdruecklich=false, automatisch vom Server ermittelt)
     * muss die Basis eine private Heimnetz-Adresse sein; eine vom Benutzer eingestellte Adresse (ausdruecklich=true) darf auch ein anderer Name sein, nie aber localhost, Tailscale/VPN oder link-lokal.
     */
    static String basisGrund(String basis, boolean ausdruecklich) {
        String b = basisNormal(basis);
        if (b.isEmpty()) return "ungueltig";
        String g = grund(b);
        if (!g.isEmpty()) return g;
        if (!ausdruecklich && !istPrivat(host(b))) return "nicht-privat";
        return "";
    }

    /**
     * Nur Foto-Adressen unter der Basis werden an den Fernseher geschickt – nie eine beliebige Adresse, die eine Seite nennt:
     * Basis + "/cast/" + Foto-Nummer + ".jpg" + optional "?" und Abfrage aus harmlosen Zeichen (so liefert sie app/cast.py).
     */
    static boolean fotoAdresse(String url, String basis) {
        if (url == null || basis == null || basis.isEmpty() || url.length() > 600) return false;
        String b = basis.endsWith("/") ? basis.substring(0, basis.length() - 1) : basis;
        String pre = b + "/cast/";
        if (!url.startsWith(pre)) return false;
        return url.substring(pre.length()).matches("[0-9]{1,12}\\.jpg(\\?[A-Za-z0-9=&%_.\\-]{0,400})?");
    }

    /** Wie fotoAdresse; Name aus 3.81.0 (Basis = eigene Server-Adresse). */
    static boolean eigeneFotoAdresse(String url, String server) {
        return fotoAdresse(url, server);
    }

    /** Zustand für die Seite als JSON: {"zustand":"aus|suche|verbunden|fehler","geraet":"…","fehler":"…","detail":"…"}; detail (seit 3.81.3) nur bei Fehlern: Klassenname der Ausnahme, keine Daten. */
    static String status(String zustand, String geraet, String fehler, String detail) {
        return "{\"zustand\":" + DeviceInfo.quote(DeviceInfo.clean(zustand, 20)) + ",\"geraet\":" + DeviceInfo.quote(DeviceInfo.clean(geraet, 80))
                + ",\"fehler\":" + DeviceInfo.quote(DeviceInfo.clean(fehler, 40)) + ",\"detail\":" + DeviceInfo.quote(DeviceInfo.clean(detail, 60)) + "}";
    }

    static String status(String zustand, String geraet, String fehler) {
        return status(zustand, geraet, fehler, "");
    }

    /** Nur der Klassenname einer Ausnahme (ohne Paket, nur Buchstaben/Ziffern/_/$), für die Anzeige in der Diashow. */
    static String klassenname(Throwable t) {
        if (t == null) return "";
        String n = t.getClass().getSimpleName();
        StringBuilder b = new StringBuilder();
        for (int i = 0; i < n.length() && b.length() < 60; i++) {
            char c = n.charAt(i);
            if ((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_' || c == '$') b.append(c);
        }
        return b.toString();
    }

    /** Eine Zeile für die App-Diagnose: „Klassenname: Meldung“, Meldung auf 120 Zeichen gekürzt, ohne Zeilenumbrüche. */
    static String fehlerText(Throwable t) {
        if (t == null) return "";
        String m = t.getMessage() == null ? "" : t.getMessage().replace('\n', ' ').replace('\r', ' ').trim();
        if (m.length() > 120) m = m.substring(0, 120);
        return t.getClass().getSimpleName() + (m.isEmpty() ? "" : ": " + m);
    }
}
