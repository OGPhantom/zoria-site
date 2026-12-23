#!/usr/bin/env python3
"""Cuts the site's numerals font out of the app's own OFL file: digits and what stands between them.

    python3 tools/make-numerals.py        # needs fontTools and the app repo next to this one
"""
import pathlib
from fontTools import subset
from fontTools.ttLib import TTFont

SITE = pathlib.Path(__file__).resolve().parent.parent
FONTS = SITE.parent / "WhisperNotes/WhisperNotes/Fonts"

font = TTFont(FONTS / "SofiaSansExtraCondensed-ExtraBold.ttf")
opts = subset.Options(layout_features=["tnum", "kern"], name_IDs=["*"], hinting=False)
cut = subset.Subsetter(opts)
cut.populate(text="0123456789:.,– ")
cut.subset(font)
font.flavor = "woff"
font.save(SITE / "fonts/SofiaNumerals-ExtraBold.woff")
(SITE / "fonts/SofiaSans-OFL.txt").write_bytes((FONTS / "SofiaSansExtraCondensed-OFL.txt").read_bytes())
