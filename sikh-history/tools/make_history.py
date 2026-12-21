#!/usr/bin/env python3
"""Daily "Today in Sikh History" video. usage: make_history.py day.json out.mp4 [--stills]
Reuses the drawing, voice and mixing code of hukamnama/tools/make_hukam.py.
Section: label_pa,label_en,head_pa,pa,en,vo,scene(fort|river|gurdwara|mountains|book|village)."""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "hukamnama", "tools"))
import make_hukam as m
from make_hukam import W, H, FPS, GOLD, GOLD_D, WHITE, SOFT, gfont, lfont, block, chip
BASE, LIMIT = 1590, 1335          # ground line of the picture; text must end above LIMIT
FAR, NEAR = (40, 50, 92), (24, 31, 62)

def scene(im, kind):
    """Plain silhouettes only. No people are ever drawn."""
    S = 2; L = Image.new("RGBA", (W * S, 300 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    R = lambda x0, y0, x1, y1, c: d.rectangle((x0 * S, y0 * S, x1 * S, y1 * S), fill=c)
    P = lambda pts, c: d.polygon([(x * S, y * S) for x, y in pts], fill=c)
    El = lambda x0, y0, x1, y1, c: d.ellipse((x0 * S, y0 * S, x1 * S, y1 * S), fill=c)
    P([(50, 300), (50, 210), (230, 130), (400, 215), (600, 110), (800, 210), (930, 150), (1030, 205), (1030, 300)], FAR)
    if kind == "mountains":
        P([(50, 300), (50, 250), (300, 60), (520, 260), (720, 80), (1030, 270), (1030, 300)], NEAR)
    elif kind == "fort":
        R(270, 150, 810, 300, NEAR)
        for x in range(270, 810, 45): R(x, 128, x + 25, 152, NEAR)
        for x in (225, 775):
            R(x, 90, x + 80, 300, NEAR)
            for k in range(3): R(x + k * 30, 70, x + k * 30 + 20, 92, NEAR)
        R(500, 215, 580, 300, GOLD_D); El(500, 178, 580, 255, GOLD_D)
        for x in (258, 808, 380, 690): R(x, 180, x + 12, 208, GOLD)
    elif kind == "river":
        R(50, 215, 1030, 300, NEAR)
        for r in range(4):
            pts = [(x * S, (232 + r * 18 + 5 * np.sin(x / 38 + r * 1.7)) * S) for x in range(60, 1021, 6)]
            d.line(pts, fill=GOLD_D if r % 2 == 0 else (90, 105, 150), width=3 * S)
    elif kind == "gurdwara":
        R(330, 170, 750, 300, NEAR); R(420, 120, 660, 172, NEAR)
        El(455, 30, 625, 160, GOLD_D); P([(520, 45), (540, -2), (560, 45)], GOLD_D)
        for x in (330, 690): El(x, 128, x + 60, 190, GOLD_D); P([(x + 24, 134), (x + 30, 108), (x + 36, 134)], GOLD_D)
        for x in (370, 450, 590, 670): R(x, 225, x + 40, 300, GOLD_D); El(x, 205, x + 40, 245, GOLD_D)
        R(515, 210, 565, 300, GOLD); El(515, 185, 565, 235, GOLD)
    elif kind == "book":
        P([(540, 130), (300, 95), (300, 245), (540, 280)], (214, 200, 165)); P([(540, 130), (780, 95), (780, 245), (540, 280)], (236, 224, 192))
        for k in range(5):
            d.line([(325 * S, (125 + k * 24) * S), (515 * S, (152 + k * 24) * S)], fill=(150, 132, 95), width=3 * S)
            d.line([(565 * S, (152 + k * 24) * S), (755 * S, (125 + k * 24) * S)], fill=(150, 132, 95), width=3 * S)
        P([(280, 300), (540, 280), (800, 300)], GOLD_D)
    else:  # village
        for x, w, h in ((150, 130, 100), (300, 160, 130), (490, 120, 90), (640, 170, 140), (840, 120, 95)):
            R(x, 300 - h, x + w, 300, NEAR); R(x + w // 2 - 8, 300 - h + 35, x + w // 2 + 8, 300 - h + 58, GOLD)
    L = L.resize((W, 300), Image.LANCZOS); im.paste(L, (0, BASE - 300), L)
    ImageDraw.Draw(im).line((52, BASE, W - 52, BASE), fill=GOLD_D, width=2)

def base(bg, j, kind):
    im = bg.copy(); scene(im, kind); d = ImageDraw.Draw(im)
    d.text((W / 2, 112), "ਅੱਜ ਦਾ ਸਿੱਖ ਇਤਿਹਾਸ", font=gfont(64, "Bold"), fill=GOLD, anchor="ma")
    d.text((W / 2, 214), "TODAY IN SIKH HISTORY", font=lfont(32, "SemiBold"), fill=WHITE, anchor="ma")
    d.text((W / 2, 262), j["date_en"], font=lfont(28), fill=SOFT, anchor="ma")
    d.line((W / 2 - 160, 318, W / 2 + 160, 318), fill=GOLD_D, width=2)
    d.text((W / 2, 1612), "AI voice (Meta MMS)", font=lfont(24), fill=(130, 140, 165), anchor="ma")
    return im, d

def card(bg, j, s, first):
    im, d = base(bg, j, s.get("scene", "village")); y = 360
    if first:
        d.text((W / 2, y - 10), j["year"], font=lfont(110, "Bold"), fill=GOLD, anchor="ma"); y += 150
    y = chip(d, y, s["label_pa"], s["label_en"]) + 34
    y = block(d, y, s["head_pa"], gfont(58, "Bold"), GOLD, lh=1.45) + 18
    y = block(d, y, s["pa"], gfont(48), WHITE, lh=1.5) + 26
    d.line((W / 2 - 90, y, W / 2 + 90, y), fill=GOLD_D, width=2); y += 28
    return im, block(d, y, s["en"], lfont(42), SOFT, lh=1.38)

def close(bg, j):
    im, d = base(bg, j, "gurdwara")
    y = chip(d, 390, "ਯਾਦ ਰੱਖੀਏ", "REMEMBER") + 60
    y = block(d, y, j["lesson_pa"], gfont(54, "SemiBold"), GOLD, lh=1.5) + 34
    y = block(d, y, j["lesson_en"], lfont(42, "Medium"), WHITE, lh=1.35) + 50
    if j.get("date_note_en"): y = block(d, y, j["date_note_en"], lfont(29), SOFT, lh=1.4) + 24
    return im, block(d, y, "Sources: " + j["sources_short"], lfont(29), SOFT, lh=1.4)

def main():
    j = json.load(open(sys.argv[1])); out = os.path.abspath(sys.argv[2])
    bd = os.path.join(os.path.dirname(out), "build_sh"); os.makedirs(bd, exist_ok=True)
    bg = m.background(); cards = []; vos = []
    for i, s in enumerate(j["sections"]):
        im, y = card(bg, j, s, i == 0); cards.append(im); vos.append(s["vo"])
        if y > LIMIT: print(f"WARNING: text too long ({y} > {LIMIT}) card {i}")
    im, y = close(bg, j); cards.append(im); vos.append(j["outro_vo"])
    if y > LIMIT: print(f"WARNING: text too long ({y} > {LIMIT}) closing card")
    for i, c in enumerate(cards): c.save(f"{bd}/card_{i}.png")
    if "--stills" in sys.argv: return
    run = lambda *a: subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)
    v = open(f"{bd}/list.txt", "w"); a = open(f"{bd}/alist.txt", "w"); total = 0
    for i, t in enumerate(vos):
        dur = m.tts(t, f"{bd}/vo_{i}.wav", None, "pa"); lead = 0.25 if i == 0 else 0.5
        sd = round((lead + dur + 0.7) * FPS) / FPS
        run("-f", "lavfi", "-i", f"anullsrc=r=24000:cl=mono:d={lead}", "-i", f"{bd}/vo_{i}.wav", "-filter_complex",
            f"[0][1]concat=n=2:v=0:a=1,apad=whole_dur={sd}", "-t", str(sd), f"{bd}/seg_{i}.wav")
        run("-framerate", str(FPS), "-i", f"{bd}/card_{i}.png", "-vf", f"format=yuv420p,loop=-1:1,trim=duration={sd},"
            + ("" if i == 0 else "fade=in:st=0:d=0.4,") + f"fade=out:st={sd-0.4}:d=0.4", "-c:v", "libx264", "-crf", "18",
            "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS), f"{bd}/scene_{i}.mp4")
        v.write(f"file 'scene_{i}.mp4'\n"); a.write(f"file 'seg_{i}.wav'\n"); total += sd
    v.close(); a.close(); m.drone(total, f"{bd}/drone.wav")
    run("-f", "concat", "-safe", "0", "-i", f"{bd}/list.txt", "-c", "copy", f"{bd}/video.mp4")
    run("-f", "concat", "-safe", "0", "-i", f"{bd}/alist.txt", "-i", f"{bd}/drone.wav", "-i", f"{bd}/video.mp4", "-filter_complex",
        "[0][1]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.7:level=false,aresample=48000[a]", "-map", "2:v", "-map", "[a]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out)
    print(f"done {out} {total:.1f}s" + ("  WARNING: over 88 s, shorten the narration" if total > 88 else ""))

if __name__ == "__main__": main()
