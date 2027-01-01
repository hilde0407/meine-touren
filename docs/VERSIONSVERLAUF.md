# Versionsverlauf

Alle Versionen von **neu nach alt**, nach Versionsnummer sortiert (nicht alphabetisch). Ausführliche Beschreibungen der Versionen ab 3.7.2 stehen in [docs/versionen/](versionen/README.md); die Einträge hier fassen kurz zusammen. Ältere Versionen sind hier ausführlicher beschrieben. Aktuelle Übersicht in der [README](../README.md).

## Version 3.140.0 – Wanderführer sperren

- Rother-Bücher sind von selbst, andere einmalig von Hand gesperrt: nicht in der Wanderführer-Datei, kein Buchtext im PDF.

## Version 3.139.1 – Wanderführer: Region Ostsee

- Wanderführer „Nach Region ordnen“ kennt jetzt die **Ostsee** (aus dem Buchnamen, z. B. Rügen oder Usedom, oder aus der Lage der Touren).

## Version 3.139.0 – Bedienung geordnet und vereinheitlicht

- **„Mehr“ am Handy** ist eine geordnete Liste mit Erklärzeile (Unterwegs, Rückblick, Daten, Konto & Verwaltung). Neu darin: **Tour planen**, **Wanderführer**, **Ausrüstung** und die **Sprache** (vorher oben in der Kopfzeile).
- „Darstellung“ (Automatisch / Handy / Computer) heißt jetzt **Oberfläche für**, damit es nicht mit dem **Erscheinungsbild** (hell/dunkel) verwechselt wird.
- **Ausrüstung** hat eine eigene Seite; **Wetter** steht unter Statistik › Leistung. „Orte“ zeigt nur noch Orte.
- Tour bearbeiten: **Höhe korrigieren …** steht nur noch einmal im Menü (bei Bedarf fragt die App nach der Quelle). **Hochladen …** liegt bei „Teilen & Export“.
- Verwaltung: **Neue Version prüfen** nur noch einmal; Verbindungsfehler in Worten. „Standard wiederherstellen“ bei den Geräten steht unten.
- Statistik › Leistung: dasselbe Sportart-Feld wie in Tourenliste und „Zahlen“.
- Karte am Handy: „Filter & Ebenen“ öffnet ein Blatt statt mehrerer Kästen.
- Behoben: Am Handy waren „Diashow“ (Tour ohne Fotos) und „Gebiet ansehen“ sichtbar, obwohl sie ausgeblendet sein sollten. „Reise erstellen“ steht wieder unter einer Überschrift.

## Version 3.138.0 – Zufalls-Diashow in der Reise

- In der Ansicht einer Reise (oder Mehrtagestour) gibt es bei den Fotos neben „Diashow starten“ den Knopf **Zufalls-Diashow**: nur die Fotos dieser Reise, in zufälliger Reihenfolge.

## Version 3.137.1 – Komoot-Test

- Behoben: „Komoot-Test“ meldete „HTTP 404“, wenn die neueste Tour nur lokal vorhanden war. Er prüft jetzt nur Touren von Komoot.

## Version 3.137.0 – Flughöhe passt zum Gelände

Der 3D-Flug eines Gleitschirmflugs beginnt und endet jetzt am Boden.

- Die aufgezeichnete Höhe wird an Start- und Landeplatz auf das Gelände abgeglichen (wie in der App „Flugbuch“). Höhe über Meer, Höhe über Grund und das Höhenprofil stimmen dadurch.
- Einzelne GPS-Ausreißer werden geglättet.
- Unten auf der Flug-Seite steht, um wie viele Meter abgeglichen wurde. Die gespeicherte Strecke bleibt unverändert.

## Version 3.136.0 – Eigene Wanderkarte

Du kannst jetzt eine eigene Wanderkarte einbinden.

- Unter „Mehr“ bzw. „Konto & Freigaben“ gibt es den Knopf „Eigene Wanderkarte …“.
- Zur Wahl stehen Thunderforest Outdoors und MapTiler Outdoor (je mit deinem eigenen Schlüssel) sowie IGN Plan für Frankreich und La Réunion (ohne Schlüssel).
- Die Karte erscheint danach unter „Kartenart“ als „Wanderkarte“.
- Schlüssel und Wahl gelten nur auf dem jeweiligen Gerät. Die Kacheln kommen direkt vom Anbieter und werden nicht offline gespeichert; die 3D-Karte nutzt sie nicht.

## Version 3.135.0 – Karte mit einer Leiste, Gebiete als Ansicht der Karte

Die Karte ist aufgeräumt, die Gebiete gehören jetzt dazu.

- Statt vieler einzelner Kästen gibt es oben eine Leiste: Touren oder Gebiete, Zeit, Sportarten, Anzeige (Strecken, Heatmap, Fotos).
- Zoom, Kartenart und Standort stehen rechts, „Touren im Ausschnitt“ unten.
- Unter „Gebiete“ zeigt die Karte deine Gebiete als Liste: ein Tipp zoomt hin, der Pfeil öffnet die Gebietsseite.
- Der Menüpunkt „Gebiete“ entfällt. Die vollständige Übersicht mit Zahlen und eigenen Gebieten erreichst du unten in der Liste.

## Version 3.134.0 – Erscheinungsbild wählen: Automatisch, Hell oder Dunkel

- Neue Auswahl „Erscheinungsbild“ (je Gerät). Der helle Modus war schon da, ließ sich aber nicht fest wählen.

## Version 3.133.2 – Umbenennen bei Komoot auch für hochgeladene Touren

- Der Schalter „auch bei Komoot umbenennen“ erscheint auch bei lokal gespeicherten, hochgeladenen Touren.

## Version 3.133.1 – GPX-Download bei Tournamen mit fremden Schriftzeichen

Der Download brach mit Serverfehler 500 ab; jetzt steht der Name korrekt kodiert in der Antwort.

## Version 3.133.0 – Buchtouren in der 3D-Karte

- Im Wanderführer zeigt das Symbol „3D“ die Strecke einer Buchtour im Gelände.

## Version 3.132.0 – Wanderführer ordnen sich selbst

- Jedes erkannte Buch bekommt einen Ordner, kleinere Gebiete in Großräumen; neue Gebiete (u. a. Rhein/Taunus, Pfalz, Frankreich, Peloponnes).
- Neue Bücher werden beim Öffnen der Seite einsortiert, mit „Rückgängig“.

## Version 3.131.0 – Kennwort für geteilte Links

- Unter „Freigegebene Links“ lässt sich für jeden Link freiwillig ein Kennwort setzen.

## Version 3.130.0 – Alle Wege zum Fernseher

- Auch Google Cast läuft in der Android-App über das Gerät und geht damit außerhalb des Heimnetzes.
- Neu in der Fernseher-Liste: „Bildschirm spiegeln …“.

## Version 3.129.0 – Fernseher außerhalb des Heimnetzes (DLNA)

- Bei DLNA holt das Gerät die Fotos vom Server und reicht sie an den Fernseher weiter. Damit geht das Streamen auch bei Verwandten, wo der Fernseher den Server nicht erreicht.

## Version 3.128.2 – Fernseher-Streaming mit „nur ansehen“

- „Auf Fernseher streamen“ funktioniert jetzt auch mit einem Zugang, der nur ansehen darf (vorher Fehler 403).

## Version 3.128.1 – DLNA: keine falsche Fehlermeldung mehr

- Bei DLNA-Streaming erscheint die Meldung „Der Fernseher kann die Fotos nicht laden“ nicht mehr, wenn die Fotos am Fernseher ankommen.

## Version 3.128.0 – Diashow per DLNA auf den Fernseher (Android-App)

- Der Knopf „Auf Fernseher streamen“ findet jetzt auch Fernseher ohne Google Cast per DLNA/UPnP (zum Beispiel Samsung), neben Google Cast.

## Version 3.127.2 – Tagesübersicht, Flug und Ski mit Nur-ansehen-Zugang

- Betrachter-Konten können die Tagesübersicht, die Flug- und die Ski-Ansicht wieder öffnen (die Strecke wurde mit „Dieser Zugang darf nur ansehen“ abgelehnt).

## Version 3.127.1 – Tägliche Aktualisierung ohne Komoot-Konto

- Ohne Komoot-Konto überspringt die tägliche Aktualisierung nur Touren und Strecken, der Rest läuft weiter; Komoot-Fehler 403 hat einen eigenen, klaren Text.

## Version 3.127.0 – Datenpflege: „Nicht mehr anzeigen“ statt „Ausblenden“

- In „Unplausible Touren“ ersetzt **Nicht mehr anzeigen** das „Ausblenden“: Die Tour bleibt sichtbar, ihre Fotos bleiben zugeordnet, sie wird nicht mehr gemeldet (dauerhaft). Rückweg: Werkzeuge → „Nicht mehr angezeigt“ → „Wieder anzeigen“. Ausblenden einer Tour mit Fotos fragt zuerst; „Fotos ohne Tour“ nennt, wie viele zu ausgeblendeten Touren gehören.

## Version 3.126.2 – Fehlerbehebung: Datenpflege-Hinweis „Fahrt-Tempo“ nur bei echten Fahrten

- In „Unplausible Touren“ stand bei Touren ohne Fahrt trotzdem „n Abschnitte mit Fahrt-Tempo (Seilbahn, Bus, Auto?)“. Jetzt zählt diese Zeile nur sichere Fahrten; schnelle Abschnitte, die keine Fahrt sind, heißen „n schneller Abschnitt (vermutlich keine Fahrt)“ (viersprachig).

## Version 3.126.1 – Fehlerbehebung: Fahrt-Erkennung meldet weniger falsch

- „Fahrt“ gilt nur noch für sichere Fälle: Ø mindestens 1,7 × Dauertempo-Grenze (Wandern 20, Laufen 37, Rad 85 km/h), mitten im Track mindestens 1,5 km und 4 Minuten, am Ende/Anfang mindestens 0,8 km und 90 s, mindestens 8 Punkte, kein Sprung. Kürzere oder langsamere Abschnitte bleiben im Dialog „Track korrigieren“ als nicht vorgewählte Kandidaten („langsam/kurz – vermutlich keine Fahrt“) und zählen in der Datenpflege nicht. Ein Abschnitt hat nie Ø unter der Grenze. Neue Prüfung nach dem Update (Cache-Kennung).

## Version 3.126.0 – Datenpflege: Fahrt am Track finden und abschneiden

- „Unplausible Touren“ zählt auch Touren mit einer Fahrt am Track (Auto, Bus; nach der Wanderung nicht beendet). Ansehen: Zeile mit Länge, Beginn, Tempo und Wertung; **Fahrt abschneiden** nur eindeutig am Ende/Anfang; **Alles Sinnvolle beheben** kürzt nur diese, nie in der Mitte; Original bleibt, Rückgängig möglich. Keine neue Kennzahl.

## Version 3.125.1 – Fehlerbehebung: Akku, Ortung nur auf Wunsch

- Seite „Aufzeichnen“ (bereit): keine dauerhafte Ortung des Browsers mehr beim Öffnen; **GPS prüfen** (höchstens 2 Minuten, endet bei Seitenwechsel/Hintergrund/Start) und Schalter **GPS beim Öffnen vorwärmen** (Standard aus). Karte „Mein Standort“ endet bei Seitenwechsel, Hintergrund und nach 10 Minuten. Takte (Aufzeichnung, Verwaltung, Offline-Hinweis, Live-Abfrage der Karte) ruhen bei unsichtbarer Seite.

## Version 3.125.0 – Track korrigieren: Lücke, Ende kürzen, Stück entfernen

- Fahrt in der Mitte: Lücke statt gerader Linie (GPX mit zweitem Teilstück, Karte, Höhenprofil, PDF ohne Verbindung, keine Strecke über die Lücke). Reicht die Fahrt bis zum Ende (Parkplatz danach) oder beginnt sie am Anfang, wird der Track gekürzt (Tourende bzw. Start und Dauer passen sich an). Neu im Dialog: **Stück entfernen …** (Ende, Anfang oder Mitte, Regler und Karte, mehrere Stücke, Rückfrage, Original bleibt, wiederherstellbar).

## Version 3.124.0 – Track korrigieren: Fahrt auch aus dem Track entfernen

- Dialog „Track korrigieren“: je angehakter Fahrt der Schalter **Auch aus dem Track entfernen** (Standard an; für die Seilbahn aus). Die Punkte zwischen Einstieg und Ausstieg verschwinden aus GPX-Datei und Karte (gerade Linie an der Lücke, Zeiten unverändert); Strecke und Dauer ohne Doppelabzug, Aufstieg aus dem verbleibenden Track, Puls bleibt, Original wiederherstellbar. Hinweis auf der Tourseite auch bei reinen Fahrten.

## Version 3.123.0 – Doppelte Touren zusammenführen

- Mögliche doppelte Touren (Daten & Pflege): je Tour **Behalten …** neben „Löschen …“. Das Blatt „Dieselbe Tour zusammenführen“ zeigt in Zahlen, was übernommen wird (Notiz, fest zugeordnete Fotos, Videos, Wegpunkte, Schlagwörter, Bewertung, Sicherheit, Ausrüstung, Planung/Buchtour, Freigabe-Links, Reisen); Nichts Vorhandenes wird überschrieben. Die andere Tour liegt danach unter „Zuletzt gelöscht“.

## Version 3.122.0 – Ski-Ansicht: Darstellung „Satellit“

- Darstellung der Ski-Tagesübersicht: **Schnee, Kartenbild, Satellit** (Quelle „© Esri, Maxar, Earthstar“), gleiche hohe Auflösung und gleicher Rückfall auf das Kartenbild wie in der Tagesübersicht; Bild und Video zum Teilen nennen die Quelle.

## Version 3.121.0 – Tagesübersicht: Darstellung „Satellit“

- Darstellung der Tagesübersicht: **Sommer, Winter, Kartenbild, Satellit** (Satellitenbild von Esri auf dem Gelände, Quelle „© Esri, Maxar, Earthstar“).
- Hohe Auflösung: bis 256 Kacheln, Stufe bis 19 (kleine Touren feiner, Gerätegrenze der Textur beachtet); Rückfall auf das Kartenbild mit Meldung, wenn das Satellitenbild fehlt.

## Version 3.120.3 – Fehlerbehebung: Knöpfe „Diagnose“ und „Gitter zeigen“ entfernt, kleine Darstellungsfehler

- Tagesübersicht: die Knöpfe „Diagnose“ und „Gitter zeigen“ entfallen; die Geländekorrektur (Alpha, dünne Gräben, Saum, Linien) bleibt unverändert.
- Höhenprofil: die Höhenachse wird ab 1000 m nicht mehr abgeschnitten.
- Kopfzeile: Suchfeld und „Statistik“ überlappen bei langem Benutzernamen nicht mehr (1280 px).
- Tourenliste am Handy: der Pfeil der gebündelten Zeile überdeckt „5 Fotos“ nicht mehr.
- Jahresrückblick: Touren ohne Foto zeigen ihre Strecke statt eines leeren Rahmens.

## Version 3.120.2 – 3D-Gelände: Saum, teiltransparente Pixel, dünne Gräben, Diagnose

- 3D-Gelände: das grobe Umgebungsnetz überlappt das feine nicht mehr, ein Saum schließt Höhe und Karte an; Höhenpixel mit Alpha unter 255 und dünne Gräben/Rippen werden ersetzt.
- Tagesübersicht: Diagnose mit mehr Angaben, Knopf „Gitter zeigen“.

## Version 3.120.1 – Linien im 3D-Gelände, Diagnose, Update doppelt

- 3D-Gelände: gerade Linien im Höhenmodell (Stufe oder Spitze über die ganze Länge einer Pixelspalte/-zeile, auch mitten in einer Kachel) werden erkannt und abgebaut; Knopf „Diagnose“ unter der Tagesübersicht kopiert die Messwerte des Geländes (ohne Orte).
- Verwaltung → Updates: ein zweites Auslösen des Updates überschreibt den Erfolg nicht mehr mit einem Fehler; die rote Meldung verschwindet, sobald die Version installiert ist.

## Version 3.120.0 – Papierkorb „Zuletzt gelöscht“

- Löschen einer Tour (Tourseite, Daten & Pflege) legt sie 30 Tage in einen Papierkorb: samt Strecke, Notiz, Bewertung, Schlagwörtern und allen Verknüpfungen; „Wiederherstellen“ bringt sie mit derselben Kennung zurück. Meldung „Tour gelöscht · Rückgängig“. Liste unter Verwaltung → Sicherung & Zugang → „Zuletzt gelöscht“ mit „Endgültig löschen …“ und „Papierkorb leeren …“. Der Knopf „Sicherung prüfen …“ heißt „Vorschau und Zurückspielen …“. Einzelheiten: docs/versionen/3.120.0.md.

## Version 3.119.1 – Nähte im 3D-Gelände

- Tagesübersicht/3D-Karte: Sprünge im Gelände (Wand, Knick der Karte) an den Grenzen der Höhenkacheln und am Rand des feinen Netzes werden ausgeglichen; eine fehlende Höhenkachel bricht das Gelände nicht mehr ab. Nur mit künstlichen Kacheln geprüft, nicht mit echten. Einzelheiten: docs/versionen/3.119.1.md.

## Version 3.119.0 – Wanderführer: Nach Region ordnen, Titelbild bleibt

- „Nach Region ordnen …“ (Vorschau, Ordnen, Rückgängig, Zurücknehmen) mit den Regeln des Tourentagebuchs; das Titelbild eines Buchs wird nur ersetzt, nie entfernt (kein „Titelbild entfernen“ mehr). Einzelheiten: docs/versionen/3.119.0.md.

## Version 3.118.1 – Politur: „Kartenbild“

- Die Gelände-Auswahl „Darstellung“ in Ski und Tagesübersicht heißt „Kartenbild“ (vorher „Karte“), wie im Tourentagebuch; Kennungen und gespeicherte Werte unverändert. Einzelheiten: docs/versionen/3.118.1.md.

## Version 3.118.0 – Bedienkonzept: offene Punkte

- „Darstellung“, Startseite der App und Filter der Freigegebenen Links sind Chip-Reihen (gewählt: gelb mit Haken) statt gelber Knöpfe.
- Die Versionsnummer steht in der Verwaltung nur noch in der Karte „Updates“; 3D-Leiste bei Flug 44 px wie bei Ski und Tagesübersicht; „Diashow-Link“ heißt „Diashow-Link kopieren“. Einzelheiten: docs/versionen/3.118.0.md.

## Version 3.117.0 – Bedienkonzept: Schalter speichern sofort

- Schalter der Verwaltung speichern sofort (nur sich selbst, Meldung „Einstellung gespeichert“); „Einstellungen speichern“ bleibt für Textfelder.
- „Wegen folgen“ in der Planung ist ein Schiebeschalter; „Freigegebene Links“ steht in Verwaltung → Sicherung & Zugang; „Jetzt sichern“ im Zustand ist umrandet.
- Punkte im Puls-Diagramm haben eine große Tippfläche; Kennzahlen der Tagesübersicht und des Skitags am Handy dreispaltig; Knöpfe der 3D-Ansicht bei Ski und Tagesübersicht 44 px; Hilfetext der Planung 13 px. Einzelheiten: docs/versionen/3.117.0.md.

## Version 3.116.1 – Leistenfarbe oben

- Android-App: Statusleiste und unterer Rand übernehmen die Farbe der Kopfzeile (hell/dunkel). Einzelheiten: docs/versionen/3.116.1.md.

## Version 3.116.0 – Android-Zielniveau 36

- Android-App: compileSdk/targetSdk 36, Rand-zu-Rand-Rahmen, Zurück-Rückruf, neue Bauwerkzeuge. Einzelheiten: docs/versionen/3.116.0.md.

## Version 3.115.1 – Ø Tempo durch Bewegungszeit, kürzerer Kopf von Ski und Tagesübersicht

- „Ø Tempo“ ist überall Strecke durch **Bewegungszeit** (wie im Tourentagebuch), nicht mehr durch die Dauer: Tourseite, Tourblatt, PDF, Bausteine, Statistik, Ähnliche Touren, Rückblick, Bestwerte, Rekorde, eigene Kennzahl, Datenpflege. Neu `app/bewegung.py` (Zwischenspeicher je Tour, nichts in der Datenbank). Test `test_tempo_3151.py`.
- Kopf der Ski-Seite: Abfahrten, Abstieg, Höchste Geschwindigkeit; Kopf der Tagesübersicht: Etappen, Pausen, Höchste Geschwindigkeit (Rest in Tagesbilanz bzw. Tourbilanz).

## Version 3.115.0 – Ein Wort je Sache, Rückfrage beim Leeren, Bausteine zusammengelegt

- „Ø Tempo“ und „Höchster Punkt“ überall in vier Sprachen; Planung „Leeren“ fragt nach; Menü „Ansehen“ mit Flug, Ski, Tagesübersicht, 3D-Strecke (nur dort).
- Zustand zeigt „Touren ohne gespeicherte Strecke“ nicht mehr doppelt (Datenpflege).
- Bausteine zusammengelegt: „Steigung und Tempo“, „Rang“, „Frühere Touren“; alte Ansichten, Sicherungen und Codes werden übersetzt. Leitfaden Regeln 50 bis 53. Test `test_zusammenlegung_3150.py`.

## Version 3.113.2 – Bedienkonzept-Prüfung (Politur)

- Einheitliche Wörter nach dem Leitfaden: Rücksprünge nennen das Ziel („‹ Zurück zur Tour“, „‹ Alle Gebiete“), Dateien heißen überall „exportieren“ (Planung, Tourblatt, Reiseblatt), „importiere eine GPX-Datei“, „Teilen nicht möglich: …“; Zustand „Touren ohne gespeicherte Strecke“ wie in der Datenpflege.
- Tippflächen: Lawinenwarnstufe, Sterne, Kontrollkästchen in Zeilen; Hinweis der Planung in voller Breite; Sicherungsdatei läuft bei großer Schrift nicht über den Rand; Symbolknöpfe mit `aria-label`; Blatt „Mehr“ mit „Schließen“.
- 23 fehlende Übersetzungen (EN/FR/ES) ergänzt; Leitfaden Regeln 45 bis 49. Test `test_bedienkonzept_3132.py`.

## Version 3.113.1 – Sicherheit: Brücke der Android-App nur für eigene Seiten

- Härtung zu MT-06: Fremde oberste Seiten bekommen keine Brücke (Abnehmen, Sperre, Wiederanbringen), fremde Unterframes werden nicht geladen, Links an andere Apps nur mit Web-/mailto-/tel-/geo-/sms-Adressen, Seiten ohne `<iframe>`: CSP `frame-src 'none'`, `frame-ancestors 'none'`, `X-Frame-Options: DENY`.

## Version 3.113.0 – Baustein „Letzter Skitag“

- Neuer Baustein der Übersicht: Titel und Datum des jüngsten Skitags (Ski alpin, höchstens 12 Monate alt), Abfahrten, Abstieg, Höchste Geschwindigkeit, Dauer und eine schmale Zeitverteilungs-Leiste; Antippen öffnet die Ski-Seite. Ohne Skitag unsichtbar.

## Version 3.112.6 – Video-Export robuster

- Das Video der Ski-Übersicht wird auch auf langsamen Geräten nicht mehr leer; zusätzliche Bilder und ein ausdrückliches Anfordern der Daten am Ende.

## Version 3.112.5 – Sicherheit: Größengrenzen, XML ohne Entitäten

- Größengrenzen für Datei-Import, Foto-Upload, Foto-Auslesen, JSON-Anfragen und `/api/dl` (413 mit „<Vorgang> nicht möglich: Datei zu groß (höchstens N MB)“); Prüfung vor dem Einlesen.
- Wanderführer-GPX und Wegpunkte werden mit `defusedxml` gelesen (neue Abhängigkeit); Entitäten-Bomben und externe Entitäten werden abgelehnt.

## Version 3.112.4 – Pistennamen: Abfrage leichter

- Overpass-Abfrage mit 25 s Rechenzeit, zwei weitere Spiegel, drei Runden; bei „keine JSON-Antwort“ steht der Antwortanfang in der Ursache.

## Version 3.112.3 – Eigener Release-Schlüssel

- Die APK wird mit einem eigenen Release-Schlüssel signiert (GitHub-Geheimnisse); der Build prüft das Zertifikat und bricht auf `main` ohne die Geheimnisse ab. Einmal deinstallieren und neu installieren.

## Version 3.112.2 – Pistennamen robuster

- Bei Störung zeigt die Ski-Ansicht die Ursache (HTTP-Status, Zeitüberschreitung, SSLError je Server); „Neu laden“ ignoriert die Ruhezeit.
- Overpass: vier Spiegel, Wiederholung bei 429/502/503/504, Antwort 200 mit „remark“ zählt als Fehler; leere Ergebnisse nur einen Tag gemerkt; Fehlermeldung nicht mehr zu „Ortssuche nicht erreichbar“ umgeschrieben.

## Version 3.112.1 – Sicherheitsprüfung 2026-12

- GPX/TCX in linearer Zeit gelesen (vorher blockierten 230 KB den Server rund 20 s), ungültige Zahlen (NaN, Unendlich, außerhalb des Bereichs) verworfen, gzip-Daten nur mit Obergrenze entpackt, Dateigrenzen beim Import.
- SSRF: Routing-Test und Routing-/Cast-Adresse nur für Administratoren, Zielprüfung ohne Weiterleitungen; Kacheln ohne Anmeldung nur aus Freigabeseiten, mit Kontingenten und Aufräumen beim Schreiben; Selbstupdate nur mit passender SHA-256-Prüfsumme.
- Android: Serveradresse wird nach Schema, Host und Port verglichen (nicht mehr als Präfix); Teilen-Ziel nur `content:`.

## Version 3.112.0 – Tagesübersicht für Wandern, Rad und andere Touren; Gerätecheck

- Neue Seite „Tagesübersicht“ (`#/tour/<id>/uebersicht`): 3D-Gelände im Sommer-, Winter- oder Kartenlook, Linie mit Schatten, Färben nach Tempo, Steigung, Höhe oder Tageszeit, Etappen (geteilt bei Pausen, Gipfeln, Wendepunkten und Tagen) mit Nummern, Höchster Punkt und Pausen, Etappenliste mit Balken, Wertekarte mit Höhenprofil.
- Gerätecheck (nur im Entwicklermodus): WebGL, Bildrate in einer 3D-Testszene, Gerät, Fehler, Browser, Verbindung, Speicher; Ampel und „Ergebnis kopieren“ ohne persönliche Daten.

## Version 3.111.0 – Ski: Pistennamen, Bild und Video zum Teilen, Zeitverteilung

- Namen und Pistenfarben der Pisten und Lifte aus OpenStreetMap (Schalter, Standard an; Ergebnis in der Tour gespeichert; ohne Treffer oder Netz bleibt es bei Abfahrt 5 und L1).
- **Als Bild teilen …**: Standbild der Tagesübersicht (1080 × 1350 oder 1080 × 1080) mit Titel, Datum, Kennzahlen, Zeitverteilung, Legende und Quellenhinweis; Video (13 s Kamerafahrt) nur, wo der Browser es kann.
- Abschnitt **Zeitverteilung** (Piste, Lift, Warten am Lift, Pausen, Aufstieg zu Fuß, Übriges) mit Tageszeitleiste; Lücken ohne Aufzeichnung über 10 Minuten sind Pausen, kein Lift.

## Version 3.110.0 – Ski: nur noch die Tagesübersicht, neu gestaltet

- Tagesfilm und „Einzelne Abfahrt“ (Echtzeit mit Skifahrer, Sessel, Kabine) sind ganz entfernt.
- Tagesübersicht: Winterlook ohne Streifen, Startansicht passt alle Abfahrten und Lifte ins Bild, Linien mit Schatten, Färben nach Tempo, Gefälle oder Tageszeit, Start- und Zielnummern, Lifte mit Nummer, Verdecktes abgedunkelt.
- Abfahrtsliste mit Tempo-Balken; Antippen hebt hervor und die Kamera fliegt hin; Wertekarte mit Höhenprofil.
- Gefälle nur über Stücke von mindestens 100 m, Ausreißer über 80 % zählen nicht (steilstes Gefälle am Ischgl-Track vorher 83 %, jetzt 57 %).

## Version 3.109.0 – Ski: Tagesübersicht und Tagesfilm

- Neue Reiter **Tagesübersicht** (Standard), **Tagesfilm** und **Einzelne Abfahrt** (bisherige Echtzeit-Ansicht).
- Übersicht: ganzer Tag im Gelände, Abfahrten nach Geschwindigkeit, Lifte dünn mit Stützen; Antippen einer Abfahrt hebt sie hervor und zeigt Geschwindigkeit, Höhe, Gefälle, Länge, Dauer.
- Film: 45 bis 60 s Zeitraffer (Titel, bis zu fünf Highlights, Lifte als Schwenk, Tagesbilanz) mit fester Einblendung und Höhenprofil; Abspielen, Vor/Zurück, Zeitleiste, Vollbild.

## Version 3.108.1 – Ski-3D als Skifahrt am Boden

- Gelände als **Schneelandschaft** (Hillshade, Fels an steilen Flanken, Himmelsverlauf, Nachtwinter), Schalter **Darstellung** Schnee/Karte.
- **Kamera nie im oder hinter dem Gelände** in allen Kameras (Höhe über Grund und freie Sichtlinie zum Skifahrer).
- Skifahrer **am Boden** (Neigung nach Gelände, Kurvenlage, Hocke), Kameras bodennah; Lifte als **Liftfahrt** im Sessel oder in der Gondel mit Seil und Stützen.

## Version 3.108.0 – Ski Alpin: eigene Ansicht für Skitage

- Neue Seite **Ski** (`#/tour/<id>/ski`) und Karte „Ski“ auf der Tourseite, nur bei Sportart Ski alpin (auch in einer Liste); ohne Zeit oder Höhe „Keine Skidaten“ mit Grund.
- Der Tag wird in **Abfahrten, Lifte, Pausen** zerlegt (Glättung, Mindestdauer und -abstieg, Hysterese, Rauschen und Lücken); je Abfahrt Höchst- und Durchschnittsgeschwindigkeit, Strecke, Abstieg, mittleres und steilstes Gefälle in % und °.
- Karte und 3D mit farbigen Abfahrten (Gefälle grün/blau/rot/schwarz mit Form und Linienbreite, Geschwindigkeit, Abfahrt), Lifte grau gestrichelt; Liste der Abfahrten (Antippen springt in Karte und 3D); Tagesbilanz und Liftliste.
- 3D-Abfahrten mit Kameras Umkreisen, Verfolger, Skifahrer-Sicht, Kino (gezeichneter Skifahrer), Tempo-Regler und Vollbild; dieselben Bausteine wie der 3D-Flug.

## Version 3.107.0 – Gleitschirm: 3D-Flug wie in der App „Flugbuch“

- Mehr Landschaft: neben dem feinen Netz im Fluggebiet eine deutlich größere, gröbere Umgebung mit Nebel; Boden mit Mipmaps und scharfen Bodenbildern (Stufe 17/18), die dem Piloten folgen.
- Kamera Umkreisen wie in Flugbuch; neu **Kino** (wechselnde Einstellungen, Tipp wechselt, gezeichneter Gleitschirm); Knöpfe „Gelände stärker/weniger überhöhen“.
- Vollbild mit Browser-Schnittstelle (Ersatzebene auf dem iPhone), Bedienung über dem Bild mit Ein/Aus per Tipp; Zurück und Escape verlassen zuerst das Vollbild.
- Kachel-Zwischenspeicher: höchste Stufe je Anbieter, Abrufgrenze 1200 je Minute.

## Version 3.106.0 – Gleitschirm: Tempo-Schnellwahl, 3D-Strecke sichtbar, keine Höhenkorrektur aus dem Gelände

- Im Tempo-Regler der Flug-Seite ist immer die nächstliegende Stufe (15×/60×/240×) markiert, auch zwischen den Stufen.
- Auf Gleitschirm-Touren steht in der Karte „Flug“ ein sichtbarer Knopf „3D-Strecke“ (vorher nur im Menü „Ansehen“).
- Bei Gleitschirmflügen gilt die gemessene Flughöhe: keine Höhenkorrektur aus dem Geländemodell mehr (Tourseite zeigt einen Hinweis statt des Knopfes, Sammelkorrekturen und Datenpflege nehmen solche Touren nicht mehr auf, Server antwortet mit 409 und Grund); die Höhe aus der Uhr und „Original wiederherstellen“ bleiben möglich.

## Version 3.105.7 – Layoutsprung auf der Tourseite behoben

- Der Einstieg „Auswertung dieser Tour“ über den Fotos erschien erst, wenn die Kurzaussagen eintrafen, und wuchs in mehreren Schritten (211 bis 400 px am Handy): alles darunter, auch der Foto-Streifen, sprang mit. Sein Platz steht jetzt von Anfang an; das war auch die Ursache des zufällig scheiternden Tests zum Foto-Streifen. Neuer Test mit absichtlich verzögerten Antworten.

## Version 3.105.6 – Dialog „Tournamen angleichen“ repariert, Doppelte nur bei Zeitüberlappung

- Seit 3.103.0 war der Dialog „Tournamen angleichen“ (und „Protokoll der Tournamen“) zerlegt: Der Notiz-Knopf an Buchtouren trug denselben Klassennamen wie der Dialoginhalt. Der Knopf heißt jetzt anders, die Dialoge sind wieder normal gesetzt; neuer Test dazu.
- „Mögliche doppelte Touren“ meldet nur noch Paare, deren Zeiträume sich überlappen; mehrere Gleitschirmflüge (oder Runden) nacheinander am selben Tag gelten nicht mehr als doppelt.

## Version 3.105.5 – Flug-Seite: Pilotensicht und stufenloses Tempo

- Neue Kamera **Pilotensicht** neben Umkreisen und Verfolger (nur im Gelände): Auge am Gleitschirm, Blick in Flugrichtung, Kurs aus den Messpunkten geglättet, dezentes Neigen (Sinken/Steigen) und Rollen in Kurven, Umschauen per Ziehen. Die Wahl wird gemerkt, Vorgabe bleibt Umkreisen.
- **Tempo** als Regler von Echtzeit (1×) bis 480× (logarithmisch) mit Faktor-Anzeige und Schnellwahl 15×/60×/240×; bleibt bei Kamerawechsel, Pause und Neustart erhalten und wird gemerkt. Die allgemeine „3D-Strecke“ ist unverändert.

## Version 3.105.4 – Namen passend zur Sportart

- „Sportart ändern“ (einzeln und „Läufe von der Uhr“) tauscht in einem automatischen Standardnamen lokaler Touren das Wort („Wanderung 19.05.2024 08:57“ → „Gleitschirmflug 19.05.2024 08:57“); eigene Namen und Komoot-Touren bleiben. Der Umbenennen-Dialog schlägt das Wort der Sportart aus dem Katalog vor (vorher „Tour“ bei Gleitschirm, Klettern, Reiten …).
- Daten & Pflege: „Noch mit Standardname“ nennt „n Namen passen nicht zur Sportart“, mit Anpassen je Tour, Beheben und Rückgängig.

## Version 3.105.3 – Datenpflege: Strecke aus der Original-GPX wiederherstellen

- Fehlt einer lokalen Tour nur die Anzeige-Strecke, wird sie ohne Netz aus der Original-GPX neu aufgebaut: beim Öffnen, beim GPX-Export, bei „Höhe korrigieren“ und vor dem Zählen in der Datenpflege („n Strecken aus der Original-GPX wiederhergestellt“). „Touren ohne gespeicherte Strecke“ zählt nur noch Touren ohne Strecke und ohne Original-GPX, mit Hilfetext je Fall.
- Ursache: Der Abgleich mit Komoot verwarf die Höhenkorrektur und löschte die Anzeige-Strecke lokaler Touren. Am Handy: keine Leerlücke in der Datenpflege, „Wieder anzeigen“ bleibt über dem Aufzeichnen-Knopf erreichbar.

## Version 3.105.2 – Der allgemeine „3D-Flug“ heißt „3D-Strecke“

- Die 3D-Ansicht der Strecke im Gelände, die für alle Sportarten gilt (Knopf auf der Tourseite, Menü „Ansehen“, „3D-Strecke über alles“, Baustein „3D-Strecke und Offline-Karte“, Bedienfeld und Meldungen), heißt jetzt **3D-Strecke** (EN „3D route“, FR „Parcours 3D“, ES „Ruta 3D“); das Wort „Flug“ steht dort nicht mehr („Kamerahöhe“, „Ansicht vereinfacht“). **3D-Flug** heißt nur noch die Ansicht in der Flug-Seite der Gleitschirmflüge.
- Bei Gleitschirm-Touren bleibt die Karte **Flug** der Haupteintrag, die **3D-Strecke** der kleine Zweitknopf; kein neuer Menüpunkt. Route `#/flight/<id>`, Dateinamen, CSS-Klassen und API bleiben (Links gelten weiter); gespeicherte Layouts nutzen die Baustein-ID `flug`, keine Migration nötig.

## Version 3.105.1 – Fehlerbehebung Datenpflege: „Auffällige Höhe“ kehrte immer wieder

- „Auffällige Höhe“ und „n Vorschläge“ zählen nur noch Behebbares; getrennt „n nicht automatisch behebbar“ mit **Grund je Tour** in „Ansehen“, dazu **Als geprüft markieren** (rückgängig) und **Noch einmal versuchen**; der Lauf meldet und protokolliert, was nicht ging
- Gleitschirmflüge sind nie „Auffällige Höhe“; eine Höhenkorrektur geht beim Komoot-Abgleich nicht mehr verloren (nach Ausreißer-Korrektur wurde sie verworfen)
- Neu: `POST /api/datenpflege/hoehe/{id}/versuchen`, `POST/DELETE …/geprueft`; additive Tabelle `datenpflege_hoehe`

## Version 3.105.0 – Gleitschirm: Flug-Ansicht

- Neu: Seite **Flug** (`#/tour/<id>/flug`) für Touren mit Sportart Gleitschirm und Zeit/Höhe im GPX, erreichbar über die Karte **Flug** auf der Tourseite: Flugdaten, Thermiken (Antippen springt zum Zeitpunkt), Höhenprofil mit Steigfarben, 3D-Flug (Abspielen, Zeitregler, Tempo, Drehen, Zoomen, Vollbild), Wertung und Wind als Schätzung
- 3D mit Gelände (Höhenkacheln über den eigenen Server, neuer Kartenstil `dem`), einfache Ansicht als Rückfall mit Meldung
- Neu: `GET /api/tours/{id}/flug-gpx` (Strecke in voller Auflösung); Export und `/gpx` unverändert; keine neue Spalte

## Version 3.104.0 – Wanderführer: Vorschläge und Beschreibung im Tourblatt-PDF

- Neu: Knopf **Vorschläge …** („Drei Touren für Samstag“): bis zu drei Buchtouren, die noch nicht gewandert sind, gewichtet nach Entfernung vom Ausgangsort, Strecke (Bis 10/15/20 km), Sportart, Jahreszeit und eigener Bewertung; Hinweise wie „nur im Sommer“ aus der Beschreibung werden nur angezeigt, nie als Filter; **Anders würfeln**; reine Berechnung, ändert nichts
- Neu: **Tourblatt (PDF) und Plan-PDF mit Beschreibung**: hinten die Beschreibung der Buchtour mit Abschnitten, Quellen, kleinem Titelbild (höchstens 400 Pixel) und dem Hinweis „Nur für den privaten Gebrauch“; ohne Beschreibung bleibt das PDF unverändert
- Austausch: unverändert (kein neues Feld, Format bleibt Version 1)

## Version 3.103.0 – Wanderführer: Bewertung und Notiz, Vergleich mit der Tour, Einkehr

- Neu: eigene **Bewertung** (Sterne) und **Notiz** je Buchtour („Parkplatz früh voll“), getrennt vom Buchtext; Sterne klein in der Zeile, Notiz einklappbar, die Suche findet sie. Mit gelaufener oder verknüpfter Tour gelten Bewertung und Notiz der Tour (Bearbeiten ändert die Tour), sonst eigene Felder der Buchtour
- Neu: **Buch und deine Tour im Vergleich**: Länge, Aufstieg und Dauer laut Buchtext (nur eindeutige Angaben) neben deinen Werten mit Abweichung in Prozent; nur Anzeige, die GPX-Werte gelten
- Neu: Knopf **Einkehr …** mit durchsuchbarer Liste aller Einkehr-Abschnitte aus den Beschreibungen (Filter Buch/Ordner, Link zur Buchtour; „Öffnungszeiten prüfen“)
- Austausch: optionale Felder `meineSterne` und `meineNotiz` je Buchtour (Format bleibt Version 1); Import füllt nur Leeres. Fortschritt und Ordner unverändert

## Version 3.102.0 – Eigener Wanderführer aus den besten Touren

- Neu: Knopf „Eigenen Wanderführer anlegen …“ auf der Wanderführer-Seite: Region, Sportart (auch mehrere), Mindestbewertung (4), sortierte Liste zum Abwählen und Ergänzen, Namensvorschlag „Beste <Sportart> – <Region>“, Ordnerwahl
- Das Ergebnis ist ein normales Buch: Buchtouren mit Strecke und Fortschritt „gelaufen“, Ordner, Export/Import, Beschreibung (Eckdaten und Notiz der Tour) und bis zu sechs Fotos der Tour; „von dir geändert“ bleibt gewahrt
- „Neue Touren hinzufügen …“ zeigt neue passende Touren der gespeicherten Auswahl; nichts wird automatisch gelöscht oder überschrieben
- Bilder einer Buchtour: „Aus Tourfotos wählen …“ und Sortieren durch Ziehen (Pfeile bleiben)
- Austausch: optionales Feld `auswahl` am Buch (Format bleibt Version 1)

## Version 3.101.0 – Wanderführer: Beschreibung und Bilder je Buchtour

- Neu: Jede Buchtour kann eine Beschreibung (Text, Abschnitte, Quellen) und bis zu sechs Bilder haben (das erste ist das Titelbild der Buchtour); je Buch eine Buchbeschreibung. Alles liegt in der Datenbank (Sicherung nimmt es mit)
- ZIP-Import liest je Tourordner `Beschreibung.txt` und Bilder (`Titelbild.jpg` zuerst), `00-Übersicht.txt` wird die Buchbeschreibung; füllt nur Leeres, überschreibt nie Bearbeitetes; Bilder werden auf 600 Pixel verkleinert (30 bis 60 KB); kaputte Dateien werden übersprungen und gemeldet
- Anzeige in der Zeile der Buchtour (einklappbar, Bild vergrößern), Link von „Aus dem Wanderführer: …“ öffnet die Beschreibung, die Suche findet auch Beschreibungstexte
- Bearbeiten: Text, Kennzeichen „von dir geändert“, Bilder hinzufügen/entfernen/Reihenfolge, „Aus Import wiederherstellen …“ nur auf Knopf
- Austausch: optionale Felder `beschreibung` und `bilder` (Format bleibt Version 1); Hinweis zum Urheberrecht (nur privater Gebrauch)

## Version 3.100.2 – Wanderführer: Ordnerliste beim Austausch mit dem Tagebuch

- Der Export enthält zusätzlich `ordnerListe` (alle Ordner, auch leere); der Import legt fehlende Ordner an (Schreibweise-Duplikate bleiben bei deinem Namen)
- Ein vorhandenes Buch ohne Ordner bekommt den Ordner aus der Datei; Bücher in einem Ordner bleiben dort. Die Vorschau nennt „n neue Ordner“
- Format bleibt Version 1; Dateien ohne Ordnerliste funktionieren wie bisher

## Version 3.100.1 – Wanderführer: Ordner lassen sich wieder einklappen

- Fehler behoben: Ordner auf der Wanderführer-Seite ließen sich nicht einklappen (der Pfeil wechselte, die Bücher blieben sichtbar; `display:flex` schlug `hidden`)
- Der Klappzustand wird je Browser gemerkt (auch „Ohne Ordner“), bleibt nach Verschieben, Suche und Neuladen erhalten und wandert beim Umbenennen mit
- Bei Suche und Filter bleiben Ordner mit Treffern offen; der Kopf zeigt bei der Suche die Trefferzahl

## Version 3.100.0 – Mehrere Sportarten in der Statistik, Zähler an „Filter & Ebenen“ der Karte

- Statistik: am Ende der Sportart-Liste „Mehrere Sportarten …“ öffnet ein Blatt mit Häkchen („Alle Sportarten“, Statistik-Gruppen, Kategorien; „Abbrechen“/„Anzeigen“); setzt denselben Zustand wie `?s=a,b`; Einzelwahl bleibt ein Tipp
- Karte (Handy): der Knopf „Filter & Ebenen“ trägt den Zähler der aktiven Einschränkungen (Jahr, abgewählte Sportarten, Heatmap, Fotos); Fotos-Seite unverändert (ein Filter)
- Fehler behoben: „Alle Sportarten“ in der Statistik blieb nach einer Wahl auf dieser Wahl (Sitzungsfilter)
- Statistik-Überschrift und Mehrfach-Feld in Englisch/Französisch/Spanisch übersetzt („Hiking and Running“)
- Leitfaden: Regel 33

## Version 3.99.1 – Tourseite: „Aus dem Wanderführer“

- Unter der Kopfzeile der Tour steht, wenn sie einer Buchtour folgt, ruhig „Aus dem Wanderführer: Titel (Buch)“ (bei zwei Treffern mit „ · “); ohne Treffer keine Zeile; Klick auf den Titel öffnet die Wanderführer-Seite; neu `GET /api/tours/{id}/guides`.

## Version 3.99.0 – Wanderführer bei den Touren, Statistik in drei Reitern, Verwaltung in sieben Reitern

- Wanderführer: neutraler Knopf „Wanderführer“ neben „Tour planen“ in der Tourenliste; die Seite hat „‹ Alle Touren“ und markiert „Touren“ im Hauptmenü; Statistik-Reiter, Verweiskarte und Eintrag im Handy-„Mehr“ entfallen
- Statistik: drei Reiter „Zahlen“ (bisher „Übersicht“), „Leistung“ (Bestwerte, Leistung über die Jahre, Puls) und „Orte“ (Startorte, Gipfel & Pässe, Neuland, Wetter, Ausrüstung); `#/pulse` und alte Adressen leiten weiter, `?sec=` springt zum Abschnitt
- Verwaltung: sieben statt neun Reiter – „Hochladen & Planen“ in „Touren holen“, „Automatik & Meldungen“ in „Allgemein“, „Fernseher (Diashow)“ in „Fotos“; alte Adressen (`?tab=weitergabe`, `?tab=auto`) springen zum Abschnitt; am Handy zwei Zeilen statt Wischen; Wegangaben und Übersetzungen nachgezogen
- Leitfaden: Regeln 30–32

## Version 3.98.0 – Filterzeile der Tourenliste, kompakter Kopf der Statistik

- Tourenliste (Handy und Computer gleich): eine Zeile mit Suche, Sportart, Sortierung und „Filter“ (Zähler der aktiven Zusatzfilter); Zeitraum, Jahreszeit, Bewertung, Region, Gebiet und Schlagwort öffnen sich als Popover (Computer) bzw. unter der Zeile (Handy); aktive Filter stehen als entfernbare Chips mit „Alle zurücksetzen“; Escape und Fokusrückgabe
- Statistik: eine Zeile mit zwei Auswahlfeldern (Zeitraum mit allen Optionen, Sportart) statt Jahres-Reiter, Chip-Zeile und Sportart-Chips; die erste Kennzahl steht am Handy ohne Rollen im Bild; Adress-Parameter, Jahresrückblick und Gruppen unverändert
- Leitfaden: Regeln 28 (Filterzeile) und 29 (Kopf der Statistik)

## Version 3.97.0 – Oberfläche aufgeräumt: Seitenmenü in der Kopfzeile, Tourseite, einheitliche Knöpfe

- „Seite anpassen“ und „Ansichten“ stehen nicht mehr als Knopf-Block über dem Inhalt: am Computer ein Symbol (Schieberegler) neben dem Zahnrad mit kleinem Menü, am Handy unter „Mehr → Diese Seite“; der Schnell-Knopf „Touren holen“ der Übersicht steht daneben in der Kopfzeile (Handy: erster Eintrag unter „Diese Seite“); auf der Karte entfallen die zwei Knöpfe aus der Kartenleiste
- Tourseite: Kennzahl und Einheit bleiben in einer Zeile (Fehler bei 1280 px), gleich hohe Kacheln; Notiz eingeklappt als schmale Zeile (aufklappen, schreiben, zuklappen speichert); Sterne kompakt in der Zeile mit Sportart und Datum
- Knöpfe: Text senkrecht mittig, auch bei 44 px hohen Links (`.btn` und `.chip` überall Flex-Behälter); Wanderführer-Seite mit genau einem gelben Hauptknopf; Regel „je Seite/Karte höchstens ein gelber Hauptknopf“ im Leitfaden

## Version 3.96.0 – Eine Seite „Daten & Pflege“ (statt zusätzlich „Prüfen & Aufräumen“)

- Alle Prüfungen der Daten an einem Ort: Verwaltung → Daten & Pflege; `#/check` leitet dorthin, der zehnte Reiter-Link und „Mehr → Prüfen“ entfallen
- Jede Prüfung genau einmal, mit einer Zahl aus einer Quelle; „Ansehen“ klappt die Einzelaktionen in der Zeile auf (doppelte Touren je Paar, unplausible Touren, Namen vergeben, Höhe korrigieren)
- Neuer Abschnitt „Werkzeuge“ (Kamerauhr, Umbenennen nach Regeln, Ausgeblendete Touren, Läufe von der Uhr), darunter „Letzte Läufe“
- Begriffe vereinheitlicht: „Mögliche doppelte Touren“, „Auffällige Höhe“; Server: eine Erkennung je Sache, doppelte Touren zählen als Paare

## Version 3.94.4 – Fehlerbehebung: Kommentarbereich im Foto-Viewer folgt in der Android-App dem Dunkelmodus

- Ursache: Die App-Hülle hatte ein festes helles Theme, die WebView meldete deshalb auch bei dunklem Handy „hell“; neu: Theme hell/dunkel nach Handy-Einstellung (neue App-Version nötig)
- Kommentarbereich nutzt nur noch die globalen App-Farben (kein eigener Hell/Dunkel-Block, kein festes `color-scheme:light`), folgt also immer dem Rest der Seite

## Version 3.94.3 – „Fotos ohne Ort“ nur noch als Hinweis

- Datenpflege: „Fotos ohne Ort“ ist kein Fehler mehr (Zahl nicht rot, nicht in „n Vorschläge“), neuer Text in vier Sprachen, „Nicht mehr melden“ / „Wieder anzeigen“ (global gespeichert)
## Version 3.94.2 – Foto-Viewer: Kommentarbereich dunkel

- Knopf, aufgeklappte Box, Eingabefeld, Zähler, Hinweis, Speichern/Löschen und die Kommentaransicht (Betrachter, Gast-Kommentare) im Foto-Viewer sind jetzt immer dunkel, passend zum Viewer, auch im hellen App-Thema; Kontrast Text mindestens 4,5, Rahmen und Fokusring mindestens 3
- Nur Darstellung (CSS), keine Funktionsänderung

## Version 3.94.1 – Foto-Viewer: Kommentar nur noch als kleiner Knopf

- Im Foto-Viewer (Handy und Desktop gleich) ist standardmäßig nur ein schmaler Knopf mit Sprechblase sichtbar: neuester Kommentar einzeilig (sonst „Kommentar hinzufügen“, für Betrachter „Kein Kommentar“), ab 2 Kommentaren mit Zähler
- Druck auf den Knopf klappt Eingabe (Fokus ins Feld), Speichern und Löschen auf, erneuter Druck klappt zu und speichert einen getippten Text; Betrachter sehen den Kommentar nur als Text
- Sprachen DE/EN/FR/ES; Foto bekommt mehr Platz, der Rahmen springt beim Blättern nicht

## Version 3.94.0 – Kommentare zu Fotos mit dem Tagebuch abgleichen

- Neu `POST /api/tours/<id>/kommentare` (Abgleich mit „Mein Tourentagebuch“ ab 2.42.0); `GET /api/tours/<id>/tagebuch` liefert je Foto `kommentar` und das Merkmal `kommentare: 1`, der „stand“ der Übersicht enthält den eigenen Kommentar der Fotos
- Ein Kommentar je Foto im Tagebuch ↔ der neueste eigene Kommentar hier; **Gast-Kommentare bleiben in Meine Touren**
- Konflikt: nie überschreiben – beide Texte bleiben untereinander (ohne Dopplung); Löschen wird nur bei eindeutiger Löschung übertragen; über 500 Zeichen ändert sich nichts
- Alte Tagebuch-Versionen und alte Server bleiben verträglich (Felder optional)

## Version 3.93.1 – Fehlerbehebung Komoot-Hinweise am Handy

- Tourseite (Handy): „Bei Komoot: …“ bricht nicht mehr buchstabenweise um, der Nachbar-Chip wird nicht mehr zum riesigen Oval

## Version 3.93.0 – Kommentar zu Fotos

- Foto-Viewer: Feld **Kommentar** (eingeben, ändern, **Löschen** mit Rückfrage, höchstens 500 Zeichen); Betrachter sehen nur; Diashow zeigt den neuesten Kommentar in einer festen Unterzeile
- Neu `PUT /api/comments/<Nr>`; Kommentare gelöschter Fotos werden aufgeräumt; Sicherung/Wiederherstellung nehmen sie mit (Test)

## Version 3.92.1 – Fehlerbehebung „Neu mischen“

- Der Knopf **Neu mischen** zeigte auf *Reisen* und *Gebiete* rohen Code (`${sbIcon("reload")}…`); jetzt wieder Symbol und Text

## Version 3.92.0 – Fernbedienung am Handy

- Diashow (Streamen im Browser): neuer Knopf **Mit Handy steuern** zeigt QR-Code und Kurzlink; das Handy öffnet die Seite **Fernbedienung** (`/fernbedienung.html`, große Tasten, hell/dunkel, DE/EN/FR/ES) und steuert Vorheriges/Nächstes Foto, Pause/Abspielen, Untertitel und Streamen beenden
- Ohne zusätzlichen Dienst: kurzlebiger, signierter Code (höchstens 6 Stunden, 15 Minuten Leerlauf, Ende mit dem Streamen); Befehle nur aus fester Liste, Long-Polling statt Dauerverbindung, Drosselung; das Handy sieht nur „Foto n von m“, Pause und Untertitel
- Nur im Chromium-Test und mit simuliertem Handy geprüft, nicht am echten Fernseher
- Details: [3.92.0](versionen/3.92.0.md)

## Version 3.91.0 – Diashow als Familien-Abend: Untertitel auf dem Fernseher

- Diashow: neuer Knopf **Untertitel** (nur wenn Streamen möglich ist, Einstellung wird gemerkt): Der Server blendet in das gestreamte Bild (`/cast/<Nr>.jpg`) unten einen dezenten Balken mit Ort · Datum und dem neuesten Kommentar zum Foto ein; lange Texte mit „…“
- Der Parameter `t=1` gehört zur Signatur der Adresse; Schrift lokal (DejaVu Sans, sonst die mit reportlab gelieferte Vera), nichts aus dem Netz; Beschriftung in DE/EN/FR/ES
- Nur im Chromium-Test und mit Testbildern geprüft, nicht mit echtem Fernseher
- Details: [3.91.0](versionen/3.91.0.md)

## Version 3.90.2 – Cast-Tooltip bleibt nicht stehen

- Diashow: Der Tooltip „Verbinde mit dem Fernseher …“ blieb nach abgebrochener Verbindung mitten im Fenster stehen; der Tooltip (`title`) des Knopfes bleibt jetzt „Auf Fernseher streamen“, der Zustand steht in `aria-label` und in der sichtbaren Beschriftung; bei Wechsel wird `title` neu gesetzt (auch Pause/Vollbild)
- Nur im Chromium-Test geprüft, nicht in der Chrome-App am Mac
- Details: [3.90.2](versionen/3.90.2.md)

## Version 3.90.1 – Reiter „Daten & Pflege“

- Die „Datenpflege“ (3.87.0) steht jetzt in einem eigenen Reiter „Daten & Pflege“ der Verwaltung, vor „Sicherung & Zugang“ (Adresse `#/admin?tab=pflege`, auch `?tab=datenpflege`); im Zustand unter „Allgemein“ bleibt eine Zeile „Datenpflege: n Vorschläge“ mit Link „Zur Datenpflege“
- Inhalt und Technik der Datenpflege unverändert; „Prüfen & Aufräumen“ bleibt eigene Seite (Link in der Reiterleiste), „Sicherung“/„Wiederherstellung“ bleiben in „Sicherung & Zugang“
- Reiterleiste am Computer: 5 statt 9 px Innenabstand, damit alle 9 Reiter und der Link ab 1280 px in einer Zeile stehen
- Nicht an einem echten Handy geprüft
- Details: [3.90.1](versionen/3.90.1.md)

## Version 3.90.0 – Plan-PDF: Land aus den Koordinaten, offline

- Notfallkasten des Plan-PDF: das Land der Tour wird aus Start, Ende, Wegpunkten und Strecke bestimmt (eingebaute, vereinfachte Ländergrenzen, kein Dienst, kein Netz); ein neuer Plan ohne gelaufene Tour zeigt jetzt die Notrufnummern seines Landes
- Mehrere Länder (höchstens 3) bei Touren über eine Grenze; näher als 2 km an einer Grenze beide Länder, „Grenznah“ vermerkt; Land aus der verknüpften Tour hat Vorrang
- Neu: `app/laender.py` und `app/laender_europa.json` (Natural Earth 1:10m, Public Domain, rund 540 KB); Ortsbestimmung für Touren (OSM) unverändert
- Nicht an einem echten Gerät oder Drucker geprüft; Grenzen vereinfacht
- Details: [3.90.0](versionen/3.90.0.md)

## Version 3.89.2 – Streamen im Browser: Meldung bei abgebrochener Geräteauswahl

- Beendet Chrome die Geräteauswahl selbst („cancel“, z. B. bei einem Lautsprecher), erscheint 6 Sekunden „Kein Fernseher verbunden. Wähle ein Gerät mit Bildschirm.“ (DE/EN/FR/ES); ob der Nutzer oder Chrome abgebrochen hat, ist nicht unterscheidbar
- Cast-Protokoll: Versionsnummer in der Kopfzeile aus der App statt fest eingetragen
- Nur Browser-Weg, mit nachgebauter chrome.cast getestet, nicht auf einem echten Gerät
- Details: [3.89.2](versionen/3.89.2.md)

## Version 3.89.1 – Plan-PDF: Notrufnummern der Alpenländer

- Der Notfallkasten des Plan-PDF zeigt neben der 112 die Nummern des Landes der Tour, **nur** wenn die Planung mit einer gelaufenen Tour verknüpft ist, deren Land die App schon gespeichert hat (keine neue Abfrage, keine Schätzung)
- Neu: Tabelle „Notruf in den Alpenländern“ (9 Länder, kleine Schrift, Schwarzweiß) mit Hinweis „Europaweit 112; Mobilfunk kann fehlen …“ und „Stand: Dezember 2026, vor der Tour prüfen“; auf Seite 1, wenn Platz ist, sonst Seite 2
- Jede Nummer wurde gegen offizielle bzw. verlässliche Quellen geprüft; Abweichungen gegenüber der gelieferten Tabelle und nicht belegte Nummern (nicht aufgenommen) stehen in den Versionshinweisen
- Neue Datei `app/notruf.py` (reine Daten, Quellen); keine neue Oberfläche, keine neue Abfrage; Nummern können sich ändern, nicht auf einem Drucker geprüft
- Details: [3.89.1](versionen/3.89.1.md)

## Version 3.89.0 – Wanderführer-Fortschritt: dieses Jahr, Entfernung, Buchtouren je Jahr

- Im Buchkopf steht unter „x von y gewandert“ jetzt „dieses Jahr gewandert: n“ (nur wenn n > 0); die vorhandene Kopfzeile und der Ring bleiben der einzige Gesamtzähler
- Neue Reihenfolge **Entfernung** in der bestehenden Auswahl: Standort des Geräts nur auf Tippen (nicht gespeichert, nicht gesendet), sonst Heimatort aus der Verwaltung; offene Buchtouren zuerst, die nächste oben
- Eingeklappt unter der Liste: **Buchtouren geschafft**, eine Zeile je Jahr (Jahr der jüngsten verknüpften eigenen Tour, Zeitzone der App, jede Buchtour einmal)
- Server: `wanderfuehrer.jahre_zaehlen` und Feld `jahre` je Buch in `/api/guides/progress`; Unit-Tests und Browser-Tests (390 px, hell/dunkel); nicht an echten Büchern und nicht auf einem echten Handy geprüft
- Details: [3.89.0](versionen/3.89.0.md)

## Version 3.88.0 – Plan-PDF: geplante Tour als Blatt zum Mitnehmen

- Neu: Auf „Tour planen“ der Knopf **Als PDF exportieren** (neben „Als GPX herunterladen“): A4-Blatt aus der gespeicherten geplanten Tour mit Kennzahlen, Karte, Höhenprofil, Notiz, Wetter-/Lawinenfeld (Zeilen „geprüft am“ zum Ausfüllen von Hand), Notfallkasten (Notruf 112, „Mobilfunk kann fehlen“, Kontaktperson von Hand) und bei Bedarf Seite 2 mit Wegpunkt-Tabelle; Datei `Plan_<Name>_<Datum>.pdf`
- Serverseitig mit reportlab (keine neue Programm-Abhängigkeit), nur Schwarz und Grautöne; ohne erreichbare Kartenkacheln nur die Strecke mit Hinweis, ohne Geländemodell kein Profil mit Hinweis; nichts erfunden, nichts abgerufen
- Berechtigung wie die Planung; `pypdf` nur in `requirements-dev.txt` für die Tests; Buchstaben außerhalb Westeuropas erscheinen als Grundbuchstabe (auch in den anderen PDF-Berichten)
- Nicht auf einem echten Gerät und nicht auf einem Drucker geprüft
- Details: [3.88.0](versionen/3.88.0.md)

## Version 3.87.1 – Cast-Protokoll und härtere Zeitgrenzen beim Streamen im Browser

- Neu: Cast-Protokoll (letzte 40 Schritte, Zeit seit Start): Cast-Knopf der Diashow lange drücken oder rechtsklicken; Schließen, Kopieren; nur im Speicher der Seite, ohne Foto-Adressen, Signaturen oder Server-Adressen
- Die Zeitgrenze der Foto-Probe läuft ab der Verbindung (vorher erst ab dem Senden des ersten Fotos); Abfrage der Foto-Adressen bricht nach 10 s ab; zusätzliche Notbremse der Anzeige („Verbinde …“ endet immer mit Meldung und „aus“)
- Nicht am Google Home Mini geprüft: Ursache des Hängens am echten Gerät unbekannt, das Protokoll soll sie sichtbar machen
- Details: [3.87.1](versionen/3.87.1.md)

## Version 3.87.0 – Datenpflege: eine Sammelansicht im Zustand

- Verwaltung → Allgemein → Zustand → „Datenpflege“: je Kategorie Zahl, Erklärung, „Ansehen“ (Liste mit Link); keine neue Prüfung, die Zahlen kommen aus den vorhandenen (Prüfen & Aufräumen, Genauigkeit der Uhren, Höhenkorrektur, Regionen, Fotos)
- „Alles Sinnvolle beheben …“ mit Vorschau („Das passiert:“): Ausreißer angleichen, Höhe aus dem Geländemodell, fehlende Regionen; Hintergrundauftrag mit Fortschritt, „Lauf abbrechen“, Protokoll „n Touren angepasst“ und „Rückgängig machen“ je Lauf; nie wird etwas gelöscht
- Ausreißer werden im Hintergrund („Neu prüfen“) einmal je Strecke berechnet und gespeichert („Zuletzt geprüft“); die Zählungen lesen keine Strecke
- Die Zeile „Fotos ohne Tour“ im Zustand entfällt (steht jetzt in der Datenpflege)
- Nur mit künstlichen Daten geprüft
- Details: [3.87.0](versionen/3.87.0.md)

## Version 3.86.0 – Gehärtete Wiederherstellung

- Vorschau beim Zurückspielen: Sicherung und Heute nebeneinander (neu: Fotos, Notizen, Ziele, Wanderführer, neueste Tour); gelbe Warnung, wenn die Sicherung weniger oder älter ist („Aktuell sind 12 Touren neuer als diese Sicherung“)
- Vollständige Integritätsprüfung (`integrity_check`) an der umgestellten Kopie; beschädigte ZIP-Daten (zlib) werden verständlich abgelehnt
- Sicherheitskopie „vor Wiederherstellung“ zählt nicht zur Rotation (30 Tage) und ersetzt keine reguläre Sicherung im Zustand/Selbsttest
- Neu: „Wiederherstellung rückgängig machen“ (gleiche Prüfung und Vorschau)
- Fehlerhinweis „Permission denied“ (Ordnerrechte) geht nicht mehr in „kein Internet?“ unter
- Nur mit künstlichen Daten geprüft
- Details: [3.86.0](versionen/3.86.0.md)

## Version 3.85.3 – Dialog „Neue Ausrüstung“ aufgeräumt: Felder untereinander, Sportarten als Chip-Raster

- Befund (Mac, dunkles Thema): Name, Eingabefeld und „Art“ standen in einer Zeile, die Sportarten als hohe, schmale Pillenspalte rechts mit leerer Fläche links. Ursache: Beschriftung und Feld waren nicht als Block gesetzt; die Chips hatten kein eigenes Raster; dazu doppelte Kennung `#gs` mit der Suche oben
- Jetzt: Beschriftung über jedem Feld, alle Felder volle Breite, Sportarten unter der Überschrift „Sportarten“ mit Hinweis als gleich hohe, umbrechende Chips (vorhandener Baustein `.flchips` wie bei den Statistik-Gruppen: gelb + Haken = gewählt, Farbpunkt mittig, per Tastatur wählbar); Knopfleiste bleibt unten sichtbar, Dialog scrollt; „Bearbeiten“ nutzt denselben Dialog
- Hinweistext jetzt im Plural („… bei Touren dieser Sportarten …“), DE/EN/FR/ES
- Details: [3.85.3](versionen/3.85.3.md)

## Version 3.85.2 – Fernseher im Browser: Lautsprecher zuverlässig abfangen

- Befund am echten Gerät (Chrome am Mac): der Geräte-Dialog bietet trotz Bildschirm-Filter auch Lautsprecher an; beim Google Home Mini startete der Empfänger, die Anzeige blieb aber bei „Verbinde mit dem Fernseher …“ und die zweite Sicherung griff nicht
- Sicherung jetzt mehrstufig: Fähigkeiten ohne `video_out` → beenden; keine Fähigkeitsangabe → erstes Foto als Probe (Fehler oder 8 s ohne Antwort → beenden, „Dieses Gerät kann keine Fotos zeigen. Wähle einen Fernseher.“); Gesamt-Zeitgrenze 25 s („Verbindung zum Gerät nicht möglich.“)
- Meldungen nennen Gerätebezeichnung und Fähigkeiten in Klammern (Diagnose per Screenshot)
- Nicht am echten Google Home Mini geprüft
- Details: [3.85.2](versionen/3.85.2.md)

## Version 3.85.1 – Fernseher im Browser: Geräte ohne Bildschirm nicht mehr anbieten

- Streamen der Diashow im Browser nutzt die klassische Cast-Schnittstelle mit der geforderten Fähigkeit „Bildschirm“ (`video_out`), damit der Geräte-Dialog Lautsprecher (Google Home Mini, Soundbar) nicht mehr listet; Nachprüfung nach dem Verbinden bleibt als zweite Sicherung (Sitzung beenden, „Dieses Gerät hat keinen Bildschirm. Wähle einen Fernseher.“)
- Nicht am echten Fernseher und nicht an Google Home geprüft; ob Chrome den Filter am echten Gerät anwendet, zeigt erst der Test
- Details: [3.85.1](versionen/3.85.1.md)

## Version 3.85.0 – Buchtouren auf der Karte: gewandert und offen

- Die Karte je Wanderführer-Buch zeigt jetzt **alle** Buchtouren (gewandert = grün gefüllt mit Link zur eigenen Tour, offen = hell mit grauem Umriss), dazu Zähler „x von y gewandert“, Legende und „n ohne Position“; wie im Tagebuch 2.38.0
- Der Knopf heißt „Buchtouren auf der Karte“ (vorher „Offene Touren auf der Karte“); Verhalten (erst auf Wunsch aufgebaut, zweiter Tipp baut ab) unverändert
- Keine Server- und Datenänderung; im Browser geprüft, nicht an echten Büchern
- Details: [3.85.0](versionen/3.85.0.md)

## Version 3.84.0 – Uhr-Ausreißer erkennen und angleichen

- Eine Grenzwerttabelle je Sportart-Art für Lage- und Höhensprünge (begründet in `app/trackfix.py`), gleich für „Track korrigieren“, Tourseite, „Auffällige Touren“ und Genauigkeit der Uhren; Wiederkehr-Logik: nur Sprünge, nach denen die Spur zurückkehrt
- Neu: Höhenausreißer, Startpunkt-Ausreißer; Tourseite zeigt „n Ausreißer erkannt“ mit Markierung auf der Karte und „Ausreißer angleichen …“; Wahl „Punkte entfernen“ oder „auf die Verbindungslinie legen“; Aufstieg/Abstieg werden neu berechnet, Original wiederherstellbar
- Nicht an echten Uhr-Aufzeichnungen geprüft
- Details: [3.84.0](versionen/3.84.0.md)

## Version 3.83.0 – Fernseher: Streamen auch im Browser (Chrome/Edge)

- Der Knopf „Auf Fernseher streamen“ erscheint auch im Browser (Chromium, HTTPS oder localhost) über das Google-Cast-Web-SDK; das Skript von Google wird erst beim Tippen geladen; nur die Diashow darf es per Content-Security-Policy laden
- Gleiche Fotoadressen, Heimnetz-Adresse, Meldungen und Gerätefilter (nur Bildschirme) wie in der App; Verwaltung und Handbuch ergänzt
- Nicht auf Gerät und nicht mit dem echten Cast-SDK geprüft
- Details: [3.83.0](versionen/3.83.0.md)

## Version 3.82.5 – Fernseher: kein „Telefon“ in der Geräteauswahl

- Die Geräteauswahl zeigt nur noch echte Cast-Geräte mit Bildschirm; der Eintrag „Telefon“ (eingebaute Route) und Einträge ohne Geräteangaben entfallen; Rückfall auf die alte Regel, wenn sonst nichts übrig bliebe
- Nicht auf Gerät geprüft
- Details: [3.82.5](versionen/3.82.5.md)

## Version 3.82.4 – Fernseher: nur Geräte mit Bildschirm

- Die Geräteauswahl blendet Lautsprecher (Nest, Google Home) und Audio-Gruppen aus; wird doch eines verbunden, endet die Sitzung sofort mit der Meldung „Dieses Gerät hat keinen Bildschirm. Wähle einen Fernseher.“ (DE/EN/FR/ES)
- Nicht auf Gerät geprüft
- Details: [3.82.4](versionen/3.82.4.md)

## Version 3.82.3 – Sicherungsfehler: erneut sichern, Selbstheilung

- Neu: Der Hinweis „Die Sicherung kann nicht geschrieben werden …“ in der Leiste und die rote Zeile unter Verwaltung → Sicherung & Zugang haben den Knopf **Erneut sichern**; nach Erfolg verschwindet der Fehler, sonst zeigt die Meldung den aktuellen Grund
- Ein gemerkter Fehler gilt als erledigt, sobald irgendeine Sicherung des Benutzers neuer ist als der Fehler (bei mehreren Zielordnern nur Meldung, wenn kein Ziel geklappt hat)
- Bei „Permission denied“ erklärt ein Satz, was zu tun ist; Handbuch: Ordnerrechte (`chown`) und Dienst-Einstellungen per systemd-Drop-in
- Details: [3.82.3](versionen/3.82.3.md)

## Version 3.82.2 – Fernseher: Fehlerursache sichtbar

- Neu (nicht auf dem Gerät geprüft): Scheitert das Laden eines Fotos auf dem Fernseher, nennt die Meldung der Diashow jetzt den **Code** der Ursache („… Heimnetz-Adresse. (Code: S2100/E905/…)“); die App schreibt Adresse (ohne Signatur), Status-Code und Fehlerdetail des Empfängers in die App-Diagnose
- Server: Antworten unter `/cast/<Nr>.jpg` tragen zusätzlich `Access-Control-Expose-Headers`, der Preflight nennt `Range` ausdrücklich; HEAD, Preflight und Range-Anfragen sind per Test abgesichert
- Details: [3.82.2](versionen/3.82.2.md)

## Version 3.82.1 – Diashow auf den Fernseher über die Heimnetz-Adresse des Servers

- Behoben (nicht auf dem Gerät geprüft): Mit einer Tailscale-Adresse in der App lehnte die Diashow das Streamen ab („Server-Adresse … nicht erreichbar“), obwohl der Chromecast den Server im Heimnetz erreicht. Die Fotos für den Fernseher gehen jetzt über die **Heimnetz-Adresse des Servers** (automatisch ermittelt oder in Verwaltung → Handy & App → „Fernseher (Diashow)“ eingetragen), unabhängig von der Adresse, mit der die App verbunden ist
- Neu: Einstellung „Heimnetz-Adresse für den Fernseher“ und Knopf „Adresse für den Fernseher prüfen“; die Diashow nennt bei einem Fehler die benutzte Adresse
- Details: [3.82.1](versionen/3.82.1.md)

## Version 3.82.0 – Aufräumen: Karte „Schneeschuh-Touren“ aus Prüfen & Aufräumen entfernt

- Entfernt: Die Karte „Schneeschuh-Touren“ (Knöpfe „Schneeschuh-Touren als Schneeschuh führen“ und „Zurücknehmen“) unter Verwaltung → Prüfen & Aufräumen, samt ihren Endpunkten (`/api/schneeschuh…`) und Texten
- Unverändert: Schneeschuh ist eine eigene Sportart; bereits umgestellte Touren bleiben Schneeschuh, neue Touren (Import, Komoot, Zepp) werden wie bisher als Schneeschuh geführt; Statistik-Gruppen für „Schneeschuh + Wandern“ bei Bedarf
- Details: [3.82.0](versionen/3.82.0.md)

## Version 3.81.3 – Diashow auf den Fernseher: Geräteauswahl öffnet sich wieder

- Behoben (vermutet, nicht auf dem Gerät geprüft): Der Knopf „Auf Fernseher streamen“ meldete beim Antippen „nicht möglich“, weil der Auswahldialog (AppCompat) mit dem Material-Theme der Activity gebaut wurde; er bekommt jetzt ein eigenes AppCompat-Theme
- Neu: Bei einem Fehler zeigt die Diashow den Grund („Grund: Klassenname“), die App-Diagnose eine Zeile „Cast: Geräteauswahl …“
- Details: [3.81.3](versionen/3.81.3.md)

## Version 3.81.2 – Arbeitsspeicher: GPS-Ausreißer ließen den Server volllaufen

- Behoben: Eine Tour mit GPS-Ausreißern (z. B. Punkte bei 0°/0° mitten im Track) ließ beim Vorwärmen der Statistikseiten (seit 3.80.0, sofort 20 Sekunden nach dem Start) Tempo-Raster und Neuland-Zellen auf Tausende Kilometer anwachsen – im Test mit 16 solcher Touren 5,9 GB in 45 Sekunden (Server vom Betriebssystem beendet); Volkers Server lief damit voll (RAM und Swap). Jetzt: Tempo und Raster-Höhen nur bis 3000 km Streckenlänge, Neuland ignoriert Sprünge über 100 km. Ergebnisse normaler Touren unverändert (Prüfsumme)
- Geändert: Das Vorwärmen läuft nie zweimal gleichzeitig, rechnet bei knappem freiem Speicher (unter 300 MB oder 15 %) nicht vor und räumt danach den Speicher auf; `MT_NO_WARM=1` stoppt es jetzt auch nach dem Start
- Neu: Zustand zeigt „Arbeitsspeicher der App“ (Warnzeichen ab 75 % des Limits); Einstellung „Statistiken vorrechnen“ (Verwaltung → Allgemein → Zustand, Standard an)
- Details: [3.81.2](versionen/3.81.2.md)

## Version 3.80.0 – Statistik- und Auswertungsseiten laden schneller

- Geändert: Tempo, Pulszonen, Gesamtkarte, höchste Punkte, Neuland, Wiederholungen und Wanderführer-Abgleich werden nach dem Start und beim Laden der Tourenliste im Hintergrund vorgerechnet und zwischengespeichert (Ergebnisse unverändert); GPX lesen, Wiederholungs-Vergleich und Steigungsraster rechnen schneller
- Details: [3.80.0](versionen/3.80.0.md)

## Version 3.81.1 – Updates: Knopf „Neue Version prüfen“ immer erreichbar

- Behoben: Die Karte „Updates“ (Verwaltung → Allgemein) wurde erst nach der Antwort des Servers gezeichnet und fehlte bei einem Fehler oder langer Wartezeit ganz – damit auch der Knopf zum Prüfen (Meldung am Handy: „Ich finde ‚Neue Version prüfen‘ nicht mehr“). Jetzt steht die Karte sofort da („Prüfe …“); bei Fehler oder ohne Antwort nach 20 Sekunden steht dort „Die Prüfung ist gerade nicht möglich (Grund)“, der Knopf bleibt bedienbar
- Neu: Knopf „Neue Version prüfen“ auch im Kopf der Verwaltung (unter „Version: …“), mit Ergebnis an Ort und Stelle; Knopf der Karte heißt jetzt ebenfalls „Neue Version prüfen“ (vorher „Jetzt prüfen“)
- Geändert: `/api/update-check` liefert bei jedem Fehler `{ok:false, error, current}` statt eines Serverfehlers
- Details: [3.81.1](versionen/3.81.1.md)

## Version 3.81.0 – Diashow auf den Fernseher streamen (Chromecast, Prototyp)

- Neu: In der Diashow der Android-App gibt es den Knopf „Auf Fernseher streamen“ (Google Cast, Standard-Medienempfänger): Geräteauswahl, Weiter/Zurück/Pause/Tempo steuern auch den Fernseher, beim Verlassen der Diashow endet die Sitzung; im Browser gibt es den Knopf nicht
- Neu: signierte, 6 Stunden gültige Foto-Adressen `/cast/<Nr>.jpg` (1920 px, CORS) für den Chromecast; nur Fotos, nie Verborgenes
- **Nicht auf echtem Gerät geprüft** (Android-Teil unkompiliert, kein Chromecast verfügbar); Testanleitung in der Versionsdatei
- Details: [3.81.0](versionen/3.81.0.md)

## Version 3.79.1 – Bedienknöpfe der Diashow einheitlich und schlicht

- Geändert: Foto-Viewer, Diashow, Einzelbild-Show (Link) und Baustein „Erinnerungen“ haben dieselben runden, dezenten Knöpfe (48 px, schwarz 55 %, ein Symbol-Stil wie im Tagebuch, mittig, sichtbarer Tastaturfokus) und dieselben Namen: Vorheriges Foto, Nächstes Foto, Pause/Abspielen, Vollbild, Diashow teilen, Schließen
- Details: [3.79.1](versionen/3.79.1.md)

## Version 3.79.0 – Zufalls-Diashow im Baustein Erinnerungen

- Neu: Im Baustein **Erinnerungen** steht immer der Knopf **Zufalls-Diashow** (auch bei „Beste“, „An diesem Tag“, „Neueste“), er übernimmt Sportart und Zeitraum des Bausteins
- Die Zufalls-Diashow läuft endlos, zeigt kein Foto doppelt, bis alle gezeigt wurden, mischt dann neu und verlinkt den Tournamen zur Tour; Schaltflächen der Diashow mit SVG-Symbolen
- Details: [3.79.0](versionen/3.79.0.md)

## Version 3.78.2 – Symbole in Schaltflächen mittig

- Behoben: „×“, „‹“, „›“ (Foto-Viewer, Start-Kopf, Tour-Pfeile, Ziel löschen, Sterne, Diashow) saßen wegen des Schrift-Versatzes nicht mittig; jetzt Linien-Symbole (SVG) in zentrierten Schaltflächen
- Details: [3.78.2](versionen/3.78.2.md)

## Version 3.78.1 – Tests stabilisiert, Start-Navigation repariert

- Behoben: Ein Wechsel der Adresse während die Tourenliste noch lädt („Tour nicht gefunden“ oder leere Seite) – das Laden der globalen Daten hing an der verlassenen Seite
- Tagebuch-Test an das seit 2.30.0 korrekte Zusammenführen doppelter Bücher angepasst (kein Formatbruch); Browsertests ohne Netz zu fremden Hosts
- Details: [3.78.1](versionen/3.78.1.md)

## Version 3.78.0 – Tournamen angleichen: „(gekürzt)“ für Teiltouren

- Nur teilweise gelaufene Touren (unter 85 % der Buchtour) bekommen den Namen „Titel der Buchtour (gekürzt)“, weiterhin nicht vorgewählt
- Kein Vorschlag, wenn die Tour schon so heißt; Protokoll, „Rückgängig machen“ und Komoot-Umbenennen wie bisher
- Details: [3.78.0](versionen/3.78.0.md)

## Version 3.77.1 – Wiederholungs-Badge nennt ausgeblendete Touren

- Sind weitere Touren einer Strecke durch Filter, Suche oder Zeitraum nicht in der Liste, steht im Badge „🔁 2× (1 weitere nicht in der Liste)“ (am Handy „+1 ausgeblendet“)
- Der Tooltip nennt Datum und Namen der ausgeblendeten Touren (höchstens 5, dann „und n weitere“)
- Details: [3.77.1](versionen/3.77.1.md)

## Version 3.77.0 – Tourenliste: Wiederholungen gebündelt

- Mehrfach gelaufene Strecken erscheinen als eine aufklappbare Zeile („Name · 4× · zuletzt 04.08.2025“) mit den Werten der neuesten Tour; aufgeklappt stehen die einzelnen Touren wie gewohnt da
- Es zählen nur Touren, die der aktuelle Filter zeigt (bei einem Treffer: normale Zeile); Sortierung, Suche und „Mehr anzeigen“ bleiben unverändert
- Schalter „Wiederholungen bündeln“ über der Liste (Standard an, gilt je Gerät)
- Details: [3.77.0](versionen/3.77.0.md)

## Version 3.76.6 – Tournamen angleichen: alle passenden Touren

- Nicht mehr nur die zuletzt gelaufene Tour einer Buchtour, sondern alle passenden eigenen Touren stehen im Vorschlag (z. B. fünf Läufe derselben Buchtour)
- Je Zeile: „deckt 78 % der Buchtour ab“; Touren mit weniger als 85 % sind als „nur teilweise“ markiert und nicht vorgewählt; Hinweis „5 Touren zu …“
- Die Wanderführer-Seite bleibt so schnell wie in 3.76.5 (sie nutzt weiter nur den schnellen Erst-Treffer-Abgleich)
- Details: [3.76.6](versionen/3.76.6.md)

## Version 3.76.5 – Wanderführer-Seite: Abgleich deutlich schneller, vorgewärmt

- „Schon gewandert“: Umriss und Stichproben jeder eigenen Tour werden dauerhaft gemerkt, die ganze Strecke wird nur noch für Touren geladen, die zu einer Buchtour passen; Ergebnis unverändert
- Der Abgleich wird nach dem Start und beim Laden der Tourenliste im Hintergrund vorberechnet; beim Warten erscheint nach 2 Sekunden ein Hinweis
- Details: [3.76.5](versionen/3.76.5.md)

## Version 3.76.4 – Wanderführer-Auswahl: Länge und Aufstieg rechts

- „Aus Wanderführer wählen“ (Tour planen): Name komplett in einer Zeile (auch mit Klammer am Ende), rechts grau Länge und Aufstieg der Buchtour
- Details: [3.76.4](versionen/3.76.4.md)

## Version 3.76.3 – Wanderführer-Seite lädt schneller

- Der Abgleich „schon gewandert“ berechnet den Umriss jeder eigenen Tour nur noch einmal (bei ~1500 Touren × 300 Buchtouren von ca. 12 s auf unter 1 s im Vergleich)
- Details: [3.76.3](versionen/3.76.3.md)

## Version 3.76.2 – Sport-Auswahl am Handy wieder mit eigenem Blatt

- Das allgemeine Auswahlblatt (3.76.1) lässt Felder mit eigenem Blatt (Sportart, Gebiet) in Ruhe
- Details: [3.76.2](versionen/3.76.2.md)

## Version 3.76.1 – Auswahlblatt für lange Listen am Handy

- Lange Auswahllisten (Tour planen, Wunschliste u. a.) öffnen am Handy ein **Auswahlblatt** mit Suche, Gruppen nach Buch, kurzen Zeilen und markierter Auswahl statt des Systemdialogs
- Details: [3.76.1](versionen/3.76.1.md)

## Version 3.76.0 – Buchtour als geplante Tour übernehmen

- **Planen** an jeder offenen Buchtour (und „Als Planung übernehmen“ im Menü, „Mehrere planen …“ im Buch): legt in der vorhandenen Tourplanung eine geplante Tour an (Strecke, Titel, Länge, Aufstieg, Herkunft Buch und Nummer)
- Chip **geplant**, Filter **Geplant**, nie doppelt („schon geplant“ mit Link), gewanderte nur „Trotzdem planen“, Rückgängig machen, Planung entfernen (verworfen)
- Der Status gilt nur lokal, die Export-Datei für das Tagebuch bleibt unverändert
- Details: [3.76.0](versionen/3.76.0.md)

## Version 3.75.3 – Alle Downloads aus der Seite funktionieren in der Android-App

- **Ansicht exportieren, Planung als GPX, 3D-Flug-Video** und alle weiteren von der Seite erzeugten Dateien laufen über eine gemeinsame Funktion `saveFile`: im Browser Blob-Download, in der App über eine echte Serveradresse (`/api/dl`) mit Dateinamen
- Einheitliche Meldung „<Datei> gespeichert“ bzw. „<Vorgang> nicht möglich: <Grund>“
- Details: [3.75.3](versionen/3.75.3.md)

## Version 3.75.2 – Wanderführer-Export in der Android-App

- **„Wanderführer exportieren“** lädt die Datei jetzt über eine echte Adresse mit Dateinamen vom Server (`/api/guides/export?download=1`) – in der App kein „Download fehlgeschlagen“ mehr; Meldung „Wanderführer exportiert: <Datei>“, bei Fehler „Export nicht möglich: <Grund>“ auf der Seite
- Details: [3.75.2](versionen/3.75.2.md)

## Version 3.75.1 – Statistik-Reiter am Handy ohne Überlauf

- **Reiterleiste der Statistik** (Übersicht, Orte & Ausrüstung, Wanderführer, Bestwerte, Puls) umbricht am Handy in eine zweite Zeile, statt über den Rand zu ragen (mit dem neuen Reiter „Wanderführer“ war sie bei 390 px zu breit)
- Details: [3.75.1](versionen/3.75.1.md)

## Version 3.75.0 – Wanderführer als eigene, schnelle Seite

- **Eigene Seite** `#/wanderfuehrer` (Statistik-Reiter „Wanderführer“, am Handy unter „Mehr“); alte Adressen `#/places?wf=…` leiten um; „Orte & Ausrüstung“ und Verwaltung verweisen darauf
- **Schneller:** die Seite lädt nur Bücher, Ordner und Wunschliste, nicht die Statistik; Aktionen zeichnen nur den Wanderführer-Teil neu
- **Abgleich „gewandert“** wird nur bei geänderten Buchtouren oder Strecken neu berechnet, nicht mehr bei Ordner, Umbenennen, Verschieben und Titelbild (Messung: 400 Buchtouren, 150 Touren: vorher je Aktion rund 600 ms Rechnung, jetzt rund 10 ms)
- Details: [3.75.0](versionen/3.75.0.md)

## Version 3.74.1 – Wanderführer: „Tournamen angleichen“ am Handy lesbar

- **Dialog „Tournamen angleichen“ und Protokoll:** je Zeile Schalter links, rechts zwei Blöcke „Alt“ (gedämpft, durchgestrichen) und „Neu“ (fett), beide umbrechend; Zeilenhöhe automatisch, mindestens 48 px (Handy 56 px), ganze Zeile tippbar; kürzerer Kopftext, „Protokoll …“ als kleiner Zweitlink neben dem Zähler; am Handy scrollt der Dialog bei klebender Fußzeile
- Behebt die überlappenden Zeilen bei langen Namen (Zeilen schrumpften in der Liste)
- Details: [3.74.1](versionen/3.74.1.md)

## Version 3.74.0 – Wanderführer: Ordner, Umbenennen, Austausch, Tournamen angleichen

- **Ordner und Umbenennen:** Ordner für Bücher; Bücher und Buchtouren umbenennen, verschieben, löschen; Doppel-Prüfung beim Hinzufügen
- **Austausch:** `GET /api/guides/export` (lesend, auch für Betrachter) um den Ordner je Buch ergänzt; Import mit Vorschau, nichts überschreiben
- **Tournamen angleichen:** gelaufene Touren an Buchtour-Titel anpassen (Vorschau Alt → Neu, Protokoll, Rückgängig machen); optional auch bei Komoot (Schalter, Vorgabe aus, eigene Bestätigung)
- **Begriffe:** Buch, Buchtour, Ordner; Überschrift „Wanderführer“
- **ZIP-Upload (3.73.0)** läuft im neuen Dialog „Buch hinzufügen“ weiter, mit Doppel-Prüfung und Ordner
- Details: [3.74.0](versionen/3.74.0.md)

## Version 3.73.0 – Wanderführer als ZIP, Titelbild aus der ZIP

- **Wanderführer:** ZIP-Dateien mit GPX-Dateien lassen sich hochladen; ein Bild darin wird das Titelbild des Buchs (nur wenn es noch keins hat)
- Details: [3.73.0](versionen/3.73.0.md)

## Version 3.72.0 – Einheitliche Liniensymbole, Reiter wischbar, Filter in der Adresse, Gebiete

- **Symbole:** Sportarten, Ausrüstung, Wetter und Zeichen wie ✓ ⚠ ✕ ℹ ❤ erscheinen als Liniensymbole im Stil der App, keine Emoji mehr in der Oberfläche
- **Verwaltung am Handy:** Reiter wieder seitlich wischbar (Verlauf am Rand), nicht zweizeilig
- **Tourenliste:** Name, Sortierung und Filter stehen in der Adresse (`#/tours?q=…&so=…&g=…`); Neuladen, Zurück-Taste und Link erhalten sie
- **Leere Seiten:** Gebiete und Reisen zeigen im Leerzustand nur eine Überschrift
- **Gebiete:** Großarl im Großarltal; neu Rheingau, Nahetal, Soonwald, Hochwald, Mullerthal
- Details: [3.72.0](versionen/3.72.0.md)

## Version 3.71.1 – Fehlerbehebung nach 3.71.0 (volle Testsuite)

- **Behoben:** Das „×“ im Baustein „Ausrüstung“ war unlesbar (rot auf rot); der Leerzustand „Noch keine Touren“ blieb in Englisch, Französisch und Spanisch deutsch
- Tests an die Änderungen von 3.71.0 angepasst (Einzahl, Sicherungs-Banner, „Ansichten“, 44-px-Ziele); ein datumsabhängiger Test rechnet nun mit „heute“
- Details: [3.71.1](versionen/3.71.1.md)

## Version 3.71.0 – Prüfbericht umgesetzt: Handy-Layout, Wörter, Dialoge, Fehler, Barrierefreiheit

- **Handy-Layout (H-01 bis H-04):** „Jahresrückblick“, die Leistungsdiagramme auf „Orte & Ausrüstung“ und „Alle Seiten auf Werkseinstellung zurücksetzen …“ passen auf 360 bis 430 px; Dialoge haben eine feste Knopfzeile unten
- **Link nach der Anmeldung (H-05):** Wer einen Link öffnet und sich anmelden muss, landet danach auf dieser Seite
- **Begriffe (M-01 bis M-05):** „Fotos“ statt „Bilder“, richtige Einzahl („1 Foto“, „1 Tour“), „Neues Schlagwort“, „Abbrechen“ links und Hauptaktion rechts, Löschtexte sagen „gelöscht“ und nennen die Sicherung
- **Fehler (M-06, M-09, M-13):** Serverfehler als lesbarer Satz mit „Noch einmal versuchen“; Fehlerkarte mit Rückweg für „… nicht gefunden“; keine 401-Fehler im Einzelbenutzer-Betrieb
- **Bedienbarkeit (M-07, M-08, M-10 bis M-12, N-01 bis N-07):** Touch-Ziele mindestens 44 px, Kontrast WCAG AA, einheitliche Leerzustände, kompaktes Sicherungs-Banner, Alternativtexte, Feldbeschriftungen, Sprunglink, „Ansichten“ öffnet bei einer Ansicht gleich den Dialog, Verwaltungs-Reiter umbrechen am Handy
- **Optimierung:** Die Suche zeigt höchstens 200 Touren auf einmal („Mehr anzeigen“)
- Details und Nicht umgesetztes: [3.71.0](versionen/3.71.0.md)

## Version 3.70.1 – Gebiete korrigiert: Gasteinertal im Pongau, neues Großarltal

- Touren bei Bad Hofgastein liegen im **Pongau** und Gasteinertal, nicht mehr im Pinzgau (Pinzgau-Fläche ohne Gasteinertal, Gasteinertal unter Pongau); Rauris, Kaprun, Zell am See u. a. bleiben Pinzgau
- Neu: **Großarltal** (Großarl, Hüttschlag) unter Pongau; Gasteinertal reicht nicht mehr bis Großarl
- Raster vorher/nachher: nur 759 Punkte im Raum Gastein/Rauris/Großarl ändern sich

## Version 3.70.0 – Gebiete mit dem Rother-Wanderführer-Katalog abgeglichen

- **119 neue Gebiete** (94 + 25 in Welle 2: Vancouver Island, Taiwan, Cusco, Westkap, Sognefjord, Andalusien, Provence, Elsass, Waldviertel, Liechtenstein u. a.) nach den Regionsnamen der Reihe „Rother Wanderführer“ (nur Titel als Maßstab): Münsterland, Oberlausitz, Mecklenburgische Seenplatte, Isarwinkel, Bodensee, Altmühltal u. a.; Wienerwald, Pitztal, Gasteinertal, Oststeiermark, Wörthersee u. a.; Glarnerland, Genfersee, Emmental, Davos/Prättigau u. a.; Südtiroler Täler (Vinschgau, Meran, Pustertal, Ahrntal …) und Dolomiten-Täler (Gröden, Fassa, Gadertal, Cortina …), Lago Maggiore, Comer See; Galicien, Kantabrien, Asturien, Baskenland, Costa Brava/Daurada/Blanca, Alentejo; Korfu, Chalkidiki, Kefalonia, Samos u. a.; Gotland, Öland, Bornholm, Färöer, Kanalinseln, Devon, Tasmanien
- **103 neue Alias** für Schreibweisen und Wege (Westweg, Goldsteig, Heidschnuckenweg, GR 10, GR 221, West Highland Way …); Südtirol bleibt nur die Provinz Bozen
- Liste „Noch nicht angelegt (Grenzen unklar)“ in den Versionsnotizen

## Version 3.69.0 – Gebiete ergänzt: Österreich und Peloponnes

- **Österreich:** Osttirol (Bezirk Lienz, nie Südtirol) mit Villgratental, Defereggental, Virgental und Lienzer Dolomiten; Innsbruck und Mittelgebirge (Patsch, Igls), Tuxer Voralpen; Rätikon mit Brandnertal (Bürserberg); Ötscher, Wachau, Neusiedler See, Villach und Ossiacher See
- **Peloponnes** (Halbinsel, Vieleck bis zum Isthmus von Korinth) mit Messenien (Mavromati), Mani, Taygetos, Parnon, Arkadien, Argolis, Olympia und Elis; Alias Peloponnese, Morea
- Grenzen sind wie alle Gebiete Näherungen; unsichere Gebiete (Waldviertel, Ennstal, Karawanken) bewusst weggelassen

## Version 3.68.0 – Gebiete korrigiert, Hinweis bei Reisen, „Vor einem Jahr in dieser Gegend“, Gebiet-Filter bei Fotos

- **Südtirol** ist nur noch die Provinz Bozen (Sillian, Innervillgraten, Rabbi nicht mehr); neue Gebiete: Niedere Tauern, Schladminger und Radstädter Tauern, Maltatal, Gailtaler/Karnische Alpen, Sierra de las Nieves; Kirchdorf in Tirol im Wilden Kaiser
- Bestehende Reise in mehreren Ländern, weit auseinander oder in mehr als zwei Gebieten: ruhiger Hinweis „Wirklich eine Reise?“ mit Link **Reise bearbeiten** (gleiche Prüfung wie beim Erstellen)
- Neuer Baustein **Vor einem Jahr in dieser Gegend** (Übersicht und Gebietsseite): Touren früherer Jahre im selben Gebiet, ± 1 Monat, Neu mischen, leer = unsichtbar
- Fotos-Seite: Filter **Gebiet** (wie in der Tourenliste, `#/photos?g=…`); Fotos ohne Tour haben kein Gebiet
- „Alle holen“ heißt **Alle Touren holen**

## Version 3.67.0 – „Reise erstellen“: Touren einfach auswählen

- Der Auswahldialog ist neu: **nichts mehr vorgewählt** (vorher die Touren der letzten 7 Tage, und jede Erweiterung des Zeitraums wählte still alle neuen Tage mit – so kamen 8 Touren von den Kanaren in eine Reise „Rostock“); Touren **nach Tag oder Gebiet gruppiert, neueste zuerst**, je Zeile Datum, Name, Ort/Gebiet, Strecke
- **Zeitraum markieren** (Knopf), **Gruppenkopf** mit Kontrollkästchen (auch „teilweise gewählt“), Suchfeld, **Alle/Keine** für die gefilterte Liste
- Immer sichtbar: „10 Touren · 17.09.–21.11. · Darß, Gran Canaria“; **Warnungen** (nicht blockierend) bei mehreren Ländern, über 300 km Abstand, mehr als zwei Gebieten oder Lücken über 14 Tage; Touren in einer erkannten Reise tragen „in Reise X“, Touren einer anderen eigenen Reise „in eigener Reise X“ (gesperrt)
- Verwaltung → Sportarten: Abschnitt „Frühere Sportarten“ entfernt (Rückfall `SPORT_ALIAS`/`sport_alt` bleibt)
- Liste bleibt beim Abhaken ruhig (kein Neuzeichnen: Bildlauf und Fokus bleiben); Handy: zweizeilige Zeilen, mindestens 44 px, Summenzeile bleibt oben

## Version 3.66.0 – Entfernen statt Ausblenden, zwei Wege beim Zurücksetzen, Werkseinstellung für alle Seiten

- Bausteine haben auf allen Seiten nur noch **Entfernen** (mit Rückfrage); „Ausblenden“ und „Einblenden“ entfallen. Mitgelieferte Bausteine werden intern weiter als ausgeblendet gespeichert (keine Migration), bereits Ausgeblendetes gilt als entfernt. Im Katalog „Baustein hinzufügen“ steht ein entfernter Baustein als **Wieder hinzufügen** (statt „Steht schon auf der Seite“, das nur bei sichtbaren bleibt), Bausteine ohne eigene Karte in der Gruppe „Entfernte Bausteine“
- „Standard wiederherstellen“ hat bei mehreren Ansichten und einer eigenen Standardansicht zwei Knöpfe: **Auf meine Standardansicht** und **Auf die Werkseinstellung**; sonst wie bisher
- Neu: **Alle Seiten auf Werkseinstellung zurücksetzen …** (Dialog „Ansichten“ und Verwaltung → Allgemein → Seitenanordnung) mit Rückfrage, die nennt, was betroffen ist, und dem Kontrollkästchen „Auch meine eigenen Ansichten löschen“ (Standard aus); Server (`POST /api/layout/werkseinstellung`) und Browser-Speicher werden zurückgesetzt, Wirkung sofort sichtbar, Ergebnis wird angesagt; Touren, Ziele und Einstellungen bleiben unberührt
- Ehrlich: „Entfernen“ gilt je Anordnung (Desktop oder Handy); eigene Kennzahlen und Notizen stehen in den Ansichten und gehen beim Werksreset mit (siehe docs/versionen/3.66.0.md)

## Version 3.65.0 – Gebiete-Übersicht, Gebietsseite, eigene Gebiete

- Das Gebiet in der Regionszeile der Tourseite und des Tourblatts (und im Kopf der Reise-Seite) ist ein Link auf die Tourenliste mit dem Filter „Gebiet“
- Neue Seiten „Gebiete“ (#/areas: Liste mit Touren, Tagen, Strecke, Aufstieg, erstem und letztem Mal; Suche, nach Typ oder Land, sortierbar) und „Gebiet“ (#/area/…: Kennzahlen, Karte, Beste Monate, Fotos, Reisen, Touren); beide anpassbar wie die übrigen Seiten (Bausteine, Vorlagen, Ansichten)
- Eigene Gebiete: „＋ Gebiet hinzufügen …“ sucht den Namen über den Server bei OpenStreetMap (höchstens 1 Anfrage je Sekunde, 30 Tage zwischengespeichert), Rechteck und Typ änderbar oder von Hand anlegen; bearbeiten und löschen; wie eingebaute Gebiete in Suche, Filter, Reisenamen und Übersicht (Kennzeichen „eigen“, Vorrang); Tabelle gebiet_custom, in der Datensicherung; Grenzen sind Rechtecke
- Ausgelassen: Erinnerung „vor einem Jahr in dieser Gegend“ und Gebiet-Filter auf der Fotos-Seite (siehe docs/versionen/3.65.0.md)

## Version 3.64.0 – Reisenamen aus Gebieten, Filter „Gebiet“

- Erkannte Reisen heißen nach dem genauesten passenden Gebiet („La Gomera“, „Lungau“, „Zillertal“ statt „Kanarische Inseln“, „Salzburg“); eine Rundreise über mehrere Inseln nach dem Oberbegriff („Kanaren“); sonst bleibt es beim Bundesland/Land. Eigene Namen und eigene Reisen haben Vorrang. **Bestehende Reisenamen ändern sich dadurch.** Die Gebietstabelle gilt jetzt auch auf dem Server (erzeugte Datei app/gebiete.json aus derselben Quelle, ein Test stellt Gleichheit sicher)
- Neuer Filter „Alle Gebiete“ in der Tourenliste (Blatt mit Suchfeld und Liste nach Typ, mit Anzahl Touren, nur Gebiete mit Touren; Adresse #/tours?g=…), ebenso unter Prüfen → Umbenennen nach Regeln; der Baustein „Meistbesuchte Orte“ gliedert auch nach Gebiet. Alle Gebietsgrenzen sind Näherungen

## Version 3.63.0 – Mehrtagestour-Seite mit Foto-Baustein, „Reise erstellen“

- Mehrtagestouren (#/series/…) sind wie die Reise anpassbar (Seite anpassen, Ansichten, Vorlagen, Export/Import) und haben den Baustein „Fotos“ (Alle · Beste · Zufällig · Neueste, Diashow starten/teilen, Neu mischen) für den Zeitraum der ersten bis letzten Etappe; Kennzahlen und „Strecke je Tag“ sind die Reise-Bausteine; ohne Anpassung sieht die Seite aus wie bisher, plus Fotos
- Neu: „＋ Reise erstellen …“ (eigener Name, Zeitraum, gezielt gewählte Touren; Tabelle trip_custom) – erscheint in Liste, Suche, Reise-Seite, Diashow, PDF und Sicherung wie erkannte Reisen; bearbeitbar, löschbar mit Rückfrage; eigene Reisen haben Vorrang (keine Tour in zwei Reisen)
- Name leeren entfernt keine Reise mehr (automatischer Name, Reise bleibt); „n entfernte Reisen – wiederherstellen …“ in der Reisenliste

## Version 3.62.2 – „Neu mischen“ wirkt im Foto-Baustein der Reise

- Zufällig: der Knopf nahm die im Tab gemerkte Auswahl und zeigte dieselben Fotos; er zieht jetzt wirklich neu (und merkt sich die neue Auswahl)
- Alle · Beste · Neueste: die Reihenfolge ist nach dem Mischen immer sichtbar anders (bei wenigen Fotos blieb sie oft gleich); Raster, Streifen und Einzelbild-Show werden neu gezeichnet; Übersicht und Erinnerungen-Baustein nutzen dieselbe Logik

## Version 3.62.1 – Suche findet Gebiete, Inseln, Landschaften und Reisen

- Eingebaute Gebietstabelle (rund 300 Gebiete: Gebirge, Täler, Inseln, Küsten, Landschaften; Grenzen ausdrücklich Näherungen) und Zuordnung je Tour im Browser aus den Startkoordinaten – keine Datenbank-, keine Serveränderung, kein Netz; „Gomera“, „Lungau“, „Zillertal“, „Mafate“, „Sizilien“ … treffen auch Touren, deren Name sie nicht nennt
- „Südtirol“ findet nur noch die Provinz Bozen (nicht mehr das Trentino); Region der Tour nennt das genaueste Gebiet („Vallehermoso, La Gomera, Kanarische Inseln, Spanien“); über den Touren der Suche erscheint der Abschnitt „Reisen“ mit „n Reisen, m Touren, x km“
- Prüfbericht `Gebiete.bericht(TOURS)` und `tests/gebiete_pruefen.js` (keine Oberfläche)

## Version 3.62.0 – Reise-Seite: ein Foto-Baustein „Fotos“

- Der feste Abschnitt „Fotos“ und der Baustein „Fotos der Reise“ sind ein Baustein „Fotos“: Auswahl **Alle** (Vorgabe) · Beste · Zufällig · Neueste, Darstellung Raster/Streifen/Show, „Diashow starten“ und „Diashow teilen“ (Link mit den besten bis zu 300 Fotos, bei „Alle“ ehrlich benannt), mehrfach einfügbar
- Gespeicherte Reise-Layouts bleiben unverändert (Position, Breite, zugeklappt, ausgeblendet); bestehende Bausteine „Fotos der Reise“ behalten ihre Einstellungen; alte Layoutcodes sind weiter importierbar; Vorlage „Fotoreise“ mit „Beste“ oben und „Alle“ unten

## Version 3.61.0 – Pflegedurchgang: einheitliche Begriffe und Bedienlogik

- Ein Wort je Sache nach dem Leitfaden (docs/LEITFADEN-BEGRIFFE.md): Bestwerte, Schlagwörter, aufzeichnen, Dauer/Bewegungszeit, aktive Tage, Aufstieg, geplante Tour/„im Soll“, holen/importieren/abgleichen, „Höhe korrigieren“, „Als GPX exportieren“, Baustein/Bausteingruppe/Statistik-Gruppe, Ansichten, Sicherung, „Gesamte Zeit“, „Alle Sportarten“, „Verbindung trennen“ – in Oberfläche, Meldungen, PDFs, vier Sprachen und Handbuch
- Verwaltung: Reiter „Allgemein“ statt „Übersicht“ (`?tab=uebersicht` bleibt gültig), Heimatort speichert sofort, Wegangaben „Verwaltung → Reiter → Bereich“; Reiterleiste ohne senkrechtes Scrollen, am Computer vollständig sichtbar
- Dialoge mit benannter Hauptaktion (kein „OK/Übernehmen/Anwenden“), eigene Eingabedialoge statt Browser-Fenster, „Standard wiederherstellen“ überall, Rückmeldungen „… gespeichert“ / „… nicht möglich: …“
- Sportart wählen in zwei Mustern mit je einer Funktion: Filtern (Alle Sportarten, Statistik-Gruppen, Kategorien – auch Tourenliste) und Zuweisen (Favoriten-Sportarten, „Mehr …“ – Sportart ändern, Ziele, Planung, Aufzeichnen)
- Tour-Aktionen in Knopfleiste und Handy-Menü mit gleichen Namen und Reihenfolge; Datumseingaben als TT.MM.JJJJ; Test gegen entfallene Begriffe

## Version 3.60.1 – Statistik-Gruppen eindeutig benannt, Karte mit Kategorien und eigenen Farben, Begriff „Sportart“

- Ein Gruppenname darf nicht wie eine Sportart heißen (alle vier Sprachen, ohne Groß-/Kleinschreibung und Leerzeichen); bestehende Gruppen mit solchem Namen zählen weiter, die Verwaltung bittet ums Umbenennen
- Gruppen heißen in Filtern, Zielen, Aufteilungen und im Jahresrückblick „Name = A + B + C“ (ab vier Sportarten „… + …“, vollständige Liste im Tooltip) statt „Name (zusammengefasst)“
- Karte: Sportarten nach Kategorien in Katalog-Reihenfolge, dazu die Statistik-Gruppen als Chips; dieselbe Auswahl wie Statistik, Rekorde, Baustein-Filter und Legende
- Eigene, deutlich unterscheidbare Kartenfarbe je Sportart (Chip, Legende und Strecke gleich)
- Durchgehend „Sportart“ statt „Aktivität“ (Reiter Verwaltung → Sportarten, `?tab=aktivitaeten` bleibt als Alias)

## Version 3.60.0 – Endgültiger Sportarten-Katalog, Verwaltung mit Reiter „Sportarten“

- **Achtung:** Der Katalog hat jetzt genau 29 Sportarten (neu: Bikepacking, Rafting, Gleitschirm). Touren mit einer entfernten Sportart aus 3.59.0 (z. B. Gassigehen, Golf, SUP) bleiben unverändert und zählen in Anzeige, Filtern, Statistik und Zielen als ihr Rückfall (Spazieren, Sonstiges, Kajak …); Favoriten und Statistik-Gruppen lassen sie still weg
- Umbenannt: Bergtour → Bergsteigen, MTB → Mountainbike, Skifahren → Ski alpin, Schneeschuh → Schneeschuhwandern (jetzt Kategorie Winter)
- Import (GPX/TCX, FIT, Aufzeichnung) und Senden (Strava, Komoot) setzen den Rückfall ein; Zepp unverändert
- Verwaltung: neuer Reiter „Sportarten“ (Katalog, Favoriten für „Tour aufnehmen“, Statistik-Gruppen); Heimatort und Puls in der Übersicht; einheitliche Karten

## Version 3.59.0 – Sportarten-Katalog, Schneeschuh, Statistik-Gruppen, Favoriten

- **Achtung:** Keine festen Zusammenfassungen mehr – die Statistik zählt jede Sportart einzeln. Zusammenfassen über Verwaltung → Übersicht → „Statistik: Sportarten zusammenfassen“ (Ein-Klick-Vorschläge, nie automatisch); ältere Ziele „Alle Rad-Sportarten“ usw. zählen weiter
- 48 Sportarten in fünf Kategorien (Zu Fuß, Rad, Winter, Wasser, Sonstige) mit Symbol, Kartenfarbe und vier Sprachen
- Schneeschuh ist wieder eine eigene Sportart; bestehende Wandern-Touren mit Schlagwort „Schneeschuh“ stellt Prüfen auf Wunsch um (rückgängig machbar)
- Favoriten-Sportarten (Verwaltung): beim Aufzeichnen und Planen zuerst angeboten, „Mehr …“ mit allen Kategorien

## Version 3.58.0 – Komoot: Upload immer privat, Notiz und Pins, Komoot-Paket

- **Achtung:** Komoot gibt hochgeladenen Touren zuerst die Standard-Sichtbarkeit des Kontos. Steht sie auf „Jeder“, waren frühere Uploads öffentlich – unter Verwaltung → Hochladen & Planen → „Sichtbarkeit bei Komoot prüfen …“ nachsehen
- Nach dem Upload setzt Meine Touren die Tour auf „privat“ und prüft das; Anzeige „Bei Komoot: privat bestätigt“ bzw. Warnung „bitte in Komoot prüfen“ im Fenster und auf der Tourseite; „Bei Komoot auf privat setzen“ nur per Klick
- Notiz (als Beschreibung) und Pins (als Wegpunkte) gehen in der gesendeten GPX-Kopie mit (abschaltbar); Neuanmeldung bei abgelaufener Anmeldung, eigener User-Agent
- Komoot-Paket: ZIP mit GPX, Anleitung und einzeln gewählten Fotos (verkleinert, Ort vorgegeben entfernt) zum Selbst-Hochladen, auch für Betrachter

## Version 3.57.0 – Notizen, Fotos und Videos mit Mein Tourentagebuch abgleichen (Server-Seite)

- Neue Schnittstelle für das Tagebuch: `GET /api/tours/<id>/tagebuch` (Notiz mit Stempel „geändert am“, Foto- und Videoliste), verkleinerte Fotos, Videos nur mit `video=1`, `GET /api/tagebuch/uebersicht` für die Vorschau
- Schreiben nur mit Schreibrechten: `POST /api/tours/<id>/notiz` (zusammenführen statt überschreiben, bei Konflikt bleiben beide Fassungen), `…/photo` (verkleinert, Doppelte erkannt), `…/video` (nur mit `bestaetigt=1`, höchstens 200 MB je Video, 1 GB je Tour)
- Notizen bis 20 000 Zeichen; keine Änderung an der Oberfläche

## Version 3.56.0 – Wanderführer für Mein Tourentagebuch abrufbar

- Neue Schnittstelle `GET /api/guides/export` (nur lesend, auch für Betrachter): Bücher, Buchtouren mit Strecke und „gewandert“ im Dateiformat des Tagebuchs; Titelbilder nur mit `cover=1`
- Keine Änderung an der Oberfläche

## Version 3.55.1 – Lange Kennzahlen passen auf dem Handy in ihre Spalte

- Kennzahlen (Übersicht, Jahresansicht, Statistik, Tourseite): Zahlen wie „403.707 m“ ragen nicht mehr über die Karte hinaus, auch bei 320 px und großer Systemschrift; Desktop unverändert

## Version 3.55.0 – Plan und Ergebnis mit Karte, Geplant und Gelaufen getrennt

- Tourseite, Baustein „Plan und Ergebnis“: echte Karte mit beiden Strecken (Plan gestrichelt Indigo, gelaufen durchgezogen in der Sportfarbe, Start/Ziel, Ansicht passt auf beide)
- Zwei beschriftete Spalten „Geplant“ / „Gelaufen“ (mobil untereinander) mit Farbmarkierung wie in Karte und Legende, Name, Datum, Strecke, Aufstieg, Abstieg (neu), Dauer und Abweichung
- „Zum Plan“ und „Verknüpfung lösen“ gleich hoch und gleich breit, Text auf einer Höhe; SW mt-v139

## Version 3.54.1 – Fenster „Tour hochladen“ schließt nach dem Hochladen

- Nach erfolgreichem Hochladen (Komoot/Strava) schließt das Fenster von selbst; bei Fehler oder „schon vorhanden“ bleibt es offen und zeigt die Meldung

## Version 3.54.0 – Bilder der Übersicht bleiben im Browser

- Übersicht (Kopfbereich, Zuletzt unterwegs, An diesem Tag, Erinnerungen, Zuletzt aufgenommene Fotos, Wiederentdecken): alle Bildadressen mit Version; erneutes Öffnen und Neuladen: keine Bildanfrage (vorher 12 bzw. 22 bei 130 Touren).
- Zufällige Erinnerungen und „Wiederentdecken“ bleiben je Browser-Tab bis zum nächsten Tag gleich („Neu mischen“ bzw. „Andere Tour“ würfelt neu); „Wiederentdecken“ zeigt das Titelfoto der Tour.
- Feste Platzhalter ohne Layoutsprung; nur vorab erzeugte Bildgrößen (Erinnerungen groß 500 statt 600 px), das große Kopfbild wird für die letzten 8 Touren vorab erzeugt; Service Worker hält bis 2000 Bilder.
- Auch Statistik, Reisen, Schlagwörter, Jahresrückblick, Beste Fotos, PDF-Vorschau, 3D-Flug und Diashow laden Bilder mit Version; Freigaben unverändert.

## Version 3.53.0 – Wanderführer übersichtlich

- Wanderführer-Fortschritt: je Buch eine eingeklappte Karte mit Titelbild (oder Buch-Symbol), „x von y gewandert“ und Ring mit Prozent; die Tourenliste entsteht erst beim Aufklappen, in Blöcken zu 60. Aufgeklappte Bücher merkt sich das Gerät.
- Filter Alle / Offen / Gewandert, Suche über Bücher und Touren (Treffer klappen auf), Reihenfolge Buchreihenfolge / Nach Länge / Zuletzt gewandert; Zustand in der Adresse.
- „Offene Touren auf der Karte“ je Buch (Startpunkte, nur auf Wunsch aufgebaut).
- Titelbild je Buch selbst wählen (im Browser auf 400 px verkleinert, vom Server geprüft, in der Datenbank und damit in der Sicherung; nie aus dem Netz), entfernen; auch in der Wunschliste. Betrachter sehen Fortschritt und Titelbilder.

## Version 3.52.0 – Ein Foto je Tour in der Tourenliste

- Tourenliste (auch Suche, „An diesem Tag“, Karte „Touren im Ausschnitt“, Rückblick, Reisen): vorn eine feste Kachel mit einem Foto der Tour, ohne Fotos die Streckenform in der Farbe der Sportart.
- Stabile Wahl: Foto mit Sternen, sonst aus der Tourmitte ohne abgelehnte, unscharfe oder ausgeschlossene; wartet nie auf eine Berechnung.
- Ein Aufruf für alle Titelfotos (mit Bildversion, 15 kB gzip bei 800 Touren), Bilder nur für den sichtbaren Bereich; erneutes Öffnen und Neuladen der Liste: keine Bildanfrage. Startseite „Zuletzt unterwegs“ ohne Anfrage je Karte.
- Titelfotos werden nach dem Start und nach Import/Zuordnung vorab erzeugt; abschaltbar je Gerät („Fotos in der Tourenliste“ unter Darstellung).

## Version 3.51.0 – Schneller, ruhiger Foto-Abschnitt

- Tourseite: fester Foto-Streifen mit den besten bis zu 12 Fotos (feste Höhe, am Handy zum Wischen); „Alle … Fotos“ öffnet das Raster erst auf Wunsch und lädt in Blöcken zu 60 nach.
- Bilder mit Version in der Adresse (`&v=…`) darf der Browser behalten (`private, immutable`): erneutes Öffnen einer Tour mit 84 Fotos braucht keine Bildanfrage mehr (vorher 168 Nachfragen); ohne Version wie bisher.
- Streifenbilder werden nach Start, Import und Zuordnung im Hintergrund vorab erzeugt.
- Vollbild, Diashow, Auswahlmodus, Beste Fotos, Fotos auf Karte und Profil unverändert.

## Version 3.50.0 – Laufen und Schneeschuh wie im Tagebuch

- Läufe der Zepp-Uhr (Typ 1, Laufband 8) sind „Laufen“ statt „Wandern“; „Gehen“ und Wandern der Uhr bleiben Wandern. GPX mit „running“ wird Laufen.
- Schneeschuhwandern zählt als Wandern und trägt das Schlagwort „Schneeschuh“ (Statistik, Ziele, Bestwerte, Fitness, Rückblick, Planhilfe); Steilheit und Sicherheitsnotiz hängen am Schlagwort, Komoot/Strava bekommen weiter „Schneeschuh“.
- Einmaliger Umzug beim Start: sicher zuordenbare Zepp-Läufe werden umgestellt (nie eine selbst gewählte Sportart), die übrigen stehen unter Prüfen → „Läufe von der Uhr“ zur Wahl; vorher eine Kopie der Datenbank, jede Änderung im Protokoll.
- Damit zählen Meine Touren und Mein Tourentagebuch unter „Wandern“ dieselben Touren.

## Version 3.49.0 – App: Aufzeichnen im Fokus

- Android-App: „Aufzeichnen“ ist der mittlere, hervorgehobene Reiter (zeigt „Läuft“ mit Zeit, „Pausiert“, „Hochladen“) und die Startseite der App (umstellbar auf „Übersicht“).
- Aufzeichnungsseite neu geordnet: großer Start-Knopf, Sportart als Tasten, GPS-Zustand in Worten; unterwegs Zeit und Strecke sehr groß, große Knöpfe „Pausieren“ und „Beenden“ (mit Rückfrage statt Gedrückthalten); nach dem Beenden wird von selbst hochgeladen, ohne Netz später („Später senden, neue Aufzeichnung“).
- Die App meldet sich beim ersten Hochladen als Aufzeichnungsgerät an („Meine Geräte“: Modell, Android- und App-Version, zuletzt aufgezeichnet); die Touren gehören diesem Handy. Nur eine zufällige Installationskennung, keine Hardware-Kennung.
- Einrichtung und „Server nicht erreichbar“ der App im aktuellen Erscheinungsbild; die Aufzeichnung lässt sich auch ohne Server starten, pausieren und beenden.
- **Neue APK installieren**, damit die Geräteanmeldung greift; eine ältere App funktioniert weiter.

## Version 3.48.0 – Wächter, Darstellungs-Paare, Rückblick

- Sicherungs-Wächter: Warnleiste unter der Kopfzeile für Administratoren, wenn die letzte Sicherung zu alt, fehlerhaft oder nicht vorhanden ist (Knöpfe „Zur Sicherung“ und „Morgen erinnern“, im Fehlerfall nicht ausblendbar).
- „Touren holen (nur Knopf)“ ist die Darstellung „Nur Knopf“ von „Touren holen“ (ein Baustein weniger, alte Ansichten laden weiter).
- „Wie ist es gelaufen?“: Einordnung jeder Tour ohne Plan gegenüber den eigenen Touren und ähnlichen Touren (Teil von „Plan und Ergebnis“).
- Tourenliste am Handy: ruhige Karten, Filter hinter dem Knopf „Filter“.

## Version 3.47.1 – Fehlerkorrektur Notizbox

- Die Notizbox einer Tour wurde nach dem Ansehen einer langen Notiz bei allen Touren zu hoch. Der Browser hatte die automatisch vergrößerte Höhe als „gewählte Größe“ gemerkt. Jetzt werden nur noch selbst gezogene Größen gemerkt; ältere gemerkte Werte werden einmalig zurückgesetzt.

## Version 3.47.0 – Planung ausbauen

- Notizen & Quellen am Plan: mehrzeilige Notiz, Herkunft (eigene Planung, Komoot, Outdooractive, Wanderführer, Sonstiges) und bis zu 20 Links mit Art; nur http/https, serverseitig geprüft, nie automatisch abgerufen. Die Planliste zeigt „Notiz“ und „n Links“.
- „Passt die Tour zu mir?“ als Abschnitt der Planseite (Teil von „Sicher planen“): Form gegen die eigenen Touren der letzten 12 Monate (Median, Perzentil, Vergleich mit der längsten/höchsten Tour, Hinweis über 120 %) und Tageslicht am Startpunkt mit geschätzter Rückkehr (Datum, Startzeit, Pausenpuffer einstellbar). Orientierung, keine Sicherheitsgarantie.
- Neue Plan-Spalten per Migration, bestehende Pläne unverändert; neuer Endpunkt `GET /api/plans/{id}/hilfe`.

## Version 3.46.0 – Aufräumen im Code

- Dateigrößen (MB/GB, französisch Mo/Go) kommen aus einem Formatierer (`fmtGroesse`); die Einzel-Helfer für Dauer, Datum und Größe sind weg, die öffentlichen Seiten (Rückblick, Teilen, Ansicht, Diashow) nutzen dieselben Formatierer und die gewählte Sprache statt festem „de-DE“.
- Fenster: „Sicherung zurückspielen“ und alle Fenster der Seiten-Bausteine laufen über denselben Baustein wie die übrigen Fenster (`uiModal`); `modal()` ist entfernt. Abstände der Knopfzeilen in Fenstern sind einheitlich.
- Aufgeräumt: Knöpfe und Chips sind im Stylesheet an einer Stelle definiert, weniger Inline-Stile, Begriffe („Tempo“ = km/h, „Pace“ = min/km; im Englischen überall „Admin“, „Average speed“), veraltete Wörterbuchzeilen entfernt.
- Behoben: Auf der Statistik-Seite sitzen „Seite anpassen“ und „Ansichten“ auf dem Desktop bündig mit der Inhaltsspalte statt am rechten Fensterrand.

## Version 3.45.0 – Weniger Bausteine, klarere Namen

- Ein Baustein „Ziele“ statt vier („Jahresziel“, „Ziele“, „Jahresziel in Gefahr“, „Wochenziel“): Darstellung Balken, Ring oder „Nur Warnung“, Jahres- und/oder Wochenziele. Ziele (jetzt auch Wochenziele) werden nur noch in der Statistik unter „Ziele“ gepflegt; eigene Ziele der alten Bausteine wurden dorthin übernommen.
- Ein Baustein „Bestwerte“ statt „Rekorde“ und „Top-Touren“ (Anzahl 1, 3, 5 oder 10; Strecke, Aufstieg, Dauer, Tempo, stärkster Monat); der Abschnitt „Bestwerte“ der Statistik ist dieser Baustein.
- Katalogname = Titel auf der Seite, die Form steht in der Beschreibung; kein Baustein heißt wie ein Abschnitt seiner Seite. Tourseite: Bausteine ohne Tourbezug in der zugeklappten Gruppe „Allgemein (nicht zu dieser Tour)“.
- Gespeicherte Ansichten, Vorlagen, Export-Dateien und Ansichtscodes mit den alten Kennungen laden weiter (Umzugstabelle im Server und in der Oberfläche).

## Version 3.44.0 – Fitness-Einordnung

- Neuer Baustein „Fitness-Einordnung“ (nur im Katalog, Kategorie Zahlen): Umfang gegen die WHO-Empfehlung, Regelmäßigkeit und altersbezogene Intensität der letzten 12 Wochen mit Gesamtwert, Einordnung in Worten und Trend. Orientierung, keine medizinische Aussage.
- Das Geburtsjahr (nur das Jahr) bleibt privat im Konto; nie in Freigaben, Exporten oder bei Betrachtern.
- Übersicht am Handy: Zepp-Knopf allein in der ersten Zeile, „Seite anpassen“ und „Ansichten“ nebeneinander darunter.

## Version 3.43.0 – Karten-Paket

- Bedienkästen der Karte in fester Reihenfolge (Jahr, Sportarten | Strecken, Heatmap, Fotos | Standort, Touren im Ausschnitt | Seite anpassen); Standort-Knopf heißt „Mein Standort“; Schalter melden ihren Zustand.
- Panels der Karte (Streckenfarbe, Ebenenwahl, Blatt „Filter & Ebenen“) schließen gleich – Esc, Klick daneben, Auslöser, Seitenwechsel, Fenster, Bearbeiten – und sind nie zugleich offen; feste Stapelordnung.
- Handy: eine Zeile mit Standort, „Filter & Ebenen“ und „Seite anpassen“ statt Wischstreifen; „Touren im Ausschnitt“ nur noch einmal (Baustein oder Knopf).
- Übersicht am Handy: Zepp-Schnellknopf so groß wie „Seite anpassen“/„Ansichten“; Lauftext „Zepp-Abruf läuft …“.

## Version 3.42.0 – Ein Dialog, ein Schalter, ein Knopf

- Alle früheren `.modal`-Fenster laufen über die zentrale Funktion `uiModal` (Rahmen wie `uiConfirm`): Esc schließt, Fokusfalle, Fokus zurück zum Auslöser, Klick daneben, Räumen beim Seitenwechsel; gleiche Titelgröße, am Handy dieselbe Karte.
- Knopfreihenfolge überall gleich (Abbrechen links, Hauptknopf rechts), „Schließen“ immer sekundär, Löschen rot gefüllt.
- Ein Schalter für jede An/Aus-Einstellung (statt Auswahlfeld „an/aus“, „ja/nein“ und gemischter Häkchen), „an“ ist überall gelb (auch Filter-Chips im Dialog).
- „Seite anpassen / Ansichten“ steht auf jeder anpassbaren Seite ganz oben rechts; „Links verwalten“ heißt „Links dieser Tour“.

## Version 3.41.0 – Eine Sprache, ein Zahlenformat

- Fehlerbehebungen: Fotoauswahl-Leiste lesbar und beim Seitenwechsel weg (H1), Benutzermenü schließt mit Esc und Seitenwechsel (C3), Tournamen werden nicht mehr übersetzt (A7), Panel „Streckenfarbe“ bei 1280 px im Bild (E1).
- Einheitliche Begriffe in de/en/fr/es inkl. Servertexte: Aufstieg/Abstieg, Strecke, Sicherung, Sportart, Darstellung (Automatisch/Handy/Computer), „Ansicht“ nur für gespeicherte Layouts, Orte & Ausrüstung, Rekorde.
- Zentrale Formatierer (`01-format.js`) für Dauer („1:55 Std.“ / „h“), Strecke, Höhe, Tempo, Pace und Datum mit Zahlenformat je Sprache.
- Kontrast: `--bad` im Dunkelmodus, deaktivierte Knöpfe.

## Version 3.40.0 – Wiederherstellung in der Oberfläche, 3D-Flug mit Bedienleiste

- Verwaltung → Sicherung & Zugang: **Sicherung zurückspielen** für Administratoren – Sicherung des Servers wählen oder ZIP hochladen, ohne Root-Shell.
- Vorprüfung ohne Änderung (ZIP, Datenbank, Programmversion, Umstellung an einer Kopie) mit Zahlen „in der Sicherung“ gegenüber „heute“ und klarer Aussage, was ersetzt wird und was nicht enthalten ist.
- Ausdrückliche Bestätigung (Kontrollkästchen), serverseitig über ein kurzlebiges Token an genau die geprüfte Datei gebunden.
- Vorher automatisch eine Sicherheitskopie („vor-wiederherstellung“, in derselben Liste); Tausch im laufenden Betrieb über die Backup-Schnittstelle von SQLite; bei einem Fehler automatisch zurück.
- Umzugspakete, fremde, defekte und zu große Dateien werden mit verständlicher Meldung abgelehnt; `deploy/restore.sh` bleibt.
- 3D-Flug, freie Kamera: Bedienleiste rechts (Kompass, Drehen, Neigen, „Von oben“, „Schräg“, „Hinter der Tour“, Hilfe) statt „Drehen“-Modus; Zwei-Finger-Wischen dreht und neigt um den Tourpunkt, Pinch und Mausrad zoomen; Einstellung „Bedienung: Automatisch / Maus / Touchpad“; einmaliger Hinweis.

Einzelheiten: [docs/versionen/3.40.0.md](versionen/3.40.0.md)

## Version 3.39.0 – App-Start ohne Wettlauf, Soll/Ist an der Tourseite, Touchpad im 3D-Flug

- App-Start: `boot()` läuft erst nach dem letzten Skript (kein „… is not defined“ mehr auf langsamen Rechnern).
- Karte: „Touren im Ausschnitt“ als ein einziges Fenster über den Bedienfeldern (Esc, Fokus); Heatmap-Hinweis erklärt den Unterschied.
- Verwaltung: Warnmeldungen, Backup-Hinweise und „Umzug auf einen neuen Server“ übersetzt.
- Tourseite: Karte „Plan und Ergebnis“ (Soll/Ist, gestrichelte Plan-Linie, Link, Verknüpfung lösen); `GET /api/tours/{id}/plan`.
- 3D-Flug: Drehen/Kippen mit Touchpad (Knopf „Drehen“, Umschalt+Ziehen, Zweifinger seitwärts, Alt+Wischen, Pfeiltasten).

Einzelheiten: [docs/versionen/3.39.0.md](versionen/3.39.0.md)

## Version 3.38.1 – Fehlerbehebung: Verwaltungs-Reiter in allen Sprachen, Baustein „Geplante Touren“

- Verwaltung: Die Karten landeten in der englischen, französischen und spanischen Oberfläche großteils im Reiter „Übersicht“ (Zuordnung über deutsche Titel, die schon übersetzt waren). Jetzt sprachunabhängig über den deutschen Originaltitel (`data-de`); alle Karten sind in de/en/fr/es im selben Reiter.
- Baustein „Geplante Touren“: zeigt nur offene Pläne; neue Einstellung „Gegangene Pläne auch zeigen“ (Standard aus) mit „gegangen am …“ und Soll/Ist-Zeit; verworfene nie; Leer-Zustand „Keine offenen Pläne.“

Einzelheiten: [docs/versionen/3.38.1.md](versionen/3.38.1.md)

## Version 3.38.0 – Sicher planen

- Sicherung robust: Platzprüfung, `.part`-Datei, ZIP- und Datenbankprüfung, atomares Umbenennen; Fehler sichtbar, gute Sicherungen bleiben; eine Warnschwelle (36 h); Fehler der Sicherung vor dem Update werden gemeldet.
- Verwaltung: Knopf „Letzte Sicherung prüfen“ (Probelauf im Temp-Ordner, Zahlen, Ergebnis gemerkt) und ehrlicher Hinweis, was nicht in der Sicherung ist.
- Planseite: Machbarkeits-Check gegen die eigenen Touren der letzten 12 Monate (drei Stufen mit Symbol, konkrete Zahlen, Gesamtzeit und reine Gehzeit beschriftet), aria-Beschriftungen.
- Pläne mit gelaufener Tour verknüpfen (Status, Vorschlag ab 80 % Überdeckung zum Bestätigen, Soll/Ist in der Planliste).

Einzelheiten: [docs/versionen/3.38.0.md](versionen/3.38.0.md)

## Version 3.37.2 – Zeitraum der Seite standardmäßig ausgeblendet, mit Erklärung

- Die Leiste „Zeitraum der Seite“ der Übersicht ist standardmäßig aus (Bausteine nutzen ihren eigenen Zeitraum); Schalter „Zeitraum der Seite anzeigen“ in „Seite anpassen“, je Ansicht gespeichert (Layout-Feld `zrbar`).
- Ein wirksamer Seitenzeitraum (Adresse `?z=…`, zuletzt gewählt, in der Ansicht gespeichert) blendet die Leiste immer ein.
- Erklärung in der App: „Was ist das?“ beim Schalter, „Hilfe“ in der Leiste, „Gerade gilt: …“ in den Baustein-Einstellungen; Handbuch ergänzt.

Einzelheiten: [docs/versionen/3.37.2.md](versionen/3.37.2.md)

## Version 3.37.1 – Mobilansicht: schlanke Werkzeugzeile, ruhige Karte

- Karte (Handy): Die Bedienfelder wurden nach dem Laden höher (Reihe von 54 auf 110 px), weil „Seite anpassen / Ansichten“ erst spät als zweizeiliger Kasten in die Reihe kam. Jetzt ein einzeiliger Kasten, kein Höhensprung mehr.
- Übersicht (Handy): eine Werkzeugzeile (Seite anpassen, Ansichten als Menü, Zeitraum als Chip „Zeitraum: 2025“ mit aufklappender Auswahl) statt rund 440 px hoher Zeilen; Tastatur und Sprachausgabe (aria-expanded, aria-controls, Escape).
- Andere Seiten mit Seitenanpassung: dieselbe einzeilige Werkzeugzeile. Desktop unverändert.

Einzelheiten: [docs/versionen/3.37.1.md](versionen/3.37.1.md)

## Version 3.37.0 – Neue Bausteine

- Lückenprüfung zuerst: „Heute vor X Jahren“ gab es schon (Baustein „heutevor“), „Belastung und Erholung“ und „Ausrüstung“ waren großteils vorhanden; gebaut wurden nur die echten Lücken.
- Neu: Baustein „Jahreszeiten und Wetter“ (Touren und Kilometer je Jahreszeit und Monat; Temperaturen nur aus lokal gespeicherten Wetterdaten, sonst ehrlicher Hinweis, nie ein Abruf).
- „Belastung und Erholung“: Wochenansicht (8 oder 12 Wochen) mit Belastung laut Uhr, Touren, Kilometern und Ruhetagen; „ohne Angabe“ zählt nie als 0.
- „Ausrüstung“: Prozent des Limits, Warnsymbole (! ab 90 %, × ab 100 %) zusätzlich zur Farbe, Warnungen zuerst.

Einzelheiten: [docs/versionen/3.37.0.md](versionen/3.37.0.md)

## Version 3.36.0 – Bedienung der Seitenanpassung

- Bausteine duplizieren (Kopie mit denselben Einstellungen direkt dahinter, nur bei mehrfach nutzbaren Bausteinen).
- Rückgängig und Wiederholen im Bearbeitungsmodus (Knöpfe, Strg/Cmd+Z, bis 50 Schritte, mit Ansage für Vorlesehilfen).
- Gruppen: mehrere Bausteine zu einem einklappbaren Abschnitt bündeln (Titel frei, Zustand je Benutzer gemerkt); Vorlage „Mit Gruppe“.
- Eigene Handy-Anordnung (Umschalter „Desktop | Handy“ mit Vorschau im schmalen Rahmen); ohne sie gilt die Desktop-Reihenfolge.
- Ansichten teilen per Layoutcode oder Link (nur Layout und Einstellungen, serverseitig geprüft); Server prüft Gruppen und Handy-Anordnung streng, alte Layouts bleiben gültig.

Einzelheiten: [docs/versionen/3.36.0.md](versionen/3.36.0.md)

## Version 3.35.0 – Eigene Kennzahlen weiterentwickeln

- Ziel mit barrierefreiem Fortschrittsbalken, Rest bis zum Ziel und „Im Plan?“ (gleichmäßiges Soll, nur als Text und Marke, ohne Warnfarbe).
- Trendpfeil ↑ ↓ → mit Prozent und Differenz, neutral; Vergleich wählbar mit Zeitraum davor, Vorjahr oder Vormonat.
- Sparkline als SVG-Linie (Wochen-, Monats- oder Jahreswerte vom Server, begrenzt), Säulen oder aus.
- Antippen öffnet die zugehörigen Touren mit den Filtern der Kennzahl (bei Rekorden die Rekordtour); Hinweis, wenn ein Filter nicht genau abbildbar ist.
- Dialog mit einklappbaren Gruppen Ziel, Vergleich, Verlauf, Antippen; Server prüft die neuen Felder streng.

Einzelheiten: [docs/versionen/3.35.0.md](versionen/3.35.0.md)

## Version 3.34.0 – Fotos und Karte anpassbar, Galerie mit Vorschau, Zeitraum der Seite

- Fotos-Seite und Karte bestehen aus Bausteinen (verschieben, ausblenden, einklappen, Breite); die Karte bleibt Hauptbaustein, ihre Bedienfelder sind einzeln anpassbar. Neue Bausteine: Foto-Kennzahlen, Fotos je Jahr, Karten-Kennzahlen, Touren im Kartenausschnitt, Legende; sechs neue Vorlagen.
- „Baustein hinzufügen“ zeigt Live-Vorschauen mit den echten Daten (lazy, nicht bedienbar, mit Rückfall auf Beispielwerte), Hinweis „Bereits auf dieser Seite“.
- Zeitraum der Seite: eine Leiste (Alle, Dieses Jahr, Letzte 12 Monate, Vorjahr, Jahr, Von–bis) für alle zeitbezogenen Bausteine der Übersicht, je Baustein überschreibbar, per Adresse teilbar; Statistik mit neuem Knopf „Vorjahr“.
- Behoben: „Alben & Tags“ auf der Reisen-Übersicht.

Einzelheiten: [docs/versionen/3.34.0.md](versionen/3.34.0.md)

## Version 3.33.0 – Reisen als anpassbare Seiten

- Reise-Seite und Reisen-Übersicht bestehen aus Bausteinen: verschieben, ausblenden, einklappen, Breite wählen; ein Layout für alle Reisen, je Benutzer gespeichert.
- Neue Bausteine: Reise-Kennzahlen, Kilometer je Tag, Reise-Diashow, Reisen-Kennzahlen, Reisen je Jahr.
- Ansichten, fünf neue Vorlagen, Export und Import wie bei den anderen anpassbaren Seiten.

Einzelheiten: [docs/versionen/3.33.0.md](versionen/3.33.0.md)

## Version 3.32.0 – Erinnerungen-Kachel einstellbar

- Die Kachel „Erinnerungen“ auf der Übersicht ist einstellbar und in der Größe änderbar.

Einzelheiten: [docs/versionen/3.32.0.md](versionen/3.32.0.md)

## Version 3.31.1 – Diashow-Link mit Tourname

- Der Tourname steht bei jedem Foto der geteilten Diashow, auch ohne Konto; beim Teilen erscheint ein Datenschutz-Hinweis.
- Ältere Links funktionieren unverändert, bekommen die Namen aber nicht nachträglich.

Einzelheiten: [docs/versionen/3.31.1.md](versionen/3.31.1.md)

## Version 3.31.0 – Import-Knopf je nach Uhr

- Beschriftung und Funktion des Import-Knopfs richten sich nach den verbundenen Konten (Zepp, Garmin, Suunto).
- Der Schnell-Knopf in der Kopfzeile ist abschaltbar; neuer Baustein „Touren-Knopf“ für das Raster.
- Suche ohne Akzente und Apostrophe: „reunion“ findet „Réunion“, „strasse“ findet „Straße“.

Einzelheiten: [docs/versionen/3.31.0.md](versionen/3.31.0.md)

## Version 3.30.0 – Zepp-Import auf der Übersicht

- Großer Import-Knopf als Baustein und Schnell-Knopf „⟳ Zepp“ in der Kopfzeile, auf dem Handy ohne Scrollen erreichbar.

Einzelheiten: [docs/versionen/3.30.0.md](versionen/3.30.0.md)

## Version 3.29.0 – Diashow-Link für Jahr und Sammlung, Baustein „Ziele“

- Diashow-Link für ein Jahr oder eine Sammlung; Baustein „Ziele“ auf der Übersicht.
- Puls und Gehzeit für eigene Kennzahlen; kompakterer Bausteinkopf im Bearbeitungsmodus; robustere Browser-Tests.

Einzelheiten: [docs/versionen/3.29.0.md](versionen/3.29.0.md)

## Version 3.28.0 – Eigene Kennzahlen

- Eine eigene Kennzahl ohne Programmierung zusammenstellen: „Seite anpassen“ → „Baustein hinzufügen“ → Eigene Kennzahlen → „Erstellen“ (Übersicht und Statistik).

Einzelheiten: [docs/versionen/3.28.0.md](versionen/3.28.0.md)

## Version 3.27.0 – Geschwindigkeit bei vielen Touren, Vollbild in der Android-App

- Gemessen mit 800 synthetischen Touren: Seiten bauen sich deutlich schneller auf (z. B. Übersicht beim zweiten Aufruf 1223 → 481 ms).
- Die Android-App zeigt Vollbild aus der Seite (z. B. Diashow und Video) wieder an.

Einzelheiten: [docs/versionen/3.27.0.md](versionen/3.27.0.md)

## Version 3.26.0 – Jahresrückblick als teilbare Seite

- Der Jahresrückblick wird zu einem Link, der ohne Konto geöffnet und sauber als PDF gedruckt werden kann.
- Was gezeigt wird, wählst du vorher; der Server liefert nur Gewähltes aus.

Einzelheiten: [docs/versionen/3.26.0.md](versionen/3.26.0.md)

## Version 3.25.0 – Teilen mit Ansicht

- Ein Freigabelink zeigt die Tour in einer gewählten Ansicht (z. B. nur Karte und Fotos, ohne Puls, Notizen oder Wetter).
- Die Auswahl gilt serverseitig: Nicht Gewähltes verlässt den Server nicht.

Einzelheiten: [docs/versionen/3.25.0.md](versionen/3.25.0.md)

## Version 3.24.1 – Zwei Fehler behoben

- Dauer „2:60 Std.“ statt „3:00 Std.“ korrigiert.
- Herzfrequenz stand bei einer älteren gespeicherten Reihenfolge hinter Fotos und Einstieg.

Einzelheiten: [docs/versionen/3.24.1.md](versionen/3.24.1.md)

## Version 3.24.0 – Qualität und Feinschliff

- Keine neuen großen Funktionen: Härtung, bessere Auffindbarkeit und ruhigeres Bearbeiten auf kleinen Schirmen.

Einzelheiten: [docs/versionen/3.24.0.md](versionen/3.24.0.md)

## Version 3.23.0 – Hinweis-Bausteine

- Bausteine, die sich nur zeigen, wenn es einen Anlass gibt; sonst belegen sie keinen Platz. Im Bearbeitungsmodus steht ein gestrichelter Platzhalter.

Einzelheiten: [docs/versionen/3.23.0.md](versionen/3.23.0.md)

## Version 3.22.0 – Statistik als anpassbare Seite

- Die Statistikseite lässt sich wie Tourseite und Übersicht gestalten (Bausteine, Ansichten, Vorlagen, Export/Import).
- Globaler Filter oben (Sportart und Zeitraum) für alle Bausteine.

Einzelheiten: [docs/versionen/3.22.0.md](versionen/3.22.0.md)

## Version 3.21.0 – Ansichten, Vorlagen, Export

- Jede anpassbare Seite kann mehrere benannte Ansichten haben (z. B. „Wandern“, „Rad“, „Kompakt“).
- Fertige Vorlagen; eine Ansicht lässt sich als Datei sichern und auf ein anderes Gerät oder Konto übertragen.

Einzelheiten: [docs/versionen/3.21.0.md](versionen/3.21.0.md)

## Version 3.20.0 – Raster und seitenübergreifende Bausteine

- Auf breiten Bildschirmen stehen kleine Abschnitte nebeneinander.
- Bausteine sind nicht mehr an eine Seite gebunden, z. B. „Dein Jahr“ auch auf der Tourseite.

Einzelheiten: [docs/versionen/3.20.0.md](versionen/3.20.0.md)

## Version 3.19.0 – Konfigurierbare Bausteine

- Bausteine der Übersicht lassen sich nach Sportart, Zeitraum, Kennzahlen und Titel einstellen.
- „Dein Jahr“ ist ein richtiger Baustein, den man mehrfach mit verschiedenen Filtern hinzufügen kann.

Einzelheiten: [docs/versionen/3.19.0.md](versionen/3.19.0.md)

## Version 3.18.0 – Mehr Bausteine

- 24 neue Bausteine (12 für die Tourseite, 12 für die Übersicht), im Katalog mit Kategorien und Suche.

Einzelheiten: [docs/versionen/3.18.0.md](versionen/3.18.0.md)

## Version 3.17.0 – Seite anpassen und Bausteine

- Tourseite und Übersicht selbst zusammenstellen: Abschnitte ziehen, ausblenden, auf- oder zuklappen, auf die andere Seite legen.
- Fertige Bausteine aus einem Katalog hinzufügen; ohne Anpassung bleibt alles wie bisher.

Einzelheiten: [docs/versionen/3.17.0.md](versionen/3.17.0.md)

## Version 3.16.1 – Fehlerkorrektur Genauigkeitseinschätzung

- Touren, die nur wegen Lücken oder Pausen auffallen, bleiben nicht mehr dauerhaft in „Auffällige Touren“: Sie lassen sich als geprüft markieren (und wieder zurücknehmen).

Einzelheiten: [docs/versionen/3.16.1.md](versionen/3.16.1.md)

## Version 3.16.0 – Tourseite schlanker

- Die Tourseite zeigt nur noch die Strecke; die ausführliche Auswertung steht auf einer eigenen Unterseite. Keine Daten gehen verloren.

Einzelheiten: [docs/versionen/3.16.0.md](versionen/3.16.0.md)

## Version 3.15.0 – Neue Tourseite

- Neu gegliederte Tourseite mit klaren Gruppen, einheitlichen einklappbaren Abschnitten und einer Sprung-Leiste.

Einzelheiten: [docs/versionen/3.15.0.md](versionen/3.15.0.md)

## Version 3.14.0 – Ähnliche Touren im Vergleich

- Neuer einklappbarer Abschnitt auf der Tourseite: dieselbe Strecke früher und später im Vergleich.

Einzelheiten: [docs/versionen/3.14.0.md](versionen/3.14.0.md)

## Version 3.13.0 – Genauigkeit der Uhren: Sammel-Korrektur

- Schneller und übersichtlicher; Sammel-Korrektur, jede Änderung nur nach deiner Bestätigung und rücknehmbar.

Einzelheiten: [docs/versionen/3.13.0.md](versionen/3.13.0.md)

## Version 3.12.0 – Belastung, Ermüdung, Tempo nach Steigung

- Neue Abschnitte, berechnet nur aus vorhandenen Daten; fehlt etwas, erscheint der Abschnitt nicht.

Einzelheiten: [docs/versionen/3.12.0.md](versionen/3.12.0.md)

## Version 3.11.0 – „Training laut Uhr“

- Neuer Abschnitt auf der Tourseite für Touren, die mit einer Zepp-Uhr aufgezeichnet wurden: nur, was die Uhr glaubwürdig geliefert hat.

Einzelheiten: [docs/versionen/3.11.0.md](versionen/3.11.0.md)

## Version 3.10.1 – „Was liefert diese Uhr?“

- Diagnose, welche Daten eine Uhr wirklich liefert und welche die App noch nicht nutzt; nur lesend.

Einzelheiten: [docs/versionen/3.10.1.md](versionen/3.10.1.md)

## Version 3.10.0 – „Genauigkeit“ je Uhr

- Unter Meine Geräte zeigt jede Geräte-Karte, was die Uhr liefert und wie genau sie misst; nur lesend.

Einzelheiten: [docs/versionen/3.10.0.md](versionen/3.10.0.md)

## Version 3.9.7 – Handzuordnungen aufräumen

- „Auf automatisch umstellen“ und „Alle Handzuordnungen zurücksetzen“ unter Meine Geräte.

Einzelheiten: [docs/versionen/3.9.7.md](versionen/3.9.7.md)

## Version 3.9.6 – Falsche Handzuordnungen erkennen

- Hinweis bei Zuordnungen, die dem Zeitraum ihres Geräts widersprechen, mit „Zurücksetzen“.

Einzelheiten: [docs/versionen/3.9.6.md](versionen/3.9.6.md)

## Version 3.9.5 – Zuordnung zu Uhren findet mehr Touren

- Auch Touren mit leicht abweichenden Zeiten werden erkannt (Überlappung mindestens 60 %, Länge ±35 %).

Einzelheiten: [docs/versionen/3.9.5.md](versionen/3.9.5.md)

## Version 3.9.4 – „Unbekanntes Gerät“ behoben

- Touren aus Komoot oder Dateien, die mit der Uhr aufgezeichnet wurden, erhalten das passende Gerät.

Einzelheiten: [docs/versionen/3.9.4.md](versionen/3.9.4.md)

## Version 3.9.3 – Ältere Amazfit-Uhren

- Modellvorschlag „Vermutlich …“ für Uhren vor Zepp OS (z. B. Amazfit Stratos, Verge, Pace).

Einzelheiten: [docs/versionen/3.9.3.md](versionen/3.9.3.md)

## Version 3.9.2 – Zepp-Uhren automatisch erkannt

- „Geräte aus Zepp ermitteln“ schlägt den echten Modellnamen aus der offiziellen Zepp-Geräteliste vor.

Einzelheiten: [docs/versionen/3.9.2.md](versionen/3.9.2.md)

## Version 3.9.1 – „Meine Geräte“ überarbeitet

- **Neue Oberfläche:** je Gerät eine Karte (Bild oder Symbol, Name, Art/Modell, Zeitraum „seit 03/2024 · aktuell“, Anzahl Touren, Status), Aktionen im Menü „⋮“, Anlegen/Bearbeiten und „Touren zuordnen“ in eigenen Dialogen mit Hilfetexten.
- **Gerätefoto:** eigenes Foto je Gerät (wird auf 512 px verkleinert, liegt in `<Datenordner>/devices/<id>.jpg`, in Sicherung und Umzugspaket enthalten). Schnittstelle: `POST/GET/DELETE /api/my-devices/{id}/photo`. Es werden keine Produktfotos aus dem Internet geladen.
- **Geräte aus Zepp ermitteln:** `POST /api/devices/zepp-probe` liest den Zepp-Verlauf und gruppiert nach der Quellenkennung (`source`); `POST /api/devices/zepp-apply` legt die bestätigten Geräte an. Die Kennung wird am Gerät gespeichert (Spalte `devices.zsrc`) und bevorzugt bei der Zuordnung.

Einzelheiten: [docs/versionen/3.9.1.md](versionen/3.9.1.md)

## Version 3.9.0 – Messwerte der Geräte und „Meine Geräte“

- **Messwerte:** Die Tourseite zeigt – zusätzlich zu Puls und Höhe – Geschwindigkeit/Pace, Schritt- oder Trittfrequenz, Schrittlänge, Leistung, Temperatur, Atemfrequenz, Bodenkontaktzeit, vertikale Oszillation und Luftdruck, Kalorien und Trainingseffekt. **Nur, was das Gerät wirklich geliefert hat** (FIT, GPX, TCX, Zepp); die Geschwindigkeit wird sonst aus GPS und Zeit berechnet und als „berechnet“ gekennzeichnet. Ablage je Tour in `tracks/<id>.met.json` (höchstens 600 Stützstellen), enthalten in Sicherung und Umzugspaket. Bestand: Verwaltung → Zepp-Import → „Messwerte nachladen“. Schnittstelle: `GET /api/tours/{id}/metrics`.
- **Meine Geräte** (Verwaltung → „Touren holen“): Aufnahmegeräte selbst anlegen und benennen, mit Art, Modell und Zeitraum. Die Zuordnung der Touren geschieht automatisch nach Art der Quelle und Datum (neue Uhr = altes Gerät „bis“, neues „ab“), je Tour oder für einen Zeitraum von Hand änderbar. Schnittstelle: `/api/my-devices`, `POST /api/devices`, `PATCH/DELETE /api/devices/{id}`, `POST /api/tours/{id}/device`.

Einzelheiten: [docs/versionen/3.9.0.md](versionen/3.9.0.md)

## Version 3.8.0 – Freigegebene Links

- Ein Platz für alle Tour- und Diashow-Links („Freigegebene Links verwalten“).

Einzelheiten: [docs/versionen/3.8.0.md](versionen/3.8.0.md)

## Version 3.7.8 – Höhe aus der Uhr abgleichen

- Der Höhenverlauf einer Uhr mit Luftdruck-Sensor (z. B. Amazfit Balance 2) kann die GPS-/Komoot-Höhe ersetzen.

Einzelheiten: [docs/versionen/3.7.8.md](versionen/3.7.8.md)

## Version 3.7.7 – Fehlerbehebungen und Härtung

- Nach einer Durchsicht des Programmcodes.

Einzelheiten: [docs/versionen/3.7.7.md](versionen/3.7.7.md)

## Version 3.7.6 – Tour löschen überall

- „Tour löschen“ gibt es auf jeder Tourseite, auch bei Komoot-Touren (nur hier oder auch bei Komoot).

Einzelheiten: [docs/versionen/3.7.6.md](versionen/3.7.6.md)

## Version 3.7.5 – 3D-Flug: Bedienelemente blenden aus

- Die Bedienelemente blenden sich beim Abspielen aus; ein Tipp auf die Karte bringt sie zurück.

Einzelheiten: [docs/versionen/3.7.5.md](versionen/3.7.5.md)

## Version 3.7.4 – 3D-Video ohne weiße Flächen

- Vor der Aufnahme lädt ein Schnelldurchlauf alle Kartenkacheln und Höhendaten vor.

Einzelheiten: [docs/versionen/3.7.4.md](versionen/3.7.4.md)

## Version 3.7.3 – 3D-Flug: Foto oben links

- Das beim Vorbeifliegen eingeblendete Foto steht oben links unter der Titelleiste.

Einzelheiten: [docs/versionen/3.7.3.md](versionen/3.7.3.md)

## Version 3.7.2 – Nebenseiten geschützt, Liniensymbole

- Freigabe-Seite, Diashow und Passwort-Zurücksetzen laufen unter der Content-Security-Policy.
- Liniensymbole statt Emojis; bessere Lesbarkeit im Dunkelmodus.

Einzelheiten: [docs/versionen/3.7.2.md](versionen/3.7.2.md)

## Version 3.7.0 – neue Startseite

- **Startseite:** Aufmacher „Zuletzt unterwegs“ mit Foto oder Streckenform, Wegweiser-Zahlen, Puls-Hinweis und Blättern durch die letzten Touren; „Dein Jahr“ mit Vergleich zum Vorjahr bis zum heutigen Tag, Monatsbalken und Zielen; die letzten Touren als Karten; „An diesem Tag“ und Erinnerungen.
- **Statistik → Übersicht:** Die bisherige Übersicht (alle Zahlen, Jahre, Sportarten, Ziele, Diagramme, Bestwerte) ist jetzt der erste Reiter der Statistik.

## Version 3.6.0 – neues Erscheinungsbild, aufgeräumtes Menü, Entwicklermodus

- **Menü:** sechs Hauptpunkte (Übersicht, Karte, Touren, Reisen, Fotos, Statistik). „Statistik“ fasst Auswertung und Rekorde zusammen (oben umschaltbar). Die Verwaltung liegt hinter dem Zahnrad rechts oben; „Prüfen & Aufräumen“ ist ein Reiter der Verwaltung.
- **Erscheinungsbild:** Abschnitte als ruhige Flächen statt Linien, einheitliche Knöpfe und Eingaben, Gelb nur noch für die Hauptaktion und die Wegweiser; gezeichnete Symbole statt Emojis in der Handy-Leiste und im Tour-Menü. Der Backup-Hinweis erscheint nur noch auf der Startseite und in der Verwaltung.
- **Entwicklermodus:** Selbsttest, App-Test, die Suche nach verlorenen Aufzeichnungen und der Token-Test sind ausgeblendet; das Protokoll zeigt nur die letzten Zeilen. Einschalten: Verwaltung → Übersicht → „Entwickleransichten anzeigen“ (gilt pro Browser).

## Version 3.5.1 – Pulskurve geglättet, Stile aufgeräumt

- **Pulskurve:** geglättet (gleitender Mittelwert); Messlücken (Pausen) erscheinen als weicher, gestrichelter Übergang statt als harte Gerade. Kennzahlen und Zonen rechnen weiter mit den Rohwerten.
- **Stile:** Rund 600 Inline-Stilangaben in den Vorlagen sind durch Hilfsklassen ersetzt (pixelgleich, per Bildvergleich über 59 Ansichten geprüft). Schriftgrößen folgen einer festen Skala (12–44 px); ein Test verhindert Abweichungen.

## Version 3.5.0 – Aufräumen und Absichern

- **Puls vollständig:** Backup enthält die Pulsdateien, Betrachter-Konten sehen die Pulskarte, die Spur-Korrektur behält den Puls, der GPX-Export enthält Zeit und Puls. Maximalpuls einstellbar (Verwaltung → „Heimatort und Puls“).
- **Schutz-Header:** `nosniff`, Schutz vor Einbettung, Referrer-Policy für alle Antworten; für die Hauptoberfläche eine Content-Security-Policy ohne Inline-JavaScript.
- **Einheitliche Oberfläche:** Gleiche Abstände zwischen Abschnitten, ein Einzug für Überschrift und Inhalt auf dem Handy, gleich hohe Eingaben und Knöpfe, Verwaltungs-Reiter zum Wischen, vollständige Menüleiste auch auf schmaleren Bildschirmen; die Einrichtungs- und Fehlerseite der Android-App im selben Erscheinungsbild.
- **Test-Image:** Ein manuell gestarteter Docker-Build erzeugt nur noch den Tag `test` (`ghcr.io/hilde0407/meine-touren:test`); `latest` ändert sich erst mit einer veröffentlichten Version.

## Version 3.4.6 – Puls aus FIT-Dateien

Der FIT-Import (Garmin, Suunto, Wahoo u. a., auch über das Garmin-Konto) übernimmt jetzt die Herzfrequenz. Bereits importierte Touren bekommen sie nicht nachträglich; Dateien erneut zu importieren, wird als Duplikat übersprungen (die Tour vorher löschen, wenn der Puls gewünscht ist).

## Version 3.4.0 – Puls und bessere 3D-Kamera

- **Herzfrequenz direkt von der Uhr:** Der Zepp-Import (Verwaltung → Import) übernimmt jetzt auch den Puls und speichert ihn im GPX (`gpxtpx:hr`). GPX/TCX-Dateien mit Puls (z. B. aus Gadgetbridge) werden ebenfalls verstanden. Weder Komoot noch Strava werden benötigt.
- **Pulskarte in der Tourseite:** Verlauf, Ø/Max/Min und Zeit in fünf Pulszonen. Maximalpuls standardmäßig 185 bpm (Einstellung `hr_max`) oder der höchste gemessene Wert. Bereits importierte Touren: Verwaltung → Zepp-Import → „Puls nachladen“ ergänzt den Puls nachträglich (Touren, Notizen und Fotos bleiben unverändert). Auch „Zepp-Import starten“ gleicht jetzt ab: Für jedes Zepp-Training, zu dem es schon eine Tour gibt (gleicher Start oder gleiche Strecke – auch aus Komoot oder GPX-Dateien), wird der Puls ergänzt.
- **3D-Flug:** Im Modus „Kamera folgt“ weicht die Neigung Bergen automatisch aus (Auswahl „Neigung: automatisch“; feste Werte bleiben möglich). Der Reiseflug („3D-Flug über alles“) fliegt die Touren nacheinander ab: zwischen zwei Touren steigt die Kamera auf, überfliegt die Lücke mit sanft an- und abschwellendem Tempo und sinkt über der nächsten Tour wieder ab.

## Version 3.3.0 – Heimatort

In der **Verwaltung** gibt es das Feld **Heimatort**: Ort oder Adresse suchen (OpenStreetMap), Treffer anklicken, „Einstellungen speichern“. Touren in der Nähe (bis etwa 60 km) zählen dann nicht als Reise. Ohne Eintrag erkennt die App den Heimatort wie bisher aus deinen Touren. Die Android-App nutzt dieselbe Oberfläche; in **Mein Tourentagebuch** 1.2 ersetzt die Ortssuche die Eingabe von Koordinaten.

## Version 3.2.0 – Erzählung teilen, Kommentare für Besucher, Orte im Rückblick

- **Diashow mit Kommentaren:** Beim „Diashow senden“ gibt es die Option „Besucher dürfen Fotos kommentieren“. Die Diashow-Seite zeigt dann 💬 an jedem Foto; Gäste schreiben ohne Konto (Name optional, am Autor steht „(Gast)“, höchstens 5 Kommentare pro Minute und Link, 500 Zeichen). Der Besitzer sieht und löscht die Kommentare in der Erzählung. Ohne die Option sieht und schreibt niemand Kommentare. Schnittstellen: `GET|POST /api/public/<Token>/comments`. Bedenke: Das ist nur sinnvoll, wenn der Server von außen erreichbar ist (Funnel, siehe README).
- **Erzählung teilen und drucken:** Auf der Erzählungsseite erzeugt „🔗 Teilen (mit Kommentaren)“ den Diashow-Link (30 Tage, Kommentare erlaubt) und kopiert ihn; „🖨 Drucken“ druckt die Zeitleiste mit Ortsnamen, Fotos und Kommentaren oder speichert sie als PDF. Kommentare stehen jetzt auch als Text unter den Fotos der Zeitleiste.
- **Orte im Jahresrückblick:** Seite und PDF zeigen „Orte des Jahres“ (Startorte mit Touren und Kilometern, Zahl der Regionen und Länder).
- **3D-Flug mit Multitouch:** In der freien Kamera zoomen zwei Finger (spreizen/zusammenziehen), drehen die Ansicht (verdrehen) und kippen sie (beide Finger nach oben/unten). Jede eigene Bewegung schaltet „Kamera folgt“ automatisch auf „Kamera frei“.
- **Fotostandorte in der Erzählung:** Jedes Foto erscheint als 📷 an seinem Aufnahmeort; ohne GPS im Foto wird die Stelle aus der Aufnahmezeit auf der Strecke berechnet. Klick zeigt das Foto, ein weiterer Klick öffnet es groß mit Kommentaren.
- **Docker-Image** (siehe README, Abschnitt Docker), Tourseite ohne Aufblitzen der Einzelknöpfe.
- **Fotos aus der App:** „Fotos hinzufügen …“ auf der Tourseite funktioniert in der Android-App bereits über die Dateiauswahl des Handys; Fotos während der Aufzeichnung gibt es über die Kamera im Aufnahme-Panel.

## Version 3.1.0 – Kommentare zu Fotos

In der **Erzählung** (Tourseite → „📖 Erzählung“) lässt sich jedes Foto anklicken: Es öffnet sich groß, darunter stehen die Kommentare (mit Name und Zeit) und ein Eingabefeld. Kommentare lassen sich löschen; die Zahl der Kommentare erscheint als 💬 am Vorschaubild. Schnittstelle: `GET /api/tours/<id>/comments`, `GET|POST /api/photos/<id>/comments`, `DELETE /api/comments/<id>`. Beim Löschen eines Fotos verschwinden seine Kommentare. Außerdem erscheint bei Komoot-Touren der Knopf „⬇ GPX“ nicht mehr doppelt. Die Knöpfe der Tourseite sind jetzt auch am Rechner nach Themen in drei Menüs sortiert: **Ansehen** (Erzählung, 3D-Flug, Tourblatt), **Teilen & Export** (Link/Diashow senden, Links verwalten, GPX) und **Bearbeiten** (alles, was die Tour verändert, gegliedert in Beschriften, Strecke und Höhen, Abgleich und Upload, Entfernen). In der Erzählung steht unter jeder Station der **Ortsname** (📌, aus OpenStreetMap, zwischengespeichert; ohne Internet bleibt die Zeile leer).

## Version 3.0.0 – die App begleitet die ganze Tour

Server 3.0.0 / App 3.0.0 fassen die Etappen 2.10–2.13 zusammen: **Offline-Speicher** in der App (auch ohne HTTPS), **Live-Ansicht** beim Aufzeichnen (nächste Abbiegung, Rest, Ankunft, Höhenprofil mit Standort), **Wegpunkte** mit Schnellnotiz und die **Erzählung** zur Tour, **Wetterwarnung** unterwegs und der **Live-Standort-Link** für Kontakte – alles in Deutsch, Englisch, Französisch und Spanisch. Die Einzelheiten stehen in den folgenden Abschnitten.

## Version 2.13.0 – Wetterwarnung und Live-Standort-Link (Server 2.13 / App 2.9)

Während einer Aufzeichnung fragt die App alle 15 Minuten beim Server die Vorhersage für den Standort ab (`/api/weather/alert`, Open-Meteo, 10 Minuten Zwischenspeicher je 0,1°-Zelle) und warnt per Benachrichtigung und Sprachansage vor Gewitter (bis 4 h), Starkregen, Sturmböen ab 60 km/h, Schnee/Frost und Temperatursturz ab 8 Grad (je bis 3 h voraus); jede Warnart höchstens einmal pro Stunde, abschaltbar im Aufzeichnen-Dialog. Unter *Aufzeichnen* erstellt „📡 Live-Standort für Kontakt teilen“ einen Link (3 Stunden bis 3 Tage, ohne Konto, jederzeit widerrufbar über `DELETE /api/live/link/<Token>`), der den letzten gemeldeten Standort auf einer Karte zeigt (Seite `/pub/live/<Token>`, aktualisiert alle 20 s). Voraussetzung: *Verwaltung → Standort teilen* ist nicht „Aus“, die Serveradresse ist HTTPS und für den Kontakt erreichbar (öffentliche Adresse, z. B. Tailscale Funnel); die Basisadresse stammt aus „Öffentliche Adresse“ (E-Mail-Einstellungen) oder der aufgerufenen Adresse.

## Version 2.12.0 – Offline, Live-Ansicht und Wegpunkte (Server 2.10–2.12 / App 2.7–2.8)

Die App speichert alles, was sie vom Server lädt (Seiten, Daten, Strecken, kleine Fotos, Kartenkacheln), auf dem Handy und zeigt es ohne Verbindung weiter an (Hinweisband „Offline“); unter *Verwaltung → Offline-Nutzung* lädt „Alle Touren offline“ Daten und Strecken aller Touren vor. Beim Aufzeichnen mit Route zeigt die Live-Ansicht die nächste Abbiegung, Rest-Kilometer, geschätzte Ankunft und das Höhenprofil mit dem eigenen Standort (das Profil wird beim Laden der Route einmal berechnet und auf dem Handy gemerkt); zusätzlich gibt es die Ansagen „Halbzeit“ und „Noch fünf Kilometer“. Mit **📍 Wegpunkt setzen** hält man unterwegs per Schnellnotiz (Rast, Aussicht, Quelle, Gabelung …) oder eigenem Text einen Ort fest; die Wegpunkte gehen als GPX-`wpt` mit der Tour auf den Server und erscheinen dort als Liste und Marker. **📖 Erzählung** (Tourseite) fügt Start, Wegpunkte, Foto-Gruppen und Ziel zu einer Zeitleiste mit Karte zusammen.

## Version 2.9.0 – Sprachansagen auf der Strecke (Server 2.8.0 / App 2.6.0; mehrsprachig ab Server 2.9.0 / App 2.6.1)

Vor dem Start unter *Aufzeichnen* eine **geplante Tour** (Verwaltung der Tourplanung) oder eine **frühere Tour zum Nachgehen** als „Route mit Sprachansagen“ wählen. Die App erkennt die Abbiegestellen selbst aus der Strecke und sagt sie in der Sprache der Oberfläche an (Deutsch, Englisch, Französisch oder Spanisch) – auch bei ausgeschaltetem Bildschirm und über Kopfhörer:
- „In 100 Metern rechts abbiegen“, kurz vorher „Jetzt rechts abbiegen“ (bei höherem Tempo früher); liegen zwei Abbiegungen dicht beieinander: „…, danach links abbiegen“. Leichte Richtungswechsel heißen „leicht links halten“, enge „scharf links abbiegen“, Spitzkehren „Kehre nach links“.
- „Du bist vom Weg abgekommen“ (mehr als 40 m neben der Strecke, bei schlechtem GPS entsprechend mehr) mit Abstand zur Route, alle 90 s wiederholt; „Wieder auf dem Weg“, sobald du zurück bist.
- „Noch ein Kilometer bis zum Ziel“ und „Du hast das Ziel erreicht“.
- Ist die Route beim Start noch weit weg, sagt die App das einmal und beginnt die Führung erst, wenn du auf der Strecke bist. Rundwege (Start = Ziel) werden richtig behandelt.
- Während der Aufnahme lassen sich die Ansagen mit einem Haken ein- und ausschalten; *Testansage* prüft Lautstärke und Stimme. Die Strecke erscheint blau auf der Karte der Aufzeichnung und wird nach dem Beenden wieder entfernt.
- Die Ansagen nutzen die Sprachausgabe von Android (Einstellungen → Sprachausgabe; für eine gute deutsche Stimme ggf. „Sprachdaten installieren“). Es gibt keine Kartendaten-Navigation: Die Abbiegungen kommen aus der Form der Strecke, es werden keine Wegnamen genannt.

## Version 2.7.4 – Fotos aus der App in einer anderen Zeitzone (Server 2.7.4 / App 2.5.1)

Die App schickt mit jedem Foto-Upload die Zeitzone des Telefons mit. Hat die Kamera keine Zeitzone ins Foto geschrieben, trägt der Server sie nach. Vorher wurde die Aufnahmezeit als Ortszeit des Servers gedeutet – war das Handy z. B. auf den Kanaren (UTC+0) und der Server in Deutschland, lag das Foto eine Stunde neben der Tour und wurde nicht zugeordnet.

## Version 2.7.3 – Abgelaufene Diashow-Links

Wer einen abgelaufenen oder zurückgezogenen Link öffnet, sieht eine verständliche Seite statt einer Fehlermeldung: bei Ablauf mit dem Datum und dem Hinweis, einen neuen Link anzufordern, sonst mit dem Hinweis auf einen abgeschnittenen oder zurückgezogenen Link.

## Version 2.7.1 – Fotos auf der Karte

Der Knopf „Fotos“ zeigt jetzt auch Fotos ohne eigenen Aufnahmeort (GPS): ihre Position wird aus der Aufnahmezeit auf dem Track der Tour berechnet und als blassere Punkte gezeigt („Position aus der Uhrzeit berechnet“). Fotos mit GPS bleiben unverändert. Der Knopf zeigt die Anzahl, z. B. „Fotos (312)“.

## Version 2.7.0 – Info und Heimatorte

Im Menü „Mehr“ (Handy) bzw. im Benutzermenü (Computer) zeigt „Info“ die laufende Version der Android-App und des Servers sowie die Ersteller (Volker Hildebrand und Claude).

**Heimatorte:** Orte, an denen du dich allgemein aufhältst (Zuhause, Zweitwohnsitz, Stammgebiet), erkennt die App selbst – ein Gebiet von etwa 30 km, in dem sehr viele Touren (mindestens 8 und 10 % aller) über mindestens 8 verschiedene Monate gestartet wurden. Touren dort zählen nie als Reise; ein Urlaubsort, den man nur ab und zu besucht, bleibt eine Reise.

## Version 2.6.1 – Reisen: nur noch echte Reisen

Unter „Reisen“ stehen nur noch echte Reisen: Touren weit weg von zu Hause an mindestens **4 Tagen** am Stück. Wochenend- und Kurzausflüge (auch in Hessen) erscheinen dort nicht mehr; sie bleiben als normale Touren erhalten und lassen sich über Tags/Alben gruppieren. Eine Reise, die du selbst bearbeitet hast (Name/Zeitraum), bleibt immer sichtbar. Mehrere Reisen im selben Bundesland bekommen eindeutige Namen („Hessen – Rhön (Mai 2024)“). Die Mindestdauer steht in der Einstellung `trip_min_days` (Standard 4).

## Version 2.6.0 – E-Mail, Passwort vergessen und Zwei-Faktor-Anmeldung

- **E-Mail-Adresse:** Beim Einrichten und beim Anlegen jedes Benutzers ist jetzt eine E-Mail-Adresse Pflicht. Bestehende Benutzer tragen sie unter „Konto & Freigaben“ nach (Bestätigung mit dem Passwort); Administratoren können sie dort auch für andere ändern.
- **E-Mail-Versand einrichten (Verwaltung → Automatik & Meldungen → „E-Mail-Versand“):** SMTP-Server, Port, Verschlüsselung, Benutzername und Passwort deines E-Mail-Anbieters (bei Yahoo, GMX, Gmail meist ein eigenes „App-Passwort“), Absenderadresse und die öffentliche Adresse der App (`https://…ts.net`), die in den Link der Mail kommt. Mit „Testmail an mich senden“ prüfen. Das Passwort liegt nur in der Systemdatenbank und wird nie wieder angezeigt.
- **Passwort vergessen:** Auf der Anmeldeseite „Passwort vergessen?“ → E-Mail-Adresse oder Name → Link per Mail (eine Stunde gültig, nur einmal benutzbar, höchstens 3 pro Stunde und Konto). Die Antwort ist immer gleich, man erfährt also nicht, ob eine Adresse bekannt ist. Nach dem Ändern werden alle Anmeldungen beendet und eine Hinweismail geschickt. Ohne eingerichteten Mailversand erscheint ein Hinweis, den Administrator zu bitten.
- **Zwei-Faktor-Anmeldung (Konto & Freigaben → „Zwei-Faktor-Anmeldung“):** jederzeit ein- und ausschaltbar. Einschalten: QR-Code mit einer Authenticator-App scannen (Google/Microsoft Authenticator, Aegis, 2FAS, Bitwarden …) und den Code bestätigen; danach werden 8 **Wiederherstellungscodes** einmalig angezeigt. Anmeldung: Name und Passwort, dann der 6-stellige Code (oder ein Wiederherstellungscode). Ausschalten und neue Wiederherstellungscodes brauchen Passwort **und** Code. Ein Code gilt nur einmal, nach 5 Fehlversuchen muss man neu beginnen. Geht das Handy verloren und es gibt keine Codes mehr, setzt ein Administrator die Zwei-Faktor-Anmeldung unter „Benutzer verwalten“ zurück.
- Hinweise: Das Zurücksetzen des Passworts umgeht die Zwei-Faktor-Anmeldung nicht. Betrachter-Zugänge (nur ansehen) haben keine Zwei-Faktor-Einstellung. Der QR-Code wird mit der mitgelieferten Bibliothek *qrcode-generator* (MIT) lokal erzeugt, es wird nichts nach außen geschickt.

## Version 2.5.2 – Aufgeräumte Tour-Ansicht am Handy

Statt elf Einzelknöpfen gibt es zwei große Knöpfe. „Teilen & Senden“ enthält Link senden, Diashow senden, Links verwalten, GPX-Datei und Tourblatt; „Bearbeiten“ enthält Umbenennen, Tags, Streckenfarbe, Höhen und Track korrigieren, Hochladen, Komoot-Abgleich und (abgesetzt, rot) Löschen – jeweils mit kurzer Erklärung. Am Computer bleibt alles unverändert.

## Version 2.5.1 – Diashow-Links genauer

„Diashow senden“ fragt vorher nach den Fotos (alle oder nur die besten 20/50) und der Gültigkeit (7 Tage, 30 Tage, unbegrenzt). Abgelaufene Links zeigen „nicht mehr gültig“, auch die Fotos sind dann gesperrt. In „Tour teilen“ steht je Link, bis wann er gilt und wie oft die Diashow angesehen wurde. Die Diashow zeigt die Uhrzeit des Fotos und hat einen Tempo-Knopf (3/5/8 s).

## Version 2.5.0 – Diashow per WhatsApp teilen, fester App-Schlüssel

In der Tour gibt es neben „Senden“ den Knopf „Diashow senden“. Er erzeugt einen Link, der ohne Benutzerkonto funktioniert, und öffnet das Teilen-Menü (WhatsApp, Signal, E-Mail …). Wer den Link öffnet, sieht die Fotos der Tour als Vollbild-Diashow (automatischer Wechsel alle 5 s, Wischen, Pause, Vollbild, Karte mit dem Track). WhatsApp zeigt in der Vorschau Titel und erstes Foto. Es werden nur die Fotos dieser einen Tour freigegeben (keine Konten, keine anderen Touren); ausgeblendete Fotos fehlen. Der Link lässt sich unter „Teilen“ der Tour (Eintrag „Diashow“) widerrufen. Betrachter können keine Links erzeugen.

**Fester App-Schlüssel (App 2.5.0):** Die APK wird jetzt immer mit demselben, im Repository liegenden Schlüssel (`android/app/mt-debug.jks`) signiert. Neue Versionen lassen sich dadurch **über die alte installieren, ohne zu deinstallieren** – die Aufzeichnungs-Backups auf dem Handy bleiben erhalten. *Einmalig* muss die bisherige App noch deinstalliert werden, weil sie mit einem anderen Schlüssel signiert war. Wer sicherer signieren will, hinterlegt wie bisher die vier GitHub-Secrets (siehe „APK bauen“); diese haben Vorrang. Hinweis: Der Schlüssel liegt öffentlich im Repository – das ist für eine privat genutzte App in Ordnung, ersetzt aber keine geheime Signatur.

**Testliste Fotos und Aufzeichnung (vor einer langen Tour, ca. 10 Minuten):**
1. Aufzeichnung starten, 2 Fotos aufnehmen (Modus „sofort“): Foto erscheint nach kurzer Zeit in der Tour, ohne Fehlermeldung.
2. Flugmodus an, ein Foto aufnehmen: Foto bleibt in „Wartende Fotos“; Flugmodus aus → wird hochgeladen.
3. Modus „am Ende“, Foto aufnehmen, Aufzeichnung beenden: Track und Foto kommen zusammen an.
4. Während der Aufnahme eine andere App öffnen und zurückkehren: Aufzeichnung läuft weiter, kein Punkteverlust.
5. „Beenden“ nur kurz antippen: nichts passiert; lange halten: Aufzeichnung stoppt.
6. In der Galerie prüfen, ob die Kopie der Fotos vorhanden ist.
Bei Fehlern: „Diagnose senden / kopieren“ (Verwaltung → Handy & App → Android-App) und mir schicken.

## Version 2.4.1 – Verwaltung neu geordnet

Sieben Reiter, jeder Bereich ist eine gleich gestaltete Karte: Übersicht (Zustand, Updates, Selbsttest, Protokoll), Touren holen (Komoot, Zepp, Uhren und Dateien, Wanderführer), Hochladen & Planen (Strava/Komoot-Upload, Tourplanung), Fotos, Automatik & Meldungen, Handy & App (Android-App, Standort teilen, verlorene Aufzeichnungen, App auf dem Startbildschirm) und Sicherung & Zugang. Das Protokoll ist eingeklappt; „Einstellungen speichern“ bleibt unten auf jedem Reiter erreichbar.

## Version 2.4.0 – Foto aufnehmen in der Android-App

Während einer Aufzeichnung gibt es den Knopf „📷 Foto aufnehmen“ (öffnet die Kamera-App; das Foto bekommt Aufnahmezeit und GPS-Position und landet zusätzlich in der Galerie unter „Meine Touren“). Vor dem Start wählst du, ob Fotos **sofort** auf den Server geladen werden (bei fehlender Verbindung wird automatisch erneut versucht) oder **gesammelt am Ende**, beim Speichern der Tour. Die Aufzeichnungsseite zeigt Zeit, Strecke, Auf- und Abstieg, aktuelle und höchste Höhe, Tempo, Durchschnitt und GPS-Genauigkeit. **Beenden** geht nur noch durch Gedrückthalten (1,5 Sekunden), versehentliches Antippen beendet nichts mehr. Auf der Karte steht beim eigenen Standort und beim Live-Standort der Benutzername. Fotos der Aufzeichnung kommen über `/api/rec-photos` in den Foto-Eingang und werden automatisch der Tour zugeordnet.

## Version 2.3.2 – Fehlerkorrektur: verlorene App-Aufzeichnungen

Bis 2.3.1 landeten Aufzeichnungen aus der Android-App (und Dateien über „Teilen“) bei mehreren Benutzern im Altbestand statt im eigenen Konto: der Server meldete „gespeichert“, die Tour war aber nirgends zu sehen. Ab 2.3.2 landen sie im richtigen Konto. Bereits verlorene Aufzeichnungen der letzten 30 Tage holt Verwaltung → „Verlorene App-Aufzeichnungen suchen“ (nur Administratoren) ins eigene Konto.

## Version 2.3.1 – Betrachter strenger, Sicherung der Aufzeichnungen

**Betrachter strenger:** Ein Betrachter darf nur Daten abrufen: keine PDFs (Tourblatt, Reise, Jahresrückblick), kein Umbenennen, keine Höhen- oder Zeitkorrektur, keine Foto-Änderungen, keine Notizen/Bewertungen/Tags, kein Teilen-Link. Erlaubt sind der GPX-Download einer Tour, die Diashow und die Fotos in der Tour und auf der Karte. Der Server erlaubt für diese Rolle nur eine feste Liste von Abfragen; die Oberfläche blendet die Bedienelemente zusätzlich aus.

**Sicherung der Aufzeichnungen (App 2.3.1):** Jede beendete Aufzeichnung wird vor dem Aufräumen zusätzlich auf dem Handy gesichert (die letzten 10). Unter „Aufzeichnen“ erscheinen sie als „Gesicherte Aufzeichnungen“ und lassen sich mit einem Tippen erneut auf den Server speichern. Ein Name ist nie nötig: bleibt das Feld leer, vergibt der Server einen automatischen Namen.

## Version 2.3.0 – Betrachter und Standort

Unter Konto & Freigaben → „Neuer Benutzer“ gibt es die Rolle **Betrachter (nur ansehen)**. Ein Betrachter sieht die Touren, Fotos, Reisen, Auswertung und die Karte des gewählten Benutzers, kann aber nichts ändern, nichts hochladen und hat weder Verwaltung noch Einstellungen (der Server lehnt alles außer Ansehen mit „403“ ab). Unter Verwaltung → „Standort teilen“ wird festgelegt, ob die zuletzt gemeldete Position des Besitzers sichtbar ist (Aus / nur während einer Aufzeichnung / immer). Die Android-App meldet sie während einer Aufzeichnung alle 30 Sekunden (dafür die neue APK installieren); auf der Karte erscheint sie als roter Punkt mit „vor x Min.“. Der Knopf „⌖ Ich“ zeigt jedem Benutzer den eigenen Standort als blauen Punkt. Es wird nur die letzte Position gespeichert. Die mobile Karte füllt jetzt den Platz zwischen Kopfzeile und Tab-Leiste, und „Mehr“ trennt die Hauptpunkte (Reisen, Auswertung, Geteilte Fotos) von Einstellungen & Prüfung.

## Version 2.2.1 – Reisen: mindestens zwei Kalendertage

Als Reise zählen nur Gruppen über mindestens zwei Kalendertage. Tagesausflüge sind keine Reise, auch mit mehreren Aufzeichnungen am selben Tag. Eine fälschlich erkannte Reise lässt sich auf ihrer Seite mit „Keine Reise“ aus der Liste entfernen. Unten in der Reisenliste steht „Entfernte Reisen“ zum Wiederherstellen. Die Touren selbst bleiben immer erhalten.

## Version 2.2.0 – Teilen und Smartphone-Ansicht

Auf Tourseite, Reise und Jahresrückblick gibt es „Senden“. In der App öffnet es das Android-Auswahlmenü (WhatsApp, Signal, E-Mail …). Bei einer Tour wird dafür ein Link ohne Anmeldung erzeugt (Anfang und Ende ausgeblendet). Der Link funktioniert für Empfänger nur, wenn der Server von außen erreichbar ist (z. B. Tailscale Funnel). Die Übersicht und die Filterleiste der Tourenliste sind auf dem Handy deutlich kompakter.

## Version 2.1.0 – Push-Meldungen

Trage in der Verwaltung unter „Benachrichtigung“ eine ntfy-Adresse ein (z. B. `https://ntfy.sh/mein-geheimes-thema`). Dann kommen Warnungen und neue Touren (Aufzeichnung, Teilen-Menü, Import) als Meldung. In der Android-App: Verwaltung → Android-App → „ntfy-App holen“, danach „In ntfy abonnieren“. Das Abschalten der Tour-Meldungen geht im selben Panel.

## Version 2.0.0 – Android-App

Native Android-App als „Hülle“ um die Weboberfläche mit GPS-Aufzeichnung, Teilen-Menü und PDF-Downloads. Beschreibung, APK-Bau und Hinweise stehen in der README im Abschnitt „Android-App“.

## Version 1.15

* **PDF-Berichte neu gestaltet:** Tourblatt, Reisebericht und Jahresrückblick haben jetzt einen farbigen Kopf mit Titel (auf Wunsch mit Titelfoto), Kennzahlen-Karten, Kartenbild mit Rahmen, Höhenprofil mit höchstem Punkt, Tabellen mit Zebra-Streifen und Tageszeilen, abgerundete Fotos mit Aufnahmezeit, Notiz und Bewertung (Tourblatt), Monatsdiagramm und Sportarten-Anteile (Jahresrückblick) sowie „Seite x von y“ in der Fußzeile.
* **Offline-Hinweis:** Ohne Verbindung zeigt die App oben einen gelben Hinweis; zuletzt gesehene Touren und Karten bleiben sichtbar (installierte App über HTTPS).

## Version 1.14

* **Teilen mit Meine Touren (Android):** Ist die App auf dem Handy installiert, erscheint sie im Teilen-Menü. GPX-, FIT-, TCX- und ZIP-Dateien (z. B. aus Garmin Connect oder Komoot) werden sofort als Tour übernommen, Fotos aus der Galerie landen im Eingang und werden im Hintergrund den Touren zugeordnet. Danach zeigt eine Ergebnisseite, was importiert wurde.
* **Handy-Installation:** Verwaltung → Übersicht → „Auf dem Handy“ erklärt die Installation, bietet „App installieren“ und zeigt, ob die Verbindung gesichert ist. Neu im Manifest: Verknüpfungen (Touren, Karte, Tour planen, Reisen) per langem Druck auf das App-Symbol.

## Version 1.13.1

* **Echte PDF-Berichte:** Tourblatt, Reisebericht und Jahresrückblick haben „⬇ PDF herunterladen“: Der Server erstellt eine fertige, saubere PDF-Datei (Text als Text, Karte mit Strecke, Höhenprofil als Grafik, Fotos, Statistik-Tabellen, Seitenzahlen) statt eines Bildschirmfotos. „Drucken“ bleibt als zusätzliche Möglichkeit. Fotos an/aus und Anzahl gelten auch hier. Neues Python-Paket: `reportlab` (wird beim Update automatisch installiert). Die Karte entsteht aus dem Kachel-Zwischenspeicher bzw. lädt fehlende Kacheln von OpenTopoMap; ohne Internet erscheint die Strecke auf heller Fläche.

## Version 1.13

* **Reisen bearbeiten:** In der Reise gibt es „✎ Reise bearbeiten“: Name und Zeitraum lassen sich ändern. Ein größerer Zeitraum nimmt alle Touren dieser Tage auf, ein kleinerer lässt Touren weg; Kilometer, Aufstieg und Statistik passen sich an. „Zurücksetzen“ stellt die automatische Erkennung wieder her.
* **Reisebericht als PDF:** „📄 Reisebericht (PDF)“ in der Reise öffnet eine druckbare Seite mit Karte (Tage in Farben), Statistik nach Sportart, Tag-für-Tag-Liste und den besten Fotos. Als Datei über „⬇ PDF herunterladen“ (auch am Handy).
* **Fotos im PDF wählbar:** In Tourblatt, Reisebericht und Jahresrückblick lässt sich über „Fotos im PDF“ einstellen, ob Fotos dabei sind und wie viele (3 bis 24). Die Wahl gilt appweit und wird gespeichert.

## Version 1.12.2

* **Tourplanung komplett abschaltbar:** Ist „Tourplanung“ unter Verwaltung → „Touren & Quellen“ aus, sind neben den Schaltflächen und der Seite auch alle Planungs-Schnittstellen der App gesperrt.

## Version 1.12.1

* **Update aus der Oberfläche:** Nach dem Neustart wartet das Update-Skript bis zu 90 Sekunden auf den Dienst (vorher 2 Sekunden – bei großen Datenbanken ein falscher „fehlgeschlagen“-Alarm). Bei einem Fehler zeigt die Oberfläche jetzt die echte Ursache statt eines allgemeinen Hinweises; das vollständige Protokoll liegt unter `/var/lib/meine-touren/update.log`.

## Version 1.12

* **Tourplanung ein- und ausschaltbar:** Unter Verwaltung → „Touren & Quellen“ → „Tourplanung“. Ist sie aus, verschwinden alle „Tour planen“-Schaltflächen. Ist sie an, wählst du den Routing-Dienst: **brouter.de** (öffentlich), **eigener BRouter auf diesem Server** (mit Installationsbefehl direkt in der Oberfläche) oder **anderer BRouter-Server im Netz**. „Verbindung testen“ prüft die Adresse und meldet fehlende Karten-Kacheln.
* **Statistik nach Sportart** bei Reisen, Alben und Etappen: je Sportart Touren, Kilometer, Aufstieg, Abstieg, Stunden, Ø km/h und längste Tour, dazu eine Gesamtzeile; die Kennzahlen oben zeigen jetzt auch den Gesamtabstieg.

## Version 1.11.1

* **Notizfeld:** Die Box wuchs beim Tippen mit jedem Zeichen weiter. Jetzt richtet sich die Höhe nach dem Text und nie darunter nach der gemerkten/gezogenen Größe.

## Version 1.11

* **Planung über bekannte Wege:** Die Punkte der Tourplanung werden jetzt über Wege und Straßen aus OpenStreetMap verbunden (Dienst [BRouter](https://brouter.de), Profil je nach Sportart: Wandern/Ski/Schneeschuh „hiking-mountain“, Rennrad „fastbike“, MTB „mtb“, sonst „trekking“). Gestrichelt gezeichnet wird eine gerade Linie, wo kein Weg gefunden wurde. Ein Klick auf einen Abschnitt wählt ihn aus; **„Alternativen anzeigen“** zeigt bis zu drei weitere Routen mit Länge und Aufstieg, ein Klick auf eine Alternative übernimmt sie. „Wegen folgen“ lässt sich ausschalten (gerade Linien; geladene GPX-Strecken und Wanderführer-Touren werden nie umgeroutet). Gespeicherte Pläne merken sich Punkte und gewählte Alternativen.
  **Datenschutz:** Zum Verbinden werden die Koordinaten der geplanten Punkte an brouter.de gesendet. Wer das nicht möchte, trägt unter Verwaltung → „Touren & Quellen“ → „Routenplanung“ die Adresse eines eigenen BRouter-Servers ein oder schaltet „Wegen folgen“ aus.

## Version 1.10

* **Touren planen:** Unter „Touren“ (und in der Wunschliste) führt „🗺 Tour planen“ zur Planung. Punkte in die Karte klicken (ziehen, Rechtsklick entfernt) oder eine **GPX-Datei laden** oder eine Tour aus dem **Wanderführer** übernehmen. Die App zeigt Länge, Auf- und Abstieg, höchsten Punkt und das Höhenprofil (Höhen aus dem Geländemodell) und schätzt die **Zeit nach deinem eigenen Tempo**: Aus deinen bisherigen Touren der Sportart wird gelernt, wie lange du je Kilometer und Höhenmeter brauchst (Gesamtzeit inklusive Pausen, mit Spanne). Bei zu wenig Archiv gelten Standardwerte. Pläne lassen sich mit Notiz speichern, wieder laden, löschen und als GPX herunterladen. Die Punkte werden geradlinig verbunden (kein Wege-Routing) – für Wege entlang von Pfaden also dicht klicken oder eine fertige GPX-Strecke laden.

## Version 1.9

* **Schneller Start der Übersicht:** Die Seite wartet nicht mehr auf die Streckenlinien und die „Wie oft gelaufen?“-Auswertung – beides wird nachgereicht (Mini-Strecken erscheinen kurz danach, 🔁 ebenso). Der Server hält die Streckenlinien fertig im Speicher (mit ETag, bei unveränderten Daten antwortet er nur noch „304“), rechnet die Wiederholungs-Auswertung nur neu, wenn sich Touren oder Strecken ändern (nicht mehr bei jeder Datenbankänderung), und erzeugt die Vorschaubilder der Übersicht nach dem Start im Hintergrund vor (gedrosselt, alle 3 Stunden nachgeholt).
* **Wetter und Schneelage:** Zur Tour zeigt die Wetterzeile bei Schnee zusätzlich Schneehöhe, Neuschnee der 3 Tage davor und Schneefall während der Tour (Open-Meteo, grobe Modelldaten). Ältere Wetterdaten werden dafür einmal nachgeladen.
* **Vergleich dieser Strecke:** Bei wiederholten Strecken zeigt ein Balkenvergleich alle Begehungen mit Dauer und Tempo, Bestzeit mit 🏆 und „x. schnellste von n“.
* **Tagebuch:** Eigene Bewertung mit 1–5 Sternen je Tour (★ in der Tourliste, Filter „Alle Bewertungen / ab ★★★ …“). Die Notiz zur Tour gibt es jetzt auch bei lokalen Touren; die Notizbox **merkt sich ihre Größe** und wächst mit dem Text, sodass er ganz lesbar ist.
* **Sicherheitsnotiz** bei Skitouren, Skifahren, Schneeschuh und Bergtouren: Lawinenwarnstufe 1–5, Gruppe, mitgeführte Notfallausrüstung (LVS, Sonde, Schaufel, Helm, Airbag …) und Notiz. Reine Dokumentation, kein Lawinenlagebericht.
* **Ziele je Sportart-Gruppe:** Ziele können jetzt auch für „Alle Rad-Sportarten“, „Alle Ski-Sportarten“, „Zu Fuß“ oder „Laufen und Langlauf“ gelten. Ohne Ziele im neuen Jahr bietet die Übersicht „Ziele aus dem Vorjahr übernehmen“ an.
* **Oberflächenpasswort in der Oberfläche:** Unter Verwaltung → „Sicherung & Zugang“ lässt sich das gemeinsame Passwort jetzt setzen, ändern und aufheben (nur Betrieb ohne Benutzerverwaltung; gespeichert wird nur ein Hash). Ein per `UI_PASSWORD` festgelegtes Passwort bleibt weiter möglich, ist dann aber nur dort änderbar.

## Version 1.8

* **Kennzahlen passend zur Sportart:** Unter den Grunddaten einer Tour steht eine zweite Zeile mit Werten, die zur Sportart passen – Wandern/Bergtour/Schneeschuh: Gehzeit, Pausen, Steigrate (m/h), steilster Abschnitt; Rad: Ø in Bewegung, Höchsttempo, Pausen, Anteil bergauf/bergab; Skitour/Skifahren: Aufstiegs- und Abfahrtszeit, Abfahrtshöhenmeter, Höchsttempo, steilster Abschnitt und Anteil der Strecke über 30°; Laufen: Pace. Die Werte werden aus den Streckenpunkten berechnet (GPS-Rauschen wird geglättet).
* **Steigung auf der Karte:** Der Knopf „⛰ Steigung“ direkt auf der Tourkarte färbt die Strecke nach Steilheit ein (mit Legende). Bei Skitouren und Schneeschuh-Touren sind Abschnitte über 30° Hangneigung violett markiert.
* **Jahreszeit:** In der Tourliste filtert „Sommerhalbjahr (Mai–Okt) / Winterhalbjahr (Nov–Apr)“. Touren auf der Wunschliste haben eine beste Jahreszeit (ganzjährig / Sommer / Winter); passt sie zur aktuellen Jahreszeit, steht „passt jetzt“ dabei.
* **Ausrüstung:** Unter „Auswertung“ legst du Rad, Schuhe, Ski … an (Name, Art, Sportarten, Zeitraum, optional „Wechsel-Hinweis ab … km“). Die App zählt Kilometer, Höhenmeter und Touren automatisch mit und warnt mit „bald wechseln“ (ab 90 %) und „Wechsel fällig“. Im Tourdetail steht die zugeordnete Ausrüstung; mit ✎ lässt sie sich für diese eine Tour ändern („automatisch nach Sportart und Datum“ oder eigene Auswahl).

## Version 1.7.3

* **Diashow mit Vollbild auf Touchgeräten:** Oben rechts erscheinen Knöpfe für Vollbild (⛶), Pause und Schließen; sie blenden sich nach 3 Sekunden aus und kommen per Tippen in die Bildmitte zurück. Tippen links/rechts oder Wischen blättert, der Bildschirm bleibt während der Diashow an (wo der Browser das erlaubt). Am Computer weiterhin Leertaste, Pfeiltasten und F. **iPhone:** Safari erlaubt dort keinen Vollbildmodus für Webseiten – die Seite zeigt einen Hinweis; mit „Zum Home-Bildschirm“ öffnet die App ohne Browserleiste (iPad und Android unterstützen Vollbild direkt).

## Version 1.7.2

* **Fehlerbehebung Updates (seit 1.7.0):** Durch die neue Reiter-Verwaltung wurde der Update-Bereich verschoben und doppelt angelegt; „Jetzt prüfen“ löste einen Fehler aus. Behoben. Außerdem nennt der Update-Bereich jetzt den Grund, wenn GitHub nicht erreichbar ist (z. B. keine Verbindung, Anfragelimit).

## Version 1.7.1

* **Unbenutzte Fotos aufräumen:** Auf der Seite „Fotos“ gibt es „🧹 Unbenutzte Fotos aufräumen …“, solange Fotos keiner Tour zugeordnet sind. Der Dialog zeigt Anzahl, Speicherplatz und eine Stichprobe und lässt dich **Jahre auswählen**; erst danach ist „Löschen“ möglich. Gelöscht werden nur die Kopien in der Fotobibliothek der App, nie Originale; die Fotos tauchen beim nächsten Import nicht wieder auf. Zum Zeitpunkt des Löschens wird neu geprüft, welche Fotos noch ohne Tour sind.

## Version 1.7

* **Verwaltung neu geordnet:** Statt einer langen Seite mit Klappbereichen gibt es fünf Reiter nach Aufgaben – *Übersicht* (Zustand, Updates, Protokoll, Selbsttest), *Touren & Quellen* (Komoot, Zepp, Garmin/Suunto/Dateien, Strava, Wanderführer), *Fotos*, *Automatik* und *Sicherung & Zugang* (Backup, Zugriffsschutz, Offline). „Einstellungen speichern“ bleibt auf jedem Reiter unten sichtbar. Der zuletzt gewählte Reiter wird gemerkt; Adressen wie `#/admin?tab=fotos` führen direkt hin.
* **Wie oft gelaufen?** Die App erkennt Touren, die dieselbe Strecke gehen (Länge ±20 %, mindestens 85 % der Strecke innerhalb von 60 m, auch in Gegenrichtung). In der Tourliste steht dann „🔁 3×“, im Tourdetail „Diese Strecke bist du schon 3-mal gegangen – das war das 2. Mal“ mit Links zu den anderen Begehungen.

## Version 1.6.3

* **Foto-Import, Kartenvorschau:** Aufnahmezeiten ohne Zeitzonenangabe werden in der Zeitzone des Servers gelesen, nicht in der des Browsers. Auf Reisen (Browser in anderer Zeitzone als der Server) stimmte sonst die Vorschau „x von y Fotos liegen auf der Strecke“ nicht. Der eigentliche Import war nicht betroffen.
* Automatische Tests auf GitHub: zwei fehlerhafte Annahmen in den Tests korrigiert (Dateireihenfolge, Backup-Ordner).

## Version 1.6.2

* **Fehlerbehebung Reisen:** Die Titelfotos der Mehrtagestouren fehlten bei Reihen, deren Fotos nicht unter den ersten 5000 Fotos der Bibliothek lagen. Die Kachel holt sich jetzt je Tour ein Foto direkt vom Server (`/api/tour-covers`).

## Version 1.6.1

* **Fehlerbehebung Höhenprofil:** Die gelben Foto-Marker erschienen nicht, wenn die Fotos keine GPS-Position haben (Zuordnung über die Aufnahmezeit rechnete mit falscher Zeitbasis). Jetzt werden sie über die Zeit richtig platziert.

## Version 1.6

* **Beste Fotos einer Tour:** Im Tourdetail wählt „⭐ Beste Fotos“ aus allen Fotos die 10 besten. Berücksichtigt werden Sternebewertungen aus Lightroom (aus der Datei oder einer gleichnamigen `.xmp`-Begleitdatei; „abgelehnt“ fällt heraus), die Schärfe (unscharfe Fotos fallen heraus) und die Verteilung über die Tour. Dazu gibt es „Diashow der besten“; das Tourblatt nutzt dieselbe Auswahl (6 Fotos). Ohne Sternebewertung entscheidet die Schärfe. Die Schärfe wird beim ersten Mal berechnet (bei vielen Fotos ein paar Sekunden) und gespeichert.

## Version 1.5

* **Kamerauhr-Hinweis:** Prüfen → „Kamerauhr“ zeigt Touren der letzten 90 Tage, bei denen die Foto-Zeiten nicht zum Aufnahmeort passen (Kamerauhr/Zeitzone falsch). „Korrigieren“ verschiebt die Fotos um die erkannte Differenz, „Ignorieren“ merkt sich die Tour.
* **Mehrtagestouren aufräumen:** Reisen → „＋ Mehrtagestour bilden …“ benennt Touren eines Zeitraums auf einen Schlag („Name – Tag N“); in der Gesamtansicht benennt „✎ Reihe umbenennen“ alle Etappen gemeinsam. Die Kacheln unter Reisen zeigen ein Foto aus der Mitte der Reihe.
* **Tourblatt:** Im Tourdetail „📄 Tourblatt“ – eine druckbare Seite mit Kennzahlen, Karte, Höhenprofil und bis zu 6 Fotos (Drucken → als PDF speichern).
* **Höhenprofil mit Fotos:** Gelbe Punkte im Profil markieren, wo ein Foto entstanden ist; Klick öffnet das Foto, der Mauszeiger darüber zeigt die Stelle auf der Karte.
* **Wunschliste:** Auswertung → Wanderführer: Touren aus den hinterlegten Wanderführern vormerken, mit Länge (und Aufstieg, wenn die GPX-Datei Höhen enthält). Bereits gegangene Touren sind markiert. Für schon früher hochgeladene Führer fehlt der Aufstieg, bis die GPX-Dateien erneut hochgeladen werden.
* **Jahresziele mit Prognose:** zusätzlich zur Hochrechnung das voraussichtliche Erreichungsdatum, bei Rückstand die nötige Wochenleistung.
* **Touren teilen (Familie):** Freigegebene Touren anderer Benutzer lassen sich unter „Geteilte Fotos“ samt Strecke und passenden Fotos in die eigene Sammlung übernehmen (als Kopie; der Besitzer behält seine Tour unverändert).
* **Offline-Nutzung:** Die Web-App merkt sich zuletzt geladene Daten, Karten und kleine Fotos; ohne Verbindung erscheint ein Hinweisband. Verwaltung → „Für Offline vorbereiten“ lädt die letzten 8 Touren samt Kartenkacheln vorab. Voraussetzung ist HTTPS (oder localhost). Beim Abmelden wird der Daten-Zwischenspeicher gelöscht.

## Version 1.4

* **Ursache statt Vermutung:** Unter Prüfen → Unplausible Touren steht bei jeder Tour, woran es liegt (nicht aufgezeichnete Zeiten, GPS-Ausreißer, Fahrt-Abschnitte, GPS-Zittern – oder „Track unauffällig, vermutlich falsche Sportart“) und der Knopf „🧹 Track korrigieren“ ist entsprechend hervorgehoben.
* **Zeit aus Foto-Positionen:** Liegen Fotos mit GPS-Position auf dem Track (mindestens drei, im Zeitablauf passend), kann die App daraus die Zeit entlang der ganzen Strecke ableiten – Pausen eingeschlossen, genauer als eine Schätzung. Option im Dialog „Track korrigieren“.
* **Mehrtagestouren:** Touren mit Namen wie „Alpenüberquerung E5 – Tag 6“ (auch „Etappe“, „Day“, „Stage“, „Jour“, „Día“) werden gruppiert: unter Reisen als eigene Karten, im Tourdetail als Hinweis mit Gesamtansicht (Karte, Summen, Fotos, 3D-Flug). Es braucht mindestens zwei verschiedene Tagesnummern.
* **Übersetzungen** (EN/FR/ES) deutlich erweitert (Dashboard, Tourdetail, Prüfen, Fotos, Verwaltungsüberschriften); sehr lange Erklärtexte der Verwaltung sind weiterhin deutsch.
* **Selbsttest** (Verwaltung → Wartung & Sicherheit) prüft zusätzlich Datenbank-Integrität, Schreibrechte der Foto-/Eingangs-/Backup-/Streckenordner, Stichproben der Foto-Dateien, HEIC-Unterstützung, auffällige Touren, Erreichbarkeit der GitHub-Update-Prüfung und den Update-Weg. Nach einem Update auf dem Server lohnt sich ein Durchlauf.

## Version 1.3

* **Zeit nachträglich verschieben:** im Fotoraster Fotos auswählen → **„Zeit verschieben …“** (Stunden/Minuten, wahlweise nur Auswahl, ganzer Aufnahmetag oder alle noch nicht zugeordneten Fotos); die Zuordnung zu Touren wird danach neu berechnet. Ist die Strecke mit Zeitstempeln vorhanden, schlägt **„Zeit per GPS prüfen“** den Versatz vor.
* **Fehlerliste beim Import:** Fotos, die nicht gelesen oder hochgeladen werden konnten, stehen einzeln mit Grund da.
* **HEIC/HEIF (iPhone):** werden beim Import in JPEG umgewandelt, wenn das optionale Paket `pillow-heif` installiert ist (`pip install pillow-heif`; die Startskripte und `install.sh` versuchen es selbst). Ohne das Paket nennt die Fehlerliste den Grund.
* **Kartenvorschau** im Importfenster: pro Aufnahmetag die Strecke der Tour und die Fotostandorte.
* **„Jetzt sichern“** direkt in der Hinweisleiste und unter Verwaltung → Zustand.
* **Mac-Update per Doppelklick:** `mac/Meine-Touren-aktualisieren.command` lädt die neueste Version von GitHub und ersetzt die Programmdateien (Daten bleiben unberührt, die alte Fassung liegt in `.vorher/`).
* **Englische, französische und spanische Oberfläche (Beta):** Sprachauswahl (DE/EN/FR/ES) oben rechts; Standard nach Browsersprache. Die Übersetzung läuft über Wörterbücher (`app/static/js/00-i18n.js` für Englisch, `00-i18n-data.js` für Französisch und Spanisch; Zeilen „deutsch|übersetzung“ zum Ergänzen) und ist noch nicht vollständig – nicht Übersetztes bleibt deutsch; Meldungen vom Server sind überwiegend deutsch. Datums- und Zahlenformate wechseln mit.
* **Demo-Modus:** `mac/Meine-Touren-Demo.command` bzw. `windows/Meine-Touren-Demo.bat` (oder `python -m app.demo`) startet die App auf Port 8090 mit 14 erfundenen Touren und 15 Beispielfotos in einem eigenen Datenordner (`~/Meine-Touren-Demo`) – ohne eigene Daten, ohne Konten, ohne Netzwerk. Gut zum Ausprobieren und für Screenshots. Echte Daten werden nie angefasst.
