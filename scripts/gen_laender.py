"""Erzeugt app/laender_europa.json (vereinfachte Ländergrenzen Europas) aus Natural Earth 1:10m "Admin 0 - Countries" (Public Domain).

Aufruf: python scripts/gen_laender.py <ne_10m_admin_0_countries.geojson> [Toleranz in Grad, Standard 0.0015]
Quelle: https://github.com/nvkelso/natural-earth-vector (geojson/ne_10m_admin_0_countries.geojson), https://www.naturalearthdata.com/ – gemeinfrei (Public Domain).
Ausgabe: je Land Ringe als ganze Zahlen in 1e-4 Grad (ca. 11 m), Differenzen zum Vorpunkt (Delta-Kodierung), Douglas-Peucker-vereinfacht."""
import json
import math
import sys

EUROPA = ["AL", "AD", "AT", "BY", "BE", "BA", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IS", "IE", "IT", "XK", "LV", "LI", "LT", "LU", "MT", "MD", "MC",
          "ME", "NL", "MK", "NO", "PL", "PT", "RO", "SM", "RS", "SK", "SI", "ES", "SE", "CH", "UA", "GB", "VA", "TR"]
BOX = (34.0, -25.0, 72.0, 45.0)      # lat_min, lon_min, lat_max, lon_max: Teile außerhalb (Übersee, Spitzbergen-Rand, Asien) entfallen
ISO_FIX = {"France": "FR", "Norway": "NO", "Kosovo": "XK"}


def rdp(pts, tol):
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = pts[a], pts[b]
        dx, dy = x2 - x1, y2 - y1
        n = dx * dx + dy * dy
        best, bi = -1.0, None
        for i in range(a + 1, b):
            x, y = pts[i]
            if n == 0:
                d = math.hypot(x - x1, y - y1)
            else:
                t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / n))
                d = math.hypot(x - (x1 + t * dx), y - (y1 + t * dy))
            if d > best:
                best, bi = d, i
        if best > tol:
            keep[bi] = True
            stack += [(a, bi), (bi, b)]
    return [p for p, k in zip(pts, keep) if k]


def main(src, tol=0.0015):
    fe = json.load(open(src, encoding="utf-8"))["features"]
    out = {}
    for f in fe:
        p = f["properties"]
        iso = p.get("ISO_A2_EH") if p.get("ISO_A2_EH", "-99") != "-99" else p.get("ISO_A2")
        if iso in (None, "-99"):
            iso = ISO_FIX.get(p.get("NAME"))
        if iso not in EUROPA:
            continue
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        res = []
        for poly in polys:
            ring0 = poly[0]
            lons, lats = [c[0] for c in ring0], [c[1] for c in ring0]
            if max(lats) < BOX[0] or min(lats) > BOX[2] or max(lons) < BOX[1] or min(lons) > BOX[3]:
                continue
            rings = []
            for ri, ring in enumerate(poly):
                s = rdp([(c[0], c[1]) for c in ring], tol)
                if len(s) < 4:
                    if ri == 0:
                        rings = None        # Außenring zu klein: Teilfläche entfällt
                        break
                    continue
                prev, d = (0, 0), []
                for x, y in s:
                    cur = (round(y * 1e4), round(x * 1e4))
                    d += [cur[0] - prev[0], cur[1] - prev[1]]
                    prev = cur
                rings.append(d)
            if rings:
                res.append(rings)
        if res:
            out.setdefault(iso, []).extend(res)
    data = {"quelle": "Natural Earth 1:10m Admin 0 Countries (Public Domain), vereinfacht (Douglas-Peucker %s Grad); Koordinaten in 1e-4 Grad als Differenzen (lat, lon)" % tol, "laender": out}
    with open("app/laender_europa.json", "w", encoding="utf-8") as fh:
        json.dump(data, fh, separators=(",", ":"))


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 0.0015)
