/* 3.134.0 Erscheinungsbild: „Automatisch“ (wie das Gerät), „Hell“ oder „Dunkel“, gilt je Gerät. Die Seite trägt dafür die Klasse „dunkel“ am <html> (style.css).
   Wird im <head> geladen, damit beim Öffnen nichts hell aufblitzt. */
const Thema = {
  KEY: "mt-thema",
  mq: window.matchMedia ? matchMedia("(prefers-color-scheme: dark)") : null,
  wahl() {
    try {
      const w = localStorage.getItem(Thema.KEY);
      return w === "hell" || w === "dunkel" ? w : "auto";
    } catch (e) {
      return "auto";
    }
  },
  /* In der Android-App meldet die Hülle den Modus des Handys (MTApp.systemDunkel): die Webansicht merkt einen Wechsel im laufenden Betrieb nicht. */
  systemDunkel() {
    if (window.MTApp && MTApp.systemDunkel) return !!MTApp.systemDunkel();
    return !!(Thema.mq && Thema.mq.matches);
  },
  dunkel() {
    const w = Thema.wahl();
    return w === "dunkel" || (w === "auto" && Thema.systemDunkel());
  },
  anwenden() {
    const d = Thema.dunkel(),
      el = document.documentElement,
      leiste = document.querySelector('meta[name="theme-color"]');
    if (leiste) leiste.content = d ? "#0e2a2b" : "#ffffff"; // Titelleiste der installierten Web-App
    if (el.classList.contains("dunkel") === d) return;
    el.classList.toggle("dunkel", d);
    window.dispatchEvent(new Event("mtthema"));
    if (window.MTApp && MTApp.themaGeaendert) MTApp.themaGeaendert(); // Statusleiste des Handys nachführen
  },
  setzen(w) {
    try {
      localStorage.setItem(Thema.KEY, w);
    } catch (e) {} // dann gilt weiter die Einstellung des Geräts
    Thema.anwenden();
  },
};
Thema.anwenden();
if (Thema.mq && Thema.mq.addEventListener) Thema.mq.addEventListener("change", Thema.anwenden);
window.addEventListener("mtsystem", Thema.anwenden); // Android-App: das Handy hat umgeschaltet
document.addEventListener("visibilitychange", Thema.anwenden); // Rückkehr in die App, falls der Wechsel nicht gemeldet wurde
