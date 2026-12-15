# Hinweise für die Weiterentwicklung (Meine Touren)

- **Tests (Testauswahl):** CI und „Veröffentlichen“ führen nur die zur Änderung passenden Tests aus (`tools/testauswahl.py`, Zuordnung in `tests/testkarte.json`), den vollen Lauf monatlich und auf Abruf. Regel: **neue Tests in die Testkarte aufnehmen** (oder so benennen, dass der Namensstamm passt); fehlt eine Zuordnung, läuft sicherheitshalber alles. Neue gemeinsam genutzte Dateien unter `kern` eintragen. Details: `tests/README.md`, Abschnitt „Testauswahl“.
- Reine Test-/CI-Änderungen brauchen keinen Versionssprung („Veröffentlichen“ bricht nur ab, wenn `v<Version>` schon existiert).
