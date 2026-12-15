"""Add an inner diagonal slash contour to zero glyphs in a .glyphspackage.

Usage: python add_slash.py <glyphs_dir> [--dry]
Edits zero.glyph, zero.tosf.glyph, zero.dnom.glyph in place (textual insert,
so the rest of the file formatting is untouched).
"""
import math
import re
import sys

import openstep_plist

GLYPHS = ["zero", "zero.tosf", "zero.dnom"]
# slash thickness = min(STEM_RATIO * side stem, COUNTER_RATIO * counter width)
# per-master stem ratio (ExtraLight masters get a relatively heavier slash so
# it does not look hairline next to the ring)
STEM_RATIO = {
    "F1F93986-3ED8-4AAE-84C4-CA3EEECDDFA0": 0.75,  # ExtraLight
    "D8D4984A-F5A5-43C0-BF2B-5708C10C5E92": 0.75,  # ExtraLight Italic
    "18203F29-5161-4D9B-8394-C173CC5E27D4": 0.63,  # SemiBold
    "8FF16B21-C988-4EC9-A448-39B9B4A4BD78": 0.63,  # SemiBold Italic
    "4121B50C-FD42-45C5-8FBE-41E76D98F91E": 0.63,  # Black
    "C92D7C27-2246-4784-91DF-7F4E0C5E615D": 0.63,  # Black Italic
}
COUNTER_RATIO = 0.36


def flatten(nodes, steps=32):
    """Glyphs node list (x, y, type) -> polygon points (closed path)."""
    pts = []
    n = len(nodes)
    # Start at the first on-curve node
    start = next(i for i, nd in enumerate(nodes) if nd[2] != "o")
    seq = nodes[start:] + nodes[:start]
    cur = seq[0]
    pts.append((cur[0], cur[1]))
    offs = []
    for nd in seq[1:] + [seq[0]]:
        if nd[2] == "o":
            offs.append(nd)
            continue
        if not offs:
            pts.append((nd[0], nd[1]))
        else:
            assert len(offs) == 2, offs
            p0, p1, p2, p3 = cur, offs[0], offs[1], nd
            for k in range(1, steps + 1):
                t = k / steps
                mt = 1 - t
                x = mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0]
                y = mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1]
                pts.append((x, y))
            offs = []
        cur = nd
    return pts[:-1]


def area(poly):
    a = 0
    for i in range(len(poly)):
        x0, y0 = poly[i]
        x1, y1 = poly[(i + 1) % len(poly)]
        a += x0 * y1 - x1 * y0
    return a / 2


def bbox(poly):
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return min(xs), min(ys), max(xs), max(ys)


def ray_hits(poly, origin, d):
    """Parameters s>0 where origin + s*d crosses the polygon."""
    hits = []
    ox, oy = origin
    dx, dy = d
    for i in range(len(poly)):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % len(poly)]
        ex, ey = bx - ax, by - ay
        den = dx * ey - dy * ex
        if abs(den) < 1e-12:
            continue
        s = ((ax - ox) * ey - (ay - oy) * ex) / den
        u = ((ax - ox) * dy - (ay - oy) * dx) / den
        if s > 0 and 0 <= u <= 1:
            hits.append(s)
    return sorted(hits)


def slash_for_layer(paths, stem_ratio):
    polys = [flatten(p) for p in paths]
    areas = [abs(area(p)) for p in polys]
    outer = polys[areas.index(max(areas))]
    inner = polys[areas.index(min(areas))]
    ox0, oy0, ox1, oy1 = bbox(outer)
    ix0, iy0, ix1, iy1 = bbox(inner)
    stem = ((ix0 - ox0) + (ox1 - ix1)) / 2
    cw = ix1 - ix0
    t = min(stem_ratio * stem, COUNTER_RATIO * cw)
    cx, cy = (ix0 + ix1) / 2, (iy0 + iy1) / 2
    L = math.hypot(cw, iy1 - iy0)
    d = (cw / L, (iy1 - iy0) / L)  # bottom-left -> top-right diagonal
    nrm = (-d[1], d[0])
    corners = {}
    for side in (+1, -1):
        base = (cx + side * nrm[0] * t / 2, cy + side * nrm[1] * t / 2)
        for direction in (+1, -1):
            dd = (direction * d[0], direction * d[1])
            s_in = ray_hits(inner, base, dd)[0]
            s_out = ray_hits(outer, base, dd)[0]
            assert s_out > s_in
            s = (s_in + s_out) / 2
            corners[(side, direction)] = (base[0] + dd[0] * s, base[1] + dd[1] * s)
    # quad: (+side, +dir) -> (-side, +dir) -> (-side, -dir) -> (+side, -dir)
    quad = [corners[(1, 1)], corners[(-1, 1)], corners[(-1, -1)], corners[(1, -1)]]
    if (area(quad) > 0) != (area(outer) > 0):
        quad.reverse()
    # Start the contour at the bottom-most point for a stable start node
    i0 = min(range(4), key=lambda i: (quad[i][1], quad[i][0]))
    quad = quad[i0:] + quad[:i0]
    quad = [(round(x), round(y)) for x, y in quad]
    return quad, dict(stem=round(stem), counter=round(cw), thickness=round(t))


def process(path, dry):
    text = open(path, encoding="utf-8").read()
    data = openstep_plist.loads(text, use_numbers=True)
    inserts = []  # (position, text)
    for layer in data["layers"]:
        paths = [s["nodes"] for s in layer.get("shapes", []) if "nodes" in s]
        assert len(paths) == 2, (path, layer["layerId"], len(paths))
        quad, info = slash_for_layer(paths, STEM_RATIO[layer["layerId"]])
        print(f"  {data['glyphname']:10s} {layer['layerId'][:8]} {info} {quad}")
        # locate this layer's foreground shapes list in the text
        lid = text.index(f'layerId = "{layer["layerId"]}";')
        shp = text.index("shapes = (\n", lid)
        # end of shapes list: match the parenthesis opened by "shapes = ("
        depth = 0
        i = text.index("(", shp)
        while True:
            c = text[i]
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    break
            i += 1
        end = i - 1  # the "\n" before the closing ")"
        node_txt = ",\n".join(f"({x},{y},l)" for x, y in quad)
        new = ",\n{\nclosed = 1;\nnodes = (\n" + node_txt + "\n);\n}"
        inserts.append((end, new))
    for pos, new in sorted(inserts, reverse=True):
        # text[pos-1] is the closing "}" of the last path
        assert text[pos - 1] == "}", text[pos - 20 : pos + 5]
        text = text[:pos] + new + text[pos:]
    # sanity: still parses, each layer now has 3 paths
    chk = openstep_plist.loads(text, use_numbers=True)
    for layer in chk["layers"]:
        assert sum("nodes" in s for s in layer["shapes"]) == 3
    if not dry:
        open(path, "w", encoding="utf-8").write(text)


if __name__ == "__main__":
    gdir = sys.argv[1]
    dry = "--dry" in sys.argv
    for g in GLYPHS:
        process(f"{gdir}/{g}.glyph", dry)
