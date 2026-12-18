"""3.115.1: Bewegungszeit je Tour und das eine Ø Tempo (Strecke durch Bewegungszeit).

Ø Tempo heißt in Meine Touren überall Strecke geteilt durch die BEWEGUNGSZEIT (wie im Tourentagebuch), nie durch die Gesamtdauer.
Die Bewegungszeit einer Tour ist die Zeit der Aufzeichnung ohne ihre Pausen; eine Pause ist ein Halt von mindestens 3 Minuten innerhalb von 25 m
(dieselbe Regel wie die Karte „Analyse“ der Tourseite, `analyse()` in js/08-analyse.js; die Zahlen beider sind gleich). Die Bewegungszeit ist nie länger
als die gespeicherte Dauer; ist die Zeit der Strecke kürzer als die halbe gespeicherte Dauer (Zeitstempel passen nicht zur Tour), gibt es keine und es gilt die Dauer.

Gerechnet wird aus der Strecke (Punkte [lat, lng, Höhe, Zeit in ms]; lokale GPX in voller Auflösung, sonst der Routen-Zwischenspeicher). Das Ergebnis liegt je Tour
als Zwischenspeicher in cache/bewegung/<id>.json und gilt nur, solange die Quelldatei gleich bleibt (Änderungszeit + Größe). Gespeichert wird nichts in der Datenbank:
die Dauer der Tour bleibt unverändert.

Fehlt die Bewegungszeit (keine Strecke, keine Zeitstempel, noch nicht berechnet), gilt die gespeicherte Dauer – ohne anderen Namen: Der Wert heißt dann trotzdem Ø Tempo.
Das ist der einzige Rückfall; er gilt für Touren ohne Zeitstempel in der Strecke (z. B. von Hand angelegt oder nur mit Dauer importiert), dort sind Bewegungszeit und Dauer nicht zu trennen.
Alle Auswertungen mit Tempo (Tourseite, Tourblatt, PDF, Bausteine, Statistik, Ähnliche Touren, Rückblick, Bestwerte, Rekorde, eigene Kennzahl) nehmen `stunden()` bzw. `tempo_kmh()`."""
import json
import math
import time

from . import config, routes, tracks, trackfix

ALGO = 1                       # Version der Rechenvorschrift: bei Änderung werden alle Zwischenwerte ungültig
PAUSE_S = 180                  # ein Halt ab 3 Minuten ist eine Pause
PAUSE_RADIUS_M = 25            # … innerhalb dieses Umkreises um den Haltepunkt
MIN_ANTEIL = 0.5               # die Zeit der Strecke muss mindestens so viel der gespeicherten Dauer ausmachen, sonst gilt die Dauer
BUDGET_S = 6.0                 # so lange rechnet ein Aufruf höchstens an noch nicht berechneten Touren
_MEM = {}                      # (Zwischenspeicher-Ordner, Tour) -> (Signatur, Ergebnis): spart das Lesen der Dateien


def _hav(a, b):
    return trackfix.hav(a, b)


def pausen(pts):
    """Punkte [lat, lng, alt, t_ms] -> (Gesamtzeit s, Pausenzeit s) oder None ohne Zeitstempel an Anfang und Ende (gleiche Regel wie analyse() in js/08-analyse.js)."""
    n = len(pts or [])
    if n < 2 or len(pts[0]) < 4 or len(pts[-1]) < 4 or pts[0][3] is None or pts[-1][3] is None:
        return None
    try:
        total = (float(pts[-1][3]) - float(pts[0][3])) / 1000.0
    except (TypeError, ValueError):
        return None
    if not math.isfinite(total) or total <= 0:
        return None
    for k in range(1, n):                                  # 3.125.0: die Zeit über eine Lücke (entferntes Stück) gehört nicht zur Tour
        if len(pts[k]) > 4 and pts[k][4] == 1 and pts[k][3] is not None and pts[k - 1][3] is not None:
            total -= (float(pts[k][3]) - float(pts[k - 1][3])) / 1000.0
    if total <= 0:
        return None
    paused, i = 0.0, 0
    while i < n - 1:
        j = i + 1
        while j < n and _hav(pts[i], pts[j]) < PAUSE_RADIUS_M:
            j += 1
        try:
            dur = (float(pts[j - 1][3]) - float(pts[i][3])) / 1000.0
        except (TypeError, ValueError, IndexError):
            dur = float("nan")
        if dur >= PAUSE_S and j - 1 > i:
            paused += dur
            i = j
        else:
            i += 1
    return total, min(paused, total)


def _source(tid):
    f = tracks.gpx_file(tid)
    if f.exists():
        return f
    r = routes.path_full(tid)
    return r if r.exists() else None


def _sig(src):
    s = src.stat()
    return [src.suffix, s.st_mtime_ns, s.st_size]


def cache_path(tid):
    return config.CACHE_DIR / "bewegung" / f"{tid}.json"


def of(tid, allow_compute=True):
    """{"total_s", "pause_s"} (Strecke mit Zeit), {"status": "keine_zeit"|"keine_strecke"} oder None (noch nicht berechnet und Rechnen nicht erlaubt)."""
    tid = str(tid)
    src = _source(tid)
    if src is None:
        return {"status": "keine_strecke"}
    sig = _sig(src)
    key = (str(config.CACHE_DIR), tid)
    m = _MEM.get(key)
    if m and m[0] == sig:
        return m[1]
    cp = cache_path(tid)
    try:
        c = json.loads(cp.read_text(encoding="utf-8"))
        if c.get("algo") == ALGO and c.get("sig") == sig and isinstance(c.get("res"), dict):
            _MEM[key] = (sig, c["res"])
            return c["res"]
    except (OSError, ValueError):
        pass
    if not allow_compute:
        return None
    try:
        pts = trackfix._load(tid)
    except Exception:  # noqa
        pts = None
    r = pausen(pts)
    res = {"status": "keine_zeit"} if r is None else {"total_s": round(r[0], 1), "pause_s": round(r[1], 1)}
    try:
        cp.parent.mkdir(parents=True, exist_ok=True)
        tmp = cp.with_name(cp.name + ".tmp")
        tmp.write_text(json.dumps({"algo": ALGO, "sig": sig, "res": res}, separators=(",", ":")), encoding="utf-8")
        tmp.replace(cp)
    except OSError:
        pass
    _MEM[key] = (sig, res)
    return res


def moving_s(tid, dur_s=None, allow_compute=True):
    """Bewegungszeit in Sekunden (nie länger als dur_s, wenn bekannt) oder None, wenn es keine gibt (dann gilt die Dauer)."""
    r = of(tid, allow_compute)
    if not r or r.get("total_s") is None:
        return None
    m = r["total_s"] - r["pause_s"]
    if dur_s is not None and dur_s > 0:
        if r["total_s"] < MIN_ANTEIL * float(dur_s):
            return None                                   # Zeitstempel passen nicht zur gespeicherten Dauer (z. B. nachträglich gestreckt): keine verlässliche Bewegungszeit
        m = min(m, float(dur_s))
    return round(m) if m > 0 else None


def fill(rows, budget_s=BUDGET_S):
    """Setzt in jeder Zeile (dict mit id, dur_s) „mv_s“: Bewegungszeit in Sekunden oder None. Nur aus Zwischenspeichern; noch nicht berechnete Touren
    werden innerhalb von budget_s berechnet (danach bleibt mv_s None = es gilt die Dauer, der Rest kommt beim Vorwärmen). Gibt die Zeilen zurück."""
    end = time.monotonic() + budget_s
    for r in rows:
        try:
            d = r.get("dur_s")
            r["mv_s"] = moving_s(r["id"], d, allow_compute=time.monotonic() < end)
        except Exception:  # noqa
            r["mv_s"] = None
    return rows


def stunden(r):
    """Stunden für ein Tempo: Bewegungszeit (mv_s), sonst die gespeicherte Dauer; 0, wenn beides fehlt."""
    s = r.get("mv_s")
    if not s or s <= 0:
        s = r.get("dur_s") or 0
    return s / 3600.0


def tempo_kmh(r):
    """Ø Tempo einer Tour in km/h = Strecke durch Bewegungszeit (Rückfall: Dauer); None ohne Strecke oder Zeit."""
    h = stunden(r)
    d = r.get("dist_m")
    return d / 1000.0 / h if d and h > 0 else None


def warm(budget_s=600.0):
    """Für das Vorwärmen: Bewegungszeit aller Touren in die Zwischenspeicher rechnen."""
    from . import db
    end = time.monotonic() + budget_s
    n = 0
    for r in db.query("SELECT id FROM tours WHERE start_ts IS NOT NULL"):
        if time.monotonic() >= end:
            break
        of(r["id"], True)
        n += 1
    return n
