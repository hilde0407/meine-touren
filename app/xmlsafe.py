"""3.112.5 (Sicherheitsbericht MT-16): XML aus fremden Dateien (GPX von Wanderführern, Wegpunkte) nur über „defusedxml“ lesen.

Entitäten-Deklarationen („Billion laughs“, Entity-Expansion) und externe Verweise (Dateien/Adressen als Entität, XXE) werden abgelehnt – unabhängig von der
Expat-Fassung des Systems. Das Paket steht in requirements.txt (Docker, Linux-Installation, Mac und Windows installieren daraus). Fehlt es, bricht der Start mit
einer klaren Meldung ab; es gibt bewusst keinen stillen Rückfall auf xml.etree (der wäre genau die Schwachstelle).
Abgelehnte Eingaben lösen ParseError aus (wie fehlerhaftes XML), damit die Aufrufer ihre bestehende Fehlerbehandlung behalten."""
from xml.etree.ElementTree import ParseError  # noqa: F401  (Ausnahme und Elementtyp bleiben die der Standardbibliothek)

try:
    from defusedxml import DefusedXmlException
    from defusedxml.ElementTree import fromstring as _fromstring
except ImportError as _e:  # pragma: no cover
    raise ImportError("Das Paket „defusedxml“ fehlt (pip install -r requirements.txt). Meine Touren liest fremde XML-Dateien nur damit, nicht mit xml.etree.") from _e


def fromstring(text):
    """Wie xml.etree.ElementTree.fromstring, aber ohne Entitäten und ohne externe Verweise (dann ParseError mit lesbarer Meldung)."""
    try:
        return _fromstring(text)
    except DefusedXmlException as e:
        raise ParseError("Die XML-Datei enthält Entitäten oder externe Verweise und wird aus Sicherheitsgründen nicht gelesen (%s)" % type(e).__name__) from None
