#!/usr/bin/env python3
"""Rep Report: weekly vertical short on the area's House, State Senate and Assembly members.
Same layout and code as tools/make_watchdog.py; only the settings below differ (Sam, Jan 1, 2027).
Usage: python3 make_reps.py reps.json out.mp4 [--stills]"""
import sys
sys.path.insert(0, "/home/claude/ca7-watchdog-videos/tools")
import make_watchdog as M
GREEN = (70, 190, 145)

def outro(im, d):
    def ctr(t, y, f, c): d.text(((M.W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=c)
    for k, (ln, c) in enumerate((("They work", M.INK), ("for you.", M.INK), ("Stay in", GREEN), ("the loop.", GREEN))):
        ctr(ln, 620 + k * 122, M.font("Black", 120), c)
    ctr("Summaries of public records and official releases.", 1150, M.font("Medium", 36), M.MUTED)
    ctr("Read the full sources before you act.", 1198, M.font("Medium", 36), M.MUTED)
    ctr(M.AI_LINE, 1265, M.font("Medium", 30), M.MUTED)
    M.outro_sticker(im)
    return im

# no box at the bottom (Sam, Jan 2, 2027); the "box" and "question" fields in the JSON are not shown
M.SHOW.update(title="REP REPORT", bar=(32, 122, 92), area_size=25,
              area=("SOUTH SAC · ELK GROVE · GALT · WILTON · LODI", "PLACERVILLE · SHINGLE SPRINGS · EL DORADO HILLS"),
              sticker=("WHAT DID THEY DO THIS WEEK?",), hook=("WHAT DID", "THEY DO", "THIS WEEK?"),
              box=None, work="build_rr", outro=outro)
if __name__ == "__main__": M.main()
