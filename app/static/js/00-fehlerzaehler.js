/* 3.112.0 Fehlerzähler: merkt sich Fehler der Seite (window.error, unhandledrejection) seit dem Start; nur für den Gerätecheck (Entwicklermodus). Läuft als erste Datei, damit auch Fehler beim Laden der übrigen Dateien zählen.
   Es werden nur die Zahl, der Zeitpunkt und ein gekürzter Text gespeichert (höchstens 20 Einträge, nie Adressen mit Namen); nichts wird gesendet. */
(function () {
  var Z = (window.__fz = {anzahl: 0, abgelehnt: 0, ressource: 0, letzte: [], start: Date.now()});
  function kurz(t) {
    return String(t == null ? "" : t).replace(/https?:\/\/[^\s)'"]+/g, function (u) { return u.replace(/[?#].*$/, "").split("/").pop() || "Adresse"; }).replace(/\s+/g, " ").slice(0, 160);
  }
  function merke(art, text) {
    Z.letzte.push({art: art, text: kurz(text), t: Date.now()});
    if (Z.letzte.length > 20) Z.letzte.shift();
  }
  window.addEventListener("error", function (e) {
    if (e && e.target && e.target !== window && e.target.tagName) {          // Bild oder Skript, das nicht lädt
      Z.ressource++;
      return;
    }
    Z.anzahl++;
    merke("Fehler", (e && e.message) || "Fehler");
  }, true);
  window.addEventListener("unhandledrejection", function (e) {
    Z.abgelehnt++;
    var r = e && e.reason;
    merke("Abgelehnt", r && r.message ? r.message : r);
  });
})();
