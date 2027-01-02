#!/usr/bin/env python3
"""CA-7 Watchdog: fast-read vertical news short with source screenshots.
Usage: python3 make_watchdog.py watchdog.json out.mp4 [--stills]"""
import json, os, subprocess, sys, time
T0 = time.time()
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
F = "/usr/share/fonts/opentype/inter/"
TTS = "/home/claude/tts/"
VOICE, SPEED = "am_michael", 1.3
ANCHOR = "/home/claude/ca7/anchor/face.png"
AX, AY, AD = W - 80 - 230, 36, 230  # anchor circle position/diameter
def font(w, s): return ImageFont.truetype(F + f"Inter-{w}.otf", s)
BG, INK, MUTED, RED = (12, 16, 26), (245, 247, 250), (160, 170, 190), (220, 60, 60)
HIGHLIGHT = (255, 212, 59)
def hexrgb(h): h = h.lstrip("#"); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def wrap(d, text, fnt, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=fnt) <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

# What differs between the shows. make_safety.py and make_reps.py change these values and use everything else as it is,
# so all three videos share one layout (Sam, Jan 1, 2027).
SHOW = dict(
    title="CA-7 WATCHDOG", bar=RED, area=("SACRAMENTO · ELK GROVE · GALT · LODI · EL DORADO NEWS",), area_size=30,
    sticker=("HOW IS YOUR TAX DOLLAR SPENT?",),               # yellow sticker, centered above the ribbon
    hook=("WHAT'S", "HAPPENING IN", "SACRAMENTO!!!"),       # yellow flash sticker at the start
    box=None, box_color=None,                                # small tip box under the frame: default label, or None for no box
    bar_y=930, outro_bar_y=552, sticker_h=135,               # top of the colored ribbon (right under the sticker), same on the closing card, sticker height
    work="build_wd", outro=None)
def header(d, date, idx=None, n=None, by=None):
    by = SHOW["bar_y"] if by is None else by; d.rectangle([0, by, W, by + 64], fill=SHOW["bar"])
    lf = font("Bold", SHOW["area_size"]); two = len(SHOW["area"]) > 1
    for k, ln in enumerate(SHOW["area"]):
        d.text(((W - d.textlength(ln, font=lf)) / 2, by + ((2 + k * 29) if two else 15)), ln, font=lf, fill=(255, 255, 255))
    d.text((80, 100), SHOW["title"], font=font("Black", 54), fill=INK)
    d.text((80, 168), date, font=font("Medium", 32), fill=MUTED)

# Empty band on top: phone apps cover the top of the video (Sam, Dec 30, 2026). 240 since Jan 1, 2027 (ribbon lower): profile
# grids show only the middle of the cover (y 240 to 1680), so the whole design, ribbon to sticker, sits inside that part.
TOP_PAD = 240
ANCHOR_Y = 76 + TOP_PAD
CAPTION_SIZE, CAPTION_Y_MAX, CAPTION_BAND, CAPTION_Y_FIXED = 78, 1560, 115, 660 + TOP_PAD   # captions sit in a fixed spot under the source card   # simple layout: bigger spoken captions under the source card
def sticker(lines, maxw, maxh, angle=-3, top=150):
    """Yellow slapped-on sticker, as big as fits in maxw x maxh; returns an RGBA image."""
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    for size in range(top, 18, -1):
        f = font("Black", size); lh = int(size * 1.14)
        bw = int(max(probe.textlength(l, font=f) for l in lines) + size * 1.1); bh = int(lh * len(lines) + size * 0.62)
        s = Image.new("RGBA", (bw + 12, bh + 14), (0, 0, 0, 0)); d = ImageDraw.Draw(s); r = int(size * 0.5)
        d.rounded_rectangle([8, 12, bw + 8, bh + 12], r, fill=(0, 0, 0, 110))          # soft shadow
        d.rounded_rectangle([0, 0, bw, bh], r, fill=HIGHLIGHT + (255,), outline=(20, 20, 20, 255), width=max(4, size // 14))
        for k, ln in enumerate(lines):
            d.text(((bw - d.textlength(ln, font=f)) / 2, size * 0.24 + k * lh), ln, font=f, fill=(20, 20, 20, 255))
        s = s.rotate(angle, resample=Image.BICUBIC, expand=True)
        if s.width <= maxw and s.height <= maxh: return s
    return s

def pad_top(im):
    """Move the whole design down by TOP_PAD, leaving an empty dark band on top (the bottom is empty space)."""
    out = Image.new("RGB", (W, H), tuple(int(v * 0.85) for v in BG))
    out.paste(im.crop((0, 0, W, H - TOP_PAD)), (0, TOP_PAD))
    if SHOW["bar_y"]: out.paste(im.crop((0, 0, W, 1)).resize((W, TOP_PAD)), (0, 0))   # no ribbon on top: no visible edge
    return out

def backdrop(c):
    """Dark background with a soft glow of the story color behind the headline."""
    import cv2
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.exp(-(((xx - W / 2) / 700) ** 2 + ((yy - 640) / 520) ** 2))[..., None]
    v = (yy / H)[..., None]
    bg = np.array(BG, np.float32) * (1.0 - 0.25 * v) + np.array(c, np.float32) * 0.16 * g
    return Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8))

def headline_words(d, lines, hf, y0):
    """Left-aligned headline lines; numbers and dollar amounts in yellow."""
    for k, ln in enumerate(lines):
        x = 80
        for w in ln.split(" "):
            col = HIGHLIGHT if any(ch.isdigit() for ch in w) else INK
            d.text((x, y0 + k * 94), w, font=hf, fill=col); x += d.textlength(w + " ", font=hf)

# fixed slots, so nothing jumps between stories (Sam asked for a cleaner, centered look, Dec 30, 2026)
# even layout (Sam, Dec 30, 2026): tag beside the anchor, headline under it, the source in a fixed white
# frame, captions right under the frame; the bottom stays clear for the apps' own text and buttons
# Since Jan 2, 2027 (Sam, all three shows): headline, captions, sticker, ribbon, then the source frame. Facebook covers the bottom with
# text, buttons and ads, and the search bar covers the top, which stays empty. In the finished video the ribbon is at y 1170-1234.
TAG_Y, HEAD_Y, BOX_Y, BOX_H = 262, 425, 1014, 400
def card(st, date, idx, n, base):
    c = hexrgb(st["color"])
    im = backdrop(c); d = ImageDraw.Draw(im)
    header(d, date, idx, n)
    ts = 34
    while d.textlength(st["tag"], font=font("Bold", ts)) > 590: ts -= 1      # long tags stay clear of the anchor
    tf = font("Bold", ts); tw = d.textlength(st["tag"], font=tf)
    tx = 80
    d.rounded_rectangle([tx, TAG_Y, tx + tw + 52, TAG_Y + 62], 31, fill=c)
    d.text((tx + 26, TAG_Y + 9), st["tag"], font=tf, fill=(255, 255, 255))
    hf = font("ExtraBold", 80); lines = wrap(d, st["headline"], hf, W - 160)[:2]
    headline_words(d, lines, hf, HEAD_Y + (47 if len(lines) == 1 else 0))
    # fixed white frame; the screenshot is fitted inside it
    BH = 345 if SHOW["box"] else BOX_H      # shows with a tip box use a lower frame
    bx0, bx1, by0, by1 = 80, W - 80, BOX_Y, BOX_Y + BH
    shadow = Image.new("RGBA", (bx1 - bx0 + 60, BH + 60), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([30, 34, bx1 - bx0 + 30, BH + 34], 24, fill=(0, 0, 0, 170))
    sb = shadow.filter(ImageFilter.GaussianBlur(16)); im.paste(sb, (bx0 - 30, by0 - 30), sb)
    d.rounded_rectangle([bx0, by0, bx1, by1], 24, fill=(255, 255, 255))
    shot = Image.open(os.path.join(base, st["shot"])).convert("RGB")
    s = min((bx1 - bx0 - 32) / shot.width, (BH - 32) / shot.height)
    shot = shot.resize((int(shot.width * s), int(shot.height * s)), Image.LANCZOS)
    sx, sy = (W - shot.width) // 2, by0 + (BH - shot.height) // 2
    mask = Image.new("L", shot.size, 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, shot.width, shot.height], 12, fill=255)
    im.paste(shot, (sx, sy), mask)
    d.rounded_rectangle([bx0 - 2, by0 - 2, bx1 + 2, by1 + 2], 26, outline=c, width=4)
    # yellow sticker in the middle, overlapping the frame's lower edge (Sam, Jan 1, 2027)
    if SHOW["box"]:
        d.rounded_rectangle([80, 1262, W - 80, 1436], 24, fill=(28, 22, 30)); d.rectangle([80, 1280, 90, 1418], fill=SHOW["box_color"])
        d.text((116, 1280), st.get("box", SHOW["box"]), font=font("Black", 28), fill=SHOW["box_color"])
        for z in range(42, 24, -1):
            ls = wrap(d, st["question"], font("Bold", z), W - 240)
            if len(ls) <= 2: break
        for k, ln in enumerate(ls[:2]): d.text((116, 1322 + k * (z + 10)), ln, font=font("Bold", z), fill=INK)
        stk = sticker(SHOW["sticker"], 640, 108)
        im.paste(stk, ((W - stk.width) // 2, 1257 - stk.height), stk)
    else:
        stk = sticker(SHOW["sticker"], 920, SHOW["sticker_h"])
        bottom = SHOW["bar_y"] - 6 if SHOW["bar_y"] else 1436
        im.paste(stk, ((W - stk.width) // 2, bottom - stk.height), stk)
    return im

AI_LINE = "AI-generated voice and video of the presenter."
def outro_sticker(im, y=428, h=118):
    stk = sticker(SHOW["sticker"], 920, h); im.paste(stk, ((W - stk.width) // 2, y), stk)

def outro(data):
    im = backdrop(RED); d = ImageDraw.Draw(im)
    header(d, data["date"], by=SHOW["outro_bar_y"])
    if SHOW["outro"]: return SHOW["outro"](im, d)
    def ctr(text, y, fnt, col): d.text(((W - d.textlength(text, font=fnt)) / 2, y), text, font=fnt, fill=col)
    big = font("Black", 120)
    ctr("Show up.", 620, big, INK); ctr("Speak up.", 742, big, INK)
    ctr("Hold them", 864, big, RED); ctr("accountable.", 986, big, RED)
    sm = font("Medium", 36)
    ctr("Summaries of public records and local reporting.", 1150, sm, MUTED)
    ctr("Read the full sources before you act.", 1198, sm, MUTED)
    ctr(AI_LINE, 1265, font("Medium", 30), MUTED)
    outro_sticker(im)
    return im

_k = None
def speak(text, wav):
    global _k
    import soundfile as sf
    from kokoro_onnx import Kokoro
    if _k is None: _k = Kokoro(TTS + "kokoro-v1.0.onnx", TTS + "voices-v1.0.bin")
    a, sr = _k.create(text, voice=VOICE, speed=SPEED, lang="en-us")
    sf.write(wav, a, sr); return len(a) / sr

import numpy as np
def _circle(img, dia):
    img = img.resize((dia, dia), Image.LANCZOS).convert("RGBA")
    m = Image.new("L", (dia * 4, dia * 4), 0); ImageDraw.Draw(m).ellipse([0, 0, dia * 4, dia * 4], fill=255)
    img.putalpha(m.resize((dia, dia), Image.LANCZOS)); return img

ANCHOR_FRAMES = "/home/claude/ca7/anchor/frames"
_faces = None
def _load_faces():
    global _faces
    if _faces is None:
        fs = sorted(os.listdir(ANCHOR_FRAMES))
        seq = [_rounded(Image.open(os.path.join(ANCHOR_FRAMES, f)).convert("RGB").resize((FW, FH))) for f in fs]
        _faces = seq + seq[-2:0:-1]  # ping-pong loop, no jump
    return _faces

FW, FH = 300, 375
ASCALE = 0.74  # overall anchor size
def _rounded(img):
    img = img.convert("RGBA")
    m = Image.new("L", (FW * 4, FH * 4), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, FW * 4, FH * 4], 26 * 4, fill=255)
    img.putalpha(m.resize((FW, FH), Image.LANCZOS)); return img

def anchor_layer(level, fidx=0):
    """RGBA overlay (340x430): looping real video of the anchor + voice-reactive glow."""
    faces = _load_faces()
    box = Image.new("RGBA", (340, 430), (0, 0, 0, 0)); d = ImageDraw.Draw(box)
    g = int(3 + 9 * level)
    d.rounded_rectangle([20 - g - 3, 15 - g - 3, 20 + FW + g + 3, 15 + FH + g + 3], 30 + g,
                        fill=(220, 60, 60, int(80 + 150 * level)))
    box.alpha_composite(faces[fidx % len(faces)], (20, 15))
    d.rounded_rectangle([80, 365, 260, 415], 25, fill=(220, 60, 60, 255))
    d.ellipse([98, 382, 114, 398], fill=(255, 255, 255, 255))
    d.text((124, 371), "ON AIR", font=font("Bold", 28), fill=(255, 255, 255, 255))
    for i in range(4):
        h = int(6 + 22 * level * (0.55 + 0.45 * ((i * 37) % 10) / 10))
        d.rectangle([226 + i * 7, 390 - h // 2, 230 + i * 7, 390 + h // 2], fill=(255, 255, 255, 255))
    return box.resize((int(340 * ASCALE), int(430 * ASCALE)), Image.LANCZOS)

def levels_for(wav, dur, lead):
    import soundfile as sf
    a, sr = sf.read(wav); n = int(dur * FPS)
    hop = sr / FPS; lv = np.zeros(n)
    for f in range(n):
        t0 = int((f / FPS - lead) * sr); t1 = int(t0 + hop)
        if t0 >= 0 and t0 < len(a): lv[f] = np.sqrt(np.mean(a[t0:min(t1, len(a))] ** 2) + 1e-12)
    p = np.percentile(lv[lv > 0], 90) if (lv > 0).any() else 1
    lv = np.clip(lv / p, 0, 1)
    out = np.zeros(n); s = 0
    for i, v in enumerate(lv): s = 0.55 * s + 0.45 * v; out[i] = s
    return out

_frame_counter = [0]
def encode(png, wav, out, dur, lead=0.15, anchor_pos=None, first=False, last=False):
    tmp = out[:-4] + ".tmp.mp4"
    base = np.array(Image.open(png).convert("RGB"))
    ax, ay = anchor_pos or (W - 65 - int(340 * ASCALE), ANCHOR_Y)
    lv = levels_for(wav, dur, lead)
    cache = {}
    af = f"adelay={int(lead*1000)}:all=1,apad,atrim=duration={dur},aresample=48000"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
                          "-filter_complex", "[0:v]format=yuv420p" + (",fade=t=in:st=0:d=0.3" if first else "") + (f",fade=t=out:st={dur-0.5}:d=0.5" if last else "") + f"[v];[1:a]{af}[a]",
                          "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast",
                          "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
                          "-t", str(dur), tmp], stdin=subprocess.PIPE)
    for f in range(int(dur * FPS)):
        ov = np.array(anchor_layer(lv[f], _frame_counter[0])).astype(np.float32)
        _frame_counter[0] += 1
        rgb, a = ov[..., :3], ov[..., 3:4] / 255.0
        fr = base.copy(); h, w = rgb.shape[:2]
        region = fr[ay:ay + h, ax:ax + w].astype(np.float32)
        fr[ay:ay + h, ax:ax + w] = (rgb * a + region * (1 - a)).astype(np.uint8)
        p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait()
    if p.returncode: raise SystemExit("ffmpeg failed")
    os.replace(tmp, out)

COVER_FRAMES = 5
def hook_clip(out, first_video, lines=None, dur=1.3):
    """Opening flash (no voice): the first story's card, then a big yellow sticker is slapped on it with an impact sound.
    The very first frame is the clean story card, because TikTok and Instagram use it as the cover on the profile.
    Never put a blank or white frame here: it becomes a white block on the profile (Sam, Jan 1, 2027)."""
    import cv2, soundfile as sf
    tmp = out[:-4] + ".tmp.mp4"; wav = out[:-4] + ".wav"; lead = COVER_FRAMES / FPS
    sr = 48000; t = np.arange(int(sr * (dur - lead))) / sr
    boom = np.sin(2 * np.pi * (110 * np.exp(-t * 6) + 40) * t) * np.exp(-t * 5)
    rng = np.random.default_rng(7); noise = rng.standard_normal(t.size) * np.exp(-t * 14) * 0.35
    snd = (0.9 * boom + noise); snd = 0.7 * snd / np.max(np.abs(snd))
    snd = np.concatenate([np.zeros(int(sr * lead)), snd])
    sf.write(wav, np.stack([snd, snd], 1).astype(np.float32), sr)
    cap = cv2.VideoCapture(first_video); ok, fr0 = cap.read(); cap.release()
    if not ok: raise SystemExit("hook: no first frame")
    cover = cv2.cvtColor(fr0, cv2.COLOR_BGR2RGB)
    dark = (cover * 0.35).astype(np.uint8)
    lay = np.array(sticker(lines or SHOW["hook"], W - 90, 620, angle=-4, top=170)).astype(np.float32)
    lay[..., :3] *= lay[..., 3:] / 255.0                     # premultiplied, so scaling leaves no dark fringe
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
                          "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast",
                          "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
                          "-t", str(dur), tmp], stdin=subprocess.PIPE)
    for i in range(int(dur * FPS)):
        if i < COVER_FRAMES: p.stdin.write(cover.tobytes()); continue
        j = i - COVER_FRAMES
        k = min(1.0, j / 7.0); sc = 1.5 - 0.5 * (1 - (1 - k) ** 3)          # punch in, ease-out
        if j > 7: sc = 1.0 + 0.0012 * (j - 7)                                # slow drift, so it never looks frozen
        big = cv2.resize(lay, None, fx=sc, fy=sc, interpolation=cv2.INTER_LINEAR); nh, nw = big.shape[:2]
        jx, jy = ((i * 37) % 17 - 8, (i * 53) % 13 - 6) if 5 <= j < 13 else (0, 0)   # short shake on impact
        x0, y0 = (W - nw) // 2 + jx, (H - nh) // 2 + jy
        fr = dark.copy(); sx, sy, dx, dy = max(0, -x0), max(0, -y0), max(0, x0), max(0, y0)
        cw, ch = min(nw - sx, W - dx), min(nh - sy, H - dy)
        src = big[sy:sy + ch, sx:sx + cw]; reg = fr[dy:dy + ch, dx:dx + cw].astype(np.float32)
        fr[dy:dy + ch, dx:dx + cw] = np.clip(src[..., :3] + reg * (1 - src[..., 3:] / 255.0), 0, 255).astype(np.uint8)
        p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait()
    if p.returncode: raise SystemExit("ffmpeg failed (hook)")
    os.replace(tmp, out)

def wav_len(wav):
    import soundfile as sf
    i = sf.info(wav); return i.frames / i.samplerate

def main():
    data = json.load(open(sys.argv[1])); out = sys.argv[2]
    base = os.path.dirname(os.path.abspath(sys.argv[1]))
    work = os.path.join(os.path.dirname(os.path.abspath(out)), SHOW["work"]); os.makedirs(work, exist_ok=True)
    n = len(data["stories"])
    scenes = [(pad_top(card(s, data["date"], i, n, base)), s["vo"]) for i, s in enumerate(data["stories"])]
    scenes.append((pad_top(outro(data)), data["outro_vo"]))
    if "--stills" in sys.argv:
        for k, (im, _) in enumerate(scenes): im.save(f"{work}/still_{k}.png")
        return
    sys.path.insert(0, "/home/claude/ca7-watchdog-videos/tools")
    try: import sam_english; sam = sam_english.prepare([vo for _, vo in scenes], [f"{work}/s{k}.wav" for k in range(len(scenes))])
    except ImportError: sam = False
    if sam and time.time() - T0 > 300:   # leave enough time for the pictures within one 10-minute command
        print("NOT FINISHED: the voice is done, the pictures are not. Run the same command again."); sys.exit(3)
    parts, durs = [], []
    for k, (im, vo) in enumerate(scenes):
        im.save(f"{work}/s{k}.png"); durs.append(round((wav_len(f"{work}/s{k}.wav") if sam else speak(vo, f"{work}/s{k}.wav")) + 0.45, 2))
    live = None   # new look: Sam's HeyGen face in the corner + captions (tools/live_anchor.py)
    if sam:
        try: import live_anchor; live = live_anchor.prepare([(vo, f"{work}/s{k}.wav", durs[k], 0.15) for k, (_, vo) in enumerate(scenes)], work)
        except ImportError: pass
    for k, dur in enumerate(durs):
        png, wav, mp4 = f"{work}/s{k}.png", f"{work}/s{k}.wav", f"{work}/s{k}.mp4"
        if live: live_anchor.encode(sys.modules[__name__], png, wav, mp4, dur, live[k], captions=(k < len(scenes) - 1))
        else: encode(png, wav, mp4, dur, last=(k == len(scenes) - 1))
        parts.append(mp4)
    if data.get("hook", True):   # opening flash (Sam asked for it on Dec 30, 2026); "hook": false turns it off
        hook_clip(f"{work}/hook.mp4", parts[0], tuple(data["hook_lines"]) if data.get("hook_lines") else None)
        parts.insert(0, f"{work}/hook.mp4")
    with open(f"{work}/list.txt", "w") as fh:
        fh.writelines(f"file '{p}'\n" for p in parts)
    raw = f"{work}/joined.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{work}/list.txt",
                    "-c", "copy", raw], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-c:v", "copy",
                    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
                    "-movflags", "+faststart", out], check=True)

if __name__ == "__main__":
    main()
