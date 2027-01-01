import sqlite3
import threading
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

from . import config

_lock = threading.RLock()          # nur zum Öffnen/Schließen von Verbindungen
_conns = {}
_plocks = {}                       # je Datenbank (= je Benutzer) eigene Sperre: Benutzer bremsen sich nicht gegenseitig aus
_datei = ContextVar("mt_db_datei", default=None)   # 3.40.0: Abfragen dieses Aufrufs an eine andere Datei richten (Vorprüfung einer Sicherung an einer Kopie)


def pfad():
    """Datenbankdatei, mit der der laufende Aufruf arbeitet: die des Benutzers, außer innerhalb von andere_datei()."""
    return _datei.get() or config.DB_PATH


@contextmanager
def andere_datei(path):
    """Alle db-Aufrufe innerhalb des Blocks gehen an `path` statt an die Datenbank des Benutzers (nur dieser Aufruf/Thread, andere Anfragen merken nichts davon).
    Beim Öffnen läuft dieselbe Umstellung auf das aktuelle Schema wie bei der echten Datenbank. Danach wird die Verbindung wieder geschlossen."""
    path = Path(path)
    tok = _datei.set(path)
    try:
        yield path
    finally:
        _datei.reset(tok)
        close(path)


def _plock(path):
    with _lock:
        return _plocks.setdefault(path, threading.RLock())

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS workouts (
  trackid INTEGER PRIMARY KEY, start_ts INTEGER, end_ts INTEGER, ztype INTEGER, sport TEXT,
  dist_m REAL, dur_s INTEGER, gpx_path TEXT, status TEXT, komoot_id TEXT, message TEXT, updated INTEGER);
CREATE TABLE IF NOT EXISTS tours (
  id TEXT PRIMARY KEY, name TEXT, sport TEXT, start_ts INTEGER, end_ts INTEGER,
  dist_m REAL, dur_s REAL, up_m REAL, down_m REAL, lat REAL, lng REAL, status TEXT);
CREATE TABLE IF NOT EXISTS photos (
  id INTEGER PRIMARY KEY AUTOINCREMENT, path TEXT UNIQUE, mtime REAL, size INTEGER,
  taken_ts INTEGER, lat REAL, lng REAL, tour_id TEXT);
CREATE TABLE IF NOT EXISTS elev_fix (id TEXT PRIMARY KEY, orig_up REAL, orig_down REAL, up_m REAL, down_m REAL, ts INTEGER);
CREATE TABLE IF NOT EXISTS track_fix (id TEXT PRIMARY KEY, orig_dist REAL, orig_dur REAL, dist REAL, dur REAL, removed INTEGER, excluded INTEGER, ts INTEGER, orig_end INTEGER, orig_start INTEGER);
CREATE TABLE IF NOT EXISTS tour_geo (id TEXT PRIMARY KEY, country TEXT, state TEXT, county TEXT, place TEXT, ts INTEGER);
CREATE TABLE IF NOT EXISTS guide_tours (id INTEGER PRIMARY KEY AUTOINCREMENT, book TEXT, title TEXT, pts TEXT);
CREATE TABLE IF NOT EXISTS tour_peak (id TEXT PRIMARY KEY, name TEXT, alt REAL, lat REAL, lng REAL);
CREATE TABLE IF NOT EXISTS tour_tags (id TEXT, tag TEXT, PRIMARY KEY(id,tag));
CREATE TABLE IF NOT EXISTS shares (token TEXT PRIMARY KEY, tour_id TEXT, photos INTEGER, trim INTEGER, ts INTEGER);
CREATE TABLE IF NOT EXISTS geocache (k TEXT PRIMARY KEY, name TEXT, ts INTEGER);
CREATE TABLE IF NOT EXISTS weather (id TEXT PRIMARY KEY, js TEXT, ts INTEGER);
CREATE TABLE IF NOT EXISTS tour_notes (id TEXT PRIMARY KEY, note TEXT);
CREATE TABLE IF NOT EXISTS goals (id INTEGER PRIMARY KEY AUTOINCREMENT, year INTEGER, sport TEXT, metric TEXT, target REAL);
CREATE TABLE IF NOT EXISTS tour_uploads (tour_id TEXT, portal TEXT, remote_id TEXT, status TEXT, msg TEXT, ts INTEGER, PRIMARY KEY(tour_id,portal));
CREATE TABLE IF NOT EXISTS tour_names (id TEXT PRIMARY KEY, name TEXT, orig TEXT);
CREATE INDEX IF NOT EXISTS photos_taken ON photos(taken_ts);
CREATE INDEX IF NOT EXISTS photos_tour ON photos(tour_id);
CREATE INDEX IF NOT EXISTS tours_start ON tours(start_ts);
"""


def migrate(conn):
    """Schema anlegen bzw. auf den aktuellen Stand bringen (nur ergänzend: neue Tabellen und Spalten). Läuft bei jedem ersten Öffnen einer Datenbank."""
    conn.executescript(SCHEMA)
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(photos)")}
    if "offset_s" not in cols:
        conn.execute("ALTER TABLE photos ADD COLUMN offset_s INTEGER DEFAULT 0")
    tcols = {r["name"] for r in conn.execute("PRAGMA table_info(tours)")}
    if "source" not in tcols:
        conn.execute("ALTER TABLE tours ADD COLUMN source TEXT DEFAULT 'komoot'")
    if "manual" not in cols:
        conn.execute("ALTER TABLE photos ADD COLUMN manual INTEGER DEFAULT 0")
    if "fp" not in cols:
        conn.execute("ALTER TABLE photos ADD COLUMN fp TEXT")            # Bild-Fingerabdruck (dHash) gegen Doppelte
    if "dated" not in cols:
        conn.execute("ALTER TABLE photos ADD COLUMN dated INTEGER")      # 1 = Aufnahmezeit aus EXIF, 0 = nur Dateidatum, NULL = noch nicht geprüft
    if "rating" not in cols:
        conn.execute("ALTER TABLE photos ADD COLUMN rating INTEGER")     # Sternebewertung (Lightroom/XMP) 0–5, -1 = abgelehnt, NULL = noch nicht gelesen
    if "sharp" not in cols:
        conn.execute("ALTER TABLE photos ADD COLUMN sharp REAL")         # Schärfemaß (Kantenvarianz), NULL = noch nicht berechnet
    scols = {r["name"] for r in conn.execute("PRAGMA table_info(shares)")}
    for c, d in (("exp", "INTEGER"), ("views", "INTEGER DEFAULT 0"), ("best", "INTEGER DEFAULT 0"), ("comments", "INTEGER DEFAULT 0"), ("blocks", "TEXT"), ("names", "INTEGER DEFAULT 0"), ("pw", "TEXT")):      # 3.131.0: pw = Kennwort des Links (scrypt), NULL = ohne
        if c not in scols:
            conn.execute(f"ALTER TABLE shares ADD COLUMN {c} {d}")      # Ablaufzeit (NULL = unbegrenzt), Aufrufe, nur die besten N Fotos (0 = alle), blocks = gewählte Inhalte der öffentlichen Seite (NULL = bisheriger Umfang), names = 1: Diashow-Link zeigt Tournamen (ab 3.31.1, nur neu angelegte Links)
    if "orig_end" not in {r["name"] for r in conn.execute("PRAGMA table_info(track_fix)")}:
        conn.execute("ALTER TABLE track_fix ADD COLUMN orig_end INTEGER")        # ursprüngliches Tourende (Dauerkorrektur)
    if "orig_start" not in {r["name"] for r in conn.execute("PRAGMA table_info(track_fix)")}:
        conn.execute("ALTER TABLE track_fix ADD COLUMN orig_start INTEGER")
    for col, typ in (("orig_up", "REAL"), ("orig_down", "REAL"), ("mode", "TEXT"), ("alt_n", "INTEGER"), ("rm_n", "INTEGER"), ("up", "REAL"), ("down", "REAL"), ("cuts", "TEXT")):      # 3.125.0: cuts = eigene entfernte Stücke (JSON [[von, bis], …]); 3.124.0: rm_n = aus dem Track entfernte Fahrten, up/down = Aufstieg/Abstieg nach der Korrektur (für den Komoot-Abgleich); 3.84.0: Aufstieg vor der Korrektur, Art der Angleichung, angeglichene Höhenausreißer
        if col not in {r["name"] for r in conn.execute("PRAGMA table_info(track_fix)")}:
            conn.execute(f"ALTER TABLE track_fix ADD COLUMN {col} {typ}")
    gcols = {r["name"] for r in conn.execute("PRAGMA table_info(guide_tours)")}
    if "km" not in gcols:
        conn.execute("ALTER TABLE guide_tours ADD COLUMN km REAL")
    if "up" not in gcols:
        conn.execute("ALTER TABLE guide_tours ADD COLUMN up REAL")
    for col, typ in (("beschr", "TEXT"), ("beschr_orig", "TEXT"), ("beschr_edit", "INTEGER DEFAULT 0")):      # 3.101.0: Beschreibung der Buchtour (Text), Stand beim Import (zum Wiederherstellen), Kennzeichen „von dir geändert“
        if col not in gcols:
            conn.execute(f"ALTER TABLE guide_tours ADD COLUMN {col} {typ}")
    for col, typ in (("my_stars", "INTEGER"), ("my_note", "TEXT")):      # 3.103.0: eigene Bewertung (Sterne 1–5, leer = keine) und Notiz der Buchtour, getrennt vom Buchtext; gelten nur ohne verknüpfte eigene Tour
        if col not in gcols:
            conn.execute(f"ALTER TABLE guide_tours ADD COLUMN {col} {typ}")
    conn.execute("CREATE TABLE IF NOT EXISTS guide_images (id INTEGER PRIMARY KEY AUTOINCREMENT, gid INTEGER, pos INTEGER, img BLOB, v TEXT, ts INTEGER)")   # 3.101.0: Bilder je Buchtour (kleine JPEG, Reihenfolge pos, das erste ist das Titelbild der Buchtour); Teil der Datenbank und damit der Sicherung
    conn.execute("CREATE INDEX IF NOT EXISTS guide_images_g ON guide_images(gid, pos)")
    if "tour_id" not in gcols:
        conn.execute("ALTER TABLE guide_tours ADD COLUMN tour_id TEXT")        # 3.102.0: eigene Tour, aus der die Buchtour eines „eigenen Wanderführers“ entstand (leer bei Büchern aus GPX/ZIP/Datei)
    if "photo_id" not in {r["name"] for r in conn.execute("PRAGMA table_info(guide_images)")}:
        conn.execute("ALTER TABLE guide_images ADD COLUMN photo_id INTEGER")   # 3.102.0: Tourfoto, aus dem das Bild stammt (damit der Foto-Dialog „schon dabei“ zeigen kann)
    conn.execute("CREATE TABLE IF NOT EXISTS guide_auswahl (book TEXT PRIMARY KEY, region TEXT, region_name TEXT, sports TEXT, min_stars INTEGER, ts INTEGER, gesehen TEXT)")   # 3.102.0: Auswahlkriterien eines eigenen Wanderführers (Region, Sportarten als JSON-Liste, Mindestbewertung) für „Neue Touren hinzufügen“
    conn.execute("CREATE TABLE IF NOT EXISTS guide_bookinfo (book TEXT PRIMARY KEY, text TEXT, orig TEXT, edit INTEGER DEFAULT 0)")   # 3.101.0: Beschreibung des Buchs (z. B. 00-Übersicht.txt aus der ZIP)
    conn.execute("CREATE TABLE IF NOT EXISTS guide_cover (book TEXT PRIMARY KEY, img BLOB, v TEXT, ts INTEGER)")   # 3.53.0: Titelbild je Wanderführer (kleines JPEG, vom Benutzer gewählt; Teil der Datenbank und damit der Sicherung)
    conn.execute("CREATE TABLE IF NOT EXISTS guide_folders (k TEXT PRIMARY KEY, name TEXT)")           # 3.74.0: Ordner für Wanderführer-Bücher (k = Name ohne Groß-/Kleinschreibung und doppelte Leerzeichen; auch leere Ordner bleiben)
    conn.execute("CREATE TABLE IF NOT EXISTS guide_lock (k TEXT PRIMARY KEY, ts INTEGER)")        # 3.140.0: gesperrte Wanderführer (wf_sperre.py); Zeilen werden nie gelöscht
    conn.execute("CREATE TABLE IF NOT EXISTS guide_book_folder (book TEXT PRIMARY KEY, fk TEXT)")      # 3.74.0: in welchem Ordner ein Buch liegt (fehlt = „Ohne Ordner“); Teil der Datenbank und damit der Sicherung
    conn.execute("CREATE TABLE IF NOT EXISTS guide_region_auto (k TEXT PRIMARY KEY, v TEXT, ts INTEGER)")   # 3.119.0: Merkliste der letzten „Nach Region ordnen“ (Bücher und angelegte Ordner) zum Zurücknehmen; nur diese eine Zeile
    conn.execute("CREATE TABLE IF NOT EXISTS guide_rename_log (id INTEGER PRIMARY KEY AUTOINCREMENT, batch TEXT, ts INTEGER, tour_id TEXT, old TEXT, new TEXT, komoot INTEGER DEFAULT 0, undone INTEGER DEFAULT 0)")   # 3.74.0: Protokoll der Tournamen, die an die Buchtouren angeglichen wurden (alter und neuer Name; Grundlage für „Rückgängig“)
    conn.execute("CREATE INDEX IF NOT EXISTS guide_rename_log_b ON guide_rename_log(batch)")
    if "ts" not in {r["name"] for r in conn.execute("PRAGMA table_info(tour_notes)")}:
        conn.execute("ALTER TABLE tour_notes ADD COLUMN ts INTEGER")     # 3.57.0: Notiz geändert am (ms) für den Abgleich mit dem Tagebuch; NULL = früher gespeichert
    conn.execute("CREATE TABLE IF NOT EXISTS photo_src (photo_id INTEGER PRIMARY KEY, sha1 TEXT, ref TEXT, name TEXT, src TEXT, ts INTEGER)")   # 3.57.0: Herkunft von Fotos aus dem Tagebuch (SHA-1 der Datei, Kennung dort, Dateiname)
    conn.execute("CREATE INDEX IF NOT EXISTS photo_src_sha1 ON photo_src(sha1)")
    conn.execute("CREATE INDEX IF NOT EXISTS photo_src_ref ON photo_src(ref)")
    conn.execute("CREATE TABLE IF NOT EXISTS tour_videos (id INTEGER PRIMARY KEY AUTOINCREMENT, tour_id TEXT, path TEXT, size INTEGER, taken_ts INTEGER, lat REAL, lng REAL, "
                 "dur_ms INTEGER, sha1 TEXT, ref TEXT, name TEXT, src TEXT, ts INTEGER)")   # 3.57.0: Videos aus dem Tagebuch (nur auf ausdrücklichen Wunsch hochgeladen)
    conn.execute("CREATE INDEX IF NOT EXISTS tour_videos_t ON tour_videos(tour_id)")
    ucols = {r["name"] for r in conn.execute("PRAGMA table_info(tour_uploads)")}
    if "vis" not in ucols:
        conn.execute("ALTER TABLE tour_uploads ADD COLUMN vis TEXT")      # 3.58.0: Sichtbarkeit bei Komoot (private/friends/public, „unbekannt“ = nicht bestätigt; NULL = nie geprüft)
    if "vis_ts" not in ucols:
        conn.execute("ALTER TABLE tour_uploads ADD COLUMN vis_ts INTEGER")   # 3.58.0: wann zuletzt geprüft (s)
    conn.execute("CREATE TABLE IF NOT EXISTS tour_wps (id INTEGER PRIMARY KEY AUTOINCREMENT, tour_id TEXT, ts INTEGER, lat REAL, lng REAL, note TEXT)")   # Wegpunkte mit Notiz
    conn.execute("CREATE TABLE IF NOT EXISTS photo_comments (id INTEGER PRIMARY KEY AUTOINCREMENT, photo_id INTEGER, ts INTEGER, author TEXT, text TEXT)")   # Kommentare zu Fotos
    conn.execute("CREATE INDEX IF NOT EXISTS photo_comments_p ON photo_comments(photo_id)")
    conn.execute("CREATE TABLE IF NOT EXISTS live_links (token TEXT PRIMARY KEY, ts INTEGER, exp INTEGER, label TEXT)")
    conn.execute("CREATE INDEX IF NOT EXISTS tour_wps_t ON tour_wps(tour_id)")
    conn.execute("CREATE TABLE IF NOT EXISTS wishlist (gid INTEGER PRIMARY KEY, ts INTEGER)")   # Wunschliste: Wanderführer-Touren, die ich noch gehen möchte
    conn.execute("CREATE TABLE IF NOT EXISTS photo_pref (path TEXT PRIMARY KEY, tour_id TEXT)")   # beim Import gewählte Tour
    conn.execute("CREATE TABLE IF NOT EXISTS tour_sport (id TEXT PRIMARY KEY, sport TEXT)")        # eigene Sportart (bleibt beim Komoot-Abgleich)
    conn.execute("CREATE TABLE IF NOT EXISTS tour_hidden (id TEXT PRIMARY KEY, js TEXT, ts INTEGER)")  # ausgeblendete Touren (z. B. Fehlaufzeichnungen)
    conn.execute("CREATE TABLE IF NOT EXISTS photo_deleted (rel TEXT PRIMARY KEY, ts INTEGER)")   # gelöschte Fotos: nicht erneut importieren
    conn.execute("CREATE TABLE IF NOT EXISTS ext_imports (src TEXT, ext_id TEXT, tour_id TEXT, status TEXT, ts INTEGER, PRIMARY KEY(src, ext_id))")  # Garmin/Suunto: schon geprüfte Aktivitäten
    conn.execute("CREATE TABLE IF NOT EXISTS gear (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, kind TEXT, sports TEXT, since TEXT, until TEXT, limit_km REAL, note TEXT)")   # Ausrüstung
    conn.execute("CREATE TABLE IF NOT EXISTS tour_gear (tour_id TEXT, gear_id INTEGER, PRIMARY KEY(tour_id, gear_id))")   # gear_id 0 = ausdrücklich keine
    if "season" not in {r["name"] for r in conn.execute("PRAGMA table_info(wishlist)")}:
        conn.execute("ALTER TABLE wishlist ADD COLUMN season TEXT")                                      # '', 'sommer', 'winter'
    conn.execute("CREATE TABLE IF NOT EXISTS trip_hidden (id TEXT PRIMARY KEY)")      # Reisen, die der Nutzer aus der Liste entfernt hat (Schlüssel wie trip_edit)
    conn.execute("CREATE TABLE IF NOT EXISTS trip_custom (id TEXT PRIMARY KEY, name TEXT, start TEXT, end TEXT, tours TEXT, created INTEGER)")   # 3.63.0: selbst erstellte Reisen (Name, Zeitraum und/oder gewählte Touren als JSON-Liste)
    conn.execute("CREATE TABLE IF NOT EXISTS gebiet_custom (id TEXT PRIMARY KEY, name TEXT, typ TEXT, box TEXT, land TEXT, quelle TEXT, created INTEGER)")   # 3.65.0: eigene Gebiete (Name, Typ, Rechteck [Süd, West, Nord, Ost] als JSON, Land, Herkunft des Vorschlags)
    conn.execute("CREATE TABLE IF NOT EXISTS trip_edit (id TEXT PRIMARY KEY, name TEXT, start TEXT, end TEXT)")   # eigener Name/Zeitraum einer erkannten Reise
    conn.execute("CREATE TABLE IF NOT EXISTS tour_rating (id TEXT PRIMARY KEY, stars INTEGER)")   # eigene Bewertung 1–5
    conn.execute("CREATE TABLE IF NOT EXISTS tour_safety (id TEXT PRIMARY KEY, level INTEGER, grp TEXT, gear TEXT, note TEXT)")   # Lawinenlage, Gruppe, Notfallausrüstung
    conn.execute("CREATE TABLE IF NOT EXISTS plans (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, sport TEXT, pts TEXT, km REAL, up REAL, down REAL, max_alt REAL, est_h REAL, note TEXT, ts INTEGER)")   # geplante Touren
    if "wps" not in {r["name"] for r in conn.execute("PRAGMA table_info(plans)")}:
        conn.execute("ALTER TABLE plans ADD COLUMN wps TEXT")      # Wegpunkte, gewählte Alternativen, Wegführung (JSON)
    pcols = {r["name"] for r in conn.execute("PRAGMA table_info(plans)")}
    if "tour_id" not in pcols:
        conn.execute("ALTER TABLE plans ADD COLUMN tour_id TEXT")  # 3.38.0: mit dieser gelaufenen Tour verknüpft (NULL = keine)
    if "status" not in pcols:
        conn.execute("ALTER TABLE plans ADD COLUMN status TEXT NOT NULL DEFAULT 'geplant'")   # 3.38.0: 'geplant' | 'gegangen' | 'verworfen'
    for col, typ in (("links", "TEXT"), ("quelle", "TEXT"), ("quelle_text", "TEXT"), ("plan_datum", "TEXT"), ("plan_start", "TEXT"), ("puffer_pct", "INTEGER"), ("guide_id", "INTEGER")):
        if col not in pcols:                                       # 3.47.0: Links (JSON), Herkunft, geplantes Datum/Startzeit/Pausenpuffer; NULL = nicht angegeben, alte Pläne bleiben unverändert
            conn.execute(f"ALTER TABLE plans ADD COLUMN {col} {typ}")      # 3.76.0: guide_id = Buchtour (guide_tours.id), aus der die Planung übernommen wurde
    if "src" not in {r["name"] for r in conn.execute("PRAGMA table_info(elev_fix)")}:
        conn.execute("ALTER TABLE elev_fix ADD COLUMN src TEXT")          # 'zepp' = Höhe aus der Uhr, sonst (NULL) Geländemodell
    conn.execute("CREATE TABLE IF NOT EXISTS devices (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, kind TEXT, model TEXT, since TEXT, until TEXT, active INTEGER DEFAULT 1, note TEXT)")   # Meine Geräte (Uhr, Handy …)
    conn.execute("CREATE TABLE IF NOT EXISTS tour_device (tour_id TEXT PRIMARY KEY, device_id INTEGER)")   # ausdrückliche Zuordnung Tour -> Gerät (sonst automatisch nach Art und Datum)
    conn.execute("CREATE TABLE IF NOT EXISTS tour_source (tour_id TEXT PRIMARY KEY, src TEXT, name TEXT)")   # Art/Name der Aufzeichnungsquelle je Tour (zepp, garmin, suunto, polar, phone, other)
    if "zsrc" not in {r["name"] for r in conn.execute("PRAGMA table_info(devices)")}:
        conn.execute("ALTER TABLE devices ADD COLUMN zsrc TEXT")            # rohe Zepp-Kennung der Quelle (z. B. „run.46.huami.com“); nur ergänzt, nie gelöscht
    conn.execute("CREATE TABLE IF NOT EXISTS tour_zsrc (tour_id TEXT PRIMARY KEY, zsrc TEXT)")   # Zepp-Kennung der Quelle je Tour (aus dem Zepp-Verlauf)
    dcols = {r["name"] for r in conn.execute("PRAGMA table_info(devices)")}
    for col, typ in (("app_id", "TEXT"), ("app_version", "TEXT"), ("app_android", "TEXT"), ("app_since", "INTEGER"), ("last_seen", "INTEGER")):
        if col not in dcols:                                       # 3.49.0: Android-App als Aufzeichnungsgerät – zufällige Installationskennung (keine Hardware-Kennung), App-/Android-Version,
            conn.execute(f"ALTER TABLE devices ADD COLUMN {col} {typ}")   # erste Anmeldung und letzter Upload (Unixzeit); NULL = von Hand angelegtes Gerät, bestehende Geräte bleiben unverändert
    conn.execute("CREATE TABLE IF NOT EXISTS tour_app (tour_id TEXT PRIMARY KEY, app_id TEXT)")   # 3.49.0: Installationskennung der App, mit der die Tour aufgezeichnet wurde (ordnet sie dem App-Gerät zu)
    conn.execute("CREATE TABLE IF NOT EXISTS device_quality (tour_id TEXT PRIMARY KEY, device_id INTEGER, berechnet_am INTEGER, day TEXT, sport TEXT, zepp_n INTEGER, "
                 "dist_tour_m REAL, dist_dev_m REAL, dist_ratio REAL, dist_plausible INTEGER, h_src TEXT, h_state TEXT, up_dev REAL, down_dev REAL, up_dem REAL, down_dem REAL, "
                 "gps_src TEXT, gps_n INTEGER, gps_jumps INTEGER, gps_gap_pct REAL, gps_med_dt REAL, gps_pts_km REAL, gps_dec INTEGER, hr_n INTEGER, hr_bad_pct REAL)")   # Genauigkeit der Uhren je Tour (app/devquality.py)
    conn.execute("CREATE INDEX IF NOT EXISTS device_quality_dev ON device_quality(device_id)")
    conn.execute("CREATE TABLE IF NOT EXISTS quality_batch (batch_id TEXT, tour_id TEXT, device_id INTEGER, method TEXT, ts INTEGER, orig_up REAL, orig_down REAL, "
                 "new_up REAL, new_down REAL, state TEXT, PRIMARY KEY (batch_id, tour_id))")   # Sammel-Korrektur der Höhen: Touren je Lauf (app/devquality.py, devbatch.py)
    conn.execute("CREATE TABLE IF NOT EXISTS quality_ack (tour_id TEXT PRIMARY KEY, kinds TEXT, ts INTEGER)")   # „Als geprüft markiert“ (3.16.1): Flag-Arten, die der Nutzer bei einer Tour bewusst akzeptiert hat (app/devquality.py)
    conn.execute("CREATE TABLE IF NOT EXISTS user_layout (page_key TEXT PRIMARY KEY, json TEXT, ts INTEGER)")   # „Seite anpassen“ (3.17.0): Anordnung der Abschnitte und Bausteine je Seite; die Datenbank gehört einem Benutzer, daher kein Benutzerfeld
    from . import papierkorb
    papierkorb.ddl(conn)                                                          # 3.120.0: Papierkorb für Touren („Zuletzt gelöscht“), additiv
    conn.execute("CREATE TABLE IF NOT EXISTS tour_pisten (id TEXT PRIMARY KEY, js TEXT, bbox TEXT, ts INTEGER)")   # 3.111.0: Pisten und Lifte aus OpenStreetMap im Ausschnitt eines Skitags (Namen, Pistenfarben; app/pisten.py); Teil der Datenbank und damit der Sicherung
    if "period" not in {r["name"] for r in conn.execute("PRAGMA table_info(goals)")}:
        conn.execute("ALTER TABLE goals ADD COLUMN period TEXT DEFAULT 'year'")     # 3.45.0: Zeitraum eines Ziels: year (Jahresziel) | week (Wochenziel, dann year = 0)
    conn.commit()
    try:                                                                          # 3.50.0: Laufen von der Uhr (3.59.0: Schneeschuh wird nicht mehr zusammengelegt)
        from . import sport_umzug
        sport_umzug.migrate(conn)
    except Exception as e:                                                        # nie das Öffnen verhindern
        conn.rollback()
        try:                                                                      # Grund merken (Fehlersuche), der Umzug wird beim nächsten Öffnen erneut versucht
            conn.execute("INSERT OR REPLACE INTO settings(k,v) VALUES('sport_umzug_fehler',?)", (str(e)[:300],))
            conn.commit()
        except Exception:  # noqa
            conn.rollback()
    try:                                                                          # 3.45.0: alte Bausteine in gespeicherten Layouts umziehen, eigene Ziele in die Ziele übernehmen
        from . import baustein_umzug
        baustein_umzug.migrate_rows(conn)
    except Exception:                                                             # nie das Öffnen einer Datenbank verhindern (die Oberfläche bildet alte Typen ohnehin ab)
        conn.rollback()


def _open(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with _lock:
        if path in _conns:
            return _conns[path]
        conn = sqlite3.connect(str(path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:   # WAL + NORMAL: viele kleine Schreibvorgänge warten nicht mehr jeweils auf die Festplatte (deutlich schneller, auch auf Proxmox/Netzspeicher)
            conn.execute("PRAGMA journal_mode=WAL"); conn.execute("PRAGMA synchronous=NORMAL"); conn.execute("PRAGMA busy_timeout=15000")
        except sqlite3.Error:
            pass
        try:
            migrate(conn)
        except BaseException:
            conn.close()                # nicht halb umgestellt offen liegen lassen (z. B. eine fremde oder defekte Datei bei der Vorprüfung einer Sicherung)
            raise
        _conns[path] = conn
        return conn


def init(path=None):
    """Datenbank des aktuellen Benutzers (bzw. des Altbetriebs) öffnen."""
    return _open(path or pfad())


def close(path):
    """Eine einzelne Verbindung schließen (wartet, bis kein anderer Thread sie benutzt)."""
    path = Path(path)
    with _plock(path):
        with _lock:
            c = _conns.pop(path, None)
        if c is not None:
            try:
                c.close()
            except Exception:  # noqa
                pass


def close_all():
    with _lock:
        items = list(_conns.items())
    for path, c in items:
        with _plock(path):            # nicht schließen, solange ein anderer Thread die Verbindung benutzt (sonst Absturz in SQLite)
            try:
                c.close()
            except Exception:  # noqa
                pass
            with _lock:
                _conns.pop(path, None)


@contextmanager
def cur():
    path = pfad()
    with _plock(path):
        conn = _open(path)
        c = conn.cursor()
        try:
            yield c
            conn.commit()
        except BaseException:
            conn.rollback()       # sonst bleibt die halbe Transaktion auf der geteilten Verbindung offen und wird vom nächsten cur() mit-committet
            raise
        finally:
            c.close()


def query(sql, args=()):
    with cur() as c:
        c.execute(sql, args)
        return [dict(r) for r in c.fetchall()]


def one(sql, args=()):
    r = query(sql, args)
    return r[0] if r else None


def execute(sql, args=()):
    with cur() as c:
        c.execute(sql, args)
        return c.lastrowid


def executemany(sql, rows):
    with cur() as c:
        c.executemany(sql, rows)


def get(key):
    r = one("SELECT v FROM settings WHERE k=?", (key,))
    if r is not None:
        v = r["v"]
        if key in config.ENCRYPTED_KEYS and v:
            from . import secret
            v, ok = secret.decrypt(v)
            if ok is None:                      # noch Klartext aus einer älteren Version: jetzt verschlüsselt ablegen
                put(key, v)
        return v
    return config.DEFAULTS.get(key, "")


def put(key, value):
    if key in config.ENCRYPTED_KEYS and value:
        from . import secret
        value = secret.encrypt(value)
    execute("INSERT INTO settings(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (key, str(value)))


def get_int(key, default=0):
    try:
        return int(float(get(key)))
    except (TypeError, ValueError):
        return default
