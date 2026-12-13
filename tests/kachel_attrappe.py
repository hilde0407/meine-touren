"""3.107.0 – Kachel-Attrappen mit Landschaft für Screenshots des 3D-Flugs (tests/test_gleitschirm_3107_ui.py mit TS_SHOTS, und von Hand).
Erzeugt zusammenhängendes Gelände (Terrarium-Höhenkacheln aus einer Weltfunktion, an den Kachelgrenzen stetig) sowie Karten- und Satellitenbilder, deren Farbe von der Höhe abhängt
und die mit der Stufe feiner werden (Rauschen, Raster), damit man die Bodenauflösung sieht. Braucht Pillow (nur dann, wenn TS_SHOTS gesetzt ist; sonst werden die einfachen Attrappen der Tests benutzt)."""
import functools
import io
import math
import random
import struct


def _lonlat(z, x, y, px, py):
    n = 2 ** z
    lon = (x + px) / n * 360 - 180
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (y + py) / n))))
    return lon, lat


def hoehe(lon, lat):
    r = abs(math.sin(lon * 60 + lat * 35))
    return (1150 + 380 * math.sin(lon * 38 + 1) * math.cos(lat * 47) + 200 * math.sin(lon * 130 + lat * 90) * math.cos(lat * 71 - lon * 20)
            + 170 * (r - 0.5) + 60 * math.sin(lon * 600 + 2) * math.cos(lat * 500) + 6 * math.sin(lon * 2300) * math.cos(lat * 2100))


def _raster(z, x, y, n=32):
    """(n+1)×(n+1) Höhen über die Kachel (Rand gehört zur Nachbarkachel: stetig)."""
    return [[hoehe(*_lonlat(z, x, y, i / n, j / n)) for i in range(n + 1)] for j in range(n + 1)]


@functools.lru_cache(maxsize=4096)
def dem_png(z, x, y):
    from PIL import Image
    n = 32
    h = _raster(z, x, y, n)
    im = Image.new("F", (n + 1, n + 1))
    im.putdata([v + 32768 for r in h for v in r])
    im = im.resize((256, 256), Image.BICUBIC)
    vals = struct.unpack("256x256f".replace("256x256", str(256 * 256)), im.tobytes())
    out = bytearray()
    for e in vals:
        e = min(max(e, 0.0), 65535.99)
        k = int(e)
        out += bytes((k // 256, k % 256, int((e - k) * 256)))
    rgb = Image.frombytes("RGB", (256, 256), bytes(out))
    b = io.BytesIO(); rgb.save(b, "PNG")
    return b.getvalue()


def _farbe(h, sat):
    t = max(0.0, min(1.0, (h - 750) / 1200))
    if t < 0.35:
        k = t / 0.35; c = (70 + 40 * k, 120 + 20 * k, 60 + 20 * k)                       # Wald/Wiese
    elif t < 0.75:
        k = (t - 0.35) / 0.4; c = (110 + 60 * k, 140 - 20 * k, 80 + 40 * k)             # Alm, Fels
    else:
        k = (t - 0.75) / 0.25; c = (170 + 80 * k, 165 + 85 * k, 150 + 100 * k)          # Schnee
    if not sat:
        c = tuple(150 + 0.45 * (v - 120) + 30 for v in c)                              # Karte: heller, blasser
    return c


@functools.lru_cache(maxsize=4096)
def tex_png(stil, z, x, y):
    from PIL import Image, ImageChops, ImageDraw
    n = 32
    h = _raster(z, x, y, n)
    sat = stil == "sat"
    im = Image.new("RGB", (n, n))
    px = []
    for j in range(n):
        for i in range(n):
            # Beleuchtung aus der Neigung
            dx = h[j][min(n, i + 1)] - h[j][max(0, i - 1)]
            dy = h[min(n, j + 1)][i] - h[max(0, j - 1)][i]
            l = max(0.55, min(1.35, 1 + (-dx * 0.5 - dy * 0.6) / (3000 / 2 ** max(0, z - 12) + 30)))
            c = _farbe(h[j][i], sat)
            px.append(tuple(max(0, min(255, int(v * l))) for v in c))
    im.putdata(px)
    im = im.resize((256, 256), Image.BICUBIC)
    # Feinzeichnung, die mit der Stufe zunimmt (Wald-/Fels-Rauschen); Satellit kräftiger als Karte
    rnd = random.Random(z * 1000003 + x * 7919 + y)
    amp = (28 if sat else 10) * (0.6 + min(1.0, max(0, z - 12) / 6))
    nz = Image.effect_noise((256, 256), 40).convert("RGB")
    nz = ImageChops.add(Image.new("RGB", (256, 256), (128, 128, 128)), nz, scale=1.0, offset=-128)
    im = Image.blend(im, ImageChops.multiply(im, nz.point(lambda v: 160 + v // 2)), min(1.0, amp / 40))
    d = ImageDraw.Draw(im)
    if not sat:
        for _ in range(3):                                                              # „Straßen“
            y0 = rnd.randint(20, 235); d.line([(0, y0), (80, y0 + rnd.randint(-30, 30)), (170, y0 + rnd.randint(-40, 40)), (255, y0 + rnd.randint(-30, 30))], fill=(255, 255, 255), width=2 + (z >= 16))
        d.rectangle([0, 0, 255, 255], outline=(205, 205, 205))
    else:
        d.rectangle([0, 0, 255, 255], outline=tuple(max(0, v - 18) for v in im.getpixel((2, 2))))
    b = io.BytesIO(); im.save(b, "PNG")
    return b.getvalue()


def png(stil, z, x, y):
    """PNG der Kachel; wird zusätzlich in /tmp/mt-3d-kachelattrappe/ abgelegt (spart bei Wiederholung die Rechenzeit)."""
    import os
    d = os.path.join(os.environ.get("TMPDIR", "/tmp"), "mt-3d-kachelattrappe", stil, str(z), str(x))
    f = os.path.join(d, f"{y}.png")
    try:
        with open(f, "rb") as fh:
            return fh.read()
    except OSError:
        pass
    b = dem_png(z, x, y) if stil == "dem" else tex_png(stil, z, x, y)
    os.makedirs(d, exist_ok=True)
    with open(f, "wb") as fh:
        fh.write(b)
    return b
