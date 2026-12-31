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
def hexrgb(h): h = h.lstrip("#"); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def wrap(d, text, fnt, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=fnt) <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

AREA_LABEL = "SACRAMENTO · ELK GROVE · GALT · LODI · EL DORADO NEWS"
def header(d, date, idx=None, n=None):
    d.rectangle([0, 0, W, 64], fill=RED)
    lf = font("Bold", 30)
    d.text(((W - d.textlength(AREA_LABEL, font=lf)) / 2, 15), AREA_LABEL, font=lf, fill=(255, 255, 255))
    d.text((80, 100), "CA-7 WATCHDOG", font=font("Black", 54), fill=INK)
    d.text((80, 168), date, font=font("Medium", 32), fill=MUTED)

TOP_PAD = 160   # empty band on top: phone apps cover the top of the video (Sam, Dec 30, 2026)
ANCHOR_Y = 76 + TOP_PAD
CAPTION_SIZE, CAPTION_Y_MAX, CAPTION_BAND, CAPTION_Y_FIXED = 78, 1560, 115, 660 + TOP_PAD   # captions sit in a fixed spot under the source card   # simple layout: bigger spoken captions under the source card
STICKER_LINES = ("HOW IS YOUR", "TAX DOLLAR SPENT?")
def sticker(angle=-6):
    """Yellow slapped-on sticker; returns RGBA image."""
    f = font("Black", 34)
    s = Image.new("RGBA", (400, 124), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.rounded_rectangle([6, 8, 398, 122], 22, fill=(0, 0, 0, 90))          # soft shadow
    d.rounded_rectangle([0, 0, 390, 114], 22, fill=(255, 212, 59, 255), outline=(20, 20, 20, 255), width=4)
    for i, ln in enumerate(STICKER_LINES):
        d.text(((390 - d.textlength(ln, font=f)) / 2, 14 + i * 44), ln, font=f, fill=(20, 20, 20, 255))
    return s.rotate(angle, resample=Image.BICUBIC, expand=True)

def sticker_top(im, d):
    """Biggest sticker that fits between the CA-7 WATCHDOG title and the anchor frame."""
    title_r = 80 + d.textlength("CA-7 WATCHDOG", font=font("Black", 54))
    anchor_l = W - 65 - int(340 * ASCALE)
    room_w, room_h = anchor_l - title_r - 16, 395 - 76   # stay above the headline
    best = None
    for lines in (("HOW", "IS YOUR", "TAX", "DOLLAR", "SPENT?"), ("HOW IS", "YOUR TAX", "DOLLAR", "SPENT?"), ("HOW IS YOUR", "TAX DOLLAR", "SPENT?")):
        for size in range(70, 20, -1):
            f = font("Black", size); lh = int(size * 1.12)
            bw = int(max(d.textlength(l, font=f) for l in lines)) + int(size * 0.9)
            bh = lh * len(lines) + int(size * 0.55)
            s = Image.new("RGBA", (bw + 8, bh + 8), (0, 0, 0, 0)); sd = ImageDraw.Draw(s)
            sd.rounded_rectangle([6, 8, bw + 6, bh + 8], 20, fill=(0, 0, 0, 90))
            sd.rounded_rectangle([0, 0, bw, bh], 20, fill=(255, 212, 59, 255), outline=(20, 20, 20, 255), width=5)
            for k, ln in enumerate(lines):
                sd.text(((bw - sd.textlength(ln, font=f)) / 2, int(size * 0.2) + k * lh), ln, font=f, fill=(20, 20, 20, 255))
            s = s.rotate(-4, resample=Image.BICUBIC, expand=True)
            if s.width <= room_w and s.height <= room_h:
                if best is None or size > best[0]: best = (size, s)
                break
    s = best[1]
    x = int(title_r + (anchor_l - title_r - s.width) / 2) + 6
    y = int((72 + 400) / 2 - s.height / 2)          # centered in the empty block beside the anchor
    im.paste(s, (x, y), s)

def pad_top(im):
    """Move the whole design down by TOP_PAD, leaving an empty dark band on top (the bottom is empty space)."""
    out = Image.new("RGB", (W, H), tuple(int(v * 0.85) for v in BG))
    out.paste(im.crop((0, 0, W, H - TOP_PAD)), (0, TOP_PAD))
    return out

def backdrop(c):
    """Dark background with a soft glow of the story color behind the headline."""
    import cv2
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.exp(-(((xx - W / 2) / 700) ** 2 + ((yy - 640) / 520) ** 2))[..., None]
    v = (yy / H)[..., None]
    bg = np.array(BG, np.float32) * (1.0 - 0.25 * v) + np.array(c, np.float32) * 0.16 * g
    return Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8))

HIGHLIGHT = (255, 212, 59)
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
TAG_Y, HEAD_Y, BOX_Y, BOX_H = 262, 425, 805, 445   # captions sit between headline and frame (out of Facebook's bottom banner)
def card(st, date, idx, n, base):
    c = hexrgb(st["color"])
    im = backdrop(c); d = ImageDraw.Draw(im)
    header(d, date, idx, n)
    tf = font("Bold", 34); tw = d.textlength(st["tag"], font=tf)
    tx = 80
    d.rounded_rectangle([tx, TAG_Y, tx + tw + 52, TAG_Y + 62], 31, fill=c)
    d.text((tx + 26, TAG_Y + 9), st["tag"], font=tf, fill=(255, 255, 255))
    hf = font("ExtraBold", 80); lines = wrap(d, st["headline"], hf, W - 160)[:2]
    headline_words(d, lines, hf, HEAD_Y + (47 if len(lines) == 1 else 0))
    # fixed white frame; the screenshot is fitted inside it
    bx0, bx1, by0, by1 = 80, W - 80, BOX_Y, BOX_Y + BOX_H
    shadow = Image.new("RGBA", (bx1 - bx0 + 60, BOX_H + 60), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([30, 34, bx1 - bx0 + 30, BOX_H + 34], 24, fill=(0, 0, 0, 170))
    sb = shadow.filter(ImageFilter.GaussianBlur(16)); im.paste(sb, (bx0 - 30, by0 - 30), sb)
    d.rounded_rectangle([bx0, by0, bx1, by1], 24, fill=(255, 255, 255))
    shot = Image.open(os.path.join(base, st["shot"])).convert("RGB")
    s = min((bx1 - bx0 - 32) / shot.width, (BOX_H - 32) / shot.height)
    shot = shot.resize((int(shot.width * s), int(shot.height * s)), Image.LANCZOS)
    sx, sy = (W - shot.width) // 2, by0 + (BOX_H - shot.height) // 2
    mask = Image.new("L", shot.size, 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, shot.width, shot.height], 12, fill=255)
    im.paste(shot, (sx, sy), mask)
    d.rounded_rectangle([bx0 - 2, by0 - 2, bx1 + 2, by1 + 2], 26, outline=c, width=4)
    # sticker on the frame's lower-right corner, half hanging below it
    stk = sticker(-7); stk = stk.resize((int(stk.width * 0.8), int(stk.height * 0.8)), Image.LANCZOS)
    im.paste(stk, (W - 30 - stk.width, by1 - int(stk.height * 0.4)), stk)
    return im

def outro(data):
    im = backdrop(RED); d = ImageDraw.Draw(im)
    header(d, data["date"])
    def ctr(text, y, fnt, col): d.text(((W - d.textlength(text, font=fnt)) / 2, y), text, font=fnt, fill=col)
    big = font("Black", 120)
    ctr("Show up.", 640, big, INK); ctr("Speak up.", 770, big, INK)
    ctr("Hold them", 910, big, RED); ctr("accountable.", 1040, big, RED)
    sm = font("Medium", 36)
    ctr("Summaries of public records and local reporting.", 1250, sm, MUTED)
    ctr("Read the full sources before you act.", 1300, sm, MUTED)
    sticker_top(im, d)
    ctr("AI-generated voice and video of the presenter.", 1700, font("Medium", 30), MUTED)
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

HOOK_LINES = ("WHAT'S", "HAPPENING IN", "SACRAMENTO!!!")
def hook_clip(out, lines=HOOK_LINES, dur=1.4):
    """Opening flash (no voice): punch-in title with a color strobe and an impact sound."""
    import cv2, soundfile as sf
    tmp = out[:-4] + ".tmp.mp4"; wav = out[:-4] + ".wav"
    # impact sound: low boom + short noise whoosh, 48 kHz stereo
    sr = 48000; t = np.arange(int(sr * dur)) / sr
    boom = np.sin(2 * np.pi * (110 * np.exp(-t * 6) + 40) * t) * np.exp(-t * 5)
    rng = np.random.default_rng(7); noise = rng.standard_normal(t.size) * np.exp(-t * 14) * 0.35
    snd = (0.9 * boom + noise); snd = 0.7 * snd / np.max(np.abs(snd))
    sf.write(wav, np.stack([snd, snd], 1).astype(np.float32), sr)
    # text layers, one per strobe color
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    size = 200
    while size > 60 and max(probe.textlength(l, font=font("Black", size)) for l in lines) > W - 110: size -= 4
    f = font("Black", size); lh = int(size * 1.08)
    th = lh * len(lines)
    def layer(color):
        im = Image.new("RGBA", (W, th + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for k, l in enumerate(lines):
            x = (W - d.textlength(l, font=f)) / 2
            d.text((x + 6, k * lh + 8), l, font=f, fill=(0, 0, 0, 200))       # drop shadow
            d.text((x, k * lh), l, font=f, fill=color + (255,))
        return np.array(im)
    layers = [layer((255, 212, 59)), layer((255, 255, 255)), layer((235, 64, 52))]
    bg = Image.new("RGB", (W, H), BG); bd = ImageDraw.Draw(bg)
    bd.rectangle([0, 0, W, 64], fill=RED)
    lf = font("Bold", 30); bd.text(((W - bd.textlength(AREA_LABEL, font=lf)) / 2, 15), AREA_LABEL, font=lf, fill=(255, 255, 255))
    cf = font("Black", 54); bd.text(((W - bd.textlength("CA-7 WATCHDOG", font=cf)) / 2, H - 260), "CA-7 WATCHDOG", font=cf, fill=INK)
    base = np.array(pad_top(bg))
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
                          "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast",
                          "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
                          "-t", str(dur), tmp], stdin=subprocess.PIPE)
    n = int(dur * FPS)
    for i in range(n):
        if i < 2:                                   # white flash
            p.stdin.write(np.full((H, W, 3), 255, np.uint8).tobytes()); continue
        k = min(1.0, (i - 2) / 7.0); sc = 1.45 - 0.45 * (1 - (1 - k) ** 3)   # punch in, ease-out
        lay = layers[(i // 4) % 3]
        h, w = lay.shape[:2]; nw, nh = int(w * sc), int(h * sc)
        big = cv2.resize(lay, (nw, nh), interpolation=cv2.INTER_LINEAR)
        jx, jy = ((i * 37) % 17 - 8, (i * 53) % 13 - 6) if i < 12 else (0, 0)   # short shake on impact
        x0 = (W - nw) // 2 + jx; y0 = (H - nh) // 2 - 40 + jy
        fr = base.copy()
        sx0, sy0 = max(0, -x0), max(0, -y0); dx0, dy0 = max(0, x0), max(0, y0)
        cw, ch = min(nw - sx0, W - dx0), min(nh - sy0, H - dy0)
        src = big[sy0:sy0 + ch, sx0:sx0 + cw].astype(np.float32); a = src[..., 3:4] / 255.0
        reg = fr[dy0:dy0 + ch, dx0:dx0 + cw].astype(np.float32)
        fr[dy0:dy0 + ch, dx0:dx0 + cw] = (src[..., :3] * a + reg * (1 - a)).astype(np.uint8)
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
    work = os.path.join(os.path.dirname(os.path.abspath(out)), "build_wd"); os.makedirs(work, exist_ok=True)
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
        else: encode(png, wav, mp4, dur, first=(k == 0), last=(k == len(scenes) - 1))
        parts.append(mp4)
    if data.get("hook", True):   # opening flash (Sam asked for it on Dec 30, 2026); "hook": false turns it off
        hook_clip(f"{work}/hook.mp4", tuple(data["hook_lines"]) if data.get("hook_lines") else HOOK_LINES)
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
