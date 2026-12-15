"""3.81.0 „Auf Fernseher streamen“ (Chromecast): zeitlich begrenzte, signierte Foto-Adressen für den Empfänger.

Der Chromecast lädt die Bilder selbst vom Server und hat dabei keine Anmeldung. Darum gibt es zwei Dinge:
  POST /api/cast/urls      (nur angemeldet) liefert für Foto-Nummern Adressen der Form /cast/<Nr>.jpg?u=<Benutzer>&z=<Kantenlänge>&e=<Ablauf>&s=<Signatur>
  GET  /cast/<Nr>.jpg      prüft die Signatur (HMAC-SHA256 mit einem aus dem Server-Geheimnis abgeleiteten Schlüssel) und den Ablauf und liefert das Vorschaubild
Die Signatur deckt Benutzer, Foto-Nummer, Größe und Ablauf ab: nichts davon lässt sich ändern. Ausgeliefert werden nur Foto-Vorschaubilder (nie Originale, GPX, Daten);
verborgene und abgelehnte Fotos (manual = 2) nie. Gültigkeit 6 Stunden. Nur diese Antworten tragen Access-Control-Allow-Origin: * (der Empfänger verlangt CORS für Medien).
3.82.1: Die Adressen gehören zur **Heimnetz-Adresse des Servers** (Einstellung „cast_basis“, sonst automatisch die LAN-IPv4 des Servers mit dem echten Listen-Port): der Chromecast
erreicht den Server im Heimnetz, auch wenn die App über Tailscale/VPN verbunden ist. /api/cast/urls liefert diese Basis mit; /api/cast/pruefen zeigt sie und prüft grob die Erreichbarkeit.
3.91.0 „Diashow als Familien-Abend“: Mit dem signierten Parameter t=1 trägt das Bild unten einen dezenten Balken mit Ort, Datum und – falls vorhanden – dem Kommentar zum Foto (serverseitig mit Pillow, lokale Schrift, lange Texte mit „…“ gekürzt).
Der Parameter gehört zur Signatur (nur bei t=1; Adressen ohne Untertitel bleiben unverändert): wer t nachträglich anfügt oder entfernt, bekommt 403.
Wer die Adresse kennt, kann dieses eine Bild bis zum Ablauf sehen – wie bei einem Freigabe-Link; die Adresse erscheint nie in Listen oder Protokollen der App.
"""
import hashlib
import hmac
import ipaddress
import os
import re
import socket
import subprocess
import threading
import time
import urllib.error
import urllib.request

from PIL import Image, ImageDraw, ImageFont

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response

from . import auth, config, ctx, db, netguard, photos, secret

router = APIRouter()
TTL_S = 6 * 3600
SIZE = 1920                  # Kantenlänge für den Fernseher (Full HD); vorhandene Vorschau-Funktion photos.thumb
SIZE_MIN, SIZE_MAX = 320, 3000
MAX_IDS = 200
CORS = {"Access-Control-Allow-Origin": "*", "Cross-Origin-Resource-Policy": "cross-origin", "Access-Control-Expose-Headers": "Content-Length, Content-Range, Accept-Ranges, Content-Type"}   # 3.82.2: Empfänger dürfen Länge und Bereiche lesen


def _mac(uid, pid, size, exp, sub=0):
    key = hmac.new(secret._key(), b"mt-cast-v1", hashlib.sha256).digest()      # eigener Schlüssel: nie derselbe wie für die Zugangsdaten
    return hmac.new(key, f"{uid or ''}|{int(pid)}|{int(size)}|{int(exp)}{'|t1' if sub else ''}".encode(), hashlib.sha256).hexdigest()[:40]


def sign(uid, pid, size=SIZE, now=None, ttl=TTL_S, sub=False):
    """Relative Adresse (ohne Server) für ein Foto; gültig ttl Sekunden. sub=True: mit Untertitel (t=1, von der Signatur gedeckt)."""
    size = max(SIZE_MIN, min(int(size), SIZE_MAX))
    exp = int(now if now is not None else time.time()) + int(ttl)
    q = f"u={uid or ''}&z={size}&e={exp}" + ("&t=1" if sub else "") + f"&s={_mac(uid, pid, size, exp, sub)}"
    return f"/cast/{int(pid)}.jpg?{q}", exp


def verify(uid, pid, size, exp, sig, now=None, sub=0):
    """True nur bei unveränderten Angaben und nicht abgelaufen."""
    try:
        size, exp, pid = int(size), int(exp), int(pid)
    except (TypeError, ValueError):
        return False
    if not isinstance(sig, str) or not isinstance(uid, str) or not SIZE_MIN <= size <= SIZE_MAX:
        return False
    if not hmac.compare_digest(sig, _mac(uid, pid, size, exp, 1 if sub else 0)):
        return False
    return exp >= (now if now is not None else time.time())


# ---------- Heimnetz-Adresse des Servers (3.82.1) ----------
NICHT_LAN_NAMEN = ("lo", "docker", "br-", "veth", "virbr", "cni", "flannel", "cali", "tailscale", "ts", "wg", "tun", "tap", "zt", "kube", "lxcbr", "lxdbr", "podman")
_NETZE_NIE = [ipaddress.ip_network(n) for n in ("172.17.0.0/16", "100.64.0.0/10", "169.254.0.0/16", "127.0.0.0/8")]
_NETZE_PRIVAT = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")]


def ist_lan_ip(ip):
    """Private LAN-IPv4 (10/8, 172.16/12, 192.168/16), nie Tailscale (100.64/10), Docker-Standardnetz (172.17/16), link-lokal oder localhost."""
    try:
        a = ipaddress.ip_address(str(ip))
    except ValueError:
        return False
    if a.version != 4 or any(a in n for n in _NETZE_NIE):
        return False
    return any(a in n for n in _NETZE_PRIVAT)


def _name_ok(name):
    n = (name or "").lower()
    return not any(n == x or n.startswith(x) for x in NICHT_LAN_NAMEN if x != "ts") and not re.match(r"^ts\d*$", n)


def _schnittstellen():
    """[(Schnittstellenname, IPv4)] – psutil, sonst `ip -4 -o addr`, sonst der Rechnername. Eigene Funktion, damit Tests sie ersetzen können."""
    try:
        import psutil  # type: ignore
        return [(n, a.address) for n, al in psutil.net_if_addrs().items() for a in al if a.family == socket.AF_INET]
    except Exception:  # noqa
        pass
    try:
        out = subprocess.run(["ip", "-4", "-o", "addr", "show"], capture_output=True, text=True, timeout=3).stdout
        r = [(m.group(1), m.group(2)) for m in re.finditer(r"^\d+:\s+(\S+)\s+inet\s+(\d+\.\d+\.\d+\.\d+)", out, re.M)]
        if r:
            return r
    except Exception:  # noqa
        pass
    try:
        return [("", ip) for ip in socket.gethostbyname_ex(socket.gethostname())[2]]
    except Exception:  # noqa
        return []


def _standardroute_ip():
    """Eigene IPv4 auf dem Weg ins Internet (UDP-Verbindung ohne Datenversand); None ohne Route."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.settimeout(0.5)
            s.connect(("192.0.2.1", 9))
            return s.getsockname()[0]
    except Exception:  # noqa
        return None


def lan_ip():
    """Beste LAN-IPv4 des Servers oder ''. Bevorzugt die der Standardroute; sonst 192.168 vor 10 vor 172.16/12. Tailscale, Docker, Brücken und virtuelle Netze fallen weg."""
    kand = [ip for n, ip in _schnittstellen() if _name_ok(n) and ist_lan_ip(ip)]
    if not kand:
        return ""
    d = _standardroute_ip()
    if d and d in kand:
        return d
    rang = lambda ip: (0 if ip.startswith("192.168.") else 1 if ip.startswith("10.") else 2, ipaddress.ip_address(ip))   # noqa: E731
    return sorted(set(kand), key=rang)[0]


def normiere_basis(text):
    """Eingegebene Adresse -> 'http(s)://host[:port]' ohne Schrägstrich am Ende; '' bei leer; None bei ungültig (Zugangsdaten, Pfad, Abfrage, falsches Schema)."""
    t = (text or "").strip()
    if not t:
        return ""
    if "://" not in t:
        t = "http://" + t
    m = re.fullmatch(r"(?i:(https?))://([A-Za-z0-9.\-]{1,253}|\[[0-9A-Fa-f:]{2,45}\])(?::(\d{1,5}))?/?", t)
    if not m or (m.group(3) and not 1 <= int(m.group(3)) <= 65535):
        return None
    return f"{m.group(1).lower()}://{m.group(2).lower()}" + (f":{m.group(3)}" if m.group(3) else "")


def listen_port(request=None):
    """Port, auf dem die App wirklich lauscht: Umgebung PORT (ausdrücklich gesetzt), sonst der Port des Sockets, über den die Anfrage kam (ASGI-„server“; stimmt auch hinter Reverse-Proxy/Tailscale Serve,
    wo der Port der Adresszeile ein anderer ist), sonst 8080 (Standard der Anleitungen)."""
    try:
        p = int(os.environ.get("PORT", ""))
        if 1 <= p <= 65535:
            return p
    except ValueError:
        pass
    try:
        srv = request.scope.get("server") if request is not None else None
        if srv and srv[1]:
            return int(srv[1])
    except Exception:  # noqa
        pass
    return 8080


def basis(request=None):
    """{"basis": 'http://192.168.178.230:8080' | '', "quelle": 'einstellung' | 'auto' | 'keine' | 'ungueltig', "nur_lokal": bool}"""
    eingabe = db.get("cast_basis") or ""
    b = normiere_basis(eingabe)
    if b:
        return {"basis": b, "quelle": "einstellung", "nur_lokal": False}
    ungueltig = b is None
    nur_lokal = False
    try:
        srv = request.scope.get("server") if request is not None else None
        nur_lokal = bool(srv and str(srv[0]) in ("127.0.0.1", "::1", "localhost"))
    except Exception:  # noqa
        pass
    ip = lan_ip()
    if ip:
        return {"basis": f"http://{ip}:{listen_port(request)}", "quelle": "ungueltig" if ungueltig else "auto", "nur_lokal": nur_lokal}
    return {"basis": "", "quelle": "ungueltig" if ungueltig else "keine", "nur_lokal": nur_lokal}


class _KeineWeiterleitung(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_offen = urllib.request.build_opener(_KeineWeiterleitung).open       # Weiterleitungen würden die Zielprüfung umgehen


@router.get("/api/cast/pruefen")
def api_cast_pruefen(request: Request):
    """Zeigt die Heimnetz-Adresse für den Fernseher und fragt den Server grob unter dieser Adresse selbst an (GET <Basis>/cast/0.jpg ohne Signatur: 403/404 = der Server antwortet dort).
    Das beweist nur, dass der Server unter der Adresse erreichbar ist – nicht, dass der Fernseher sie erreicht (Router-Sperren zwischen Geräten sieht nur der Fernseher selbst)."""
    u = getattr(request.state, "user", None)
    if u and u["role"] == "viewer":
        raise HTTPException(403, "Nicht erlaubt")
    b = basis(request)
    out = {**b, "erreichbar": None, "status": 0, "ms": 0, "hinweis": ""}
    if not b["basis"]:
        out["hinweis"] = "keine-adresse"
        return out
    t0 = time.time()
    try:
        netguard.pruefe_url(b["basis"])             # 3.112.1 (MT-09): kein Link-Local/Metadaten/Multicast, auch wenn die Einstellung schon früher so gesetzt wurde
        _offen(urllib.request.Request(b["basis"] + "/cast/0.jpg", headers={"User-Agent": "MeineTouren-Selbstpruefung"}), timeout=4)
        out["status"] = 200
    except urllib.error.HTTPError as e:
        out["status"] = e.code
    except Exception:  # noqa
        out["status"] = 0
    out["ms"] = int((time.time() - t0) * 1000)
    out["erreichbar"] = out["status"] in (200, 403, 404)
    if not out["erreichbar"]:
        out["hinweis"] = "nur-lokal" if b["nur_lokal"] else "keine-antwort"
    return out


# ---------- Untertitel (3.91.0) ----------
_SCHRIFTEN = {
    False: ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf", "/usr/share/fonts/TTF/DejaVuSans.ttf", "Vera.ttf"),
    True: ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", "VeraBd.ttf"),
}


def _schrift(px, fett=False):
    """Lokale Schrift (DejaVu Sans, sonst die mit reportlab gelieferte Vera); nie aus dem Netz. Notfalls Pillows eingebaute Schrift."""
    px = max(8, int(px))
    for f in _SCHRIFTEN[bool(fett)]:
        try:
            if not os.path.isabs(f):
                import reportlab
                f = os.path.join(os.path.dirname(reportlab.__file__), "fonts", f)
            if os.path.exists(f):
                return ImageFont.truetype(f, px)
        except Exception:  # noqa
            continue
    return ImageFont.load_default(px)


def kuerzen(text, font, breite):
    """Text auf die Pixelbreite kürzen; zu lange enden mit „…“."""
    text = " ".join(str(text or "").split())
    if font.getlength(text) <= breite:
        return text
    lo, hi = 0, len(text)
    while lo < hi:                      # größte Länge, die mit „…“ noch passt
        m = (lo + hi + 1) // 2
        if font.getlength(text[:m].rstrip() + "…") <= breite:
            lo = m
        else:
            hi = m - 1
    return text[:lo].rstrip() + "…"


def untertitel_text(pid):
    """(Zeile 1: „Ort · Datum“, Zeile 2: Kommentar zum Foto oder ''). Ort = Startort der Tour (sonst Tourname), Datum TT.MM.JJJJ, Kommentar = der neueste zum Foto."""
    r = db.one("SELECT p.taken_ts, g.place AS ort, t.name AS tname FROM photos p LEFT JOIN tour_geo g ON g.id=p.tour_id LEFT JOIN tours t ON t.id=p.tour_id WHERE p.id=?", (pid,))
    if not r:
        return "", ""
    teile = [" ".join(str(r["ort"] or r["tname"] or "").split())]
    if r["taken_ts"]:
        from datetime import datetime
        from .gpxtools import TZ
        teile.append(datetime.fromtimestamp(r["taken_ts"], TZ).strftime("%d.%m.%Y"))
    c = db.one("SELECT text FROM photo_comments WHERE photo_id=? ORDER BY ts DESC, id DESC LIMIT 1", (pid,))
    return " · ".join(x for x in teile if x), " ".join(str((c or {}).get("text") or "").split())


def mit_untertitel(pid, pfad):
    """Pfad eines Bildes mit Balken unten (Ort · Datum, darunter der Kommentar); None, wenn es nichts zu zeigen gibt. Das Ergebnis liegt im Cache (Schlüssel: Bild + Text)."""
    z1, z2 = untertitel_text(pid)
    if not (z1 or z2):
        return None
    key = hashlib.sha1(f"{pfad.name}|{z1}|{z2}|v1".encode()).hexdigest()
    out = config.CACHE_DIR / "cast" / key[:2] / f"{key}.jpg"
    if out.exists():
        return out
    with Image.open(pfad) as im:
        im = im.convert("RGB")
    w, h = im.size
    fs = max(14, round(min(w, h) * 0.034))
    f1, f2 = _schrift(fs, True), _schrift(fs * 0.85)
    rand = round(fs * 0.7)
    zeilen = [(kuerzen(z1, f1, w - 2 * rand), f1, (255, 255, 255))] if z1 else []
    if z2:
        zeilen.append((kuerzen(z2, f2, w - 2 * rand), f2, (222, 222, 222)))
    hz = [round(f.size * 1.3) for _, f, _ in zeilen]
    bh = sum(hz) + round(fs * 0.7)
    ov = Image.new("RGBA", (w, bh), (0, 0, 0, 150))                  # dezent: ~59 % Schwarz
    d = ImageDraw.Draw(ov)
    y = round(fs * 0.35)
    for (t, f, farbe), zh in zip(zeilen, hz):
        d.text((rand, y), t, font=f, fill=farbe)
        y += zh
    im = im.convert("RGBA")
    im.alpha_composite(ov, (0, h - bh))
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(f"{out.stem}.{os.getpid()}-{threading.get_ident()}.tmp")
    im.convert("RGB").save(tmp, "JPEG", quality=86)
    tmp.replace(out)
    return out


@router.post("/api/cast/urls")
async def api_cast_urls(request: Request):
    """Signierte Adressen für die Fotos einer Diashow: {ids: [Foto-Nummern], size?, untertitel?: bool} -> {urls: {Nr: Adresse}, exp, ttl, basis, basis_quelle}; urls sind relativ, davor gehört `basis` (Heimnetz-Adresse, '' = keine ermittelbar). Nur Fotos des angemeldeten Benutzers, ohne verborgene."""
    try:
        d = await request.json()
    except Exception:  # noqa
        raise HTTPException(400, "Ungültige Daten")
    ids = d.get("ids") if isinstance(d, dict) else None
    if not isinstance(ids, list) or not ids or len(ids) > MAX_IDS or any(not isinstance(i, int) or isinstance(i, bool) or i < 1 for i in ids):
        raise HTTPException(400, f"ids: 1 bis {MAX_IDS} Foto-Nummern")
    size = d.get("size", SIZE)
    if not isinstance(size, int) or isinstance(size, bool):
        raise HTTPException(400, "size muss eine Zahl sein")
    sub = d.get("untertitel", False)
    if not isinstance(sub, bool):
        raise HTTPException(400, "untertitel muss wahr oder falsch sein")
    ids = list(dict.fromkeys(ids))
    ok = {r["id"] for r in db.query(f"SELECT id FROM photos WHERE id IN ({','.join('?' * len(ids))}) AND COALESCE(manual,0)!=2", tuple(ids))}
    uid = ctx.uid()
    urls, exp = {}, 0
    for i in ids:
        if i in ok:
            urls[str(i)], exp = sign(uid, i, size, sub=sub)
    b = basis(request)
    return {"urls": urls, "exp": exp, "ttl": TTL_S, "basis": b["basis"], "basis_quelle": b["quelle"]}


@router.options("/cast/{name}")
def cast_options(name: str):
    return Response(status_code=204, headers={**CORS, "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS", "Access-Control-Allow-Headers": "Range, Content-Type, Accept, Origin", "Access-Control-Max-Age": "86400"})


@router.api_route("/cast/{name}", methods=["GET", "HEAD"])
def cast_photo(name: str, request: Request, u: str = "", z: int = SIZE, e: int = 0, s: str = "", t: int = 0):
    stem = name[:-4] if name.endswith(".jpg") else ""
    if not stem.isdigit() or len(stem) > 12:
        return JSONResponse({"detail": "Nicht gefunden"}, status_code=404, headers=CORS)
    pid = int(stem)
    if t not in (0, 1) or not verify(u, pid, z, e, s, sub=t):
        return JSONResponse({"detail": "Adresse ungültig oder abgelaufen"}, status_code=403, headers={**CORS, "Cache-Control": "no-store"})
    if auth.users_exist():
        if u not in auth.active_uids():
            return JSONResponse({"detail": "Adresse ungültig oder abgelaufen"}, status_code=403, headers={**CORS, "Cache-Control": "no-store"})
        ctx._uid.set(u)
    elif u:
        return JSONResponse({"detail": "Adresse ungültig oder abgelaufen"}, status_code=403, headers={**CORS, "Cache-Control": "no-store"})
    if not db.one("SELECT 1 x FROM photos WHERE id=? AND COALESCE(manual,0)!=2", (pid,)):
        return JSONResponse({"detail": "Nicht gefunden"}, status_code=404, headers=CORS)
    p = photos.thumb(pid, z)
    if not p:
        return JSONResponse({"detail": "Nicht gefunden"}, status_code=404, headers=CORS)
    if t == 1:
        try:
            p = mit_untertitel(pid, p) or p
        except Exception:  # noqa    – nie wegen der Beschriftung kein Bild
            pass
    left = max(0, int(e) - int(time.time()))
    return FileResponse(p, media_type="image/jpeg", headers={**CORS, "Cache-Control": f"private, max-age={min(3600, left)}"})
