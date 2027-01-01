"""3.140.0: Wanderführer, die nicht weitergegeben werden dürfen.

* Jedes Buch mit dem Wort „Rother“ im Namen ist von selbst gesperrt (auch nach Löschen und neuem Import).
* Jedes andere Buch lässt sich einmalig sperren. Zurücknehmen lässt sich das in der App nicht: Es gibt keinen Endpunkt dafür, und die Zeile in `guide_lock`
  wird nie gelöscht (auch nicht mit dem Buch). Sie liegt in der Datenbank und damit in jeder vollen Sicherung.

Gesperrt heißt: nicht in der Wanderführer-Datei und keine Buchbeschreibung in PDFs. Ansehen, Planen und Sicherungen bleiben. Kein Kopierschutz."""
import re
import time

from . import db

_VERLAG = re.compile(r"(?<![^\W\d_])rother(?![^\W\d_])", re.IGNORECASE)


def schluessel(name):
    return re.sub(r"\s+", " ", str(name or "")).strip().casefold()


def verlag(name):
    return bool(_VERLAG.search(str(name or "")))


def liste():
    return {r["k"] for r in db.query("SELECT k FROM guide_lock")}


def gesperrt(name, hand=None):
    return verlag(name) or schluessel(name) in (liste() if hand is None else hand)


def sperre(name):
    db.execute("INSERT OR IGNORE INTO guide_lock(k, ts) VALUES(?,?)", (schluessel(name), int(time.time())))
