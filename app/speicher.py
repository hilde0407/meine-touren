"""3.81.2: Arbeitsspeicher der App und des Containers (cgroup bzw. /proc/meminfo).

Dient (1) der Anzeige in Verwaltung → Allgemein → Zustand und (2) dem Vorwärmen: ist der freie Speicher knapp, wird nicht vorgerechnet
(lieber eine Auswertung beim Öffnen als ein Server, der in den Swap läuft). Alle Abfragen sind billig und fangen Fehler ab (Windows/macOS: None)."""
import gc
import os

MIN_FREI_MB = 300          # darunter wird nicht vorgerechnet ...
MIN_FREI_ANTEIL = 0.15     # ... ebenso unter 15 % des Limits
WARN_ANTEIL = 0.75         # Warnzeichen in der Verwaltung ab 75 % des Limits


def _zahl(path):
    try:
        t = open(path, encoding="ascii").read().strip()
        return None if t == "max" else int(t)
    except (OSError, ValueError):
        return None


def _meminfo():
    d = {}
    try:
        for line in open("/proc/meminfo", encoding="ascii"):
            k, _, v = line.partition(":")
            d[k] = int(v.split()[0]) * 1024
    except (OSError, ValueError, IndexError):
        pass
    return d


def rss_mb():
    """Arbeitsspeicher (RSS) dieses Prozesses in MB, sonst None."""
    try:
        for line in open("/proc/self/status", encoding="ascii"):
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) / 1024
    except (OSError, ValueError, IndexError):
        pass
    return None


def limit_mb():
    """Obergrenze in MB: das kleinere von Containerlimit (cgroup) und Gesamtspeicher; None, wenn unbekannt."""
    cands = []
    mt = _meminfo().get("MemTotal")
    if mt:
        cands.append(mt)
    for f in ("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory/memory.limit_in_bytes"):
        v = _zahl(f)
        if v and v < (1 << 50):
            cands.append(v)
    return min(cands) / 1048576 if cands else None


def frei_mb():
    """Noch verfügbarer Speicher in MB (MemAvailable bzw. Limit minus Verbrauch der cgroup, ohne Dateipuffer); None, wenn unbekannt."""
    cands = []
    ma = _meminfo().get("MemAvailable")
    if ma is not None:
        cands.append(ma)
    mx, cur = _zahl("/sys/fs/cgroup/memory.max"), _zahl("/sys/fs/cgroup/memory.current")
    if mx and cur is not None and mx < (1 << 50):
        datei = 0
        try:
            for line in open("/sys/fs/cgroup/memory.stat", encoding="ascii"):
                if line.startswith(("inactive_file ", "active_file ")):
                    datei += int(line.split()[1])
        except (OSError, ValueError):
            pass
        cands.append(mx - max(0, cur - datei))
    return min(cands) / 1048576 if cands else None


def knapp():
    """True, wenn zu wenig Speicher frei ist, um Auswertungen im Hintergrund vorzurechnen (unbekannt = nicht knapp)."""
    try:
        env = os.environ.get("MT_WARM_MIN_MB")
        mn = float(env) if env else MIN_FREI_MB
    except ValueError:
        mn = MIN_FREI_MB
    fr = frei_mb()
    if fr is None:
        return False
    lim = limit_mb()
    return fr < mn or (lim is not None and fr < lim * MIN_FREI_ANTEIL and not os.environ.get("MT_WARM_MIN_MB"))


def aufraeumen():
    """Nach einer großen Rechnung: Python-Müll einsammeln und freie Seiten an das System zurückgeben (glibc)."""
    gc.collect()
    try:
        import ctypes
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except Exception:  # noqa
        pass


def status():
    """{"rss_mb", "limit_mb", "anteil", "warn"} für die Anzeige."""
    r, lim = rss_mb(), limit_mb()
    an = (r / lim) if r is not None and lim else None
    return {"rss_mb": r, "limit_mb": lim, "frei_mb": frei_mb(), "anteil": an, "warn": bool(an is not None and an >= WARN_ANTEIL)}
