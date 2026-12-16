package de.meinetouren.app;

/** Prüft die Rechenregeln für Rand-zu-Rand (Abstand um die Seite) und den Zurück-Rückruf. Aufruf: java -cp <out> de.meinetouren.app.RandRegelnCheck */
public class RandRegelnCheck {
    static void check(boolean ok, String what) {
        if (!ok) throw new AssertionError(what);
    }

    static boolean gleich(int[] a, int... b) { return java.util.Arrays.equals(a, b); }

    public static void main(String[] x) {
        int[] keinAusschnitt = {0, 0, 0, 0};
        // Hochformat, Gesten-Navigation: Statusleiste oben, kleine Navigationsfläche unten
        check(gleich(RandRegeln.abstand(new int[]{0, 100, 0, 48}, keinAusschnitt, 0, false), 0, 100, 0, 48), "Hochformat");
        // Ausschnitt (Kamera-Loch) größer als die Statusleiste: der Ausschnitt gilt
        check(gleich(RandRegeln.abstand(new int[]{0, 100, 0, 48}, new int[]{0, 130, 0, 0}, 0, false), 0, 130, 0, 48), "Ausschnitt oben");
        // Querformat, Dreitasten-Navigation rechts, Ausschnitt links
        check(gleich(RandRegeln.abstand(new int[]{0, 0, 132, 0}, new int[]{90, 0, 0, 0}, 0, false), 90, 0, 132, 0), "Querformat");
        // Tastatur: unten zählt die Tastatur, wenn sie höher ist als die Navigationsleiste (sie schließt die Leiste ein)
        check(gleich(RandRegeln.abstand(new int[]{0, 100, 0, 48}, keinAusschnitt, 900, false), 0, 100, 0, 900), "Tastatur");
        check(gleich(RandRegeln.abstand(new int[]{0, 100, 0, 48}, keinAusschnitt, 20, false), 0, 100, 0, 48), "Tastatur niedriger als Leiste");
        // Vollbild: Ausschnitt zählt nicht, Leisten (ausgeblendet = 0) und Tastatur schon
        check(gleich(RandRegeln.abstand(new int[]{0, 0, 0, 0}, new int[]{0, 130, 0, 0}, 0, true), 0, 0, 0, 0), "Vollbild ohne Ausschnitt");
        check(gleich(RandRegeln.abstand(new int[]{0, 0, 0, 0}, new int[]{0, 130, 0, 0}, 500, true), 0, 0, 0, 500), "Vollbild mit Tastatur");
        // Robust: negative Werte und zu kurze Felder
        check(gleich(RandRegeln.abstand(new int[]{-5, 10}, new int[]{}, -3, false), 0, 10, 0, 0), "negativ/kurz");
        // Zurück-Rückruf nur, wenn die App selbst zurückgehen muss
        check(!RandRegeln.rueckrufNoetig(false, false), "nichts zu tun: Systemgeste");
        check(RandRegeln.rueckrufNoetig(true, false) && RandRegeln.rueckrufNoetig(false, true) && RandRegeln.rueckrufNoetig(true, true), "Vollbild oder Verlauf");
        System.out.println("OK");
    }
}
