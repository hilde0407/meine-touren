"""Notrufnummern der Alpenländer für das Plan-PDF (3.89.1). Reine Daten, kein Netz, keine Datenbank.

Stand: Dezember 2026. Zusammengestellt am 2026-12-01 aus den Quellen in `QUELLEN` (offizielle Seiten der Rettungsorganisationen und Behörden, ergänzt um den Deutschen Alpenverein);
Nummern können sich ändern, deshalb steht auf dem Blatt „Stand: Dezember 2026, vor der Tour prüfen“. Aufgenommen ist nur, was in diesen Quellen steht; was sich nicht belegen ließ,
fehlt bewusst (Land dann nur 112). Die Abweichungen gegenüber der ersten Zusammenstellung stehen in docs/versionen/3.89.1.md.

Je Land: `iso` (ISO 3166-1 alpha-2), `name` (de/en/fr/es), `nummern` (Liste aus (Nummer, Bezeichnung)), `hinweis` (kurzer Satz, deutsch wie das Blatt), `alias` (weitere Schreibweisen
für die Ländererkennung, z. B. Landesname in der Landessprache). Die Bezeichnungen sind deutsch, denn das Blatt ist deutsch."""

STAND = "Dezember 2026"
STAND_SATZ = "Stand: Dezember 2026, vor der Tour prüfen"
EUROPA_SATZ = ("Europaweit 112; Mobilfunk kann fehlen. Notruf-App/SMS je nach Land: SOS EU ALP (Bayern, Österreich, Südtirol), Rega-App (Schweiz), RATUNEK (Polen), "
               "SMS an 112 (Slowenien, vor allem für Hör- und Sprechbehinderte). Standort mitteilen (Koordinaten, Weg, Landmarke).")
TABELLE_TITEL = "Notruf in den Alpenländern"

LAENDER = [
    {"iso": "DE", "name": {"de": "Deutschland", "en": "Germany", "fr": "Allemagne", "es": "Alemania"}, "alias": ["Bundesrepublik Deutschland"],
     "nummern": [("112", "Notruf")], "hinweis": ""},
    {"iso": "AT", "name": {"de": "Österreich", "en": "Austria", "fr": "Autriche", "es": "Austria"}, "alias": ["Oesterreich"],
     "nummern": [("140", "Bergrettung"), ("144", "Rettung"), ("112", "Notruf")],
     "hinweis": "140 aus dem Inland; aus dem Ausland mit Vorwahl (z. B. +43 512 für Innsbruck)"},
    {"iso": "CH", "name": {"de": "Schweiz", "en": "Switzerland", "fr": "Suisse", "es": "Suiza"}, "alias": ["Svizzera", "Svizra"],
     "nummern": [("1414", "Rega"), ("144", "Rettung"), ("112", "Notruf")],
     "hinweis": "Im Wallis 144 (KWRO). Aus dem Ausland mit Schweizer SIM: +41 333 333 333 (Rega)"},
    {"iso": "IT", "name": {"de": "Italien", "en": "Italy", "fr": "Italie", "es": "Italia"}, "alias": ["Südtirol", "Alto Adige", "Sudtirol"],
     "nummern": [("112", "Einheitlicher Notruf"), ("118", "Rettung")],
     "hinweis": "In den Bergen 112 oder 118; bei 118 die Bergrettung (CNSAS) anfordern; 112 dort, wo der Dienst aktiv ist (u. a. Südtirol)"},
    {"iso": "FR", "name": {"de": "Frankreich", "en": "France", "fr": "France", "es": "Francia"}, "alias": [],
     "nummern": [("112", "Notruf"), ("15", "Rettung (SAMU)")],
     "hinweis": "Raum Chamonix: Bergrettung PGHM +33 4 50 53 16 89 (auch aus dem Ausland)"},
    {"iso": "LI", "name": {"de": "Liechtenstein", "en": "Liechtenstein", "fr": "Liechtenstein", "es": "Liechtenstein"}, "alias": ["Fürstentum Liechtenstein"],
     "nummern": [("144", "Rettung"), ("112", "Notruf"), ("117", "Polizei")],
     "hinweis": "144 aus dem Inland"},
    {"iso": "SI", "name": {"de": "Slowenien", "en": "Slovenia", "fr": "Slovénie", "es": "Eslovenia"}, "alias": ["Slovenija", "Slovenie"],
     "nummern": [("112", "Notruf, auch Bergrettung")], "hinweis": "112 alarmiert die Bergrettung"},
    {"iso": "CZ", "name": {"de": "Tschechien", "en": "Czechia", "fr": "Tchéquie", "es": "Chequia"}, "alias": ["Česko", "Česká republika", "Czech Republic", "Tschechische Republik", "Tchequie"],
     "nummern": [("1210", "Bergrettung"), ("155", "Rettung"), ("112", "Notruf")], "hinweis": "Bergrettung = Horská služba"},
    {"iso": "PL", "name": {"de": "Polen", "en": "Poland", "fr": "Pologne", "es": "Polonia"}, "alias": ["Polska"],
     "nummern": [("985", "Bergrettung"), ("+48 601 100 300", "Bergrettung"), ("999", "Rettung"), ("112", "Notruf")],
     "hinweis": "985 nur aus polnischen Netzen; aus dem Ausland +48 601 100 300 (TOPR/GOPR)"},
]

# Quellen je Land (abgerufen am 2026-12-01). DAV = Deutscher Alpenverein, „Notruf und Rettung in den Alpen“.
DAV = "https://www.alpenverein.de/artikel/notruf-und-rettung-in-den-alpen_3802c636-0bd1-4f83-a33a-e9b266bd51d8"
QUELLEN = {
    "DE": [DAV],
    "AT": ["https://www.oesterreich.gv.at/de/themen/notfaelle_unfaelle_und_kriminalitaet/notrufnummern", "https://www.tirol.at/infrastruktur/bergrettung", DAV],
    "CH": ["https://rega.ch/en/about-us/contact/emergency-numbers", "https://www.rega.ch/en/our-missions/this-is-how-we-help-you/calling-out-a-rescue-helicopter", DAV],
    "IT": ["https://www.cnsas.it/richiesta-di-soccorso/", DAV],
    "FR": ["https://www.chamonix.net/francais/chamonix/numeros-utiles/urgence", "https://www.seechamonix.com/emergency/mountain-rescue", DAV],
    "LI": ["https://www.landespolizei.li/en/addresses/rescue-and-aid-organizations", DAV],
    "SI": ["https://www.gov.si/teme/klic-v-sili/"],
    "CZ": ["https://www.krnap.cz/en/visitors/travel-information/safety-in-the-mountains/", "https://archiv.hzscr.gov.cz/soubor/tisnova-linka-112-kdy-a-jakou-pomoc-privolat-pdf.aspx"],
    "PL": ["https://topr.pl/?p=839", "https://www.play.pl/play-expert/porady/jakie-numery-ratunkowe-w-gorach-warto-znac-poradnik-bezpieczenstwa-przed-wycieczka",
           "https://www.gov.pl/web/psse-szczecinek/telefony-ratunkowe"],
}


def _norm(s):
    return " ".join(str(s or "").casefold().replace("ß", "ss").split())


_INDEX = {}
for _l in LAENDER:
    for _n in list(_l["name"].values()) + _l["alias"] + [_l["iso"]]:
        _INDEX.setdefault(_norm(_n), _l["iso"])


def land(iso):
    """Eintrag zum ISO-Kürzel (DE, AT, …) oder None."""
    iso = str(iso or "").upper()
    return next((x for x in LAENDER if x["iso"] == iso), None)


def iso_aus_name(name):
    """ISO-Kürzel zu einem Ländernamen (DE/EN/FR/ES oder Landessprache, auch das Kürzel selbst) oder None; „Südtirol“ zählt als Italien."""
    return _INDEX.get(_norm(name))


def nummern_text(eintrag):
    """„140 Bergrettung · 144 Rettung · 112 Notruf“."""
    return " · ".join(f"{n} {b}" for n, b in eintrag["nummern"])
