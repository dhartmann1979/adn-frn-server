#!/usr/bin/env python3
"""Small world map for the visitor statistics of the authoring system → static/worldmap.json {"w","h","countries": {"DE": "M…"}}.

Source: world-atlas (countries-110m.json, ISC licence; geometry from Natural Earth, public domain) – `npm install world-atlas@2`.
    python3 tools/worldmap/make.py node_modules/world-atlas/countries-110m.json
Projection: Equal Earth (good for a small map, areas true), 1000 × 487, coordinates rounded to 0.1.
"""
import json
import math
import sys
from pathlib import Path

import pycountry

src = json.load(open(sys.argv[1]))
OUT = Path(__file__).resolve().parents[2] / "static" / "worldmap.json"
sc, tr = src["transform"]["scale"], src["transform"]["translate"]
arcs = []
for arc in src["arcs"]:                                    # delta-decoded, quantized arcs → lon/lat
    x = y = 0
    pts = []
    for dx, dy in arc:
        x += dx; y += dy
        pts.append((x * sc[0] + tr[0], y * sc[1] + tr[1]))
    arcs.append(pts)

A1, A2, A3, A4 = 1.340264, -0.081106, 0.000893, 0.003796
M = math.sqrt(3) / 2


def equal_earth(lon, lat):
    l, p = math.radians(lon), math.radians(lat)
    t = math.asin(M * math.sin(p))
    t2 = t * t; t6 = t2 * t2 * t2
    x = l * math.cos(t) / (M * (A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2)))
    y = t * (A1 + A2 * t2 + t6 * (A3 + A4 * t2))
    return x, y


XMAX = equal_earth(180, 0)[0]
YMAX = equal_earth(0, 90)[1]
W = 1000
H = round(W * YMAX / XMAX)


def proj(lon, lat):
    x, y = equal_earth(lon, lat)
    return (x / XMAX + 1) * W / 2, (1 - y / YMAX) * H / 2


def ring(idx):
    pts = []
    for i in idx:
        a = arcs[i] if i >= 0 else list(reversed(arcs[~i]))
        pts += a if not pts else a[1:]
    return pts


def d_of(rings):
    out = []
    for r in rings:
        p = [proj(*pt) for pt in r]
        if len(p) < 3:
            continue
        parts, cur = [], [p[0]]
        for a, b in zip(p, p[1:]):
            if abs(b[0] - a[0]) > W / 2:                     # crosses the 180° line (Fiji, Russia …): new piece, no line across the map
                parts.append(cur); cur = []
            cur.append(b)
        parts.append(cur)
        for q in parts:
            if len(q) >= 2:
                out.append("M" + f"{q[0][0]:.1f},{q[0][1]:.1f}" + "L" + " ".join(f"{x:.1f},{y:.1f}" for x, y in q[1:]) + ("Z" if len(parts) == 1 else ""))
    return "".join(out)


countries = {}
names = {}
for g in src["objects"]["countries"]["geometries"]:
    num = g.get("id")
    c = pycountry.countries.get(numeric=str(num).zfill(3)) if num else None
    cc = c.alpha_2 if c else {"Kosovo": "XK", "N. Cyprus": "CY", "Somaliland": "SO"}.get(g.get("properties", {}).get("name"), "")
    if not cc or cc == "AQ":                                 # Antarctica: no visitors, and it would stretch across the whole map
        continue
    polys = [g["arcs"]] if g["type"] == "Polygon" else g["arcs"] if g["type"] == "MultiPolygon" else []
    d = "".join(d_of([ring(r) for r in poly]) for poly in polys)
    countries[cc] = countries.get(cc, "") + d
    names[cc] = c.name if c else g.get("properties", {}).get("name", cc)
OUT.write_text(json.dumps({"w": W, "h": H, "source": "world-atlas 110m (Natural Earth, public domain) · Equal Earth",
                           "countries": countries, "names": names}, separators=(",", ":")), encoding="utf-8")
print(f"{len(countries)} countries → {OUT} ({OUT.stat().st_size // 1024} KB), {W}×{H}")
