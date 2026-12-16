package de.meinetouren.app;

/**
 * SDK-frei (mit javac und tests/android/RandRegelnCheck.java prüfbar): Rechenregeln für Rand-zu-Rand (ab Android 15 und
 * targetSdk 35 erzwungen) und den Zurück-Rückruf (ab targetSdk 36 wird onBackPressed nicht mehr aufgerufen).
 * Die Oberfläche (Raender.java) liefert nur die Zahlen der Systemleisten und setzt das Ergebnis.
 */
final class RandRegeln {
    private RandRegeln() { }

    /**
     * Abstand der Seite zum Fensterrand: links, oben, rechts, unten (Pixel).
     * Systemleisten und Display-Ausschnitt (Kamera-Loch) zählen je Seite mit dem größeren Wert; unten zählt zusätzlich die Tastatur
     * (größer als die Navigationsleiste ersetzt sie, sie schließt die Leiste ein). Im Vollbild ohne Leisten entfällt der Ausschnitt
     * (das Bild soll bis zum Rand reichen, wie vor 2.59.0 / 3.114.0), dann zählen nur die Leisten und die Tastatur.
     */
    static int[] abstand(int[] leiste, int[] ausschnitt, int tastaturUnten, boolean vollbild) {
        int[] a = new int[4];
        for (int i = 0; i < 4; i++) {
            int l = i < leiste.length ? Math.max(0, leiste[i]) : 0;
            int c = (!vollbild && i < ausschnitt.length) ? Math.max(0, ausschnitt[i]) : 0;
            a[i] = Math.max(l, c);
        }
        a[3] = Math.max(a[3], Math.max(0, tastaturUnten));
        return a;
    }

    /** Soll ein eigener Zurück-Rückruf eingetragen sein? Nur wenn die App die Taste selbst behandelt (Vollbild-Ansicht oder Seitenverlauf), sonst gilt die Systemanimation. */
    static boolean rueckrufNoetig(boolean vollbildAnsicht, boolean verlaufZurueck) {
        return vollbildAnsicht || verlaufZurueck;
    }
}
