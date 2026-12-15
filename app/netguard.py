"""Schutz vor SSRF (3.112.1, Sicherheitsbericht MT-03/MT-09): Adressen, die der Server im Auftrag einer Einstellung abruft, prüfen.

Erlaubt bleiben öffentliche Adressen sowie Heimnetz (RFC 1918) und der eigene Rechner (Loopback), weil BRouter und der Cast-Aufruf im Heimnetz laufen;
gesperrt sind Link-Local (169.254.0.0/16, fe80::/10, damit auch der Cloud-Metadatendienst 169.254.169.254), die unspezifizierte Adresse, Multicast und
reservierte Bereiche – für jede Adresse, in die der Name aufgelöst wird. Anmeldedaten in der Adresse und andere Schemata als http/https werden abgelehnt."""
import ipaddress
import socket
from urllib.parse import urlsplit

import requests


class Gesperrt(ValueError):
    pass


def _ip_gesperrt(ip):
    if getattr(ip, "ipv4_mapped", None):
        ip = ip.ipv4_mapped
    return bool(ip.is_link_local or ip.is_unspecified or ip.is_multicast or ip.is_reserved
                or (ip.version == 4 and ip == ipaddress.ip_address("100.100.100.200")))      # Alibaba-Metadaten


def pruefe_url(url, aufloesen=True):
    """URL prüfen; wirft Gesperrt mit kurzer Begründung. Gibt die (unveränderte) URL zurück."""
    try:
        t = urlsplit(str(url or "").strip())
        host, port = t.hostname, t.port
    except ValueError:
        raise Gesperrt("Ungültige Adresse")
    if t.scheme not in ("http", "https") or not host:
        raise Gesperrt("Die Adresse muss mit http:// oder https:// beginnen")
    if t.username is not None or t.password is not None:
        raise Gesperrt("Zugangsdaten in der Adresse sind nicht erlaubt")
    try:
        ips = [ipaddress.ip_address(host)]
    except ValueError:
        if not aufloesen:
            return url
        try:
            ips = [ipaddress.ip_address(a[4][0].split("%")[0]) for a in socket.getaddrinfo(host, port or (443 if t.scheme == "https" else 80), type=socket.SOCK_STREAM)]
        except (socket.gaierror, OSError, ValueError):
            return url                       # nicht auflösbar: auch die Anfrage selbst kann dann kein Ziel erreichen
    if not ips or any(_ip_gesperrt(i) for i in ips):
        raise Gesperrt("Diese Zieladresse ist gesperrt (Link-Local, Metadaten, Multicast oder reserviert)")
    return url


def hole(url, **kw):
    """requests.get nach Prüfung, ohne Weiterleitungen (eine Weiterleitung könnte auf ein gesperrtes Ziel zeigen)."""
    pruefe_url(url)
    kw["allow_redirects"] = False
    return requests.get(url, **kw)
