"""3.112.0 – Gerätecheck: reine Rechnung (app/static/js/82-geraetecheck-rechnung.js, in Node, ohne DOM) und der Fehlerzähler (00-fehlerzaehler.js)."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "app/static/js"


def node(code):
    pre = f"globalThis.window=undefined;require({str(JS / '82-geraetecheck-rechnung.js')!r});const G=globalThis.Geraetecheck;"
    r = subprocess.run(["node", "-e", pre + code], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_bildstat_median_und_schwaechste_5_prozent():
    r = node("const a=[];for(let i=0;i<200;i++)a.push(i%8===0?100:16.7);console.log(JSON.stringify(G.bildStat([0,0,0].concat(a))))")
    assert r["n"] == 200
    assert abs(r["medianFps"] - 59.9) < 0.5
    assert abs(r["p5Fps"] - 10) < 1               # jedes 8. Bild dauert 100 ms: die schwächsten 5 % liegen bei 10 Bildern/s
    assert node("console.log(JSON.stringify(G.bildStat([16,16,16,16,16])))") is None     # zu wenige Bilder


def test_bildstat_ignoriert_tabwechsel_ausreisser():
    r = node("const a=Array(100).fill(20);a.push(5000);console.log(JSON.stringify(G.bildStat([0,0,0].concat(a))))")
    assert r["n"] == 100 and abs(r["medianFps"] - 50) < 0.1


def _fps(ms, spitze=None):
    return f"G.bildStat([0,0,0].concat(Array(100).fill({ms})).concat({spitze or '[]'}))"


def test_ampel_bildrate():
    code = "const z=m=>G.bewerte({fps:m}).zeilen.find(x=>x.k==='fps').s;console.log(JSON.stringify([z(%s),z(%s),z(%s),z(null)]))"
    r = node(code % (_fps(16.7), _fps(33), _fps(80)))
    assert r == ["gruen", "gelb", "rot", "grau"]
    # gute Mitte, aber schwache Spitzen
    assert node("const a=Array(100).fill(16.7);for(let i=0;i<6;i++)a[i*10]=60;console.log(JSON.stringify(G.bewerte({fps:G.bildStat([0,0,0].concat(a))}).zeilen.find(x=>x.k==='fps').s))") == "gelb"
    assert node("console.log(JSON.stringify(G.bewerte({fps:null,ungueltig:true}).zeilen.find(x=>x.k==='fps')))")["s"] == "grau"


def test_ampel_webgl():
    code = "const z=w=>G.bewerte({webgl:w}).zeilen[0].s;console.log(JSON.stringify([z(null),z({version:2,derivatives:true,maxTex:8192,renderer:'Adreno 730'}),z({version:1,derivatives:false,maxTex:8192,renderer:'Mali'}),z({version:2,derivatives:true,maxTex:2048,renderer:'x'}),z({version:2,derivatives:true,maxTex:1024,renderer:'x'}),z({version:2,derivatives:true,maxTex:8192,renderer:'Google SwiftShader'})]))"
    assert node(code) == ["rot", "gruen", "gelb", "gelb", "rot", "gelb"]


def test_ampel_geraet_fehler_browser_netz_speicher():
    code = """
    const b=m=>G.bewerte(m).zeilen;const s=(m,k)=>b(m).find(x=>x.k===k).s;
    console.log(JSON.stringify({
      ram:[1,2,4,8,null].map(x=>s({geraet:{speicherGB:x,kerne:8}},'geraet')),
      kerne:[2,4].map(x=>s({geraet:{speicherGB:8,kerne:x}},'geraet')),
      fehler:[[0,0],[1,0],[0,3],[4,3]].map(([a,b])=>s({fehler:{anzahl:a,abgelehnt:b}},'fehler')),
      appfehler:s({fehler:{anzahl:0,abgelehnt:0,appZeilen:2}},'fehler'),
      browser:['Mozilla/5.0 (Linux; Android 13; Pixel 7; wv) Chrome/120.0.0.0 Mobile Safari/537.36','Mozilla/5.0 (Linux; Android 9) Chrome/95.0.0.0 Mobile','Mozilla/5.0 (Linux; Android 5) Chrome/60.0.0.0 Mobile','x'].map(u=>s({browser:{ua:u}},'browser')),
      netz:[[true,100],[true,1500],[true,4000],[true,null],[false,null]].map(([o,p])=>s({online:o,pingMs:p},'netz')),
      platz:[[1e10,1e9],[1e10,9.8e9],[1e10,9.97e9]].map(([q,u])=>s({speicher:{quota:q,belegt:u}},'speicher')),
      platzNull:s({speicher:null},'speicher')
    }))"""
    r = node(code)
    assert r["ram"] == ["rot", "gelb", "gruen", "gruen", "gruen"]
    assert r["kerne"] == ["gelb", "gruen"]
    assert r["fehler"] == ["gruen", "gelb", "gelb", "rot"]
    assert r["appfehler"] == "gelb"
    assert r["browser"] == ["gruen", "gelb", "rot", "grau"]
    assert r["netz"] == ["gruen", "gelb", "rot", "rot", "gelb"]
    assert r["platz"] == ["gruen", "gelb", "rot"] and r["platzNull"] == "grau"


def test_gesamt_ist_die_schlechteste_zeile():
    code = """
    const ok={webgl:{version:2,derivatives:true,maxTex:8192,renderer:'Adreno'},fps:G.bildStat([0,0,0].concat(Array(100).fill(16.7))),geraet:{speicherGB:8,kerne:8},fehler:{anzahl:0,abgelehnt:0},browser:{ua:'Chrome/120'},online:true,pingMs:80,speicher:{quota:1e10,belegt:1e8}};
    const gelb=JSON.parse(JSON.stringify(ok));gelb.geraet.speicherGB=2;
    const rot=JSON.parse(JSON.stringify(gelb));rot.webgl=null;
    console.log(JSON.stringify([G.bewerte(ok).gesamt,G.bewerte(gelb).gesamt,G.bewerte(rot).gesamt]))"""
    assert node(code) == ["gruen", "gelb", "rot"]


def test_ua_auswertung():
    r = node("""console.log(JSON.stringify([
      G.handyAusUa('Mozilla/5.0 (Linux; Android 13; Pixel 7 Build/TQ3A.230901.001) AppleWebKit/537.36 Chrome/120.0.0.0 Mobile Safari/537.36'),
      G.handyAusUa('Mozilla/5.0 (Linux; Android 14; SM-S918B) Chrome/121'),
      G.handyAusUa('Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)'),
      G.browserAusUa('Mozilla/5.0 (iPhone) AppleWebKit Version/17.1 Mobile/15E148 Safari/604.1').name,
      G.browserAusUa('Mozilla/5.0 Firefox/121.0').major,
      G.browserAusUa('Mozilla/5.0 Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0').name]))""")
    assert r[0] == "Pixel 7 (Android 13)" and r[1] == "SM-S918B (Android 14)" and r[2] == "iPhone"
    assert r[3] == "Safari" and r[4] == 121 and r[5] == "Edge"


def test_bericht_ohne_persoenliche_daten_aber_mit_handy():
    code = """
    const erg=G.bewerte({webgl:{version:2,derivatives:true,maxTex:8192,renderer:'Mali-G78'},geraet:{speicherGB:4,kerne:8,breite:390,hoehe:844,dpr:3},fehler:{anzahl:1,abgelehnt:0},browser:{ua:'Chrome/120'},online:true,pingMs:90,speicher:{quota:5e9,belegt:1e8}});
    console.log(JSON.stringify(G.bericht(erg,{version:'3.112.0',handy:'Pixel 7 (Android 13)',zeit:new Date('2026-12-15T10:20:00Z'),
      fehlerTexte:['TypeError bei https://touren.example.org/js/app.js?x=1 Zeile 5 für anna@example.org']})))"""
    t = node(code)
    assert t.startswith("Gerätecheck Meine Touren\nApp: 3.112.0\nHandy: Pixel 7 (Android 13)\nZeit: 2026-12-15 10:20 UTC")
    assert "Gesamt: Eingeschränkt (gelb)" in t and "[Eingeschränkt] Fehler seit dem Start" in t and "[In Ordnung] 3D-Grafik (WebGL)" in t
    assert "app.js" in t
    for verboten in ("touren.example.org", "https://", "anna@", "?x=1"):
        assert verboten not in t, verboten
    assert "(E-Mail)" in t


def test_kuerze_fehler_laenge():
    assert node("console.log(JSON.stringify(G.kuerzeFehler('a'.repeat(500)).length))") == 120


def test_fehlerzaehler_zaehlt_und_kuerzt():
    code = f"""
    const L={{}};globalThis.window={{addEventListener:(n,f)=>{{L[n]=f}}}};
    require({str(JS / '00-fehlerzaehler.js')!r});
    L.error({{message:'Boom bei https://x.example/a/b.js?q=1'}});
    L.error({{target:{{tagName:'IMG'}}}});
    L.unhandledrejection({{reason:new Error('abgelehnt')}});
    const z=window.__fz;console.log(JSON.stringify({{a:z.anzahl,r:z.ressource,u:z.abgelehnt,l:z.letzte.map(x=>x.text)}}))"""
    r = subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)
    assert d["a"] == 1 and d["r"] == 1 and d["u"] == 1
    assert d["l"][0] == "Boom bei b.js" and "x.example" not in "".join(d["l"])
