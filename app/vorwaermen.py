"""3.80.0: Vorwärmen der Statistik-/Auswertungsseiten.

Die teuren Auswertungen (Tempo nach Steigung, Pulszonen, Gesamtkarte, Neuland, Wiederholungen, Wanderführer-Abgleich, höchste Punkte) werden im Hintergrund vorgerechnet und stehen
dann in ihren Zwischenspeichern (memo.cached bzw. Dateien je Tour im Cache-Ordner), sodass die Seiten sofort öffnen:
  - nach dem Start und danach alle 3 Stunden (main._warm_all),
  - beim Laden der Tourenliste (auch nach einer Synchronisation), aber nur, wenn sich der Datenstand seit dem letzten Vorwärmen geändert hat.
Datenstand = memo._sig() (Datenbank und Streckenordner) plus der Ordner mit den Trackdateien. Ändert sich eine Tour oder eine Einstellung, ändert sich der Stand und
die Zwischenspeicher rechnen beim nächsten Aufruf bzw. beim nächsten Vorwärmen neu. Höchstens ein Faden je Benutzer; Fehler werden verschluckt."""
import os
import threading

from . import config, ctx, db, memo, speicher

_WARM = {}          # Benutzer -> Faden
_DONE = {}          # Benutzer -> Datenstand des letzten vollständigen Vorwärmens
_SERIAL = threading.Lock()   # 3.81.2: nie zwei Vorwärm-Läufe gleichzeitig (auch nicht für verschiedene Benutzer): jede Auswertung hält große Zwischenergebnisse im Speicher
BUDGET_S = 600.0    # so lange darf das Vorwärmen an noch nicht berechneten Touren (Tempo) rechnen


def aktiv():
    """3.81.2: Soll im Hintergrund vorgerechnet werden? Nicht bei MT_NO_WARM=1 und nicht, wenn es in Verwaltung → Allgemein → „Statistiken vorrechnen“ ausgeschaltet ist."""
    if os.environ.get("MT_NO_WARM") == "1":
        return False
    try:
        return db.get("vorrechnen") != "0"
    except Exception:  # noqa
        return True


def erlaubt():
    """Für die Fäden beim Laden der Tourenliste (warm_repeats, warm_guides): Einstellung „Statistiken vorrechnen“ an und genug freier Speicher."""
    try:
        if db.get("vorrechnen") == "0":
            return False
    except Exception:  # noqa
        pass
    return not speicher.knapp()


def stand():
    """Datenstand für das Vorwärmen (ändert sich bei jeder Änderung an Datenbank, Strecken oder Trackdateien)."""
    try:
        t = config.TRACK_DIR.stat().st_mtime_ns
    except OSError:
        t = None
    return (str(config.DB_PATH), memo._sig(), t)


def _schritte():
    from . import bewegung, extras, more, more2, puls, routes, steigung, wiederholungen
    return (
        ("bewegung", lambda: bewegung.warm(BUDGET_S)),
        ("tempo", lambda: steigung.stats(None, budget_s=BUDGET_S)),
        ("puls", puls.api_hr_stats),
        ("hoechste", extras.api_altitude),
        ("karte", routes.overview_bytes),
        ("neuland", more2.api_newground),
        ("wiederholungen", wiederholungen.api_repeats),
        ("wanderfuehrer", more.api_guides_progress),
    )


def warm_now():
    """Alle Schritte nacheinander im aktuellen Benutzer rechnen. -> {Schritt: Sekunden oder None bei Fehler bzw. übersprungen}. Die Fehler eines Schritts stoppen die anderen nicht.
    3.81.2: höchstens ein Lauf zugleich (weitere warten); ist der freie Speicher knapp, werden die übrigen Schritte übersprungen (None); danach wird der Speicher aufgeräumt."""
    import time
    with _SERIAL:
        st = stand()
        res = {}
        for name, f in _schritte():
            if speicher.knapp():
                res[name] = None
                continue
            t0 = time.time()
            try:
                f()
                res[name] = round(time.time() - t0, 3)
            except Exception:  # noqa
                res[name] = None
            speicher.aufraeumen()
        if all(v is not None for v in res.values()):
            _DONE[ctx.uid()] = st
        return res


def warm_stats(force=False):
    """Im Hintergrund vorwärmen (Aufruf beim Laden der Tourenliste). Kein neuer Faden, wenn einer läuft oder der Datenstand seit dem letzten Vorwärmen gleich ist.
    Bei MT_NO_WARM=1 (Tests) passiert nichts, außer mit force. -> der Faden oder None."""
    if os.environ.get("MT_NO_WARM") == "1" and not force:
        return None
    if not force and (not aktiv() or speicher.knapp()):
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
