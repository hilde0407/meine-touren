package de.meinetouren.app;

import com.sun.net.httpserver.HttpServer;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

/** Prüft die DLNA-Regeln (DlnaRegeln) und den Befehlsweg (Dlna.aufrufen) gegen einen nachgebauten Fernseher auf 127.0.0.1. Kein Android-SDK nötig.
 *  Aufruf: javac -d /tmp/jc DlnaRegeln.java Dlna.java CastRegeln.java tests/android/stub/AppLog.java tests/android/DlnaCheck.java; java -cp /tmp/jc de.meinetouren.app.DlnaCheck */
public class DlnaCheck {
    static void check(boolean ok, String what) { if (!ok) throw new AssertionError(what); }

    static final String BESCHREIBUNG = "<?xml version=\"1.0\"?><root xmlns=\"urn:schemas-upnp-org:device-1-0\"><device><deviceType>urn:schemas-upnp-org:device:MediaRenderer:1</deviceType>"
            + "<friendlyName>[TV] Wohnzimmer &amp; Küche</friendlyName><serviceList>"
            + "<service><serviceType>urn:schemas-upnp-org:service:RenderingControl:1</serviceType><controlURL>/upnp/control/RenderingControl1</controlURL></service>"
            + "<service><serviceType>urn:schemas-upnp-org:service:AVTransport:1</serviceType><serviceId>urn:upnp-org:serviceId:AVTransport</serviceId><controlURL>/upnp/control/AVTransport1</controlURL></service>"
            + "</serviceList></device></root>";

    public static void main(String[] a) throws Exception {
        // ---- Suchanfrage und Antwort
        String q = DlnaRegeln.suchAnfrage();
        check(q.startsWith("M-SEARCH * HTTP/1.1\r\n") && q.contains("MAN: \"ssdp:discover\"") && q.contains("ST: urn:schemas-upnp-org:device:MediaRenderer:1") && q.endsWith("\r\n\r\n"), "M-SEARCH");
        check("http://192.168.178.40:9197/dmr".equals(DlnaRegeln.location("HTTP/1.1 200 OK\r\nCACHE-CONTROL: max-age=1800\r\nLocation: http://192.168.178.40:9197/dmr\r\nST: x\r\n\r\n")), "LOCATION (Schreibweise egal)");
        check(DlnaRegeln.location("HTTP/1.1 200 OK\r\nLOCATION: file:///etc/passwd\r\n\r\n") == null, "nur http");
        check(DlnaRegeln.location("HTTP/1.1 200 OK\r\nLOCATION: https://x/y\r\n\r\n") == null, "kein https");
        check(DlnaRegeln.location("HTTP/1.1 200 OK\r\nST: x\r\n\r\n") == null && DlnaRegeln.location(null) == null, "ohne LOCATION");

        // ---- Gerätebeschreibung
        DlnaRegeln.Geraet g = DlnaRegeln.beschreibung(BESCHREIBUNG, "http://192.168.178.40:9197/dmr");
        check(g != null && "[TV] Wohnzimmer & Küche".equals(g.name), "Name entmaskiert: " + (g == null ? null : g.name));
        check("http://192.168.178.40:9197/upnp/control/AVTransport1".equals(g.steuerUrl), "Steuer-Adresse absolut: " + g.steuerUrl);
        check(DlnaRegeln.beschreibung(BESCHREIBUNG.replace("AVTransport", "ConnectionManager"), "http://192.168.178.40:9197/dmr") == null, "ohne AVTransport: kein Gerät");
        DlnaRegeln.Geraet g2 = DlnaRegeln.beschreibung(BESCHREIBUNG.replace("<device>", "<URLBase>http://192.168.178.41:55000/</URLBase><device>").replace("/upnp/control/AVTransport1", "ctl/avt"), "http://192.168.178.40:9197/dmr");
        check(g2 != null && "http://192.168.178.41:55000/ctl/avt".equals(g2.steuerUrl), "URLBase: " + (g2 == null ? null : g2.steuerUrl));
        check(DlnaRegeln.beschreibung(BESCHREIBUNG.replace("/upnp/control/AVTransport1", "ftp://x/y"), "http://192.168.178.40:9197/dmr") == null, "Steuer-Adresse nicht http: abgelehnt");
        check(DlnaRegeln.beschreibung(null, "http://x") == null && DlnaRegeln.beschreibung("<x/>", "http://x") == null, "leer/ohne Dienst");
        StringBuilder gross = new StringBuilder(BESCHREIBUNG);
        while (gross.length() <= DlnaRegeln.MAX_BESCHREIBUNG) gross.append("<!-- ").append("x".repeat(1000)).append(" -->");
        check(DlnaRegeln.beschreibung(gross.toString(), "http://192.168.178.40:9197/dmr") == null, "zu große Beschreibung abgelehnt");
        check(DlnaRegeln.beschreibung(BESCHREIBUNG.replace("<friendlyName>[TV] Wohnzimmer &amp; Küche</friendlyName>", ""), "http://192.168.178.40:9197/dmr").name.equals("Fernseher"), "ohne Namen: Fernseher");
        check("192.168.178.40".equals(DlnaRegeln.host("http://192.168.178.40:9197/dmr")) && DlnaRegeln.host("kaputt").isEmpty(), "Host");

        // ---- Maskierung und Befehle
        check("&lt;a href=&quot;x&quot;&gt;Tom &amp; &apos;Jerry&apos;&lt;/a&gt;".equals(DlnaRegeln.esc("<a href=\"x\">Tom & 'Jerry'</a>")), "esc");
        check(DlnaRegeln.esc("a\u0001b\u0000c").equals("abc"), "Steuerzeichen entfernt");
        String did = DlnaRegeln.didl("http://192.168.178.23:40001/cast/abc.jpg", "Gipfel <1> & \"mehr\"");
        check(did.contains("<dc:title>Gipfel &lt;1&gt; &amp; &quot;mehr&quot;</dc:title>") && did.contains("object.item.imageItem.photo") && did.contains("protocolInfo=\"http-get:*:image/jpeg:DLNA.ORG_PN=JPEG_LRG"), "DIDL: " + did);
        check(DlnaRegeln.didl("http://x/y.jpg", "").contains("<dc:title>Foto</dc:title>"), "Titel-Vorgabe");
        String args = DlnaRegeln.setUriArgs("http://192.168.178.23:40001/cast/a&b.jpg", "T");
        check(args.contains("<CurrentURI>http://192.168.178.23:40001/cast/a&amp;b.jpg</CurrentURI>") && args.contains("<CurrentURIMetaData>&lt;DIDL-Lite") && !args.contains("<DIDL-Lite"), "SetAVTransportURI-Argumente: " + args);
        String so = DlnaRegeln.soap("Play", DlnaRegeln.playArgs());
        check(so.contains("<u:Play xmlns:u=\"urn:schemas-upnp-org:service:AVTransport:1\"><InstanceID>0</InstanceID><Speed>1</Speed></u:Play>") && so.startsWith("<?xml"), "SOAP Play");
        check("\"urn:schemas-upnp-org:service:AVTransport:1#Play\"".equals(DlnaRegeln.soapAktion("Play")), "SOAPACTION");
        check("701".equals(DlnaRegeln.fehlerCode("<s:Envelope><s:Body><s:Fault><detail><UPnPError><errorCode>701</errorCode></UPnPError></detail></s:Fault></s:Body></s:Envelope>")), "Fehlercode");
        check("fault".equals(DlnaRegeln.fehlerCode("<s:Fault></s:Fault>")) && DlnaRegeln.fehlerCode("<u:PlayResponse/>") == null && DlnaRegeln.fehlerCode(null) == null, "Fehler ohne Code / kein Fehler");

        // ---- Befehlsweg gegen einen nachgebauten Fernseher
        final List<String> log = new ArrayList<>();
        final int[] stopFehler = {1};
        HttpServer srv = HttpServer.create(new InetSocketAddress(InetAddress.getByName("127.0.0.1"), 0), 0);
        srv.createContext("/ctl", ex -> {
            byte[] body = lesen(ex.getRequestBody());
            String act = ex.getRequestHeaders().getFirst("SOAPACTION");
            log.add(act + " | " + ex.getRequestMethod() + " | " + ex.getRequestHeaders().getFirst("Content-Type") + " | " + new String(body, StandardCharsets.UTF_8));
            String antw = "<s:Envelope xmlns:s=\"http://schemas.xmlsoap.org/soap/envelope/\"><s:Body><u:R xmlns:u=\"x\"/></s:Body></s:Envelope>";
            int code = 200;
            if (act != null && act.endsWith("#Stop\"") && stopFehler[0]-- > 0) {
                code = 500;
                antw = "<s:Envelope><s:Body><s:Fault><detail><UPnPError><errorCode>701</errorCode></UPnPError></detail></s:Fault></s:Body></s:Envelope>";
            }
            byte[] o = antw.getBytes(StandardCharsets.UTF_8);
            ex.sendResponseHeaders(code, o.length);
            ex.getResponseBody().write(o);
            ex.close();
        });
        srv.start();
        try {
            Dlna.nurPrivat = false;
            DlnaRegeln.Geraet tv = new DlnaRegeln.Geraet("Test", "http://127.0.0.1:" + srv.getAddress().getPort() + "/dmr", "http://127.0.0.1:" + srv.getAddress().getPort() + "/ctl");
            Dlna.aufrufen(tv, "SetAVTransportURI", DlnaRegeln.setUriArgs("http://192.168.178.23:40001/cast/abc.jpg", "Foto 1"));
            Dlna.aufrufen(tv, "Play", DlnaRegeln.playArgs());
            check(log.size() == 2, "zwei Befehle angekommen");
            check(log.get(0).startsWith("\"urn:schemas-upnp-org:service:AVTransport:1#SetAVTransportURI\" | POST | text/xml; charset=\"utf-8\" | <?xml") && log.get(0).contains("&lt;DIDL-Lite") && log.get(0).contains("cast/abc.jpg"), "SetAVTransportURI: " + log.get(0));
            check(log.get(1).contains("#Play\"") && log.get(1).contains("<Speed>1</Speed>"), "Play: " + log.get(1));
            try { Dlna.aufrufen(tv, "Stop", DlnaRegeln.stopArgs()); check(false, "UPnP-Fehler muss als IOException ankommen"); }
            catch (IOException e) { check("upnp:701".equals(e.getMessage()), "Fehlertext: " + e.getMessage()); }
            Dlna.aufrufen(tv, "Stop", DlnaRegeln.stopArgs());      // zweiter Versuch geht
            // nicht private Adresse bleibt gesperrt, wenn der Test-Schalter aus ist
            // 3.129.0 Weitergabe: Adresse auf dem eigenen Server, Foto holen, über das Gerät ausliefern
            check("https://mt.example.ts.net/cast/7.jpg?s=ab".equals(Relais.quelle("http://192.168.178.230:8080/cast/7.jpg?s=ab", "https://mt.example.ts.net/")), "Quelle auf dem eigenen Server");
            check(Relais.quelle("http://192.168.178.230:8080/pic/7", "https://mt.example.ts.net") == null, "nur Foto-Adressen");
            Relais relais = new Relais();
            try {
                String foto = relais.bereitstellen("127.0.0.1", new byte[]{1, 2, 3});
                check(java.util.Arrays.equals(Relais.holen(foto), new byte[]{1, 2, 3}), "Foto wird ausgeliefert");
                try { Relais.holen(foto.replace(".jpg", "x.jpg")); check(false, "fremder Name"); }
                catch (IOException e) { check("HTTP404".equals(e.getMessage()), "fremder Name: " + e.getMessage()); }
            } finally { relais.stop(); }
            Dlna.nurPrivat = true;
            try { Dlna.aufrufen(tv, "Play", DlnaRegeln.playArgs()); check(false, "127.0.0.1 darf nicht angesprochen werden"); }
            catch (IOException e) { check(e.getMessage().contains("nicht erlaubt"), "gesperrt: " + e.getMessage()); }
            DlnaRegeln.Geraet fremd = new DlnaRegeln.Geraet("x", "http://8.8.8.8/d", "http://8.8.8.8/ctl");
            try { Dlna.aufrufen(fremd, "Play", DlnaRegeln.playArgs()); check(false, "öffentliche Adresse"); }
            catch (IOException e) { check(e.getMessage().contains("nicht erlaubt"), "öffentliche Adresse gesperrt"); }
        } finally {
            srv.stop(0);
        }
        System.out.println("DlnaCheck: ok");
    }

    static byte[] lesen(InputStream in) throws IOException {
        ByteArrayOutputStream b = new ByteArrayOutputStream();
        byte[] p = new byte[2048];
        int n;
        while ((n = in.read(p)) > 0) b.write(p, 0, n);
        return b.toByteArray();
    }
}
