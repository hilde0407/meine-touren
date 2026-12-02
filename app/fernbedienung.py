"""3.92.0 „Fernbedienung am Handy“: Die Diashow im Browser (Laptop/Tablet), die auf einen Fernseher streamt, lässt sich vom Handy aus steuern – ohne zusätzlichen Dienst.

Ablauf:
  1. Die streamende Diashow-Seite (angemeldet) legt eine Sitzung an: POST /api/fernbedienung/sitzung -> Code (und Kurzlink /f/<Code>, den die Seite als QR-Code zeigt).
  2. Das Handy öffnet /fernbedienung.html?c=<Code> (ohne Anmeldung; der Code ist die Berechtigung) und schickt Befehle: POST /api/public/fernbedienung/befehl.
  3. Die Diashow holt die Befehle per Long-Polling ab (GET /api/fernbedienung/befehle, wartet bis 25 s) und meldet ihren Zustand (POST /api/fernbedienung/zustand);
     das Handy liest den Zustand mit GET /api/public/fernbedienung/zustand.

Sicherheit:
  * Der Code ist signiert (HMAC-SHA256 mit einem aus dem Server-Geheimnis abgeleiteten, eigenen Schlüssel; deckt Sitzung und Ablauf ab) und zufällig (50 Bit); ohne gültige Signatur wird der Speicher gar nicht erst abgefragt.
  * Ende-Gründe, die das Handy sieht: abgelaufen (Zeit/Leerlauf), beendet (Streamen am Handy beendet), getrennt (Fernbedienung an der Diashow beendet), ersetzt (neuere Sitzung verdrängt sie).
  * Kurzlebig: höchstens 6 Stunden, nach 15 Minuten ohne Handy-Aktivität (Befehl oder Zustandsabfrage) ungültig; „Beenden“ am Handy oder an der Diashow, Streamen beenden, Schließen der Seite beenden sie sofort.
  * Das Handy darf nur diese Befehle (feste Liste, alles andere 400): naechstes, vorheriges, pause, abspielen, untertitel_an, untertitel_aus, beenden. Es sieht nur „Foto n von m“, Pause und Untertitel –
    keine Tournamen, keine Orte, keine Fotos, keine Daten des Benutzers. Es gibt keinen Weg vom Code zu Konto, Sitzungscookie oder anderen Schnittstellen.
  * Mäßige Drosselung (je Code und je Adresse), Speicher begrenzt (je Benutzer 3, insgesamt 100 Sitzungen, höchstens 20 offene Befehle).
  * Alles liegt nur im Arbeitsspeicher des Servers (ein Neustart beendet alle Sitzungen); es wird nichts gespeichert und nichts nach außen gesendet.
"""
import asyncio
import hashlib
import hmac
import secrets
import threading
import time

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse

from . import auth, cast, ctx, secret
from .users_api import _ip

router = APIRouter()

BEFEHLE = ("naechstes", "vorheriges", "pause", "abspielen", "untertitel_an", "untertitel_aus", "beenden")
TTL_S = 6 * 3600                 # längste Lebensdauer eines Codes
LEERLAUF_S = 15 * 60             # so lange bleibt ein Code ohne Handy-Aktivität gültig
WARTE_MAX = 25                   # Long-Polling: längste Wartezeit je Anfrage
NACHLAUF_S = 120                 # beendete Sitzung bleibt kurz sichtbar, damit das Handy „beendet“ statt „ungültig“ meldet
MAX_JE_BENUTZER, MAX_GESAMT, MAX_OFFEN = 3, 100, 20
ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"          # ohne i, l, o, 0, 1 (verwechselbar)
SID_LAENGE = 10

_lock = threading.Lock()
_S = {}                          # sid -> Sitzung
_zaehler = {}                    # Drosselung: Schlüssel -> [Zeitpunkte]


def _key():
    return hmac.new(secret._key(), b"mt-fernbedienung-v1", hashlib.sha256).digest()      # eigener Schlüssel, nie derselbe wie für Zugangsdaten oder Foto-Adressen


def _mac(sid, exp):
    return hmac.new(_key(), f"{sid}|{int(exp)}".encode(), hashlib.sha256).hexdigest()[:12]


def _b36(n):
    s = ""
    while n:
        n, r = divmod(n, 36)
        s = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + s
    return s or "0"


def neuer_code(sid, exp):
    return f"{sid}-{_b36(int(exp))}-{_mac(sid, exp)}"


def pruefe_code(code, now=None):
    """(sid, exp) bei gültiger Signatur und nicht abgelaufen, sonst None. Rein rechnerisch, ohne Speicher."""
    if not isinstance(code, str) or not 10 <= len(code) <= 40:
        return None
    t = code.split("-")
    if len(t) != 3 or len(t[0]) != SID_LAENGE or any(c not in ALPHABET for c in t[0]) or not t[1] or not all(c in "0123456789abcdefghijklmnopqrstuvwxyz" for c in t[1]):
        return None
    exp = int(t[1], 36)
    if not hmac.compare_digest(t[2], _mac(t[0], exp)):
        return None
    if exp < (now if now is not None else time.time()):
        return None
    return t[0], exp


def drosseln(key, limit, fenster, now=None):
    """True = erlaubt. Gleitendes Fenster; jeder Aufruf zählt."""
    now = now if now is not None else time.time()
    with _lock:
        t = [x for x in _zaehler.get(key, []) if now - x < fenster]
        if len(t) >= limit:
            _zaehler[key] = t
            return False
        _zaehler[key] = t + [now]
        if len(_zaehler) > 4000:
            for k in [k for k, v in _zaehler.items() if not v or now - v[-1] > 600]:
                _zaehler.pop(k, None)
        return True


def _aufraeumen(now):
    """Abgelaufene Sitzungen entfernen (unter _lock aufrufen)."""
    for sid, s in list(_S.items()):
        if s["ende"] and now - s["ende_ts"] > NACHLAUF_S:
            _S.pop(sid, None)
        elif not s["ende"] and (now > s["exp"] or now - s["aktiv"] > LEERLAUF_S):
            s["ende"], s["ende_ts"] = "abgelaufen", now


def _sitzung(code, uid=None, pruefen_uid=False, now=None):
    """Sitzung zum Code. Wirft 404 (Code ungültig), 410 (abgelaufen/beendet), 403 (gehört einem anderen Benutzer). Gibt (sid, Sitzung) zurück; Sitzung ist das gemeinsame Wörterbuch (unter _lock ändern)."""
    now = now if now is not None else time.time()
    c = pruefe_code(code, now)
    if not c:
        raise HTTPException(404, "Code ungültig")
    with _lock:
        _aufraeumen(now)
        s = _S.get(c[0])
    if not s or s["exp"] != c[1]:
        raise HTTPException(410, "Code abgelaufen")
    if pruefen_uid and s["uid"] != uid:
        raise HTTPException(403, "Nicht erlaubt")
    if s["uid"] and auth.users_exist() and s["uid"] not in auth.active_uids():
        raise HTTPException(410, "Code abgelaufen")
    return c[0], s


def _ende_text(s):
    return s["ende"] or ""


def _drossel_ip(request, limit=30, fenster=600):
    """Fehlversuche je Adresse (ungültige Codes) – gegen Raten."""
    if not drosseln("fb-ip|" + _ip(request), limit, fenster):
        raise HTTPException(429, "Zu viele Versuche – bitte kurz warten")


# ---------- Diashow (angemeldet) ----------
@router.post("/api/fernbedienung/sitzung")
def api_sitzung(request: Request):
    """Neue Sitzung für die streamende Diashow: {code, pfad, exp, ttl, leerlauf, basis}. Der Kurzlink ist basis + pfad (basis = Heimnetz-Adresse des Servers, '' = keine ermittelbar)."""
    uid = ctx.uid()
    if not drosseln("fb-neu|" + (uid or ""), 12, 600):
        raise HTTPException(429, "Zu viele Anfragen – bitte kurz warten")
    now = time.time()
    with _lock:
        _aufraeumen(now)
        eigene = sorted((s for s in _S.values() if s["uid"] == uid and not s["ende"]), key=lambda s: s["start"])
        while len(eigene) >= MAX_JE_BENUTZER:           # älteste Sitzung dieses Benutzers weicht
            alt = eigene.pop(0)
            alt["ende"], alt["ende_ts"] = "ersetzt", now
        if len(_S) >= MAX_GESAMT:
            for sid, s in sorted(_S.items(), key=lambda kv: (not kv[1]["ende"], kv[1]["start"])):
                if len(_S) < MAX_GESAMT:
                    break
                _S.pop(sid, None)
        sid = "".join(secrets.choice(ALPHABET) for _ in range(SID_LAENGE))
        exp = int(now) + TTL_S
        _S[sid] = {"uid": uid, "start": now, "exp": exp, "aktiv": now, "handy": 0, "seq": 0, "cmds": [], "ende": "", "ende_ts": 0,
                   "zustand": {"pause": False, "untertitel": False, "nr": 0, "von": 0}}
    code = neuer_code(sid, exp)
    b = cast.basis(request)
    return {"code": code, "pfad": f"/f/{code}", "exp": exp, "ttl": TTL_S, "leerlauf": LEERLAUF_S, "basis": b["basis"]}


@router.get("/api/fernbedienung/befehle")
async def api_befehle(request: Request, code: str = "", nach: int = 0, warte: int = WARTE_MAX, handy: int = 0):
    """Long-Polling: Befehle mit Nummer > nach (höchstens 25 s warten). {befehle: [{n, befehl}], ende: '', handy: bool}. ende != '' = Sitzung vorbei (Rest der Befehle kommt noch). handy=0/1 ist der der Diashow bekannte Stand: ändert er sich (Handy verbunden/weg), endet das Warten sofort."""
    uid = ctx.uid()
    sid, s = _sitzung(code, uid, True)
    if not drosseln("fb-poll|" + sid, 150, 60):
        raise HTTPException(429, "Zu viele Anfragen")
    ende_zeit = time.time() + max(0, min(int(warte), WARTE_MAX))
    while True:
        now = time.time()
        with _lock:
            _aufraeumen(now)
            s["cmds"] = [c for c in s["cmds"] if c[0] > nach]
            out = [{"n": n, "befehl": b} for n, b in s["cmds"]]
            ende = _ende_text(s)
            handy_jetzt = now - s["handy"] < 10
        if out or ende or bool(handy_jetzt) != bool(handy) or now >= ende_zeit or await request.is_disconnected():
            return {"befehle": out, "ende": ende, "handy": handy_jetzt}
        await asyncio.sleep(0.25)


@router.post("/api/fernbedienung/zustand")
async def api_zustand_setzen(request: Request):
    """Die Diashow meldet ihren Zustand: {code, pause: bool, untertitel: bool, nr: Zahl, von: Zahl}."""
    try:
        d = await request.json()
    except Exception:  # noqa
        raise HTTPException(400, "Ungültige Daten")
    if not isinstance(d, dict):
        raise HTTPException(400, "Ungültige Daten")
    sid, s = _sitzung(d.get("code"), ctx.uid(), True)
    if not drosseln("fb-zst|" + sid, 120, 60):
        raise HTTPException(429, "Zu viele Anfragen")
    z = {}
    for k in ("pause", "untertitel"):
        if not isinstance(d.get(k), bool):
            raise HTTPException(400, f"{k} muss wahr oder falsch sein")
        z[k] = d[k]
    for k in ("nr", "von"):
        v = d.get(k)
        if not isinstance(v, int) or isinstance(v, bool) or not 0 <= v <= 100000:
            raise HTTPException(400, f"{k} muss eine Zahl von 0 bis 100000 sein")
        z[k] = v
    with _lock:
        s["zustand"] = z
    return {"ok": True}


@router.post("/api/fernbedienung/beenden")
async def api_beenden(request: Request):
    """Die Diashow beendet die Sitzung (Streamen beendet, Seite geschlossen, „Fernbedienung beenden“): der Code ist sofort ungültig."""
    try:
        d = await request.json()
    except Exception:  # noqa
        raise HTTPException(400, "Ungültige Daten")
    code = d.get("code") if isinstance(d, dict) else None
    c = pruefe_code(code)
    if not c:
        raise HTTPException(404, "Code ungültig")
    now = time.time()
    with _lock:
        s = _S.get(c[0])
        if s and s["uid"] == ctx.uid() and not s["ende"]:
            s["ende"], s["ende_ts"] = "getrennt", now
    return {"ok": True}


# ---------- Handy (ohne Anmeldung, der Code ist die Berechtigung) ----------
@router.post("/api/public/fernbedienung/befehl")
async def api_befehl(request: Request):
    """Befehl vom Handy: {code, befehl} mit befehl aus der festen Liste (BEFEHLE). Antwort {ok, n}. 404 Code ungültig, 410 abgelaufen/beendet, 429 zu schnell."""
    try:
        d = await request.json()
    except Exception:  # noqa
        raise HTTPException(400, "Ungültige Daten")
    if not isinstance(d, dict):
        raise HTTPException(400, "Ungültige Daten")
    befehl = d.get("befehl")
    if not isinstance(befehl, str) or befehl not in BEFEHLE:
        raise HTTPException(400, "Unbekannter Befehl")
    try:
        sid, s = _sitzung(d.get("code"))
    except HTTPException as e:
        if e.status_code == 404:
            _drossel_ip(request)
        raise
    if not drosseln("fb-cmd|" + sid, 20, 10) or not drosseln("fb-cmd-min|" + sid, 120, 60):
        raise HTTPException(429, "Zu viele Befehle – bitte kurz warten")
    now = time.time()
    with _lock:
        if s["ende"]:
            raise HTTPException(410, {"abgelaufen": "Code abgelaufen", "beendet": "Streamen beendet"}.get(s["ende"], "Fernbedienung beendet"))
        if len(s["cmds"]) >= MAX_OFFEN:
            raise HTTPException(429, "Die Diashow kommt gerade nicht mit – bitte kurz warten")
        s["seq"] += 1
        s["cmds"].append((s["seq"], befehl))
        s["aktiv"] = s["handy"] = now
        if befehl == "beenden":
            s["ende"], s["ende_ts"] = "beendet", now
        n = s["seq"]
    return {"ok": True, "n": n}


@router.get("/api/public/fernbedienung/zustand")
def api_zustand(request: Request, code: str = ""):
    """Zustand für das Handy: {pause, untertitel, nr, von, ende}. Ohne Namen, Orte oder Fotos. Zählt als Handy-Aktivität (hält den Code am Leben, solange die Seite offen ist)."""
    try:
        sid, s = _sitzung(code)
    except HTTPException as e:
        if e.status_code == 404:
            _drossel_ip(request)
        raise
    if not drosseln("fb-get|" + sid, 120, 60):
        raise HTTPException(429, "Zu viele Anfragen")
    now = time.time()
    with _lock:
        if not s["ende"]:
            s["aktiv"] = s["handy"] = now
        return {**s["zustand"], "ende": s["ende"]}


@router.get("/f/{code}", include_in_schema=False)
def kurzlink(code: str):
    """Kurzlink (im QR-Code): leitet auf die Seite des Handys um; der Code steht im Fragment (#), das nie an einen Server oder als Referer weitergegeben wird."""
    if not 10 <= len(code) <= 40 or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789-" for c in code):
        raise HTTPException(404, "Nicht gefunden")
    return RedirectResponse(f"/fernbedienung.html#{code}", status_code=302, headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})
