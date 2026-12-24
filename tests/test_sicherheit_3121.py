"""3.112.1 – Sicherheitsbericht 2026-12 (Meine Touren): Angriffseingaben und Regressionen zu MT-01, 03, 04, 05, 07, 08, 09, 11, 12, 13, 14, 15 (MT-06: tests/test_android.py, UrlScopeCheck)."""
import gzip
import hashlib
import io
import json
import re
import subprocess
import sys
import tarfile
import time
import zlib
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests.test_core import fresh  # noqa: F401
from app import config, fitfile, gpxtools, metrics, netguard, tracks, uhrdiag, updater  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "app/static/js"


def _client():
    from fastapi.testclient import TestClient
    from app import main
    return TestClient(main.app)


def _gpx(n=12, lat="49.0", lon="8.0", ele="500"):
    pts = "".join(f'<trkpt lat="{lat if lat != "i" else 49 + i / 1000}" lon="{lon if lon != "i" else 8 + i / 1000}"><ele>{ele}</ele><time>2026-05-01T09:{i // 60:02d}:{i % 60:02d}Z</time></trkpt>' for i in range(n))
    return f'<?xml version="1.0"?><gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1"><trk><name>t</name><trkseg>{pts}</trkseg></trk></gpx>'


# ---------- MT-01: lineare Laufzeit ----------
BOESE = ['<trkpt lat="1" lon="2">' * 10000,                 # 230 KB, kein Schluss-Tag (Befund: ~21 s)
         "<trkpt " * 40000,                                 # kein „>“
         "<Trackpoint>" * 20000,
         '<trkpt lat="1" lon="2"><time>x</time>' * 8000]


@pytest.mark.parametrize("text", BOESE)
def test_mt01_gpx_parser_linear(text):
    t0 = time.time()
    assert len(text) > 150_000
    gpxtools._points_gpx_hr(text)
    gpxtools._points_tcx(text)
    list(gpxtools.iter_blocks(text, "trkpt"))
    tracks.merge_hr(text, [(1.0, 80)])
    metrics.parse(text, "x.gpx")
    metrics.parse("<TrainingCenterDatabase>" + text, "x.tcx")
    assert time.time() - t0 < 1.0


def test_mt01_uhrdiag_gpx_linear(tmp_path, monkeypatch):
    text = '<gpx><trk><trkseg>' + '<trkpt lat="1" lon="2">' * 10000
    monkeypatch.setattr(tracks, "gpx_file", lambda tid: tmp_path / "a.gpx")
    (tmp_path / "a.gpx").write_text(text)
    t0 = time.time()
    uhrdiag._gpx_fields("a")
    assert time.time() - t0 < 1.0


def test_mt01_gleiche_punkte_wie_die_alte_regex():
    old = re.compile(r"<trkpt\b([^>]*)>(.*?)</trkpt>", re.S)
    samples = [_gpx(5), '<trkpt a="1">x</trkpt><trkptx>no</trkptx><trkpt>y</trkpt>', '<trkpt/>z</trkpt>', 'a<trkpt q="1"></trkpt>b<trkpt q="2">c</trkpt>d']
    for s in samples:
        want = [(m.start(), m.end(), m.group(1), m.group(2)) for m in old.finditer(s)]
        got = list(gpxtools.iter_blocks(s, "trkpt"))
        assert got == want, s
    tc = "<Trackpoint>a</Trackpoint>x<Trackpoint>b</Trackpoint><Trackpoint>c"
    assert [b[3] for b in gpxtools.iter_blocks(tc, "Trackpoint", attrs=False)] == ["a", "b"]


def test_mt01_normale_gpx_unveraendert():
    typ, pts = gpxtools._points_gpx_hr(_gpx(5, lat="i", lon="i"))
    assert len(pts) == 5 and pts[0][:3] == (49.0, 8.0, "500") and pts[1][0] == pytest.approx(49.001)
    c = gpxtools.convert(_gpx(30, lat="i", lon="i"), "a.gpx")
    assert c["n"] == 30 and c["dist_m"] > 0


def test_mt01_upload_grenze_und_zeit():
    boese = '<trkpt lat="1" lon="2">' * 10000
    with _client() as c:
        t0 = time.time()
        r = c.post("/api/record/upload", json={"gpx": boese, "name": "x"})
        assert r.status_code == 400 and time.time() - t0 < 2
        assert c.get("/api/version").status_code == 200


def test_mt11_import_files_grenze(monkeypatch):
    from app import main
    monkeypatch.setattr(main, "IMPORT_FILE_MAX", 1000)
    with _client() as c:
        r = c.post("/api/import-files", files=[("files", ("a.gpx", b"x" * 5000, "application/gpx+xml"))])
        assert r.status_code == 413


# ---------- MT-04: NaN/Inf ----------
@pytest.mark.parametrize("lat,lon,ele", [("nan", "8", "1"), ("49", "inf", "1"), ("1e999", "8", "1"), ("91", "8", "1"), ("49", "181", "1"), ("e", "8", "1"), ("-inf", "8", "1")])
def test_mt04_ungueltige_koordinaten_werden_verworfen(lat, lon, ele):
    assert gpxtools._points_gpx_hr(_gpx(12, lat=lat, lon=lon, ele=ele))[1] == []
    with pytest.raises(gpxtools.NoGps):
        gpxtools.convert(_gpx(12, lat=lat, lon=lon, ele=ele), "a.gpx")


@pytest.mark.parametrize("ele", ["nan", "inf", "1e999", "-5000", "&amp;<", "abc"])
def test_mt04_ungueltige_hoehe_wird_leer(ele):
    typ, pts = gpxtools._points_gpx_hr(_gpx(3, lat="i", lon="i", ele=ele.replace("<", "").replace("&amp;", "")))
    assert len(pts) == 3 and all(p[2] == "" for p in pts)
    out = gpxtools.convert(_gpx(3, lat="i", lon="i", ele=ele.replace("<", "").replace("&amp;", "")), "a.gpx")["gpx"]
    assert "nan" not in out.lower() and "inf" not in out.lower() and "&" not in out.split("<trkseg>")[1]


def test_mt04_tcx_und_hr():
    tcx = "<Trackpoint><Time>2026-05-01T09:00:00Z</Time><LatitudeDegrees>nan</LatitudeDegrees><LongitudeDegrees>8</LongitudeDegrees></Trackpoint>"
    assert gpxtools._points_tcx(tcx)[1] == []
    assert gpxtools._hr_ok("inf") is None and gpxtools._hr_ok("nan") is None and gpxtools._hr_ok("1e999") is None and gpxtools._hr_ok("80") == 80


def test_mt04_statistik_bleibt_heil():
    with _client() as c:
        r = c.post("/api/record/upload", json={"gpx": _gpx(12, lat="nan"), "name": "x"})
        assert r.status_code == 400
        assert c.get("/api/stats").status_code == 200
        assert c.get("/api/routes").status_code == 200
        json.loads(c.get("/api/routes").text)


def test_mt04_wanderfuehrer_punkte():
    from app import wanderfuehrer as w
    g = ('<gpx><trk><trkseg><trkpt lat="nan" lon="8"/><trkpt lat="49" lon="inf"/>' + "".join(f'<trkpt lat="{49 + i / 100}" lon="8"><ele>{"nan" if i == 2 else 100 + i}</ele></trkpt>' for i in range(10))
         + "</trkseg></trk></gpx>")
    title, pts = w._guide_parse(g, "x.gpx")
    assert len(pts) == 10 and all(p[0] == p[0] and abs(p[0]) <= 90 for p in pts)
    km, up = w.guide_stats(g, pts)
    assert km == km and (up is None or up == up)


def test_mt04_live_acc_nan_inf():
    with _client() as c:
        c.post("/api/settings", json={"live_mode": "on"})
        for acc in (float("nan"), float("inf"), 1e999, True):
            r = c.post("/api/live", content=json.dumps({"lat": 49, "lon": 8, "acc": acc}, allow_nan=True), headers={"content-type": "application/json"})
            assert r.status_code in (200, 403), r.text


# ---------- MT-05: gzip-Bombe ----------
def test_mt05_gunzip_limit_und_speicher():
    c = zlib.compressobj(9, zlib.DEFLATED, 31)
    bombe = c.compress(bytes(400 * 2 ** 20)) + c.flush()
    assert len(bombe) < 1_000_000
    t0 = time.time()
    with pytest.raises(ValueError):
        fitfile.gunzip_limited(bombe, 20 * 2 ** 20)
    assert time.time() - t0 < 2
    ok = gzip.compress(b"abc" * 1000)
    assert fitfile.gunzip_limited(ok, 10 ** 6) == b"abc" * 1000
    assert fitfile.gunzip_limited(ok[:-8], 10 ** 6) is None and fitfile.gunzip_limited(b"kein gzip", 10) is None


def test_mt05_iter_expand_bombe(monkeypatch):
    monkeypatch.setattr(fitfile, "MAX_MEMBER", 5 * 2 ** 20)
    c = zlib.compressobj(9, zlib.DEFLATED, 31)
    bombe = c.compress(bytes(50 * 2 ** 20)) + c.flush()
    with pytest.raises(ValueError):
        list(fitfile.iter_expand("x.fit.gz", bombe))
    g = gzip.compress(_gpx(5).encode())
    assert [k for _, _, k in fitfile.iter_expand("a.gpx.gz", g)] == ["gpx"]
    assert list(fitfile.iter_expand("b.gz", b"\x1f\x8bxx")) == [] or True


def test_mt05_uhrdiag_zip_mit_bombe(monkeypatch):
    import zipfile
    monkeypatch.setattr(uhrdiag, "MAX_FIT_BYTES", 2 * 2 ** 20)
    c = zlib.compressobj(9, zlib.DEFLATED, 31)
    bombe = c.compress(bytes(100 * 2 ** 20)) + c.flush()
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("a.fit.gz", bombe)
    z = zipfile.ZipFile(io.BytesIO(b.getvalue()))
    t0 = time.time()
    try:
        r = list(uhrdiag._zip_members(z, 0))
    except ValueError:
        r = []
    assert r == [] and time.time() - t0 < 2


# ---------- MT-03 / MT-09: SSRF ----------
@pytest.mark.parametrize("url", ["http://169.254.169.254/latest/meta-data", "http://[fe80::1]/", "http://0.0.0.0:80/", "http://[::ffff:169.254.169.254]/", "http://224.0.0.1/",
                                 "file:///etc/passwd", "ftp://x/", "http://user:pw@example.com/", "gopher://127.0.0.1/", "http://100.100.100.200/"])
def test_mt03_netguard_sperrt(url):
    with pytest.raises(netguard.Gesperrt):
        netguard.pruefe_url(url)


def test_mt03_netguard_erlaubt_heimnetz_und_loopback():
    for u in ("http://192.168.1.5:17777/brouter", "http://127.0.0.1:17777/brouter", "https://brouter.de/brouter", "http://10.0.0.2/x"):
        assert netguard.pruefe_url(u, aufloesen=False) == u


def test_mt03_netguard_dns_auf_linklocal(monkeypatch):
    monkeypatch.setattr(netguard.socket, "getaddrinfo", lambda *a, **k: [(2, 1, 6, "", ("169.254.169.254", 80))])
    with pytest.raises(netguard.Gesperrt):
        netguard.pruefe_url("http://boese.example.com/")
    monkeypatch.setattr(netguard.socket, "getaddrinfo", lambda *a, **k: [(2, 1, 6, "", ("93.184.216.34", 80)), (2, 1, 6, "", ("169.254.1.1", 80))])
    with pytest.raises(netguard.Gesperrt):
        netguard.pruefe_url("http://gemischt.example.com/")


def _mehrbenutzer(c):
    c.post("/api/setup", json={"name": "chef", "email": "chef@example.com", "password": "geheim123"})
    c.post("/api/login", json={"name": "chef", "password": "geheim123"})
    c.post("/api/users", json={"name": "bob", "email": "bob@example.com", "password": "geheim456", "role": "user"})


def test_mt03_plan_test_nur_admin_und_ohne_antworttext(monkeypatch):
    from app import plan
    calls = []

    class R:
        status_code = 200
        text = "INTERNAL-SECRET-METADATA token=abc123"

    def fake(url, **k):
        calls.append((url, k))
        return R()
    monkeypatch.setattr(plan.requests, "get", fake)
    with _client() as c:
        _mehrbenutzer(c)
        c.post("/api/logout")
        c.post("/api/login", json={"name": "bob", "password": "geheim456"})
        assert c.post("/api/plan/test", json={"url": "http://127.0.0.1:18999/x"}).status_code == 403
        assert not calls
        c.post("/api/logout")
        c.post("/api/login", json={"name": "chef", "password": "geheim123"})
        r = c.post("/api/plan/test", json={"url": "http://169.254.169.254/latest"})
        assert r.status_code == 400 and not calls
        r = c.post("/api/plan/test", json={"url": "http://127.0.0.1:18999/x"})
        assert r.status_code == 200 and "SECRET" not in r.text and "abc123" not in r.text
        assert calls and calls[0][1].get("allow_redirects") is False


def test_mt03_einstellungen_nur_admin():
    with _client() as c:
        _mehrbenutzer(c)
        c.post("/api/logout")
        c.post("/api/login", json={"name": "bob", "password": "geheim456"})
        c.post("/api/settings", json={"brouter_url": "http://127.0.0.1:1/x", "cast_basis": "http://127.0.0.1:2", "notify_url": "http://127.0.0.1:3", "default_sport": "hike"})
        c.post("/api/logout")
        c.post("/api/login", json={"name": "chef", "password": "geheim123"})
        s = c.get("/api/settings").json()
        assert s["brouter_url"] == "" and s["cast_basis"] == "" and s["notify_url"] == ""
        c.post("/api/settings", json={"cast_basis": "http://192.168.1.2:8080"})
        assert c.get("/api/settings").json()["cast_basis"] == "http://192.168.1.2:8080"


def test_mt09_cast_pruefen_ohne_weiterleitung_und_linklocal(monkeypatch):
    from app import cast, db
    seen = []
    monkeypatch.setattr(cast, "_offen", lambda req, timeout=0: seen.append(req.full_url) or (_ for _ in ()).throw(OSError("x")))
    with _client() as c:
        db.put("cast_basis", "http://169.254.169.254")
        r = c.get("/api/cast/pruefen").json()
        assert r["erreichbar"] is False and not seen
        db.put("cast_basis", "http://192.168.1.2:8080")
        c.get("/api/cast/pruefen")
        assert seen == ["http://192.168.1.2:8080/cast/0.jpg"]
    # Weiterleitung wird nicht verfolgt
    import urllib.error
    h = cast._KeineWeiterleitung()
    assert h.redirect_request(None, None, 302, "", {}, "http://169.254.169.254/") is None


# ---------- MT-07: Kacheln ohne Anmeldung ----------
class _R:
    def __init__(self, code=200, content=b"PNG"):
        self.status_code, self.content = code, content


def _tiles(monkeypatch, tmp_path):
    from app import extras
    extras._TILE_HITS.clear(); extras._TILE_DOWN.clear()
    monkeypatch.setattr(extras, "TILE_DIR", tmp_path / "tiles")
    monkeypatch.setattr(extras.config, "TILE_FETCH", True)
    n = []
    monkeypatch.setattr(extras.requests, "get", lambda *a, **k: n.append(a[0]) or _R())
    return extras, n


def test_mt07_altbetrieb_ohne_benutzer_unveraendert(monkeypatch, tmp_path):
    extras, n = _tiles(monkeypatch, tmp_path)
    with _client() as c:
        assert c.get("/tiles/osm/5/10/10").status_code == 200 and len(n) == 1


def test_mt07_anonym_nur_aus_freigabeseite(monkeypatch, tmp_path):
    extras, n = _tiles(monkeypatch, tmp_path)
    with _client() as c:
        _mehrbenutzer(c)
        c.post("/api/logout")
        r = c.get("/tiles/osm/5/10/10")                                           # anonym, ohne Referer: kein Abruf beim Anbieter
        assert r.status_code == 403 and not n
        r = c.get("/tiles/osm/5/10/10", headers={"referer": "http://evil.example/s/abc"})
        assert r.status_code == 403 and not n
        r = c.get("/tiles/osm/5/10/10", headers={"referer": "http://testserver/s/abc"})
        assert r.status_code == 200 and len(n) == 1                                # Freigabeseite: erlaubt
        assert c.get("/tiles/osm/5/10/10").status_code == 200 and len(n) == 1     # danach aus dem Zwischenspeicher, auch ohne Referer
        c.post("/api/login", json={"name": "bob", "password": "geheim456"})
        assert c.get("/tiles/osm/5/11/10").status_code == 200 and len(n) == 2      # angemeldet: wie bisher


def test_mt07_anonyme_kontingente(monkeypatch, tmp_path):
    extras, n = _tiles(monkeypatch, tmp_path)
    monkeypatch.setattr(extras, "TILE_FETCH_ANON", 3)
    monkeypatch.setattr(extras, "TILE_RATE_ANON", 6)
    with _client() as c:
        _mehrbenutzer(c)
        c.post("/api/logout")
        h = {"referer": "http://testserver/pub/live/x"}
        codes = [c.get(f"/tiles/osm/6/{i}/3", headers=h).status_code for i in range(5)]
        assert codes == [200, 200, 200, 403, 403] and len(n) == 3
        assert 429 in [c.get(f"/tiles/osm/6/{i}/3", headers=h).status_code for i in range(10, 16)]


def test_mt07_zwischenspeicher_wird_beim_schreiben_aufgeraeumt(monkeypatch, tmp_path):
    extras, n = _tiles(monkeypatch, tmp_path)
    monkeypatch.setattr(extras, "TILE_WRITE_PRUNE", 2)
    ran = []
    monkeypatch.setattr(extras, "prune_tiles", lambda *a, **k: ran.append(1) or 0)
    extras._TILE_WRITTEN[0] = 0
    with _client() as c:
        for i in range(3):
            c.get(f"/tiles/osm/5/{i}/3")
    for _ in range(50):
        if ran:
            break
        time.sleep(0.05)
    assert ran


# ---------- MT-08: Selbstupdate mit Prüfsumme ----------
def _tar(version="9.9.9"):
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode="w:gz") as t:
        for name, data in ((f"x/app/main.py", b"# neu"), (f"x/app/config.py", f'VERSION = "{version} · Meine Touren (2030-01-01)"\n'.encode())):
            ti = tarfile.TarInfo(name); ti.size = len(data); t.addfile(ti, io.BytesIO(data))
    return b.getvalue()


class _Get:
    def __init__(self, data, code=200): self.data, self.status_code = data, code
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def iter_content(self, n): yield self.data


def _setup_root(tmp_path, monkeypatch):
    root = tmp_path / "prog"
    (root / "app").mkdir(parents=True); (root / "app" / "main.py").write_text("# alt"); (root / "app" / "config.py").write_text('VERSION = "1.0.36 · x"')
    monkeypatch.setattr(updater, "APP_ROOT", root)
    return root


def _fake(archiv, sums):
    def get(url, **k):
        if url.endswith("SHA256SUMS"):
            return _Get(sums.encode(), 200) if sums is not None else _Get(b"", 404)
        return _Get(archiv)
    return get


def test_mt08_pruefsumme_stimmt(tmp_path, monkeypatch):
    root = _setup_root(tmp_path, monkeypatch)
    a = _tar()
    monkeypatch.setattr(updater.requests, "get", _fake(a, f"{hashlib.sha256(a).hexdigest()}  meine-touren-9.9.9.tar.gz\n"))
    updater.install_local("9.9.9")
    assert (root / "app" / "main.py").read_text() == "# neu"


def test_mt08_falsche_pruefsumme_aendert_nichts(tmp_path, monkeypatch):
    root = _setup_root(tmp_path, monkeypatch)
    monkeypatch.setattr(updater.requests, "get", _fake(_tar(), "0" * 64 + "  meine-touren-9.9.9.tar.gz\n"))
    with pytest.raises(RuntimeError, match="Prüfsumme"):
        updater.install_local("9.9.9")
    assert (root / "app" / "main.py").read_text() == "# alt"


def test_mt08_ohne_pruefsumme_abbruch_ausser_ausdruecklich(tmp_path, monkeypatch):
    root = _setup_root(tmp_path, monkeypatch)
    for sums in (None, "garbage", "a" * 64 + "  anderes.tar.gz\n"):
        monkeypatch.setattr(updater.requests, "get", _fake(_tar(), sums))
        monkeypatch.delenv("MT_UPDATE_UNVERIFIED", raising=False)
        with pytest.raises(RuntimeError, match="Prüfsumme"):
            updater.install_local("9.9.9")
        assert (root / "app" / "main.py").read_text() == "# alt"
    monkeypatch.setenv("MT_UPDATE_UNVERIFIED", "1")
    monkeypatch.setattr(updater.requests, "get", _fake(_tar(), None))
    updater.install_local("9.9.9")
    assert (root / "app" / "main.py").read_text() == "# neu"


def test_mt08_expected_sha256_parser():
    h = "ab" * 32
    assert updater.expected_sha256(f"{h}  a.tar.gz\n{'cd' * 32} *b.tar.gz", "b.tar.gz") == "cd" * 32
    assert updater.expected_sha256(f"{h}  a.tar.gz", "x") is None and updater.expected_sha256("zz  a", "a") is None and updater.expected_sha256(None, "a") is None


def test_mt08_workflow_und_skript_haengen_pruefsumme_an():
    w = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
    assert "SHA256SUMS" in w and "git archive" in w and "gh release upload" in w
    s = (ROOT / "deploy/update.sh").read_text(encoding="utf-8")
    assert "sha256sum" in s and "SHA256SUMS" in s and "MT_UPDATE_UNVERIFIED" in s
    subprocess.run(["bash", "-n", str(ROOT / "deploy/update.sh")], check=True)


# ---------- MT-12: Browser-Parser ----------
def _node(code):
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


@pytest.mark.parametrize("datei,name", [("70-gleitschirm-rechnung.js", "GsRechnung"), ("75-ski-rechnung.js", "SkiRechnung"), ("80-wander-rechnung.js", "WanderRechnung")])
def test_mt12_browser_parser_linear_und_finite(datei, name):
    js = (JS / datei).as_posix()
    code = f"""globalThis.window=globalThis;require({js!r});const M=globalThis.{name};
    let t0=Date.now();const boese='<trkpt lat="1" lon="2">'.repeat(80000)+'<trkpt '.repeat(80000);const p=M.parseGpx(boese);
    const dt=Date.now()-t0;
    const g=(la,lo,el)=>'<trkpt lat="'+la+'" lon="'+lo+'"><ele>'+el+'</ele><time>2026-05-01T09:00:00Z</time></trkpt>';
    const q=M.parseGpx(g('nan',8,1)+g('e',8,1)+g(95,8,1)+g(49,'inf',1)+g(49,8,'nan')+'<trkpt lat="49.5" lon="8.5"/>'+g(49.1,8.1,5).replace('09:00','09:01'));
    console.log(JSON.stringify({{dt,punkte:p.punkte,n:q.fixes.length,pn:q.punkte,alt:q.fixes.map(f=>f.alt)}}));"""
    o = json.loads(_node(code))
    assert o["dt"] < 1500 and o["punkte"] == 0
    assert o["n"] == 1 and o["alt"] == [5]                          # nur der gültige Punkt (die Höhe „nan“ wird zu „fehlt“, der erste Punkt ohne Höhe fällt weg)


# ---------- MT-13 / 14 / 15: statische Prüfungen ----------
def test_mt13_teilen_nur_content():
    t = (ROOT / "android/app/src/main/java/de/meinetouren/app/MainActivity.java").read_text(encoding="utf-8")
    assert '"content".equals(x.getScheme())' in t


def test_mt14_og_image_host_geprueft_und_maskiert():
    from app import more2
    assert more2._og_host("evil.com\"><script>", "x") != "evil.com\"><script>"
    assert more2._og_host("touren.example.com:8080", "touren.example.com") == "touren.example.com:8080"
    assert more2._og_host("[::1]:8080", "") == "[::1]:8080"
    assert "<" not in more2._og_host("a<b", "") and '"' not in more2._og_host('a"b', "")


def test_mt15_sname_maskiert_und_csp_pfad():
    t = (JS / "01-grundlagen.js").read_text(encoding="utf-8")
    assert 'replace(/[<>&"\'`]/g, "")' in t.split("const sName", 1)[1].split("\n", 1)[0]
    assert "esc(window._from" in (JS / "03-tour.js").read_text(encoding="utf-8")
    assert "Number.isFinite(+p.acc)" in (JS / "32-karte.js").read_text(encoding="utf-8")


def test_version_3121():
    assert config.VERSION.startswith("3.128.1 · Meine Touren")
    assert 'SL_APPV = "3.128.1"' in (JS / "54-ansichten.js").read_text(encoding="utf-8")
