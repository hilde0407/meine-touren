package de.meinetouren.app;

/** Prüft die Adress-Zugehörigkeit (MT-06): Schema, Host, Port, Pfadgrenze, Angriffsadressen. Aufruf: java -cp <out> de.meinetouren.app.UrlScopeCheck */
public class UrlScopeCheck {
    static void check(boolean ok, String what) {
        if (!ok) throw new AssertionError(what);
    }

    public static void main(String[] a) {
        String b = "https://touren.example.com";
        check(UrlScope.inScope("https://touren.example.com/", b), "Startseite");
        check(UrlScope.inScope("https://touren.example.com", b), "ohne Schrägstrich");
        check(UrlScope.inScope("https://TOUREN.example.com/api/tours?x=1#y", b), "Groß/Klein, Abfrage, Fragment");
        check(UrlScope.inScope("https://touren.example.com:443/x", b), "Standardport ausdrücklich");
        // Angriffe des Berichts
        check(!UrlScope.inScope("https://touren.example.com.evil.net/x", b), "Fremder Host mit gleichem Anfang");
        check(!UrlScope.inScope("https://touren.example.com@evil.net/x", b), "Zugangsdaten-Trick");
        check(!UrlScope.inScope("https://touren.example.com:9999/x", b), "anderer Port");
        check(!UrlScope.inScope("http://touren.example.com/x", b), "anderes Schema");
        check(!UrlScope.inScope("https://touren.example.com\\@evil.net/x", b), "Rückstrich");
        check(!UrlScope.inScope("https://touren.example.com%2eevil.net/x", b), "kodierter Punkt");
        check(!UrlScope.inScope("https://evil.net/https://touren.example.com/", b), "Adresse im Pfad");
        check(!UrlScope.inScope("javascript:alert(1)", b) && !UrlScope.inScope("file:///android_asset/x", b) && !UrlScope.inScope("intent://x", b), "andere Schemata");
        check(!UrlScope.inScope(null, b) && !UrlScope.inScope("", b) && !UrlScope.inScope("https://x", null) && !UrlScope.inScope("https://x", ""), "leer/null");
        check(!UrlScope.inScope("https://touren.example.com/x", ""), "ohne Server nie");
        // Heimnetz mit Port
        String h = "http://192.168.1.5:8080";
        check(UrlScope.inScope("http://192.168.1.5:8080/api/x", h), "Heimnetz");
        check(!UrlScope.inScope("http://192.168.1.5:8081/x", h) && !UrlScope.inScope("http://192.168.1.50:8080/x", h) && !UrlScope.inScope("http://192.168.1.5:80800/x", h), "Port/Host-Präfix");
        check(!UrlScope.inScope("http://192.168.1.5/x", h), "Port fehlt = 80");
        // Pfadgrenze bei Server mit Unterpfad
        String p = "https://example.com/touren";
        check(UrlScope.inScope("https://example.com/touren", p) && UrlScope.inScope("https://example.com/touren/", p) && UrlScope.inScope("https://example.com/touren/api", p), "Unterpfad");
        check(!UrlScope.inScope("https://example.com/tourenx", p) && !UrlScope.inScope("https://example.com/", p) && !UrlScope.inScope("https://example.com/touren/../x", p), "Pfadgrenze");
        // Zugangsdaten in der Serveradresse (normalizeServer erlaubt sie): die eigene Adresse bleibt innen, eine andere Kennung nicht
        String c = "http://u:pw@192.168.1.5:8080";
        check(UrlScope.inScope("http://u:pw@192.168.1.5:8080/x", c) && UrlScope.inScope("http://192.168.1.5:8080/x", c) && !UrlScope.inScope("http://evil:pw@192.168.1.5:8080/x", c), "Zugangsdaten");
        check(!UrlScope.inScope("https://touren.example.com:pw@evil.net/", b), "Kennwort-Trick");
        // Rechnername mit Unterstrich (java.net.URI liefert dort keinen Host)
        String u = "http://mein_server:8080";
        check(UrlScope.inScope("http://mein_server:8080/x", u) && !UrlScope.inScope("http://mein_server:8081/x", u) && !UrlScope.inScope("http://mein_server.evil.net:8080/x", u), "Unterstrich");
        // Umstellung http -> https
        check(UrlScope.httpsUmstellung("https://touren.example.com/x", "http://touren.example.com"), "http->https");
        check(UrlScope.httpsUmstellung("https://touren.example.com:443/x", "http://touren.example.com:8080"), "http->https Standardport");
        check(!UrlScope.httpsUmstellung("https://touren.example.com:9999/x", "http://touren.example.com"), "https mit Fremdport");
        check(!UrlScope.httpsUmstellung("https://touren.example.com.evil.net/x", "http://touren.example.com"), "Fremder Host");
        check(!UrlScope.httpsUmstellung("https://touren.example.com@evil.net/x", "http://touren.example.com"), "Zugangsdaten-Trick");
        check(!UrlScope.httpsUmstellung("http://touren.example.com/x", "http://touren.example.com"), "kein https");
        check(!UrlScope.httpsUmstellung("https://touren.example.com/x", "https://touren.example.com"), "Server schon https");
        System.out.println("OK");
    }
}
