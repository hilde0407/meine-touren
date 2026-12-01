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

    /** 3.82.4: Bit „Bildschirm“ in den Fähigkeiten eines Cast-Geräts (CastDevice.CAPABILITY_VIDEO_OUT = 1; Audio-Ausgang 4, Audio-Gruppe 32). */
    static final int VIDEO_OUT = 1;

    /** 3.82.4: Hat ein Gerät mit diesen Fähigkeits-Bits einen Bildschirm (Video-Ausgang)? Lautsprecher (Nest, Google Home) und Audio-Gruppen nicht. */
    static boolean hatBildschirm(int faehigkeiten) {
        return (faehigkeiten & VIDEO_OUT) != 0;
    }

    /**
     * 3.82.4: Milde Regel (seit 3.82.5 nur noch Rückfall der Geräteauswahl und Prüfung nach dem Verbinden): Nur wenn bekannt ist, dass ein Gerät keinen Bildschirm hat, wird es ausgeblendet;
     * ist das Gerät unbekannt (keine Geräteangaben in der Route), bleibt es sichtbar, damit nie ein echter Fernseher durch Unwissen fehlt. Die Geräteauswahl benutzt zuerst die strenge Regel zeigeRoute.
     */
    static boolean zeigeGeraet(boolean geraetBekannt, boolean bildschirm) {
        return !geraetBekannt || bildschirm;
    }

    /**
     * 3.82.5: Strenge Regel für einen Eintrag der Geräteauswahl: nur ein echtes Cast-Gerät mit Bildschirm. Nicht die eingebaute Route (Telefon selbst, standard = RouteInfo.isDefault()),
     * nicht ein Eintrag ohne Geräteangaben (unbekannt = ausblenden, z. B. Bluetooth), nicht ein Gerät ohne Bildschirm.
     */
    static boolean zeigeRoute(boolean standard, boolean geraetBekannt, boolean bildschirm) {
        return !standard && geraetBekannt && bildschirm;
    }

    /** 3.82.5: Rückfall-Regel (alte Regel von 3.82.4): unbekannte Einträge zeigen, die eingebaute Route (Telefon selbst) bleibt aber immer verborgen. */
    static boolean zeigeRouteRueckfall(boolean standard, boolean geraetBekannt, boolean bildschirm) {
        return !standard && zeigeGeraet(geraetBekannt, bildschirm);
    }

    /**
     * 3.82.5: Welche Einträge der Liste bleiben? Strenge Regel je Eintrag; bliebe dadurch keiner übrig (z. B. weil CastDevice.getFromBundle auf diesem Gerät nie etwas liefert),
     * gilt für die ganze Liste die Rückfall-Regel, damit nie versehentlich kein Gerät wählbar ist. Die Arrays müssen gleich lang sein (sonst: alle Einträge behalten).
     */
    static boolean[] zeigeListe(boolean[] standard, boolean[] geraetBekannt, boolean[] bildschirm) {
        int n = standard == null ? 0 : standard.length;
        boolean[] r = new boolean[n];
        if (geraetBekannt == null || bildschirm == null || geraetBekannt.length != n || bildschirm.length != n) {
            java.util.Arrays.fill(r, true);
            return r;
        }
        boolean any = false;
        for (int i = 0; i < n; i++) { r[i] = zeigeRoute(standard[i], geraetBekannt[i], bildschirm[i]); any |= r[i]; }
        if (any) return r;
        for (int i = 0; i < n; i++) r[i] = zeigeRouteRueckfall(standard[i], geraetBekannt[i], bildschirm[i]);
        return r;
    }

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

    /** 3.82.2: Name des Leerlauf-Grundes im Medienstatus (MediaStatus.IDLE_REASON_*): 1 FINISHED, 2 CANCELED, 3 INTERRUPTED, 4 ERROR; sonst "I<Zahl>"; 0 (kein Grund) = leer. */
    static String idleGrund(int g) {
        switch (g) {
            case 0: return "";
            case 1: return "FINISHED";
            case 2: return "CANCELED";
            case 3: return "INTERRUPTED";
            case 4: return "ERROR";
            default: return "I" + g;
        }
    }

    /** Nur harmlose Zeichen (Buchstaben, Ziffern, _ . : -) für die Anzeige in der Diashow; alles andere wird zu „_“, höchstens max Zeichen. */
    static String harmlos(String s, int max) {
        if (s == null) return "";
        StringBuilder b = new StringBuilder();
        for (int i = 0; i < s.length() && b.length() < max; i++) {
            char c = s.charAt(i);
            boolean ok = (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_' || c == '.' || c == ':' || c == '-';
            if (ok) b.append(c); else if (b.length() > 0 && b.charAt(b.length() - 1) != '_') b.append('_');
        }
        int e = b.length();
        while (e > 0 && b.charAt(e - 1) == '_') e--;
        return b.substring(0, e);
    }

    /**
     * 3.82.2: Fehlerursache beim Laden eines Fotos auf den Fernseher als kurzer Text für die Diashow („Code: …“) und die App-Diagnose, z. B. "S2100/E905/LOAD_FAILED/ERROR".
     * statusCode = Status-Code des Cast-Aufrufs (S), statusText = Name/Meldung dazu (optional), fehlerCode = detailedErrorCode des Empfängers (E, 0 = keiner),
     * fehlerGrund = Text des Empfängers (optional, z. B. LOAD_FAILED), idle = IDLE_REASON des Medienstatus (0 = keiner). Nur harmlose Zeichen, höchstens 60.
     */
    static String ladeDetail(int statusCode, String statusText, int fehlerCode, String fehlerGrund, int idle) {
        StringBuilder b = new StringBuilder();
        if (statusCode != 0) b.append('S').append(statusCode);
        String t = harmlos(statusText, 24);
        if (!t.isEmpty()) b.append(b.length() > 0 ? "/" : "").append(t);
        if (fehlerCode > 0) b.append(b.length() > 0 ? "/" : "").append('E').append(fehlerCode);
        String g = harmlos(fehlerGrund, 24);
        if (!g.isEmpty()) b.append(b.length() > 0 ? "/" : "").append(g);
        String i = idleGrund(idle);
        if (!i.isEmpty()) b.append(b.length() > 0 ? "/" : "").append(i);
        String r = b.toString();
        return r.length() > 60 ? r.substring(0, 60) : r;
    }

    /** 3.82.2: Adresse ohne Schema, Benutzerangabe, Abfrage und Fragment („192.168.178.230:8080/cast/12.jpg“) für die App-Diagnose; die Abfrage enthält die Signatur und gehört nicht ins Protokoll. */
    static String urlOhneAbfrage(String url) {
        if (url == null) return "";
        String u = url.trim();
        int q = u.length();
        for (char c : new char[]{'?', '#'}) { int k = u.indexOf(c); if (k >= 0 && k < q) q = k; }
        u = u.substring(0, q);
        int sch = u.indexOf("://");
        if (sch >= 0) u = u.substring(sch + 3);
        int sl = u.indexOf('/');
        int at = u.lastIndexOf('@', sl < 0 ? u.length() : sl);
        if (at >= 0) u = u.substring(at + 1);
        return DeviceInfo.clean(u, 160);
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
