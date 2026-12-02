"""3.92.1: „Neu mischen“ zeigte rohen Code `${sbIcon("reload")}` (einfache statt Backtick-Anführungszeichen)."""
import re
from pathlib import Path

JS = Path(__file__).resolve().parent.parent / "app" / "static" / "js"


def test_kein_template_code_in_normalen_anfuehrungszeichen():
    """HTML-Text in '…' darf kein `${sbIcon(`/`${esc(` enthalten (wird dort nicht ausgewertet)."""
    schlecht = []
    for f in sorted(JS.glob("*.js")):
        for i, z in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"""(?<![\w=])'<[^'`\n]*\$\{(?:sbIcon|esc)\(""", z):
                schlecht.append(f"{f.name}:{i}")
    assert not schlecht, schlecht


def test_neu_mischen_knopf_ist_ausgewertet():
    for name in ("61-bausteine-reise.js", "68-gebiete.js"):
        s = (JS / name).read_text(encoding="utf-8")
        assert '`<button type="button" class="sbtn sb-pill sb-ui ernew">${sbIcon("reload")}Neu mischen</button>`' in s, name
