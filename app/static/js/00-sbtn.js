/* 3.79.1 Gemeinsames Symbol-Set für die Bedienknöpfe (.sbtn, sbtn.css): ein Stil – viewBox 24, Strich 1,9, runde Enden, currentColor. Genutzt von Foto-Viewer, Diashow,
   Einzelbild-Show (show.html) und Baustein „Erinnerungen“. 3.81.0: cast = „Auf Fernseher streamen“ (Chromecast). sbIcon(name) liefert das SVG als Text (immer mittig im Knopf: display:block in sbtn.css). */
const SB_ICONS = {
  prev: "M14.5 5.5L8 12l6.5 6.5", next: "M9.5 5.5L16 12l-6.5 6.5", pause: "M8.5 6v12M15.5 6v12", play: "M7 5.5v13l11-6.5z",
  fs: "M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5", fsx: "M9 4v5H4M15 4v5h5M9 20v-5H4M15 20v-5h5", x: "M6 6l12 12M18 6L6 18",
  share: "M12 16V4M7 9l5-5 5 5M5 20h14", shuffle: "M16 3h5v5M4 20 21 3M21 16v5h-5M15 15l6 6M4 4l5 5", reload: "M20 12a8 8 0 1 1-2.3-5.7M20 4v5h-5",
  map: "M9 4 3 6v14l6-2 6 2 6-2V4l-6 2zM9 4v14M15 6v14", comment: "M4 5h16v11H9l-5 4z",
  cast: "M3 7V5h18v14h-6M3 18a3 3 0 0 1 3 3M3 14a7 7 0 0 1 7 7M3 10a11 11 0 0 1 11 11",
  untertitel: "M3.5 5.5h17v13h-17zM7 13.5h10M7 16h6",     // 3.91.0: Untertitel (Balken mit Ort, Datum und Kommentar auf dem Fernseher)
  handy: "M8 3h8a1 1 0 0 1 1 1v16a1 1 0 0 1-1 1H8a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1zM11 17.5h2",     // 3.92.0: Mit Handy steuern (Fernbedienung)
  stop: "M7 7h10v10H7z",
  check: "M5 12.5l4.5 4.5L19 7.5", trash: "M4.5 7h15M9.5 7V4.5h5V7M6.5 7l1 13h9l1-13M10 11v5.5M14 11v5.5",     // 3.93.0: Kommentar speichern / löschen im Foto-Viewer
  regler: "M4 7h8.8M17.2 7H20M4 17h2.8M11.2 17H20M17.2 7a2.2 2.2 0 1 1-4.4 0 2.2 2.2 0 0 1 4.4 0zM11.2 17a2.2 2.2 0 1 1-4.4 0 2.2 2.2 0 0 1 4.4 0z",     // 3.97.0: „Seite anpassen“ (Schieberegler) in der Kopfzeile
  notiz: "M6.5 3.5h8l3 3v14h-11zM14.5 3.5v3h3M9.5 11.5h5M9.5 15h5"     // 3.97.0: Notiz zur Tour (Blatt mit Zeilen; die Sprechblase „comment“ bleibt dem Foto-Kommentar vorbehalten)
};
const SB_FILL = {play: 1}, SB_W = {pause: 2.6};   // gefülltes Dreieck, kräftigerer Strich beim Pause-Symbol (wie im Tagebuch)
const sbIcon = k => `<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true" focusable="false"><path d="${SB_ICONS[k]}"${SB_FILL[k] ? ' fill="currentColor" stroke="none"' : ""}${SB_W[k] ? ` stroke-width="${SB_W[k]}"` : ""}/></svg>`;
