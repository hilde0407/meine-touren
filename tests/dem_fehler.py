"""3.120.1 – Terrarium-Kacheln (PNG) mit möglichst echtem Gelände und gezielten Fehlern, für Browser-Tests und Bilder des 3D-Geländes (braucht numpy und Pillow).
Gelände: Rheingau-ähnlicher Hang (steigt nach Norden, Rebterrassen mit Stufen, Bachtäler, Rücken), Meter-genau aus Mercator-Pixeln der Stufe 20, damit alle Zoomstufen zusammenpassen.
Fehler (fehler=...): 'quelle' Stufe +S m ab Pixelspalte (nicht an Kachelgrenze) · 'rippe' eine Pixelspalte +S m · 'zeile' Stufe entlang einer Zeile · 'nodata' eine Spalte ohne Daten (0,0,0) ·
'kachel' Stufe genau an einer Kachelgrenze · 'graben' schmaler Graben (2 Pixel, -S m) · 'alpha' eine Pixelspalte mit Alpha 128 (teiltransparent: das Canvas verfälscht dort die Höhe) · None sauber."""
import io
import math

import numpy as np
from PIL import Image

LAT0, LON0 = 47.5 + 0.02, 11.8 + 0.02          # Mitte der Testwanderung


def _px20(lat, lon):
    n = 2 ** 20 * 256
    return (lon + 180) / 360 * n, (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n


PX0, PY0 = _px20(LAT0, LON0)
MPP20 = 156543.03392 * math.cos(math.radians(LAT0)) / 2 ** 20 * 256 / 256     # Meter je Pixel der Stufe 20 (Mercator-Maßstab; in der Rechnung Meter am Boden = Pixel * MPP20)


RELIEF = 0.0          # zusätzliche Rippen und Mulden (Weinberge, Seitentäler): Amplitude in m


def gelaende(E, N):
    """Höhe in m an Ost/Nord-Metern (numpy-Felder)."""
    h = 420 + 0.20 * N + 60 * np.sin(E / 900.0 + 0.4) * np.cos(N / 1300.0) + 28 * np.sin(E / 260.0 + N / 410.0)
    h = h + RELIEF * (np.sin(E / 95.0 + 0.3 * np.sin(N / 210.0)) * np.sin(N / 120.0 + 1.0) + 0.6 * np.sin(E / 37.0) * np.cos(N / 53.0))
    t = h / 4.0                                                  # Rebterrassen: weiche Stufen von 4 m
    h = 4.0 * (np.floor(t) + np.clip((t - np.floor(t) - 0.7) / 0.3, 0, 1)) * 0.55 + 0.45 * h
    h -= 34 * np.exp(-(((E - 300) + 0.35 * N) / 70.0) ** 2) * np.clip(N / 800.0 + 1, 0, 1)    # Bachtal
    w = np.clip((N + 900.0) / 300.0, 0, 1)                       # Rheinfläche: im Süden völlig eben bei 80 m
    w = w * w * (3 - 2 * w)
    return 80.0 * (1 - w) + h * w


def kachel(z, x, y, fehler=None, s=40.0, spalte=None):
    f = 2 ** (20 - z)
    gx = x * 256 + np.arange(256)
    gy = y * 256 + np.arange(256)
    px = (gx[None, :] + 0.5) * f
    py = (gy[:, None] + 0.5) * f
    E = (px - PX0) * MPP20
    N = -(py - PY0) * MPP20
    h = gelaende(E, N) + 0 * E
    if fehler:
        c0 = int(spalte if spalte is not None else math.floor((PX0 + 350 / MPP20) / f))          # Pixelspalte dieser Stufe, 350 m östlich der Mitte
        if fehler == "quelle":
            h = h + np.where(gx[None, :] >= c0, s, 0.0)
        elif fehler == "rippe":
            h = h + np.where(gx[None, :] == c0, s, 0.0)
        elif fehler == "zeile":
            r0 = int(math.floor((PY0 + 200 / MPP20) / f))
            h = h + np.where(gy[:, None] >= r0, s, 0.0)
        elif fehler == "graben":
            h = h - np.where((gx[None, :] >= c0) & (gx[None, :] < c0 + 2), s, 0.0)
        elif fehler == "kachel":
            kk = (c0 // 256 + 1) * 256
            h = h + np.where(gx[None, :] >= kk, s, 0.0)
    v = h + 32768.0
    r = np.floor(v / 256).astype(np.uint8)
    g = np.floor(v - r * 256.0).astype(np.uint8)
    b = np.floor((v - np.floor(v)) * 256.0).astype(np.uint8)
    a = np.full(h.shape, 255, np.uint8)
    if fehler == "alpha":
        c0 = int(spalte if spalte is not None else math.floor((PX0 + 350 / MPP20) / f))
        a = np.where(gx[None, :] == c0, 128, a).astype(np.uint8)
    rgba = np.stack([r, g, b, a], -1)
    if fehler == "nodata":
        c0 = int(spalte if spalte is not None else math.floor((PX0 + 350 / MPP20) / f))
        rgba[:, np.clip(c0 - x * 256, -1, 256) if 0 <= c0 - x * 256 < 256 else 0:(c0 - x * 256 + 1) if 0 <= c0 - x * 256 < 256 else 0, :3] = 0
    out = io.BytesIO()
    Image.fromarray(rgba, "RGBA").save(out, "PNG")
    return out.getvalue()
