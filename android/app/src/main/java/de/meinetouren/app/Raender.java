package de.meinetouren.app;

import android.app.Activity;
import android.content.res.TypedArray;
import android.graphics.Color;
import android.os.Build;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsets;
import android.widget.FrameLayout;

/**
 * Rand-zu-Rand ab Android 15: Mit targetSdk 35 zeichnet das System Fenster hinter Status- und Navigationsleiste (Leistenfarben
 * aus dem Theme wirken nicht mehr, setDecorFitsSystemWindows ist wirkungslos, ab targetSdk 36 gibt es keinen Ausstieg mehr).
 * Damit die Seite im WebView genauso aussieht wie vorher, sitzt sie in einem Rahmen: Die Leisten (und der Ausschnitt, und unten
 * die Tastatur) werden als Rand um die Seite gelassen; der Rahmen und ein Streifen oben tragen die frühere Leistenfarbe aus dem Theme.
 * Vor Android 15 tut dieser Rahmen nichts (die Ränder bleiben 0, das System legt wie bisher selbst um die Leisten).
 * Die Rechenregeln stehen in RandRegeln.java (testbar).
 */
final class Raender {
    private final FrameLayout wurzel;
    private final View inhalt;
    private final View oben;
    private boolean vollbild;

    Raender(Activity a, View inhalt) {
        this.inhalt = inhalt;
        int status = Color.BLACK, navi = Color.BLACK;
        try {
            TypedArray ta = a.obtainStyledAttributes(new int[]{android.R.attr.statusBarColor, android.R.attr.navigationBarColor});
            status = ta.getColor(0, Color.BLACK);
            navi = ta.getColor(1, Color.BLACK);
            ta.recycle();
        } catch (Exception e) { /* schwarz wie das Standard-Theme */ }
        wurzel = new FrameLayout(a);
        wurzel.setBackgroundColor(navi | 0xFF000000);
        FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, FrameLayout.LayoutParams.MATCH_PARENT);
        wurzel.addView(inhalt, lp);
        oben = new View(a);
        oben.setBackgroundColor(status | 0xFF000000);
        wurzel.addView(oben, new FrameLayout.LayoutParams(FrameLayout.LayoutParams.MATCH_PARENT, 0, Gravity.TOP));
        if (Build.VERSION.SDK_INT >= 35) {
            wurzel.setOnApplyWindowInsetsListener((v, ins) -> {
                anwenden(ins);
                return WindowInsets.CONSUMED;      // die Seite (WebView) braucht keine Insets mehr: der Rand ist schon abgezogen
            });
        }
    }

    View wurzel() { return wurzel; }

    /** Leistenfarbe = Farbe der Kopfzeile der Seite (hell/dunkel), damit oben kein schwarzer Streifen über der Kopfzeile steht. */
    void farbeAusSeite(android.webkit.WebView web) {
        web.evaluateJavascript("(function(){var e=document.querySelector('header.top');return e?getComputedStyle(e).backgroundColor:''})()", r -> {
            if (r == null) return;
            java.util.regex.Matcher m = java.util.regex.Pattern.compile("rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)").matcher(r);
            if (!m.find()) return;
            int c = Color.rgb(Integer.parseInt(m.group(1)), Integer.parseInt(m.group(2)), Integer.parseInt(m.group(3)));
            oben.setBackgroundColor(c);
            wurzel.setBackgroundColor(c);
            android.view.WindowInsetsController wic = Build.VERSION.SDK_INT >= 35 ? wurzel.getWindowInsetsController() : null;
            if (wic != null) {      // helle Kopfzeile: dunkle Zeichen in Status- und Navigationsleiste, sonst sind sie unsichtbar
                int maske = android.view.WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS | android.view.WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
                boolean hell = 299 * Color.red(c) + 587 * Color.green(c) + 114 * Color.blue(c) > 150000;
                wic.setSystemBarsAppearance(hell ? maske : 0, maske);
            }
        });
    }

    /** Vollbild der App (Leisten ausgeblendet): der Display-Ausschnitt zählt dann nicht als Rand. */
    void vollbild(boolean an) {
        vollbild = an;
        if (Build.VERSION.SDK_INT >= 35) wurzel.requestApplyInsets();
    }

    private void anwenden(WindowInsets ins) {
        int leisten = WindowInsets.Type.systemBars();
        android.graphics.Insets s = ins.getInsets(leisten);
        android.graphics.Insets c = ins.getInsets(WindowInsets.Type.displayCutout());
        android.graphics.Insets k = ins.getInsets(WindowInsets.Type.ime());
        int[] a = RandRegeln.abstand(new int[]{s.left, s.top, s.right, s.bottom}, new int[]{c.left, c.top, c.right, c.bottom}, k.bottom, vollbild);
        FrameLayout.LayoutParams lp = (FrameLayout.LayoutParams) inhalt.getLayoutParams();
        if (lp.leftMargin != a[0] || lp.topMargin != a[1] || lp.rightMargin != a[2] || lp.bottomMargin != a[3]) {
            lp.setMargins(a[0], a[1], a[2], a[3]);
            inhalt.setLayoutParams(lp);
        }
        FrameLayout.LayoutParams ol = (FrameLayout.LayoutParams) oben.getLayoutParams();
        if (ol.height != a[1]) { ol.height = a[1]; oben.setLayoutParams(ol); }
    }
}
