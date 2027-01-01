# Tests

Rund 1690 Tests: schnelle Tests des Servers (in-process, `TestClient`) und Browsertests mit Playwright/Chromium (`*_ui.py`, `test_browser.py` u. a.).

## Starten

```bash
pip install -r requirements-dev.txt
python -m playwright install chromium

python scripts/test.py                                   # schneller Kern (Standard), parallel, mit --reruns 2 (wie die CI bei jedem Push)
python scripts/test.py --voll                            # volle Suite (Kern + alle übrigen Browsertests) – vor dem Veröffentlichen
python scripts/test.py --rest                            # nur die Tests außerhalb des Kerns
python scripts/test.py tests/test_gruppen_ui.py -k link  # Auswahl: alle genannten Tests (ohne Kern-Filter); weitere Argumente gehen an pytest
MT_TEST_WORKERS=1 python scripts/test.py                 # seriell (Fehlersuche)
MT_TEST_RERUNS=0 python scripts/test.py                  # ohne Wiederholung: Flakes sichtbar machen
MT_TEST_TIMEOUT=0 python scripts/test.py                 # ohne Zeitgrenze je Test (Standard 300 s: ein hängender Test scheitert mit Namen und Stack und wird wiederholt, statt den Lauf anzuhalten)
MT_TEST_VERBOSE=1 python scripts/test.py                 # eine Zeile je Test statt Punkten (die CI nutzt das)
MT_CPU_THROTTLE=6 python -m pytest -q tests/test_x_ui.py # Stresstest: CPU der Browserseiten um Faktor 6 bremsen
```

`python -m pytest -q tests` geht weiterhin (seriell, ohne Wiederholung, alles); `python -m pytest -m "not voll" tests` ist der Kern. Parallel immer mit `--dist loadfile` (ganze Dateien je Worker): die Browsertests starten ihren Server
je Datei einmal (`scope="module"`), einzelne Tests einer Datei teilen sich Datenbank und Server und räumen per `clean`-Fixture auf.

## Kern und volle Suite

Die volle Suite braucht in der CI rund 17–20 Minuten, fast alles davon sind Browsertests. Deshalb gibt es zwei Töpfe:

| Topf | Inhalt | Wann |
| --- | --- | --- |
| **Kern** (`-m "not voll"`, `scripts/test.py`) | alle Server-, Unit-, Format- und Stiltests (ohne Browser) **und** eine Stichprobe von Browsertests mit `@pytest.mark.kern`: je Hauptseite ein Rauchtest (alle Ansichten ohne JavaScript-Fehler, Tourseite, Tourenliste mit Fotos, Statistik, Verwaltung, Aufzeichnen im Browser und in der App, Foto-Streifen, Wanderführer, Übersicht mit Bildern, Seite anpassen, Karte, Betrachter) | jeder Push und Pull-Request (Workflow „Tests“), lokal im Alltag |
| **voll** (ohne `-m`, `scripts/test.py --voll`) | Kern + alle übrigen Browsertests (`-m voll`) | vor jedem Veröffentlichen (Workflow „Veröffentlichen“ ruft „Tests (voll)“ auf; schlägt sie fehl, entsteht keine Veröffentlichung), nachts bei neuen Commits, wöchentlich (Montag, dazu Windows), manuell (Actions → „Tests“ oder „Tests (voll)“), und bei einem Push mit `[voll]` in der Commit-Nachricht. Windows unverändert: wöchentlich, manuell oder `[windows]`. |

**Einordnung neuer Tests – automatisch:** Tests ohne Browser landen immer im Kern. Browsertests werden an ihrem Quelltext erkannt (Testfunktion, ihre Fixtures und die Hilfsfunktionen, die sie aufruft:
`playwright`, `sync_playwright`, `.goto(`, `.new_page(`, `chromium`) und bekommen in `conftest.py` den Marker `voll` – außer sie tragen `@pytest.mark.kern`.
Warum so und nicht „ohne Marker = Kern“: Neue Browsertests würden den Kern sonst still wachsen lassen, bis er wieder so langsam ist wie die volle Suite; und eine Marker-Pflicht für über 800 Browsertests wäre fehleranfällig.
Kein Test kann verloren gehen: die volle Suite ist immer „alles“, und sie läuft vor jedem Veröffentlichen. Zwei Sicherungen:

* Startet ein Test einen Browser, ohne als Browsertest erkannt worden zu sein, schlägt er mit einem Hinweis fehl (dann `@pytest.mark.browser` setzen) – der Kern wird nie unbemerkt langsam.
* `tests/test_testsuite_kern.py` prüft: Kern + Rest = alle gesammelten Tests (keine Lücke, keine Doppelung), jede Hauptseite hat eine Stichprobe im Kern, Skript und Workflows nutzen die Töpfe richtig.

Eine neue Hauptseite oder ein neues großes Feature bekommt **einen** schnellen Rauchtest mit `@pytest.mark.kern` (und einen Eintrag in `test_jede_hauptseite_hat_eine_stichprobe_im_kern`); alles Übrige läuft in der vollen Suite.
Eine Stichprobe soll schnell sein (eine vorhandene Datei mit ohnehin gestartetem Server bevorzugen, wenige Sekunden je Test).

## Aufbau

* `conftest.py` – ein Playwright und ein Chromium je Prozess (Worker) statt je Test; `sync_playwright()` und `pw.chromium.launch()` in den Tests liefern den gemeinsamen Browser,
  `b.close()` schließt nur die eigenen Kontexte, nach jedem Test werden alle offenen Kontexte geschlossen. Jeder Kontext bekommt den Zähler für `quiet` (siehe unten)
* `helpers_ui.py` – gemeinsame Hilfen (siehe nächster Abschnitt).
* `test_core.py` – Testumgebung der Server-Tests (`fresh`-Fixture; `DATA_DIR`/`PHOTOS_DIR` je xdist-Worker eigen).
* Browsertests starten ihren Server als Unterprozess auf einem freien Port (`port 0`) mit eigenem `DATA_DIR` unter `tmp_path_factory`; nie feste Ports oder feste Pfade verwenden.

* `test_begriffe_361.py` – Begriffe und Bedienlogik nach [docs/LEITFADEN-BEGRIFFE.md](../docs/LEITFADEN-BEGRIFFE.md): die entfallenen Wörter dürfen in sichtbaren Texten und im Handbuch nicht wieder auftauchen. Neue Ausnahmen nur mit Grund in `AUSNAHMEN`.
* `test_bedienkonzept_3132.py` – Bedienkonzept-Politur 3.113.2 (Leitfaden Regeln 45 bis 49) am Quelltext: Rücksprünge nennen das Ziel, „exportieren“/„importieren“, Tippflächen und `aria-label` der Symbolknöpfe, „Schließen“ im Blatt „Mehr“, Name der Zustandszeile, Übersetzungen der neuen Texte. In `tests/testkarte.json` eingetragen.
* `test_trackfix_fahrt_3126_1.py` – 3.126.1 Fahrt oder nur schneller Abschnitt: jede Zeile der Zahlentabelle (Länge/Dauer/Ø/Lage) als künstlicher Abschnitt, Sprünge, Ø unter der Grenze, Cache-Kennung, ganze Tour mit Fahrt am Ende.
* `test_trackfix_diagnose_3126_2.py` – 3.126.2 Diagnosetext: „Fahrt-Tempo“ nur bei echten Fahrten, Kandidaten „vermutlich keine Fahrt“ (Ein-/Mehrzahl), i18n-Zeile in en/fr/es.
* `test_datenpflege_still_3127.py` – 3.127.0 Datenpflege „Nicht mehr anzeigen“: Zähler, Tour und Fotos bleiben, „Alles Sinnvolle beheben“, dauerhaft nach Track-Änderung, Rückweg, Rückfrage beim Ausblenden mit Fotos, Hinweis „gehören zu ausgeblendeten Touren“.
* `test_datenpflege_still_3127_ui.py` – 3.127.0 Browser: Knopf „Nicht mehr anzeigen“ mit Tooltip, Werkzeug-Zeile „Nicht mehr angezeigt“, Hinweis bei „Fotos ohne Tour“, en/fr/es.
* `test_datenpflege_fahrt_3126.py` – 3.126.0 Datenpflege: Fahrt am Ende/Anfang/Mitte in „Unplausible Touren“ (eine Zeile, Zahl = Touren zu entscheiden), Beheben kürzt nur eindeutige Fahrten, Rückgängig, Rad/Ski/Gleitschirm nicht gemeldet, korrigierte/ausgeblendete nicht, Cache-Kennung.
* `test_datenpflege_fahrt_3126_ui.py` – 3.126.0 Browser: Zeile zur Fahrt, „Fahrt abschneiden“, Meldung an der Stelle der Aktion, Sammelknopf und Letzte Läufe, Englisch/Französisch/Spanisch, 390 und 820 px.
* `test_gps_sparsam_3125_ui.py` – 3.125.1 Ortung nur auf Wunsch: kein Watch beim Öffnen von „Aufzeichnen“, „GPS prüfen“ endet nach 2 min (Playwright-Uhr), Seitenwechsel/Hintergrund/Start, Schalter „GPS beim Öffnen vorwärmen“, Karte „Mein Standort“ (Seitenwechsel, 10 min), Takt im Hintergrund, Sprachen.
* `test_trackfix_luecke_3125.py` – 3.125.0 Track korrigieren: Fahrt + Parkplatz am Ende kürzt den Track (Länge, Dauer, Tourende, Aufstieg, letzter Punkt in GPX und Karte), Anfang, Lücke in der Mitte (GPX mit zweitem trkseg, Anzeige-Strecke, Export, PDF), alte Daten unverändert, „Stück entfernen“ (Ende/Anfang/Mitte, mehrere Stücke, Wiederherstellen, ohne Doppelabzug), Betrachter 403; künstliche Daten
* `test_trackfix_luecke_3125_ui.py` – 3.125.0 Karte ohne Linie über die Lücke, Höhenprofil, Blatt „Stück entfernen“ (Regler, Karte, 390 px, Tippflächen, hell/dunkel, Englisch), Rückfrage und Anwenden
* `test_trackfix_fahrt_3124.py` – 3.124.0 Track korrigieren: Fahrt auch aus dem Track entfernen (GPX und Karte ohne die Punkte, Zeitstempel unverändert, Länge und Dauer ohne Doppelabzug, Aufstieg aus dem verbleibenden Track, Wiederherstellen, Puls, Höhenkorrektur hat Vorrang, Komoot-Abgleich, Migration; künstliche Daten)
* `test_trackfix_fahrt_3124_ui.py` – 3.124.0 Dialog „Track korrigieren“: Schalter „Auch aus dem Track entfernen“ je Fahrt (Standard an, 390 px, Tippflächen, hell/dunkel), Anwenden, Hinweis auf der Tourseite
* `test_zusammenfuehren_3123.py` – 3.123.0 Doppelte Touren zusammenführen (Übernahme je Datentyp, nichts Vorhandenes überschrieben, eine Transaktion mit Rückrollen, Papierkorb und Wiederherstellen, Betrachter 403).
* `test_zusammenfuehren_3123_ui.py` – 3.123.0 „Behalten …“ und Blatt „Dieselbe Tour zusammenführen“ (Zahlen, Abbrechen, Zusammenführen, „Andere Tour wiederherstellen“; 390 px Tippflächen, hell/dunkel, Englisch; Chromium).
* `test_ski_satellit_3122_ui.py` – 3.122.0 Ski-Ansicht: Darstellung „Satellit“ (dritte Option, Speicherung, Stil sat, Quelle Esri, Stufe, Rückfall auf das Kartenbild, Quelle im Bildexport; Attrappen-Kacheln).
* `test_wander_satellit_3121_ui.py` – 3.121.0 Tagesübersicht: Darstellung „Satellit“ (vierte Option, Speicherung, Stil sat, Quelle Esri, Stufe, Rückfall auf das Kartenbild; Attrappen-Kacheln).
* `test_mangel_3203_ui.py` – 3.120.3 Höhenachse ab 1000 m, Kopfzeile bei langem Benutzernamen, Pfeil der gebündelten Zeile, Jahresrückblick ohne leeren Rahmen.
* `test_gelaende_duenn_3120_2.py` / `test_gelaende_naht_3120_2_ui.py` – 3.120.2 Alpha-Pixel, dünne Gräben, Saum zwischen feinem Netz und Umgebung, Prüfbericht (ab 3.120.3 ohne Knopf „Gitter zeigen“).
* `test_doppelte_phone_uhr.py` – „Mögliche doppelte Touren“ (`app/more.py` `duplicates`) mit einem realistischen Paar Handy-/Uhr-Aufzeichnung derselben Wanderung (Start ±5 min, Dauer ±10 %, Strecke ±3 %, Startpunkt bis 150 m): 180 Kombinationen werden erkannt; dokumentierte Grenze (Start > 15 min später und > 400 m entfernt wird nicht gemeldet); andere Touren am selben Tag nicht. Synthetische Zeilen, kein Server.
* `test_gelaende_linien_3120_1.py` / `test_gelaende_linien_3120_1_ui.py` – 3.120.1 Linien im Höhenmodell (`js/70-gelaende-diagnose.js`, Attrappen aus `tests/dem_fehler.py`), Diagnosebericht (Knopf ab 3.120.3 entfernt); `test_update.py` zusätzlich doppeltes Auslösen.
* `test_papierkorb_3120.py` / `test_papierkorb_3120_ui.py` – Papierkorb „Zuletzt gelöscht“ 3.120.0: Ablegen und Wiederherstellen mit derselben Kennung (alle Tabellen und Dateien), 30 Tage, endgültig, Importe und Zepp-Übernahme, Statistik/Tags, Sicherung (alte Sicherung lädt), Betrachter; Oberfläche: Löschen, „Tour gelöscht · Rückgängig“, Liste, Rückfragen, 390 px hell/dunkel/130 %, Englisch. In `tests/testkarte.json` eingetragen.
* `test_zusammenlegung_3150.py` – Zusammenlegung der Bausteine 3.115.0: alte Kennungen (tempo, steigung, miniprofil, vergleich, heutevor, wiederentdecken) beim Speichern, Öffnen der Datenbank, in Export und Ansichtscode übersetzt, Alias-Tabelle Browser = Server, Quelltext der Entscheidungen (Ø Tempo, Höchster Punkt, Leeren, Menü „Ansehen“). In `tests/testkarte.json` eingetragen.
* `test_tempo_3151.py` – Ø Tempo = Strecke durch Bewegungszeit (3.115.1, `app/bewegung.py`): Zahlen an einer Fixture mit Pause, Tourenliste (`mv_s`), Ähnliche Touren, Bestwerte, eigene Kennzahl, Rückblick, PDF-Zeilen, Rückfall auf die Dauer, Wächter gegen Tempo mit Gesamtdauer (Ausnahmen mit Grund in `ERLAUBT`), Köpfe von Ski-Seite und Tagesübersicht.

## Hilfen (`tests/helpers_ui.py`)

| Hilfe | Wofür |
| --- | --- |
| `quiet(pg, cap, quiet_ms)` | wartet, bis keine fetch/XHR-Anfrage mehr läuft und sich das DOM `quiet_ms` (300 ms) nicht geändert hat, höchstens `cap` ms. Ersatz für `wait_for_timeout(cap)` nach Navigation/Klick |
| `settled(pg)` | `quiet` plus Schriften geladen und stabile Seitenhöhe – vor Messungen (Boxen, Abstände) und Screenshots |
| `tours_bereit(pg)` | wartet, bis die Tourenliste der Seite fertig ist (TOURS **und** BY gefüllt, kein Laden in Arbeit); `TOURS.length` allein ist zu früh (3.78.1) |
| `stable_box(loc)` | gibt die Box eines Elements erst zurück, wenn sie über mehrere Frames gleich blieb – vor `mouse.down()`/Ziehen, wenn Bilder oder Karten nachladen und Elemente verschieben (3.78.1) |
| `open_details(pg, sel, open)` | `<details>` explizit auf offen/zu setzen und warten (kein Umkehren durch Klick) |
| `toggle_details(pg, sel, open)` | dasselbe per Klick auf die Zusammenfassung, für Tests, die das Klicken prüfen; wartet erst auf Ruhe und klickt nur, wenn der Zustand nicht passt |
| `wait_route(pg, "#/tour/")` | auf die Route warten |
| `set_lang(pg, "en")` | Sprache umstellen und auf das Neuzeichnen warten |
| `eager_images(pg)` | `loading=lazy`-Bilder sofort laden und abwarten (für Messungen/Screenshots) |
| `press_until_gone(pg, "Escape", ".dlg")` | Taste wiederholen, bis ein Dialog weg ist (ein einzelner Druck kann vor dem Fokus verpuffen) |
| `free_port()`, `wait_http(url)` | freier Port, Warten auf den Server |

## Regeln gegen Flakes

1. **Nie nur schlafen.** Nach jeder Aktion auf einen Zustand warten: `expect(loc).to_...(timeout=15000)`, `wait_for_function("() => ...", timeout=15000)` (nur Pfeilfunktionen als Strings, die CSP verbietet `eval`-Strings),
   `wait_route`. Ist nur „fertig aufgebaut“ gemeint, `quiet`/`settled` statt `wait_for_timeout`. Ein fester Schlaf ist nur erlaubt, wenn die Zeit selbst getestet wird (Diashow-Takt, Ablauf einer Zurückstellung).
2. **`wait_for_load_state("networkidle")` hilft nach dem ersten Laden nicht** (Hash-Navigation, Nachladen per fetch: der Zustand ist schon „erreicht“) – `quiet` verwenden.
3. **Auf-/Zuklappbares nie „prüfen und klicken“.** Zustand setzen (`open_details`) oder mit `toggle_details` herstellen; Seiten bauen Bausteine beim Nachladen neu auf und setzen den gemerkten Zustand zurück.
4. **Messen erst nach `settled`**; vor `bounding_box()`, Abständen, Scrollhöhen und Screenshots. Karten (Leaflet): auf die Größe der Karte warten, `quiet` mit `quiet_ms` > 350 (entprellte `moveend`-Nachlader).
5. **Lazy Bilder** vor Messungen mit `eager_images` laden.
6. **Abgefangene Antworten (`page.route`) dürfen nicht von Hintergrundabfragen der Seite verbraucht werden**: Antwortfolgen erst nach dem auslösenden Klick/Start scharf schalten (Beispiel `Fake.start_script` in `test_zepp_uebersicht_ui.py`).
7. **Eine Taste/ein Klick kann verpuffen, solange der Dialog noch aufgebaut wird**: erst `quiet`, bei Dialogen `press_until_gone`.
8. **Zeit und Datum**: Testdaten relativ zu „heute“ bauen (`now - N * 86400`), nie feste Kalenderdaten als Erwartung; Erwartungen mit Jahr aus `date.today()` ableiten; nicht von der Tageszeit abhängen.
9. **Keine Zustandslecks**: Server und Datenbank sind je Datei gemeinsam – jeder Test stellt seinen Ausgangszustand selbst her (`clean`-Fixture, `PUT` des Layouts) und verlässt sich nicht auf die Reihenfolge. Keine festen Pfade/Ports; `tmp_path`/`tmp_path_factory`, Port 0.
10. **Screenshots** nur mit der jeweiligen Umgebungsvariable (`TS_SHOTS`, `MT_SHOTS`, …), nie standardmäßig.

## Testauswahl: nur die passenden Tests, der volle Lauf monatlich

* **Standard** (Push, Pull-Request, „Veröffentlichen“): `tools/testauswahl.py` vergleicht mit dem letzten Release-Tag (Push: mit dem Vorgänger-Commit) und wählt die Tests: **Grundsatz-Satz** (`grundsatz` in `tests/testkarte.json`: Stil, i18n, Begriffe, Sicherheit/CSP, Version/Konsistenz, App-Rauchtest) + geänderte Testdateien + Regeln der Testkarte + Testdateien mit gleichem Namensstamm + Testdateien, die die Datei erwähnen (Import/Name). Doku (`ignorieren`) löst nur den Grundsatz-Satz aus. Die Auswahl und ihre Gründe stehen im Protokoll und in der Zusammenfassung des Laufs.
* **Sicherer Rückfall auf den vollen Lauf**, wenn: eine Datei weder Regel noch Test hat („keine Zuordnung“), eine Kerndatei geändert ist (`kern`: Datenbank, Konfiguration, i18n, Service Worker, Workflows, requirements, conftest/Testhilfen, Android …; reine Versionszeilen zählen nicht), mehr als 40 Dateien geändert sind, eine Datei von über 80 Tests erwähnt wird oder der letzte volle Erfolg älter als 31 Tage ist (oder unbekannt).
* **Voller Lauf:** monatlich (Workflow „Tests“, am 1. um 03:17 UTC, mit Windows), auf Abruf (Actions → Tests/„Tests (voll)“ mit Eingabe `voll`, oder „Veröffentlichen“ mit Eingabe `voll`), mit `[voll]` in der Commit-Nachricht und als Rückfall. Nach einem erfolgreichen vollen Lauf auf `main` setzt der Workflow den Git-Tag `voll-ok-JJJJ-MM-TT`; daraus liest die Auswahl das Datum des letzten vollen Laufs.
* **Lokal ansehen:** `python tools/testauswahl.py --basis v3.110.0 --zeige` (Trockenlauf), `--dateien a b …` ohne Git, `--voll`. Die ausgewählten Dateien laufen mit `python scripts/test.py <Dateien>`.
* **Pflege (Regel für neue Tests):** neue Tests so benennen, dass der Namensstamm zur Datei passt (`test_<stamm>*.py`), oder in `tests/testkarte.json` eine Regel (Glob → Testdateien) eintragen; neue globale Dateien (gemeinsam genutzter Code) unter `kern` aufnehmen. Fehlt eine Zuordnung, läuft sicherheitshalber alles. Tests der Auswahl: `tests/test_testauswahl.py`.

## Fester Testtag (Januar/Februar)

Anfang des Jahres gibt es „dieses Jahr“ noch kaum Daten: Jahresziele, Rückblick und Hinweise erscheinen dann zu Recht nicht, und die Tests dafür scheitern. Deshalb läuft die CI über
`tools/testuhr.sh python scripts/test.py …`: im Januar und Februar steht die Kalenderuhr der Testprozesse (Server, Seeds, SQLite, Browser) auf dem 15.12. des Vorjahres, sonst bleibt alles unverändert.
Lokal genauso aufrufen (Linux, braucht `gcc`); mit `MT_TESTTAG="JJJJ-MM-TT 12:00"` lässt sich ein anderer Tag erzwingen. Wartezeiten bleiben echt.

## Flakes untersuchen

* `MT_CPU_THROTTLE=6` verlangsamt die Seiten im Browser (Wettläufe zeigen sich auch auf schnellen Rechnern); dazu den Test mehrfach laufen lassen, z. B. `for i in $(seq 10); do MT_CPU_THROTTLE=6 python -m pytest -q tests/test_x_ui.py -k name || break; done`.
* `MT_TEST_RERUNS=0 python scripts/test.py ...` zeigt auch Tests, die erst im zweiten Versuch bestehen (die CI wiederholt fehlgeschlagene Tests bis zu 2-mal und meldet sie dann als bestanden).
* Beim Parallellauf bleibt eine Datei immer in einem Worker; scheitert etwas nur parallel, mit `MT_TEST_WORKERS=1` gegenprüfen.  Bisher gibt es keinen Test, der nicht parallel zu anderen Dateien laufen darf; käme einer dazu, ihn mit `@pytest.mark.xdist_group("serial")` kennzeichnen und die CI auf `--dist loadgroup` umstellen.

## Stabilität in der CI (Tests-Paket 3.110.1)

* **Wartezeiten zentral:** `helpers_ui.FAKTOR` (Umgebungsvariable `MT_WAIT_FACTOR`; sonst 2 in der CI, 1 lokal) skaliert alle Obergrenzen. In Tests `timeout=ms(30000)` bzw. `T` schreiben, keine nackten Zahlen; die Kontexte bekommen die skalierten Playwright-Standardgrenzen (`conftest.py`: `set_default_timeout`, `expect.set_options`). Feste Schlafzeiten (`wait_for_timeout`) bleiben unskaliert – lieber auf einen Zustand warten.
* **3D-/WebGL-Tests beenden den Browser mit `browser_zu(pg)`** (`helpers_ui.py`) statt `pg.b_.close()`: Szene zerstören (`GS_STAGE.destroy`), `about:blank`, schließen, dann warten, bis der GPU-Prozess (SwiftShader) im Leerlauf ist (`gpu_ruhe`, über /proc). Grund: der Grafikprozess rechnete nach schweren 3D-Tests weiter und bremste den nächsten Test im selben Worker (Cast-Test, Navigations-Wartezeiten); im gemeinsamen Browser (`conftest.py`) schließt `b.close()` nur die Kontexte. Als Netz darunter wartet die Aufräum-Fixture nach jedem Test eines 3D-Moduls ebenfalls auf die Ruhe des GPU-Prozesses.
* **Zustand zwischen Tests:** prozessweite Merker der App (Kachel-Proxy: `_TILE_DOWN`, `_TILE_HITS`) setzt eine autouse-Fixture vor und nach jedem Test zurück. Ursache des Flakes `test_kachel_proxy → test_stabil::test_kachel_gleichzeitig_ohne_fehler`: der erste Test ließ „Anbieter gestört“ stehen, der zweite holte im selben Worker daher keine Kachel (`FileNotFoundError`). Neue Tests, die globalen Zustand der App verändern, räumen ihn auf oder erweitern diese Fixture.
* **Fehlerdetails sofort im Protokoll:** jeder gescheiterte Versuch (auch ein später wiederholter) schreibt `[mt-fehler] gwN: CALL gescheitert (Versuch N): <Test>` mit gekürztem Traceback auf stderr (`conftest.py`, `MT_NO_LIVE_FAIL=1` schaltet das ab); `scripts/test.py` nutzt `--tb=short`. So steht der Grund auch dann im Protokoll, wenn der Schritt vor der Zusammenfassung abbricht (Zeitgrenze) oder das Artefakt nicht geladen werden kann; „Tests (voll)“ zeigt den Auszug in der Zusammenfassung des Laufs.
* **Windows:** der wöchentliche Lauf setzt `PYTHONUTF8=1` (und UTF-8 für Java); ohne das las Windows Quelltexte mit cp1252.
* **Test-Änderungen ohne Versionssprung:** „Veröffentlichen“ (Handstart) bricht ab, wenn `v<Version>` schon existiert; „Tests“ läuft bei jedem Push unabhängig davon. Reine Test-/CI-Änderungen brauchen deshalb keine neue Version und lassen sich pushen; Versionstests (`test_version_*`) prüfen die laufende Version und bleiben unberührt.

## Hänger (3.82.4)

Die volle Suite in der CI blieb gelegentlich bis zum Abbruch nach 60 min hängen (ein Neustart lief normal durch), ohne dass das Protokoll zeigte, welcher Test das war (pytest -q druckt Fehler erst am Ende, und GitHub liefert bei einem Abbruch nur die bis dahin geschriebenen Zeilen). Jetzt gilt:

* **Zeitgrenze je Test:** `pytest-timeout`, Standard 300 s (`MT_TEST_TIMEOUT`, 0 = aus; unter Windows ohne Signal-Methode, dort greift der Wächter). Ein Test scheitert mit Name und Stack und wird wie jeder Fehler bis zu 2-mal wiederholt (in der Zusammenfassung unter `RERUN`).
* **Wächter** (`tests/conftest.py`, nur mit `scripts/test.py` oder gesetztem `MT_TEST_SLOW`/`MT_TEST_HARD`): ein Thread je Worker. Nach 150 s schreibt er auf den echten stderr „[mt-wächter] gwN: Test läuft seit N s: <Test>“ samt Stacks aller Threads, nach 600 s beendet er den Worker (xdist: „worker crashed while running <Test>“, neuer Worker, Lauf geht weiter). Er greift auch, wenn das Signal des Timeouts nicht ankommt (Playwright/greenlet, hängender Systemaufruf) oder beim Beenden von Playwright am Ende der Sitzung.
* **CI (Tests (voll)):** `MT_TEST_VERBOSE=1` (eine Zeile je Test mit `[gwN]`), Protokoll zusätzlich in `testlauf.log`, als Artefakt „testlauf-voll“ (14 Tage, auch bei Abbruch), Auszug mit Wächter-Zeilen/Wiederholungen in der Zusammenfassung des Laufs; der Testschritt hat eine eigene Grenze von 50 min, damit die Schritte danach noch laufen.
* **Hängt es wieder:** im Artefakt/Protokoll nach `mt-wächter`, `crashed while running` und `RERUN` suchen; ohne Wächter-Zeile zeigt die letzte `[gwN]`-Zeile je Worker, wo er stand (der nächste Test der Datei war der hängende).

### Ursachen der bisher gefundenen Hänger (3.82.5-Tests)

* **`api()` löst GET-Anfragen einer verlassenen Seite nie auf** (`STALE` in `01-grundlagen.js`, Absicht: die alte Ansicht soll nichts mehr zeichnen). Der Router erhöht `window._rt` erst *nach* dem Hash-Wechsel (async). Ein Test, der direkt nach `wait_for_function("location.hash ...")` per `pg.evaluate("api('/api/…')")` liest, kann in dieses Fenster geraten; `evaluate` hat keine Zeitgrenze, der Test hing endlos (`test_schon_geplant_meldung_mit_link_und_menue`; so erklären sich die 60-Minuten-Abbrüche, Fortschritt bei ~99 %). Lokal fiel es nur nach den beiden Vortests der Datei auf (Zeitpunkt), allein lief der Test durch. Das Signal von pytest-timeout erreicht den Test in so einem Fall nicht (Playwright/greenlet); nur der Wächter beendet ihn.
  **Regel:** Server-Antworten in Tests mit `fetch_json(pg, url, method, body)` aus `helpers_ui.py` lesen (nackter `fetch` mit `AbortSignal.timeout(T)`, scheitert nach 15 s lesbar), nicht mit `evaluate("api(...)")`, besonders nach einem Seitenwechsel. Jedes `evaluate`, das auf ein Promise wartet, braucht eine eigene Zeitgrenze.
* **Datumsabhängige Erwartung:** `test_dein_jahr_default_block_is_the_old_block` erwartete fest „N“ (November) als laufenden Monat und scheiterte am 1. Dezember (3 Versuche, kein Wettlauf). Erwartungen zum „heute“ immer aus `date.today()` ableiten, nie als Konstante schreiben.

## Wartung

`tests/test_wartung.py` prüft die monatliche Wartung (`tools/wartung.py`, Workflow „Wartung“, `docs/WARTUNG.md`) ohne Netz: Versions- und Grenzlogik, Soll-Datei, Dienste-Liste mit Attrappe, Issue-Logik mit Attrappe, Trockenlauf, Eigenschaften des Workflows. Der Testkarte nach läuft er bei jeder Änderung an `tools/wartung*`.
* `test_komoot_ohne_konto_3127_1.py` – 3.127.1 ohne Komoot-Konto läuft die tägliche Aktualisierung weiter; Komoot-403 mit klarem Text.
* `test_betrachter_ansichten_31272.py` – 3.127.2 Betrachter holt Strecke/Wegpunkte (flug-gpx, ski-gpx, ski-pisten, wps), ändert nichts.
* `test_cast_3813.py::test_dlna_3128`, `tests/android/DlnaCheck.java` – 3.128.0 DLNA als zweiter Weg zum Fernseher (nur Android-App).
* `tests/android/DlnaCheck.java` – 3.129.0 Weitergabe der Fotos über das Gerät (Relais).
* `test_cast_3813.py::test_weitergabe_und_spiegeln_3130` – 3.130.0 Cast über das Gerät, „Bildschirm spiegeln“.
* `test_wanderfuehrer_3d_31330.py` und `…_ui.py` – 3.133.0 Buchtour in der 3D-Karte.
* `test_gpx_dateiname_31331.py` – 3.133.1 GPX-Download bei Namen mit fremden Schriftzeichen.
* `test_komoot_name_hochgeladen_31332.py` / `_ui.py` – 3.133.2 Bei Komoot umbenennen auch für hochgeladene lokale Touren.
* `test_komoot_test_31371.py` – 3.137.1 „Komoot-Test“ prüft nur Komoot-Touren.
* `test_wanderkarte_31360_ui.py` – 3.136.0 eigene Wanderkarte (Schlüssel je Gerät, dritte Kartenart).
* `test_kartenleiste_31350_ui.py` – 3.135.0 Karte: eine Leiste, Menüs, Ansicht Gebiete.
* `test_erscheinungsbild_31340.py` / `_ui.py` – 3.134.0 Erscheinungsbild Automatisch / Hell / Dunkel.
* `test_link_kennwort_31310.py` – 3.131.0 Kennwort für geteilte Links.
