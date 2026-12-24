package de.meinetouren.app;

/** Nur für die Java-Prüfungen ohne Android: ersetzt die echte AppLog. */
public final class AppLog {
    private AppLog() { }
    public static synchronized void log(String msg) { }
}
