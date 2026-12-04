"""Prepare the base map of the Asia–Europe corridor from Natural Earth 1:50m (public domain).

Usage:
    python scripts/geo.py --ne path/to/natural-earth-vector/geojson

Writes assets/geo/basemap.json: land polygons, land borders and large lakes, clipped to the
corridor window, simplified (Douglas–Peucker) and rounded to 0.01°. Made with Natural Earth.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOX = (-32.0, -52.0, 152.0, 68.0)  # west, south, east, north (a margin around the visible window)
TOL = 0.035  # degrees, Douglas–Peucker tolerance
MIN_AREA = 0.04  # square degrees: drop specks


def clip_ring(ring: list, box: tuple) -> list:
    """Sutherland–Hodgman clip of a closed ring to an axis-aligned box."""
    w, s, e, n = box
    edges = [(lambda p: p[0] >= w, lambda a, b: (w, a[1] + (b[1] - a[1]) * (w - a[0]) / (b[0] - a[0]))),
             (lambda p: p[0] <= e, lambda a, b: (e, a[1] + (b[1] - a[1]) * (e - a[0]) / (b[0] - a[0]))),
             (lambda p: p[1] >= s, lambda a, b: (a[0] + (b[0] - a[0]) * (s - a[1]) / (b[1] - a[1]), s)),
             (lambda p: p[1] <= n, lambda a, b: (a[0] + (b[0] - a[0]) * (n - a[1]) / (b[1] - a[1]), n))]
    out = ring
    for inside, cut in edges:
        if not out:
            break
        src, out = out, []
        for i, cur in enumerate(src):
            prev = src[i - 1]
            if inside(cur):
                if not inside(prev):
                    out.append(cut(prev, cur))
                out.append(cur)
            elif inside(prev):
                out.append(cut(prev, cur))
    return out


def clip_line(line: list, box: tuple) -> list[list]:
    """Keep the parts of a polyline whose points fall in the box (borders are short, this is enough)."""
    w, s, e, n = box
    parts, cur = [], []
    for p in line:
        if w <= p[0] <= e and s <= p[1] <= n:
            cur.append(p)
        elif cur:
            parts.append(cur)
            cur = []
    if cur:
        parts.append(cur)
    return [q for q in parts if len(q) > 1]


def dp(points: list, tol: float) -> list:
    if len(points) < 3:
        return points
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        a, b = stack.pop()
        ax, ay = points[a]
        bx, by = points[b]
        dx, dy = bx - ax, by - ay
        nn = (dx * dx + dy * dy) ** 0.5 or 1e-12
        best, idx = 0.0, -1
        for i in range(a + 1, b):
            px, py = points[i]
            d = abs(dy * px - dx * py + bx * ay - by * ax) / nn
            if d > best:
                best, idx = d, i
        if best > tol and idx > 0:
            keep[idx] = True
            stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(points, keep) if k]


def dp_ring(ring: list, tol: float) -> list:
    """Simplify a closed ring: split it at the point farthest from its start, simplify both halves."""
    r = ring[:-1] if ring[0] == ring[-1] else ring
    if len(r) < 4:
        return r + [r[0]]
    x0, y0 = r[0]
    k = max(range(len(r)), key=lambda i: (r[i][0] - x0) ** 2 + (r[i][1] - y0) ** 2)
    a = dp(r[: k + 1], tol)
    b = dp(r[k:] + [r[0]], tol)
    return a + b[1:]


def area(r: list) -> float:
    return abs(sum(r[i - 1][0] * r[i][1] - r[i][0] * r[i - 1][1] for i in range(len(r)))) / 2


def rnd(r: list) -> list:
    out = []
    for x, y in r:
        q = [round(x, 2), round(y, 2)]
        if not out or q != out[-1]:
            out.append(q)
    return out


def polygons(path: Path, min_area: float) -> list:
    rings = []
    for f in json.loads(path.read_text())["features"]:
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poly in polys:
            for ring in poly[:1]:  # outer rings only; holes are lakes, drawn separately
                c = clip_ring([tuple(p[:2]) for p in ring], BOX)
                if len(c) < 4 or area(c) < min_area:
                    continue
                r = rnd(dp_ring(c, TOL))
                if len(r) >= 4:
                    rings.append(r)
    return rings


def lines(path: Path) -> list:
    out = []
    for f in json.loads(path.read_text())["features"]:
        g = f["geometry"]
        ls = g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]]
        for line in ls:
            for part in clip_line([tuple(p[:2]) for p in line], BOX):
                r = rnd(dp(part, TOL))
                if len(r) > 1:
                    out.append(r)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ne", type=Path, required=True)
    a = ap.parse_args()
    data = {"source": "Made with Natural Earth (1:50m), public domain. Clipped and simplified for Narrows.",
            "land": polygons(a.ne / "ne_50m_land.geojson", MIN_AREA),
            "lakes": polygons(a.ne / "ne_50m_lakes.geojson", 0.6),
            "borders": lines(a.ne / "ne_50m_admin_0_boundary_lines_land.geojson")}
    out = ROOT / "assets" / "geo" / "basemap.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, separators=(",", ":")))
    pts = sum(len(r) for k in ("land", "lakes", "borders") for r in data[k])
    print(f"{out.name}: {len(data['land'])} land rings, {len(data['borders'])} borders, {pts} points, {out.stat().st_size // 1024} KB")
