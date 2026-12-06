"""Namen passend zur Sportart (3.105.4).

Eine Tour, die ohne eigenen Namen importiert wird, bekommt den Standardnamen `<Vorgabename der Sportart> TT.MM.JJJJ hh:mm` (gpxtools.convert; der Vorgabename je Sportart steht im
Katalog gpxtools.CATALOG, dritte Spalte – es gibt keine zweite Liste). Ändert man die Sportart (Gleitschirm statt Wanderung), passt der Name nicht mehr: dieses Modul erkennt den
automatischen Standardnamen und tauscht nur das Wort.

Regeln:
* Nur genau das Muster `<Wort> TT.MM.JJJJ hh:mm` mit einem Wort, das einmal ein Vorgabename war (heutiger Katalog, Rückfall-Sportarten, frühere Wörter der Kataloge 3.58.0/3.59.0).
  Jeder andere Name ist ein eigener Name und wird NIE angefasst.
* Nur lokale Touren (source == "local"). Komoot-Touren werden nicht umbenannt (Leitfaden: Komoot nur mit eigenem Schalter); dort bleibt der Vorschlag im Umbenennen-Dialog.
* Datum und Uhrzeit des Namens bleiben, wie sie sind (kein Neuberechnen)."""
import json
import re
import time

from . import db, gpxtools

MUSTER = re.compile(r"^(?P<wort>\S.*?) (?P<rest>\d{2}\.\d{2}\.\d{4} \d{2}:\d{2})$")

# Frühere Vorgabenamen, die der heutige Katalog nicht mehr kennt: Katalog bis 3.58.0 („MTB-Tour“), 3.59.0 (48 Aktivitäten, danach als Rückfall-Sportarten entfernt, gpxtools.RUECKFALL).
# Touren, die damals ohne eigenen Namen importiert wurden, tragen diese Wörter noch.
FRUEHER = {
    "mtb": "MTB-Tour", "e_mtb": "E-MTB-Tour", "dogwalk": "Gassirunde", "orienteering": "Orientierungslauf", "commute": "Radpendeln", "cyclocross": "Cyclocross", "bmx": "BMX",
    "sled": "Rodeltour", "iceskate": "Eislaufen", "snowmobile": "Schneemobil-Tour", "swim": "Schwimmen", "snorkel": "Schnorcheln", "sup": "SUP-Tour", "sailing": "Segeltour",
    "waterski": "Wasserski", "surf": "Wellenreiten", "kitesurf": "Kitesurfen", "wakesurf": "Wakesurfen", "fishing": "Angeln", "hunting": "Jagd", "archery": "Bogenschießen",
    "golf": "Golfrunde", "atv": "Quad-Tour", "motorbike": "Motorradtour",
}
ALLE = set(gpxtools.LABEL.values()) | set(gpxtools.NAME_RAW.values()) | set(FRUEHER.values())


def wort(sport):
    """Vorgabename einer Tour dieser Sportart (Katalog; Rückfall-Sportarten über ihren Rückfall, Unbekanntes „Tour“)."""
    return gpxtools.LABEL.get(gpxtools.norm(sport)[0], "Tour")


def woerter(sport):
    """Alle Wörter, die der automatische Standardname einer Tour dieser Sportart je trug: heutiger Vorgabename, Name bei Schneeschuh, frühere Wörter."""
    s = str(sport or "")
    n = gpxtools.norm(s)[0]
    out = {wort(s)}
    out |= {gpxtools.NAME_RAW[k] for k in (s, n) if k in gpxtools.NAME_RAW}
    out |= {FRUEHER[k] for k in (s, n) if k in FRUEHER}
    return out


def zerlege(name):
    """(Wort, „TT.MM.JJJJ hh:mm“) eines automatischen Standardnamens, sonst None (eigener Name)."""
    m = MUSTER.match(str(name or ""))
    if not m or m["wort"] not in ALLE:
        return None
    return m["wort"], m["rest"]


def vorschlag(name, sport):
    """Standardname mit dem Wort der Sportart `sport` (gleiches Datum und Uhrzeit); None, wenn der Name ein eigener ist, schon passt oder nichts zu ändern ist."""
    z = zerlege(name)
    if not z or z[0] in woerter(sport):
        return None
    return f"{wort(sport)} {z[1]}"


def neuer_name(name, alt_sport, neu_sport):
    """Beim Wechsel der Sportart: der neue Standardname, wenn die Tour noch den Standardnamen der ALTEN Sportart trägt, sonst None."""
    z = zerlege(name)
    if not z or z[0] not in woerter(alt_sport):
        return None
    neu = f"{wort(neu_sport)} {z[1]}"
    return None if neu == name else neu


def nach_wechsel(tid, alt_sport, neu_sport):
    """Nach „Sportart ändern“ (einzeln, „Läufe von der Uhr“): trägt eine LOKALE Tour noch den Standardnamen der alten Sportart, wird er an die neue angepasst.
    -> {"alt", "neu"} oder None (eigener Name, Komoot-Tour, nichts zu ändern)."""
    t = db.one("SELECT name, source FROM tours WHERE id=?", (str(tid),))
    if not t or t["source"] != "local":
        return None
    neu = neuer_name(t["name"], alt_sport, neu_sport)
    if not neu:
        return None
    db.execute("UPDATE tours SET name=? WHERE id=?", (neu, str(tid)))
    return {"alt": t["name"], "neu": neu}


# ------------------------------------------------------------------------------------------------ Datenpflege (Erweiterung von „Noch mit Standardname“)
def unpassend(tours):
    """Touren, deren Name genau dem Standardmuster mit dem Wort einer ANDEREN Sportart entspricht: [(Tour, neuer Name)], neueste zuerst wie `tours`. Lokale und Komoot-Touren
    (die Aufrufer trennen sie nach `source`)."""
    out = []
    for t in tours:
        v = vorschlag(t["name"], t["sport"])
        if v:
            out.append((t, v))
    return out


def lauf_merken(batch, tid, alt, neu):
    db.execute("INSERT OR REPLACE INTO datenpflege_lauf(batch_id,tour_id,kind,ts,fix_ts,n_pos,n_alt,sig,state) VALUES(?,?,?,?,?,?,?,?,'done')",
               (batch, tid, "namen_sport", int(time.time()), None, 0, 0, json.dumps({"alt": alt, "neu": neu}, ensure_ascii=False)))


def anpassen(tid, batch):
    """Name EINER lokalen Tour an ihre Sportart anpassen (Datenpflege). -> {"ok": True, "alt", "neu"} oder {"ok": False, "grund": ...}; merkt den Lauf für „Rückgängig machen“.
    Gründe: "nicht_gefunden", "komoot" (Komoot-Tour: nicht automatisch), "eigener_name" (inzwischen anders benannt oder passt schon)."""
    t = db.one("SELECT name, sport, source FROM tours WHERE id=?", (str(tid),))
    if not t:
        return {"ok": False, "grund": "nicht_gefunden"}
    if t["source"] != "local":
        return {"ok": False, "grund": "komoot"}
    neu = vorschlag(t["name"], t["sport"])
    if not neu:
        return {"ok": False, "grund": "eigener_name"}
    db.execute("UPDATE tours SET name=? WHERE id=?", (neu, str(tid)))
    lauf_merken(batch, str(tid), t["name"], neu)
    return {"ok": True, "alt": t["name"], "neu": neu}
