#!/usr/bin/env python3
"""White source card (outlet, real headline, date, site) for when a clean headline screenshot isn't possible.
Usage: python3 source_card.py "FOX40 News" "Exact headline" "fox40.com" "Dec 21, 2026" out.png"""
import sys
from PIL import Image, ImageDraw, ImageFont
F = "/usr/share/fonts/opentype/inter/Inter-"
def f(w, z): return ImageFont.truetype(F + w + ".otf", z)
outlet, headline, site, date, out = sys.argv[1:6]
o = Image.new("RGB", (808, 300), "white"); d = ImageDraw.Draw(o)
d.text((30, 22), outlet, font=f("Black", 34), fill="black"); d.line((30, 72, 778, 72), fill="#bbbbbb", width=2)
lines, cur = [], ""
for w in headline.split():
    t = (cur + " " + w).strip()
    if d.textlength(t, font=f("Bold", 38)) > 740: lines.append(cur); cur = w
    else: cur = t
lines.append(cur)
if len(lines) > 3: lines = lines[:3]; lines[2] += "…"
for i, l in enumerate(lines): d.text((30, 92 + 48 * i), l, font=f("Bold", 38), fill="black")
d.text((30, 258), f"{date}  ·  {site}", font=f("Medium", 22), fill="#555555"); o.save(out)
