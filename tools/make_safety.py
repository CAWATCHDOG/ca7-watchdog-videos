#!/usr/bin/env python3
"""Public Safety: daily vertical crime and safety short for the Watchdog channels.
Same layout and code as make_watchdog.py; only the settings below differ (Sam, Jan 1, 2027).
Usage: python3 make_safety.py safety.json out.mp4 [--stills]"""
import sys
sys.path.insert(0, "/home/claude/ca7-watchdog-videos/tools")
import make_watchdog as M
SAFE = (255, 196, 61)

def outro(im, d):
    def ctr(t, y, f, c): d.text(((M.W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=c)
    for k, ln in enumerate(("Look out", "for each other.")): ctr(ln, 640 + k * 135, M.font("Black", 116), M.INK)
    d.rounded_rectangle([80, 950, M.W - 80, 1160], 26, fill=(28, 22, 30)); d.rectangle([80, 970, 90, 1140], fill=SAFE)
    d.text((120, 982), "An arrest is not a conviction.", font=M.font("Bold", 48), fill=M.INK)
    d.text((120, 1056), "Everyone is presumed innocent", font=M.font("Medium", 40), fill=M.MUTED)
    d.text((120, 1102), "until proven guilty in court.", font=M.font("Medium", 40), fill=M.MUTED)
    ctr("Emergency: call 911.", 1205, M.font("Bold", 52), SAFE)
    ctr("Summaries of police reports and local news.", 1310, M.font("Medium", 36), M.MUTED)
    ctr(M.AI_LINE, 1385, M.font("Medium", 30), M.MUTED)
    M.outro_sticker(im)
    return im

# no tip box under the sticker (Sam, Jan 2, 2027); the "box" and "question" fields in the JSON are not shown
M.SHOW.update(title="PUBLIC SAFETY", bar=(30, 84, 190), area=("SACRAMENTO · ELK GROVE · GALT · LODI · EL DORADO COUNTY",),
              sticker=("KNOW YOUR STREETS",), hook=("KNOW", "YOUR", "STREETS!"), box=None, work="build_ps", outro=outro)
if __name__ == "__main__": M.main()
