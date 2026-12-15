"""Rename the font family inside the binaries in fonts/ from "SN Pro" to
"SN Pro Slashed", and rename the files to match (SNPro-* -> SNProSlashed-*).

Only naming changes: name table records for family/full/PostScript/unique
names (copyright, license, vendor and designer records are kept), variable
instance PostScript names, and the CFF font name/FamilyName/FullName.

Usage: python scripts/rename_family.py <fonts_dir>
Safe to run more than once (already-renamed names are left alone).
"""
import os
import re
import sys

from fontTools.ttLib import TTFont

OLD_FAMILY, NEW_FAMILY = "SN Pro", "SN Pro Slashed"
OLD_PS, NEW_PS = "SNPro", "SNProSlashed"

# family (1, 16, 21), unique ID (3), full name (4), PostScript name (6),
# typographic/WWS names (18 compatible full), variations PS prefix (25)
NAME_IDS = {1, 3, 4, 6, 16, 18, 21, 25}

FAMILY_RE = re.compile(re.escape(OLD_FAMILY) + r"(?! Slashed)")
PS_RE = re.compile(re.escape(OLD_PS) + r"(?!Slashed)")


def rename_str(s):
    return PS_RE.sub(NEW_PS, FAMILY_RE.sub(NEW_FAMILY, s))


def rename_font(path):
    font = TTFont(path, recalcTimestamp=False)
    ids = set(NAME_IDS)
    if "fvar" in font:
        ids |= {i.postscriptNameID for i in font["fvar"].instances if i.postscriptNameID != 0xFFFF}
    changed = []
    for rec in font["name"].names:
        if rec.nameID not in ids:
            continue
        old = rec.toUnicode()
        new = rename_str(old)
        if new != old:
            rec.string = new
            changed.append((rec.nameID, old, new))
    if "CFF " in font:
        cff = font["CFF "].cff
        top = cff.topDictIndex[0]
        cff.fontNames = [rename_str(n) for n in cff.fontNames]
        for attr in ("FamilyName", "FullName"):
            if hasattr(top, attr):
                setattr(top, attr, rename_str(getattr(top, attr)))
    font.save(path)
    return changed


def main(fonts_dir):
    for root, _, files in os.walk(fonts_dir):
        for name in sorted(files):
            if not name.endswith((".otf", ".ttf", ".woff2", ".woff")):
                continue
            path = os.path.join(root, name)
            rename_font(path)
            new_name = PS_RE.sub(NEW_PS, name, count=1) if name.startswith(OLD_PS) else name
            if new_name != name:
                os.rename(path, os.path.join(root, new_name))
            print(os.path.join(root, new_name))


if __name__ == "__main__":
    main(sys.argv[1])
