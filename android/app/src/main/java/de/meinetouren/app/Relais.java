package de.meinetouren.app;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * 3.129.0 DLNA-Weitergabe: Das Gerät holt das Foto vom Server (auch über Tailscale) und reicht es im WLAN an den Fernseher weiter.
 * So geht das Streamen auch dort, wo der Fernseher den Server nicht erreicht (z. B. bei Verwandten). Reines Java, ohne Android-Klassen.
 * Lauscht nur auf der privaten WLAN-Adresse, liefert nur die zuletzt geholten Fotos unter zufälligen Namen und nur an private Adressen.
 */
final class Relais {
    static final int MAX_FOTO = 12 * 1024 * 1024, BEHALTEN = 4;
    private final SecureRandom zufall = new SecureRandom();
    private final Map<String, byte[]> fotos = new LinkedHashMap<String, byte[]>() {
        @Override protected boolean removeEldestEntry(Map.Entry<String, byte[]> e) { return size() > BEHALTEN; }
    };
    private ServerSocket server;
    private ExecutorService pool;
    private String ip = "";

    /** Die Adresse des Fotos auf dem eigenen Server: Server-Adresse der App + „/cast/…“ aus der signierten Adresse; null, wenn die Adresse kein Foto ist. */
    static String quelle(String url, String server) {
        if (url == null || server == null) return null;
        int i = url.indexOf("/cast/");
        if (i < 0) return null;
        String b = server.trim();
        while (b.endsWith("/")) b = b.substring(0, b.length() - 1);
        String q = b + url.substring(i);
        return CastRegeln.fotoAdresse(q, b) ? q : null;
    }

    /** Foto vom Server holen (ohne Anmeldung, die Adresse ist signiert). */
    static byte[] holen(String adresse) throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(adresse).openConnection();
        try {
            c.setInstanceFollowRedirects(false);
            c.setConnectTimeout(10000);
            c.setReadTimeout(20000);
            int code = c.getResponseCode();
            if (code != 200) throw new IOException("HTTP" + code);
            try (InputStream in = c.getInputStream()) {
                ByteArrayOutputStream bos = new ByteArrayOutputStream(512 * 1024);
                byte[] p = new byte[65536];
                for (int n; (n = in.read(p)) > 0; ) {
                    if (bos.size() + n > MAX_FOTO) throw new IOException("zu groß");
                    bos.write(p, 0, n);
                }
                return bos.toByteArray();
            }
        } finally {
            c.disconnect();
        }
    }

    /** Stellt das Foto bereit und gibt die Adresse für den Fernseher zurück. `adresse` ist die WLAN-Adresse dieses Geräts. */
    synchronized String bereitstellen(String adresse, byte[] jpg) throws IOException {
        start(adresse);
        byte[] z = new byte[12];
        zufall.nextBytes(z);
        StringBuilder name = new StringBuilder();
        for (byte x : z) name.append(String.format("%02x", x & 255));
        String pfad = "/foto/" + name + ".jpg";
        synchronized (fotos) { fotos.put(pfad, jpg); }
        return "http://" + ip + ":" + server.getLocalPort() + pfad;
    }

    private void start(String adresse) throws IOException {
        if (server != null && !server.isClosed() && adresse.equals(ip)) return;
        stop();
        final ServerSocket s = new ServerSocket(0, 20, InetAddress.getByName(adresse));
        final ExecutorService p = Executors.newFixedThreadPool(4);
        server = s;
        pool = p;
        ip = adresse;
        Thread t = new Thread(() -> {
            while (!s.isClosed()) {
                try {
                    final Socket k = s.accept();
                    p.execute(() -> bedienen(k));
                } catch (Exception e) {
                    if (!s.isClosed()) AppLog.log("DLNA: Weitergabe " + CastRegeln.klassenname(e));
                }
            }
        }, "dlna-relais");
        t.setDaemon(true);
        t.start();
    }

    synchronized void stop() {
        try { if (server != null) server.close(); } catch (Exception e) { /* egal */ }
        server = null;
        ip = "";
        if (pool != null) { pool.shutdownNow(); pool = null; }
        synchronized (fotos) { fotos.clear(); }
    }

    private static String zeile(InputStream in, long frist) throws IOException {
        StringBuilder s = new StringBuilder();
        for (int c; (c = in.read()) >= 0; ) {
            if (c == '\n') return s.toString().trim();
            if (s.length() > 2000 || System.currentTimeMillis() > frist) throw new IOException("Kopf zu lang");
            s.append((char) c);
        }
        return s.toString().trim();
    }

    private void bedienen(Socket k) {
        try (Socket sock = k) {
            String von = ((InetSocketAddress) sock.getRemoteSocketAddress()).getAddress().getHostAddress();
            if (!CastRegeln.istPrivat(von) && !(Dlna.nurPrivat == false && von.startsWith("127."))) return;
            sock.setSoTimeout(10000);
            long frist = System.currentTimeMillis() + 10000;
            InputStream in = sock.getInputStream();
            String[] rq = zeile(in, frist).split(" ");
            for (int n = 0; n < 60 && !zeile(in, frist).isEmpty(); n++) { /* Kopfzeilen überlesen */ }
            OutputStream out = sock.getOutputStream();
            boolean get = rq.length > 1 && rq[0].equals("GET"), head = rq.length > 1 && rq[0].equals("HEAD");
            byte[] jpg = null;
            if (get || head) synchronized (fotos) { jpg = fotos.get(rq[1]); }
            String kopf = jpg == null ? "HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\n"
                    : "HTTP/1.1 200 OK\r\nAccess-Control-Allow-Origin: *\r\nContent-Type: image/jpeg\r\nContent-Length: " + jpg.length
                    + "\r\ntransferMode.dlna.org: Interactive\r\ncontentFeatures.dlna.org: DLNA.ORG_PN=JPEG_LRG;DLNA.ORG_OP=01\r\n";
            out.write((kopf + "Connection: close\r\n\r\n").getBytes(StandardCharsets.ISO_8859_1));
            if (get && jpg != null) out.write(jpg);
            out.flush();
        } catch (Exception e) {
            // Der Fernseher bricht Verbindungen ab: kein Fehler
        }
    }
}
