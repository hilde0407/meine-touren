"""3.80.0: Vorwärmen der Statistik-/Auswertungsseiten.

Die teuren Auswertungen (Tempo nach Steigung, Pulszonen, Gesamtkarte, Neuland, Wiederholungen, Wanderführer-Abgleich, höchste Punkte) werden im Hintergrund vorgerechnet und stehen
dann in ihren Zwischenspeichern (memo.cached bzw. Dateien je Tour im Cache-Ordner), sodass die Seiten sofort öffnen:
  - nach dem Start und danach alle 3 Stunden (main._warm_all),
  - beim Laden der Tourenliste (auch nach einer Synchronisation), aber nur, wenn sich der Datenstand seit dem letzten Vorwärmen geändert hat.
Datenstand = memo._sig() (Datenbank und Streckenordner) plus der Ordner mit den Trackdateien. Ändert sich eine Tour oder eine Einstellung, ändert sich der Stand und
die Zwischenspeicher rechnen beim nächsten Aufruf bzw. beim nächsten Vorwärmen neu. Höchstens ein Faden je Benutzer; Fehler werden verschluckt."""
import os
import threading

from . import config, ctx, memo

_WARM = {}          # Benutzer -> Faden
_DONE = {}          # Benutzer -> Datenstand des letzten vollständigen Vorwärmens
BUDGET_S = 600.0    # so lange darf das Vorwärmen an noch nicht berechneten Touren (Tempo) rechnen


def stand():
    """Datenstand für das Vorwärmen (ändert sich bei jeder Änderung an Datenbank, Strecken oder Trackdateien)."""
    try:
        t = config.TRACK_DIR.stat().st_mtime_ns
    except OSError:
        t = None
    return (str(config.DB_PATH), memo._sig(), t)


def _schritte():
    from . import extras, more, more2, puls, routes, steigung, wiederholungen
    return (
        ("tempo", lambda: steigung.stats(None, budget_s=BUDGET_S)),
        ("puls", puls.api_hr_stats),
        ("hoechste", extras.api_altitude),
        ("karte", routes.overview_bytes),
        ("neuland", more2.api_newground),
        ("wiederholungen", wiederholungen.api_repeats),
        ("wanderfuehrer", more.api_guides_progress),
    )


def warm_now():
    """Alle Schritte nacheinander im aktuellen Benutzer rechnen. -> {Schritt: Sekunden oder None bei Fehler}. Die Fehler eines Schritts stoppen die anderen nicht."""
    import time
    st = stand()
    res = {}
    for name, f in _schritte():
        t0 = time.time()
        try:
            f()
            res[name] = round(time.time() - t0, 3)
        except Exception:  # noqa
            res[name] = None
    if all(v is not None for v in res.values()):
        _DONE[ctx.uid()] = st
    return res


def warm_stats(force=False):
    """Im Hintergrund vorwärmen (Aufruf beim Laden der Tourenliste). Kein neuer Faden, wenn einer läuft oder der Datenstand seit dem letzten Vorwärmen gleich ist.
    Bei MT_NO_WARM=1 (Tests) passiert nichts, außer mit force. -> der Faden oder None."""
    if os.environ.get("MT_NO_WARM") == "1" and not force:
        return None
    uid = ctx.uid()
    if not force and _DONE.get(uid) == stand():
        return None
    old = _WARM.get(uid)
    if old is not None and old.is_alive():
        return None

    def run():
        try:
            with ctx.as_user(uid):
                warm_now()
        except Exception:  # noqa
            pass
    _WARM[uid] = th = threading.Thread(target=run, daemon=True)
    th.start()
    return th
