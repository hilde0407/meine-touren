package de.meinetouren.app;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.HttpURLConnection;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.SocketTimeoutException;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.HashSet;
import java.util.Set;
import java.util.concurrent.atomic.AtomicBoolean;

/**
 * 2.70.0 DLNA/UPnP-Zugriff für „Diashow auf den Fernseher streamen“ (nur Java-Netzklassen, keine Bibliothek; die Regeln stehen in DlnaRegeln):
 * Wiedergabegeräte im WLAN suchen und AVTransport-Befehle senden. Es werden nur Geräte mit privater Adresse und nur deren eigene Steuer-Adresse angesprochen
 * (Beschreibung und Steuerpunkt müssen denselben Host haben; Weiterleitungen werden nicht verfolgt).
 */
final class Dlna {
    private Dlna() { }

    /** Nur für Tests (Attrappe auf 127.0.0.1): private Adressen nicht erzwingen. */
    static volatile boolean nurPrivat = true;

    interface Hoerer { void gefunden(DlnaRegeln.Geraet g); }

    private static boolean erlaubt(String url) {
        String h = DlnaRegeln.host(url);
        return !h.isEmpty() && (!nurPrivat || CastRegeln.istPrivat(h));
    }

    /** Sucht bis zu ms Millisekunden und meldet jedes gefundene Gerät einmal. lokaleIp = Heimnetz-Adresse des Handys. */
    static void suchen(String lokaleIp, int ms, Hoerer h, AtomicBoolean abbruch) throws IOException {
        DatagramSocket s = new DatagramSocket(new InetSocketAddress(InetAddress.getByName(lokaleIp), 0));
        try {
            s.setSoTimeout(400);
            byte[] anfrage = DlnaRegeln.suchAnfrage().getBytes(StandardCharsets.US_ASCII);
            InetAddress ziel = InetAddress.getByName(DlnaRegeln.SSDP_ADRESSE);
            long ende = System.currentTimeMillis() + ms, naechste = 0;
            Set<String> gesehen = new HashSet<>();
            byte[] puf = new byte[2048];
            while (System.currentTimeMillis() < ende && !abbruch.get()) {
                if (System.currentTimeMillis() >= naechste) {
                    try { s.send(new DatagramPacket(anfrage, anfrage.length, ziel, DlnaRegeln.SSDP_PORT)); } catch (IOException e) { AppLog.log("DLNA: Suche senden " + CastRegeln.fehlerText(e)); }
                    naechste = System.currentTimeMillis() + 1500;
                }
                try {
                    DatagramPacket p = new DatagramPacket(puf, puf.length);
                    s.receive(p);
                    String loc = DlnaRegeln.location(new String(p.getData(), 0, p.getLength(), StandardCharsets.ISO_8859_1));
                    if (loc == null || !erlaubt(loc) || !gesehen.add(loc)) continue;
                    String xml = holen(loc);
                    DlnaRegeln.Geraet g = DlnaRegeln.beschreibung(xml, loc);
                    if (g == null || !DlnaRegeln.host(g.steuerUrl).equals(DlnaRegeln.host(loc)) || !erlaubt(g.steuerUrl)) continue;
                    h.gefunden(g);
                } catch (SocketTimeoutException e) {
                    // weiter warten
                } catch (IOException e) {
                    AppLog.log("DLNA: Suche " + CastRegeln.klassenname(e));
                }
            }
        } finally {
            s.close();
        }
    }

    private static String holen(String url) throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        try {
            c.setConnectTimeout(3000);
            c.setReadTimeout(3000);
            c.setInstanceFollowRedirects(false);
            if (c.getResponseCode() != 200) throw new IOException("HTTP " + c.getResponseCode());
            return lesen(c.getInputStream(), DlnaRegeln.MAX_BESCHREIBUNG);
        } finally {
            c.disconnect();
        }
    }

    private static String lesen(InputStream in, int max) throws IOException {
        try {
            ByteArrayOutputStream b = new ByteArrayOutputStream();
            byte[] p = new byte[4096];
            int n;
            while ((n = in.read(p)) > 0) {
                b.write(p, 0, n);
                if (b.size() > max) throw new IOException("Antwort zu groß");
            }
            return b.toString("UTF-8");
        } finally {
            try { in.close(); } catch (IOException e) { /* egal */ }
        }
    }

    /** Sendet einen AVTransport-Befehl. Wirft IOException bei Netzfehler, HTTP-Fehler oder UPnP-Fehler (Text "upnp:<Code>"). */
    static String aufrufen(DlnaRegeln.Geraet g, String aktion, String argumente) throws IOException {
        if (!erlaubt(g.steuerUrl)) throw new IOException("Adresse nicht erlaubt");
        byte[] body = DlnaRegeln.soap(aktion, argumente).getBytes(StandardCharsets.UTF_8);
        HttpURLConnection c = (HttpURLConnection) new URL(g.steuerUrl).openConnection();
        try {
            c.setConnectTimeout(4000);
            c.setReadTimeout(8000);
            c.setInstanceFollowRedirects(false);
            c.setRequestMethod("POST");
            c.setDoOutput(true);
            c.setRequestProperty("Content-Type", "text/xml; charset=\"utf-8\"");
            c.setRequestProperty("SOAPACTION", DlnaRegeln.soapAktion(aktion));
            c.setFixedLengthStreamingMode(body.length);
            c.getOutputStream().write(body);
            int code = c.getResponseCode();
            InputStream in = code >= 400 ? c.getErrorStream() : c.getInputStream();
            String antwort = in == null ? "" : lesen(in, DlnaRegeln.MAX_ANTWORT);
            String f = DlnaRegeln.fehlerCode(antwort);
            if (code >= 400 || f != null) throw new IOException("upnp:" + (f != null ? f : "HTTP" + code));
            return antwort;
        } finally {
            c.disconnect();
        }
    }
}
