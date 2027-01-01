# Meine Touren – Handbuch

**Für Anwenderinnen und Anwender · Stand: Version 3.140.0**

Dieses Handbuch erklärt Schritt für Schritt, wie du mit **Meine Touren** arbeitest: Touren holen und importieren, ansehen, auswerten, mit Fotos verbinden, die Seiten nach deinem Geschmack gestalten und Links sicher teilen. Es richtet sich an Menschen, die die App benutzen – nicht an Entwickler.

* Eine kürzere Fassung mit Bildern findest du in der [Kurzanleitung](ANLEITUNG.md), die Installation steht ausführlich in der [README](../README.md).
* Dieses Handbuch gibt es auch als **PDF**: [Handbuch-Meine-Touren.pdf](Handbuch-Meine-Touren.pdf).
* Alle Bilder zeigen **Beispieldaten** (Demo-Modus, erfundene Touren). Die Texte auf den Knöpfen sind so geschrieben, wie du sie in der App siehst.

> **Hinweis zu den Bildern:** Alle Aufnahmen zeigen **erfundene Beispieldaten** (Touren im Schwarzwald, erfundene Wanderführer, Fotos, Wetterwerte, Uhr-Belastungen und Ausrüstung); es kommen keine echten Namen, Orte oder Fotos vor. Die **Kartenkacheln** sind künstlich erzeugt (grüne und braune Flächen mit Wegen und Gewässern, **keine** echte Karte von OpenStreetMap); in der App siehst du dort die echte Karte. Das **Gelände der 3D-Ansichten** (Gleitschirmflug) ist ebenfalls künstlich. Die Fotos der Beispieltouren sind einfache Farbverläufe mit Bergsilhouette. Alle Aufnahmen zeigen den heutigen Stand (Bilder mit Tagesdatum, etwa Sicherung, Freigabe-Links und Gerätecheck, zeigen den Tag der Aufnahme), am Computer in Hell (einige Bilder auch in Dunkel), am Handy mit 390 Pixel Breite. Weil die Beispieldaten für die Bausteine zusätzlich ergänzt wurden, passen Zahlen wie die Tourenzahl nur innerhalb eines Bildes zusammen. Bei den Bildern zu **Ski**, **Tagesübersicht** und **Letzter Skitag** sind der Skitag, die Wanderung, das Gelände und alle **Pistennamen** erfunden (die Abfrage bei OpenStreetMap wurde nachgestellt); der **Gerätecheck** zeigt die Messwerte eines Rechners, nicht die eines Handys.

<a id="inhalt"></a>

## Inhaltsverzeichnis

1. [Einführung und Überblick](#k1)
2. [Installation und Start](#k2)
3. [Erste Schritte: Konto, Rollen, Sprache, Hell und Dunkel](#k3)
4. [Touren importieren und holen](#k4)
5. [Die Übersicht](#k5)
6. [Touren-Liste, Filter und Suche](#k6)
7. [Das Tourdetail](#k7)
8. [Die Karte](#k8)
9. [Reisen und Mehrtagestouren](#k9)
10. [Fotos und Diashow](#k10)
11. [Statistik, Bestwerte, Puls und Auswertung](#k11)
12. [Der Jahresrückblick](#k12)
13. [Seiten anpassen: Bausteine, Ansichten, Vorlagen, eigene Kennzahlen](#k13)
14. [Freigabe und Teilen](#k14)
15. [Die Verwaltung](#k15)
16. [Die Android-App](#k16)
17. [Mein Tourentagebuch (Begleit-App)](#k17)
18. [Tipps, Tastenkürzel, Fehlersuche und häufige Fragen](#k18)
19. [Datenschutz und Sicherheit](#k19)
20. [Glossar](#glossar)

---

<a id="k1"></a>

## 1. Einführung und Überblick

**Zweck:** Meine Touren ist dein **privates Tourenarchiv zum Selbsthosten**. Wanderungen, Radtouren, Läufe und andere Touren liegen bei dir – auf deinem Rechner, Server oder NAS – mit Karte, Höhenprofil, Statistik und Fotos. Es gibt keine Cloud, in der deine Daten liegen müssen.

**Was die App kann (Auswahl):**

* Touren aus Dateien (GPX, FIT, TCX, ZIP) und aus Zepp, Garmin, Suunto und anderen Uhren übernehmen, dazu Komoot-Touren. Strava und Komoot kannst du auch zum Hochladen nutzen – aber nur, wenn du das ausdrücklich willst.
* Jede Tour mit Karte, Höhenprofil, Fotos entlang der Strecke, Pulsverlauf, Geschwindigkeit, Tourblatt (PDF) und 3D-Strecke.
* Fotos automatisch über die Aufnahmezeit den Touren zuordnen, Diashow, Erinnerungen.
* Statistik, Bestwerte, Pulszonen, Jahresziele, Jahresrückblick.
* Reisen und Mehrtagestouren werden erkannt und bekommen eine eigene Seite samt Reisebericht.
* **Alle Seiten sind anpassbar** („Seite anpassen“): Bausteine verschieben, entfernen und wieder hinzufügen, in der Breite ändern; mehrere Ansichten und Vorlagen; eigene Kennzahlen.
* **Einheitliche Symbole:** Knöpfe, Sportarten, Ausrüstung, Wetter und Hinweise tragen dieselben Liniensymbole in der Schriftfarbe – keine bunten Emoji, die je nach Gerät anders aussehen.
* Teilen per Link ohne Konto – du bestimmst, was gezeigt wird, und kannst jeden Link widerrufen.
* Mehrere Benutzer mit getrennten Daten, Oberfläche auf Deutsch, Englisch, Französisch und Spanisch, Hell- und Dunkeldarstellung, Handy-Ansicht, Android-App.

**Aufbau der Oberfläche:** Oben steht die Menüleiste mit **Übersicht · Karte · Touren · Reisen · Fotos · Statistik**, dazu das Suchfeld („Suchen … ( / )“), das Zahnrad für die **Verwaltung**, das Benutzermenü und die Sprachauswahl.

![Übersicht mit Menüleiste, letzter Tour, „Dein Jahr“ und Erinnerungen](handbuch/bilder/01-uebersicht.png)

*Abbildung 1: Die Übersicht. Oben die Menüleiste, darunter (hier über **Seite anpassen** eingeblendet) die Leiste „Zeitraum der Seite“, „Zuletzt unterwegs“, „Dein Jahr 2026“, der Bereich „Touren holen“, die letzten Touren, „Erinnerungen“ und daneben der Baustein „Letzter Skitag“.*

**Tipp:** Wenn du erst einmal nur schauen willst, was die App kann: Der **Demo-Modus** (siehe [Kapitel 2](#k2)) legt Beispieltouren an, ohne deine echten Daten anzufassen.

[↑ Inhaltsverzeichnis](#inhalt)

---

<a id="k2"></a>

## 2. Installation und Start

**Zweck:** Meine Touren läuft als kleiner Webserver. Du öffnest ihn im Browser. Wie du ihn installierst, hängt davon ab, wo er laufen soll. Die vollständigen Befehle stehen in der [README](../README.md) – hier der Überblick.

| Wo soll es laufen? | Kurz gesagt | Wo steht die Anleitung? |
|---|---|---|
| **Proxmox VE** (empfohlen) | Ein Befehl auf dem Proxmox-Host legt einen Debian-Container an und installiert alles. Danach `http://<Container-IP>/` öffnen. | README: „Installation auf Proxmox VE“ |
| **Debian/Ubuntu-Server** | Repository holen, `bash deploy/install.sh` ausführen. Erreichbar unter `http://<IP>/` bzw. `http://<IP>:8080/`. | README: „Manuelle Installation“ |
| **Docker** (auch Raspberry Pi, Synology, QNAP) | `docker-compose.yml` kopieren, `docker compose up -d`, dann `http://<Server>:8080` öffnen. Die Daten liegen im Ordner `./daten`. | README: „Docker“ |
| **NAS (TrueNAS SCALE)** | Als „Custom App“ mit der Compose-Datei; ausführliche Schritte inklusive Tailscale und Zwei-Faktor-Anmeldung. | [docs/truenas-scale.md](truenas-scale.md) |
| **Windows-PC** | Python installieren, im Ordner `windows` die Datei `Meine-Touren-lokal.bat` doppelklicken. Der Browser öffnet `http://localhost:8080`. | README: „Lokal auf Windows“ |
| **Mac** | Im Ordner `mac` die Datei `Meine-Touren-lokal.command` doppelklicken (beim ersten Mal Rechtsklick → Öffnen). | README: „Lokal auf dem Mac“ |

**Der erste Start:**

1. Öffne die Adresse deiner Installation im Browser.
2. Beim ersten Besuch legst du den **Administrator** an (Name, E-Mail-Adresse, Passwort mit mindestens 8 Zeichen) – siehe [Kapitel 3](#k3).
3. Lade deine ersten Touren: [Kapitel 4](#k4).

**Ausprobieren ohne eigene Daten (Demo-Modus):** Unter Windows startet `windows\Meine-Touren-Demo.bat`, auf dem Mac `mac/Meine-Touren-Demo.command` die App mit Beispieltouren und -fotos; auf anderen Systemen geht es mit `MT_DEMO=1 python3 -m app.demo`. Die Beispieldaten liegen in einem temporären Ordner; echte Daten werden nie angefasst. In der Verwaltung erscheint dann der Hinweis „Demo-Modus: Alle Touren und Fotos hier sind Beispieldaten.“

**Aktualisieren:**

* Proxmox: im Container `meine-touren-update github` oder auf dem Host das Skript erneut starten und „Update“ wählen.
* Docker: `docker compose pull && docker compose up -d`.
* Windows und Mac: Updates lassen sich in der Oberfläche installieren; die App startet danach selbst neu (Windows) bzw. es gibt `Meine-Touren-aktualisieren.command` (Mac).
* Vor jedem Update legt die App automatisch eine Sicherung an. Mehr dazu in [Kapitel 15](#k15).

**Von außen erreichbar machen:** Für den Zugriff von unterwegs empfiehlt die README **Tailscale** (privates Netz, kein offener Router-Port). Mehr dazu in [Kapitel 19](#k19).

**Hinweis:** Fehlt das Internet, funktionieren die Seiten weiter, es fehlen aber Kartenkacheln, Höhen- und Wetterdaten sowie Ortsnamen (siehe [Kapitel 19](#k19)).

[↑ Inhaltsverzeichnis](#inhalt)

---

### 2.x Betrieb: Arbeitsspeicher

* **4 GiB reichen** auch für rund 800 Touren mit GPX und 10 000 Fotos: gemessen belegt die App dabei nach dem Start 300 bis 400 MB. Die App läuft mit **einem** Prozess (ein uvicorn-Worker, kein `--workers`); mehrere Worker würden den Speicher vervielfachen und sind nicht nötig.
* **Mehr Swap ist keine Lösung:** Läuft der Speicher voll, wird der Server durch das Auslagern praktisch unbenutzbar, ohne dass es etwas löst. Zeigt „Arbeitsspeicher der App“ (Verwaltung → Allgemein → Zustand) dauerhaft mehr als 1 GB oder ein Warnzeichen, liegt meist eine einzelne Tour mit fehlerhaften GPS-Punkten (Sprünge über Hunderte Kilometer) oder ein Fehler vor: Meldung an den Entwickler mit der Zahl und dem Protokoll. Als Notbremse `MT_NO_WARM=1` (und bei Bedarf `MT_NO_SCHEDULER=1`) in `/etc/meine-touren.env` setzen.

* **Monatliche Wartung des Projekts:** Auf GitHub prüft ein Arbeitsablauf „Wartung“ einmal im Monat, ob Bibliotheken veraltet oder verwundbar sind, ob das Android-Zielniveau noch zur Vorgabe von Google passt und ob die Fremddienste erreichbar sind; das Ergebnis steht als Meldung im Projekt. Die Wartung **prüft nur und meldet**: Sie ändert nichts an deiner Installation und veröffentlicht nichts (Beschreibung für Entwickler: `docs/WARTUNG.md`).
* **Ordnerrechte und Sicherung:** Meldet die App „Die Sicherung kann nicht geschrieben werden … Permission denied“, darf der Dienst nicht in den Sicherungsordner schreiben. Besitzer des Ordners muss der Benutzer sein, unter dem die App läuft, zum Beispiel `sudo chown -R meine-touren: /var/backups/meine-touren` (Benutzer- und Ordnername an die eigene Einrichtung anpassen; den Benutzer zeigt `systemctl show meine-touren -p User`). Danach in der Leiste oder unter Verwaltung → Sicherung & Zugang auf **Erneut sichern** klicken. Der Fehler verschwindet auch von selbst, sobald eine neuere Sicherung vorhanden ist.
* **Dienst-Einstellungen per Drop-in:** Einstellungen des Dienstes (zum Beispiel der Zugriff im Heimnetz, `Environment=`-Zeilen, Adresse und Port) gehören nicht in die Hauptdatei `/etc/systemd/system/meine-touren.service`, denn ein Update überschreibt sie. Lege sie in einem Drop-in an, etwa `/etc/systemd/system/meine-touren.service.d/heimnetz.conf` (`sudo systemctl edit meine-touren`), und lade danach mit `sudo systemctl daemon-reload && sudo systemctl restart meine-touren` neu.

<a id="k3"></a>

## 3. Erste Schritte: Konto, Rollen, Sprache, Hell und Dunkel

### 3.1 Benutzer einrichten

Solange noch keine Benutzerverwaltung eingerichtet ist, zeigt das Benutzermenü oben rechts „Noch keine Benutzerverwaltung“. Dann ist die Oberfläche für jeden im Netzwerk offen. Für den Alltag solltest du die Benutzerverwaltung einschalten.

1. Klicke oben rechts auf **Benutzer**.
2. Wähle **Benutzer einrichten …**.
3. Trage Name, E-Mail-Adresse und Passwort ein (mindestens 8 Zeichen, zweimal). Die E-Mail-Adresse dient zum Zurücksetzen des Passworts.
4. Klicke auf **Einrichten**. Mit **Abbrechen** (links) schließt du den Dialog, ohne etwas zu ändern. In allen Dialogen steht **Abbrechen** links und die Hauptaktion rechts; auf dem Handy bleibt diese Knopfzeile am unteren Rand des Dialogs sichtbar, auch wenn der Inhalt länger ist.

![Benutzermenü mit „Benutzer einrichten …“](handbuch/bilder/43-benutzermenue.png)

*Abbildung 2: Das Benutzermenü, solange noch kein Konto eingerichtet ist.*

![Dialog „Benutzerverwaltung einrichten“](handbuch/bilder/44-benutzer-einrichten.png)

*Abbildung 3: „Benutzerverwaltung einrichten“. Du legst jetzt den ersten Benutzer an; er wird Administrator. Alle bisherigen Touren, Fotos und Einstellungen gehören danach ihm.*

Wenn du dich später anmeldest, ersetzt das Benutzermenü diese Einträge durch „Konto & Freigaben“, „Geteilte Fotos“, „Info“ und „Abmelden“.

### 3.2 Rollen

Es gibt drei Rollen:

| Rolle | Darf … |
|---|---|
| **Administrator** | alles, auch Benutzer anlegen und verwalten, Updates installieren. |
| **Benutzer** | seine eigenen Touren, Fotos, Notizen, Ziele und Einstellungen verwalten. Jeder Benutzer hat eigene Daten und sein eigenes Komoot-Konto. |
| **Betrachter** („nur ansehen“) | die Touren, Fotos, Reisen, Auswertungen und die Karte eines gewählten Benutzers ansehen, aber nichts ändern, nichts hochladen und keine Links erzeugen. |

Administratoren legen Benutzer unter **Konto & Freigaben → Benutzer verwalten → Neuer Benutzer** an (Name, E-Mail, Passwort, Rolle). Dort können sie auch Passwörter setzen, E-Mail-Adressen ändern und die Zwei-Faktor-Anmeldung zurücksetzen.

### 3.3 Konto & Freigaben

Im Benutzermenü findest du **Konto & Freigaben**. Dort:

* **Passwort ändern.**
* **Zwei-Faktor-Anmeldung** ein- oder ausschalten (QR-Code mit einer Authenticator-App scannen, danach werden einmalig acht Wiederherstellungscodes angezeigt – gut aufbewahren).
* **Oberfläche für:** **Automatisch**, **Handy** oder **Computer** als Auswahlreihe (der gewählte Eintrag ist gelb und trägt einen Haken; gilt nur auf diesem Gerät). Dieselbe Reihe steht am Handy im Blatt **Mehr**.
* **Fotos freigeben:** Andere Benutzer dürfen deine ganze Fotobibliothek oder nur die Fotos einer Tour sehen und in ihre Bibliothek übernehmen. Deine Originale bleiben bei dir.

Auf der Anmeldeseite gibt es **Passwort vergessen?**. Das funktioniert, wenn der Administrator unter *Verwaltung → Allgemein → E-Mail-Versand* den E-Mail-Versand eingerichtet hat.

### 3.4 Sprache

Die Sprache wählst du am Computer oben rechts (**DE**, **EN**, **FR**, **ES**), am Handy unter **Mehr → Sprache**. Die Wahl gilt sofort.

### 3.5 Hell und Dunkel

Die App folgt zunächst der **Einstellung deines Geräts** (hell oder dunkel). Unter **Erscheinungsbild** (bei „Konto & Freigaben“ oder am Handy im Blatt **Mehr**) kannst du stattdessen **Hell** oder **Dunkel** fest wählen; **Automatisch** folgt wieder dem Gerät. Die Wahl gilt nur auf diesem Gerät. Geteilte Seiten für andere folgen weiter deren Gerät.

![Dunkle Darstellung der Übersicht](handbuch/bilder/51-dunkelmodus-uebersicht.png)

*Abbildung 4: Dieselbe Übersicht in der dunklen Darstellung.*

![Dunkle Darstellung des Tourdetails](handbuch/bilder/52-dunkelmodus-tour.png)

*Abbildung 5: Das Tourdetail im Dunkelmodus.*

![Dunkle Darstellung der Übersicht mit eigenen Kennzahlen, Ausrüstung und Jahreszeiten](handbuch/bilder/61-dunkelmodus-bausteine.png)

*Abbildung 6: Auch die neueren Bausteine folgen der dunklen Darstellung: Eigene Kennzahlen, Ausrüstung mit Warnzeichen und „Jahreszeiten und Wetter“ (Ausschnitt).*

### 3.6 Smartphone- oder Computer-Ansicht

Bis zu einer Breite von etwa 760 Pixeln schaltet die App automatisch in die Handy-Ansicht (Menü unten am Rand). Du kannst das unter „Konto & Freigaben → Dieses Gerät → Oberfläche für“ oder im Blatt **Mehr** (Handy) festlegen; beide Stellen zeigen dieselbe Reihe **Automatisch / Handy / Computer**, damit auch Betrachter und Geräte ohne Benutzerverwaltung zurückfinden. Mehr dazu in [Kapitel 18](#k18).

[↑ Inhaltsverzeichnis](#inhalt)

---

<a id="k4"></a>

## 4. Touren importieren und holen

**Zweck:** Deine Touren kommen aus vielen Quellen. Alles, was du holst, wird **lokal** als Tour gespeichert (Karte, Statistik, Fotozuordnung), mit Prüfung auf Doppelte. Hochgeladen wird nie von allein.

Alle Wege findest du unter **Verwaltung → Touren holen** („Woher deine Touren kommen: Komoot, Zepp, Uhren und Dateien, dazu Wanderführer.“).

![Verwaltung, Reiter „Touren holen“](handbuch/bilder/38-verwaltung-touren-holen.png)

*Abbildung 7: Der Reiter „Touren holen“ mit „Meine Geräte“, Komoot, Zepp-Import, „Garmin, Suunto & andere Uhren“ und „Wanderführer“.*

### 4.1 Dateien importieren (funktioniert für jeden Hersteller)

1. *Verwaltung → Touren holen* und nach unten zu **Garmin, Suunto & andere Uhren (Import)** gehen, Bereich **Dateien importieren**.
2. **Choose Files** (bzw. „Dateien auswählen“, je nach Browsersprache) anklicken und eine oder mehrere **FIT-, GPX-, TCX- oder ZIP-Dateien** wählen. Eine ZIP-Datei darf viele Aktivitäten enthalten, auch den kompletten Garmin-Export.
3. Optional: **Probelauf** ankreuzen – dann wird nur geprüft und berichtet, nichts gespeichert.
4. **Importieren** anklicken.

Dateien ohne GPS (Schlaf, Alltag, Indoor) werden übersprungen und gezählt. Doppelte werden erkannt.

**Größengrenzen:** Der Server weist zu große Uploads ab, bevor er sie einliest. Beim Datei-Import gelten 100 MB je Datei und 300 MB je Anfrage, für ein Foto beim Hochladen und Auslesen 100 MB, für übrige Anfragen 16 MB (größer nur dort, wo Strecken als Text mitkommen, etwa Aufzeichnung aus der App 70 MB und Wanderführer 100 MB). Die Meldung lautet dann zum Beispiel „Datei-Import nicht möglich: Datei zu groß (höchstens 100 MB)“; vorn steht der Vorgang („Foto-Upload“, „Foto-Auslesen“, bei übrigen Anfragen „Anfrage“ mit „Daten zu groß“). Hilfe: die ZIP-Datei in kleinere Teile aufteilen oder das Foto verkleinern. Normale Handyfotos, GPX-Sammlungen und Garmin-Exporte liegen weit darunter.

![Bereich „Garmin, Suunto & andere Uhren“ mit Anleitung „So kommst du an die Dateien“](handbuch/bilder/40-import-dateien.png)

*Abbildung 8: Der Datei-Import samt aufgeklapptem Abschnitt „So kommst du an die Dateien“. Rechts neben der Dateiauswahl stehen die Haken „Komoot“ und „Strava“ (zusätzlich dorthin hochladen) – sie sind nur auswählbar, wenn das jeweilige Konto verbunden ist.*

**So kommst du an die Dateien** (laut Hinweis in der App):

* **Garmin, alles auf einmal:** auf garmin.com/account/datamanagement „Daten exportieren“ anfordern; Garmin schickt nach ein bis zwei Tagen eine ZIP-Datei per E-Mail. Diese ZIP importierst du.
* **Garmin, einzelne Aktivität:** connect.garmin.com → Aktivität öffnen → Zahnrad → „Original exportieren“ (FIT in einer ZIP) oder „Als GPX exportieren“.
* **Suunto:** Suunto-App → Training öffnen → ⋮ → Exportieren → FIT (alle Daten) oder GPX. Trainings ohne GPS lassen sich nur als FIT exportieren und werden hier übersprungen.
* **Andere Hersteller** (Polar, Coros, Wahoo, Amazfit …) exportieren ebenfalls FIT oder GPX – das geht genauso. Für Polar gibt es keine Konto-Anbindung, nur den Dateiweg.
* **Sehr große ZIP-Dateien** (über 1 GB): statt Hochladen in den Eingangsordner `inbox/touren` legen. Sie werden automatisch übernommen und danach nach „erledigt“ verschoben.
* **Handy-Aufzeichnung:** Die Android-App sendet Aufzeichnungen selbst; GPX/FIT/TCX/ZIP aus anderen Apps schickst du über das Teilen-Menü (siehe [Kapitel 16](#k16)).

### 4.2 Zepp (Amazfit)

Unter **Zepp-Import (optional)** holst du GPS-Trainings aus deinem Zepp-Konto (als GPX). Ausgewählte Trainings werden lokal als Tour gespeichert.

1. Klappe **Zepp-Zugang / Token holen** auf.
2. Trage E-Mail und Passwort ein (nur wenn dein Konto ein Zepp-Passwort hat) oder ein **Token** (für Mi-, Google- und Apple-Konten). Für das Token gibt es dort eine Anleitung mit einem Lesezeichen, das du in die Lesezeichenleiste ziehst.
3. Speichere die Einstellungen und klicke auf **Zepp-Import starten**.

Weitere Knöpfe im selben Bereich: **Aufstieg neu berechnen**, **Puls nachladen**, **Touren den Uhren zuordnen**, **Messwerte holen**, **Höhe korrigieren (aus der Uhr)**. Der Zepp-Token wird täglich mitgeprüft.

### 4.3 Garmin- und Suunto-Konto (experimentell)

* **Garmin-Konto:** Anmeldung wie im Browser über ein optionales Zusatzpaket (`garminconnect`, braucht Python 3.12 oder neuer). Ist es nicht installiert, steht dort „Nicht verfügbar“ – dann bleibt der Dateiweg.
* **Suunto-Konto:** Suunto vergibt seinen Cloud-Zugang nur an Firmen und Organisationen. Wer keinen hat, nutzt den Dateiweg.
* Ist deine Uhr in Garmin Connect oder der Suunto-App mit **Komoot** verbunden, kommen die Touren ohnehin über „Komoot aktualisieren“.

> Garmin und Suunto sind bisher nur mit nachgebauten Testdaten geprüft, nicht mit echten Geräten. Rückmeldungen sind willkommen (siehe README, „Hilfe gesucht“).

### 4.4 Komoot

Im Bereich **Komoot (optional)** trägst du E-Mail und Passwort ein.

* **Komoot aktualisieren** lädt neue Touren und deren Strecken und liest die Fotos ein.
* **Nur Touren**, **Strecken lokal sichern**, **Regionen bestimmen** und **Komoot-Test** sind Teilschritte.
* Es wird nichts zu Komoot hochgeladen und nie etwas dort gelöscht.

Komoot und Zepp bieten Privatpersonen keine offizielle Schnittstelle; die Anbindungen nutzen inoffizielle Aufrufe und können sich jederzeit ändern.

### 4.5 Der Knopf „Touren holen“ auf der Übersicht

Auf der Übersicht gibt es den Bereich **Touren holen** und oben in der Kopfzeile einen Schnell-Knopf. Er steht als rundes Symbol (Pfeil im Kreis) rechts in der Kopfzeile, links neben dem Symbol **Seite anpassen** (ab 1561 px Breite mit Namen, darunter im Tooltip); er belegt keine eigene Zeile über dem Aufmacher mehr. Am Handy findest du ihn unter **Mehr → Diese Seite** als ersten Eintrag, mit demselben Zustand („… läuft“, „(Fehler)“). Beschriftung und Funktion richten sich nach den Konten, die du verbunden hast:

* Ist **Zepp**, **Garmin** oder **Suunto** verbunden, heißt der Knopf z. B. „Zepp-Import starten“, „Garmin-Import starten“ oder „Suunto-Import starten“. Bei mehreren Konten gibt es je Konto eine Zeile und **Alle Touren holen** (nacheinander, nie gleichzeitig). Fortschritt („Tour 3 von 12“) und Ergebnis des letzten Laufs werden angezeigt.
* Ist ein Gerät angelegt, aber das Konto noch nicht verbunden, heißt der Knopf z. B. **Zepp einrichten** und führt in die Verwaltung (so wie in Abbildung 1).
* Für **Polar**, Handy-Aufzeichnung und andere Geräte ohne Konto-Anbindung steht nur ein Link „Touren per Datei importieren“.
* Den Schnell-Knopf in der Kopfzeile kannst du unter „Seite anpassen“ (nur Übersicht) mit dem Schalter „Schnell-Knopf zum Touren holen in der Kopfzeile“ abschalten. Es gibt außerdem den Baustein „Touren holen (nur Knopf)“ für das Raster.

### 4.6 Meine Geräte

Ganz oben in „Touren holen“ stehen **Meine Geräte**: deine Uhren und Handys mit eigenem Namen. Der Name erscheint bei jeder Tour als „Quelle“; welche Messwerte eine Tour zeigt, richtet sich danach, was das Gerät wirklich geliefert hat. Mit **+ Gerät anlegen**, **Geräte aus Zepp ermitteln** und **Touren automatisch zuordnen** richtest du das ein; **Genauigkeit auswerten** meldet auffällige Touren.

Die **Android-App** legt ihr Gerät selbst an: Beim ersten Hochladen einer Aufzeichnung erscheint das Handy hier mit dem Kennzeichen „Aufzeichnungs-App“, Modell, Android- und App-Version und dem Datum der letzten Aufzeichnung. Seine Touren werden ihm fest zugeordnet; ältere Handy-Aufzeichnungen bleiben unberührt und lassen sich über das Menü des Geräts („Bisherige Handy-Aufzeichnungen zuordnen …“) nachträglich zuordnen.

### 4.7 Wanderführer

Die Wanderführer haben ihren festen Platz bei den Touren: Tourenliste → Knopf **Wanderführer**. Dort lädst du die GPX-Dateien deiner Wanderführer hoch. (Verwaltung → Touren holen → **Wanderführer (z. B. Rother)** behält die Einstellungen und verweist mit **Zu den Wanderführern** auf die Seite.) Auf der Seite ist **Buch anlegen …** der eine gelbe Hauptknopf; „Neuer Ordner …“, „Tournamen angleichen …“, „Wanderführer exportieren …“ und „Wanderführer importieren …“ sind umrandet. Folgt eine Tour einer dieser Strecken, wird der Tourtitel aus dem Buch beim Umbenennen vorgeschlagen.

**Die Seite „Wanderführer“:** Die Wanderführer haben eine **eigene Seite** (**Touren** → Knopf **Wanderführer** neben „Tour planen“, am Computer wie am Handy; oben „‹ Alle Touren“, im Hauptmenü bleibt „Touren“ markiert; Adresse `#/wanderfuehrer`; alte Adressen `#/places?wf=…` leiten dorthin um). Oben steht die Wunschliste mit „Tour planen“, darunter die Knöpfe **Buch anlegen …**, **Neuer Ordner …**, **Nach Region ordnen …** und **Tournamen angleichen …**, die Filter **Alle / Offen / Gewandert / Geplant**, die Suche und die Reihenfolge; danach die Bücher, zuletzt der Abschnitt **Übertragen**.

<img src="handbuch/bilder/64-wanderfuehrer-seite.png" style="max-height:120mm" alt="Die Seite Wanderführer mit geöffnetem Buch, Chip geplant und Meldung mit Rückgängig machen">

*Abbildung 7a: Die Seite „Wanderführer“ mit zwei Büchern (Beispieldaten, erfundene Buchnamen). Das erste Buch ist geöffnet: ✓ gewandert mit Datum, ○ offen mit **Planen**, „geplant“ für eine schon übernommene Buchtour. Darüber die Meldung mit „Planung öffnen“ und „Rückgängig machen“.*

**Schnell geöffnet:** Die Seite lädt nur Bücher, Ordner und Wunschliste, nicht die Statistik, und zeichnet nach einer Änderung nur den Wanderführer-Teil neu; Scrollstand und Filter bleiben. Der Abgleich „gewandert“ (welche Buchtour du schon gegangen bist) ist der aufwendigste Teil. Meine Touren **rechnet ihn im Hintergrund vor**, nach dem Start und beim Laden der Tourenliste, und merkt sich den Umriss jeder Tour dauerhaft; er wird nur neu berechnet, wenn sich Buchtouren oder Strecken ändern, nicht bei Ordnern, Umbenennen, Verschieben oder Titelbildern. Beim allerersten Öffnen kann es trotzdem etwas dauern: Dauert das Laden länger als zwei Sekunden, steht darunter „Der Abgleich ‚schon gewandert‘ wird berechnet, das kann beim ersten Mal etwas dauern.“

**Ordner und Umbenennen:** Mit **Ordner anlegen** gruppierst du Bücher; Ordner lassen sich umbenennen und löschen (die Bücher bleiben, sie liegen dann unter „Ohne Ordner“). Über **Aktionen …** am Buch und das Menü an jeder **Buchtour** benennst du um, verschiebst (Buchtour in ein anderes Buch, Buch in einen Ordner) und löschst, immer nach Rückfrage. Im Dialog **Buch anlegen** bzw. **GPX-Dateien hinzufügen** geht auch eine **ZIP-Datei** mit GPX-Dateien; ein Bild darin wird das Titelbild, wenn das Buch noch keins hat. Die Namen sind je Buch eindeutig; gleiche Buchtouren (gleicher Titel und gleiche Länge) werden nicht doppelt angelegt.

**3D-Karte:** Jede Buchtour hat in ihrer Zeile das Symbol **3D**. Es zeigt die Strecke im Gelände (Vollbild, wie die Tagesübersicht): drehen und zoomen, **S** ist der Start, **Z** das Ziel, Darstellung Sommer, Winter, Kartenbild oder Satellit. Schließen mit ✕ oder Zurück. Höhendaten und Kartenbild kommen über deinen Server; ohne sie erscheint die Strecke ohne Gelände. Auch mit „Nur ansehen“ möglich.

**Nach Region ordnen:** Der Knopf **Nach Region ordnen …** (Werkzeugzeile, sobald es einen Ordner oder mindestens drei Bücher gibt) sortiert Bücher in Ordner nach Gebiet. Das Blatt zeigt vorab **Das wird angelegt:** je Ordner „neu“ oder „Ordner ist schon da“, die Zahl und die Namen der Bücher, darunter, was ohne Ordner bleibt. Links steht **Abbrechen**, rechts **Ordnen**; erst das schreibt. Die Region kommt aus der Auswahl eines Eigenen Wanderführers, aus dem Buchnamen oder aus der Lage der Buchtouren (es wird nichts aus dem Netz geladen). Jedes erkannte Buch bekommt einen Ordner, auch als einziges seines Gebiets; kleinere Gebiete kommen in Großräume wie **Alpen**, **Deutsche Mittelgebirge**, **Frankreich** oder **Italien** (ein vorhandener engerer Ordner, etwa „Allgäu“, geht vor). Bücher ohne erkennbare Region bleiben ohne Ordner. **Neue Bücher** werden beim Öffnen der Seite von selbst einsortiert, mit **Rückgängig** in der Meldung; wer ein Buch danach herausnimmt, behält seine Ordnung. **Bücher, die schon in einem Ordner liegen, werden nie angefasst**, nichts wird gelöscht, ein passender vorhandener Ordner wird weiterbenutzt. Danach meldet die Seite zum Beispiel „2 Ordner gespeichert · 4 Bücher einsortiert“ mit **Rückgängig**; später nimmt **Ordnung nach Region zurücknehmen …** (nur sichtbar, solange es etwas zurückzunehmen gibt, mit Rückfrage) die zuletzt einsortierten Bücher wieder heraus.

<img src="handbuch/bilder/86-wf-nach-region.png" style="max-height:120mm" alt="Blatt Nach Region ordnen mit der Vorschau Das wird angelegt, Abbrechen und Ordnen">

*Abbildung 7ac: Das Blatt „Nach Region ordnen“ (erfundene Beispielbücher): drei neue Ordner mit ihren Büchern, ein Buch bleibt ohne Ordner.*

<img src="handbuch/bilder/87-wf-ordner-nach-region.png" style="max-height:120mm" alt="Wanderführer-Seite nach dem Ordnen mit Meldung und Rückgängig, Ordner Balearen und Kanarische Inseln">

*Abbildung 7ad: Nach „Ordnen“: die Meldung mit „Rückgängig“, der Knopf „Ordnung nach Region zurücknehmen …“ und die neuen Ordner.*

**Das Titelbild bleibt:** Das Titelbild eines Buchs lässt sich ersetzen, aber nicht mehr entfernen: Der Knopf heißt **Titelbild wählen**, solange keins da ist, danach **Titelbild ändern …** (ein neues gültiges Bild ersetzt das alte, ein ungültiges ändert nichts); Import, ZIP und andere Wege füllen ein Titelbild nur, wenn noch keins da ist. Wandert die letzte Buchtour eines Buchs in ein Buch ohne Titelbild, geht das Titelbild des leeren Buchs mit. Mit dem ganzen Buch (Buch löschen) geht auch sein Titelbild. Die übrigen Bilder einer Buchtour bleiben mit Rückfrage entfernbar.

**Beschreibung und Bilder zur Buchtour:** Eine Buchtour kann einen **Beschreibungstext** und bis zu **sechs Bilder** haben (das erste Bild ist das Titelbild der Buchtour; das Titelbild des ganzen Buchs bleibt eigens). Liegt in der **ZIP-Datei** je Tour ein Ordner mit der GPX-Datei, einer `Beschreibung.txt` und Bildern (`Titelbild.jpg` zuerst, weitere JPEG- oder PNG-Dateien danach), übernimmt der Import beides; eine `00-Übersicht.txt` neben den Tourordnern wird die **Beschreibung des Buchs**. Der Server erkennt in der Beschreibung Abschnitte an Überschriften in Großbuchstaben („Tipps und Besonderheiten“, „Start und Anreise“, „Wegverlauf“ …); ohne erkennbare Überschriften steht der ganze Text da. Bilder verkleinert der Server auf höchstens 600 Pixel Kantenlänge (JPEG, meist 30 bis 60 KB); insgesamt passen höchstens 200 MB Bilder in die Datenbank, kaputte oder zu große Dateien werden übersprungen und gemeldet.

*Der Import füllt nur Leeres:* Ein vorhandener Text bleibt, auch wenn die ZIP-Datei einen anderen enthält; ein von dir **geänderter** Text wird nie überschrieben (auch nicht, wenn du ihn geleert hast); Bilder kommen nur zu Buchtouren, die noch keins haben. Die Werte aus der **GPX-Datei** (Strecke, Aufstieg) gelten immer; Angaben im Text können abweichen, das sagt auch ein Hinweis unter der Beschreibung. Der Abschnitt **Quellen** steht immer offen unter dem Text, auch wenn er in der Datei nur als Schlusszeile „Quelle: …“ steht.

*Ansehen:* In der Zeile der Buchtour öffnet der Knopf **Beschreibung** (Textsymbol) einen Abschnitt darunter: Bilder (antippen vergrößert, mit „Vorheriges Bild“ und „Nächstes Bild“), der Einstiegstext, einklappbare Abschnitte, die Quellen. Die Zeile **Aus dem Wanderführer: …** auf der Tourseite führt direkt dorthin: das Buch klappt auf und die Beschreibung ist geöffnet. Die **Suche** der Seite findet auch Wörter aus den Beschreibungen (ohne Rücksicht auf Groß- und Kleinschreibung und Akzente; die Zeile nennt „Treffer in der Beschreibung“).

<img src="handbuch/bilder/72-wf-beschreibung.png" style="max-height:140mm" alt="Wanderführer-Seite: geöffnete Beschreibung der Buchtour mit Tabelle Buch und deine Tour im Vergleich, Bildern und Abschnitten">

*Abbildung 7e: Die Beschreibung einer gewanderten Buchtour (erfundenes Beispielbuch): oben die Zeile mit Datum und Bewertung, darunter die Tabelle „Buch und deine Tour im Vergleich“ (Länge, Aufstieg und Dauer laut Buch gegen die eigene Tour, mit Abweichung in Prozent), die Bilder und die einklappbaren Abschnitte.*

*Bearbeiten:* Im Menü „…“ der Buchtour (und im Abschnitt) öffnet **Beschreibung und Bilder bearbeiten …** den Dialog **Beschreibung bearbeiten**: Text ändern und **Speichern**; ein geänderter Text trägt das Kennzeichen **von dir geändert**. Bilder lassen sich **hinzufügen** (JPEG, PNG oder WebP, die App verkleinert sie), **nach vorn oder hinten schieben** und **entfernen** (mit Rückfrage); Änderungen an Bildern gelten sofort. **Aus Import wiederherstellen …** holt den Text aus dem Import zurück, aber nur auf diesen ausdrücklichen Knopf und nach Rückfrage. Die Beschreibung des Buchs bearbeitest du über **Aktionen …** am Buch (**Beschreibung des Buchs bearbeiten …**). Betrachter sehen alles, ändern nichts.

<img src="handbuch/bilder/77-wf-beschreibung-bearbeiten.png" style="max-height:110mm" alt="Dialog Beschreibung bearbeiten mit Text und drei Bildern">

*Abbildung 7f: „Beschreibung bearbeiten“: der Text oben, darunter die Bilder mit Griff zum Ziehen, Pfeilen und Papierkorb (das erste Bild ist das Titelbild der Buchtour).*

**Eigener Wanderführer aus deinen besten Touren:** Auf der Wanderführer-Seite legt der Knopf **Eigenen Wanderführer anlegen …** ein ganz normales Buch aus deinen bestbewerteten Touren an, aus jeder Quelle (selbst aufgezeichnet, Komoot, GPX …). Im Dialog wählst du **Region** (Gebiet, Land oder Bundesland; leer = alle), **Sportart** (auch mehrere über **Mehrere Sportarten …**) und die **Mindestbewertung** (voreingestellt 4 Sterne). Die Liste ist nach Bewertung und dann nach Datum sortiert; Häkchen nehmen Touren heraus, **Weitere Tour hinzufügen …** sucht beliebige andere Touren mit Strecke. Der Name ist vorgeschlagen („Beste Wandern – Pfälzerwald“) und der Ordner wählbar. Touren ohne Strecke tauchen nicht auf (der Dialog sagt, wie viele fehlen).

<img src="handbuch/bilder/74-wf-eigener-wanderfuehrer.png" style="max-height:130mm" alt="Dialog Eigenen Wanderführer anlegen mit Region, Sportart, Mindestbewertung und Tourenliste">

*Abbildung 7g: „Eigenen Wanderführer anlegen“: Region, Sportart und Mindestbewertung wählen, die Touren einzeln abwählen, Buchnamen und Ordner eintragen.*

*Was entsteht:* Eine Buchtour je gewählter Tour, mit der Strecke der Tour und dem Fortschritt **gelaufen** wie bei importierten Büchern; Ordner, Export und Import (Format `tourentagebuch-wanderfuehrer`) funktionieren wie bei jedem Buch. Die **Beschreibung** ist vorbelegt mit einer Zeile Eckdaten (Strecke, Aufstieg, Dauer, Bewertung, Datum) und darunter der **Notiz** der Tour; sie gilt nicht als „von dir geändert“, bis du sie bearbeitest. Als **Bilder** kommen bis zu sechs Fotos der Tour mit (Titelfoto zuerst, dann die besten); im Dialog **Beschreibung bearbeiten** wechselst du später mit **Aus Tourfotos wählen …** die Bilder aus.

*Neue Touren der Auswahl:* Die Auswahl (Region, Sportarten, Mindestbewertung) bleibt am Buch gespeichert und steht unter dem Buchnamen. **Neue Touren hinzufügen …** zeigt Touren, die seit dem Anlegen dazugekommen sind und passen, und fragt „Neue Touren der Auswahl hinzufügen?“. Es wird nie etwas automatisch gelöscht oder überschrieben; abgewählte Touren fragt die App nicht erneut.

*Bilder sortieren:* Im Dialog **Beschreibung bearbeiten** lassen sich Bilder am Griff ziehen; die Pfeile nach vorn und hinten bleiben.

*Austausch:* Das Format bleibt Version 1. Dazu kommt das optionale Feld `auswahl` am Buch (`region`, `regionName`, `sports`, `minSterne`, `erstellt`); ältere Dateien und das Tagebuch lesen weiterhin. Der Import setzt die Auswahl nur bei Büchern, die noch keine haben.

**Bewertung und Notiz zur Buchtour:** Zu jeder Buchtour kannst du eine eigene **Bewertung** (1 bis 5 Sterne) und eine kurze **Notiz** festhalten („Parkplatz früh voll“). Beides steht **getrennt vom Text des Buchs**; ein Import überschreibt es nie. In der Zeile der Buchtour erscheinen die Sterne klein unter dem Namen, die Notiz hinter einem Notiz-Symbol (nur wenn es eine gibt; Antippen klappt sie unter der Zeile auf). Zum Bearbeiten öffnet im Menü „…“ der Buchtour **Bewertung und Notiz bearbeiten …** einen Dialog (Sterne antippen, derselbe Stern noch einmal nimmt die Bewertung weg).

<img src="handbuch/bilder/73-wf-bewertung-notiz.png" style="max-height:90mm" alt="Dialog Bewertung und Notiz mit fünf Sternen und Notizfeld">

*Abbildung 7h: „Bewertung und Notiz“ einer Buchtour, die zu einer eigenen Tour gehört (dann gelten die Werte dieser Tour).*

*Wessen Bewertung gilt?* **Gehört die Buchtour zu einer deiner Touren** (du bist sie gewandert und die App hat sie erkannt, oder sie stammt aus einem eigenen Wanderführer), **gelten Bewertung und Notiz dieser Tour**: die Zeile zeigt sie, und was du im Dialog änderst, ändert die Tour (du siehst es auch auf der Tourseite und in der Tourenliste). **Ohne Tour** sind es eigene Felder der Buchtour. Sie bleiben gespeichert, wenn später eine Tour dazukommt, werden aber nicht mehr gezeigt, solange die Tour gilt. Der Dialog sagt im ersten Satz, welcher Fall vorliegt. Die **Suche** der Seite findet auch Wörter aus der Notiz („Treffer in der Notiz“).

**Buch und deine Tour im Vergleich:** Ist eine Buchtour gewandert, zeigt ihre aufgeklappte Beschreibung eine kleine Tabelle mit **Länge, Aufstieg und Dauer** laut Buch neben den Werten deiner Tour und der **Abweichung in Prozent** (+10 % = deine Tour ist 10 % länger als im Buch). Die Buchwerte liest die App nur aus eindeutigen Angaben im Text (z. B. „Länge: 12,3 km“, „Gehzeit 3:30 h“); fehlt ein verlässlicher Wert oder widersprechen sich die Angaben, steht er nicht in der Tabelle. Bei Büchern aus eigenen Touren gibt es keinen Vergleich. **Die GPX-Werte deiner Tour gelten immer**, der Buchwert ist nur ein Hinweis; es wird nichts geändert.

**Einkehr:** Der Knopf **Einkehr …** auf der Wanderführer-Seite öffnet das Blatt **Einkehr und Rast**: alle Abschnitte „Einkehr …“ aus den Beschreibungen **aller Bücher** in einer durchsuchbaren Liste. Das Suchfeld findet Orte, Namen und Buchtouren; die Auswahl darunter beschränkt auf **ein Buch** oder **einen Ordner**. Der Name der Buchtour ist ein Link: er schließt das Blatt und öffnet Buch und Beschreibung. Die Angaben stammen aus dem Buch, **Öffnungszeiten bitte vorher prüfen**. Auch Betrachter deines Zugangs sehen die Liste.

<img src="handbuch/bilder/75-wf-einkehr.png" style="max-height:130mm" alt="Blatt Einkehr und Rast mit Suchfeld, Buchauswahl und Einkehr-Abschnitten mehrerer Buchtouren">

*Abbildung 7i: „Einkehr und Rast“: die Einkehr-Abschnitte aller Bücher in einer durchsuchbaren Liste (erfundene Beispieltexte).*

**Vorschläge:** Der Knopf **Vorschläge …** auf der Wanderführer-Seite (neben „Einkehr …“) öffnet ein Blatt mit **bis zu drei Buchtouren, die du noch nicht gewandert bist**, zum Beispiel für das nächste Wochenende. Es zählen, in dieser Weise gewichtet: die **Entfernung** vom **Ausgangsort** (nahe Touren kommen eher dran), die **Strecke** (Auswahl „Beliebig“, „Bis 10 km“, „Bis 15 km“, „Bis 20 km“), die **Sportart** (die Auswahl erscheint nur, wenn es offene Buchtouren mehrerer Sportarten gibt), die **Jahreszeit** und deine **Bewertung** (gut bewertete Buchtouren werden bevorzugt, schlecht bewertete zurückgestellt; es zählt die eigene Bewertung der Buchtour, Regel wie bei „Bewertung und Notiz“). Steht in der Beschreibung ein Hinweis wie „nur im Sommer“ oder „im Winter gesperrt“, zeigt der Vorschlag ihn als **Hinweis aus der Beschreibung** (mit dem Wortlaut aus dem Buch) und wertet die Buchtour ab, wenn er nicht zur Jahreszeit passt; **ausgeschlossen wird sie nie**, du entscheidest. Jede Zeile zeigt Name und Buch, **Entfernung**, **Strecke**, **Aufstieg**, deine Sterne und den Link **Beschreibung ansehen** (bzw. **Zur Buchtour**), der das Blatt schließt und Buch und Beschreibung öffnet. **Anders würfeln** zieht neu und zeigt nichts davon noch einmal, solange es andere passende Buchtouren gibt; die Zeile darüber sagt, aus wie vielen passenden Buchtouren gezogen wird. **Ausgangsort:** Vorgabe ist der zuletzt von dir gewählte Ort (nur in diesem Browser gemerkt), sonst der **Heimatort** aus Verwaltung → Allgemein → Heimatort und Puls. **Ändern …** öffnet die Ortssuche (wie beim Heimatort), dazu **Mein Standort** (nur auf Tippen, wird nicht gespeichert) und **Heimatort**. Ohne Ausgangsort zählt die Entfernung nicht. Das Blatt rechnet nur und **ändert nichts** an deinen Daten; auch Betrachter deines Zugangs können es benutzen.

<img src="handbuch/bilder/76-wf-vorschlaege.png" style="max-height:130mm" alt="Blatt Vorschläge mit drei Buchtouren, Ausgangsort, Strecke und Jahreszeit">

*Abbildung 7j: „Vorschläge“: bis zu drei Buchtouren, die noch nicht gewandert sind, mit Entfernung vom Ausgangsort und dem Hinweis aus der Beschreibung („nur im Sommer“). **Anders würfeln** zieht neue.*

**Tourblatt und Plan-PDF mit Beschreibung:** Gehört zu einem Tourblatt (**Als PDF exportieren** auf dem Tourblatt) oder zu einer Planung (**Als PDF exportieren**) eine **Buchtour mit Beschreibung**, hängt das PDF sie **hinten an**: eigene Seiten „Beschreibung aus dem Wanderführer“ mit Buchtour und Buch, einem kleinen **Titelbild** (höchstens 400 Pixel, ein Bild, im Plan-PDF in Graustufen), **allen Abschnitten** und **immer dem Abschnitt „Quellen“**, dazu der Hinweis **Nur für den privaten Gebrauch**. So hast du die Beschreibung ohne Netz auf Papier oder im Handy dabei. Beim Plan-PDF ist es die Buchtour, aus der du die Planung übernommen hast; beim Tourblatt die Buchtour, die der Streckenabgleich zur gelaufenen Tour findet (dieselbe wie der Link „Aus dem Wanderführer“ auf der Tourseite). **Ohne Beschreibung bleibt das PDF unverändert**, ebenso bei Büchern aus „Eigenen Wanderführer anlegen …“ (dort ist der Text deine eigene Tour). Die Seite **Drucken** des Tourblatts im Browser ändert sich nicht. Die Texte bleiben, wie überall, nur für deinen privaten Gebrauch.

*Austausch:* Das Format `tourentagebuch-wanderfuehrer` bleibt Version 1. Dazu kommen die optionalen Felder `meineSterne` (1 bis 5) und `meineNotiz` (Text) je Buchtour; sie enthalten die **eigenen Felder der Buchtour**, nicht die Werte einer verknüpften Tour. Der Import füllt sie nur, wo die Buchtour noch nichts hat; ältere Dateien und das Tagebuch lesen weiterhin. Fortschritt („x von y gewandert“) und Ordner ändern sich durch alles dies nicht.

*Nur für den privaten Gebrauch:* Texte und Bilder aus Wanderführern sind urheberrechtlich geschützt. Meine Touren speichert sie für dich und zeigt sie nur dir (und den Betrachtern deines Zugangs); es gibt keinen öffentlichen Freigabe-Link dafür. Gib die Texte und Bilder nicht öffentlich weiter. Beim Export gehen die Beschreibungen immer mit, die Bilder nur auf Wunsch.

**Nicht weitergeben (gesperrte Bücher):** Jedes Buch mit „Rother“ im Namen ist von selbst gesperrt, auch nach Löschen und neuem Import. Andere Bücher sperrst du einmalig unter **Aktionen … → Nicht weitergeben …**; das lässt sich nicht zurücknehmen. Ein gesperrtes Buch (🔒 nur privat) kommt nicht in die Wanderführer-Datei und nicht ins Tagebuch („Aus Meine Touren holen“), sein Buchtext erscheint in keinem PDF, und seine Buchtouren lassen sich nur in ein gesperrtes Buch verschieben. Ansehen, Planen, der GPX-Export einer Planung und Sicherungen bleiben. Ein Kopierschutz ist das nicht.

**Übertragen: Export und Import:** **Wanderführer exportieren …** schreibt die Bücher in eine Datei im Format des Tagebuchs (`tourentagebuch-wanderfuehrer`, Version 1, zusätzlich der Ordner je Buch und, wenn du Ordner hast, die Liste aller Ordner „ordnerListe“ – auch leerer; als JSON, mit Titelbildern nur auf Wunsch). **Wanderführer importieren …** liest eine solche Datei: erst eine Vorschau, es wird nichts überschrieben, nur Neues kommt dazu. **Austausch mit dem Tagebuch:** Ordner aus der Datei, die es hier noch nicht gibt, werden angelegt (die Vorschau nennt „n neue Ordner“), auch leere. Hast du einen Ordner schon unter anderer Schreibweise (Groß-/Kleinschreibung, Leerzeichen), bleibt dein Name. Ein vorhandenes Buch ohne Ordner kommt in den Ordner aus der Datei; liegt es schon in einem Ordner, bleibt es dort. Dateien ohne Ordnerliste funktionieren ebenfalls. In der **Android-App** landet die exportierte Datei im Ordner „Downloads“; die Meldung nennt ihn ([Kapitel 16](#k16)). **Beschreibungen und Bilder:** Die Datei enthält je Buchtour optional das Feld `beschreibung` (Text) und – nur wenn du im Dialog **Bilder der Buchtouren mitnehmen** ankreuzt – `bilder` (kleine JPEG als Base64, bis 400 Pixel); je Buch optional `beschreibung`. Das Format ist Version 1; Leser, die diese Felder nicht kennen, ignorieren sie. Der Import füllt Beschreibungen und Bilder nur dort, wo bei dir noch nichts steht (auch bei Buchtouren, die es schon gibt), und die Vorschau nennt „n Beschreibungen“ und „n Bilder“. Mit Bildern wird die Datei deutlich größer; über etwa 60 MB Bilddaten hinaus bleiben weitere Bilder aus der Datei.

**Buchtour als geplante Tour übernehmen:** Bei jeder offenen Buchtour steht der Knopf **Planen**; im Menü „…“ heißt der Eintrag **Als Planung übernehmen**. Dabei entsteht in der vorhandenen Tourplanung („Tour planen“, `#/plan`) eine geplante Tour mit der Strecke der Buchtour, dem Titel, Länge und Aufstieg; als Herkunft stehen Buch und Nummer (zum Beispiel „Wanderführer Hochschwarzwald Nr. 5“). Danach zeigt die Buchtour **geplant** (Chip, tippen öffnet die Planung), und der Filter **Geplant** zeigt sie. Eine schon geplante Buchtour wird nie doppelt angelegt; die App sagt „schon geplant“ und bietet „Planung öffnen“ an. Bereits gewanderte Buchtouren lassen sich nur über **Trotzdem planen …** (mit Rückfrage) planen. **Mehrere planen …** im Buch öffnet den Dialog „Buchtouren planen“: Du wählst mehrere offene Buchtouren (nichts vorgewählt, „Alle“ und „Keine“ helfen) und bestätigst „n Buchtouren planen“. **Rückgängig machen** steht an der Meldung; **Planung entfernen …** im Menü setzt die Planung auf „verworfen“ (Notizen bleiben erhalten, eine spätere Übernahme nimmt sie wieder auf). Der Status „geplant“ gilt nur in Meine Touren; die Export-Datei für das Tagebuch bleibt unverändert. Ist „Tour planen“ ausgeschaltet, erscheinen die Knöpfe nicht.

<img src="handbuch/bilder/65-buchtouren-planen.png" alt="Dialog Buchtouren planen mit zwei offenen Buchtouren, nichts vorgewählt">

*Abbildung 7b: „Mehrere planen …“ im geöffneten Buch: der Dialog „Buchtouren planen“. Nichts ist vorgewählt, „Planen“ bleibt grau, bis du eine Buchtour ankreuzt.*

**Tournamen angleichen:** Der Knopf schlägt für gewanderte Touren den **Tournamen** der Buchtour vor. Jede eigene Tour, die einer Buchtour folgt, bekommt eine Zeile **Alt → Neu**; wurde eine Buchtour fünfmal gegangen, sind es fünf Zeilen, und „5 Touren zu „Titel““ sagt es dazu. Jede Zeile nennt die **Abdeckung** in Prozent: „deckt 78 % der Buchtour ab“ heißt, die Tour folgt 78 % der Buchtour. Touren mit **weniger als 85 %** tragen den Zusatz „nur teilweise“ und sind **nicht vorgewählt** (zum Beispiel 9,3 km gegen 15,9 km Buchtourlänge). Diese Touren bekommen als neuen Namen „Titel der Buchtour (gekürzt)“ statt des reinen Titels, damit man gekürzte Läufe in der Liste erkennt; der Zusatz steht in allen Sprachen als „(gekürzt)“, damit Tagebuch und Meine Touren gleich heißen. Heißt eine Tour schon „Titel (gekürzt)“, erscheint sie nicht mehr in der Liste. Die übrigen sind vorgewählt. Du kannst jede Zeile ein- oder ausschalten, mit „Alle“ und „Keine“ alle auf einmal; der Zähler zeigt „n von m gewählt“. Passt eine Tour zu mehreren Buchtouren, zählt die mit der höchsten Abdeckung. **Vor „Umbenennen“ geschieht nichts**; danach stehen die alten Namen im **Protokoll** und lassen sich mit **Rückgängig machen** wiederherstellen. Am Handy stehen „Alt“ und „Neu“ übereinander, die ganze Zeile ist antippbar.

<img src="handbuch/bilder/66-tournamen-angleichen.png" alt="Dialog Tournamen angleichen mit Abdeckung und nur teilweise">

*Abbildung 7c: „Tournamen angleichen“. Die erste Zeile (Ausschnitt) deckt 100 % der Buchtour ab und ist vorgewählt; die beiden Zeilen darunter decken nur 75 % ab („nur teilweise“) und sind nicht vorgewählt.*

**Komoot nur auf ausdrücklichen Wunsch:** Der Schalter **Auch bei Komoot umbenennen** (Vorgabe: aus) gleicht zusätzlich die Namen bei Komoot an. Das geschieht nur, wenn du ihn selbst einschaltest und eine eigene Bestätigung mit der Anzahl der betroffenen Touren gibst; Meine Touren benennt bei Komoot nie von sich aus um. Schlägt eine Tour fehl, steht der Grund bei dieser Tour; ist Komoot nicht verbunden, sagt die App das, statt zu raten. Auch das **Rückgängig machen** bietet Komoot nur auf Wunsch an. Die Sicherung enthält Ordner und Protokoll.

**Auswahlblatt am Handy:** Lange Auswahllisten öffnen sich am Handy (Breite bis 600 Pixel) als **Auswahlblatt** statt als Systemliste: eine Liste gilt als lang, wenn sie **mehr als 8 Einträge** hat oder ein Eintrag länger als 34 Zeichen ist. Oben steht ein Suchfeld (ohne Rücksicht auf Akzente und Groß-/Kleinschreibung), darunter die Einträge nach Buch gruppiert, in normaler Schrift; die aktuelle Auswahl ist markiert, die ganze Zeile (mindestens 48 Pixel hoch) ist antippbar, **Abbrechen** schließt, ohne etwas zu ändern. Das gilt zum Beispiel für die Auswahl der Tour bei „Tour planen“ und in der Wunschliste, aber auch für Sortierung, Sprache und Jahr. Die **Sportart** und das **Gebiet** behalten ihre eigenen Blätter. Am Computer bleibt die gewohnte Liste.

**„Aus Wanderführer wählen“ bei „Tour planen“:** Auf der Seite „Tour planen“ steht neben den Eingabefeldern eine Auswahl **Aus Wanderführer wählen …**. Am Handy öffnet sie das Auswahlblatt: die Buchtouren nach Buch gruppiert, der Name **vollständig in einer Zeile** (eine Klammer am Ende, etwa „(1)“, bleibt Teil des Namens), rechts grau **Länge und Aufstieg**, zum Beispiel „12,3 km · 450 m“; fehlt ein Wert, entfällt er.

<p align="center">
<img src="handbuch/bilder/68-handy-auswahlblatt.png" width="230" alt="Handy: Auswahlblatt Aus Wanderführer wählen mit Suchfeld, Buchgruppen sowie Länge und Aufstieg">
<img src="handbuch/bilder/67-handy-wanderfuehrer.png" width="230" alt="Handy: Seite Wanderführer mit geöffnetem Buch">
</p>

*Abbildung 7d: Am Handy: links das Auswahlblatt „Aus Wanderführer wählen“ (Suchfeld, Gruppen je Buch, Länge und Aufstieg rechts), rechts ein geöffnetes Buch auf der Seite „Wanderführer“.*

**„Aus dem Wanderführer“ auf der Tour:** Folgt eine gelaufene Tour einer Buchtour, steht unter Sportart und Datum eine ruhige Zeile „Aus dem Wanderführer: Titel (Buch)“, bei zwei Treffern mit „ · “ getrennt. Ein Klick auf den Titel öffnet die Seite „Wanderführer“, gefiltert auf diesen Titel. Ohne Treffer (oder ohne hinterlegte Wanderführer) erscheint keine Zeile; geplante Touren zeigen sie nicht.

**Wanderführer-Fortschritt (auf der Seite „Wanderführer“):** Dort steht jedes Buch als eingeklappte Karte: Titelbild (oder ein Buch-Symbol), Buchname, „x von y gewandert“ und ein Ring mit dem Anteil in Prozent. Ein Tipp klappt die Tourenliste auf (✓ gewandert mit Datum, ○ offen mit Länge und Aufstieg); lange Listen kommen in Blöcken zu 60 („Mehr anzeigen“). Welche Bücher offen sind, merkt sich das Gerät. Oben filterst du **Alle / Offen / Gewandert**, suchst über Buchnamen und Tourtitel (ein Treffer in einer Tour klappt das Buch auf) und wählst die Reihenfolge: **Buchreihenfolge**, **Nach Länge** oder **Zuletzt gewandert**; Filter, Suche und Reihenfolge stehen in der Adresse. **Buchtouren auf der Karte** zeigt die Startpunkte **aller** Buchtouren eines Buchs (die Karte entsteht erst auf diesen Knopf): **gewandert** = grün gefüllt (Tipp auf den Punkt: Titel, Länge, Aufstieg und der Link „Gewandert am …“ zur eigenen Tour), **offen** = hell mit grauem Umriss (Tipp: Titel, Länge, Aufstieg). Darüber stehen der Zähler „x von y gewandert“ und die Legende; Buchtouren ohne Startpunkt fehlen auf der Karte und stehen darunter als „n ohne Position“ (sie zählen im Zähler mit); hat keine einzige eine Position, steht dort „Keine Buchtour mit Position.“ Dieselbe Darstellung zeigt Mein Tourentagebuch. **Titelbild wählen** nimmt ein Bild von deinem Gerät – etwa das Titelbild, das du dir selbst beim Verlag heruntergeladen hast; die App lädt nie selbst Bilder aus dem Netz. Es wird auf etwa 400 Pixel verkleinert, gehört zur Datensicherung und verschwindet mit dem Buch; **Titelbild entfernen** nimmt es wieder weg. **Fortschritt im Buch:** Unter „x von y gewandert“ steht „dieses Jahr gewandert: n“ (nur wenn n größer als 0 ist). In der Reihenfolge-Auswahl gibt es zusätzlich **Entfernung**: Erst auf diesen Tipp fragt die Seite den Standort deines Geräts ab (er wird nicht gespeichert und nirgends hingesendet, nur die Luftlinie zum Startpunkt der Buchtour wird im Browser gerechnet). Offene Buchtouren stehen dann zuerst, die nächste ganz oben, danach die gewanderten; Buchtouren ohne Startpunkt kommen zuletzt. Fehlt der Standort (nicht erlaubt oder nicht verfügbar), nimmt die Seite den Heimatort aus Verwaltung → Allgemein → Heimatort und Puls und sagt es dazu; gibt es auch den nicht, erklärt eine Meldung, wo du ihn einträgst. Ein geteilter Link mit dieser Reihenfolge holt den Standort nie von selbst. Unter der Liste klappt **Buchtouren geschafft** eine Zeile je Jahr auf (Anzahl neu gewanderter Buchtouren über alle Bücher, neueste Jahre zuerst). **Jahr einer Buchtour:** das Jahr der jüngsten eigenen Tour, die ihr folgt (dieselbe Tour wie bei „Gewandert am …“ in Liste und Karte), in der Zeitzone der App; jede Buchtour zählt genau einmal, auch wenn du sie mehrfach gegangen bist. Wiederholst du eine Buchtour in einem späteren Jahr, wandert sie in dieses Jahr; die Summe über alle Jahre ist immer gleich der Zahl „gewandert“.

### 4.8 Hochladen (nur auf deinen Wunsch)

Der Reiter **Touren holen** nimmt unter **Portale (Upload)** die Zugänge zu **Strava** (eigene App anlegen, Client-ID und -Secret eintragen, „Mit Strava verbinden“) und Komoot auf. Hochgeladen wird einzeln (Tour → **Bearbeiten → Hochladen**) oder gesammelt, immer nur ausdrücklich. Dort stellst du auch die **Tourplanung** ein (Routing über einen BRouter-Dienst; öffentlich, auf dem eigenen Server oder im Netz).

**Komoot: immer privat.** Komoot gibt jeder hochgeladenen Tour zuerst die **Standard-Sichtbarkeit deines Kontos** (Komoot → Einstellungen → Privatsphäre). Steht sie dort auf „Jeder“, wäre eine hochgeladene Tour sofort öffentlich. Meine Touren setzt die Tour deshalb gleich nach dem Hochladen auf **„privat“** und liest danach bei Komoot nach, ob das stimmt:

* **„Bei Komoot: privat bestätigt“** (grün) – alles in Ordnung.
* **„Sichtbarkeit unbestätigt – bitte in Komoot prüfen“** (gelb) oder **„öffentlich – bitte in Komoot prüfen“** (rot) – Komoot hat „privat“ nicht bestätigt. Das Fenster „Tour hochladen“ bleibt dann offen und zeigt eine deutliche Warnung. Öffne die Tour in Komoot und stelle sie auf „Nur ich“ (oder lösche sie dort).

Der Hinweis steht auch auf der Tourseite unter den Knöpfen. Ist eine Tour nicht privat, gibt es dort den Knopf **Bei Komoot auf privat setzen** (mit Rückfrage). Meine Touren macht nie etwas öffentlich und lädt keine Fotos, Highlights oder Tipps zu Komoot.

**Notiz und Pins mitsenden:** Im Fenster „Tour hochladen“ (und als Vorgabe unter Verwaltung → Touren holen → Portale → „Komoot: Sichtbarkeit, Notiz und Pins“) steht **Notiz und Pins mitsenden** – vorgegeben ist „an“. Dann geht deine Notiz als Beschreibung und jeder Pin (Wegpunkt aus der Aufzeichnung, mit Uhrzeit und Text) als Wegpunkt in die **gesendete** GPX-Datei; ein benannter Gipfel kommt als Wegpunkt dazu. Die bei dir gespeicherte GPX-Datei bleibt unverändert. Ob Komoot Beschreibung und Wegpunkte bei einer aufgezeichneten Tour anzeigt, ist nicht sicher – sieh es dir bei der ersten Tour in Komoot an.

**Frühere Uploads prüfen:** Unter Verwaltung → Touren holen → Portale → **Sichtbarkeit bei Komoot prüfen …** siehst du alle Touren, die laut Meine Touren bei Komoot liegen. **Alle hochgeladenen prüfen** fragt bei Komoot eine Tour nach der anderen nach (nur lesend, mit Fortschritt) und zeigt z. B. „3 öffentlich, 12 privat, 1 unbekannt“. Auf „privat“ gesetzt wird nur, was du anklickst: je Tour **Auf privat setzen** oder – nach Rückfrage – **Alle … nicht privaten auf privat setzen**.

**Komoot-Paket (selbst hochladen):** Im Tourmenü **Teilen & Export → Komoot-Paket …** (am Rechner der Knopf „Komoot-Paket“) lädst du eine ZIP-Datei herunter: die GPX-Datei mit Pins und Notiz, die Notiz als `notiz.txt`, eine Anleitung (`README.txt`) und – nur wenn du sie einzeln ankreuzt – Fotos. Vorgegeben ist **kein** Foto. Die Fotos werden auf höchstens 2000 Pixel verkleinert; **Ort aus den Fotos entfernen** ist vorgegeben (die Aufnahmezeit bleibt). In Komoot importierst du die GPX-Datei dann selbst und wählst dabei die Sichtbarkeit; Fotos hängst du in Komoot einzeln an. Meine Touren erkennt keine Gesichter: Für erkennbare Personen und für fremde Fotos bist du selbst verantwortlich, und was in Komoot einmal öffentlich war, lässt sich nicht zuverlässig zurückholen. Das Paket darf auch ein **Betrachter**-Konto herunterladen (wie die GPX-Datei); Hochladen, Prüfen und „auf privat setzen“ nicht.

### 4.9 Fotos importieren

Fotos kommen separat – siehe [Kapitel 10](#k10).

[↑ Inhaltsverzeichnis](#inhalt)

---

<a id="k5"></a>

## 5. Die Übersicht

**Zweck:** Die Startseite zeigt auf einen Blick, wo du zuletzt warst und wie dein Jahr läuft.

Von oben nach unten (in der Standardeinstellung):

1. **Zuletzt unterwegs:** die letzte Tour mit Strecke, Aufstieg, Dauer und – wenn vorhanden – dem Puls. Mit den Pfeilen blätterst du durch die jüngsten Touren. **Tour ansehen** öffnet das Tourdetail, **3D-Strecke** zeigt die Strecke im Gelände.
2. **Dein Jahr 2026:** Touren, Strecke, Aufstieg und Dauer mit Monatssäulen und Vergleich zum Vorjahr bis zum selben Tag („–17 % gegenüber 2025 bis heute“). Darunter stehen deine Jahresziele mit Fortschritt (z. B. „243 / 400 km“). **Zur Statistik** führt weiter.
3. **Touren holen:** der Import-Bereich ([Abschnitt 4.5](#k4)).
4. **Zuletzt unterwegs:** Kacheln der letzten Touren; **Alle 27 Touren** öffnet die Liste.
5. **Erinnerungen:** eine Auswahl deiner Fotos mit dem Knopf **Zufalls-Diashow** (immer da, auch wenn der Baustein „Beste“ oder „An diesem Tag“ zeigt).

Über **Seite anpassen** und **Ansichten** gestaltest du die Übersicht selbst ([Kapitel 13](#k13)).

**Letzter Skitag:** Der Baustein **Letzter Skitag** (Katalog „Rückblick“) steht in der Standardübersicht und zeigt **Titel und Datum** deiner jüngsten Tour mit der Sportart **Ski alpin** (auch wenn sie in einer Liste liegt), **höchstens 12 Monate alt**. Darunter stehen vier Kennzahlen, **Abfahrten**, **Abstieg**, **Höchste Geschwindigkeit** und **Dauer**, und eine schmale Leiste der **Zeitverteilung** mit **Auf der Piste**, **Im Lift**, **Warten am Lift** und **Übrige Zeit**; die Werte stehen auch als Text in der Legende. **Übrige Zeit** ist die Summe aus **Pausen**, **Aufstieg zu Fuß** und **Übrigem**; die Seite **Ski** ([Abschnitt 7.5b](#k7)) nennt sie einzeln. **Antippen** öffnet die Seite **Ski** dieser Tour. Gibt es keine Skitour oder keine in den letzten 12 Monaten, ist der Baustein **unsichtbar** (im Bearbeitungsmodus steht ein Platzhalter), wie „Vor einem Jahr in dieser Gegend“. Du kannst ihn wie jeden Baustein **entfernen** und über **Baustein hinzufügen** (**Wieder hinzufügen**) zurückholen ([Kapitel 13](#k13)). Er rechnet mit der Rechnung der Ski-Seite erst, wenn er sichtbar ist, zeigt **kein 3D** und keine Pistennamen und braucht **kein Netz**.

<img src="handbuch/bilder/skitag-baustein.png" alt="Baustein Letzter Skitag mit Kennzahlen und Zeitverteilungs-Leiste">

*Abbildung 10a: Der Baustein **Letzter Skitag** auf der Übersicht (erfundener Skitag, Zahlen frei erfunden).*

Der Browser behält die Bilder der Übersicht (Kopfbereich, „Zuletzt unterwegs“, „An diesem Tag“, Erinnerungen, „Zuletzt aufgenommene Fotos“, „Wiederentdecken“): Beim nächsten Öffnen oder Neuladen erscheinen sie sofort, ohne erneut beim Server nachzufragen. Die **zufälligen** Erinnerungen und die Tour bei **Wiederentdecken** bleiben deshalb in diesem Browser-Tab bis zum nächsten Tag dieselben; neue Fotos holst du mit **Neu mischen** (falls in den Einstellungen des Bausteins eingeschaltet) bzw. **Andere Tour**.

### Zeitraum der Seite

Die Leiste **Zeitraum der Seite** ist **standardmäßig ausgeblendet**: Ohne Anpassung zeigt jeder Baustein seinen eigenen Zeitraum, die Übersicht sieht aus wie gewohnt. Du blendest sie über **Seite anpassen** mit dem Schalter **Zeitraum der Seite anzeigen** ein (gespeichert je Seite und Ansicht, wieder ausschaltbar). Ein gewählter Seitenzeitraum ist nie unsichtbar: Gilt einer (aus einer Adresse mit `?z=…`, deiner letzten Wahl oder einer gespeicherten Ansicht), steht die Leiste immer da, und der Schalter ist dann gesperrt, bis du auf „Je Baustein“ zurückgesetzt hast.

Eingeblendet steht ganz oben auf der Übersicht die einklappbare Leiste **Zeitraum der Seite** („Jeder Baustein zeigt seinen eigenen Zeitraum“). Mit **Gesamte Zeit**, **Laufendes Jahr**, **Letzte 12 Monate**, **Vorjahr**, einer Jahresauswahl (**Jahr …**) und **Von–bis …** legst du einen gemeinsamen Zeitraum fest, der für alle Bausteine mit Zeitbezug gilt, zum Beispiel „Dein Jahr“, Eigene Kennzahlen oder „Jahreszeiten und Wetter“. Im Kopf der Leiste steht der gewählte Zeitraum („Das Jahr 2025“), **Zurücksetzen** hebt die Wahl auf. Ein Baustein behält seinen eigenen Zeitraum, wenn du in seinen Einstellungen **Zeitraum der Seite verwenden** abschaltest. Der gewählte Zeitraum steht in der Adresse der Seite; nach einer Änderung zeigt die Übersicht „geändert“ und **Ansicht speichern**, damit du die Wahl in der Ansicht behalten kannst. Mit einem Klick auf den Titel der Leiste klappst du sie ein. Auf dem Handy steht statt der Leiste der Chip **Zeitraum: …** in der Werkzeugzeile. Die Statistik hat dafür ihre eigene Filterleiste, die zusätzlich den Knopf **Vorjahr** bietet ([Abschnitt 11.1](#k11)).

![Übersicht mit hervorgehobener Leiste „Zeitraum der Seite“, Vorjahr gewählt](handbuch/bilder/01b-uebersicht-zeitraum.png)

*Abbildung 9: Die Leiste „Zeitraum der Seite“ (rot umrandet), eingeblendet über Seite anpassen. Gewählt ist „Vorjahr“: „Dein Jahr“ zeigt jetzt 2025.*

**Was ist das? Die Erklärung in der App.** Beim Schalter in „Seite anpassen“ (**Was ist das?**) und in der Leiste selbst (**ⓘ Hilfe**, mit `aria-expanded`) klappt dieselbe kurze Erklärung auf:

* **Fitness-Einordnung** (nur im Katalog, Kategorie „Zahlen“): ordnet deine letzten 12 Wochen in Relation zu deinem Alter ein (Umfang gegen die WHO-Empfehlung, Regelmäßigkeit, Intensität mit Puls oder Aufstieg je Stunde). Du gibst nur dein Geburtsjahr an; es bleibt privat in deinem Konto und erscheint nie in Freigaben, Exporten oder bei Betrachtern. Formeln und Quellen stehen im Baustein unter „So wird gerechnet“. Orientierung, keine medizinische Aussage.
* Ein Zeitraum für alle Bausteine der Seite, die mit Zeit zu tun haben, statt für jeden Baustein einzeln.
* Ein Baustein behält seinen eigenen Zeitraum, wenn du in seinen Einstellungen „Zeitraum der Seite verwenden“ abschaltest.
* Bausteine ohne Zeitbezug, zum Beispiel „Heute vor X Jahren“ und die Erinnerungen, sind nicht betroffen.
* Deine Auswahl merkt sich die App; „Ansicht speichern“ legt sie in der Ansicht ab. Die Adresse mit `?z=…` lässt sich teilen und blendet die Leiste ein.

In den Einstellungen eines Bausteins steht unter **Zeitraum der Seite verwenden**, was gerade gilt („Gerade gilt: 2025 von der Seite“ oder „Dieser Baustein nutzt seinen eigenen Zeitraum“).

![Übersicht](handbuch/bilder/01-uebersicht.png)

*Abbildung 10: Die Übersicht (siehe auch Abbildung 1).*

**Hinweis-Bausteine:** Im Katalog gibt es Bausteine, die sich nur zeigen, wenn es einen Anlass gibt – etwa „Meilenstein erreicht“, „Lange Pause“, „Neuer Bestwert“, „Erholungshinweis“ oder „Datensicherung“. Ist nichts los, sind sie unsichtbar und brauchen keinen Platz. Die Warnung „Ziel in Gefahr“ ist eine Darstellung des Bausteins **Ziele** („Nur Warnung“); der Baustein zeigt deine Ziele sonst als Balken oder Ring. Bestwerte und Top-Touren sind der Baustein **Bestwerte** (Anzahl 1, 3, 5 oder 10).

[↑ Inhaltsverzeichnis](#inhalt)

---

<a id="k6"></a>

## 6. Touren-Liste, Filter und Suche

**Zweck:** Alle Touren in einer sortier- und filterbaren Liste.

**Schritt für Schritt:**

1. Klicke in der Menüleiste auf **Touren**.
2. Jede Zeile zeigt Streckenform, Name, Datum, Sportart, Fotos, Bewertung sowie Strecke („km“), Aufstieg („m“) und Dauer („Std.“). Ein Klick öffnet die Tour.
   Vorn steht ein **Foto der Tour** (Touren ohne Fotos zeigen weiter die Streckenform in der Farbe der Sportart). Gewählt wird ein Foto mit deinen Sternen, sonst eines aus der Mitte der Tour, das nicht als unscharf oder abgelehnt bekannt ist; dieselbe Tour zeigt immer dasselbe Foto, bis sich ihre Fotos ändern. Die Bilder bleiben im Browser: beim nächsten Öffnen der Liste wird nichts nachgeladen. Abschalten lässt sich das je Gerät unter **Konto & Freigaben → Darstellung** oder am Handy unter **Mehr → Darstellung** („Fotos in der Tourenliste“).
   **Die Liste hat eine Filterzeile** (am Handy und am Computer gleich): Suchfeld, **Sportart**, **Sortierung** und der Knopf **Filter**. Der Knopf zeigt in einem Zähler, wie viele Zusatzfilter wirken („Filter 2“), und öffnet **Zeitraum**, **Jahreszeit**, **Bewertung**, **Region**, **Gebiet** und **Schlagwort** (am Computer als kleines Fenster unter dem Knopf, am Handy unter der Zeile). **Escape** oder ein Klick daneben schließt es. Jeder wirksame Zusatzfilter steht darunter als Chip („Region: Schwarzwald ×“); ein Klick auf den Chip hebt ihn auf, **Alle zurücksetzen** alle Zusatzfilter. Adressen, gespeicherte Filter und Links (`?g=`, `?r=` …) funktionieren wie bisher.
   **Dein Filter steht in der Adresse.** Name, Sortierung und die übrigen Filter erscheinen als Teil der Adresse, zum Beispiel `#/tours?q=Heim&so=km&g=alpen` (Kürzel: `q` Name, `so` Sortierung, `g` Gebiet, `y` Jahr, `s` Sportart, `r` Region, `z` Jahreszeit, `b` Bewertung, `t` Schlagwort; nur abweichende Werte stehen darin). So bleibt der Filter nach dem Neuladen erhalten, die **Zurück-Taste** des Browsers bringt dich nach dem Öffnen einer Tour zur gefilterten Liste, und du kannst die Adresse als Link weitergeben. Beim Tippen legt die App keine neuen Einträge im Verlauf an, ein Druck auf Zurück springt also nicht Buchstabe für Buchstabe zurück. Bisherige Adressen wie `?g=` bleiben gültig. Die Fotos-Seite behält ihre Adressen (`?y=`, `?g=`); Reisen und Gebiete haben kein Textfeld in der Liste.
   **Die Liste bündelt Wiederholungen.** Eine Strecke, die du mehrfach gegangen bist (dieselbe Auswertung wie das Wiederholungs-Zeichen aus zwei Pfeilen mit „4×“), erscheint als **eine Zeile**: Name, Titelbild und Werte (Strecke, Aufstieg, Dauer) der **neuesten** Tour, dazu das Zeichen mit „4×“ und „zuletzt 22.08.2026“. Die Zeile steht an der Stelle ihrer ersten sichtbaren Tour in der gewählten Sortierung. Ein Klick (oder Eingabe-/Leertaste) klappt die einzelnen Touren darunter auf, neueste zuerst; ein Klick auf eine davon öffnet sie wie bisher. Die Kopfzeile („26 Touren, 483 km“) zählt weiter Touren, „Mehr anzeigen“ zählt Zeilen. Es zählen nur Touren, die der aktuelle Filter zeigt: trifft er nur 2 von 4, steht „2×“ in der Zeile, bei nur einer sichtbaren Tour bleibt es die normale Zeile. Der Schalter **Wiederholungen bündeln** über der Liste (Standard: an, gilt je Gerät; er erscheint, sobald die Auswertung der Wiederholungen da ist) zeigt wieder jede Tour einzeln. Die Liste hat keine Mehrfachauswahl; was du aufklappst, bleibt für die Sitzung erhalten (zum Beispiel beim Zurückgehen aus einer Tour).

<img src="handbuch/bilder/69-tourenliste-buendel.png" alt="Tourenliste mit gebündelter Zeile Titisee Rundweg 4× und aufgeklappten Einzeltouren">

*Abbildung 11a: Die Tourenliste mit dem Schalter „Wiederholungen bündeln“. „Titisee Rundweg“ wurde viermal gegangen und steht als eine Zeile; aufgeklappt (Pfeil rechts) erscheinen die einzelnen Touren.*

   Die Liste sagt, wenn weitere Touren derselben Strecke **nicht in der Liste** stehen, weil Filter, Suche oder Zeitraum sie ausblenden: Statt nur „2×“ steht „2× (2 weitere nicht in der Liste)“, am Handy kürzer „2× +2 ausgeblendet“. Der Tooltip nennt Datum und Namen der ausgeblendeten Touren (höchstens fünf, dann „und n weitere“). Sind alle Touren der Strecke sichtbar, steht nur „4×“.

<img src="handbuch/bilder/70-tourenliste-weitere.png" alt="Tourenliste mit Filter 2026: Titisee Rundweg 2× (2 weitere nicht in der Liste)">

*Abbildung 11b: Mit dem Filter „2026“ sind nur zwei der vier Läufe sichtbar: „2× (2 weitere nicht in der Liste)“.*

<p align="center">
<img src="handbuch/bilder/71-handy-buendel.png" width="230" alt="Handy: gebündelte Zeile aufgeklappt mit Hinweis 2× +2 ausgeblendet">
</p>

*Abbildung 11c: Dieselbe Liste am Handy: Kurzform „2× +2 ausgeblendet“, die gebündelte Zeile ist aufgeklappt.*

3. Oben filterst du:
   * **Name suchen** – Textfeld,
   * **Gesamte Zeit** (oder ein Jahr), **Alle Sportarten** (dann die Statistik-Gruppen und die Sportarten nach Kategorien),
   * Zeitraum im Jahr: **Ganzjährig**, **Sommerhalbjahr (Mai–Okt)** oder Winterhalbjahr,
   * **Alle Bewertungen** (ab ★★★★★, ★★★★ …),
   * **Alle Regionen** (Land, Bundesland), **Alle Gebiete** (Gebirge, Täler, Inseln, Küsten und Landschaften, siehe unten), **Alle Schlagwörter**,
   * Sortierung: **Neueste zuerst**, Älteste zuerst, Längste Strecke und weitere.
4. **Tour planen** öffnet die Tourplanung (Voraussetzung: die Funktion ist unter *Verwaltung → Touren holen → Tourplanung* eingeschaltet).

**Planen:**

* **Punkte setzen, Wegen folgen, Leeren:** Ein Klick auf die Karte setzt einen Punkt, ein Rechtsklick auf einen Punkt entfernt ihn. **Wegen folgen** ist ein **Schiebeschalter**: An verbindet die Punkte über Wege und Straßen, aus ergibt gerade Linien. **Leeren** entfernt alle gesetzten Punkte und **fragt vorher nach**: „Alle Punkte entfernen?“ mit **Abbrechen** links und **Entfernen** rechts; der Text sagt, ob eine bereits gespeicherte Planung unverändert bleibt (sie bleibt es) oder ob sich das Leeren nicht zurücknehmen lässt (noch nicht gespeicherte Planung). Ohne gesetzte Punkte gibt es keine Rückfrage. Dateien erzeugt die Planung mit **Als GPX exportieren** und **Als PDF exportieren**, eine GPX-Datei holst du mit „… oder importiere eine GPX-Datei“ herein.

![Planung: Rückfrage beim Leeren](handbuch/bilder/86-planung-leeren.png)

*Abbildung 14a: Die Rückfrage „Alle Punkte entfernen?“ beim Leeren der Planung (erfundene Punkte, Karte künstlich).*

* **Machbarkeit:** Unter dem Höhenprofil vergleicht eine einklappbare Karte die geplante Strecke mit deinen Touren der letzten 12 Monate (gleiche Sportart): „✓ Im gewohnten Rahmen“, „▲ Etwas mehr als gewohnt“ oder „⚠ Deutlich mehr als bisher“, immer mit Zahlen (z. B. „Deine längste Tour der letzten 12 Monate: 19,2 km mit 1.100 m; diese: 22,0 km mit 1.400 m“). Bei weniger als 6 passenden Touren steht ehrlich „Zu wenig eigene Touren für eine persönliche Einschätzung“. Die Karte nennt die **Dauer inkl. Pausen** (dieselbe Zahl wie oben) und, für Wandern und Laufen, die **reine Gehzeit ohne Pausen** nach deinem Steigungstempo.
* **Notizen & Quellen:** Ein einklappbarer Abschnitt auf der Planseite: eine mehrzeilige **Notiz** (bis 4.000 Zeichen), die **Herkunft** des Plans (eigene Planung, Komoot, Outdooractive, Wanderführer, Sonstiges, dazu ein Freitext wie Buchtitel und Seite) und eine Liste von **Links** (Titel, Adresse, Art: Wanderführer, Karte/Route, Wetter/Lawinenbericht, Hütte/Unterkunft, Sonstiges; bis zu 20). Erlaubt sind nur Adressen mit http:// oder https://; sie öffnen in einem neuen Tab und werden **nie automatisch abgerufen** oder als Vorschau geladen. Alles wird mit „Plan speichern“ gesichert; die Planliste zeigt „Notiz“ und „n Links“ als kleine Marken.
* **Passt die Tour zu mir?:** Ein weiterer einklappbarer Abschnitt für gespeicherte geplante Touren. **Form:** Strecke, Aufstieg und geschätzte Dauer gegen deine Touren derselben Sportart der letzten 12 Monate („kürzer/ähnlich/länger als deine üblichen“ im Verhältnis zum Median, dazu „länger als x % deiner Touren“ und der Vergleich mit deiner längsten bzw. höchsten Tour; über 120 % davon steht ein Hinweis). Bei weniger als 5 Vergleichstouren steht „Zu wenig Vergleichstouren“, nie ein Platzhalter. Die Trainingsbelastung der letzten 4 Wochen steht nur dabei, wenn genug Uhr-Werte vorliegen. **Tageslicht:** Mit Datum (leer = heute), Startzeit (leer = 09:00) und Pausenpuffer (leer = 20 %) rechnet die App Sonnenaufgang und -untergang am Startpunkt und die geschätzte Rückkehr (Start + Dauer + Puffer): „Rückkehr vor Sonnenuntergang mit 1:20 Std. Reserve“ (ab 60 Minuten), „Knapp“ (unter 60 Minuten) oder „nach Sonnenuntergang“. Darunter stehen deine gespeicherten Links der Art Wetter/Lawinenbericht. **Das ist Orientierung, keine Sicherheitsgarantie:** Wetter, Lawinenlage und Gelände musst du selbst prüfen; Dämmerung ist keine Sicherheitsaussage.
* **Als PDF exportieren:** Neben **Als GPX exportieren** steht der Knopf **Als PDF exportieren**. Er erzeugt aus der **gespeicherten** geplanten Tour ein Blatt zum Mitnehmen (A4 hochkant, auch in **Schwarzweiß** gut lesbar; die Datei heißt `Plan_<Name>_<Datum>.pdf`, Datum = geplantes Datum, sonst der Tag des Speicherns). Ist die Tour noch nicht gespeichert, meldet die Seite „PDF exportieren nicht möglich: Bitte die geplante Tour zuerst speichern“; Änderungen, die du noch nicht mit **Plan speichern** gesichert hast, stehen nicht im Blatt. **Seite 1:** Name, Sportart, Datum und Startzeit (nur wenn gespeichert), **Strecke**, **Aufstieg**, **Abstieg**, **Höchster Punkt**, **Dauer (geschätzt)**, bei Datum und Dauer auch Sonnenauf- und -untergang am Start und (mit Startzeit) die geschätzte Rückkehr, die Herkunft, die **Karte** (Strecke schwarz, Start als weißer, Ziel als schwarzer Punkt), das **Höhenprofil**, die Notiz (bis 400 Zeichen, längere stehen auf Seite 2), ein Feld **Wetter und Lawinenlage** (gespeicherte Links der Art „Wetter/Lawinenbericht“, dazu Zeilen „Wetter geprüft am“ und „Lawinenlage geprüft am“ zum Ausfüllen von Hand; die App ruft nichts ab) und der Kasten **Notfall** mit dem europäischen **Notruf 112**, dem Hinweis „Mobilfunk kann fehlen“ und den Zeilen „Kontaktperson“ und „Telefon“ zum Ausfüllen von Hand. Das **Land** der Tour bestimmt die App aus den Koordinaten der Planung, ohne Internet und ohne Dienst: aus Start, Ende, Wegpunkten und der Strecke, mit eingebauten, **vereinfachten** Ländergrenzen (Natural Earth, Public Domain). Im Kasten stehen die Notrufnummern dieses Landes (z. B. „Österreich: 140 Bergrettung · 144 Rettung · 112 Notruf“); berührt die Tour mehrere Länder, stehen alle berührten (höchstens 3) im Kasten, die Hinweise je Land in der Tabelle darunter. Liegt ein Punkt näher als etwa 2 km an einer Grenze, erzwingt die App keine Zuordnung und nennt beide Länder, mit dem Vermerk „Grenznah“. Ist die Planung mit einer gelaufenen Tour verknüpft, für die die App das Land schon gespeichert hat (Datenpflege, „Regionen“), steht dieses Land zuerst. Liegt die Tour in keinem der neun Länder der Tabelle (oder im Meer), rät die App keins und der Kasten zeigt nur die 112. Darunter steht die kleine Tabelle **Notruf in den Alpenländern** (Deutschland, Österreich, Schweiz, Italien und Südtirol, Frankreich, Liechtenstein, Slowenien, Tschechien, Polen) mit dem Satz „Europaweit 112; Mobilfunk kann fehlen …“ und „Stand: Dezember 2026, vor der Tour prüfen“; sie steht auf Seite 1, wenn dort Platz ist, sonst oben auf Seite 2. Die Nummern stammen aus Angaben der Rettungsorganisationen und Behörden und können sich ändern; sie sind nicht auf einem Drucker geprüft. Die Grenzen sind vereinfacht (auf rund 150 m) und an Seen (z. B. Bodensee) nicht verlässlich. **Seite 2** gibt es nur bei Bedarf: lange Notiz, **Wegpunkte** (Nummer, Breite, Länge, Kilometer ab Start, Höhe; bei 3 bis 60 gesetzten Punkten, bei importierten Strecken mit vielen Punkten entfällt die Tabelle) und weitere Links. Es steht nur drin, was die Planung kennt: Wegpunkte haben keine Namen, Rastplätze und Einkehr erscheinen nur, wenn sie in der Notiz stehen; es gibt keinen QR-Code. **Ohne Netz am Server:** Sind keine Kartenkacheln erreichbar, zeigt das Blatt nur die Strecke und sagt das unter der Karte; ist das Geländemodell nicht erreichbar, fehlt das Höhenprofil mit einem Satz dazu (Aufstieg und Abstieg stammen immer aus der Planung). Das Blatt ist in deutscher Sprache; Buchstaben außerhalb des Westeuropäischen Zeichensatzes erscheinen als Grundbuchstabe (ł als l). Berechtigung wie die Planung (ist die Tourplanung ausgeschaltet, ist auch das PDF gesperrt).
* **Status und gelaufene Tour:** Jeder gespeicherte Plan hat einen Status (geplant, gegangen, verworfen). Deckt eine gelaufene Tour den Plan zu mindestens 80 % ab, schlägt die Liste „Gelaufen am … vorschlagen“ vor; erst **Bestätigen** verknüpft (nie automatisch). Verknüpfte geplante Touren zeigen „geplant 2:00 Std. · gelaufen 1:42 Std. (−0:18)“ sowie Strecke und Aufstieg mit Differenz; **Verknüpfung lösen** nimmt sie zurück.
* **Baustein „Geplante Touren“ (Übersicht):** Zeigt nur offene geplante Touren (Status „geplant“) mit Strecke, Aufstieg und geschätzter Dauer; gegangene und verworfene geplante Touren sind ausgeblendet. In den Einstellungen des Bausteins lässt sich **„Gegangene geplante Touren auch zeigen“** einschalten (Standard: aus): Dann stehen gegangene geplante Touren mit „✓ gegangen am …“ und dem Vergleich „geplant … · gelaufen … (±…)“ darunter, nach den offenen. Verworfene geplante Touren erscheinen nie. Gibt es keinen offenen Plan, steht dort „Keine offenen geplanten Touren.“

![Touren-Liste](handbuch/bilder/02-touren-liste.png)

*Abbildung 11: Die Liste aller Touren.*

![Filter der Touren-Liste hervorgehoben](handbuch/bilder/03-touren-filter.png)

*Abbildung 12: Die Filter (rot umrandet) – hier ist „Wandern“ gewählt, daher steht oben „26 Touren, 483 km“.*

### Die Suche

Die Trefferliste zeigt höchstens 200 Touren auf einmal; darunter steht „Mehr anzeigen“ mit dem Stand („200 von 450“). Ein Link auf eine Seite („Tour öffnen“) führt nach der Anmeldung dorthin zurück, nicht auf die Startseite. Ist eine Tour, Reise oder ein Gebiet nicht (mehr) vorhanden, zeigt die App eine Karte „… nicht gefunden“ mit dem Weg zur Liste. Fehler des Servers erscheinen als verständlicher Satz mit **Noch einmal versuchen**, nie als Programmmeldung. Wer die Seite mit der Tastatur bedient, springt mit dem ersten Tabulator-Schritt („Zum Inhalt springen“) direkt zum Inhalt.

Das Suchfeld ganz oben („Suchen … ( / )“) durchsucht Tournamen, Notizen, Sportart, Datum, Monat, Jahr, Orte, Landkreis, Bundesland, Land, **Gebiete** und Schlagwörter; zusätzlich werden die **Reisen** durchsucht. Drücke die Taste **/**, um es sofort anzuspringen.

Die Suche ist **akzent- und apostroph-unabhängig**: „reunion“ findet „Réunion“, „strasse“ findet „Straße“, „munstertal“ findet „Münstertal“. Das gilt für das Suchfeld der Kopfzeile, den Namensfilter der Liste, die Auswertung nach Regionen und die Bausteine-Suche in „Seite anpassen“.

**Gebiete in der Suche.** Die App kennt eine eingebaute Tabelle von rund 460 Gebieten: Gebirge, Täler, Inseln, Küsten und Landschaften (zum Beispiel La Gomera, Lungau, Zillertal, Dachstein, Schwarzwald, Südtirol, Mafate, Sizilien, Lofoten). Welche Tour in welchem Gebiet liegt, berechnet die App aus dem **Startpunkt** der Tour; es wird nichts gespeichert und nichts aus dem Netz geholt. Deshalb findet „Gomera“ auch Touren, deren Name die Insel nicht nennt, und „Lungau“ auch Touren im Bezirk Tamsweg. Gesucht wird auch unter Alias (deutsch, Landessprache, englisch: „Šumava“, „Tatras“, „Mafate“; auch Regionsnamen aus Wanderführern und Namen von Wegen: „Isarwinkel“, „Westweg“, „GR 20“) und im übergeordneten Gebiet („Kanaren“ findet alle Inseln, „Schwarzwald“ auch den Südschwarzwald). Eine Tour kann in mehreren Gebieten liegen. „Südtirol“ meint nur die Provinz Bozen (auch an der Grenze genau: Sillian und Rabbi gehören nicht dazu); Touren der Provinz Trient findest du mit „Trentino“. Auf der Tourseite und im Tourblatt steht in der Regionszeile das genauste Gebiet, zum Beispiel „Mauterndorf, Lungau, Salzburg, Österreich“. Über den Touren erscheint der Abschnitt **Reisen**, wenn der Suchbegriff zu Name, Land, Orten oder Gebieten einer Reise oder zu ihrem Jahr passt; die Kopfzeile nennt dann „n Reisen, m Touren, x km“.

**Die Grenzen der Gebiete sind Näherungen** (Rechtecke und einfache Vielecke, aus Ortslagen gezogen, keine amtlichen Grenzen). Am Rand kann eine Tour dem Nachbargebiet oder keinem Gebiet zugeordnet sein; Touren ohne Startkoordinaten haben kein Gebiet.

**Filter „Gebiet“.** Neben **Alle Regionen** steht in der Tourenliste das Auswahlfeld **Alle Gebiete**. Ein Tipp (Klick, Enter, Leertaste) öffnet ein Blatt mit **Suchfeld** und einer Liste, gruppiert nach **Gebirge, Täler, Inseln, Küsten und Landschaften**. Jede Zeile zeigt den Namen, bei Gebieten, die fast ganz in einem Land liegen, das Land und rechts die **Zahl der Touren**. Die Liste enthält nur Gebiete, in denen du Touren hast – dazu Oberbegriffe wie „Kanaren“, die alle ihre Inseln zusammenfassen. Das Suchfeld findet Namen, Alias („Tamsweg“ findet den Lungau) und das Land, ohne auf Groß- und Kleinschreibung oder Akzente zu achten; **Enter** wählt den ersten Treffer, **Alle Gebiete** hebt den Filter auf, **Abbrechen** oder **Esc** schließt das Blatt, ohne etwas zu ändern. Der Filter lässt sich mit Jahr, Sportart, Region und den übrigen Filtern kombinieren, wird wie sie für die Sitzung gemerkt und zählt in der Anzeige am Knopf **Filter** mit (am Handy steht er wie Region und Bewertung hinter diesem Knopf). Die Adresse `#/tours?g=<Kennung>` öffnet die Liste mit genau diesem Gebiet (z. B. `#/tours?g=lungau`). Dieselbe Auswahl gibt es unter **Verwaltung → Daten & Pflege → Werkzeuge → Umbenennen nach Regeln**, und der Baustein **Meistbesuchte Orte** kann nach **Gebiet** gliedern (jede Tour zählt einmal, im genauesten Gebiet). Welche Tour in welchem Gebiet liegt, berechnet die App wie bei der Suche aus dem Startpunkt; die Grenzen sind Näherungen (siehe oben). Die Karte, die Statistik und die Bausteine mit Sportart- und Zeitraum-Filter kennen weder Region noch Gebiet als Filter.

![Suchergebnis für „munstertal“](handbuch/bilder/53-suche-ohne-akzente.png)

*Abbildung 13: „munstertal“ ohne Umlaut findet „Herbstwanderung Münstertal“.*

![Namensfilter „Dolomiten“ in der Liste](handbuch/bilder/04-touren-suche.png)

*Abbildung 14: Der Namensfilter der Liste („Dolomiten“) zeigt die fünf Etappen der Hüttenwanderung.*

[↑ Inhaltsverzeichnis](#inhalt)

---

<a id="k7"></a>

## 7. Das Tourdetail

**Zweck:** Alles zu einer Tour an einem Ort. Das Beispiel hier ist „Dolomiten Tag 3 Rosengarten – Sella“.

### 7.1 Kopf, Kennzahlen, Notiz, Bewertung

Oben stehen Sportart, Datum und Name. Rechts oben gehst du mit **Vorherige** und **Nächste** durch die Touren. Darunter:

* drei Knöpfe: **Ansehen**, **Bearbeiten**, **Teilen & Export** (Abschnitt 7.7),
* eine Marke wie „lokal gespeichert“,
* die **Notiz zur Tour** (Wetter, Begleitung, Einkehr …). Sie ist eingeklappt: eine schmale Zeile mit **Notiz hinzufügen** bzw. dem Anfang deiner Notiz. Ein Druck klappt das Feld auf, du tippst; ein erneuter Druck, die Taste Esc oder das Verlassen des Felds klappt zu und speichert („Notiz gespeichert“). Betrachter sehen die Notiz nur als Text,
* **Schlagwörter** und – bei Mehrtagestouren – ein Hinweis mit Link zur Gesamtansicht,
* die **Bewertung** mit fünf Sternen. Die Sterne stehen kompakt in der Zeile mit Sportart und Datum (Tooltip „Meine Bewertung“); ein Druck auf den gewählten Stern oder auf das ✕ dahinter (Computer) entfernt sie,
* die **Kennzahlen**: Strecke, Aufstieg, Abstieg, Dauer, **Ø Tempo** (Strecke durch Bewegungszeit, siehe unten), **Höchster Punkt**, Neuland. Am Computer stehen Zahl und Einheit hier immer in einer Zeile; reicht die Breite nicht, rücken ganze Kacheln in die nächste Zeile.

![Tourdetail, oberer Teil](handbuch/bilder/05-tour-oben.png)

*Abbildung 15: Der obere Teil des Tourdetails.*

### 7.2 Karte

Der Baustein **Karte** zeigt die Strecke mit Start (grün) und Ziel (rot) und Fotos als Marker. Darüber stehen Gehzeit, Pausen, Steigrate und steilster Abschnitt. Mit **+/−** zoomst du, mit dem Schichten-Symbol wechselst du die Kartenart, und **Steigung** färbt die Strecke nach Steilheit.

![Karte der Tour](handbuch/bilder/06-tour-karte.png)

*Abbildung 16: Der Abschnitt „Karte“ (die Kartenkacheln fehlen in dieser Aufnahme).*

### 7.3 Höhenprofil

Das **Höhenprofil** zeigt die Höhe über der Strecke. Die **gelben Punkte** sind Fotos – anklicken öffnet sie. Hat die Tour Pulsdaten, liegt der Puls als rote Linie darüber.

![Höhenprofil mit Fotopunkten und Puls](handbuch/bilder/07-tour-hoehenprofil.png)

*Abbildung 17: Höhenprofil mit Foto-Punkten (gelb) und Puls (rot).*

### 7.4 Puls

Der Baustein **Herzfrequenz** erscheint, wenn das Gerät den Puls geliefert hat: Durchschnitt, Maximum, Minimum, Verlauf und die **Pulszonen** Z1 bis Z5 (Sehr leicht, Leicht, Moderat, Hart, Maximal) mit den Zeiten je Zone. Die Zonen richten sich nach deinem Maximalpuls (Standard 185 bpm; einstellbar unter *Verwaltung → Allgemein → Heimatort und Puls*).

![Herzfrequenz mit Pulszonen](handbuch/bilder/08-tour-puls.png)

*Abbildung 18: Herzfrequenz und Pulszonen.*

### 7.5 Geschwindigkeit und Auswertung dieser Tour

Unter **Auswertung dieser Tour** findest du **Analyse** (Bewegungszeit, Pausen und das **Ø Tempo**), **Tempo nach Steigung** (bergauf, eben, bergab) und **Messwerte**. **Detaillierte Auswertung ansehen ›** öffnet die Seite mit allen Messwerten, z. B. dem **Geschwindigkeitsverlauf** (Ø, Ø in Bewegung, Maximum) und dem Tempo (Pace). Ein Stern (*) hinter einem Wert bedeutet: aus GPS-Strecke und Zeit berechnet, kein Messwert des Geräts. Welche Messwerte da sind, hängt vom Gerät ab.

**Ø Tempo und Bewegungszeit:** Überall, wo Meine Touren ein **Ø Tempo** zeigt (Tourseite, Tourblatt, PDF, Bausteine, Statistik, Bestwerte, ähnliche Touren, Rückblick, Ski-Seite und Tagesübersicht), ist es die **Strecke geteilt durch die Bewegungszeit**, nicht durch die Dauer. Die **Bewegungszeit** ist die Zeit der Aufzeichnung ohne Pausen; als Pause gilt ein Halt von mindestens 3 Minuten innerhalb von 25 Metern (dieselbe Zahl wie in der Analyse). Sie ist nie länger als die gespeicherte **Dauer**. Hat eine Tour keine Strecke mit Zeitstempeln, gilt ersatzweise die Dauer; der Wert heißt dann trotzdem **Ø Tempo**. Beim Berühren des Werts auf der Tourseite steht „Strecke durch Bewegungszeit“. Gespeichert wird dafür nichts Neues: Deine **Dauer** bleibt unverändert, die Bewegungszeit wird aus der Strecke gerechnet und zwischengespeichert. Bei den **Bestwerten** gelten die Mindestwerte (3 km, 30 Minuten) weiter für die Dauer. Die **Planung** schätzt die Zeit dagegen inklusive Pausen und sagt das dazu.

![Detaillierte Auswertung einer Tour](handbuch/bilder/17-tour-auswertung.png)

*Abbildung 19: Die detaillierte Auswertung mit dem Geschwindigkeitsverlauf. Mit „Ändern“ legst du fest, womit die Tour aufgezeichnet wurde.*

### 7.5a Gleitschirmflug: die Flug-Ansicht

Bei Touren mit der Sportart **Gleitschirm** (auch wenn die Tour mehrere Sportarten hat) zeigt die Tourseite eine Karte **Flug**. **Flug ansehen ›** (der einzige Knopf der Karte) öffnet die Seite mit allen Flugdaten. Die allgemeine **3D-Strecke** aller Sportarten (Adresse `#/flight/…`) steht, wie bei jeder Tour, im Menü **Ansehen**. Hat die Strecke keine Zeit oder keine Höhe, steht dort **Keine Flugdaten** mit dem Grund; bei anderen Sportarten gibt es die Karte nicht (die Sportart änderst du mit **Sportart ändern …**).

* **Flugdaten:** Start, Landung, Flugdauer, **Höchster Punkt** (mit dem Zusatz „über dem Start“), Aufstieg, Strecke und Luftlinie, Max. Steigen und Sinken, Steigen in Thermiken, Gleitzahl, Geschwindigkeit, Anteile Gleiten, Kreisen, Hangflug. Alles ist aus den GPS-Daten **berechnet** (Schätzung) und hängt davon ab, wie dicht die Strecke aufgezeichnet wurde. Bei lokal gespeicherten Touren (GPX-, FIT-, Zepp-Import) rechnet die Seite mit der Originaldatei, sonst mit der gespeicherten Strecke (höchstens 1500 Punkte).
* **Thermiken:** Liste mit Höhengewinn, Steigen und Dauer. Antippen springt im Höhenprofil und im 3D-Flug zu diesem Zeitpunkt.
* **Höhenprofil:** Steigen grün, Sinken rot; die Marke lässt sich ziehen.
* **Höhenabgleich:** GPS-Höhen liegen oft daneben (bei Android-Geräten in den Alpen rund 50 m). Die Flug-Seite gleicht die Höhe an Start- und Landeplatz auf das Gelände ab, damit der Flug im 3D-Bild am Boden beginnt und endet; auch „Höchster Punkt“ und „über Grund“ rechnen damit. Ein Hinweis unten nennt die Meter. Einzelne Ausreißer werden geglättet. Die gespeicherte Strecke bleibt unverändert; ohne Höhendaten bleibt alles wie aufgezeichnet.
* **3D-Flug:** Knöpfe **Abspielen/Pause**, Zeitregler, **Tempo**, **Umkreisen/Verfolger/Pilotensicht/Kino**, **Karte/Satellit**, Zoom, **Ansicht zurücksetzen**, **Vollbild**. Mit einem Finger oder der Maus drehen und neigen, mit zwei Fingern oder dem Mausrad zoomen. Die Knöpfe für Zoom, Drehen, Überhöhen und Vollbild stehen in einer **senkrechten Leiste am rechten Rand** (unter der Werteanzeige oben links); sie sind **44 Pixel** groß wie bei Ski und Tagesübersicht (dort liegt die Leiste waagerecht oben rechts) und passen auch auf kleinen Handys in eine Spalte. Die Höhe ist überhöht dargestellt. Zuerst erscheint die **einfache Ansicht**, danach das **Gelände**. Geht das Gelände nicht (kein WebGL, Höhendaten oder Karte nicht erreichbar), bleibt es bei der einfachen Ansicht oder dem Gelände ohne Karte; eine Meldung sagt warum, **Noch einmal versuchen** lädt neu.
* **Tempo:** Der Regler **Tempo** stellt die Wiedergabe stufenlos von **Echtzeit** (1×) bis **480×** ein, in der Skala logarithmisch: unten in kleinen, oben in großen Schritten. Neben dem Regler steht der Faktor, zum Beispiel „37×“. Die Knöpfe **15×**, **60×** und **240×** springen gleich auf diese Stufen; markiert ist immer die **nächstliegende** Stufe (gemessen auf der logarithmischen Skala wie der Regler), auch wenn der Regler zwischen den Stufen steht, zum Beispiel bei 37× die Stufe 60×; der Regler rastet in der Nähe einer Stufe ein. Mit den Pfeiltasten am Regler geht es in kleinen Schritten. Das Tempo bleibt beim Wechsel der Kamera, bei Pause und Neustart der Ansicht erhalten und wird auf diesem Gerät gemerkt.
* **Pilotensicht:** Die Kamera sitzt am Gleitschirm (Flughöhe plus 2 m, nie unter dem Gelände) und schaut in Flugrichtung. Der Kurs wird aus den Messpunkten geglättet, damit das Bild in Kurven und Thermikkreisen nicht ruckt; leicht nach unten oder oben geneigt, je nachdem ob der Flug sinkt oder steigt, und in Kurven dezent zur Seite geneigt. Ziehen schaut sich um (begrenzt), zwei Finger oder das Mausrad zoomen, **Ansicht zurücksetzen** richtet den Blick wieder nach vorn. Die Pilotensicht gibt es nur mit dem **Gelände**; in der **einfachen Ansicht** steht dazu ein Hinweis. **Umkreisen** bleibt die Vorgabe, die Wahl wird auf diesem Gerät gemerkt. Bei hohem Tempo wird der Kurs zusätzlich geglättet und dreht höchstens mit etwa 140 Grad je Sekunde nach.
* **Landschaft:** Um das feine Gelände im Fluggebiet liegt eine größere, gröbere **Umgebung**, die im Hintergrund nachgeladen wird: Das Gelände endet nicht mehr an einer Kante, sondern geht in Nebel und Himmel über. Der Boden ist schärfer, besonders beim Heranzoomen und in Verfolger, Pilotensicht und Kino. Nähte zwischen den Höhenkacheln und einzelne fehlende Kacheln gleicht das Gelände aus, statt Stufen oder Löcher zu zeigen.
* **Umkreisen:** Bei Zoom 1 passt der ganze Flug ins Bild; wer weiter heranzoomt, dem folgt die Kamera dem Piloten und bleibt über den Bergen. Ein Doppeltipp setzt die Ansicht zurück. Die Knöpfe **Gelände stärker überhöhen** und **Gelände weniger überhöhen** ändern die Überhöhung.
* **Kino:** Die Kamera wechselt alle paar Sekunden die Einstellung (Verfolger, Vorbeiflug, Umkreisen, Gegenblick, Überblick) und bleibt dabei über dem Gelände. Ein Tipp aufs Bild wechselt sofort. Der Gleitschirm erscheint als gezeichnetes Symbol mit Kappe, Leinen und Pilot, in Kurven schräg.
* **Vollbild:** **Vollbild** zeigt die 3D-Ansicht auf dem ganzen Bildschirm (ohne die Funktion des Browsers auf einer festen Ebene über der Seite). Die Bedienung liegt über dem Bild; ein Tipp aufs Bild blendet sie ein und aus, nach 4 Sekunden verschwindet sie von selbst. Beenden: der Knopf, die Taste Esc oder „Zurück“.
* **Wertung und Wind:** freie Strecke, flaches Dreieck und FAI-Dreieck mit den Faktoren 1,0 / 1,2 / 1,4 je km und ein Wind aus dem Versatz der Thermikkreise. Beides ist eine **Schätzung**, keine offizielle Wertung.

<img src="handbuch/bilder/78-flug-tourseite.png" style="max-height:120mm" alt="Tourseite eines Gleitschirmflugs mit der Karte Flug, Flug ansehen und 3D-Strecke">

*Abbildung 7k: Die Tourseite eines Gleitschirmflugs: die Karte **Flug** mit **Flug ansehen ›**; darüber der Hinweis, dass die gemessene Flughöhe gilt.*

<img src="handbuch/bilder/79-flug-kennzahlen-3d.png" style="max-height:150mm" alt="Flug-Seite mit Kennzahlen und 3D-Flug über künstlichem Gelände">

*Abbildung 7l: Die Flug-Seite: oben die Kennzahlen (Flugdauer, Höchster Punkt, Aufstieg, Strecke, Max. Steigen, Thermiken), darunter der **3D-Flug** mit Abspielen, Zeitregler, **Tempo**-Regler, Schnellwahl 15×, 60×, 240×, Kamera und Karte. Das Gelände im Bild ist künstlich (siehe Hinweis oben).*

<img src="handbuch/bilder/80-flug-pilotensicht.png" style="max-height:150mm" alt="3D-Flug in der Pilotensicht">

*Abbildung 7m: Die **Pilotensicht**: die Kamera sitzt am Gleitschirm und schaut in Flugrichtung (künstliches Gelände, Beispielflug).*

<img src="handbuch/bilder/81-handy-flug-tempo.png" style="width:230px;max-height:150mm" alt="Handy: 3D-Flug mit Tempo-Regler und Schnellwahl">

*Abbildung 7n: Am Handy (390 px): der Regler **Tempo** mit dem Faktor („60×“) und die Schnellwahl **15×**, **60×**, **240×**; die Stufe, die dem Regler am nächsten liegt, ist hervorgehoben.*

<img src="handbuch/bilder/82-flug-hoehenprofil-thermiken.png" style="max-height:150mm" alt="Flug-Seite: Höhenprofil mit Thermiken, Flugdaten und Thermikliste">

*Abbildung 7o: **Höhenprofil** (Steigen grün, Gleiten schwarz, Thermiken gelb hinterlegt), **Flugdaten** und die Liste der **Thermiken** des Beispielflugs.*

<img src="handbuch/bilder/flug-kino.png" style="max-height:150mm" alt="3D-Flug mit der Kamera Kino und dem Hinweis dazu">

*Abbildung 7p: Die Kamera **Kino** mit dem Hinweis unter der Auswahl; das Gelände ist künstlich.*

<img src="handbuch/bilder/flug-vollbild.png" style="max-height:150mm" alt="3D-Flug im Vollbild">

*Abbildung 7q: Das **Vollbild**: Das Gelände füllt den Bildschirm, die Bedienung liegt darüber (künstliches Gelände).*

**Externe Quellen des Geländes** (nur beim Öffnen des 3D-Gelände geladen, immer über den eigenen Server, der die Kacheln zwischenspeichert; ohne Netz bleibt die einfache Ansicht): Höhenkacheln „Terrain Tiles“ (Terrarium) von AWS (`s3.amazonaws.com/elevation-tiles-prod`; Daten u. a. von Mapzen, USGS, SRTM und weiteren, siehe registry.opendata.aws/terrain-tiles), Karte © OpenStreetMap-Mitwirkende, Satellitenbild Esri World Imagery (© Esri, Maxar, Earthstar; auch in der Tagesübersicht für Wandern und andere Touren wählbar). Die Flugdaten selbst gehen nie nach außen.

### 7.5b Skitag: die Seite „Ski“

Touren mit der Sportart **Ski alpin** (auch in einer Liste wie „Wandern, Ski alpin“) zeigen auf der Tourseite die Karte **Ski** mit dem Knopf **Abfahrten ansehen ›**. Die Seite (Adresse `#/tour/<id>/ski`) rechnet aus den GPS-Daten, welche Teile des Tages **Abfahrten**, **Lifte** und **Pausen** waren. Ohne Zeit oder Höhe in der Strecke steht **Keine Skidaten** mit dem Grund, bei einer anderen Sportart **Kein Skitag**. Alle Werte sind **Schätzungen** aus den GPS-Daten; sie hängen davon ab, wie dicht die Uhr aufgezeichnet hat.

<img src="handbuch/bilder/ski-karte.png" alt="Tourseite mit der Karte Ski und dem Knopf Abfahrten ansehen">

*Abbildung 7r: Die Karte **Ski** auf der Tourseite.*

* **Kennzahlen (Kopf):** nur **Abfahrten**, **Abstieg** (Summe der Abfahrten) und **Höchste Geschwindigkeit**. **Dauer**, **Strecke Abfahrten** und **Höchster Punkt** stehen in der **Tagesbilanz**, alles Weitere auf der Tourseite. Am Handy stehen die Kennzahlen dreispaltig.
* **Tagesübersicht (3D):** Der ganze Tag liegt im Gelände, in der Startansicht passen alle Abfahrten und Lifte ins Bild. Das Gelände zeigt **Schnee** (weiche Schattierung, steile Flanken als Fels, Höhenlinien alle 20 m), das **Kartenbild** oder den **Satellit** (das Satellitenbild von Esri auf dem Gelände, bei kleinen Skigebieten besonders scharf; unten im Bild steht „© Esri, Maxar, Earthstar“; ist das Satellitenbild nicht erreichbar, erscheint eine Meldung und das Kartenbild gilt) – Schalter **Darstellung**, die Wahl wird gemerkt; Abfahrten, Lifte, Nummern und Namen bleiben auch auf dem Satellitenbild lesbar (heller Rand), und „Als Bild teilen“ und „Video aufnehmen“ nennen dann die Quelle Esri. Die Abfahrten sind Linien mit Saum und Schatten, die **Lifte** gestrichelt mit Nummern **L1, L2 …**; Start (Nummer) und Ziel (Ring) jeder Abfahrt sind markiert. **Färben nach:** **Tempo**, **Gefälle** oder **Tageszeit**, mit Legende; die Wahl bleibt gemerkt. Ein Finger oder die Maus dreht, zwei Finger oder das Mausrad zoomen, ein Doppeltipp setzt die Ansicht zurück, **Vollbild** füllt den Bildschirm. Eine Abfahrt antippen (im Bild, in der Liste oder bei einem Lift) hebt sie hervor und die Kamera fliegt hin. Ohne WebGL gibt es eine einfache Ansicht.

<img src="handbuch/bilder/ski-uebersicht.png" alt="Seite Ski: Kennzahlen und Tagesübersicht im Gelände">

*Abbildung 7s: Die Seite **Ski**: oben die drei Kennzahlen (Abfahrten, Abstieg, Höchste Geschwindigkeit), darunter die **Tagesübersicht** im Gelände, Abfahrten nach Tempo gefärbt, Lifte gestrichelt (erfundener Skitag, künstliches Gelände).*

* **Pistennamen aus OpenStreetMap:** Der Schalter **Pistennamen aus OpenStreetMap laden** (Vorgabe an, gemerkt) holt Namen, Farben der Pisten und die Art der Lifte von OpenStreetMap (Overpass). Gesendet wird nur das Rechteck um den Skitag, nichts über dich oder die Tour. Die Zuordnung ist vorsichtig: Eine Abfahrt bekommt einen Namen nur, wenn mindestens die Hälfte ihrer Punkte auf einer Piste liegt; passen zwei Pisten gleich gut, bleibt es bei der Nummer (**Abfahrt 5**, **L1**). Fährst du über zwei Pisten, stehen beide Namen in der Reihenfolge der Fahrt. Die **Farbe der Piste** (blau, rot, schwarz, grün) steht neben dem Namen und ist nicht die **Gefälle-Farbe** aus der Rechnung. Das Ergebnis wird je Tour gespeichert (90 Tage, ein leeres Ergebnis nur einen Tag; es ist Teil der Datenbank und der Sicherung) und ohne Netz weiter angezeigt. **Neu laden** holt es frisch, auch während der Ruhezeit nach einem Fehler (bewusst „Neu laden“: es umgeht den Zwischenspeicher; nach einem Fehler heißt der Knopf sonst **Noch einmal versuchen**). Ist OpenStreetMap überlastet, fragt die App mehrere Server nacheinander (bis zu sechs, mit leichterer Abfrage); klappt keiner, gelten die Nummern, und unter der Meldung steht die **Ursache** (zum Beispiel „HTTP 504“, „Zeitüberschreitung“ oder der Anfang der Serverantwort). Dann hilft **Neu laden** später noch einmal. Wer nichts abfragen will, schaltet den Schalter aus; der Server-Betreiber kann den Abruf mit `TILE_FETCH=0` ganz sperren. Quelle: © OpenStreetMap-Mitwirkende (ODbL).

<img src="handbuch/bilder/ski-schalter.png" alt="Färben nach, Legende, Schalter Pistennamen aus OpenStreetMap laden und Als Bild teilen">

*Abbildung 7t: **Färben nach**, die Legende, der Schalter **Pistennamen aus OpenStreetMap laden** mit der Meldung „Zugeordnet: 10 Abfahrten, 10 Lifte“ und **Neu laden** sowie der Knopf **Als Bild teilen …**.*

<img src="handbuch/bilder/ski-pisten.png" alt="Liste der Abfahrten mit Pistennamen und Pistenfarben">

*Abbildung 7u: Die **Abfahrten** mit Uhrzeit, Pistenname und Pistenfarbe, Strecke, Abstieg, Tempo-Balken und den Marken „schnellste“, „längste“, „steilste“ (erfundene Namen).*

<img src="handbuch/bilder/ski-wertekarte.png" alt="Wertekarte einer Abfahrt mit Höhenprofil">

*Abbildung 7v: Die Wertekarte einer angetippten Abfahrt: Geschwindigkeit, Höhe, Gefälle, Länge und Dauer, mit Höhenprofil.*

* **Zeitverteilung:** Der aktive Tag (von der ersten bis zur letzten Bewegung) als Balken mit Minuten und Prozent: **Auf der Piste**, **Im Lift**, **Warten am Lift** (Stillstand bis 10 Minuten, bis 150 m von der Talstation, unmittelbar vor einem Lift), **Pausen** (sonstiger Stillstand ab 3 Minuten; auch eine Lücke ohne Aufzeichnung über 10 Minuten), bei Fußaufstiegen **Aufstieg zu Fuß** (langsam bergauf, kein Lift) und **Übrige Zeit** (kurze Halte, Zwischenstücke, Fahrten). Darunter zeigt **Der Tag im Verlauf** dieselben Farben als Leiste mit Uhrzeiten, dazu steht, an wie vielen Liftfahrten gewartet wurde.

<img src="handbuch/bilder/ski-zeit.png" alt="Zeitverteilung des Skitags">

*Abbildung 7w: Die **Zeitverteilung** mit dem Tag im Verlauf (die 45 Minuten Mittagspause erscheinen als **Pausen**).*

* **Weitere Abschnitte:** **Karte** (Leaflet, mit **Ganzen Tag zeigen**), **Höhenprofil** mit den farbigen Abfahrten, **Tagesbilanz** (Dauer, **Bewegungszeit** (Dauer ohne Pausen), aktive Zeit, Zeit auf der Piste, im Lift, Warten, Pausen, Abfahrten, Lifte, Abstieg, Aufstieg in Liften, Strecke Abfahrten und gesamt, längste, schnellste und steilste Abfahrt, größter Abstieg, höchster und tiefster Punkt) und die **Lifte** mit Name und Art (Sessellift, Gondelbahn, Seilbahn, Schlepplift …), wenn OpenStreetMap sie kennt. Das Gefälle wird nur über Stücke ab 100 m gerechnet; Werte über 80 % zählen als Messfehler.
* **Als Bild teilen …:** Standbild der Tagesübersicht (so, wie sie gerade auf dem Bildschirm steht: Färbung, gewählte Abfahrt, Blickwinkel) als PNG im **Hochformat 4:5** (1080 × 1350) oder **Quadrat 1:1** (1080 × 1080), mit Titel, Datum, Kennzahlen, Zeitverteilung, Legende und Quellenhinweis. **Bild speichern** legt es ab (in der Android-App im Ordner „Downloads“), **Teilen** reicht es an andere Apps weiter, wo der Browser das kann. **Video aufnehmen** (13 Sekunden Kamerafahrt, 720 Pixel breit) erscheint nur, wenn der Browser es kann.

<img src="handbuch/bilder/ski-export.png" alt="Dialog Als Bild teilen mit Vorschau">

*Abbildung 7x: Der Dialog **Als Bild teilen** mit Vorschau, **Video aufnehmen** und **Bild speichern**.*

### 7.5c Tagesübersicht für Wandern, Rad und andere Touren

Touren mit Strecke, **Zeit und Höhe** (nicht Ski, nicht Gleitschirm) zeigen auf der Tourseite die Karte **Tagesübersicht** mit dem Knopf **Tagesübersicht ansehen ›** (Adresse `#/tour/<id>/uebersicht`). Fehlt Zeit oder Höhe, steht **Keine Übersicht** mit dem Grund. Der Kopf der Seite zeigt drei Kennzahlen: **Etappen**, **Pausen** und **Höchste Geschwindigkeit** (am Handy dreispaltig). **Strecke**, **Aufstieg**, **Abstieg**, **Dauer**, **Bewegungszeit**, **Höchster Punkt** und **Ø Tempo** (Strecke durch Bewegungszeit) stehen in der eingeklappten **Tourbilanz** und auf der Tourseite. Dazu kommen die Tour im 3D-Gelände, die **Etappen**, das **Höhenprofil** und die **Tourbilanz**.

<img src="handbuch/bilder/wandern-karte.png" alt="Tourseite mit der Karte Tagesübersicht">

*Abbildung 7y: Die Karte **Tagesübersicht** auf der Tourseite einer (erfundenen) Wanderung.*

<img src="handbuch/bilder/wandern-uebersicht.png" alt="Seite Tagesübersicht: Kennzahlen und Tour im Gelände im Sommerlook">

*Abbildung 7z: Die Seite **Tagesübersicht**: Kennzahlen und die Tour im **Sommerlook** (Wiese, Fels, Wald, braune Höhenlinien), nach **Tempo** gefärbt; Start (1), Etappenenden, **Höchster Punkt** (Dreieck) und **Pausen** mit Dauer (künstliches Gelände).*

* **Darstellung:** **Sommer**, **Winter**, **Kartenbild** (die Karte als Bild auf dem Gelände) oder **Satellit** (das Satellitenbild von Esri auf dem Gelände, bei kleinen Touren besonders scharf; unten im Bild steht „© Esri, Maxar, Earthstar“; ist das Satellitenbild nicht erreichbar, erscheint eine Meldung und das Kartenbild gilt); die Wahl wird gemerkt, die Vorgabe richtet sich nach der Jahreszeit der Tour (November bis März Winter).
* **Färben nach:** **Tempo**, **Steigung** (mit Vorzeichen), **Höhe** oder **Tageszeit**, mit Legende; die Wahl bleibt gemerkt. Kurze Stücke gleicher Farbe (unter 80 m oder 30 s) werden zusammengelegt.
* **Etappen:** Eine Tour wird bei **Pausen** ab 10 Minuten (im Umkreis von 100 m), nach **Gipfeln** und an **Wendepunkten** geteilt; Touren über mehrere Tage werden je **Tag** geteilt (Nacht ab 5 Stunden). Jede Etappe hat Strecke, Aufstieg, Abstieg, Dauer, Geschwindigkeit, Höhe und die Pause davor oder danach; ein Balken zeigt die Dauer im Vergleich. Eine Etappe antippen (Liste oder Bild) hebt sie hervor, die Kamera fliegt hin, und die Wertekarte zeigt ihre Werte.
* **Bedienung:** Ein Finger dreht und neigt, zwei Finger zoomen, ein Doppeltipp setzt zurück, **Vollbild** füllt den Bildschirm. Die Knöpfe der 3D-Leiste (Zoom, Drehen, Überhöhen, Vollbild) sind 44 Pixel groß, gleich wie bei Ski und Flug. Ohne WebGL gibt es eine einfache Ansicht.

<img src="handbuch/bilder/wandern-etappen.png" alt="Etappen mit Pausen">

*Abbildung 7aa: Die **Etappen** der Beispielwanderung: Gipfelrast (20 Minuten) und Einkehr (35 Minuten) trennen sie.*

<img src="handbuch/bilder/wandern-profil.png" alt="Höhenprofil mit gewählter Etappe">

*Abbildung 7ab: Das **Höhenprofil**, gefärbt nach Tempo; die gewählte Etappe ist hinterlegt, der höchste Punkt ist markiert.*

### 7.6 Fotos der Tour

Der Baustein **Fotos** zeigt zuerst einen **Foto-Streifen** mit den besten (höchstens 12) Fotos der Tour in Aufnahmereihenfolge – nach Sternen und Schärfe gewählt, sonst gleichmäßig über die Tour verteilt; am Handy wischst du ihn zur Seite. Ein Tipp auf ein Foto öffnet das Vollbild, dort blätterst du durch alle Fotos. **Alle … Fotos** öffnet das volle Raster mit Uhrzeit (es lädt beim Herunterscrollen in Blöcken nach), **Weniger zeigen** schließt es wieder. Einmal gesehene Fotos lädt die App nicht erneut. Die Knöpfe:

* **Fotos bearbeiten**,
* **Fotos hinzufügen …**,
* **Zeit per GPS prüfen** (korrigiert falsche Kamerauhren),
* **⭐ Beste Fotos**,
* **Fotos ausrichten** (Perlenkette, siehe [Kapitel 10](#k10)),
* **Diashow**.

![Fotos der Tour](handbuch/bilder/09-tour-fotos.png)

*Abbildung 20: Fotos der Tour mit ihren Knöpfen.*

### 7.7 Die drei Menüs: Ansehen, Teilen & Export, Bearbeiten

**Ansehen** bietet:

* **Flug**, **Ski** oder **Tagesübersicht** – je nach Sportart genau einer dieser Einträge, mit Untertitel; er führt auf dieselbe Seite wie die Einstiegskarte auf der Tourseite (Abschnitte 7.5a bis 7.5c). Die Einstiegskarten haben nur **einen** Knopf: **Flug ansehen ›**, **Ski: Abfahrten ansehen ›** bzw. **Tagesübersicht ansehen ›**,
* **3D-Strecke** – die Strecke im 3D-Gelände ansehen (für alle Sportarten; nur hier),
* **Erzählung** – Zeitleiste mit Wegpunkten, Fotos und Kommentaren (mit **Teilen (mit Kommentaren)** und **Drucken**),
* **Tourblatt** – druckbare Seite mit Karte, Profil und Fotos (**Als PDF exportieren**, **Drucken**, Haken „Fotos im PDF“).

![Menü „Tour ansehen“](handbuch/bilder/10-menue-ansehen.png)

*Abbildung 21: Das Menü „Ansehen“ einer Wanderung: zuerst die Tagesübersicht, dann 3D-Strecke, Erzählung und Tourblatt; am Ende „Schließen“.*

![Erzählung der Tour](handbuch/bilder/14-tour-erzaehlung.png)

*Abbildung 22: „Erzählung“: Start, Fotos mit Uhrzeit und Puls, Ziel.*

![Tourblatt](handbuch/bilder/15-tourblatt.png)

*Abbildung 23: Das Tourblatt – oben die Knöpfe „Als PDF exportieren“ und „Drucken“.*

**3D-Strecke:** So heißt die allgemeine Ansicht der Strecke im Gelände, für alle Sportarten (Knopf **🛰 3D-Strecke** auf der Tourseite, im Menü **Ansehen**, auf der Reise-Seite **3D-Strecke über alles**). „3D-Flug“ heißt die Ansicht in der Flug-Seite der Gleitschirmflüge. Bei Gleitschirm-Touren ist die Karte **Flug** der Haupteintrag; die **3D-Strecke** steht im Menü **Ansehen**. Links (`#/flight/…`) bleiben gültig.

**Höhe bei Gleitschirmflügen:** Bei Touren mit der Sportart Gleitschirm gilt die **gemessene Flughöhe** (Barometer oder GPS), keine Geländehöhe: Das Geländemodell beschreibt den Boden unter dem Flug und würde die Höhe des Flugs verfälschen. Darum gibt es für Gleitschirmflüge **keine Höhenkorrektur aus dem Geländemodell**: Auf der Tourseite fehlen **Höhe korrigieren …** (Knopf und Menü **Bearbeiten**), stattdessen steht dort der Hinweis „Bei Gleitschirmflügen gilt die gemessene Flughöhe, keine Geländehöhe.“; die Sammel-Korrektur der Karte **Genauigkeit der Uhren** und **Daten & Pflege** nehmen solche Touren nicht mehr auf (sie zählen nie als „Auffällige Höhe“ und auch das Geräte-Merkmal „Höhe“ wird für sie nicht mehr vorgeschlagen), und der Server antwortet auf eine Anfrage zur Korrektur mit der Meldung, warum es nicht geht (409). Erlaubt bleibt **Höhe korrigieren (aus der Uhr) …**, weil die Höhe der Uhr ein Messwert ist. Wurde ein Flug früher mit dem Geländemodell korrigiert, bietet der Hinweis den Knopf **Original wiederherstellen**; danach gilt wieder die gemessene Höhe.

**3D-Strecke: Darstellung** – im Bedienfeld unten wählst du **Darstellung: Flüssig / Normal / Schön**. Am Handy gilt „Flüssig“ (weniger Bildpunkte und Höhendaten, ruhige Fahrt), am Computer „Schön“ wie bisher. Läuft die Ansicht auf deinem Gerät zu langsam, schaltet sie von selbst eine Stufe herunter und zeigt kurz „Ansicht vereinfacht“; deine Wahl bleibt gespeichert und gilt je Gerät. Die Höhendaten einer neuen Stufe gelten ab dem nächsten Start der Strecke.

**3D-Strecke: Steuerung in der freien Kamera** – im Modus „Kamera folgt“ bleibt alles wie bisher; jede eigene Bewegung wechselt in die freie Kamera.

Rechts auf der Karte der 3D-Strecke steht immer eine **Bedienleiste**: Kompass (Nadel zeigt nach Norden und wird mit der Neigung flacher; ein Tipp stellt **Norden / Draufsicht** ein), **nach links / rechts drehen**, **flacher / steiler neigen** und die Voreinstellungen **Von oben**, **Schräg** und **Hinter der Tour**. Gedreht wird um den aktuellen Punkt der Tour, nicht um die Bildmitte. Das **?** zeigt die Hilfe mit allen Belegungen; beim ersten Wechsel in die freie Kamera erscheint einmal ein kurzer Hinweis.

| Aktion | Maus | Touchpad | Touchscreen | Tastatur |
| --- | --- | --- | --- | --- |
| Verschieben | Ziehen | Ziehen (Klicken und Ziehen) | Ein Finger | – |
| Zoomen | Mausrad | Zwei Finger spreizen (Pinch) | Zwei Finger spreizen | – |
| Drehen | rechte Taste oder Strg/Cmd + Ziehen, Umschalt + Ziehen | Zwei Finger seitwärts wischen; Safari: Drehgeste | Zwei Finger verdrehen | Pfeil links/rechts (Umschalt: doppelter Schritt) |
| Neigen | wie Drehen (senkrecht ziehen), Alt + Mausrad | Zwei Finger senkrecht wischen | Zwei Finger gemeinsam nach oben/unten | Pfeil hoch/runter |

Ob eine Maus oder ein Touchpad benutzt wird, erkennt die App an der Art der Bewegung (je Geste neu). Passt das nicht – etwa bei einer Maus mit stufenlosem Rad –, stelle im Bedienfeld unten **Bedienung: Maus** (das Rad zoomt immer) oder **Bedienung: Touchpad** (Wischen dreht und neigt immer) ein; die Wahl merkt sich dieser Browser. Mit der Systemeinstellung „Bewegung reduzieren“ springen die Voreinstellungen ohne Kamerafahrt ans Ziel.

> **3D-Strecke:** Sie braucht WebGL im Browser sowie Gelände- und Kartendaten aus dem Internet. Die allgemeine 3D-Strecke aller Sportarten ist im Handbuch nicht abgebildet; für Gleitschirmflüge zeigen die Bilder 7l bis 7o im Abschnitt 7.5a die 3D-Ansicht mit **künstlichem** Gelände (die Aufnahmeumgebung hat kein Internet).

**Teilen & Export** bietet **Link senden**, **Diashow senden** (öffentlicher Link, ohne Konto zu öffnen), **Diashow-Link kopieren** (die Adresse der eigenen Diashow der Tour, nur für dich: sie öffnet sich nur mit Anmeldung), **Links verwalten …** sowie unter „Exportieren“ **Als GPX exportieren** (Strecke als GPX-Datei erzeugen und speichern) und **Komoot-Paket …**. Mehr in [Kapitel 14](#k14).

![Menü „Teilen & Export“](handbuch/bilder/11-menue-teilen.png)

*Abbildung 24: Das Menü „Teilen & Export“.*

**Bearbeiten** bietet:

* **Umbenennen**, **Schlagwörter & Alben …**, **Sportart ändern** (alle Sportarten, Favoriten-Sportarten zuerst, dann „Mehr …“ nach Kategorien; gilt auch nach dem Komoot-Abgleich, auf Wunsch auch bei Komoot geändert), **Namen passend zur Sportart:** Trägt eine lokale Tour noch ihren automatischen Standardnamen („Wanderung 19.05.2024 08:57“) und du änderst die Sportart (z. B. auf Gleitschirm), heißt sie danach „Gleitschirmflug 19.05.2024 08:57“ (gleiches Datum und gleiche Uhrzeit; im Ergebnis steht „Name angepasst: …“). Das Wort kommt aus dem Katalog der Sportarten (Vorgabename), derselbe für die Vorschläge im Umbenennen-Dialog. Eigene Namen und Komoot-Touren werden nie umbenannt; ändern der Sportart zurück stellt den Standardnamen wieder her.
* **Streckenfarbe** (Farbe und Breite auf der Karte),
* **Höhe korrigieren …** – aus dem Geländemodell (nicht bei Gleitschirmflügen, dort gilt die gemessene Flughöhe) oder aus der Uhr (Zepp); gibt es beide Quellen, fragt die App nach,
* **Track korrigieren** (Ausreißer angleichen, Fahrten herausrechnen; das Original bleibt erhalten, siehe „Ausreißer erkennen und angleichen“),
* **Hochladen** (zu Strava, Komoot … – nur auf deinen Wunsch),
* **Tour löschen** (rot, abgesetzt; entfernt die Tour nur aus Meine Touren und legt sie 30 Tage unter „Zuletzt gelöscht“ ab, siehe 15.6).

![Menü „Tour bearbeiten“](handbuch/bilder/12-menue-bearbeiten.png)

*Abbildung 25: Das Menü „Tour bearbeiten“.*

### Ausreißer erkennen und angleichen

GPS-Aufzeichnungen von Uhren und Handys enthalten manchmal **unmögliche Sprünge**: ein Punkt liegt plötzlich 2 km neben dem Weg und der nächste wieder auf ihm, oder die Höhe springt um Hunderte Meter und kehrt zurück. Solche **Ausreißer** machen die Strecke und den Aufstieg zu groß.

**Auf der Tourseite.** Findet Meine Touren Ausreißer, steht über der Karte der Hinweis **„n Ausreißer erkannt“** mit der Aufteilung in **Lagesprünge** (rote Markierung auf der Karte) und **Höhensprünge** (orange Markierung). Der Knopf **Ausreißer angleichen …** öffnet den Dialog „GPS-Track korrigieren“; dort siehst du die Stellen auf einer Karte und wählst:

* **Punkte entfernen** (Vorgabe): die Ausreißer-Punkte fallen aus der Strecke.
* **Punkte auf die Verbindungslinie legen**: die Punkte bleiben, ihre Lage wird zwischen den guten Nachbarpunkten linear (nach der Zeit) angeglichen; die Anzahl der Punkte und ihre Zeiten bleiben.
* **Höhensprünge** werden immer geglättet: die Höhe wird zwischen den Nachbarpunkten linear angeglichen, die Lage bleibt.

Danach sind **Strecke** und **Aufstieg/Abstieg** neu berechnet (um die Wirkung der Ausreißer verringert). Hat die Tour schon eine **Höhenkorrektur** (aus dem Geländemodell oder der Uhr), bleibt der Aufstieg unverändert; die Höhenkorrektur hat Vorrang. Die **Originaldatei bleibt erhalten**: **Original wiederherstellen** (im Hinweis oder im Dialog) bringt Strecke, Aufstieg und alle Werte zurück.

**Fahrten (Seilbahn, Bus, Auto).** Im Dialog stehen unter **Schnelle Abschnitte** die Stücke mit Dauertempo über der Sportart (Wandern: Ø über 12 km/h, mindestens 400 m). **Vorgewählt** sind nur sichere **Fahrten**: Ø mindestens das 1,7-Fache der Grenze (Wandern 20 km/h), mitten im Track mindestens 1,5 km und 4 Minuten, am Ende oder Anfang mindestens 0,8 km und 90 Sekunden. Kürzere oder langsamere Stücke (Laufschritt, Bergablaufen, kurzer Bus) bleiben mit dem Hinweis „langsam/kurz – vermutlich keine Fahrt“ wählbar, sind aber nicht angehakt und zählen in der Datenpflege nicht. Haken setzen heißt: das Stück wird aus **Strecke und Dauer** herausgerechnet. Darunter erscheint der Schalter **Auch aus dem Track entfernen** (nach dem Haken eingeschaltet): dann verschwindet der Weg der Fahrt aus Karte, Track und GPX-Export; Liegt die Fahrt **mitten** im Track, bleiben Einstieg und Ausstieg und dazwischen entsteht eine **Lücke**: keine Linie, keine Strecke (in der GPX-Datei ein zweites Teilstück, `trkseg`); die Zeiten bleiben. Reicht die Fahrt **bis zum Ende** (typisch: die Aufzeichnung wurde nach der Wanderung nicht beendet, danach Fahrt und Parkplatz) oder beginnt sie **am Anfang**, wird der Track einfach **gekürzt**: er endet am letzten gelaufenen Punkt (beginnt am ersten), ohne Lücke; Dauer und Tourende (bzw. Start) passen sich an, auch die Zeit des Stillstands nach der Fahrt zählt nicht mehr. Der **Aufstieg** wird aus dem verbleibenden Track neu berechnet (außer bei vorhandener Höhenkorrektur). Für eine **Seilbahn** den Schalter ausschalten: der Weg bleibt dann sichtbar und wird nur aus der Wertung genommen. Die Vorschau zeigt vorher, was sich ändert; **Original wiederherstellen** bringt alles zurück. Bitte vor dem Anwenden Karte und Uhrzeit prüfen: nur echte Fahrten anhaken.

**Stück entfernen.** Unter **Stück entfernen …** legst du selbst fest, was aus dem Track fällt – ein Blatt mit Karte (das Stück ist **rot**) und Reglern, die km, Uhrzeit und Höhe zeigen. Drei Arten: **Ende kürzen** (der Normalfall; ein Regler „Der Track endet hier“, voreingestellt auf den erkannten Beginn der Fahrt am Ende), **Anfang kürzen** und **Stück in der Mitte** (zwei Regler „Von“ und „Bis“; dort entsteht eine Lücke ohne Linie). **Stück vormerken** legt es in den Dialog; mehrere Stücke nacheinander sind möglich, jedes lässt sich mit **Zurücknehmen** wieder streichen. Erst **Korrigieren** (bzw. **Erneut anwenden**) fragt „n Punkte, x km werden entfernt – Original bleibt erhalten“ und wendet an. Strecke und Dauer verringern sich um die entfernten Stücke (nichts doppelt, wenn ein Stück eine Fahrt überlappt), der Aufstieg wird aus dem verbleibenden Track neu berechnet (außer bei vorhandener Höhenkorrektur); wer am Anfang oder Ende kürzt, verschiebt Start bzw. Ende der Tour. Fotos bleiben unberührt. **Original wiederherstellen** bringt alles zurück; Betrachter können nichts entfernen.

**Lücken im Track.** Karte, Höhenprofil, PDF/Tourblatt, Tempo- und Steigungsfarben und der GPX-Export zeichnen an der Lücke nichts und rechnen keine Strecke; Ansichten, die noch nicht angepasst sind, zeichnen die Linie über die Lücke wie bisher.

**Wann gilt etwas als Ausreißer?** Nur, wenn der Punkt (oder eine kurze Folge von höchstens 12 Punkten) **weit weg springt und die Spur danach wieder zur ursprünglichen Stelle zurückkehrt**. Bleibt der neue Ort (Pause, GPS-Verlust mit Weitergehen an anderer Stelle, Seilbahn), ist es **kein** Ausreißer und nichts wird angefasst. Die Grenzen je Sportart sind bewusst großzügig:

| Art | Lagesprung ab | Höhensprung ab |
| --- | --- | --- |
| Zu Fuß (Wandern, Gehen, Klettern …) | mehr als 25 km/h | mehr als 5 m/s |
| Laufen | mehr als 35 km/h | mehr als 6 m/s |
| Rad | mehr als 90 km/h | mehr als 12 m/s |
| Übrige (Ski …) | mehr als 150 km/h | mehr als 30 m/s |

Zusätzlich muss ein Lagesprung mindestens 40 m weit sein (sonst ist es GPS-Rauschen), ein Höhensprung mindestens 30 m (ohne Zeitstempel 100 m; ohne Zeit ein Lagesprung mindestens 300 m). Die Werte stammen aus Alltagswissen über das, was körperlich möglich ist, **nicht aus Messungen an echten Aufzeichnungen**; die Begründung steht im Quelltext (`app/trackfix.py`). Dieselbe Tabelle gilt für „Auffällige Touren“ und die Genauigkeit der Uhren (Verwaltung → Quellen). Ein Ausreißer ganz am **Ende** der Aufzeichnung lässt sich nicht von einem echten Ende nach GPS-Verlust unterscheiden und wird nicht erkannt; ein einzelner Höhenausreißer ändert den Aufstieg kaum (er wird ohnehin geglättet), verzerrt aber das Höhenprofil und den höchsten Punkt.

### Plan und Ergebnis (Soll/Ist)

Ist eine Tour mit einer Planung verknüpft (in der Planliste, z. B. über den Vorschlag „Gelaufen am … vorschlagen“ mit **Bestätigen**), erscheint auf der Tourseite unter dem Streckenverlauf die einklappbare Karte **Plan und Ergebnis**. Sie zeigt zwei beschriftete Spalten (am Handy untereinander): **Geplant** (Indigo, gestrichelte Linie als Kennzeichen) mit Name und Datum des Plans und **Gelaufen** (in der Farbe der Sportart, durchgezogene Linie) mit Name und Datum der Tour, jeweils **Strecke**, **Aufstieg**, **Abstieg** und **Dauer** (einschließlich Pausen). Unter jedem gelaufenen Wert steht die Abweichung vom Plan mit Vorzeichen, Pfeil und Wort (↑ länger/mehr als geplant, ↓ kürzer/weniger, = wie geplant – nie nur durch Farbe). Darunter liegt eine Karte mit beiden Strecken übereinander – geplant gestrichelt, gelaufen durchgezogen, dazu Start und Ziel; die Ansicht passt auf beide Strecken, die Legende nennt dieselben Farben. **Zum Plan** öffnet die Planung, **Verknüpfung lösen** hebt die Verknüpfung auf (der Plan bleibt erhalten). Ohne Verknüpfung erscheint die Karte nicht; im Katalog (**Seite anpassen** → **Baustein hinzufügen**, Kategorie **Planung**) ist sie als „Plan und Ergebnis“ für alle Touren vorhanden. Betrachter sehen die Karte ohne Knöpfe; in geteilten Links erscheint sie nie.

### 7.8 Tourseite selbst gestalten

Auch das Tourdetail besteht aus Bausteinen. **Seite anpassen** und **Ansichten** erreichst du über das Symbol mit den Schiebereglern in der Kopfzeile (am Handy: **Mehr → Diese Seite**) – siehe [Kapitel 13](#k13).

[↑ Inhaltsverzeichnis](#inhalt)

---

<a id="k8"></a>

## 8. Die Karte

**Zweck:** Alle Touren auf einer Karte – zum Beispiel, um zu sehen, wo du überall warst.

Oben links liegt **eine Leiste**:

* **Touren | Gebiete** – schaltet zwischen den Strecken und den Gebieten um (siehe unten),
* **Gesamte Zeit** – oder ein Jahr wählen, daneben die Zahl der Touren,
* **Sportarten** – klappt die Auswahl auf, nach Kategorien (Zu Fuß, Rad, Winter, Wasser, Outdoor und Sonstige) in der Reihenfolge des Katalogs, nur Sportarten mit Touren. Jede Sportart hat ihre eigene Farbe (Punkt am Knopf, Legende und Strecke gleich). Dazu deine **Statistik-Gruppen** als Knöpfe „Name = A + B + …“: ein Klick schaltet alle Sportarten der Gruppe an oder aus. Ist etwas abgewählt, nennt der Knopf die Zahl („Sportarten: 3 von 5“),
* **Anzeige** – klappt **Strecken**, **Heatmap** und **Fotos** auf: Strecken einzeln, Heatmap (Häufigkeit), Fotos als Marker (bei Fotos ohne eigenen Aufnahmeort wird die Position aus der Aufnahmezeit berechnet und blasser gezeigt).

Ein Tipp daneben oder **Esc** klappt die Auswahl wieder zu.

**Rechts** liegen die Kartenknöpfe: Zoom, Kartenart und **Standort** (zeigt deine Position; der Browser fragt nach Erlaubnis). **Unten** steht **Touren im Ausschnitt** – listet die Touren des gerade sichtbaren Kartenausschnitts in einem Fenster über allen Bedienfeldern. Es gibt immer nur ein Fenster; **Esc** oder **Schließen** schließt es und bringt den Fokus zurück auf den Knopf.

**Eigene Wanderkarte:** Unter „Mehr“ bzw. „Konto & Freigaben“ → **Eigene Wanderkarte …** wählst du einen Anbieter. Thunderforest Outdoors und MapTiler Outdoor brauchen einen Schlüssel, den du dir beim Anbieter holst (Preise und Bedingungen stehen dort); IGN Plan (Frankreich, La Réunion) geht ohne. Danach steht unter „Kartenart“ zusätzlich **Wanderkarte**. Schlüssel und Wahl bleiben auf diesem Gerät. Die Kacheln kommen direkt vom Anbieter, werden nicht offline gespeichert und gelten nicht für die 3D-Karte.

**Gebiete auf der Karte.** Mit **Gebiete** erscheint links (am Handy unten) die Liste der Gebiete, in denen du Touren hast, die mit den meisten Touren zuerst; Zeit und Sportarten gelten auch hier. Ein Tipp auf ein Gebiet zoomt hin und zeichnet, wenn vorhanden, seine Grenze gestrichelt; **›** öffnet die Gebietsseite. **Alle Gebiete mit Zahlen und eigene Gebiete** führt zur vollständigen Übersicht ([9.6](#k9)). Der frühere Menüpunkt „Gebiete“ entfällt.

*Die Abbildungen in diesem Kapitel zeigen noch die frühere Anordnung der Bedienelemente.*

Der Hinweistext am Knopf **Heatmap** erklärt den Unterschied: Die Heatmap zeichnet alle Touren in einer Farbe übereinander (häufig begangene Wege leuchten stärker) und ersetzt die farbigen Tracklinien; der Knopf **Strecken** ändert deren Farbe und Breite.

**Am Handy (mit Zähler):** Die Karte bleibt groß; oben stehen der Umschalter **Touren | Gebiete**, **Mein Standort** und **Filter & Ebenen** (darin Zeit, Sportarten, Anzeige und Touren im Ausschnitt). **Mein Standort** zeigt deine Position, solange die Karte sichtbar ist, höchstens 10 Minuten nach dem Antippen; beim Wechsel der Seite, im Hintergrund und nach Ablauf der Zeit schaltet es sich zum Akkusparen aus (Hinweis auf der Karte, erneut antippen). Der Knopf trägt eine Zahl, sobald etwas eingeschränkt oder zugeschaltet ist (ein Jahr, abgewählte Sportarten, Heatmap, Fotos; „Filter & Ebenen (2 aktiv)“), damit bei geschlossenem Blatt nichts unsichtbar wirkt. Die Fotos-Seite hat nur einen Filter (Gebiet) und bleibt wie sie ist.

![Karte mit allen Touren](handbuch/bilder/18-karte.png)

*Abbildung 26: Alle Touren, nach Sportart gefärbt (Wandern grün, Radtour orange).*

![Karte als Heatmap mit hervorgehobenen Bedienelementen](handbuch/bilder/19-karte-optionen.png)

*Abbildung 27: Die Bedienelemente (rot umrandet); hier ist „Heatmap“ eingeschaltet.*

### Die Karten-Seite anpassen

Auch die Karte ist eine anpassbare Seite (**Seite anpassen**, [Kapitel 13](#k13)). Die **Karte** selbst bleibt immer sichtbar; du kannst nur ihre Breite wählen und sie verschieben. Die Bedienelemente sind einzelne **Bedienfelder**: **Mein Standort**, **Jahr und Anzahl**, **Sportarten**, Strecken-Stil, Heatmap und Fotos sowie **Touren im Ausschnitt**. Sie lassen sich verschieben, einklappen und entfernen; ein entferntes Bedienfeld behält seine Einstellung, wenn du es wieder hinzufügst. Nach jeder Änderung passt sich die Karte an, ohne dass ein selbst gewählter Kartenausschnitt verloren geht. Im Katalog (Kategorie **Karte**) gibt es zusätzlich die Bausteine **Karten-Kennzahlen**, **Touren im Kartenausschnitt** und **Legende der Sportarten**; Vorlagen sind „Karte mit Kennzahlen“, „Karte mit Liste“ und „Nur die Karte“. Gruppen gibt es auf der Karte nicht.

![Karte im Bearbeitungsmodus mit den Bedienfeldern als Bausteine](handbuch/bilder/18b-karte-anpassen.png)

*Abbildung 28: Die Karte im Bearbeitungsmodus: Die Karte bleibt immer sichtbar, darunter stehen die Bedienfelder als eigene Bausteine (Kartenbild künstlich erzeugt).*

**Hinweis:** Karten und Tourdetails arbeiten mit den **lokal gespeicherten Strecken**; nur die Kartenkacheln kommen aus dem Internet. Für unterwegs ohne Netz kannst du Touren und Kacheln **offline vorbereiten** ([Kapitel 15](#k15)).

[↑ Inhaltsverzeichnis](#inhalt)

---

<a id="k9"></a>

## 9. Reisen und Mehrtagestouren

**Zweck:** Mehrtägige Unternehmungen weit weg von zu Hause werden automatisch erkannt und als Einheit dargestellt.

### 9.1 Wann ist etwas eine Reise?

* **Reise:** Touren **weit weg von zu Hause** (mehr als etwa 60 km) an **mindestens vier Tagen** am Stück. Wochenend- und Kurzausflüge erscheinen hier nicht; sie bleiben normale Touren.
* **Heimatort:** Die App erkennt ihn selbst aus deinen Touren. Du kannst ihn unter *Verwaltung → Allgemein → Heimatort und Puls* festlegen (Ort oder Adresse suchen, „Suchen“, Treffer anklicken, „Einstellungen speichern“). Touren in der Nähe zählen dann nie als Reise.
* **Name der Reise:** Eine erkannte Reise heißt nach dem **genauesten passenden Gebiet**, zum Beispiel „La Gomera“, „Lungau“, „Zillertal“ oder „Algarve“ statt „Kanarische Inseln“ oder „Salzburg“. Genommen wird das genaueste Gebiet, in dem mindestens 60 % der Touren der Reise starten; eine Rundreise über mehrere Inseln heißt nach dem Oberbegriff („Kanaren“). Liegt keine Tour der Reise in einem bekannten Gebiet oder keines reicht aus, bleibt es beim Bundesland bzw. Land. Gleich benannte Reisen unterscheidet die App durch den häufigsten Ort, bei gleichem Ort zusätzlich durch den Monat. Eigene Namen (**Reise bearbeiten**) und eigene Reisen behalten Vorrang; **Name leeren** bringt den automatischen Namen zurück. Die Gebietsgrenzen sind Näherungen: am Rand kann eine Reise nach dem Nachbargebiet heißen – dann hilft ein eigener Name. Bestehende Reisen können sich dadurch umbenennen.
* **Mehrtagestour:** Tourenreihen mit Namen wie „… Tag 3“ oder „… Etappe 2“ werden zusammengefasst. Mit **＋ Mehrtagestour bilden …** legst du eine selbst an.
* **Eigene Reise:** Fehlt eine Reise oder soll sie anders zugeschnitten sein (zum Beispiel ein Kurzurlaub an der Ostsee), erstellst du sie selbst: Menü **Reisen** → im Baustein **Reisen** auf **＋ Reise erstellen …**. Vergib einen **Namen** und hake die Touren ab, die dazugehören. **Es ist nichts vorgewählt.** Die Touren stehen **nach Tag gruppiert, die neuesten zuerst**, je Zeile mit Datum, Name, Ort bzw. Gebiet und Strecke (mit **Nach Gebiet** gruppierst du stattdessen nach Gebiet). Schnell geht es so:
  * **Zeitraum markieren:** Von und bis eintragen, dann **Markieren** – alle Touren dieser Tage werden gewählt (Touren einer anderen eigenen Reise nicht). Das Eintragen der Daten allein wählt nichts.
  * **Gruppenkopf:** Das Kontrollkästchen im Kopf eines Tages (oder Gebiets) wählt alle Touren der Gruppe, ein zweiter Klick nimmt sie heraus; ist nur ein Teil gewählt, zeigt der Kopf den Zustand „teilweise“ und „n gewählt“.
  * **Suchfeld** filtert nach Name, Ort, Gebiet und Datum; **Alle** und **Keine** wirken nur auf die gerade gefilterte Liste.
  * **Immer sichtbar** über der Liste: „10 Touren · 17.09.–21.11. · Darß, Gran Canaria“. Darunter stehen **Warnungen**, wenn die Auswahl wenig nach einer Reise aussieht: Touren in mehreren Ländern, mehr als 300 km auseinander, in mehr als zwei Gebieten oder mit einer **Lücke von mehr als 14 Tagen**. Die Warnungen blockieren nichts – **Speichern** geht immer.
  * **„in Reise X“:** Touren, die schon zu einer erkannten Reise gehören, tragen diesen Hinweis; beim Speichern wechseln sie in die neue Reise (Hinweis über der Liste). Touren einer anderen eigenen Reise heißen „in eigener Reise X“ und sind gesperrt.

  **Speichern** öffnet die neue Reise. Sie erscheint wie eine erkannte Reise in der Liste, in der Suche, im Reisebericht (PDF) und in der Diashow. Eine Tour gehört zu höchstens einer Reise: **Touren einer eigenen Reise zählen nicht mehr zur automatisch erkannten Reise** (diese wird entsprechend kürzer; sind alle Touren in der eigenen Reise, verschwindet sie). Löschst du die eigene Reise, gehören die Touren wieder zur erkannten. Am Handy stehen Datum, Name und Strecke in zwei Zeilen je Tour, die Summenzeile bleibt beim Blättern oben sichtbar.

### 9.2 Die Reisen-Übersicht

Menü **Reisen**. Die Seite besteht aus den Bausteinen **Mehrtagestouren**, **Reisen**, **Schlagwörter & Alben** und (zugeklappt) **Entfernte Reisen**. Gibt es noch keine Reise, steht statt eines zweiten Titels „Reisen“ nur der Hinweis, wie Reisen erkannt werden (ebenso zeigt die leere Gebiete-Seite nur einen Titel). Jede Reise ist eine Kachel mit Zeitraum, Zahl der Touren, Strecke und Aufstieg.

![Reisen-Übersicht](handbuch/bilder/29-reisen.png)

*Abbildung 29: Die Reisen-Übersicht mit der Mehrtagestour „Dolomiten“, der Reise „Dolomiten“ und dem Baustein „Schlagwörter & Alben“ (hier noch ohne vergebene Schlagwörter).*

### 9.3 Die Reise-Seite

Ein Klick auf die Reise öffnet die Seite mit:

* **Kennzahlen** (Touren, Strecke, Aufstieg, Abstieg, Unterwegs, Tage),
* **Statistik nach Sportart**,
* **3D-Strecke und Offline-Karte** (**3D-Strecke über alles**, **Karte offline speichern**),
* **Karte** mit den Tagen in verschiedenen Farben,
* **Fotos** der Reise,
* **Touren** (Liste der Etappen).

Liegt die Reise in mehreren Ländern, weit auseinander oder in mehr als zwei Gebieten, steht darüber ein ruhiger Hinweis „Wirklich eine Reise?“ mit dem Link **Reise bearbeiten** (er sperrt nichts). Oben stehen **Reisebericht (PDF)**, **Senden**, **Reise bearbeiten** (Name und Zeitraum ändern; bei einer eigenen Reise auch die Touren) und **Keine Reise** (aus der Liste entfernen; die Touren bleiben; wiederherstellen kannst du sie in der Reisenliste, siehe unten). Eine eigene Reise hat statt „Keine Reise“ den Knopf **Löschen** (mit Rückfrage; die Touren bleiben). **Der Name einer Reise bleibt nie leer:** Leerst du ihn und klickst **Speichern**, setzt die App den automatischen Namen ein und die Reise bleibt in der Liste. Eine Reise unter vier Tagen, die nur durch ihren eigenen Namen in der Liste steht, verschwindet auch beim „Standard wiederherstellen“ nicht. Die automatisch erkannte Region heißt zunächst „Reise“ oder wie das Bundesland; mit „Reise bearbeiten“ gibst du ihr einen eigenen Namen wie „Dolomiten-Hüttenweg“.

![Reise-Seite](handbuch/bilder/30-reise-seite.png)

*Abbildung 30: Die Reise-Seite „Dolomiten, Italien“ (vier Tage, 85 km).*

**Entfernte Reisen wiederherstellen:** Hast du Reisen mit **Keine Reise** entfernt, steht in der Reisenliste neben **＋ Reise erstellen …** der Hinweis „n entfernte Reisen – wiederherstellen …“. Er öffnet eine Liste mit **Wiederherstellen** je Reise (dieselben Reisen stehen im zugeklappten Baustein „Entfernte Reisen“).

### 9.3a Die Seite einer Mehrtagestour

Ein Klick auf eine Mehrtagestour (Menü **Reisen** → Baustein **Mehrtagestouren**) öffnet ihre Seite. Sie ist **genauso anpassbar wie die Reise-Seite** (**Seite anpassen** oben rechts, **Ansichten**, Vorlagen **Kompakt**, **Mit Fotos**, **Tag für Tag**) und hat ein eigenes Layout, das für alle Mehrtagestouren gleich gilt. Ohne Anpassung zeigt sie: Kopf mit **Mehrtagestour umbenennen**, **Kennzahlen**, **Statistik nach Sportart**, **3D-Strecke und Offline-Karte**, **Karte**, **Fotos** und die **Etappen** – neu ist der Baustein **Fotos**. Er zeigt die Fotos vom ersten bis zum letzten Tag der Mehrtagestour: **Alle** (Vorgabe) · **Beste** · **Zufällig** · **Neueste**, dazu **Diashow starten**, **Diashow teilen** (Link ohne Konto, 24 Stunden gültig, höchstens die besten 300 Fotos; er nennt nur den Zeitraum, nie den Namen) und **Neu mischen**. Es sind alle Fotos dieses Zeitraums, auch solche von anderen Touren an denselben Tagen. Zusätzlich gibt es die Bausteine **Reise-Kennzahlen** und **Strecke je Tag**.

### 9.4 Das Reiseblatt

**Reisebericht (PDF)** öffnet das Reiseblatt mit Karte, Statistik und Fotos. Dort stellst du ein, ob Fotos im PDF erscheinen und wie viele, und klickst **Als PDF exportieren** oder **Drucken**.

![Reiseblatt](handbuch/bilder/31-reiseblatt.png)

*Abbildung 31: Das Reiseblatt (Reisebericht).*

### 9.5 Reisen anpassen

Reise-Seite und Reisen-Übersicht sind wie alle Seiten anpassbar ([Kapitel 13](#k13)): Jeder Teil der Seite ist ein Baustein, den du verschieben, entfernen, einklappen und in der Breite ändern kannst. Der Kopf mit Titel, Zeitraum und Aktionen lässt sich verschieben, aber nicht entfernen. In der Übersicht sind Mehrtagestouren, Reisen, Schlagwörter & Alben sowie „Entfernte Reisen“ (standardmäßig zugeklappt) Bausteine. Die Seite einer Mehrtagestour (9.3a) nutzt dieselben Bausteine. Zusätzliche Bausteine: Reise-Kennzahlen, Kilometer je Tag, weitere „Fotos“-Bausteine (mehrfach einfügbar), Reisen-Kennzahlen und Reisen je Jahr; dazu gibt es fünf Vorlagen. Das Layout gilt für alle Reisen.

![Reise-Seite im Bearbeitungsmodus](handbuch/bilder/30b-reise-seite-anpassen.png)

*Abbildung 32: Die Reise-Seite im Bearbeitungsmodus: Kopf, Kennzahlen und „Statistik nach Sportart“ als Bausteine mit Breitenwahl, Pfeilen und „Entfernen“.*

### 9.6 Gebiete: Übersicht, Gebietsseite und eigene Gebiete

**Gebiet in der Regionszeile.** Unter dem Tournamen (Tourseite und Tourblatt) steht in der Regionszeile das genaueste Gebiet („Vallehermoso, **La Gomera**, Kanarische Inseln, Spanien“), im Kopf der Reise-Seite hinter dem Land „Gebiet: **La Gomera**“. Das Gebiet ist ein **Link**: ein Klick öffnet die Tourenliste mit dem Filter **Alle Gebiete** auf genau dieses Gebiet (`#/tours?g=<Kennung>`). Die Karten der Reisen und Touren in Listen bleiben ganz anklickbar und tragen keinen zweiten Link.

**Gebiete-Übersicht (auf der Karte unter Gebiete, dann „Alle Gebiete mit Zahlen“; Adresse `#/areas`).** Die Übersicht listet alle Gebiete, in denen du Touren hast, mit **Touren, Tagen, Strecke, Aufstieg** und dem **ersten und letzten Mal**. Oben stehen die Zahl der Gebiete und – wenn du welche angelegt hast – der eigenen. Das Suchfeld findet Namen, Alias und Land (ohne Groß/Klein und Akzente), **Enter** öffnet den ersten Treffer. **Nach Typ** gliedert in Gebirge, Täler, Inseln, Küsten und Landschaften, **Nach Land** nach dem Land, in dem die meisten Touren liegen; sortiert wird nach Name, **Meiste Touren**, **Längste Strecke** oder **Zuletzt besucht**. Gliederung und Sortierung merkt sich der Browser. Die Seite ist wie alle Seiten anpassbar ([Kapitel 13](#k13)): Kopf, Liste und der Baustein **Gebiete-Kennzahlen** (Gebiete, Länder, Touren in Gebieten, Strecke, Touren ohne Gebiet) lassen sich verschieben, entfernen und einklappen; dazu gibt es zwei Vorlagen („Mit Kennzahlen“, „Nur die Liste“).

**Großarl** liegt im **Großarltal** (nicht im Gasteinertal; Grenze bei etwa 13,15° Ost). Neue Gebiete: **Rheingau** (Weinbaulandschaft zwischen Rüdesheim und Wiesbaden, zusätzlich zu Taunus und Oberem Mittelrheintal), **Nahetal** (Bad Kreuznach, Bad Sobernheim, Idar-Oberstein), **Soonwald** und **Hochwald** (beide Teil des Hunsrücks, der Hochwald mit Losheim am See) und **Mullerthal** (Kleine Luxemburger Schweiz). Die Nordvogesen reichen bis etwa 49,10° Nord. Auch diese Grenzen sind Näherungen.

**Die Seite eines Gebiets (`#/area/<Kennung>`).** Ein Klick auf ein Gebiet öffnet seine Seite: **Kopf** (Name, Typ, Land, übergeordnetes Gebiet, „Alle Touren“), **Kennzahlen** (Touren, aktive Tage, Strecke, Aufstieg, Dauer, erstes und letztes Mal), **Karte** mit allen Strecken der Touren im Gebiet und der gestrichelten Grenze des Gebiets, **Beste Monate** (Säulen je Monat oder Jahr nach Touren, Strecke oder Aufstieg, darunter die stärksten Monate und das stärkste Jahr – nützlich für die Frage, wann man wieder hinfährt), **Fotos** der Touren im Gebiet (Vorschaubilder, Raster, Streifen oder Einzelbild-Show, „Diashow starten“), **Reisen in diesem Gebiet** und die neuesten **Touren**; „Alle Touren in der Liste“ führt zur Tourenliste mit dem Filter. Das Layout gilt für alle Gebiete gleich; drei Vorlagen stehen bereit („Mit Fotos“ für die Erinnerung, „Wann hinfahren“ für die Planung, „Kompakt“). Die Bausteine **Beste Monate** und **Fotos des Gebiets** gibt es auch mehrfach und mit eigenen Einstellungen im Katalog von „Seite anpassen“, aber nur auf dieser Seite.

**Eigene Gebiete.** Fehlt ein Gebiet in der eingebauten Tabelle (zum Beispiel ein Wanderrevier, das du selbst so nennst), legst du es an: **＋ Gebiet hinzufügen …** auf der Übersicht.

1. **Suche:** Name eingeben, **Suchen** (oder Enter). Der Server fragt dazu **OpenStreetMap (Nominatim)**; die Suche läuft nur auf Knopfdruck, nicht beim Tippen, nie schneller als eine Anfrage je Sekunde, und die Treffer werden 30 Tage zwischengespeichert. Übertragen wird nur der Suchbegriff. Zu große Treffer (zum Beispiel ein ganzes Land) sind markiert **zu groß** und nicht wählbar.
2. **Prüfen und ändern:** Name, Typ (Gebirge, Tal, Insel, Küste, Landschaft), Land und das **Rechteck** (Nord, West, Ost, Süd in Grad, auf der Karte zu sehen; **Kartenausschnitt übernehmen** setzt das Rechteck auf den sichtbaren Ausschnitt; darunter steht, wie viele deiner Touren darin liegen). **Speichern** öffnet die Seite des neuen Gebiets.
3. **Ohne Netz oder ohne Treffer:** Antwortet die Suche nicht (kein Internet auf dem Server, Dienst überlastet), erscheint ein Hinweis, und **Von Hand anlegen …** führt mit dem getippten Namen direkt zum Formular; Rechteck und Typ gibst du dann selbst ein. Schon einmal gesuchte Namen kommen auch dann aus dem Zwischenspeicher.

Eine Tour gehört zu einem eigenen Gebiet, wenn ihr **Startpunkt im Rechteck** liegt. Eigene Gebiete verhalten sich wie eingebaute: sie stehen in der Suche, im Filter **Alle Gebiete**, in der Regionszeile, in der Übersicht (mit dem Kennzeichen **eigen**) und **benennen Reisen**: liegen mindestens 60 % der Touren einer Reise in deinem Rechteck, heißt die Reise so (eigene Gebiete gehen vor, weil sie genauer sind als die eingebauten). Auf der Seite eines eigenen Gebiets stehen **✎ Gebiet bearbeiten** und **Löschen**. Beim Löschen bleiben Touren, Reisen und Fotos unverändert; nur die Zuordnung entfällt, und Reisen, die nach dem Gebiet hießen, bekommen wieder ihren früheren automatischen Namen. Eigene Gebiete liegen in deiner Datenbank und sind in der Datensicherung enthalten; Mitlesende (Zugang „nur ansehen“) sehen sie, legen aber keine an.

**Grenzen.** Eingebaute Gebiete sind Näherungen (siehe Kapitel 6); eigene Gebiete sind **Rechtecke**, keine Umrisse: ein schräges Tal erfasst im Rechteck auch Touren daneben. Ein Gebiet darf höchstens 30° Breite und 60° Länge messen, Gebiete über den 180. Längengrad hinweg gibt es nicht. Namen von Gebieten bleiben in jeder Sprache so, wie sie in der Tabelle oder von dir geschrieben sind („Kanaren“ wird nicht übersetzt). Nicht enthalten: die Erinnerung „Vor einem Jahr in dieser Gegend“ und ein Gebiet-Filter auf der Fotos-Seite (die Fotos eines Gebiets siehst du auf seiner Seite).

[↑ Inhaltsverzeichnis](#inhalt)

---

<a id="k10"></a>

## 10. Fotos und Diashow

### 10.1 Fotos importieren

**Zweck:** Fotos werden über die **Aufnahmezeit** (und den Aufnahmeort, wenn vorhanden) automatisch der passenden Tour zugeordnet.

**Schritt für Schritt:**

1. Menü **Fotos → Fotos importieren …** (auch in der Verwaltung unter *Fotos* und im Tourdetail unter **Fotos hinzufügen …**).
2. Einen Ordner oder einzelne Fotos auswählen – oder einfach ins Fenster ziehen.
3. Die App zeigt **je Aufnahmetag**, welcher Tour die Fotos zugeordnet werden. Pro Tag kannst du ändern: „nach Uhrzeit“, andere Tour, „ohne Tour“ oder „nicht importieren“.
4. Starten; danach steht da, wie viele Fotos Touren zugeordnet wurden.

Die Bilder werden **im Browser verkleinert**, nur die kleinen Dateien gehen über das Netz; Originale werden nie verändert.

**Weitere Wege** (Verwaltung → Fotos): der **Foto-Eingang** – Fotos einfach in den Eingangsordner kopieren (scp, rsync oder SMB-Freigabe); sie werden automatisch verkleinert, mit Aufnahmezeit übernommen und Touren zugeordnet (Prüfung alle 5 Minuten). Dazu **Bibliothek neu durchsuchen** und SMB-Ordner bzw. ein Mac-Skript.

![Verwaltung, Reiter „Fotos“](handbuch/bilder/41-verwaltung-fotos.png)

*Abbildung 33: Der Reiter „Fotos“ in der Verwaltung.*

**Falsche Kamerauhr?** Beim Import erkennt die App Zeitverschiebungen an Fotos mit Aufnahmeort und bietet eine minutengenaue Korrektur an. Bei bereits importierten Fotos prüft **Zeit per GPS prüfen** im Tourdetail die Uhrzeiten und korrigiert sie nach Rückfrage. **Fotos zuordnen** auf der Fotos-Seite ordnet nachträglich zu.

### 10.2 Die Fotos-Seite

Menü **Fotos** (mit dem Filter **Alle Gebiete**: dasselbe Auswahlfeld wie in der Tourenliste, Adresse `#/photos?g=<Kennung>`; gefiltert wird nach dem Gebiet der Tour des Fotos, **Fotos ohne Tour haben kein Gebiet** und erscheinen nur ohne Filter; Jahre ohne Fotos im Gebiet sind blass): oben **Fotos zuordnen**, **Fotos importieren …**, **Diashow 2025** (für das gewählte Jahr) und **Zufall**. Darunter Reiter je Jahr. Die Fotos sind nach Tour gruppiert; jede Gruppe hat einen eigenen Knopf **Diashow**. Ein Klick auf ein Foto öffnet die Großansicht. Unter dem Foto steht das Feld **Kommentar**: Text eingeben (höchstens 500 Zeichen), **Speichern**, später ändern oder **Löschen** (mit Rückfrage). Blätterst du weiter oder schließt du die Großansicht, wird ein getippter Text gespeichert. Es gibt mehrere Kommentare je Foto (auch von Gästen einer geteilten Diashow); das Feld bearbeitet deinen neuesten – er erscheint als Untertitel auf dem Fernseher (Diashow → **Untertitel**), solange kein Gast einen neueren schreibt. **Betrachter** sehen den neuesten Kommentar nur.

Auch die Fotos-Seite lässt sich anpassen ([Kapitel 13](#k13)): Der **Kopf** (Titel, Zahlen, Aktionen) bleibt immer sichtbar, die **Jahresleiste** und die **Fotos des Jahres** sind Bausteine, die du verschieben, entfernen oder in der Breite ändern kannst. Neue Bausteine sind **Foto-Kennzahlen** (Fotos, einer Tour zugeordnet, Touren mit Fotos, Jahre, Länder – Länder nur, wenn sie bekannt sind) und **Fotos je Jahr** (Säulen je Jahr). Vorlagen: „Mit Kennzahlen“, „Nur Fotos“ und „Jahresverlauf“.

![Fotos-Seite im Bearbeitungsmodus](handbuch/bilder/20b-fotos-anpassen.png)

*Abbildung 34: Die Fotos-Seite im Bearbeitungsmodus mit den Bausteinen Kopf, Jahresleiste und Fotos des Jahres.*


![Fotos-Seite](handbuch/bilder/20-fotos.png)

*Abbildung 35: Fotos nach Touren, Reiter für 2026 und 2025. Die Knöpfe „Diashow 2025“ und „Zufall“ sind hervorgehoben.*

![Foto in der Großansicht](handbuch/bilder/21-foto-grossansicht.png)

*Abbildung 36: Die Großansicht. Mit ← und → blätterst du, Esc schließt.*

### 10.3 Fotos auf der Strecke ausrichten („Perlenkette“)

Stimmt die Position eines Fotos nicht: Im Tourdetail auf **Fotos ausrichten** klicken, auf der Karte **ein** Foto an die Stelle ziehen, an der es sicher entstand – alle anderen Fotos wandern im gleichen zeitlichen Abstand wie auf einer Perlenkette mit. **Speichern** verschiebt die Aufnahmezeiten dauerhaft (wahlweise auch die anderen Fotos desselben Tages); **Original-Zeiten** nimmt jede Verschiebung zurück. Voraussetzung: Die Strecke enthält Zeitstempel.

### 10.4 Diashow

Die Diashow läuft im Vollbild: automatischer Wechsel (3, 5 oder 8 Sekunden), unten Tourname, Datum und Uhrzeit, Position („1/30“). Darunter steht in einer festen Zeile der neueste Kommentar zum Foto.

* **Leertaste:** Pause · **← →:** blättern · **F:** Vollbild.
* Oben rechts steht (am Handy und am Computer gleich) eine ruhige Leiste runder Knöpfe: **Vorheriges Foto**, **Pause** (danach **Abspielen**), **Nächstes Foto**, **Tempo**, **Teilen**, **Vollbild**, **Schließen**. Sie blendet sich nach 3 Sekunden aus und kommt per Tippen oder Mausbewegung zurück. Wischen blättert. Dieselben Knöpfe gelten im Foto-Viewer, in der Einzelbild-Show eines Links und im Baustein „Erinnerungen“.

![Diashow](handbuch/bilder/22-diashow.png)

*Abbildung 37: Die Diashow des Jahres 2025 (30 Fotos).*

**Diashow teilen:** In einer Tour über **Teilen & Export → Diashow senden** (zum Verschicken; **Diashow-Link kopieren** ist nur für dich und öffnet sich nur mit Anmeldung); für ein ganzes Jahr, alle Fotos oder den Zeitraum einer Reise über den Teilen-Knopf in der Diashow (bei Reisen auch über **Diashow teilen** im Baustein „Fotos der Reise“). Der Link braucht beim Empfänger **kein Konto**. Beim Tour-Link wählst du vorher, welche Fotos (alle oder nur die besten) und die Gültigkeit (7 Tage, 30 Tage, unbegrenzt). Der **Diashow-Link für ein Jahr oder alle Fotos gilt 24 Stunden** und enthält bis zu 300 der besten Fotos; abgelehnte und ausgeblendete Fotos fehlen. Der Link zeigt nur Fotos, ihre Aufnahmezeit und den Tournamen – keine Karte, keine Orte, keine Notizen, keine Strecken, keine Kommentare.

**Diashow auf den Fernseher.** In der Diashow gibt es in der Knopfleiste den Knopf **Auf Fernseher streamen** (Symbol: Bildschirm mit Funkbögen). Er erscheint in der **Android-App** – im Browser (außer Chrome und Edge, siehe unten) und am Computer gibt es ihn nicht. DLNA-Fernseher findet nur die App; Google Cast braucht Google Play Services. So geht es:

1. Handy und **Chromecast** (oder ein Fernseher mit Chromecast eingebaut, oder ein Fernseher mit **DLNA**, zum Beispiel viele Samsung-Geräte) sind **im selben WLAN**.
2. Diashow öffnen, Knopf **Auf Fernseher streamen** tippen. Die App sucht einige Sekunden und zeigt eine Liste: **Google Cast (Chromecast) …** öffnet die Geräteauswahl für Chromecast und Fernseher mit Google Cast; Fernseher ohne Google Cast erscheinen mit dem Zusatz **(DLNA)**. Wähle den Fernseher. Unten in der Liste öffnet **Bildschirm spiegeln …** die Übertragung von Android bzw. Smart View: für Fernseher, die nicht in der Liste stehen; der Fernseher zeigt dann alles, was auf dem Gerät zu sehen ist. Bei Google Cast und DLNA holt **das Handy oder Tablet** die Fotos vom Server und reicht sie weiter – auch **bei Verwandten** (Gerät und Fernseher im selben WLAN, Server über Tailscale). Die App muss dabei geöffnet bleiben. (Die **Heimnetz-Adresse** weiter unten braucht nur noch das Streamen im Browser.) Bei DLNA holt das Handy oder Tablet jedes Foto vom Server und reicht es selbst an den Fernseher weiter; das geht auch **unterwegs oder bei Verwandten** (Server über Tailscale, Gerät und Fernseher im selben WLAN). Die App schickt dem Fernseher jedes Foto einzeln (keine Überblendung, ein Wechsel kann kurz dauern) und muss geöffnet bleiben. Der Knopf leuchtet hell, oben links steht „Fernseher: <Name>“.
3. Die Fotos erscheinen auf dem Fernseher. **Weiter**, **Zurück**, **Wischen**, **Pause** und **Tempo** am Handy steuern auch den Fernseher; das Handy zeigt dasselbe Foto und bleibt bedienbar. Zum Beenden den leuchtenden Knopf noch einmal tippen. **Verlässt du die Diashow** (Schließen, Zurück) oder schließt du die App, **endet das Streamen** – der Fernseher kehrt zum Startbild zurück.

**Untertitel auf dem Fernseher – „Familien-Abend“.** Neben dem Knopf **Auf Fernseher streamen** gibt es den Knopf **Untertitel** (Symbol: Bildschirm mit Textzeilen; hell = an). Ist er an, blendet der Server in jedes gestreamte Foto unten einen dezenten Balken ein: erste Zeile **Ort · Datum** (Startort der Tour, sonst der Tourname; Datum TT.MM.JJJJ), zweite Zeile – falls vorhanden – der **neueste Kommentar** zum Foto. Zu lange Texte enden mit „…“. Die Einstellung wird gemerkt (pro Gerät und Browser) und gilt sofort für das nächste Foto. Aus = Foto ohne Balken. Der Knopf erscheint nur, wenn Streamen möglich ist. Am Handy bleibt das Foto unverändert.

**Mit Handy steuern – Fernbedienung.** Streamt die Diashow im **Browser** (Laptop, Tablet) auf den Fernseher, erscheint neben **Untertitel** der Knopf **Mit Handy steuern** (Symbol: Handy). Er zeigt einen **QR-Code** und einen **Kurzlink**; am Handy geöffnet, erscheint die Seite **Fernbedienung** mit großen Tasten: **Vorheriges Foto**, **Nächstes Foto**, **Pause** / **Abspielen**, **Untertitel** und **Streamen beenden** (zum Beenden zweimal tippen). Oben steht „Foto n von m“. Das Handy braucht **keine Anmeldung**: Der Code gilt nur für diese Sitzung, höchstens **6 Stunden**, und wird 15 Minuten nach der letzten Handy-Nutzung ungültig; mit **Fernbedienung beenden**, mit dem Ende des Streamens oder beim Schließen der Diashow endet er sofort. Das Handy sieht weder Tournamen noch Fotos, kann nur diese fünf Dinge und kommt nicht an die übrigen Daten. Der Link zeigt auf die Adresse, unter der du die Diashow geöffnet hast; bei „localhost“ auf die **Heimnetz-Adresse** des Servers. Das Handy muss den Server erreichen (gleiches WLAN oder Tailscale). Es werden keine fremden Dienste genutzt. Nicht am echten Fernseher geprüft.

**Streamen im Browser.** Der Knopf **Auf Fernseher streamen** erscheint auch, wenn du Meine Touren im **Browser** benutzt, nämlich in **Chrome oder Edge** am PC oder in Chrome auf Android. Das Streamen läuft dort über das Google-Cast-Programm des Browsers; die Geräteauswahl ist der Standarddialog des Browsers. Es gelten dieselbe **Heimnetz-Adresse** und dieselben Meldungen wie in der App. Einschränkungen:

**Nur Geräte mit Bildschirm.** Der Browser-Dialog „Auf ein Gerät streamen“ zeigt trotz Anfrage nach Bildschirm-Geräten (`video_out`) **auch Lautsprecher** (Google Home Mini, Soundbar); Fernseher erkennst du am **Bildschirm-Symbol**. Wähle nur Fernseher. Wählst du dennoch einen Lautsprecher, beendet Meine Touren die Verbindung selbst und zeigt „Dieses Gerät hat keinen Bildschirm. Wähle einen Fernseher.“, „Dieses Gerät kann keine Fotos zeigen. Wähle einen Fernseher.“ (Gerät meldet nichts, das erste Foto lässt sich nicht laden) oder nach spätestens 25 Sekunden „Verbindung zum Gerät nicht möglich.“; der Knopf springt zurück auf „aus“. In Klammern stehen Gerätebezeichnung und, falls gemeldet, Fähigkeiten. Das ist am echten Google Home Mini noch nicht geprüft.

* **Nur Chrome und Edge** (Chromium). In Firefox und Safari gibt es keinen Knopf.
* **Nur über HTTPS (oder `localhost`).** Google verlangt das für Cast im Browser. Öffnest du Meine Touren über eine reine `http://192.168.…`-Adresse, erscheint der Knopf nicht; über die Tailscale-Adresse (`https://…ts.net`) geht es. Die Fotos für den Fernseher laufen trotzdem über die **Heimnetz-Adresse des Servers**, **nicht über Tailscale**; Browser und Fernseher sollten im **selben WLAN** sein.
* **Das Skript von Google wird erst beim Tippen auf den Knopf geladen** (von `www.gstatic.com`), nie beim Öffnen der Seite; ohne Tippen verbindet sich der Browser nicht mit Google. Nur die Diashow darf es laden (Content-Security-Policy).
* Nur Geräte mit Bildschirm: ein Lautsprecher wird nach dem Verbinden (spätestens nach 25 Sekunden; die Wartezeit auf die Rückmeldung beim ersten Foto bei Geräten ohne Fähigkeitsangabe läuft ab der Verbindung und beträgt höchstens 8 Sekunden) wieder getrennt („Dieses Gerät hat keinen Bildschirm“ bzw. „kann keine Fotos zeigen“). Das Streamen endet, wenn du die Diashow verlässt oder **Streamen beenden** tippst.
* Nicht auf einem echten Fernseher mit dem echten Cast-SDK geprüft. Bei Problemen die Meldung samt „Grund“ weitergeben.

**Voraussetzung: Der Server muss im Heimnetz erreichbar sein.** Der Chromecast lädt die Fotos **selbst vom Server** (er ist nicht angemeldet und nicht im VPN). Dafür bekommt jedes Foto eine eigene Adresse, die **6 Stunden gültig** ist, nur dieses eine Foto (1920 Pixel an der langen Kante) zeigt und nichts anderes freigibt; ausgeblendete oder abgelehnte Fotos werden nie gesendet.

**Heimnetz-Adresse.** Die Adresse, mit der die App verbunden ist, darf eine andere sein: **Tailscale-Nutzer** lassen in der App die Tailscale-Adresse (`https://…ts.net`) stehen und sind so auch unterwegs verbunden; die Fotos für den Fernseher gehen trotzdem über die **Heimnetz-Adresse des Servers**, zum Beispiel `http://192.168.178.230:8000`. Der Server ermittelt sie selbst (seine Adresse im privaten Heimnetz `192.168.…`, `10.…` oder `172.16.…`–`172.31.…`, bevorzugt die an der Standardroute, nie Tailscale oder Docker-Netze) und nimmt den Port, auf dem die App wirklich lauscht. Stimmt das nicht, trägst du sie selbst ein unter **Verwaltung → Fotos → Fernseher (Diashow) → Heimnetz-Adresse für den Fernseher** (leer = automatisch; Form `http://Adresse:Port`, ohne Pfad). **Adresse für den Fernseher prüfen** zeigt die Adresse, die benutzt wird, und fragt den Server unter dieser Adresse grob selbst an. Das beweist nur, dass der Server dort antwortet, nicht, dass der Fernseher ihn erreicht. Läuft der Server in **Docker**, sieht er nur die interne Adresse des Containers: dort die Adresse des Rechners eintragen. Die App nimmt automatisch ermittelte Adressen nur an, wenn sie privat sind (oder auf `.local` enden); eine selbst eingetragene darf auch ein anderer Name sein, nie aber `localhost`, Tailscale (`100.64.…`–`100.127.…`, `….ts.net`) oder eine `169.254.…`-Adresse.

**Geräteauswahl ohne Ergebnis.** Beendet Chrome die Auswahl von selbst (typisch bei einem Lautsprecher wie dem Google Home Mini) oder schließt du den Dialog, steht kurz „Kein Fernseher verbunden. Wähle ein Gerät mit Bildschirm.“; welcher der beiden Fälle es war, kann die App nicht unterscheiden.

**Cast-Protokoll.** Hilft bei Streaming-Problemen im Browser (z. B. „Verbinde mit dem Fernseher …“ bleibt stehen). Die Diashow führt Buch über jeden Schritt der Verbindung (Knopf getippt, Skript geladen, Geräteauswahl, Daten des gewählten Geräts, Zeitgrenzen, Abbrüche, Beenden): die letzten 40 Zeilen mit der Zeit seit dem Start in Millisekunden. Ein neuer Menüpunkt ist dafür nicht nötig:

* **Anzeigen:** den Cast-Knopf (Bildschirm mit Funkbögen) **lange drücken (mindestens knapp eine Sekunde)** oder am Computer **mit der rechten Maustaste** anklicken. Unten erscheint ein kleines Feld, das sich scrollen lässt; **Schließen** blendet es aus, **Kopieren** legt den Text in die Zwischenablage (nur wenn der Browser das erlaubt).
* **Wie schicke ich Volker oder Claude das Protokoll?** Das Streamen so lange versuchen, bis das Problem auftritt (und die Meldung oder die Anzeige „Verbinde …“ steht), dann das Protokoll öffnen und entweder einen **Screenshot** machen oder **Kopieren** tippen und den Text in die Nachricht einfügen. Wichtig sind die Kopfzeilen (Browser, ob die installierte App läuft) und die Zeilen „Sitzung da: …“ (Name, Fähigkeiten, Typ des Geräts) und „Zeitgrenze …“.
* **Datenschutz:** Das Protokoll steht nur im Speicher der geöffneten Seite. Es wird nirgends hingeschickt oder gespeichert und ist weg, sobald die Diashow geschlossen wird. Es enthält keine Foto-Adressen, Signaturen oder Schlüssel und keine Server-Adressen, nur die Art („Heimnetz-IP“ oder „fremd“); der Gerätename (z. B. „Wohnzimmer“) steht darin.
* In der Android-App steht im Protokoll nur, was die App der Seite meldet (Zustände, Fehlercodes), nicht die Einzelschritte im Cast-Dialog.

**Fehlersuche.**

* **Die Meldung „Der Fernseher erreicht den Server unter … nicht“ endet mit „(Code: …)“:** Der Code nennt die Ursache, die die App vom Fernseher bekommen hat (z. B. `S2100/E905/LOAD_FAILED/ERROR`: Status-Code, Fehlercode des Empfängers, Grund). Die App-Diagnose (Verwaltung → Handy & App bzw. Einstellungen der App) enthält dazu die Zeilen „Cast: Laden …“ (benutzte Adresse ohne Signatur) und „Cast: Laden fehlgeschlagen (…)“. Bitte beides weitergeben, wenn das Foto nicht erscheint.
* **Der Knopf fehlt:** nur in der Android-App und nur mit Google Play Services; im Browser gibt es ihn nicht. Die App muss aktuell sein.
* **Meldung „Streamen auf den Fernseher ist auf diesem Gerät nicht möglich“ (mit „Grund: …“):** Die Geräteauswahl konnte nicht geöffnet werden. Gib den Zusatz „Grund“ und die Zeilen „Cast: …“ aus der App-Diagnose weiter.
* **Die Liste der Geräte ist leer:** Handy und Chromecast müssen im selben WLAN sein (nicht im Gast-WLAN, das Geräte trennt); in der Google-Home-App prüfen, ob der Chromecast dort erscheint.
* **Meldung „Der Fernseher erreicht den Server unter … nicht. Prüfe in der Verwaltung die Heimnetz-Adresse.“:** Die genannte Adresse ist die, die der Fernseher benutzen soll. Falsch oder nicht erreichbar? In der Verwaltung (Fernseher (Diashow)) die richtige eintragen und **Adresse für den Fernseher prüfen**. Der Server muss dort auch von anderen Geräten im Heimnetz erreichbar sein (er darf nicht nur auf `127.0.0.1` lauschen, keine Firewall davor).
* **Meldung „Für den Fernseher konnte keine Heimnetz-Adresse des Servers ermittelt werden“:** Der Server hat keine private Adresse gefunden (z. B. in Docker). Trage sie in der Verwaltung ein.
* **Der Fernseher zeigt nichts (auch hier erscheint „Der Fernseher erreicht den Server unter … nicht“):** Der Chromecast erreicht den Server nicht. Gründe: die Heimnetz-Adresse ist falsch, der Server ist nur über VPN oder nur vom Handy aus erreichbar, eine Firewall oder das Router-Gerät-zu-Gerät-Verbot (Client-Isolation) sperrt den Chromecast, oder der Server nutzt **HTTPS mit eigenem Zertifikat**, dem der Chromecast nicht vertraut (dann die Heimnetz-Adresse mit `http://` verwenden oder ein anerkanntes Zertifikat einrichten). Test: Öffne am Handy (im WLAN, nicht über VPN) im Browser die Heimnetz-Adresse – kommt dort keine Anmeldeseite, kann sie auch der Fernseher nicht erreichen.
* **Nach vielen Stunden bleiben Bilder leer:** Die Adressen sind 6 Stunden gültig; ein neues Foto bekommt immer eine frische Adresse, Streamen neu starten hilft in jedem Fall.
* Betrachter-Zugänge (nur ansehen) können nicht auf den Fernseher streamen.

### 10.5 Erinnerungen

Der Baustein **Erinnerungen** (Übersicht und Statistik) zeigt Fotos aus deinem Archiv. Über **Seite anpassen → Erinnerungen → Einstellungen** (Zahnrad) legst du fest:

* **Welche Fotos:** zufällig, beste Fotos, „an diesem Tag in früheren Jahren“ oder neueste; optional nach Sportart und Zeitraum gefiltert; 3, 6, 9 oder 12 Stück.
* **Darstellung:** Raster, Streifen (seitlich wischen) oder Einzelbild-Show (blättert selbst).
* **Anzeige:** Titel, Bildunterschrift, „Neu mischen“, Link „Diashow starten“.

**Zufalls-Diashow.** Neben „Diashow starten“ steht im Baustein immer der Knopf **Zufalls-Diashow** (er öffnet in einem neuen Tab). Er zeigt zufällige Fotos aus allen Touren, **endlos und ohne Wiederholung**: erst wenn alle Fotos gezeigt wurden, wird neu gemischt. Hast du im Baustein eine **Sportart** oder einen **Zeitraum** gewählt, gelten sie auch hier. Unten steht der Tourname (als Link zur Tour) mit Datum. Bedienung: **Leertaste** Pause, **Pfeiltasten** zurück und weiter, **F** Vollbild; am Handy **Tippen** auf das linke oder rechte Drittel (zurück, weiter), in die Mitte (zeigt die Knöpfe), **Wischen**. Der Knopf verschwindet mit dem Haken „Link Diashow starten“ in den Einstellungen.

Der Baustein lässt sich mehrfach mit unterschiedlichen Einstellungen hinzufügen.

**Vor einem Jahr in dieser Gegend.** Dieser Baustein steht auf der **Übersicht** und auf der **Gebietsseite**. Er zeigt Touren früherer Jahre im selben Gebiet um dieselbe Jahreszeit (± 1 Monat): „Vor 1 Jahr“, „Vor 3 Jahren“ mit Datum und Strecke. Auf der Übersicht ist das Gebiet das deiner neuesten Tour (nicht älter als 60 Tage), auf der Gebietsseite das der Seite. **Neu mischen** erscheint, wenn es mehr Treffer als Zeilen gibt (3, 5 oder 8 Zeilen in den Einstellungen). Gibt es nichts zu zeigen, ist der Baustein unsichtbar.

**Der Baustein „Fotos“ auf der Reise-Seite:** Es gibt *einen* Foto-Baustein. Er zeigt die Fotos aus dem Zeitraum der Reise. Unter **Einstellungen → Welche Fotos** wählst du:

* **Alle** (Vorgabe): jedes Foto der Reise als Vorschaubild über die ganze Breite, zum Durchsehen und Anklicken (Lightbox). Eine Anzahl gibt es hier nicht.
* **Beste**, **Zufällig** oder **Neueste**: eine Auswahl von 3, 6, 9 oder 12 Fotos.

Die **Darstellung** (Raster, Streifen oder Einzelbild-Show), Bildgröße, Seitenverhältnis und Titel stellst du wie bei den Erinnerungen ein. **Diashow starten** zeigt die Fotos der Reise im Vollbild. **Diashow teilen** erzeugt einen Link ohne Konto (24 Stunden gültig, mit Tourname, ohne Karte, Orte, Notizen und Strecken; am Handy öffnet sich das Teilen-Fenster, sonst wird der Link kopiert). Der Link enthält immer die **besten bis zu 300 Fotos** der Reise, auch bei „Alle“ – hat die Reise mehr, steht das nach dem Teilen dabei. Er erscheint unter **Freigegebene Links** als Diashow „Diashow TT.MM.JJJJ – TT.MM.JJJJ“.

Der Baustein lässt sich mehrfach einfügen (z. B. oben „Beste“ als Show, weiter unten „Alle“) und wie die anderen Abschnitte einklappen, verschieben, in der Breite ändern und entfernen. Die Vorlage **Fotoreise** hat oben „Beste“ und unten „Alle“.

[↑ Inhaltsverzeichnis](#inhalt)

---

<a id="k11"></a>

## 11. Statistik, Bestwerte, Puls und Auswertung

**Zweck:** Zahlen und Diagramme über alle deine Touren. Menü **Statistik**, **drei Reiter**: **Zahlen**, **Leistung**, **Orte**.

| Reiter | Inhalt |
| --- | --- |
| **Zahlen** (`#/stats`) | alle Bausteine der Statistik |
| **Leistung** (`#/records`) | Bestwerte, „Leistung über die Jahre“ (Tempo, Aufstieg pro Stunde) und Puls (`#/records?sec=puls`; nur mit Pulsdaten) |
| **Orte** (`#/places`) | Häufigste Startorte, Gipfel & Pässe, Neuland (Je Jahr, Größte Entdeckungen), in dieser Reihenfolge; oben rechts der Knopf **Ausrüstung** (eigene Seite) |

Die Wanderführer stehen bei den **Touren** ([Abschnitt 4.7](#k4)).

Ältere Adressen und Lesezeichen (`#/pulse`, `#/stats?tab=bestwerte` u. a.) führen auf den passenden Reiter, wenn nötig mit Sprung zum Abschnitt (`?sec=…`).

### 11.1 Zahlen

Oben steht der **globale Filter**, der für alle Bausteine der Seite gilt:

* **Gesamte Zeit** oder ein einzelnes Jahr (2026, 2025 …),
* Zeitraum: **Laufendes Jahr**, **Letzte 12 Monate**, **Letzte 90 Tage**, **Vorjahr**, **Von–bis …**,
* Sportart: **Alle Sportarten**, **Wandern**, **Radtour** …

Daneben **Jahresrückblick 2026** ([Kapitel 12](#k12)). Die Bausteine:

* **Kennzahlen** (Touren, Strecke, Aufstieg, Unterwegs, pro Tour im Schnitt),
* **Ziele** – ein Ziel anlegen: **Ziel hinzufügen**, Zeitraum (Ziel für das Jahr oder für jede Woche), Messgröße (Strecke, Aufstieg, Touren, Dauer), Sportart, **Zielwert**, **Speichern**. Nur hier werden Ziele gepflegt; der Baustein „Ziele“ zeigt sie auf anderen Seiten. Die App zeigt Fortschritt, Prognose zum Jahresende und ob du im Soll liegst,
* **Kilometer pro Jahr** (ein Klick auf einen Balken öffnet das Jahr) und **Kilometer im Jahresverlauf** (mit Vorjahreslinie),
* **Sportarten**, **Bestwerte** (Baustein, Anzahl einstellbar), **Touren im Jahr** (Kalender-Heatmap),
* **Dein typisches Tempo** (bergauf, eben, bergab; mit **Schätzen** für eine Tour, die du planst),
* **Erinnerungen**.

![Statistik, Zahlen](handbuch/bilder/23-statistik.png)

*Abbildung 38: Statistik → Zahlen. Der globale Filter (rot) wirkt auf alle Bausteine.*

### 11.2 Orte

Der Reiter **Orte** zeigt, wo du unterwegs warst, vom Wichtigsten zum Speziellen: **Häufigste Startorte** (braucht „Regionen bestimmen“ in der Verwaltung), **Gipfel & Pässe** („Gipfel bestimmen“), **Neuland** (Anteil der Strecke, der auf keiner früheren Tour lag; „Je Jahr“ und „Größte Entdeckungen“), Oben rechts führt **Ausrüstung** zur eigenen Seite (Rad, Schuhe, Ski … mit Kilometerstand und Wechsel-Hinweis; am Handy auch unter **Mehr**). Das **Wetter** (Temperatur, „Extreme & Regen“; „Wetter für alle Touren holen“) steht unter dem Reiter **Leistung**. Einige Abschnitte sind leer, bis du die genannten Auswertungen gestartet hast – sie brauchen Internet (Ortsnamen, Gipfel, Wetter).

![Statistik, Orte](handbuch/bilder/24-statistik-auswertung.png)

*Abbildung 39: Orte. In dieser Demo sind Regionen und Wetter bestimmt; für die Gipfel steht noch der Knopf „Gipfel bestimmen“ bereit.*

### 11.3 Leistung

Der Reiter **Leistung** beginnt mit den **Bestwerten**: Vergleiche („um die Erde“, „Mount Everest bergauf“), **Bestwerte gesamt** (längste Strecke, größter Aufstieg, längste Dauer), **Höchste Punkte**, **Nach Wochentag** und **Je Sportart**; oben wählst du die Sportart. Darunter steht **Leistung über die Jahre** (**Ø Tempo**, Aufstieg pro Stunde; nur Jahre mit mindestens 2 Touren der Sportart).

![Statistik, Bestwerte](handbuch/bilder/25-statistik-rekorde.png)

*Abbildung 40: Leistung, Abschnitt Bestwerte.*

### 11.4 Puls

Wenn deine Touren Pulsdaten haben, steht am Ende des Reiters **Leistung** der Abschnitt **Puls** (`#/pulse` führt dorthin): **Zeit in den Pulszonen** je Jahr (Jahr wählen), **Durchschnittspuls je Tour** (ein Punkt je Tour, Antippen öffnet sie) und **Die anstrengendsten Touren** (Anteil der Zeit in Zone 4 und 5). Der Maximalpuls für die Zonen steht in der Verwaltung ([Abschnitt 15.1](#k15)).

![Statistik, Puls](handbuch/bilder/26-statistik-puls.png)

*Abbildung 41: Puls mit Pulszonen und den anstrengendsten Touren.*

### 11.5 Statistik anpassen

Die Seite **Zahlen** besteht aus Bausteinen wie die anderen Seiten: **Seite anpassen** und **Ansichten** ([Kapitel 13](#k13)). Neuere Bausteine wie „Jahreszeiten und Wetter“, die Wochenansicht von „Belastung und Erholung“ und „Ausrüstung“ stehen in [Abschnitt 13.12](#k13).

**Die Statistik hat oben eine Zeile mit zwei Auswahlfeldern:** **Zeitraum** (Gesamte Zeit, die Jahre – das laufende als „Laufendes Jahr“, das vorige als „Vorjahr“ –, Letzte 12 Monate, Letzte 90 Tage, **Von–bis …**) und **Sportart** (Alle Sportarten, Statistik-Gruppen, einzelne Sportarten). Die erste Kennzahl steht am Handy ohne Rollen im Bild. Adressen mit `?y=`, `?z=`, `von`, `bis` und `?s=` gelten; der **Jahresrückblick** bleibt rechts neben der Überschrift.

**Ordner im Wanderführer ein- und ausklappen:** Ein Tipp auf den Ordnerkopf klappt den Ordner zu oder auf (Pfeil „›“ = zu, „⌄“ = auf; mit der Tastatur Enter oder Leertaste). Der Zustand wird in diesem Browser gemerkt, auch bei „Ohne Ordner“. Bei Suche oder Filter sind Ordner mit Treffern offen, bei der Suche zeigt der Kopf die Trefferzahl.

**Mehrere Sportarten gleichzeitig:** Ein Tipp auf eine Sportart wählt weiterhin genau diese eine. Für mehrere steht am Ende der Liste **Mehrere Sportarten …**; es öffnet ein Blatt mit Häkchen („Alle Sportarten“, deine Statistik-Gruppen, die Sportarten nach Kategorie; am Handy und am Computer dasselbe Blatt). **Anzeigen** übernimmt die Auswahl (Feld „Wandern und Radtour“, ab drei „3 Sportarten“, Adresse `?s=hike,touringbicycle`), **Abbrechen** oder **Esc** ändern nichts. Steht schon eine Mehrfachauswahl im Feld, öffnet ein Tipp darauf dasselbe Blatt zum Ändern. Ohne Häkchen (nur „Alle Sportarten“) gilt keine Einschränkung.

### 11.6 Sportarten und Statistik-Gruppen

**Sportarten:** Meine Touren kennt 29 Sportarten in fünf Kategorien – **Zu Fuß** (Wandern, Spazieren / Gehen, Bergsteigen, Klettern / Klettersteig, Nordic Walking, Laufen, Trailrunning), **Rad** (Radtour, Rennrad, Mountainbike, Gravelbike, E-Bike, E-Mountainbike, Bikepacking), **Winter** (Ski alpin, Skitour, Langlauf, Snowboard, Schneeschuhwandern), **Wasser** (Kajak / Kanu, Rudern, Drachenboot, Rafting, Bootfahren) und **Outdoor und Sonstige** (Skateboard, Inlineskaten / Rollschuh, Reiten, Gleitschirm, Sonstiges). Jede hat ein Symbol und eine Kartenfarbe und ist überall wählbar, wo eine Sportart gewählt wird. Die ganze Liste zeigt **Verwaltung → Sportarten → Sportarten-Katalog**.

**Frühere Sportarten:** Touren mit einer Sportart, die es nicht mehr gibt, bleiben unverändert. Sie werden wie ihr Rückfall angezeigt, gefiltert und gezählt – Gassigehen wie Spazieren / Gehen, Orientierungslauf wie Laufen, Radpendeln wie Radtour, Cyclocross wie Rennrad, Paddleboarding/SUP wie Kajak / Kanu, alle übrigen (z. B. Golf, Segeln, Eislaufen) wie Sonstiges. Das gilt auch für Ziele. Umstellen kannst du eine solche Tour mit **Bearbeiten → Sportart ändern**.

**Jede Sportart zählt einzeln.** Die Statistik fasst nichts von sich aus zusammen – auch nicht Wandern und Bergsteigen oder die Radarten. Wer Sportarten gemeinsam sehen will, legt eine **Statistik-Gruppe** an: **Verwaltung → Sportarten → Statistik-Gruppen**.

* Jede Gruppe hat einen **Namen** (1–30 Zeichen; der Gruppenname darf nicht wie eine Sportart heißen – etwa „Wandern“ oder „Hiking“, ohne Rücksicht auf Groß-/Kleinschreibung und Leerzeichen. Eine ältere Gruppe mit solchem Namen zählt weiter, zeigt aber „Name wie eine Sportart – bitte umbenennen“ und lässt sich erst mit einem anderen Namen speichern) und mindestens **zwei Sportarten** (nach Kategorien zum Ankreuzen). Eine Sportart kann nur in einer Gruppe sein; ist sie schon in einer anderen, ist sie ausgegraut und zeigt „in „…““. Höchstens acht Gruppen. **Gruppe hinzufügen**, **Löschen**, **Speichern** (Rückmeldung „Statistik-Gruppen gespeichert – gelten ab sofort in der Statistik“).
* **Vorschläge** mit einem Klick: „Wandern und Bergsteigen“ (Wandern, Bergsteigen, Schneeschuhwandern), „Rad (alle)“, „Ski (alle)“ (Ski alpin, Skitour, Langlauf). Sie werden nie automatisch angelegt; gespeichert wird erst mit „Gruppen speichern“.
* **Wirkung:** Im Sportartfilter der Statistik und der Bausteine steht jede Gruppe als eigener Eintrag „Name = Sportart + Sportart“ (z. B. „Bergwandern = Wandern + Bergsteigen“; bei mehr als drei Sportarten „… + …“, die vollständige Liste zeigt der Tooltip); die einzelnen Sportarten bleiben wählbar. So beschriftet erscheint die Gruppe auch bei Zielen, in den Aufteilungen und im Jahresrückblick. Die Aufteilungen nach Sportart – Baustein „Sportarten“, Sportarten-Verteilung, Bestwerte „Je Sportart“, Jahresrückblick (auch als Link) – zeigen die Gruppe als eine Zeile. Bei **Ziele → Ziel hinzufügen** sind die Gruppen wählbar.
* **Was bleibt:** Die Touren, ihre Sportart, der Abgleich mit Komoot und Zepp, Export, Tourenliste und Einzelansichten bleiben unverändert. Ältere Ziele wie „Alle Rad-Sportarten“ zählen weiter. Wird eine Gruppe gelöscht, zeigen gespeicherte Filter wieder alle Sportarten; ein Ziel für die Gruppe zählt alle Sportarten („(Statistik-Gruppe gelöscht)“). Statistik-Gruppen und Favoriten-Sportarten gehören zur Sicherung. Frühere Sportarten fallen aus Statistik-Gruppen und Favoriten-Sportarten beim Laden still heraus.

[↑ Inhaltsverzeichnis](#inhalt)

---

<a id="k12"></a>

## 12. Der Jahresrückblick

**Zweck:** Dein Tourenjahr als Seite zum Anschauen, Drucken und Teilen.

**Öffnen:** Statistik → Knopf **Jahresrückblick 2026** (Jahr passt sich an). Die Seite zeigt:

* das Jahr groß, darunter Touren, Strecke, Aufstieg, Dauer, aktive Tage und den Vergleich zum Vorjahr,
* **Kilometer pro Monat** (stärkster Monat hervorgehoben) und **Sportarten**,
* **Die fünf stärksten Touren**,
* **Fotos des Jahres** mit Knopf **Diashow**.

Oben: **‹ Übersicht**, „Fotos im PDF“ (mit Anzahl), **Als PDF exportieren**, **Drucken**, **Senden**, **Als Link teilen**.

![Jahresrückblick](handbuch/bilder/27-jahresrueckblick.png)

*Abbildung 42: Der Jahresrückblick 2026.*

### Als Link teilen

1. **Als Link teilen** anklicken.
2. **Jahr** und **Sportart** (alle oder nur eine, z. B. Wandern) wählen.
3. Unter **Was wird gezeigt?** auswählen: **Kennzahlen**, **Bestwerte**, **Heatmap** (Kalender, kein Kartenbild), **Beste Fotos**. Die Zeile „Dieser Link zeigt: …“ fasst es zusammen.
4. **Link gültig** wählen (z. B. 30 Tage).
5. **Link erstellen.** Der Link lässt sich ohne Konto öffnen und sauber als PDF speichern oder drucken („Drucken / Als PDF speichern“ auf der Seite).

![Dialog „Jahresrückblick teilen“](handbuch/bilder/28-rueckblick-teilen.png)

*Abbildung 43: „Jahresrückblick teilen“. Was du nicht wählst, schickt der Server gar nicht erst mit.*

**Was nie geteilt wird:** Strecken und Koordinaten (auch keine Start- oder Heimatorte, keine Ortsnamen), Notizen, Wegpunkte, Puls, Wetter, Uhr-Rohdaten, Gerät und Ausrüstung. Bestwerte nennen nur Tourname und Datum – darauf weist der Dialog hin.

[↑ Inhaltsverzeichnis](#inhalt)

---

<a id="k13"></a>

## 13. Seiten anpassen: Bausteine, Ansichten, Vorlagen, eigene Kennzahlen

**Zweck:** Tourseite, Übersicht, Statistik, Reise-Seite, Reisen-Übersicht, Fotos-Seite und Karte bestehen aus **Bausteinen**. Du bestimmst, welche es gibt, wo sie stehen und wie breit sie sind. Ohne Anpassung sieht alles aus wie gewohnt. Die Einstellung wird je Benutzer gespeichert; Betrachter sehen den Standard.

### 13.1 Den Bearbeitungsmodus einschalten

1. **Seite anpassen** wählen. „Seite anpassen“ und „Ansichten“ stehen nicht als Knöpfe über dem Inhalt: Am Computer öffnet das Symbol mit den Schiebereglern rechts in der Kopfzeile (neben dem Zahnrad, Tooltip „Seite anpassen“) ein kleines Menü mit beiden Einträgen; am Handy stehen sie unter **Mehr** im Abschnitt **Diese Seite**. Das Symbol bzw. der Abschnitt erscheint nur auf Seiten, die sich anpassen lassen. Esc schließt das Menü.
2. Jeder Baustein bekommt einen gestrichelten Rahmen und eine Kopfzeile mit Steuerelementen. Unten erscheint eine Leiste mit **Rückgängig** und **Wiederholen**, dem Umschalter **Computer | Handy** sowie **Ansichten**, **Baustein hinzufügen**, **Standard wiederherstellen**, **Als neue Ansicht speichern …**, **Verwerfen** und **Fertig**.
3. **Fertig** übernimmt alles. **Verwerfen** lässt alles wie vorher.

In der Kopfzeile jedes Bausteins:

* der **Griff** (⋮⋮) zum Ziehen – auch mit Tastatur: Pfeiltasten verschieben, Home und End springen an den Anfang bzw. das Ende,
* vier **Breiten**: ganze Breite, zwei Drittel, halbe Breite, ein Drittel (auf breiten Bildschirmen stehen kleine Bausteine nebeneinander),
* **↑ ↓** zum Verschieben, **Entfernen** (mit Rückfrage „Baustein entfernen?“; für alle Bausteine auf allen Seiten gleich – nur Pflicht-Bausteine wie der Kopf der Reise-Seite haben ihn nicht, sie stehen mit „bleibt immer sichtbar“ da; einen mitgelieferten Baustein holst du über **Baustein hinzufügen → Wieder hinzufügen** zurück, siehe 13.2),
* **Einstellungen** (Zahnrad), falls der Baustein einstellbar ist,
* **Standardmäßig offen:** ob der Baustein beim Öffnen der Seite aufgeklappt ist,
* **Duplizieren** (bei Bausteinen, die mehrfach vorkommen dürfen) und **In Bausteingruppe …** (bei schmalen Bausteinen im Menü „⋯“).

![Bearbeitungsmodus der Statistikseite](handbuch/bilder/32-seite-anpassen.png)

*Abbildung 44: Statistik im Bearbeitungsmodus. Die untere Leiste (rot) enthält Rückgängig und Wiederholen, den Umschalter „Computer | Handy“ und die Hauptfunktionen.*

**Schalter über der Leiste (nur Übersicht):** Zwei Schalter schweben über der Leiste: **Schnell-Knopf zum Touren holen in der Kopfzeile** und **Zeitraum der Seite anzeigen** (blendet die Leiste „Zeitraum der Seite“ ein oder aus). Hinter **Was ist das?** steht eine kurze Erklärung ([Zeitraum der Seite](#k5)): ein gemeinsamer Zeitraum für alle Bausteine mit Zeitbezug; Bausteine, die „Zeitraum der Seite verwenden“ abgeschaltet haben, behalten ihren eigenen; Bausteine ohne Zeitbezug (zum Beispiel „Frühere Touren“ mit der Quelle „An diesem Datum“, Erinnerungen) sind nicht betroffen; die Adresse mit `?z=…` ist teilbar, „Ansicht speichern“ legt die Wahl in der Ansicht ab. Der Schalter gehört zur Ansicht (er steht im Layout, auch in Export, Layoutcode und Vorlagen) und ist Teil von Rückgängig und Wiederholen.

### 13.2 Bausteine hinzufügen

1. **Baustein hinzufügen** anklicken.
2. Im Katalog nach Kategorie filtern – **Alle**, **Statistik**, **Zahlen**, **Grafiken**, **Rückblick**, **Planung**, **Touren holen**, **Hinweise**, **Spaß**, **Eigenes** (hier stehen **Eigene Kennzahl** und **Notiz**) (je nach Seite gibt es unterschiedliche, etwa Reisen, Fotos und Karte nur auf der jeweiligen Seite) – oder mit **Bausteine suchen …** nach einem Wort.
3. **Entfernte Bausteine** der Seite stehen ganz oben im Katalog in der Gruppe **Entfernte Bausteine** (und bei Bausteinen mit eigener Karte dort mit dem Knopf **Wieder hinzufügen** statt „Steht schon auf der Seite“). **Wieder hinzufügen** stellt den Baustein an seiner früheren Stelle mit seinen früheren Einstellungen wieder her; er wird nicht doppelt angelegt. „Steht schon auf der Seite“ erscheint nur noch, wenn der Baustein sichtbar ist. Das gilt für mitgelieferte Bausteine; ein selbst hinzugefügter Baustein ist nach dem Entfernen weg und kommt über **Hinzufügen** neu.
4. Bei **Hinzufügen** bekommst du den Baustein ans Seitenende; verschiebe ihn dann an die richtige Stelle. Jeder Baustein hat im Katalog eine kleine, nicht bedienbare **Vorschau mit deinen echten Zahlen**. Sie wird erst geladen, wenn die Karte sichtbar wird; solange steht dort ein Ladezustand. Hast du noch keine passenden Daten, zeigt die Vorschau Beispielwerte und kennzeichnet sie als „Beispielwerte“.

**Bausteine mit Auswahl:** Was dasselbe zeigt, ist **ein** Baustein mit einer Auswahl (im Bearbeitungsmodus: Zahnrad des Bausteins):

| Baustein im Katalog | Einstellung |
|---|---|
| **Steigung und Tempo** | **Ansicht:** „Tempo bergauf, eben, bergab“, „Steigungs-Verteilung“, „Höhenprofil nach Steigung“ |
| **Rang** | **Rang:** „Im Jahr“ oder „Auf dieser Strecke“ |
| **Frühere Touren** | **Zeigt:** „In dieser Gegend, um diese Jahreszeit“, „An diesem Datum in früheren Jahren“, „Eine zufällige ältere Tour“ |

Auch Namen sind angeglichen: **Letzte Touren**, **Sportarten** (Übersicht und Statistik gleich), **Kennzahlen** (ohne Zusatz auf Reise, Reisen, Fotos, Karte und Gebiete; der Katalog zeigt nur die der jeweiligen Seite) und **Rang**; die Katalog-Kategorien heißen **Spaß** und **Eigenes** (dort steht auch **Notiz**). **Nicht zusammengelegt** sind die Hinweis-Bausteine, die Foto-**Erinnerungen** und die festen Abschnitte „An diesem Tag“ und „Tempo nach Steigung“ der Statistik. **Ältere Ansichten, Sicherungen, Layoutcodes und Links bleiben gültig:** Die App übersetzt ältere Bausteinkennungen beim Laden, Speichern und Importieren in die heutigen; Titel, Breite und Gruppen bleiben, die ältere Darstellung wird zur Auswahl des Bausteins. Eigene Kennzahlen und der Baustein **Letzter Skitag** ([Kapitel 5](#k5)) sind davon nicht betroffen.

Bausteine gelten nicht nur für eine Seite: „Dein Jahr" kannst du z. B. auch auf der Tourseite einsetzen, und mehrere Exemplare mit verschiedenen Filtern (Sportart, Zeitraum, Kennzahlen, Titel) sind möglich.

![Katalog „Baustein hinzufügen“](handbuch/bilder/33-baustein-hinzufuegen.png)

*Abbildung 45: Der Katalog (hier für die Statistik): Kategorien, Suche und Vorschau.*

![Katalog Baustein hinzufügen, Kategorie Grafiken](handbuch/bilder/33b-galerie-grafiken.png)

*Abbildung 46: Der Katalog der Übersicht in der Kategorie „Grafiken“ mit Vorschau aus deinen Daten (Beispielwerte, wo noch Daten fehlen).*

### 13.3 Eigene Kennzahlen

Mit einer eigenen Kennzahl rechnest du selbst aus, was du wissen willst – ohne Programmieren.

1. **Seite anpassen → Baustein hinzufügen → Eigenes → Erstellen** (Übersicht und Statistik).
2. Optional: **Mit einer Vorlage starten**, z. B. „Aufstieg je km“, „Touren pro Monat“, „Längste Wanderung“, „Ziel: 1000 km im Jahr“, „Ø Tempo“, „Größter Aufstieg“.
3. **Name und Symbol** vergeben (aus einer kleinen Auswahl, optional; die Symbole erscheinen als Liniensymbole).
4. **Was wird gerechnet?** – **Messgröße** (Anzahl Touren, Strecke, Aufstieg, Abstieg, Dauer, Gehzeit, Durchschnittspuls, Höchstpuls, Geschwindigkeit, Steigung, Aufstieg je Kilometer) und **Rechenart** (Summe, Durchschnitt, Maximum, Minimum, Anzahl, Bestwert mit Tourname, Durchschnitt pro Monat). Optional **Formel: durch eine zweite Kennzahl teilen**, z. B. Aufstieg geteilt durch Strecke.
5. **Filter:** Sportart, Zeitraum (Laufendes Jahr, Letzte 12 Monate, Letzte 90 Tage, Gesamte Zeit, Bestimmtes Jahr, Eigener Bereich), Schlagwort, Mindeststrecke.
6. **Anzeige** – vier einklappbare Gruppen:
   * **Ziel:** ein Zielwert (z. B. 1000 km im Jahr) erzeugt einen Fortschrittsbalken mit Prozent und dem Rest bis zum Ziel. Mit **„Im Soll?“** vergleicht der Baustein deinen Stand mit einem gleichmäßigen Soll (Tag des Jahres bzw. Anteil deines Bereichs) und sagt in Worten **Vor dem Plan**, **Im Plan** oder **Hinter dem Plan**; eine dünne Marke im Balken zeigt das Soll. Es gibt keine Warnfarbe, jede Aussage steht als Text. Das Soll gibt es für Summe und Anzahl ohne Formel bei laufendem Jahr, bestimmtem Jahr und eigenem Bereich.
   * **Vergleich:** zeigt einen Pfeil (**↑ ↓ →**) mit Prozent und Differenz, zum Beispiel „↑ +23,1 % (+15 km)“. Du wählst, womit verglichen wird: **Zeitraum davor**, **Vorjahr** (gleicher Zeitraum bis zum selben Tag) oder **Vormonat** (einen Monat früher). Der Pfeil bewertet nichts: Ob mehr gut ist, hängt von der Kennzahl ab. Für „Gesamte Zeit“ gibt es keinen Vergleich.
   * **Verlauf:** eine kleine Grafik der Wochen- (bis 98 Tage), Monats- oder Jahreswerte als **Linie (Sparkline)**, als **Säulen** oder **Aus**.
   * **Antippen:** Tippst du auf den Baustein oder auf „Touren anzeigen ›“, öffnet sich die Tourenliste mit den Filtern der Kennzahl (Sportart, Zeitraum, Schlagwort, Mindeststrecke); bei einem Bestwert öffnet sich die Tour mit dem Bestwert. Oben in der Liste steht, was gefiltert ist, mit „Filter aufheben“. Lässt sich etwas nicht genau abbilden (z. B. nur Touren mit Pulsdaten), steht ein Hinweis dabei.
7. Die **Vorschau** oben zeigt Wert, Trend, Verlauf und Ziel sofort. **Hinzufügen** übernimmt die Kennzahl als Baustein.

Es zählen nur Touren, die die jeweilige Angabe haben (z. B. Puls); fehlende Angaben werden nie als 0 gerechnet.

![Eigene Kennzahl erstellen, Vorlagenliste](handbuch/bilder/34-eigene-kennzahl.png)

*Abbildung 47: „Eigene Kennzahl erstellen“ mit den Startvorlagen.*

![Eigene Kennzahl aus der Vorlage „Aufstieg je km“](handbuch/bilder/35-eigene-kennzahl-vorlage.png)

*Abbildung 48: Die Vorlage „Aufstieg je km“: Vorschau (Wert und Vergleich zum Vorjahr), Name, Messgröße, Formel.*

![Eigene Kennzahl, untere Hälfte des Dialogs](handbuch/bilder/35b-eigene-kennzahl-unten.png)

*Abbildung 49: Der untere Teil des Dialogs: Anzeige mit Ziel („Im Soll?“), Vergleich, Verlauf und Antippen, darunter „Hinzufügen“.*

![Dialog Eigene Kennzahl bearbeiten mit Vorschau](handbuch/bilder/35c-eigene-kennzahl-bearbeiten.png)

*Abbildung 50: Eine bestehende Kennzahl bearbeiten („Jahresziel“): Die Vorschau oben zeigt Wert, Trendpfeil, Sparkline, Zielbalken und „Im Soll?“ sofort.*

![Bereich Anzeige mit den Gruppen Ziel, Vergleich, Verlauf und Antippen](handbuch/bilder/35d-eigene-kennzahl-anzeige.png)

*Abbildung 51: Der Bereich „Anzeige“ mit den vier Gruppen Ziel (mit „Im Soll?“), Vergleich, Verlauf und Antippen.*

![Übersicht mit drei eigenen Kennzahlen: Jahresziel, Wanderkilometer, Längste Wanderung](handbuch/bilder/34b-eigene-kennzahl-karten.png)

*Abbildung 52: So sehen eigene Kennzahlen auf der Übersicht aus: Jahresziel mit Trend, Sparkline, Fortschrittsbalken und „Hinter dem Plan“, Wanderkilometer mit Säulen und die Bestwert-Kennzahl „Längste Wanderung“.*

### 13.4 Ansichten

Eine **Ansicht** ist eine gespeicherte Anordnung der Seite, z. B. „Wandern“, „Rad“ oder „Kompakt“. Es gibt immer die **Standardansicht**.

* **Ansichten** (im Menü des Symbols „Seite anpassen“ in der Kopfzeile, am Handy unter **Mehr → Diese Seite**, oder in der Leiste des Bearbeitungsmodus) öffnet die Liste. Hast du mehrere Ansichten, steht am Computer zusätzlich die Auswahl **Ansicht** über dem Inhalt. Die gerade **angezeigte** Ansicht ist markiert.
* Je Ansicht: **Umbenennen**, **Duplizieren**, **Exportieren**, **Teilen …** (Layoutcode und Link, siehe 13.11). Ältere Ansichten (auch Sicherungen, Layoutcodes und Dateien) bleiben gültig; ihre Bausteine werden beim Öffnen in die heutigen übersetzt (13.2).
* Neu: **Neue Ansicht**, **Aus Vorlage …**, **Importieren …**.
* Im Bearbeitungsmodus speichert **Als neue Ansicht speichern …** den aktuellen Stand unter einem Namen.
* **Als Standard festlegen** macht eine Ansicht zur Standardansicht; sie erscheint, wenn nichts anderes gewählt ist, und ist das Ziel von **Auf meine Standardansicht** (13.7).
* Ganz unten: **Alle Seiten auf Werkseinstellung zurücksetzen …** (13.7).

![Dialog „Ansichten“](handbuch/bilder/56-ansichten.png)

*Abbildung 53: Der Dialog „Ansichten“ der Statistik.*

### 13.5 Vorlagen

**Aus Vorlage …** zeigt fertige Anordnungen, die du als **neue Ansicht übernehmen** kannst – deine bisherigen Ansichten bleiben unberührt. Für die Statistik sind das z. B. **Jahresrückblick**, **Training** (Belastung, typisches Tempo, Streckenlängen) und **Kompakt**. Für die Übersicht gibt es u. a. eine Vorlage mit Hinweisen; für Reisen fünf eigene Vorlagen.

![Dialog „Vorlage wählen“](handbuch/bilder/36-vorlagen.png)

*Abbildung 54: „Vorlage wählen“ für die Statistik.*

### 13.6 Export und Import des Layouts

* **Exportieren** speichert eine Ansicht als Datei – zum Sichern oder für ein anderes Gerät oder Konto.
* **Importieren …** liest eine solche Datei wieder ein (oder einen Layoutcode, siehe 13.11). Ungültige Dateien werden mit einer Fehlermeldung abgelehnt.

### 13.7 Standard wiederherstellen und Werkseinstellung

**Standard wiederherstellen** (untere Leiste im Bearbeitungsmodus) setzt die **angezeigte Ansicht** dieser Seite zurück: Reihenfolge, Breiten, entfernte und hinzugefügte Bausteine. Andere Ansichten bleiben bestehen. Mit **Rückgängig** (13.8) holst du den Stand zurück, wenn es zu schnell ging.

* Gibt es **nur eine Ansicht** (oder ist die mitgelieferte „Standard“ deine Standardansicht), fragt die App nach und stellt die mitgelieferte Anordnung her.
* Gibt es **mehrere Ansichten** und hast du eine **eigene Ansicht als Standard festgelegt** (13.4), bietet der Dialog zwei Knöpfe an: **Auf meine Standardansicht** (die angezeigte Ansicht übernimmt die Anordnung deiner Standardansicht) und **Auf die Werkseinstellung** (die mitgelieferte Anordnung), dazu **Abbrechen**. Zeigst du gerade selbst die Standardansicht an, gibt es nur die Werkseinstellung, weil „Auf meine Standardansicht“ nichts ändern würde.

**Alle Seiten auf Werkseinstellung zurücksetzen.** Du findest es an zwei Stellen mit demselben Dialog: im Dialog **Ansichten** jeder Seite (unten, Abschnitt **Alle Seiten**) und unter **Verwaltung → Allgemein → Seitenanordnung**. Die Rückfrage nennt, was betroffen ist: die Anordnung **aller** Seiten (Übersicht, Tourseite, Statistik, Reise- und Mehrtagestour-Seite, Reisen, Gebiete, Fotos, Karte) mit Layouts, Reihenfolge, Breiten, entfernten und hinzugefügten Bausteinen (auch eigene Kennzahlen und Notizen, die ja als Bausteine in den Ansichten stehen) und den Ansichten.

* **Auch meine eigenen Ansichten löschen** ist **aus** (Standard): Deine eigenen Ansichten bleiben mit ihrem Inhalt und ihren Sportart-Zuordnungen bestehen. Zurückgesetzt wird nur die mitgelieferte Ansicht „Standard“ jeder Seite (fehlt sie, wird sie wieder angelegt), und sie ist danach wieder die Standardansicht.
* **An:** Auch alle eigenen Ansichten und ihre Zuordnungen zu Sportarten werden gelöscht. Das lässt sich nicht rückgängig machen; sichere Ansichten vorher mit **Exportieren** (13.6).
* **Unberührt** bleiben Touren, Ziele, Einstellungen und alle anderen Daten.

Die Wirkung ist sofort sichtbar; das Ergebnis steht im Dialog bzw. im Bereich der Verwaltung und wird vorgelesen („Alle Seiten auf Werkseinstellung zurückgesetzt. 2 eigene Ansichten bleiben bestehen.“). Auf dem Server und im Zwischenspeicher dieses Browsers (Anordnung, gemerkte Ansicht, gemerktes Auf- und Zuklappen) wird alles zurückgesetzt; auf anderen Geräten gilt es, sobald sie die Seite wieder laden. Betrachter-Zugänge haben das nicht.

### 13.8 Bausteine duplizieren, Rückgängig und Wiederholen

**Duplizieren:** In der Kopfzeile eines Bausteins (bei schmalen Bausteinen im Menü „⋯“) legt **Duplizieren** eine Kopie mit denselben Einstellungen direkt dahinter an. Sie heißt „… (Kopie)“, bekommt den Fokus und steht in derselben Gruppe wie das Original. Das gibt es nur bei Bausteinen, die mehrfach vorkommen dürfen (im Katalog erkennst du sie daran, dass „Noch einmal hinzufügen“ möglich ist) und nicht für feste Bausteine der Seite. Je Seite sind höchstens 40 Bausteine möglich; ist das Limit erreicht, sagt dir ein Hinweis, warum nichts passiert.

**Rückgängig und Wiederholen:** Die Knöpfe **Rückgängig** und **Wiederholen** in der Leiste (auf dem Handy mit Text, Pfeilsymbol) nehmen die letzten Änderungen zurück bzw. stellen sie wieder her: verschieben, Breite, entfernen, wieder hinzufügen, hinzufügen, duplizieren, Einstellungen, Gruppen, Handy-Anordnung und „Standard wiederherstellen“. Mit der Tastatur: **Strg+Z** (Mac: **Cmd+Z**) und **Strg+Umschalt+Z** (auch Strg+Y). Die Kürzel gelten nur im Bearbeitungsmodus und nicht in Eingabefeldern oder Dialogen. Es werden die letzten 50 Schritte gemerkt; **Fertig**, **Verwerfen**, das Verlassen der Seite und der Wechsel der Ansicht beginnen einen neuen Verlauf. Vorlesehilfen hören jeden Schritt („Rückgängig: …“). Ein ausgegrauter Knopf bedeutet: nichts mehr da.

### 13.9 Gruppen

Eine **Gruppe** bündelt mehrere Bausteine unter einer einklappbaren Überschrift mit eigenem Titel, z. B. „Rückblick“ oder „Training“.

1. Im Bearbeitungsmodus im Menü eines Bausteins **In Bausteingruppe …** wählen, dann **In eine neue Gruppe** oder eine bestehende Gruppe. Oder den Baustein am Griff **über eine Gruppe ziehen** (die Gruppe zeigt, dass er hineinkommt); aus der Gruppe heraus ziehst du ihn auf dieselbe Weise.
2. In der Kopfzeile der Gruppe: **Umbenennen** (Titel bis 60 Zeichen; ohne Titel heißt sie „Gruppe 1“ usw.), **Standardmäßig offen**, **↑ ↓** (die Gruppe wandert als ein Block) und **Gruppe lösen** (die Bausteine bleiben auf der Seite).
3. **Aus Gruppe lösen** im Menü eines Bausteins nimmt ihn heraus. Mit den Pfeiltasten am Griff verlässt ein Baustein am Rand die Gruppe.

Außerhalb des Bearbeitungsmodus klappst du eine Gruppe mit einem Klick auf ihre Überschrift auf oder zu; der Zustand wird je Benutzer gemerkt, „Standardmäßig offen“ legt fest, wie die Gruppe beim ersten Öffnen aussieht. Im Bearbeitungsmodus sind alle Gruppen offen. Grenzen: höchstens 10 Gruppen je Seite und 30 Bausteine je Gruppe, keine Gruppen in Gruppen, und der Einstieg in die Auswertung sowie die Köpfe der Reise- und Fotos-Seite lassen sich nicht gruppieren. Die Karte hat keine Gruppen. Gruppen gehören zur Ansicht und werden mit Ansichten, Vorlagen (z. B. „Mit Gruppe“), Export und Import weitergegeben.

![Statistik im Bearbeitungsmodus mit einer Gruppe „Jahresverlauf“](handbuch/bilder/32b-gruppe.png)

*Abbildung 55: Eine Gruppe „Jahresverlauf“ mit zwei Bausteinen. Oben in der Gruppe: Umbenennen, „Standardmäßig offen“, Pfeile und „Gruppe lösen“.*

### 13.10 Eigene Handy-Anordnung

Auf schmalen Bildschirmen (Ansicht „Handy“, bis 760 Pixel Breite) willst du vielleicht eine andere Reihenfolge oder weniger Bausteine als am Computer.

1. Im Bearbeitungsmodus in der Leiste **Handy** wählen (Umschalter **Computer | Handy**). Die Seite erscheint in einem schmalen Rahmen, einspaltig, so wie sie auf dem Handy aussieht.
2. Jetzt verschiebst und entfernst du Bausteine wie gewohnt – das gilt nur für das Handy. Die erste Änderung legt die Handy-Anordnung an; der Hinweis in der Leiste sagt, ob es schon eine gibt.
3. **Computer** schaltet zurück; **Handy-Anordnung zurücksetzen** entfernt sie, dann gilt wieder die Reihenfolge des Computers.

Ohne eigene Handy-Anordnung gilt überall die Reihenfolge des Computers. Auf einem Handy startet der Umschalter bei „Handy“. Breite, Einstellungen und Gruppen sind für beide gleich; die Karte hat keine eigene Handy-Anordnung.

![Bearbeitungsmodus mit Anordnung für Handy im schmalen Rahmen](handbuch/bilder/32c-handy-anordnung.png)

*Abbildung 56: „Anordnung für: Handy“: Die Seite steht einspaltig in einem schmalen Rahmen; der Hinweis rechts in der Leiste sagt, dass noch keine eigene Handy-Anordnung besteht.*

<p align="center">
<img src="handbuch/bilder/63-handy-bearbeiten.png" width="260" alt="Bearbeitungsmodus auf dem Handy mit Rückgängig, Wiederholen und Computer/Handy">
</p>

*Abbildung 57: Der Bearbeitungsmodus auf dem Handy (390 px): Die Leiste unten bietet Rückgängig, Wiederholen, den Umschalter „Computer | Handy“, „Ansichten“, „+ Baustein“ und „Fertig“.*

### 13.11 Ansichten teilen: Layoutcode und Link

Eine Ansicht lässt sich auch als kurzer Text weitergeben, zum Beispiel in einer Nachricht.

* **Ansichten → bei der Ansicht Teilen …** zeigt den **Layoutcode** (beginnt mit `MTA1.`). **Code kopieren** und **Link kopieren** legen ihn in die Zwischenablage; ist das nicht möglich, ist der Code markiert und du kopierst ihn mit Strg+C.
* Wer den Code bekommt, fügt ihn bei **Ansichten → Importieren … → Layoutcode oder Link einfügen** ein und wählt **Code prüfen**. Ein geöffneter Link führt auf der anderen Installation (angemeldet) zur passenden Seite und öffnet den Import mit dem Code.
* Dann wie beim Import einer Datei: Name wählen, **Als neue Ansicht importieren** oder eine bestehende Ansicht ersetzen. Vorher wird nichts gespeichert.

**Was steckt im Code?** Nur die Anordnung und die Einstellungen der Bausteine, auch eigene Titel und Notizen, die du dort eingegeben hast. Keine Touren, Fotos, Orte oder Zugangsdaten, und der Code gibt keinen Zugriff auf deine Daten. Der Server prüft jeden Code streng wie eine Datei (nur erlaubte Felder, Größen und Bausteine); beschädigte oder zu große Codes werden abgelehnt. Betrachter können keine Ansichten importieren.

![Dialog Ansicht teilen mit Layoutcode](handbuch/bilder/32d-layoutcode.png)

*Abbildung 58: Der Dialog „Ansicht teilen“ mit dem Layoutcode zum Kopieren sowie „Code kopieren“ und „Link kopieren“.*

### 13.12 Bausteine für Rhythmus, Jahreszeiten und Ausrüstung

Drei Bausteine der Übersicht (und der Statistik) helfen beim Blick auf Rhythmus und Verschleiß. Alle lesen nur Daten, die schon in deiner Installation liegen; beim Anzeigen wird nichts aus dem Internet geholt. Betrachter sehen sie wie die anderen Bausteine.

* **Belastung und Erholung – Wochenansicht:** Im Einstellungsdialog des Bausteins wählst du bei **Ansicht** die **Wochenansicht mit Ruhetagen** (8 oder 12 Wochen). Je Woche siehst du die Belastung laut Uhr als Balken, die Zahl der Touren und Kilometer und die **Ruhetage** (Tage ohne Tour) als sieben Punkte von Montag bis Sonntag: gefüllt = Tour, leer = Ruhetag, gestrichelt = Tag der laufenden Woche, der noch kommt. Hat eine Woche Touren, aber keinen Uhr-Wert, steht dort **„Belastung ohne Angabe“** und es gibt keinen Balken; „ohne Angabe“ zählt nie als 0. Eine Woche ohne Tour heißt **„Ruhewoche“**.
* **Jahreszeiten und Wetter:** Zeigt, wann du unterwegs bist: die vier Jahreszeiten (Frühling März bis Mai, Sommer Juni bis August, Herbst September bis November, Winter Dezember bis Februar, nach der nördlichen Halbkugel) mit Touren oder Kilometern, dazu zwölf Säulen für die Monate (alle Jahre des gewählten Zeitraums zusammen). Sportart und Zeitraum stellst du wie bei den anderen Bausteinen ein. Liegen zu deinen Touren Wetterdaten vor (sie werden beim Öffnen einer Tour oder in der Verwaltung mit **Wetter für alle Touren holen** gespeichert), kommen die durchschnittliche Temperatur je Monat und Jahreszeit und die Verteilung der Touren nach Temperatur (unter 0 °C, 0 bis 10, 10 bis 20, ab 20 °C) dazu. Ohne Wetterdaten steht ein ehrlicher Hinweis statt der Temperaturen; Touren ohne Wetterdaten zählen bei den Temperaturen nie als 0 °C.
* **Ausrüstung:** Der Baustein zeigt zusätzlich den Anteil am Limit in Prozent (zum Beispiel „412 von 600 km (69 %)“). Ab 90 % des Limits steht **„Bald fällig“** mit einem Ausrufezeichen-Symbol, ab 100 % **„Limit erreicht“** beziehungsweise „Limit überschritten um …“ mit einem Kreuz-Symbol; Farbe allein trägt die Aussage nie. Ausrüstung mit Warnung steht ganz oben.

<img src="handbuch/bilder/58-saison-wetter.png" alt="Baustein Jahreszeiten und Wetter">

*Abbildung 59: „Jahreszeiten und Wetter“: vier Jahreszeiten, zwölf Monatssäulen mit Durchschnittstemperatur und Touren nach Temperatur. Die Wetterwerte der Beispieltouren sind erfunden.*

<img src="handbuch/bilder/59-belastung-wochenansicht.png" width="420" alt="Belastung und Erholung in der Wochenansicht">

*Abbildung 60: „Belastung und Erholung“ in der Wochenansicht (8 Wochen, Ausschnitt): Belastungsbalken, aktive Tage (gefüllt) und Ruhetage (leer), „Ruhewoche“ und „Belastung ohne Angabe“.*

<img src="handbuch/bilder/60-ausruestung-warnung.png" width="520" alt="Baustein Ausrüstung mit Warnzeichen">

*Abbildung 61: „Ausrüstung“: „Limit überschritten“ (×) und „Bald fällig“ (!) stehen oben, dazu der Anteil am Limit in Prozent.*

„Heute vor X Jahren“ gibt es schon als eigenen Baustein (Kategorie Rückblick): die Touren dieses Kalendertags aus früheren Jahren mit Jahr, Name und Kilometern, ein Tipp öffnet die Tour. Er folgt bewusst nicht dem Zeitraum der Seite.

[↑ Inhaltsverzeichnis](#inhalt)

---

<a id="k14"></a>

## 14. Freigabe und Teilen

**Zweck:** Du kannst Touren, Diashows und den Jahresrückblick **per Link ohne Konto** teilen. Du entscheidest, was gezeigt wird, und kannst jeden Link jederzeit widerrufen.

### 14.1 Eine Tour teilen

1. Tour öffnen → **Teilen & Export → Link senden**.
2. **Voreinstellung** wählen: **Komplett**, **Nur Karte und Fotos**, **Alles außer Notizen**, **Alles zeigen**.
3. Unter **Was wird gezeigt?** einzelne Bausteine ein- und ausschalten: **Karte**, **Höhenprofil**, **Kennzahlen**, **Fotos**, **Notiz und Beschreibung**, **Wegpunkte**, **Pulsverlauf**, **Wetter**. Die Zeile „Dieser Link zeigt: …“ fasst es zusammen.
4. **Anfang und Ende der Strecke ausblenden (300 m)** ist vorgewählt – sinnvoll, damit dein Zuhause nicht zu erkennen ist.
5. **Link gültig:** 7 Tage, 30 Tage oder unbegrenzt.
6. **Link erstellen.** Auf Handys öffnet sich das Teilen-Menü (WhatsApp, Signal, E-Mail …).

![Dialog „Tour teilen“](handbuch/bilder/13-teilen-dialog.png)

*Abbildung 62: „Tour teilen“. Hier: „Nur Karte und Fotos“, Anfang und Ende ausgeblendet, 30 Tage gültig.*

**Was Empfänger sehen:** Name und Datum der Tour stehen immer im Kopf; dazu genau die gewählten Bausteine.

![Geteilte Tour im Browser des Empfängers](handbuch/bilder/54-geteilte-tour.png)

*Abbildung 63: Die geteilte Seite, die ein Empfänger ohne Konto sieht: Karte und Fotos (die Kartenkacheln fehlen in dieser Aufnahme).*

### 14.2 Was wird nie geteilt?

* **Nie Teil eines Tour-Links:** Auswertung, Uhr-Daten, Vergleiche, Gerät, Ausrüstung, Sicherheit.
* **Nie Teil eines Rückblick-Links:** Strecken und Koordinaten, Orte, Notizen, Wegpunkte, Puls, Wetter, Uhr-Rohdaten, Gerät, Ausrüstung.
* **Nie Teil eines Diashow-Links:** Koordinaten, Orte, Notizen, Strecken, Uhr-Daten; es gibt keine Kommentare.
* **Nur Gewähltes verlässt den Server.** Was du abwählst, wird gar nicht erst geliefert – auch nicht versteckt.
* Wegpunkt-Texte erscheinen nur, wenn zusätzlich „Notiz und Beschreibung“ gewählt ist. Bevor du „Notiz“ wählst, prüfe, ob die Notiz öffentlich sein darf.
* Betrachter dürfen keine Links erzeugen.

### 14.3 Freigegebene Links verwalten

Im Benutzermenü **Freigegebene Links** (oder in der Verwaltung im Reiter **Sicherung & Zugang** der Knopf **Freigegebene Links**; Betrachter ohne Reiter finden ihn unter der Überschrift) siehst du alle Links mit Typ, Inhalt („Zeigt: …“), Erstellungsdatum und Gültigkeit. Filter (eine Chip-Reihe, der gewählte Filter ist gelb mit Haken): **Alle**, **Diashows**, **Tourlinks**, **Rückblicke**, **Abgelaufen**. Pro Link:

* **Kopieren** und **Öffnen**,
* **PDF** (bei Rückblicken),
* **Laufzeit ändern …**,
* **Auswahl ändern** – die Änderung gilt sofort für den bestehenden Link,
* **Kennwort setzen … / ändern … / entfernen** (freiwillig, mindestens 4 Zeichen) – Empfänger müssen es eingeben, bevor sie etwas sehen; danach merkt sich ihr Browser das für 30 Tage. Gib das Kennwort getrennt vom Link weiter. Nach fünf falschen Versuchen ist eine Minute Pause.
* **Widerrufen** – der Link zeigt danach „nicht mehr gültig“.

![Freigegebene Links](handbuch/bilder/42-freigegebene-links.png)

*Abbildung 64: „Freigegebene Links“ mit Tourlink und Jahresrückblick. Die Adresse zeigt die Demo-Installation; bei dir steht dort die Adresse deiner Installation.*

### 14.4 Wichtig für Links nach draußen

Damit Empfänger ohne Konto einen Link öffnen können, muss deine Installation **von außen erreichbar** sein (z. B. Tailscale Funnel oder ein Reverse-Proxy mit HTTPS). Im Heimnetz oder nur im Tailnet kann niemand sonst den Link öffnen. Die Risiken dazu stehen im Abschnitt „Tailscale Funnel“ der [README](../README.md) und in [Kapitel 19](#k19).

[↑ Inhaltsverzeichnis](#inhalt)

---

<a id="k15"></a>

## 15. Die Verwaltung

**Zweck:** Einrichtung, Wartung und Sicherung. Öffne sie mit dem **Zahnrad** oben (auf dem Handy: **Mehr → Verwaltung**). Die Verwaltung hat **sieben Reiter**. Am Handy stehen die Reiter in zwei Zeilen, alle sofort sichtbar. Die Versionsnummer steht nur in der Karte „Updates“. **Freigegebene Links** stehen im Reiter **Sicherung & Zugang** (Karte „Zugriffsschutz“), weil es dort um Zugang geht.

| Reiter | Inhalt |
|---|---|
| **Allgemein** | Zustand, Updates, Automatik, Benachrichtigung, E-Mail-Versand, Heimatort und Puls, Protokoll, Entwicklermodus |
| **Sportarten** | Sportarten-Katalog, Favoriten-Sportarten (für „Tour aufzeichnen“), Statistik-Gruppen |
| **Touren holen** | Meine Geräte, Komoot, Zepp, Garmin/Suunto/andere Uhren, Wanderführer ([Kapitel 4](#k4)); darunter Portale (Upload: Strava und Komoot) und Tourplanung |
| **Fotos** | Fotobibliothek, Import, Foto-Eingang, Fotoeinstellungen, Fernseher (Diashow) |
| **Handy & App** | Standort teilen, App auf dem Startbildschirm, Android-App |
| **Daten & Pflege** | alle Prüfungen deiner Daten an einem Ort ([15.7](#k157)): Liste mit Zahl und Detailansicht je Prüfung, „Alles Sinnvolle beheben“, Werkzeuge (Kamerauhr, Umbenennen nach Regeln, Ausgeblendete Touren), Letzte Läufe |
| **Sicherung & Zugang** | Sicherung, Umzugspaket, Zugriffsschutz, Offline-Nutzung |

Die Verwaltung sehen alle Benutzer außer Betrachtern, jeder für seine eigenen Daten; Benutzerverwaltung und Updates sind **Administratoren** vorbehalten. Jeder Bereich ist eine gleich gestaltete Karte (Überschrift, kurze Erklärung, Inhalt). **Schalter speichern sofort:** Ein Schalter oder eine Auswahl (zum Beispiel **Statistiken vorrechnen**, **Täglich aktualisieren**, **Standort teilen**) speichert beim Umlegen **nur sich selbst** und meldet „Einstellung gespeichert“ neben sich; klappt es nicht, steht dort „Speichern nicht möglich: …“. **Einstellungen speichern** am Ende jedes Reiters bleibt für die **Eingabefelder** (Adressen, Zugangsdaten, Datumsfelder); die Bereiche im Reiter **Sportarten** haben eigene Knöpfe **Speichern**. Sofort gespeichert wird außerdem der **Heimatort** (Auswahl aus der Suche oder ✕). Je Karte gibt es höchstens einen gelben Hauptknopf: **Jetzt sichern** im Zustand ist deshalb umrandet. Die Adresse des Reiters „Allgemein“ ist `#/admin?tab=allgemein`; `?tab=uebersicht` führt ebenfalls dorthin.

### 15.1 Allgemein: Zustand, Updates, Heimatort

* **Zustand:** Haken oder Warnzeichen für Komoot-Zugang, letzte Sicherung, Datenbank, freien Speicher sowie den **Arbeitsspeicher der App** („640 MB (16 % von 4,0 GB)“; Warnzeichen ab 75 % des Container- bzw. Rechnerlimits). Darunter der Schalter **Statistiken vorrechnen** (Standard an, speichert sofort): Die App rechnet Tempo, Puls, Neuland, Wiederholungen und den Wanderführer-Abgleich nach dem Start im Hintergrund vor, aber nie bei knappem Arbeitsspeicher (unter 300 MB oder 15 % frei). Aus: die Seiten rechnen erst beim Öffnen. Für Tests und Diagnose: Umgebungsvariable `MT_NO_WARM=1` schaltet das Vorrechnen ganz ab.
* **Datenpflege (Zeile):** Im Zustand, unter den Haken, steht **Datenpflege: n Vorschläge** mit dem Link **Zur Datenpflege**. Es ist dieselbe Zahl wie im Kopf des Reiters „Daten & Pflege“ (die Summe aller Zeilen dort, ohne den Hinweis „Fotos ohne Ort“). Gibt es nichts zu tun, steht dort „nichts zu tun“; wurde noch nie geprüft, „noch nicht geprüft“. Der Link öffnet den Reiter **Daten & Pflege**.
* **Updates:** zeigt die installierte und die neueste Version auf GitHub. **Neue Version prüfen** fragt sofort nach (die Versionsnummer steht bei „Installiert:“). Die Karte „Updates“ ist immer da: Ist die Prüfung nicht möglich (kein Internet, GitHub nicht erreichbar, Server antwortet nicht), steht dort „Die Prüfung ist gerade nicht möglich (Grund)“, und der Knopf bleibt für einen neuen Versuch bedienbar; „Regelmäßig (alle 6 Stunden) auf neue Versionen prüfen“ kannst du einschalten. Administratoren installieren neue Versionen auf den meisten Installationen per Knopfdruck; bei Docker nennt die App nur den Befehl. Vor jedem Update gibt es automatisch eine Sicherung.
* **Protokoll:** Meldungen der Hintergrundarbeiten.
* **Heimatort und Puls:** Heimatort suchen und wählen (wird sofort gespeichert); **Maximalpuls (bpm)** für die Pulszonen (leer = 185 bzw. der höchste gemessene Wert).
* **Seitenanordnung:** **Alle Seiten auf Werkseinstellung zurücksetzen …** (mit Rückfrage und dem Kontrollkästchen „Auch meine eigenen Ansichten löschen“, siehe 13.7). Touren, Ziele und Einstellungen bleiben unberührt.
* **Entwicklermodus:** blendet Ansichten zur Fehlersuche ein (Selbsttest, vollständiges Protokoll, App-Test …). Im Alltag nicht nötig. Der Schalter gilt für das Gerät, an dem du ihn einschaltest. Mit ihm erscheint darunter der Kasten **Gerätecheck** (am Handy auch im Menü **Mehr**).
* **Gerätecheck (nur mit Entwicklermodus):** Die Seite `#/geraetecheck` prüft in etwa 5 Sekunden, ob das Gerät die 3D-Ansichten schafft; lass sie währenddessen im Vordergrund. **Prüfen** misst die **3D-Grafik (WebGL)** (Version, Texturgröße, Grafikchip), die **Bildrate** in einer kleinen 3D-Geländeszene (Mittel und die schwächsten 5 %), das **Gerät** (Arbeitsspeicher, Kerne, Bildschirm), **Fehler seit dem Start**, **Browser / WebView**, die **Verbindung** und den **Speicherplatz**. Jede Zeile hat eine Ampel mit Farbe und Text (**In Ordnung**, **Eingeschränkt**, **Problem**, **Unbekannt**) und das **Gesamtergebnis**. **Ergebnis kopieren** legt den Text in die Zwischenablage; er enthält die App-Version, die Handy-Bezeichnung und die Messwerte, aber keine Namen, Orte, Serveradressen oder Touren. Ohne Entwicklermodus zeigt die Adresse nur „Nur im Entwicklermodus“.

<img src="handbuch/bilder/geraetecheck-einstellung.png" style="max-height:60mm" alt="Verwaltung: Schalter Entwicklermodus und Kasten Gerätecheck">

*Abbildung 15a: Verwaltung → Allgemein: der Schalter **Entwicklermodus** und darunter der Kasten **Gerätecheck**.*

<img src="handbuch/bilder/geraetecheck-ergebnis.png" style="max-height:150mm" alt="Gerätecheck mit Ergebnis">

*Abbildung 15b: Der **Gerätecheck** mit Ergebnis (am Computer aufgenommen; die Messwerte für Arbeitsspeicher und Grafikchip sind erfunden).*

#### Reiter „Daten & Pflege“

Der Reiter steht vor „Sicherung & Zugang“ (Adresse `#/admin?tab=pflege`). Er ist die eine Seite für alle Prüfungen deiner Daten; beschrieben ist er in [15.7 Daten & Pflege](#k157).

### 15.1a Sportarten: Katalog, Favoriten, Statistik-Gruppen

Verwaltung → **Sportarten** (`#/admin?tab=sportarten`; die ältere Adresse `?tab=aktivitaeten` führt ebenfalls dorthin) hat drei Bereiche:

* **Sportarten-Katalog** (nur lesen): die 29 Sportarten nach Kategorien mit Liniensymbol und Kartenfarbe. Für Touren mit nicht mehr vorhandener Sportart gilt der Rückfall (siehe 11.6).
* **Favoriten-Sportarten (für „Tour aufzeichnen“):** Stern ☆/★ wählt bis zu 12 Sportarten, ↑/↓ ordnet sie, **Standard wiederherstellen** (mit Rückfrage, speichert sofort) setzt Wandern, Laufen, Radtour, Skitour, Mountainbike. Beim Aufzeichnen und Planen stehen sie zuerst, alle übrigen unter „Mehr …“; die zuletzt benutzte ist vorgewählt. **Speichern** übernimmt die Auswahl.
* **Statistik-Gruppen:** welche Sportarten die Statistik gemeinsam zählt; Vorschläge nur per Klick ([Abschnitt 11.6](#k11)).

**Sportart wählen – zwei feste Muster:**

* **Filtern** (Statistik, Bestwerte, Karte, Tourenliste, Sportart-Filter der Bausteine): zuerst **Alle Sportarten**, dann deine **Statistik-Gruppen**, dann die Sportarten mit Touren in der Reihenfolge des Katalogs mit Kategorie-Überschrift; der Farbpunkt ist die Streckenfarbe. Die Tourenliste zeigt dieselbe Reihenfolge in ihrem Auswahlfeld.
* **Zuweisen** (**Sportart ändern …** an einer Tour, **Ziel hinzufügen**, **Tour planen**, **Aufzeichnen**): zuerst die **Favoriten-Sportarten** als Knöpfe, darunter **Mehr …** mit allen übrigen Sportarten nach Kategorien. Vorgewählt ist die aktuelle bzw. zuletzt benutzte Sportart.

![Verwaltung, Reiter „Allgemein“](handbuch/bilder/37-verwaltung-uebersicht.png)

*Abbildung 65: „Allgemein“ (im Bild noch „Übersicht“): Zustand, Updates, Protokoll, Heimatort und Puls. Der gelbe Hinweis oben erscheint nur im Demo-Modus.*

### 15.2 Portale und Tourplanung (Reiter „Touren holen“)

**Portale (Upload):** Strava (Client-ID und -Secret aus strava.com/settings/api, „Mit Strava verbinden“) und Komoot. Unter **Komoot: Sichtbarkeit, Notiz und Pins**: Schalter „Notiz und Pins mitsenden“ und **Sichtbarkeit bei Komoot prüfen …** – siehe [Abschnitt 4.8](#k4). **Tourplanung:** Funktion an/aus und wo der Routing-Dienst BRouter läuft (öffentlich über brouter.de – dann werden die Koordinaten der geplanten Punkte dorthin gesendet –, auf dem eigenen Server oder im Netz).

![Verwaltung, Portale und Tourplanung](handbuch/bilder/46-verwaltung-hochladen.png)

*Abbildung 66: Portale und Tourplanung.*

### 15.3 Fotos

Siehe [Abschnitt 10.1](#k10). Hier steht auch **Fernseher (Diashow)** mit der Heimnetz-Adresse für den Fernseher.

### 15.4 Automatik und Benachrichtigung (Reiter „Allgemein“)

* **Täglich aktualisieren** (Komoot, Routen, Fotos) an oder aus, dazu die Uhrzeit.
* **Benachrichtigung (optional):** Trage eine Webhook-Adresse ein (z. B. ntfy oder Gotify). Bei Warnungen (Zepp-Token, Sicherung, Job-Fehler, Speicher) wird dort eine Textnachricht abgeliefert; optional auch bei neuen Touren. **Testnachricht senden** prüft die Adresse.
* **E-Mail-Versand:** SMTP-Zugang für „Passwort vergessen“ und Zwei-Faktor-Hinweise.

### 15.5 Handy & App

**Standort teilen** (Aus / Nur während einer Aufzeichnung / Immer, wenn die Karte meinen Standort zeigt; **Letzten Standort löschen**) und **Auf dem Handy**: Meine Touren lässt sich wie eine App auf dem Startbildschirm installieren. Danach erscheint sie im Teilen-Menü von Android. Voraussetzung ist eine gesicherte Verbindung (HTTPS); ohne Installation hilft in Chrome ⋮ → „Zum Startbildschirm hinzufügen“.

![Verwaltung, Reiter „Handy & App“](handbuch/bilder/45-verwaltung-handy-app.png)

*Abbildung 67: Der Reiter „Handy & App“.*

### 15.6 Sicherung & Zugang

* **Sicherung:** Täglich um 03:40 Uhr wird die Datenbank (Touren, Notizen, Ziele, Zuordnungen) gesichert, die letzten 14 bleiben erhalten. **Sicherung jetzt herunterladen** (eine fertige Datei des Servers, deshalb „herunterladen“) und **Jetzt sichern** (oben) legen sofort eine an. Schlägt eine Sicherung fehl, bietet die Hinweisleiste **Erneut sichern** an. Passwörter und Tokens sind im Download nicht enthalten; **Fotos und Routen sind nicht enthalten** – sichere diese Ordner zusätzlich. Wiederherstellen: `meine-touren-restore <Datei>` auf dem Server.
* **Zuletzt gelöscht (Papierkorb für Touren):** Löschst du eine Tour, wird sie nicht sofort vernichtet, sondern **30 Tage** aufbewahrt. Direkt danach erscheint unten die Meldung **„Tour gelöscht · Rückgängig“** (bei mehreren „3 Touren gelöscht · Rückgängig“); **Rückgängig** holt sie sofort zurück. Die Löschdialoge nennen das ausdrücklich. Später findest du die Touren unter Verwaltung → Sicherung & Zugang in der Karte **Zuletzt gelöscht**: je Tour Name, Sportart, Strecke, „Tour vom …“, „gelöscht am …“ und „noch n Tage“. **Wiederherstellen** bringt die Tour mit **derselben Kennung** zurück, samt Strecke, Notizen, Bewertung, Schlagwörtern und Verknüpfungen (Tourentagebuch, Reisen, Wanderführer); Fotos werden neu zugeordnet. **Endgültig löschen …** entfernt eine Tour sofort für immer, **Papierkorb leeren …** alle (beides mit Rückfrage, nicht rückgängig zu machen). Nach 30 Tagen räumt die App selbst auf. Touren im Papierkorb zählen nirgends (Liste, Karte, Statistik, Suche). **Importe** (Datei, Garmin/Suunto, automatische Zepp-Übernahme) legen eine Tour im Papierkorb **nicht neu an**, damit nichts doppelt entsteht. Willst du eine Zepp-Tour bewusst neu holen, wähle sie unter Touren holen → Zepp mit **Übernehmen**; Notizen und Bewertung der alten Tour bleiben dann nur im Papierkorb (**Wiederherstellen** nimmt sie mit). **Auch bei Komoot endgültig löschen** legt nichts ab, denn bei Komoot lässt sich die Tour nicht zurückholen. Betrachter dürfen nicht löschen und sehen die Karte nicht. Fotodateien werden beim Löschen nie angefasst.
* **Sicherung wird geprüft:** Eine Sicherung wird erst nach dem Schreiben geprüft (freier Platz vorher, ZIP und Datenbank danach) und dann erst umbenannt; schlägt sie fehl, steht der Grund hier („Letzte Sicherung fehlgeschlagen: …“) und die bisherigen Sicherungen bleiben erhalten. **Letzte Sicherung prüfen** öffnet die neueste Sicherung in einem temporären Ordner, prüft die Datenbank und zeigt „Zuletzt geprüft: …, in Ordnung“ mit der Zahl der Touren, Tracks und Layouts. Deine Daten werden dabei nicht verändert; eine Wiederherstellung findet nicht statt. **Nicht in der Tagessicherung:** die Fotodateien und der Zwischenspeicher sowie der Schlüssel für gespeicherte Zugangsdaten (`secret.key`) – nach einer Wiederherstellung auf einem neuen Rechner müssen diese Zugangsdaten neu eingegeben werden. Das Umzugspaket enthält beides. Als überfällig gilt eine Sicherung nach 36 Stunden.
* **Sicherung zurückspielen (nur Administratoren):** Klappe **Sicherung zurückspielen** auf. Wähle eine Sicherung aus der Liste (neueste zuerst) oder lade eine ZIP-Datei hoch und tippe auf **Vorschau und Zurückspielen …**. Die Prüfung ändert nichts: Die Datei wird auf Lesbarkeit und Vollständigkeit geprüft (ZIP-Prüfsummen), die Datenbank daraus wird an einer Kopie vollständig auf Schäden geprüft und auf die heutige Programmversion umgestellt; eine Sicherung aus einer neueren Version, ein Umzugspaket oder die Sicherung eines anderen Benutzers wird mit einem verständlichen Satz abgelehnt. Die Vorschau stellt **In der Sicherung** und **Heute** gegenüber (Touren, Fotos, Notizen, Ziele, Wanderführer, Strecken, Reisen, geplante Touren, Ansichten sowie das Datum der neuesten Tour). Ist die Sicherung nicht auf dem neuesten Stand, steht darüber eine gelbe Warnung, zum Beispiel „Aktuell sind 12 Touren neuer als diese Sicherung und gehen verloren“ oder „Fotos: 120 statt 150“. Ersetzt werden Touren, Notizen, Ziele, geplante Touren, Ansichten und Einstellungen; nicht enthalten und unverändert bleiben Fotodateien, Zwischenspeicher, der Schlüssel `secret.key`, Benutzer und Passwörter. Setze das Häkchen „Ich habe verstanden, dass der heutige Stand ersetzt wird“ und tippe auf **Jetzt zurückspielen** (alles geht auch mit der Tastatur). Unmittelbar vorher sichert die App den heutigen Stand als **Sicherheitskopie vor dem Zurückspielen**; sie gehört nicht zur täglichen Rotation und bleibt 30 Tage liegen. Das Zurückspielen läuft in einem einzigen Schritt: Bricht etwas ab, bleibt der alte Stand unverändert, und die Meldung sagt, was geschehen ist (fehlen Schreibrechte im Sicherungsordner, steht der Hinweis auf den Besitzer des Ordners dabei). **Wiederherstellung rückgängig machen:** Solange die Sicherheitskopie existiert (30 Tage), erscheint oben im Bereich ein Knopf mit diesem Namen; er zeigt dieselbe Vorschau und spielt den Stand von vor dem Zurückspielen wieder ein (dabei entsteht wieder eine Sicherheitskopie, man kann also hin und zurück). Jeder Administrator sieht und ändert nur seinen eigenen Stand. Ein Umzugspaket oder die Sicherung eines anderen Benutzers lässt sich hier nicht zurückspielen; dafür bleibt `meine-touren-restore <Datei>` auf dem Server.
* **Umzug auf einen neuen Server:** **Umzugspaket erstellen** enthält alles (alle Benutzer, Touren, Fotos, Strecken, Freigabelinks, gespeicherte Zugangsdaten samt Schlüssel). Das Paket enthält Passwörter und Schlüssel – gut aufbewahren; es kann groß werden.
* **Zugriffsschutz:** Ohne Benutzerverwaltung kannst du die Oberfläche mit einem Passwort schützen („Passwort setzen“, der Browser fragt danach; Benutzername beliebig). Besser ist die Benutzerverwaltung ([Kapitel 3](#k3)).
* **Offline-Nutzung:** **Für Offline vorbereiten** lädt die letzten 8 Touren mit Strecke, einigen Fotos und den Kartenkacheln auf dieses Gerät; **Alle Touren offline (Daten und Strecken)** lädt alle Strecken.

![Verwaltung, Reiter „Sicherung & Zugang“](handbuch/bilder/39-verwaltung-sicherung.png)

*Abbildung 68: Sicherung, Umzugspaket, Zugriffsschutz und Offline-Nutzung.*

![Meldung nach dem Löschen einer Tour](handbuch/bilder/88-tour-geloescht.png)

*Abbildung 68s: Nach dem Löschen: die Meldung „Tour gelöscht · Rückgängig“ unten (Beispieldaten).*

![Karte „Zuletzt gelöscht“](handbuch/bilder/89-zuletzt-geloescht.png)

*Abbildung 68t: Die Karte „Zuletzt gelöscht“ mit vier erfundenen Touren, je mit „Wiederherstellen“ und „Endgültig löschen …“.*

<a id="k157"></a>

### 15.7 Daten & Pflege

**Zweck:** Eine Seite für alles, was an deinen Daten zu prüfen und aufzuräumen ist. Sie steht unter **Verwaltung → Daten & Pflege** (Adresse `#/admin?tab=pflege`; `?tab=datenpflege`, `?tab=daten` und die alte Adresse `#/check` führen dorthin, alte Lesezeichen bleiben gültig). Am Handy: **Mehr → Verwaltung**, dann den Reiter „Daten & Pflege“. Im Reiter gibt es keine Leiste „Einstellungen speichern“, weil hier nichts gespeichert wird, was man tippt. Die Seite sehen alle Benutzer außer Betrachtern, jeder für seine eigenen Touren.

Die Seite hat von oben nach unten vier Teile:

<img src="handbuch/bilder/83-verwaltung-datenpflege.png" style="max-height:140mm" alt="Verwaltung, Reiter Daten & Pflege mit Zeilen der Prüfungen">

*Abbildung 68a: Der Reiter „Daten & Pflege“ mit den Prüfungen (Beispieldaten). Bei „Auffällige Höhe“ steht „1 nicht automatisch behebbar · 1 als geprüft markiert“, bei „Noch mit Standardname“ „1 Name passt nicht zur Sportart“.*

**1. Kopf.** Links der Stand: „n Vorschläge“ (dieselbe Zahl wie unter Allgemein → Zustand; sie zählt nur, was **Beheben** wirklich angehen kann, dahinter steht getrennt „n nicht automatisch behebbar“), „Zuletzt geprüft: …“ und, falls nötig, „n Touren noch nicht geprüft“. Rechts **Neu prüfen** und **Alles Sinnvolle beheben …**.

**2. Die Liste der Prüfungen.** Jede Prüfung steht genau einmal da, mit einer Zahl, einem Titel und einem Satz. **Ansehen** klappt die Detailansicht mit den betroffenen Touren und den Einzelaktionen auf (**Schließen** klappt sie wieder zu); nach einer Aktion bleibt die Zeile offen und zeigt den neuen Stand.

| Prüfung | Was die Detailansicht bietet |
|---|---|
| **Ausreißer in der Strecke** | Liste der Touren mit Anzahl der Ausreißer (Link zur Tour); behoben wird gesammelt |
| **Auffällige Höhe** | drei Gruppen. **Vorschläge:** je Tour **Korrigieren** (Höhe aus dem Geländemodell, braucht Internet, Original bleibt) und **Alle n korrigieren** (derselbe Hintergrundauftrag wie „Alles Sinnvolle beheben“, mit Fortschritt, Protokoll und „Rückgängig machen“). **Nicht automatisch behebbar:** je Tour steht der **Grund** – „Keine gespeicherte Strecke“, „Strecke hat zu wenige Punkte“ (unter 5 Punkten), „Geländekacheln fehlen oder kein Internet“, „Aufstieg trotz Geländemodell hoch – wahrscheinlich echt (z. B. Seilbahn)“ oder „Berechnung nicht möglich“ – und was du tun kannst: **Noch einmal versuchen** (wo es am Netz oder an einem Fehler lag) und **Als geprüft markieren**. **Als geprüft markiert:** zählt nirgends mit; **Zurücknehmen** stellt die Meldung wieder her. Die Markierung ändert nichts an der Tour und gilt, solange der Aufstieg derselbe bleibt. |
| **Touren ohne Region** | Liste der Touren; behoben wird gesammelt |
| **Mögliche doppelte Touren** | je Paar beide Touren mit Datum, Strecke und Herkunft (lokale Tour oder Komoot-Tour); **Behalten …** an der Tour, die bleiben soll: Ein Blatt „Dieselbe Tour zusammenführen“ zeigt vorher in Zahlen, was von der anderen Tour übernommen wird (Notiz – haben beide eine, wird sie unter deine angehängt –, fest zugeordnete Fotos samt Kommentaren, Videos, Wegpunkte, Schlagwörter, Bewertung, Sicherheitsangaben und Ausrüstung, sofern bei der bleibenden Tour leer, Planung mit Buchtour-Verknüpfung, Freigabe-Links, Zuordnung zu Reisen). Nichts Vorhandenes wird überschrieben; Name, Sportart, Gerät und Messwerte der anderen Tour werden nicht übernommen. Mit **Zusammenführen** liegt die andere Tour danach 30 Tage unter „Zuletzt gelöscht“; die Meldung bietet **Andere Tour wiederherstellen** an, das Übernommene bleibt dann auch bei der bleibenden Tour. Typisch: dieselbe Wanderung mit dem Handy (Tourentagebuch) und mit der Uhr aufgezeichnet – hängt die andere Tour am Tourentagebuch, behalte lieber diese. **Löschen …** an der Tour, die einfach weg soll (mit Rückfrage; die Tour liegt danach 30 Tage unter „Zuletzt gelöscht“; bei Komoot-Touren wählst du, ob sie auch bei Komoot gelöscht wird). Die Zahl zählt Paare. Sind es zwei verschiedene Touren, lässt du beide stehen |
| **Unplausible Touren** | je Tour der Grund („23,9 km/h – zu schnell für Wandern“) und die mögliche Ursache; hängt eine Autofahrt oder Busfahrt am Track (oft, weil die Aufzeichnung nach der Wanderung nicht beendet wurde), steht dort (nur bei sicherer Fahrt, siehe „Fahrten“ im Dialog „Track korrigieren“) eine Zeile wie „Fahrt am Ende: 4,2 km, ab 13:42, 50 km/h (Wertung 4,3 km/h)“; **Fahrt abschneiden** (nur eindeutig am Ende oder Anfang; „Alles Sinnvolle beheben“ tut dasselbe, nie in der Mitte, das Original bleibt); **Sportart ändern** (mit Vorschlag, auf Wunsch auch bei Komoot), **Track korrigieren**, **Nicht mehr anzeigen** (die Tour bleibt sichtbar, ihre Fotos bleiben zugeordnet; sie wird in der Datenpflege nicht mehr gemeldet und zählt nicht bei „Alles Sinnvolle beheben“; zurück unter Werkzeuge → „Nicht mehr angezeigt“ mit **Wieder anzeigen**), **Löschen …** (die Tour liegt danach 30 Tage unter „Zuletzt gelöscht“) |
| **Noch mit Standardname** | je Tour ein Namensfeld, die Glühbirne lädt Vorschläge aus Karte, Routen und Wanderführern, **Speichern**; **Vorschläge für die nächsten 10 laden**; Schalter „auch bei Komoot umbenennen“; darüber „n Namen passen nicht zur Sportart“ (Name mit dem Wort einer anderen Sportart, z. B. „Wanderung …“ bei Gleitschirm; „Ansehen“ zeigt Alt → Neu, **Anpassen** je Tour mit **Rückgängig machen**, „Alles Sinnvolle beheben“ passt alle lokalen an; Komoot-Touren nie automatisch) |
| **Touren ohne gespeicherte Strecke** | Liste der Touren, bei denen **weder die Strecke noch die Original-GPX** da ist. Komoot-Touren holst du unter Verwaltung → Touren holen → Komoot → „Fehlende Strecken holen“; bei lokalen Touren ohne Original-GPX („lokal, ohne Original-GPX“) hilft nur die Datei: Verwaltung → Touren holen → Dateien importieren. Fehlt einer lokalen Tour nur die Anzeige-Strecke, die Original-GPX ist aber da, baut die Datenpflege sie vor dem Zählen still und ohne Internet daraus neu auf (im Protokoll: „n Strecken aus der Original-GPX wiederhergestellt“); dasselbe geschieht beim Öffnen der Tour, beim Exportieren als GPX und bei „Höhe korrigieren“ |
| **Fotos ohne Tour** | **Zu den Fotos** (dort „Unbenutzte Fotos aufräumen …“); kein Foto wird hier gelöscht. Gehören einige zu ausgeblendeten Touren, steht darunter „n davon gehören zu ausgeblendeten Touren – Einblenden holt sie zurück“ |
| **Fotos ohne Ort** | nur ein Hinweis (zählt nicht als Vorschlag); **Nicht mehr melden** / **Wieder anzeigen** |

Unter der Liste steht ruhig „n Touren insgesamt · m ohne Fotos“.

<img src="handbuch/bilder/84-datenpflege-hoehe.png" style="max-height:140mm" alt="Datenpflege: Auffällige Höhe mit Ansehen, nicht automatisch behebbar und als geprüft markiert">

*Abbildung 68b: „Auffällige Höhe“ unter **Ansehen**: oben, was **Beheben** angehen kann (**Korrigieren**, **Als geprüft markieren**), darunter die Tour, die **nicht automatisch behebbar** ist, mit Grund und **Noch einmal versuchen**, und unten die als geprüft markierte Tour mit **Zurücknehmen**.*

<img src="handbuch/bilder/85-datenpflege-namen.png" style="max-height:140mm" alt="Datenpflege: Noch mit Standardname mit Namen passend zur Sportart">

*Abbildung 68c: „Noch mit Standardname“ unter **Ansehen**: erst die Namen, die nicht zur Sportart passen („Wanderung …“ bei einer Radtour) mit Alt → Neu und **Anpassen**, darunter die Vorschläge für die übrigen Touren.*

Nur die **Ausreißer** brauchen die Strecken selbst; das rechnet **Neu prüfen** einmal im Hintergrund und speichert das Ergebnis. Wieder gelesen wird nur eine Strecke, die sich geändert hat (neue Touren zählen als „noch nicht geprüft“). **Alles Sinnvolle beheben …** zeigt zuerst „Das passiert:“ mit der Anzahl je Maßnahme; erst **Beheben** startet den Auftrag. Er läuft im Hintergrund mit Fortschritt und lässt sich mit **Lauf abbrechen** nach dem aktuellen Schritt anhalten. Gemacht wird nur Sicheres: Ausreißer angleichen (die Punkte werden auf die Verbindungslinie gelegt, Original bleibt), Höhe aus dem Geländemodell berechnen (braucht Internet, Original bleibt; Obergrenzen wie bei der Sammel-Korrektur der Höhen) und fehlende Regionen ergänzen (braucht Internet, fügt nur hinzu). Je Lauf höchstens 200 Ausreißer-Touren, die Obergrenze der Höhen-Sammelkorrektur und 100 Regionen; der Rest folgt beim nächsten Lauf. Dabei wird **nie** eine Tour oder ein Foto gelöscht. Am Ende sagt die Meldung (und das Protokoll des Auftrags), wie viele Touren **nicht** behoben werden konnten und warum; diese Touren kehren nicht als „Vorschlag“ zurück, sondern stehen mit Grund unter **Ansehen**. Ist nur die Obergrenze neuer Geländekacheln erreicht, bleibt die Tour ein Vorschlag und kommt beim nächsten Lauf dran. **Gleitschirmflüge** gelten nie als „Auffällige Höhe“: ihr Aufstieg entsteht in der Thermik, das Geländemodell beschreibt nur den Boden darunter.

**3. Werkzeuge.** Was keine Prüfung ist, steht hier, jeweils mit **Öffnen** (geladen wird erst dann):

* **Kamerauhr:** findet Touren, deren Foto-Zeiten nicht zum Aufnahmeort passen (Kamerauhr falsch gestellt, zum Beispiel die Zeitzone der Reise). **Korrigieren** verschiebt die Fotos um den Unterschied und ordnet sie der Tour zu, **Ignorieren** blendet den Fall aus.
* **Umbenennen nach Regeln:** Touren auswählen (Name, Region, Gebiet, Sportart), Regel wählen (Vorsilbe, Nachsilbe, Text ersetzen, Datum und Uhrzeit am Ende entfernen), **Vorschau**, dann **Umbenennen** (mit Rückfrage; auf Wunsch auch bei Komoot).
* **Ausgeblendete Touren:** die Touren, die du ausgeblendet hast (die Anzahl steht in Klammern). **Wieder einblenden** oder **Einblenden & Track korrigieren**. Ausgeblendete Touren verlieren die Zuordnung ihrer Fotos (die Fotos bleiben im Archiv, Einblenden holt sie zurück).
* **Nicht mehr angezeigt:** erscheint nur, wenn du bei „Unplausible Touren“ eine Tour mit **Nicht mehr anzeigen** aus der Liste genommen hast (Anzahl in Klammern). Diese Touren bleiben sichtbar; **Wieder anzeigen** stellt die Meldung wieder her.
* **Läufe von der Uhr:** Läufe der Zepp-Uhr sind „Laufen“, nicht „Wandern“. Touren, die von Komoot stammen oder nur über Startzeit und Länge zu einem Lauf der Uhr passen, stehen hier: **Auf Laufen umstellen** (einzeln) oder **Alle … auf Laufen umstellen** (mit Rückfrage). Die Zeile erscheint nur, wenn es solche Touren gibt.

**4. Letzte Läufe.** Je Lauf von „Alles Sinnvolle beheben“ steht „n Touren angepasst“; **Rückgängig machen** stellt genau die Korrekturen dieses Laufs wieder her (Touren, die du inzwischen selbst geändert oder zurückgenommen hast, bleiben unberührt; ergänzte Regionen bleiben, sie sind harmlos).

**Schneeschuh:** Schneeschuh ist eine eigene Sportart. Touren, die als Wanderungen mit dem Schlagwort **„Schneeschuh“** geführt werden, und die bereits als Schneeschuh geführten Touren bleiben, wie sie sind. Wer Schneeschuh und Wandern zusammen sehen will, legt in der Verwaltung eine **Statistik-Gruppe** an. Neue Schneeschuhtouren sind gleich Schneeschuh. Steilheit über 30° und die Sicherheitsnotiz gibt es bei Schneeschuh und bei Touren mit dem Schlagwort.

[↑ Inhaltsverzeichnis](#inhalt)

---

<a id="k16"></a>

## 16. Die Android-App

**Zweck:** Eine kleine native Android-App als „Hülle“ um die Weboberfläche. Sie kann, was eine Webseite nicht kann.

**Was sie bietet:**

* **GPS-Aufzeichnung** im Hintergrund (auch bei ausgeschaltetem Bildschirm). Das Aufzeichnen steht in der App im Mittelpunkt: **Aufzeichnen** ist der runde Reiter in der Mitte der Tab-Leiste und die Startseite der App (umstellbar auf „Übersicht“ unter *Einstellungen der Aufzeichnung*, als Auswahlreihe **Aufzeichnen / Übersicht** mit Haken beim gewählten Eintrag). Der Reiter zeigt auf jeder Seite, ob eine Aufzeichnung läuft (rot, mit Zeit), pausiert ist oder auf das Hochladen wartet. Zur Wahl stehen deine **Favoriten-Sportarten** (Verwaltung → Sportarten), die zuletzt benutzte vorn und vorgewählt; **Mehr …** zeigt alle übrigen Sportarten nach Kategorien.
  * **Bereit:** Sportart antippen (die zuletzt genutzte steht vorn), den Empfang bei Bedarf mit **GPS prüfen** ablesen („GPS bereit, ±5 m“; die Prüfung schaltet sich nach höchstens 2 Minuten selbst ab, beim Verlassen der Seite und beim Start sofort), **Aufzeichnung starten** (sie startet die Ortung selbst). Wer das GPS schon beim Öffnen der Seite laufen lassen will, schaltet unter **Einstellungen der Aufzeichnung** **GPS beim Öffnen vorwärmen** ein (gilt auf diesem Handy, Standard aus; kostet Akku, solange die Seite offen ist). Route mit Sprachansagen wählst du direkt darunter; Name, Fotomodus, Wetterwarnung und Live-Standort-Link liegen unter **Einstellungen der Aufzeichnung**.
  * **Unterwegs:** Zeit und Strecke groß, darunter Aufstieg, Höhe und Tempo, Karte mit Spur; **Foto** und **Wegpunkt** als kleinere Knöpfe, **Pausieren** und **Beenden** groß am unteren Rand. **Beenden** fragt nach („Weiter aufzeichnen“ / „Beenden“).
  * **Fertig:** Die Tour wird von selbst hochgeladen; danach **Tour ansehen**. Ohne Netz steht dort „Wartet auf Netz – wird später gesendet“: Die Aufzeichnung bleibt auf dem Handy und wird gesendet, sobald der Server erreichbar ist. Mit **Später senden, neue Aufzeichnung** kannst du sofort weiter aufzeichnen (die App behält die letzten 10 Aufzeichnungen als Sicherung).
* **Aufzeichnungsgerät:** Beim ersten Hochladen meldet sich das Handy von selbst unter **Meine Geräte** an („Meine Touren App · <Modell>“, mit Android- und App-Version); seine Touren gehören diesem Gerät. Du kannst es umbenennen. Übertragen werden nur Modell, Android-/App-Version und eine zufällige Kennung der Installation ([Kapitel 4.6](#k4)).
* **Fotos aufnehmen** während der Aufzeichnung (sofort hochladen oder gesammelt am Ende).
* **Sprachansagen** auf der Strecke, wenn du vor dem Start eine geplante Tour oder eine frühere Tour als Route wählst: Abbiegungen, Abweichung vom Weg, Restkilometer, Ziel. Sie nutzen die Sprachausgabe von Android; es gibt keine Kartennavigation mit Wegnamen.
* **Offline-Speicher:** Was die App vom Server lädt, bleibt auf dem Handy und wird ohne Verbindung weiter angezeigt (Hinweisband „Offline“).
* **Wegpunkte** unterwegs (Schnellnotiz wie Rast oder Aussicht), **Wetterwarnung** und ein **Live-Standort-Link** für Kontakte.
* **Teilen-Menü:** GPX, FIT, TCX, ZIP und Fotos aus anderen Apps (Garmin, Komoot, Galerie …) direkt an Meine Touren senden.
* **Downloads:** Alles, was die Seite als Datei erzeugt, funktioniert auch in der App: PDF, GPX, Sicherung, **Wanderführer exportieren**, **Ansicht exportieren**, **Planung als GPX** und das **Video der 3D-Strecke**. Die Datei landet im Ordner „Downloads“ des Handys; die Meldung lautet „Dateiname gespeichert · Ordner „Downloads““. Technisch legt die App die Datei dafür kurz (höchstens zehn Minuten, nur im Arbeitsspeicher des Servers, nur für dich) beim Server ab und lädt sie über eine echte Adresse; ein Video wird dabei als Ganzes hochgeladen und kann über ein schwaches Netz dauern. Klappt etwas nicht, steht „Vorgang nicht möglich: Grund“ auf der Seite statt eines Systemhinweises.
* **Vollbild-Diashow:** Die Diashow der Seite lässt sich in der App im Vollbild zeigen.
* **Android 16 und Rand-zu-Rand:** Die App ist für Android 16 (Zielniveau API 36) gebaut, wie Google es für neue Apps und Updates verlangt. Ab Android 15 zeichnet das System jede App **von Rand zu Rand**, also auch hinter Statusleiste (oben) und Navigationsleiste (unten). Die App lässt deshalb die Systemleisten, die Kamera-Aussparung und die Tastatur als Rand um die Seite frei; die Seite selbst sieht unverändert aus. **Statusleistenfarbe:** Die Leiste oben und der Rand unten haben die **Farbe der Kopfzeile** der Seite, in Hell und Dunkel und auch beim Wechsel des Dunkelmodus. Vor Android 15 ändert sich nichts. **Zurück** folgt der Systemgeste mit Vorschau; die App greift nur ein, wenn sie selbst zurückgehen muss (Vollbild von Diashow oder Video, Seitenverlauf).
* **App-Funktionen nur für eigene Seiten:** Die Funktionen, die nur die App hat (Aufzeichnen, Dateien speichern, Cast), stehen ausschließlich Seiten deines eigenen Servers zur Verfügung. Öffnet ein Link eine fremde Adresse, bleiben diese Funktionen gesperrt, und die App startet Links nur als Web-, Mail-, Telefon-, Karten- oder SMS-Link. Du musst dafür nichts einstellen. Du bemerkst es nur, wenn die App einmal eine fremde Seite zeigt: Nach der Rückkehr zu deiner Seite lädt sich diese einmal neu.
* **Info** (Menü „Mehr“): Version von App und Server.

**Installation:**

1. Die APK wird auf GitHub gebaut (Actions → „Android-App“) und bei einer Veröffentlichung an das Release angehängt. Sie wird mit einem **eigenen Release-Schlüssel** signiert; der Build prüft das Zertifikat und bricht ab, wenn der Schlüssel fehlt. Eine Debug-APK (ohne diese Schlüssel gebaut) lässt sich ebenfalls installieren („Aus unbekannten Quellen“ erlauben), ist aber nicht für den Alltag gedacht.
2. Beim ersten Start gibst du die **Serveradresse** ein (auch `http://192.168.178.230` ist möglich). Sie lässt sich in der Verwaltung ändern.
3. Neue Versionen lassen sich über die alte installieren, weil die App immer mit demselben Schlüssel signiert wird. **Einmalig bei einer sehr alten Installation:** Stammt deine App noch aus der Zeit, als der öffentliche Debug-Schlüssel signierte, installiert Android die neue Fassung **nicht** darüber (**Tipp:** Meldet Android beim Installieren einen Fehler, obwohl du die App schon entfernt hast, prüfe, ob noch eine **zweite, ältere Installation** der App – etwa in einem anderen Benutzerprofil oder Arbeitsprofil – auf dem Handy liegt, und entferne sie ebenfalls). Sichere zuerst deine Daten (Touren liegen auf dem Server und bleiben unberührt; Aufzeichnungen, die noch auf dem Handy auf das Hochladen warten, vorher senden), **deinstalliere** die App, installiere die neue APK und gib die Serveradresse wieder ein. Danach laufen Updates wieder ohne Deinstallation. Die Oberfläche kommt vom Server und ist sofort aktuell; neue Funktionen der App selbst (zum Beispiel die Anmeldung als Aufzeichnungsgerät) brauchen die neue APK. Welche App-Version läuft, zeigt **Mehr → Info**.

**Wichtig:**

* Hersteller wie Xiaomi, Samsung oder Huawei beenden Hintergrunddienste teils aggressiv. Schalte für die App die **Akku-Optimierung** aus (Verwaltung → Handy & App → Android-App → „Akku-Einstellungen“) und mache vor einer langen Tour eine kurze Testrunde.
* Android installiert die App als „richtige“ App nur bei einer gesicherten Adresse (**HTTPS**), z. B. über Tailscale. Bei `http://192.168…` entsteht nur eine Verknüpfung ohne Teilen-Menü – das Teilen-Menü der nativen App funktioniert aber auch über HTTP.
* Bei Problemen hilft **Diagnose senden / kopieren** (Verwaltung → Handy & App → Android-App).

### Die Weboberfläche am Handy

Auch im Handy-Browser passt sich die Oberfläche an: unten die Leiste mit **Übersicht**, **Karte**, **Touren**, **Fotos** und **Mehr**.

<p align="center">
<img src="handbuch/bilder/47-handy-uebersicht.png" width="230" alt="Handy: Übersicht">
<img src="handbuch/bilder/48-handy-touren.png" width="230" alt="Handy: Touren-Liste">
<img src="handbuch/bilder/49-handy-tour.png" width="230" alt="Handy: Tourdetail">
</p>

*Abbildung 69: Handy-Ansicht (390 px breit): Übersicht, Touren-Liste, Tourdetail.*

<p align="center">
<img src="handbuch/bilder/50-handy-hoehenprofil.png" width="230" alt="Handy: Höhenprofil und Herzfrequenz">
<img src="handbuch/bilder/55-handy-mehr.png" width="230" alt="Handy: Menü Mehr">
</p>

*Abbildung 70: Höhenprofil und Herzfrequenz am Handy; rechts das Menü „Mehr“.*

<p align="center">
<img src="handbuch/bilder/62-handy-kennzahl-ausruestung.png" width="230" alt="Handy: Eigene Kennzahl und Ausrüstung">
</p>

*Abbildung 71: Eigene Kennzahl und Ausrüstung am Handy.*

**„Mehr“ am Handy:** eine Liste in den Gruppen **Unterwegs** (Tour planen, Wanderführer), **Rückblick** (Reisen, Statistik, Geteilte Fotos), **Daten** (Ausrüstung) und **Konto & Verwaltung**, darunter **Oberfläche für**, **Erscheinungsbild** und **Sprache**.

**Tour am Handy:** Statt vieler einzelner Knöpfe gibt es drei große: **Ansehen**, **Teilen & Export**, **Bearbeiten**. Ihre Menüs und das Blatt **Mehr** enden mit **Schließen**. **Bedienflächen** (Knöpfe, Sterne, Kontrollkästchen, Lawinenwarnstufe, Punkte im Diagramm „Durchschnittspuls je Tour“, die Knöpfe der 3D-Bedienleiste) sind am Handy mindestens 44 Pixel groß, Hilfetexte mindestens 13 Pixel hoch. **Kennzahlen** stehen am Handy in **drei Spalten** (Tourseite, Ski-Seite, Flug-Seite, Tagesübersicht, Baustein „Letzter Skitag").

[↑ Inhaltsverzeichnis](#inhalt)

---

<a id="k17"></a>

## 17. Mein Tourentagebuch (Begleit-App)

**Mein Tourentagebuch** ist eine **eigenständige Android-App**, die ganz ohne Server auskommt: Touren, Fotos, Aufzeichnung, Planung und Routing liegen **lokal auf dem Handy**. Sie ist ein separates Projekt ([hilde0407/mein-tourentagebuch](https://github.com/hilde0407/mein-tourentagebuch)) und nicht Teil von Meine Touren.

Laut Projektbeschreibung kann sie unter anderem: Touren mit Karte und Höhenprofil, Fotos (automatisch den Touren zugeordnet), GPS-Aufzeichnung mit Sprachansagen, Tourplanung mit Routing, Import aus Dateien (GPX, FIT, TCX, ZIP) sowie aus Komoot, Strava und Zepp, eine Statistik und eine Sicherung. Wer unterwegs lieber ohne Server arbeitet, nutzt sie; Meine Touren ist das Archiv für den eigenen Server. Alles Weitere steht in der Beschreibung des Projekts auf GitHub.

**Wanderführer ins Tagebuch:** Meine Touren stellt deine Wanderführer für das Tagebuch bereit – unter der Adresse `GET /api/guides/export` (nur lesend). Die Antwort hat genau das Format der Tagebuch-Datei „Wanderführer exportieren“ (`tourentagebuch-wanderfuehrer`, Version 1): je Buch Name und Kennung, je Buchtour Titel, Länge, Aufstieg, die Strecke (höchstens 400 Punkte, platzsparend gepackt) und – falls schon gewandert – Datum und Name deiner passenden Tour. Titelbilder kommen nur mit `?cover=1` dazu (klein, als JPEG). Keine Fotos, keine Notizen, keine Spuren deiner eigenen Touren. Ein **Betrachter**-Konto darf die Adresse abrufen, wie den Wanderführer-Fortschritt; es sieht damit die Bücher seines Benutzers. Die einzelnen Buchstrecken (`/api/plan/guide/…`) bleiben für Betrachter gesperrt. Ob und wann das Tagebuch einen Knopf „Aus Meine Touren holen“ für Wanderführer bekommt, entscheidet das Tagebuch-Projekt.

**Notizen, Fotos und Videos abgleichen:** Meine Touren hat die Gegenstelle dafür, dass das Tagebuch Notizen und Fotos einer verbundenen Tour in **beide Richtungen** abgleicht – nur wenn du in der App auf den Knopf tippst, und vorher zeigt die App, was neu ist. **Notizen** werden zusammengeführt, nie überschrieben: Hat sich die Notiz hier seit dem letzten Abgleich nicht geändert, übernimmt Meine Touren die Fassung aus der App. Wurde sie an beiden Stellen geändert, bleiben beide stehen – die Fassung aus der App wird unten mit der Trennzeile „——— Aus Mein Tourentagebuch, Datum Uhrzeit ———“ angehängt. Ein leerer Text aus der App löscht nichts. Eine Notiz darf bis zu 20 000 Zeichen lang sein. **Fotos** aus der App landen verkleinert (wie alle Fotos, Vorgabe 2200 Pixel) in deiner Fotobibliothek im Ordner `tagebuch/`, fest der Tour zugeordnet, mit Aufnahmezeit und Aufnahmeort. Schon vorhandene Fotos erkennt Meine Touren (gleiche Datei, gleiche Kennung aus der App, gleiches Bild zur gleichen Zeit oder gleicher Name zur gleichen Zeit) und legt sie nicht doppelt an. Ein Foto, das du hier gelöscht hast, kommt beim nächsten Abgleich nicht von selbst zurück. In die App gehen Fotos verkleinert. **Videos** gehen nur, wenn du sie in der App für eine Tour ausdrücklich auswählst: höchstens 200 MB je Video und 1 GB je Tour. Sie liegen im Datenordner deines Kontos und gehören zum Umzugspaket, aber nicht zur täglichen Datenbanksicherung. In der Weboberfläche von Meine Touren werden Videos (noch) nicht angezeigt. **Rechte:** Ein **Betrachter**-Konto darf Notiz, Fotos und Videos einer Tour lesen (wie Tour und Fotos), aber nichts senden. Jedes Konto sieht nur seine eigenen Touren. Die Schnittstelle ist in den [Versionshinweisen zur Schnittstelle](versionen/3.57.0.md) beschrieben.

**Kommentare zu Fotos abgleichen:** Beim Foto-Abgleich gleicht das Tagebuch auch die **Kommentare** zu Fotos ab. Das Tagebuch kennt **einen Kommentar je Foto**; hier entspricht ihm der **neueste eigene Kommentar** des Fotos – der, den du im Foto-Viewer bearbeitest und der als Untertitel auf dem Fernseher steht. **Kommentare von Gästen einer geteilten Diashow bleiben hier** und gehen nie ins Tagebuch. Zugeordnet werden die Fotos über den Foto-Abgleich (Foto-Nummer, Kennung oder gleiche Aufnahme). Es wird **nie stillschweigend überschrieben**: Hat sich nur eine Seite seit dem letzten Abgleich geändert, übernimmt die andere diese Fassung. Wurde der Kommentar an beiden Stellen geändert, bleiben **beide Texte** erhalten – erst der von Meine Touren, nach einer Leerzeile der aus dem Tagebuch, an beiden Stellen gleich (steht ein Text im anderen, gilt der längere). Wäre das Ergebnis länger als 500 Zeichen, bleibt alles unverändert und das Tagebuch meldet „zu lang“. **Gelöscht** wird nur, wenn es eindeutig ist: Hast du einen Kommentar auf einer Seite gelöscht und er steht auf der anderen noch genau so wie beim letzten Abgleich, wird die Löschung übertragen; sonst bleibt der vorhandene Text und kommt zurück. Auch das **Foto-Abgleichen selbst** kann das Tagebuch nun von selbst anstoßen (nur wenn dort „Zusammenarbeit“ und „Fotos und Kommentare automatisch abgleichen“ eingeschaltet sind, beim Öffnen der App im WLAN); Meine Touren ruft nie von sich aus an und verlangt dafür nichts Neues außer dieser Version. Verborgene (ausgeschlossene) und gelöschte Fotos werden nie ins Tagebuch übertragen. Einzelheiten: [Versionshinweise zum Foto-Abgleich](versionen/3.94.0.md).

Läufe der Zepp-Uhr sind in beiden Apps „Laufen“. Schneeschuh ist in Meine Touren eine eigene Sportart; das Tagebuch sendet Schneeschuh als „snowshoe“. Nordic Walking ist hier eine eigene Sportart, im Tagebuch zählt es als Wandern. Wer Sportarten gemeinsam zählen will, legt eine Statistik-Gruppe an ([Abschnitt 11.6](#k11)).

[↑ Inhaltsverzeichnis](#inhalt)

---

<a id="k18"></a>

## 18. Tipps, Tastenkürzel, Fehlersuche und häufige Fragen

### 18.1 Tastenkürzel

| Taste | Wirkung |
|---|---|
| **/** | Suchfeld oben anspringen (nicht in Eingabefeldern) |
| **← →** | In der Foto-Großansicht und in der Diashow blättern |
| **Esc** | Foto-Großansicht oder Dialog schließen |
| **Leertaste** | Diashow anhalten und fortsetzen |
| **F** | Diashow im Vollbild |
| **Pfeiltasten** am Griff (⋮⋮) | Baustein im Bearbeitungsmodus verschieben |
| **Home / End** am Griff | Baustein an den Anfang bzw. das Ende setzen |
| **Strg+Z / Cmd+Z**, **Strg+Umschalt+Z** | Im Bearbeitungsmodus Änderung zurücknehmen bzw. wiederholen (nicht in Eingabefeldern) |
| **Tab** | Durch Knöpfe und Felder gehen; Dialoge halten den Fokus bei sich |

### 18.2 Tipps

* **Jahresziele** setzen (Statistik → Ziele): Prognose und „im Soll“ motivieren.
* **Notiz und Bewertung** direkt in der Tour eintragen – sie sind später auch in Suche und Filter nutzbar.
* **Schlagwörter** ordnen Touren zu Alben (Bearbeiten → Schlagwörter & Alben …).
* **Ansichten** nutzen: eine Ansicht für „Wandern“, eine für „Rad“, eine kompakte fürs Handy.
* **Neuland** zeigt dir, wie viel einer Tour wirklich neu war.
* **Auffällige Touren** (Seilbahn, Auto) bereinigt „Track korrigieren“; das Original lässt sich wiederherstellen.
* **Sicherung kontrollieren:** Der Zustand in der Verwaltung zeigt, wann die letzte Sicherung war. Fotos und Routen sind nicht in der Sicherung – sichere sie zusätzlich.

### 18.3 Fehlersuche

| Problem | Ursache und Lösung |
|---|---|
| **Die Karte ist grau.** | Die Kartenkacheln kommen aus dem Internet. Prüfe die Verbindung des Servers und des Browsers. Offline helfen vorbereitete Touren („Für Offline vorbereiten“). |
| **Ein Foto liegt bei keiner Tour.** | Die Aufnahmezeit passt nicht (falsche Kamerauhr, Zeitzone). Im Tourdetail **Zeit per GPS prüfen**, oder auf der Fotos-Seite **Fotos zuordnen**. Fotos mehr als 10 km neben der Strecke werden nicht zugeordnet. |
| **Eine Reise fehlt.** | Reisen brauchen mindestens vier Tage weit weg von zu Hause. Prüfe den **Heimatort** (Verwaltung → Allgemein). Mit **＋ Mehrtagestour bilden …** oder **＋ Reise erstellen …** legst du eine von Hand an. |
| **Zepp-Import bricht ab.** | Der Token kann abgelaufen sein. In der Verwaltung unter „Zepp-Zugang / Token holen“ neu holen. Zepp und Komoot haben keine offizielle Schnittstelle. |
| **„Garmin-Konto: Nicht verfügbar“.** | Das Zusatzpaket fehlt. Nutze den Dateiweg (Kapitel 4). |
| **Statistik „Auswertung“ ist leer.** | Regionen, Gipfel oder Wetter müssen erst bestimmt werden (Knöpfe in den Bausteinen). Sie brauchen Internet. |
| **Pulszonen wirken falsch.** | Maximalpuls in der Verwaltung (Heimatort und Puls) eintragen. |
| **Das Teilen-Menü der Android-App fehlt in der Web-App.** | Installation als App braucht HTTPS. Siehe Kapitel 16. |
| **Ein Link zeigt „nicht mehr gültig“.** | Er ist abgelaufen oder widerrufen. Erzeuge einen neuen oder verlängere ihn unter „Laufzeit ändern …“. |
| **Eine Seite sieht nach dem Anpassen falsch aus.** | **Seite anpassen → Standard wiederherstellen**, oder eine andere Ansicht wählen. Alles auf einmal: **Ansichten → Alle Seiten auf Werkseinstellung zurücksetzen …** (13.7). |
| **Ein Baustein fehlt auf der Seite.** | **Seite anpassen → Baustein hinzufügen**: Entfernte Bausteine stehen oben als **Wieder hinzufügen** (13.2). |
| **Nach einem Update fehlt etwas.** | Browser-Seite neu laden (Strg+F5). Die App zwischenspeichert Seiten. |
| **„Die Sicherung kann nicht geschrieben werden …“ oder „Letzte Sicherung fehlgeschlagen“.** | Grund steht in der Meldung. Bei „Permission denied“: Ordnerrechte setzen (Kapitel 2, Betrieb). Dann **Erneut sichern** klicken (Leiste oder Verwaltung → Sicherung & Zugang). |
| **„… nicht möglich: Datei zu groß (höchstens N MB)“.** | Die Datei oder Anfrage überschreitet die Grenze des Servers (siehe 4.1). Kleinere Teile hochladen. |
| **Bei Ski bleibt es bei „Abfahrt 5“ und „L1“.** | Pistennamen kommen von OpenStreetMap. Ist der Schalter **Pistennamen aus OpenStreetMap laden** aus, der Dienst überlastet oder der Server ohne Netz, gelten die Nummern; die **Ursache** steht unter der Meldung. **Neu laden** versucht es später noch einmal (7.5b). Wo OpenStreetMap keine Piste kennt, bleibt es ebenfalls bei der Nummer. |
| **Die Android-App lässt sich nicht aktualisieren („App nicht installiert“).** | Stammt die installierte App aus der Zeit mit dem Debug-Schlüssel, passt das Signaturzertifikat nicht: einmal deinstallieren und neu installieren (Kapitel 16). |
| **Server nicht erreichbar.** | Läuft der Dienst? Beim Proxmox- oder Debian-Setup: `journalctl -u meine-touren -f`. Bei Docker: `docker compose logs`. |

### 18.4 Häufige Fragen

**Werden meine Touren bei Komoot, Zepp oder Strava verändert?** Nein. Es wird nie etwas dort gelöscht; Hochladen geschieht nur auf ausdrücklichen Wunsch.

**Kann ich Meine Touren ohne Internet benutzen?** Die Seiten und deine gespeicherten Strecken ja; Karten, Höhen, Wetter und Ortsnamen brauchen Internet. Mit „Für Offline vorbereiten“ speicherst du Touren samt Kartenkacheln auf dem Gerät.

**Wie viele Benutzer gibt es?** Beliebig viele; jeder hat eigene Daten. Betrachter sehen die Daten eines gewählten Benutzers nur lesend.

**Geht das Handbuch auch auf Englisch?** Die Oberfläche gibt es auf Deutsch, Englisch, Französisch und Spanisch; dieses Handbuch ist auf Deutsch.

**Wie lösche ich eine Tour?** Tour → **Bearbeiten → Tour löschen**. Sie wird nur aus Meine Touren entfernt, nie bei Komoot oder Zepp, und liegt danach 30 Tage unter „Zuletzt gelöscht“.

**Ich habe eine Tour aus Versehen gelöscht. Wie bekomme ich sie zurück?** Tippe direkt nach dem Löschen in der Meldung auf **Rückgängig**. Später: Verwaltung → Sicherung & Zugang → **Zuletzt gelöscht** → **Wiederherstellen** (innerhalb von 30 Tagen, siehe 15.6). Ist die Frist vorbei, hilft nur eine Sicherung ([15.6](#k15)).

**Wie ziehe ich auf einen neuen Server um?** Verwaltung → Sicherung & Zugang → **Umzugspaket erstellen**, auf dem neuen Server installieren, dann `meine-touren-restore <Paket>`.

[↑ Inhaltsverzeichnis](#inhalt)

---

<a id="k19"></a>

## 19. Datenschutz und Sicherheit

**Grundsatz:** Deine Daten liegen **lokal** bei dir. Es gibt keine Cloud und keinen Zwang, einen Dienst zu nutzen. Strecken, Fotos, Notizen und Datenbank liegen im Datenordner deiner Installation und sind Teil deiner Sicherung (Fotos und Routen separat sichern).

**Was ins Internet geht:**

* **Kartenkacheln** (OpenStreetMap u. a.), **Höhen- und Wetterdaten** (Open-Meteo) und **Ortsnamen** (Nominatim, Overpass). Dabei erfahren diese Dienste, welche Gegend du ansiehst. Beachte die Nutzungsrichtlinien.
* **Komoot, Zepp, Garmin, Strava** nur, wenn du sie einrichtest und nutzt. Hochgeladen wird nur auf ausdrücklichen Wunsch.
* **Tourplanung:** Nutzt du den öffentlichen BRouter (brouter.de), werden die Koordinaten der geplanten Punkte dorthin gesendet. Mit eigenem BRouter bleibt alles bei dir.
* **Update-Prüfung** fragt bei GitHub nach der neuesten Version.

**Schutz der App und der Seiten (in einfachen Worten):**

* **App-Funktionen nur für eigene Seiten:** In der Android-App können nur Seiten deines eigenen Servers die Funktionen der App benutzen (Kapitel 16). Fremde Inhalte können dort nicht eingebettet werden; der Server verbietet es ausdrücklich, und die App öffnet Links nur als Web-, Mail-, Telefon-, Karten- oder SMS-Link.
* **Größengrenzen:** Dateien, Bilder und Sicherungen haben eine Höchstgröße. Ist eine Datei größer, steht zum Beispiel „Datei-Import nicht möglich: Datei zu groß (höchstens 100 MB)“ ([Abschnitt 4.1](#k4)); sehr große Sicherungen gehören in den Sicherungsordner des Servers.

**Zugang schützen:**

* Schalte die **Benutzerverwaltung** ein (Kapitel 3), nutze lange, einmalige Passwörter und – wo möglich – die **Zwei-Faktor-Anmeldung**.
* Betreibe die App im Heimnetz oder hinter einem VPN. Für den Zugriff von unterwegs empfiehlt die README **Tailscale** (`tailscale serve`): Die Adresse ist nur für deine eigenen Geräte erreichbar, und es ist kein Router-Port offen. Das Zertifikat ist gültig, die App installierbar.
* **Tailscale Funnel** macht die Adresse für jeden im Internet erreichbar – nötig nur, wenn Empfänger ohne Tailscale einen Link öffnen sollen. Dann ist die **ganze Anmeldeseite öffentlich**. Schalte Funnel nur zeitweise ein, nutze starke Passwörter und halte die Software aktuell. Die Risiken stehen ausführlich in der [README](../README.md) (Abschnitt „Tailscale Funnel“).
* Öffne die App nie ungeschützt ins Internet; hinter einem Reverse-Proxy vertraut sie den `X-Forwarded-*`-Headern.

**Teilen mit Bedacht:**

* Tour-Links blenden standardmäßig Anfang und Ende (300 m) aus. Lass das so, wenn du von zu Hause startest.
* Wähle beim Teilen nur, was der Empfänger sehen soll; was du nicht wählst, verlässt den Server nicht.
* Widerrufe Links, die nicht mehr gebraucht werden (**Freigegebene Links**).
* Der **Live-Standort-Link** zeigt den zuletzt gemeldeten Punkt; er läuft nach der gewählten Zeit ab und lässt sich widerrufen.

**Sicherheitslücken melden:** Bitte nicht als öffentliches Issue, sondern auf GitHub im Reiter **Security → Report a vulnerability** (siehe `SECURITY.md`).

**Rechtliches:** Das Projekt steht in keiner Verbindung zu Komoot, Strava, Zepp/Huami, Garmin, Suunto, Proxmox oder community-scripts. Alle Marken gehören ihren Inhabern. Lizenz: MIT.

[↑ Inhaltsverzeichnis](#inhalt)

---

<a id="glossar"></a>

## 20. Glossar

| Begriff | Bedeutung |
|---|---|
| **Ansicht** | Eine gespeicherte Anordnung einer anpassbaren Seite (z. B. „Wandern“). |
| **Bewegungszeit** | Zeit einer Tour ohne Pausen (Halt ab 3 Minuten innerhalb von 25 m); nie länger als die Dauer. |
| **Exportieren** | Eine Datei aus Meine Touren erzeugen und speichern (GPX, PDF, Ansicht, Wanderführer). Daten aus einer Datei holen heißt **importieren**; „herunterladen“ nur für die fertige Sicherung des Servers. |
| **Höchster Punkt** | Größte Höhe einer Tour. |
| **Ø Tempo** | Durchschnittsgeschwindigkeit: Strecke geteilt durch die Bewegungszeit. |
| **Layoutcode** | Kurzer Text, der eine Ansicht beschreibt und sich per Nachricht weitergeben lässt (beginnt mit `MTA1.`). |
| **Bausteingruppe** | Mehrere Bausteine unter einer einklappbaren Überschrift mit eigenem Titel. |
| **Zeitraum der Seite** | Gemeinsamer Zeitraum für alle Bausteine der Übersicht mit Zeitbezug; die Leiste ist standardmäßig nicht sichtbar und lässt sich über Seite anpassen einschalten. |
| **Baustein** | Ein Teil einer Seite, den du verschieben, entfernen (und über „Baustein hinzufügen“ wieder hinzufügen), einklappen und in der Breite ändern kannst. |
| **BRouter** | Routing-Dienst für die Tourplanung. |
| **Abdeckung** | Anteil einer Buchtour in Prozent, dem eine eigene Tour folgt („deckt 78 % der Buchtour ab“); unter 85 % steht „nur teilweise“. |
| **Auswahlblatt** | Blatt am Handy mit Suchfeld statt der Systemliste, wenn eine Auswahl mehr als 8 Einträge hat. |
| **Eigene Kennzahl** | Ein von dir zusammengestellter Wert (z. B. Aufstieg je km). |
| **Buchtour** | Eine Tour aus einem Wanderführer (Buch), als GPX-Strecke hinterlegt; sie lässt sich als geplante Tour übernehmen. |
| **Erzählung** | Die Tour als Zeitleiste mit Start, Fotos und Ziel. |
| **FIT / GPX / TCX** | Dateiformate für aufgezeichnete Touren. |
| **Foto-Eingang** | Ordner, in dem abgelegte Fotos automatisch übernommen werden. |
| **Funnel** | Tailscale-Funktion, die die App im Internet öffentlich erreichbar macht. |
| **Heatmap** | Darstellung, wo (Karte) oder wann (Kalender) du am häufigsten unterwegs warst. |
| **Heimatort** | Ort, von dem aus Touren nicht als Reise zählen. |
| **Mehrtagestour** | Mehrere Touren mit Namen wie „… Tag 3“, zusammengefasst. |
| **Neuland** | Anteil einer Tour, der auf keiner früheren Tour lag. |
| **Perlenkette** | Ausrichten von Fotos: Ein Foto wird verschoben, die anderen folgen im Zeitabstand. |
| **Pulszonen (Z1–Z5)** | Bereiche der Herzfrequenz in Prozent des Maximalpulses. |
| **Reise** | Touren weit weg von zu Hause an mindestens vier Tagen am Stück – oder eine selbst erstellte Reise (Name, Zeitraum, gewählte Touren). |
| **Tournamen angleichen** | Gewanderte Touren bekommen den Titel der Buchtour, der sie folgen; mit Vorschau, Protokoll und „Rückgängig machen“. |
| **Tailscale / Tailnet** | Privates Netz deiner Geräte, über das du die App von unterwegs erreichst. |
| **Tourblatt / Reiseblatt** | Druckbare Seite einer Tour bzw. Reise (PDF). |
| **Zuletzt gelöscht** | Der Papierkorb für Touren (Verwaltung → Sicherung & Zugang): gelöschte Touren bleiben 30 Tage und lassen sich wiederherstellen. |
| **Umzugspaket** | Vollständige Sicherung samt Fotos und Schlüsseln für den Umzug auf einen neuen Server. |
| **Vorlage** | Fertige Anordnung einer Seite, die du als neue Ansicht übernehmen kannst. |
| **Wiederholungen bündeln** | Schalter der Tourenliste: mehrfach gegangene Strecken stehen als eine aufklappbare Zeile („4×“). |
| **Widerrufen** | Einen geteilten Link sofort ungültig machen. |

[↑ Inhaltsverzeichnis](#inhalt)
