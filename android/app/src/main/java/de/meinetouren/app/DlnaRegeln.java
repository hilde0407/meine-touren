package de.meinetouren.app;

import java.net.URI;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * 2.70.0 Reine Regeln für „Diashow per DLNA/UPnP auf den Fernseher“ (ohne Android-Klassen, mit javac prüfbar, siehe tests/android/DlnaRegelnCheck.java):
 * Suchanfrage (SSDP), Antwort und Gerätebeschreibung lesen, SOAP-Befehle des AVTransport-Dienstes (Adresse setzen, Abspielen, Stopp) und die Metadaten (DIDL-Lite)
 * für ein Foto bauen. Bewusst ohne XML-Bibliothek: Es werden nur wenige, feste Felder gelesen, und alles aus dem Netz wird vor dem Einsetzen maskiert.
 */
final class DlnaRegeln {
    private DlnaRegeln() { }

    static final String SSDP_ADRESSE = "239.255.255.250";
    static final int SSDP_PORT = 1900;
    static final String RENDERER = "urn:schemas-upnp-org:device:MediaRenderer:1";
    static final String AVT = "urn:schemas-upnp-org:service:AVTransport:1";
    /** Obergrenzen gegen kaputte oder böswillige Antworten im Heimnetz. */
    static final int MAX_BESCHREIBUNG = 200_000, MAX_ANTWORT = 64_000;

    /** Ein gefundenes Wiedergabegerät: Anzeigename, Adresse des Beschreibungsdokuments und absolute Adresse des Steuerpunkts (AVTransport). */
    static final class Geraet {
        final String name, beschreibung, steuerUrl;
        Geraet(String name, String beschreibung, String steuerUrl) { this.name = name; this.beschreibung = beschreibung; this.steuerUrl = steuerUrl; }
    }

    /** M-SEARCH für Wiedergabegeräte (Fernseher). */
    static String suchAnfrage() {
        return "M-SEARCH * HTTP/1.1\r\nHOST: " + SSDP_ADRESSE + ":" + SSDP_PORT + "\r\nMAN: \"ssdp:discover\"\r\nMX: 2\r\nST: " + RENDERER + "\r\nUSER-AGENT: MeineTouren UPnP/1.0\r\n\r\n";
    }

    /** Wert von LOCATION aus einer SSDP-Antwort (Groß-/Kleinschreibung egal) oder null; nur http-Adressen. */
    static String location(String antwort) {
        if (antwort == null) return null;
        for (String z : antwort.split("\r?\n")) {
            int i = z.indexOf(':');
            if (i > 0 && z.substring(0, i).trim().equalsIgnoreCase("location")) {
                String v = z.substring(i + 1).trim();
                return v.regionMatches(true, 0, "http://", 0, 7) && v.length() < 500 ? v : null;
            }
        }
        return null;
    }

    private static final Pattern FRIENDLY = Pattern.compile("<friendlyName>\\s*(.*?)\\s*</friendlyName>", Pattern.DOTALL | Pattern.CASE_INSENSITIVE);
    private static final Pattern DIENST = Pattern.compile("<service>(.*?)</service>", Pattern.DOTALL | Pattern.CASE_INSENSITIVE);
    private static final Pattern TYP = Pattern.compile("<serviceType>\\s*(.*?)\\s*</serviceType>", Pattern.DOTALL | Pattern.CASE_INSENSITIVE);
    private static final Pattern STEUER = Pattern.compile("<controlURL>\\s*(.*?)\\s*</controlURL>", Pattern.DOTALL | Pattern.CASE_INSENSITIVE);
    private static final Pattern BASIS = Pattern.compile("<URLBase>\\s*(.*?)\\s*</URLBase>", Pattern.DOTALL | Pattern.CASE_INSENSITIVE);

    /** Gerät aus dem Beschreibungsdokument; null, wenn es keinen AVTransport-Dienst hat oder etwas nicht stimmt. */
    static Geraet beschreibung(String xml, String beschreibungsUrl) {
        try {
            if (xml == null || xml.length() > MAX_BESCHREIBUNG || beschreibungsUrl == null) return null;
            Matcher d = DIENST.matcher(xml);
            String steuer = null;
            while (d.find()) {
                String blk = d.group(1);
                Matcher t = TYP.matcher(blk);
                if (t.find() && t.group(1).contains(":service:AVTransport:")) {
                    Matcher c = STEUER.matcher(blk);
                    if (c.find()) { steuer = c.group(1); break; }
                }
            }
            if (steuer == null || steuer.isEmpty()) return null;
            Matcher b = BASIS.matcher(xml);
            String basis = b.find() && b.group(1).regionMatches(true, 0, "http://", 0, 7) ? b.group(1) : beschreibungsUrl;
            String abs = new URI(basis).resolve(entmaskieren(steuer)).toString();
            if (!abs.regionMatches(true, 0, "http://", 0, 7)) return null;
            Matcher f = FRIENDLY.matcher(xml);
            String name = f.find() ? DeviceInfo.clean(entmaskieren(f.group(1)), 60) : "";
            if (name.isEmpty()) name = "Fernseher";
            return new Geraet(name, beschreibungsUrl, abs);
        } catch (Exception e) {
            return null;
        }
    }

    /** Host-Teil einer http-Adresse (ohne Port) oder "". */
    static String host(String url) {
        try { String h = new URI(url).getHost(); return h == null ? "" : h; } catch (Exception e) { return ""; }
    }

    // ---------------------------------------------------------------- Befehle

    static String esc(String s) {
        if (s == null) return "";
        StringBuilder b = new StringBuilder(s.length() + 16);
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            switch (c) {
                case '&': b.append("&amp;"); break;
                case '<': b.append("&lt;"); break;
                case '>': b.append("&gt;"); break;
                case '"': b.append("&quot;"); break;
                case '\'': b.append("&apos;"); break;
                default: if (c >= 0x20 || c == '\t') b.append(c);
            }
        }
        return b.toString();
    }

    static String entmaskieren(String s) {
        return s == null ? "" : s.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", "\"").replace("&apos;", "'").replace("&amp;", "&");
    }

    /** SOAP-Umschlag für einen AVTransport-Befehl; argumente ist fertiges, bereits maskiertes XML. */
    static String soap(String aktion, String argumente) {
        return "<?xml version=\"1.0\" encoding=\"utf-8\"?><s:Envelope xmlns:s=\"http://schemas.xmlsoap.org/soap/envelope/\" s:encodingStyle=\"http://schemas.xmlsoap.org/soap/encoding/\"><s:Body><u:"
                + aktion + " xmlns:u=\"" + AVT + "\">" + argumente + "</u:" + aktion + "></s:Body></s:Envelope>";
    }

    static String soapAktion(String aktion) { return "\"" + AVT + "#" + aktion + "\""; }

    /** Metadaten eines Fotos (DIDL-Lite) für SetAVTransportURI. */
    static String didl(String url, String titel) {
        String t = DeviceInfo.clean(titel == null ? "" : titel, 120);
        return "<DIDL-Lite xmlns=\"urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/\" xmlns:dc=\"http://purl.org/dc/elements/1.1/\" xmlns:upnp=\"urn:schemas-upnp-org:metadata-1-0/upnp/\">"
                + "<item id=\"0\" parentID=\"-1\" restricted=\"1\"><dc:title>" + esc(t.isEmpty() ? "Foto" : t) + "</dc:title><upnp:class>object.item.imageItem.photo</upnp:class>"
                + "<res protocolInfo=\"http-get:*:image/jpeg:DLNA.ORG_PN=JPEG_LRG;DLNA.ORG_OP=01;DLNA.ORG_FLAGS=00D00000000000000000000000000000\">" + esc(url) + "</res></item></DIDL-Lite>";
    }

    static String setUriArgs(String url, String titel) {
        return "<InstanceID>0</InstanceID><CurrentURI>" + esc(url) + "</CurrentURI><CurrentURIMetaData>" + esc(didl(url, titel)) + "</CurrentURIMetaData>";
    }

    static String playArgs() { return "<InstanceID>0</InstanceID><Speed>1</Speed>"; }

    static String stopArgs() { return "<InstanceID>0</InstanceID>"; }

    private static final Pattern FEHLERCODE = Pattern.compile("<errorCode>\\s*(\\d+)\\s*</errorCode>", Pattern.CASE_INSENSITIVE);

    /** Enthält die Antwort einen UPnP-Fehler? Dann der Code (z. B. "701"), sonst null. */
    static String fehlerCode(String antwort) {
        if (antwort == null) return null;
        Matcher m = FEHLERCODE.matcher(antwort);
        if (m.find()) return m.group(1);
        return antwort.contains(":Fault>") || antwort.contains("<Fault>") ? "fault" : null;
    }
}
