# Wartung (monatlich)

Die Wartung **prüft nur und meldet**. Sie ändert keinen Code, setzt keine Versionsnummer und veröffentlicht nichts.

## Was läuft wann

| Was | Wann | Ergebnis |
|---|---|---|
| Workflow „Wartung“ (`.github/workflows/wartung.yml`, Skript `tools/wartung.py`) | am 2. jedes Monats um 04:41 UTC, auf Abruf (Actions → Wartung → Run workflow; Eingabe `issue` aus = nur Bericht in der Zusammenfassung) | Issue **„Wartung JJJJ-MM“** (Label `wartung`); ein offenes Issue des Monats wird aktualisiert, nicht doppelt angelegt |
| Dependabot (`.github/dependabot.yml`) | monatlich | Sammel-Pull-Requests „Wartung: …“ je Bereich (pip, Gradle, GitHub Actions), höchstens wenige offene |

Prüfungen des Skripts (jede einzeln abgesichert: ein fehlendes oder fehlerhaftes Werkzeug steht im Bericht und bricht den Lauf nicht ab):

1. **Sicherheitslücken:** `pip-audit` je `requirements*.txt`, `npm audit` (falls eine `package.json` mit Lock-Datei da ist), OSV-Abfrage für die Gradle-Abhängigkeiten.
2. **Veraltete Bibliotheken:** Python-Pakete gegen PyPI (festgenagelte Version, Obergrenze, die die neueste Version ausschließt, z. B. `opentelemetry-api<1.46`), Gradle-Abhängigkeiten aus den `build.gradle` gegen Maven Central und Google Maven.
3. **Android-Zielniveau:** `compileSdk`/`targetSdk`/`minSdk` aus `android/app/build.gradle` gegen `tools/wartung_soll.json`.
4. **Fremddienste:** leichte Anfragen (HEAD oder kleine GET, 10 s Zeitgrenze, eigener User-Agent) an die Dienste aus `tools/wartung_dienste.json` (Overpass-Server, Open-Meteo, Nominatim, Kachelserver, Höhenkacheln, GitHub-Releases).
5. **Testkarte:** Regelziele ohne Testdatei, Quelldateien ohne Zuordnung (lösen jedes Mal den vollen Lauf aus) und Testdateien, die nur im vollen Lauf laufen.

Lokal ohne Netz: `python tools/wartung.py --trocken` (Test: `tests/test_wartung.py`). Nur in der CI prüfbar: pip-audit/OSV/PyPI/Maven, die Erreichbarkeit der Dienste und das Anlegen des Issues.

## Dependabot-Pull-Requests behandeln

* Erst die Tests des Pull-Requests abwarten (grün), dann die Änderungen ansehen; **nie automatisch zusammenführen oder veröffentlichen**.
* Zusammenführen nach `main` löst keine Veröffentlichung aus (die gibt es nur über „Veröffentlichen“ mit neuer Versionsnummer). Wirkt sich eine Aktualisierung auf die App aus, Versionsnummer wie üblich erhöhen.
* **Android/Gradle-Updates immer mit Gerätetest** (APK aus dem Testbau auf dem Handy: Aufzeichnen, Karte, Cast, Sichern) vor dem Zusammenführen. Hauptversionssprünge (AGP, Kotlin, Google-Play-Dienste) einzeln und bewusst.
* Python-Updates: zusätzlich auf Hinweise im Issue achten (z. B. Obergrenzen in `requirements.txt`, die mit Absicht stehen).

## Soll-Datei pflegen (`tools/wartung_soll.json`)

Sie enthält die Google-Play-Vorgabe (`ziel_sdk_pflicht`, `frist`) und Empfehlungen (`ziel_sdk_empfohlen`, `compile_sdk_empfohlen`, `min_sdk_empfohlen`). Etwa im Sommer die aktuelle Vorgabe auf <https://developer.android.com/google/play/requirements/target-sdk> nachsehen, Werte anpassen und `stand` auf das Datum setzen; ist `stand` älter als 180 Tage, erinnert der Bericht daran. Die Vorgabe gilt nur für den Play Store; die APK über GitHub ist davon nicht betroffen.

Neue Fremddienste der App in `tools/wartung_dienste.json` eintragen (`name`, `url` mit https, `methode` GET oder HEAD, optional `ok` mit erlaubten Statuscodes).

## Sicherheit

Das Skript greift auf keine Geheimnisse zu (`gh` liest `GH_TOKEN` selbst), ruft nichts über die Shell auf, setzt Fremdtexte bereinigt in den Bericht und der Workflow hat nur `contents: read` und `issues: write`. Aktionen sind wie in den übrigen Workflows auf Hauptversionen festgelegt, `pip-audit` auf eine feste Version.
