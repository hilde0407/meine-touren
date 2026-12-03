"""3.94.2 Foto-Viewer: Kommentarbereich folgt dem App-Thema (dunkel im dunklen, hell im hellen Thema, 390 px), Kontrast Text >= 4.5, auch Betrachter."""
import pytest

from tests.helpers_ui import T
from tests.test_erinnerungen_ui import app, browser, close, photos  # noqa: F401
from tests.test_bausteine_ui import pw  # noqa: F401
from tests.test_fotokommentar_393_ui import _komm, _req, leer, aktuelle_id  # noqa: F401
from tests.test_fotokommentar_3941_ui import handy, geo

JS = """() => {
  const rgb = s => { const sr = /^color\\(srgb/.test(s), m = s.match(/[\\d.]+/g).map(Number), k = sr ? 255 : 1; return {r: m[0] * k, g: m[1] * k, b: m[2] * k, a: m.length > 3 ? m[3] : 1}; };   // 3.94.4: color-mix liefert color(srgb 0..1)
  const lum = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(c.r) + .7152 * f(c.g) + .0722 * f(c.b); };
  const over = (fg, bg) => ({r: fg.r * fg.a + bg.r * (1 - fg.a), g: fg.g * fg.a + bg.g * (1 - fg.a), b: fg.b * fg.a + bg.b * (1 - fg.a), a: 1});
  const cr = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
  const bgOf = e => { let c = rgb(getComputedStyle(e).backgroundColor), p = e; const st = [];
    while (c.a < 1 && p.parentElement) { st.push(c); p = p.parentElement; c = rgb(getComputedStyle(p).backgroundColor); }
    while (st.length) c = over(st.pop(), c); return c; };
  const q = s => document.querySelector(s), out = {};
  for (const [k, s] of [['knopf', '#lbkb'], ['box', '#lbk'], ['feld', '#lbkt'], ['vorschau', '#lbkp'], ['zaehler', '#lbkn'], ['hinweis', '#lbkh'], ['label', '#lbkl'], ['speichern', '#lbks'], ['loeschen', '#lbkd'], ['ansicht', '#lbkv']]) {
    const e = q(s); if (!e || !e.offsetParent && s !== '#lbk') continue;
    const bg = bgOf(e), fg = rgb(getComputedStyle(e).color);
    out[k] = {lum: lum(bg), kontrast: cr(over(fg, bg), bg)};
  }
  const ph = q('#lbkt'); if (ph.offsetParent) { const c = rgb(getComputedStyle(ph, '::placeholder').color); out.platzhalter = {kontrast: cr(over(c, bgOf(ph)), bgOf(ph))};
    out.rahmen = {kontrast: cr(rgb(getComputedStyle(ph).borderTopColor), bgOf(q('#lbk')))}; }
  return out; }"""


def ok(schema, e):
    return e["lum"] < .12 if schema == "dark" else e["lum"] > .5


@pytest.mark.parametrize("schema", ["light", "dark"])
def test_kommentarbereich_folgt_thema(pw, app, schema):
    b, pg = handy(pw, app, schema)
    z = pg.evaluate(JS)
    assert ok(schema, z["knopf"]) and ok(schema, z["box"]) and z["knopf"]["kontrast"] >= 4.5 and z["vorschau"]["kontrast"] >= 4.5
    k0 = geo(pg)
    pg.locator("#lbkb").click()
    pg.wait_for_function("() => document.activeElement && document.activeElement.id === 'lbkt'", timeout=T)
    z = pg.evaluate(JS)
    for k in ("knopf", "box", "feld"):
        assert ok(schema, z[k]), (k, z[k])
    for k in ("knopf", "feld", "zaehler", "hinweis", "label", "speichern", "loeschen", "platzhalter"):
        assert z[k]["kontrast"] >= 4.5, (k, z[k])
    assert z["rahmen"]["kontrast"] >= 3, z["rahmen"]
    assert pg.evaluate("() => getComputedStyle(document.querySelector('#lbkt')).outlineStyle") == "solid"
    g = geo(pg)
    assert g["over"] == 0 and g["k"]["h"] > k0["k"]["h"] and not pg.errors, pg.errors
    pg.locator("#lbkt").fill("Text")
    pg.wait_for_function("() => !document.querySelector('#lbks').disabled", timeout=T)
    pg.wait_for_timeout(400)                                                                      # Knopf-Übergang (.15 s) abwarten
    z = pg.evaluate(JS)
    assert z["feld"]["kontrast"] >= 4.5 and z["speichern"]["kontrast"] >= 4.5, z["speichern"]
    # echte Theme-Umschaltung bei geöffnetem Viewer: Kasten UND Knopf wechseln mit
    for neu in ("dark", "light", "dark"):
        pg.emulate_media(color_scheme=neu)
        pg.wait_for_timeout(400)
        z = pg.evaluate(JS)
        for k in ("box", "knopf", "feld"):
            assert ok(neu, z[k]), (neu, k, z[k])
        assert z["knopf"]["kontrast"] >= 4.5 and z["feld"]["kontrast"] >= 4.5 and z["speichern"]["kontrast"] >= 4.5, z
    b.close()


@pytest.mark.parametrize("schema", ["light", "dark"])
def test_betrachter_und_gast_folgen_thema(pw, app, schema):
    b, pg = handy(pw, app, schema)
    pid = aktuelle_id(pg)
    pg.keyboard.press("Escape")
    _req(app, f"/api/photos/{pid}/comments", "POST", {"text": "Ein Kommentar"})
    pg.evaluate("() => { ME.user = {role: 'viewer', name: 'Oma'}; }")
    pg.locator("#hmemsec .erg img").first.click()
    pg.wait_for_function("() => document.querySelector('#lbkp').textContent === 'Ein Kommentar'", timeout=T)
    pg.locator("#lbkb").click()
    z = pg.evaluate(JS)
    for k in ("knopf", "box", "ansicht"):
        assert ok(schema, z[k]), (k, z[k])
    for k in ("knopf", "ansicht", "hinweis"):
        if k in z:
            assert z[k]["kontrast"] >= 4.5, (k, z[k])
    b.close()


# ---- 3.94.4: Kommentarbereich hängt nur an den globalen Farben, nicht an einem eigenen prefers-color-scheme ----
GLOBAL_JS = """() => { const cs = e => getComputedStyle(document.querySelector(e)), r = getComputedStyle(document.documentElement);
  return {surface: r.getPropertyValue('--surface').trim(), bg: r.getPropertyValue('--bg').trim(), ink: r.getPropertyValue('--ink').trim(),
          box: cs('#lbk').backgroundColor, feld: cs('#lbkt').backgroundColor, schema: cs('#lbk').colorScheme}; }"""


@pytest.mark.parametrize("schema", ["light", "dark"])
def test_kommentarbereich_nutzt_globale_farben(pw, app, schema):
    b, pg = handy(pw, app, schema)
    pg.locator("#lbkb").click()
    pg.wait_for_function("() => document.activeElement && document.activeElement.id === 'lbkt'", timeout=T)
    g = pg.evaluate(GLOBAL_JS)
    assert pg.evaluate("(c) => { const d = document.createElement('i'); d.style.color = c; document.body.appendChild(d); const v = getComputedStyle(d).color; d.remove(); return v; }", g["surface"]) == g["box"]
    assert pg.evaluate("(c) => { const d = document.createElement('i'); d.style.color = c; document.body.appendChild(d); const v = getComputedStyle(d).color; d.remove(); return v; }", g["bg"]) == g["feld"]
    assert g["schema"] != "light"                                     # kein festes color-scheme:light mehr (hielt den Kasten bei erzwungenem Dunkel hell)
    b.close()


def test_folgt_dem_thema_auch_ohne_prefers_color_scheme(pw, app):
    """WebView-Szenario: Die Seite meldet prefers-color-scheme: light, das Dunkel kommt nur über die globalen Variablen
    (z. B. andere Mechanik der Hülle). Der Kommentarbereich muss trotzdem dunkel sein, weil er nur --surface/--bg/--ink/--mut/--soft nutzt."""
    b, pg = handy(pw, app, "light")
    pg.locator("#lbkb").click()
    pg.wait_for_function("() => document.activeElement && document.activeElement.id === 'lbkt'", timeout=T)
    assert pg.evaluate("() => matchMedia('(prefers-color-scheme: dark)').matches") is False
    z = pg.evaluate(JS)
    assert ok("light", z["box"]) and ok("light", z["knopf"]) and ok("light", z["feld"])
    pg.add_style_tag(content=":root{--bg:#0b1718;--surface:#10272a;--ink:#e3ece8;--mut:#8aa5a1;--rule:#25403f;--soft:#183234}")
    pg.wait_for_timeout(400)
    z = pg.evaluate(JS)
    for k in ("box", "knopf", "feld", "speichern", "loeschen"):
        assert ok("dark", z[k]), (k, z[k])
    for k in ("knopf", "feld", "zaehler", "hinweis", "label", "speichern", "loeschen", "platzhalter"):
        assert z[k]["kontrast"] >= 4.5, (k, z[k])
    assert z["rahmen"]["kontrast"] >= 3, z["rahmen"]
    pg.screenshot(path="/home/claude/mt-tmp-wv/szenario_vars_dunkel.png")
    b.close()


def test_css_ohne_festes_hell_und_huelle_folgt_dunkelmodus():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    css = (root / "app/static/style.css").read_text(encoding="utf-8")
    teil = css[css.index("/* 3.94.4 Kommentarbereich"):css.index("#lbbar{")]
    assert "color-scheme:light" not in teil and "--lk-ph" not in teil and "#fff" not in teil.lower() and "white" not in teil
    assert "var(--surface)" in teil and "var(--bg)" in teil and "var(--ink)" in teil
    res = root / "android/app/src/main"
    assert 'android:theme="@style/MTTheme"' in (res / "AndroidManifest.xml").read_text(encoding="utf-8")
    assert "Theme.Material.Light.NoActionBar" in (res / "res/values/styles.xml").read_text(encoding="utf-8")
    assert 'parent="android:Theme.Material.NoActionBar"' in (res / "res/values-night/styles.xml").read_text(encoding="utf-8")
    sw = (root / "app/static/sw.js").read_text(encoding="utf-8")
    assert 'const V = "mt-v222"' in sw and "netFirst" in sw and "fetch(e.request).then(r =>" in sw      # App-Dateien (style.css) zuerst vom Netz, Cache nur Rückfall
