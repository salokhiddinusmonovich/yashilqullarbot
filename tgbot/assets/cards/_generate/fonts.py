"""Onest сайта (woff2 по кускам) → обычные ttf для Pillow. python fonts.py <сайт>/src/assets/fonts <куда>"""
import sys, tempfile, os
from fontTools.merge import Merger, Options
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
src, out = sys.argv[1:3]
for w in (500, 700, 800):
    parts = []
    for p in ("latin", "latin-ext", "cyrillic", "cyrillic-ext"):
        f = instantiateVariableFont(TTFont(f"{src}/onest-{p}-wght-normal.woff2"), {"wght": w})
        f.flavor = None
        for tag in ("STAT", "GSUB", "GDEF"):
            if tag in f: del f[tag]
        parts.append(os.path.join(tempfile.mkdtemp(), p + ".ttf")); f.save(parts[-1])
    m = Merger(Options(drop_tables=["DSIG"])).merge(parts)
    m.save(f"{out}/Onest-{w}.ttf")
