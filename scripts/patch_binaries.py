"""Transplant the slashed-zero glyphs from the fontmake build into the shipped
binaries, leaving every other table/glyph untouched.

Usage: python patch_binaries.py <repo_dir> <build_dir> <python_for_ttfautohint>
"""
import copy
import os
import subprocess
import sys

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import ttProgram
from fontTools.varLib import instancer

REPO, BUILD, PY = sys.argv[1:4]
TMP = os.path.join(BUILD, "patch_tmp")
os.makedirs(TMP, exist_ok=True)

OUTLINE_GLYPHS = ["zero", "zero.tosf", "zero.dnom", "uni24EA"]  # simple glyphs in glyf
CFF_GLYPHS = ["zero", "zero.tf", "zero.tosf", "zero.dnom", "zero.numr", "uni2070", "uni2080", "uni24EA"]  # all are charstrings in CFF
NAMES = ["ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold", "ExtraBold", "Black"]
STYLES = NAMES + ["Italic" if n == "Regular" else n + "Italic" for n in NAMES]

MAXP_INSTR_FIELDS = [
    "maxZones", "maxTwilightPoints", "maxStorage", "maxFunctionDefs",
    "maxInstructionDefs", "maxStackElements", "maxSizeOfInstructions",
]


def bounds(font, g):
    gs = font.getGlyphSet()
    p = BoundsPen(gs)
    gs[g].draw(p)
    return p.bounds


def table_bytes(font, tag):
    return font[tag].compile(font)


def instr(glyph):
    return glyph.program.getBytecode() if hasattr(glyph, "program") else b""


def dependents(font, names):
    """Composite glyphs that (recursively) use any of `names`."""
    glyf = font["glyf"]
    found = set(names)
    changed = True
    while changed:
        changed = False
        for g in font.getGlyphOrder():
            if g in found or not glyf[g].isComposite():
                continue
            if any(c.glyphName in found for c in glyf[g].components):
                found.add(g)
                changed = True
    return sorted(found - set(names))


def copy_glyphs(dst, src, names):
    for g in names:
        assert dst["hmtx"][g] == src["hmtx"][g], (g, dst["hmtx"][g], src["hmtx"][g])
        dst["glyf"][g] = copy.deepcopy(src["glyf"][g])
    for f in MAXP_INSTR_FIELDS:
        if hasattr(src["maxp"], f):
            setattr(dst["maxp"], f, max(getattr(dst["maxp"], f), getattr(src["maxp"], f)))


def patch_static_ttf(style):
    ship_path = f"{REPO}/fonts/ttf/SNProSlashed-{style}.ttf"
    ship = TTFont(ship_path, recalcTimestamp=False)
    built = TTFont(f"{BUILD}/out/static/SNProSlashed-{style}.ttf")
    orig_bounds = {g: bounds(ship, g) for g in OUTLINE_GLYPHS}

    # 1. shipped font + new unhinted outlines -> ttfautohint with the
    #    project's own options, so global metrics come from the shipped outlines
    work = TTFont(ship_path, recalcTimestamp=False)
    for g in OUTLINE_GLYPHS:
        work["glyf"][g] = copy.deepcopy(built["glyf"][g])
        empty = ttProgram.Program()
        empty.fromBytecode(b"")
        work["glyf"][g].program = empty
    unhinted = f"{TMP}/{style}-unhinted.ttf"
    hinted = f"{TMP}/{style}-hinted.ttf"
    work.save(unhinted)
    subprocess.run([PY, "-I", "-m", "ttfautohint", "--detailed-info", unhinted, hinted], check=True)
    h = TTFont(hinted)

    # 2. sanity: the re-hint reproduces the shipped hinting for everything else
    for t in ["cvt ", "fpgm", "prep", "gasp"]:
        assert table_bytes(h, t) == table_bytes(ship, t), (style, t)
    deps = dependents(ship, OUTLINE_GLYPHS)
    for g in ship.getGlyphOrder():
        if g in OUTLINE_GLYPHS or g in deps:
            continue
        assert instr(h["glyf"][g]) == instr(ship["glyf"][g]), (style, g)

    # 3. take only the new glyphs (outline + instructions) into the shipped font
    for g in deps:
        # composites: only their instructions change, components stay the same
        assert [(c.glyphName, c.x, c.y) for c in h["glyf"][g].components] == [
            (c.glyphName, c.x, c.y) for c in ship["glyf"][g].components], (style, g)
    copy_glyphs(ship, h, OUTLINE_GLYPHS + deps)
    if style == "Regular":
        print("  re-hinted composites:", deps)
    for g in OUTLINE_GLYPHS:
        assert bounds(ship, g) == orig_bounds[g], (style, g)
        assert instr(ship["glyf"][g]), (style, g)
    ship.save(ship_path)
    return ship_path


def patch_woff2(path, source_path):
    w = TTFont(path, recalcTimestamp=False)
    src = TTFont(source_path)
    copy_glyphs(w, src, OUTLINE_GLYPHS + dependents(src, OUTLINE_GLYPHS))
    w.flavor = "woff2"
    w.save(path)
    # verify: everything but head is identical to the source ttf
    a, b = TTFont(path), TTFont(source_path)
    for t in a.keys():
        if t in ("GlyphOrder", "head"):
            continue
        assert table_bytes(a, t) == table_bytes(b, t), (path, t)


def patch_static_otf(style):
    ship_path = f"{REPO}/fonts/otf/SNProSlashed-{style}.otf"
    ship = TTFont(ship_path, recalcTimestamp=False)
    built = TTFont(f"{BUILD}/out/static/SNProSlashed-{style}.otf")
    orig_bounds = {g: bounds(ship, g) for g in CFF_GLYPHS}
    top = ship["CFF "].cff.topDictIndex[0]
    priv = top.Private
    bgs = built.getGlyphSet()
    for g in CFF_GLYPHS:
        width = ship["hmtx"][g][0]
        assert width == built["hmtx"][g][0]
        w = None if width == priv.defaultWidthX else width - priv.nominalWidthX
        pen = T2CharStringPen(w, None)
        bgs[g].draw(pen)
        cs = pen.getCharString(private=priv, globalSubrs=top.CharStrings.globalSubrs)
        top.CharStrings[g] = cs
    ship.save(ship_path)
    chk = TTFont(ship_path)
    for g in CFF_GLYPHS:
        assert bounds(chk, g) == orig_bounds[g], (style, g, bounds(chk, g), orig_bounds[g])
    return ship_path


def patch_variable(ship_path, built_vf, ital):
    ship = TTFont(ship_path, recalcTimestamp=False)
    flavor = ship.flavor
    pinned = instancer.instantiateVariableFont(
        TTFont(built_vf), {"ital": ital}, updateFontNames=False
    )
    assert pinned.getGlyphOrder() == ship.getGlyphOrder()
    # sanity: an untouched glyph produces the same outline at several weights
    for wght in (200, 400, 650, 900):
        a = instancer.instantiateVariableFont(copy.deepcopy(ship), {"wght": wght})
        b = instancer.instantiateVariableFont(copy.deepcopy(pinned), {"wght": wght})
        for g in ("o", "O", "eight"):
            assert bounds(a, g) == bounds(b, g), (ship_path, wght, g, bounds(a, g), bounds(b, g))
    for g in OUTLINE_GLYPHS:
        assert ship["hmtx"][g] == pinned["hmtx"][g]
        ship["glyf"][g] = copy.deepcopy(pinned["glyf"][g])
        ship["gvar"].variations[g] = copy.deepcopy(pinned["gvar"].variations[g])
    ship.flavor = flavor
    ship.save(ship_path)


if __name__ == "__main__":
    for style in STYLES:
        ttf = patch_static_ttf(style)
        patch_woff2(f"{REPO}/fonts/webfonts/SNProSlashed-{style}.woff2", ttf)
        patch_static_otf(style)
        print("patched", style, flush=True)
    vf = f"{BUILD}/out/var/SNProSlashed-VF.ttf"
    patch_variable(f"{REPO}/fonts/variable/SNProSlashed[wght].ttf", vf, 0)
    patch_variable(f"{REPO}/fonts/variable/SNProSlashed-Italic[wght].ttf", vf, 1)
    patch_variable(f"{REPO}/fonts/webfonts/SNProSlashed[ital,wght].woff2", vf, 1)
    print("patched variable fonts")
