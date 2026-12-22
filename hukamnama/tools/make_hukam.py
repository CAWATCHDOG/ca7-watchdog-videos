#!/usr/bin/env python3
"""Daily Hukamnama meaning video. usage: make_hukam.py day.json out.mp4 [--stills]"""
import json, os, subprocess, sys, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
GUR = os.path.join(HERE, "fonts", "NotoSansGurmukhi.ttf")
INTER = "/usr/share/fonts/opentype/inter/Inter-%s.otf"
GOLD = (233, 190, 92); GOLD_D = (170, 128, 50); WHITE = (246, 242, 232); SOFT = (196, 206, 226)
MX = 96
VOICE_PA = "hf_alpha"  # female Hindi voice reading Punjabi  # side margin (TikTok/Reels buttons sit on the right)


def gfont(size, weight="Regular"):
    f = ImageFont.truetype(GUR, size, layout_engine=ImageFont.Layout.RAQM)
    try: f.set_variation_by_name(weight)
    except Exception: pass
    return f

def lfont(size, weight="Regular"):
    return ImageFont.truetype(INTER % weight, size)

def wrap(d, text, font, maxw):
    lines, cur, toks = [], "", []
    for w in text.split():  # keep ॥ markers and ਰਹਾਉ glued to the word before
        if toks and ("॥" in w or w == "ਰਹਾਉ"): toks[-1] += " " + w
        else: toks.append(w)
    for w in toks:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def block(d, y, text, font, fill, maxw=W - 2 * MX, lh=1.42, align="center"):
    for ln in wrap(d, text, font, maxw):
        x = W / 2 if align == "center" else MX
        d.text((x, y), ln, font=font, fill=fill, anchor="ma" if align == "center" else "la")
        y += int(font.size * lh)
    return y

def background():
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    top, bot = np.array([14, 22, 52], np.float32), np.array([6, 9, 22], np.float32)
    img = (top * (1 - yy[..., None]) + bot * yy[..., None]).repeat(W, axis=1)
    # warm glow, drawn at quarter size
    q = np.zeros((H // 4, W // 4), np.float32)
    cv2.circle(q, (W // 8, 70), 150, 1.0, -1)
    q = cv2.GaussianBlur(q, (0, 0), 70); q = cv2.resize(q, (W, H)) * 0.35
    img = img + q[..., None] * np.array([110, 78, 22], np.float32)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((34, 34, W - 34, H - 34), 36, outline=GOLD_D, width=3)
    d.rounded_rectangle((48, 48, W - 48, H - 48), 28, outline=(90, 70, 35), width=1)
    return im

def header(d, j):
    d.text((W / 2, 120), "ਅੱਜ ਦਾ ਹੁਕਮਨਾਮਾ", font=gfont(64, "Bold"), fill=GOLD, anchor="ma")
    d.text((W / 2, 222), "TODAY'S HUKAMNAMA  ·  SRI HARMANDIR SAHIB", font=lfont(30, "SemiBold"), fill=WHITE, anchor="ma")
    d.text((W / 2, 268), f"{j['date_en']}  ·  Ang {j['ang']}", font=lfont(28), fill=SOFT, anchor="ma")
    d.line((W / 2 - 160, 328, W / 2 + 160, 328), fill=GOLD_D, width=2)

def voice_label():
    sys.path.insert(0, HERE); import sam_voice
    return "AI-cloned voice" if sam_voice.available() else "AI voice (Meta MMS)"

def footer(d):
    d.text((W / 2, H - 300), "ਸਰਲ ਅਰਥ  ·  Meaning in simple words  ·  " + voice_label(), font=gfont(24), fill=(130, 140, 165), anchor="ma")

def chip(d, y, pa, en):
    fp, fe = gfont(30, "Bold"), lfont(27, "Bold"); sep = "   ·   "
    a, b, c = d.textlength(pa, font=fp), d.textlength(sep, font=fe), d.textlength(en, font=fe)
    tw = a + b + c; x = W / 2 - tw / 2
    d.rounded_rectangle((x - 28, y, x + tw + 28, y + 56), 28, outline=GOLD, width=2)
    d.text((x, y + 28), pa, font=fp, fill=GOLD, anchor="lm")
    d.text((x + a, y + 28), sep + en, font=fe, fill=GOLD, anchor="lm")
    return y + 56

def intro_card(bg, j):
    im = bg.copy(); d = ImageDraw.Draw(im)
    d.text((W / 2, 330), "ੴ", font=gfont(230, "Bold"), fill=GOLD, anchor="ma")
    d.text((W / 2, 700), "ਹੁਕਮਨਾਮਾ ਸਾਹਿਬ", font=gfont(92, "Bold"), fill=GOLD, anchor="ma")
    d.text((W / 2, 850), "Today's Hukamnama", font=lfont(58, "SemiBold"), fill=WHITE, anchor="ma")
    d.text((W / 2, 930), "Sri Harmandir Sahib, Amritsar", font=lfont(40), fill=SOFT, anchor="ma")
    d.line((W / 2 - 160, 1030, W / 2 + 160, 1030), fill=GOLD_D, width=2)
    y = 1080
    for t, f in [(j["date_pa"], gfont(40)), (j["date_en"], lfont(38)),
                 (f"ਅੰਗ {j['ang']}  ·  {j['raag_pa']}  ·  {j['writer_pa']}", gfont(38)),
                 (f"Ang {j['ang']}  ·  {j['raag_en']}  ·  {j['writer_en']}", lfont(34))]:
        y = block(d, y, t, f, WHITE if f.size > 36 else SOFT) + 14
    footer(d); return im

def verse_card(bg, j, s):
    im = bg.copy(); d = ImageDraw.Draw(im); header(d, j)
    y = chip(d, 380, s["label_pa"], s["label_en"]) + 46
    gf = gfont(58, "SemiBold")
    for g in s["gurmukhi"]:
        y = block(d, y, g, gf, GOLD, lh=1.5) + 10
    y += 22; d.line((W / 2 - 120, y, W / 2 + 120, y), fill=GOLD_D, width=2); y += 40
    d.text((W / 2, y), "ਅਰਥ", font=gfont(34, "Bold"), fill=GOLD_D, anchor="ma"); y += 62
    y = block(d, y, s["pa"], gfont(42), WHITE, lh=1.55) + 30
    d.text((W / 2, y), "MEANING", font=lfont(28, "Bold"), fill=GOLD_D, anchor="ma"); y += 52
    y = block(d, y, s["en"], lfont(40), SOFT, lh=1.4)
    footer(d); return im, y

def lesson_card(bg, j):
    im = bg.copy(); d = ImageDraw.Draw(im); header(d, j)
    y = chip(d, 430, "ਅੱਜ ਦੀ ਸਿੱਖਿਆ", "TODAY'S LESSON") + 90
    y = block(d, y, j["lesson_pa"], gfont(58, "SemiBold"), GOLD, lh=1.55) + 60
    y = block(d, y, j["lesson_en"], lfont(48, "Medium"), WHITE, lh=1.35) + 120
    d.text((W / 2, y), "ਵਾਹਿਗੁਰੂ ਜੀ ਕਾ ਖ਼ਾਲਸਾ", font=gfont(46, "SemiBold"), fill=GOLD, anchor="ma")
    d.text((W / 2, y + 80), "ਵਾਹਿਗੁਰੂ ਜੀ ਕੀ ਫ਼ਤਹਿ", font=gfont(46, "SemiBold"), fill=GOLD, anchor="ma")
    block(d, y + 200, f"Full Shabad: Sri Guru Granth Sahib Ji, Ang {j['ang']}", lfont(28), SOFT)
    footer(d); return im

def tts(text, path, kok, lang="en"):
    import soundfile as sf
    if lang == "pa":  # Sam's cloned voice if his private clip is here, else Meta MMS (both non-commercial)
        sys.path.insert(0, HERE); import sam_voice
        if sam_voice.available(): return sam_voice.speak(text, path)
        from mms_pa import speak
        return speak(text, path)
    if lang == "pa-hi":  # fallback: Punjabi read by Kokoro's Hindi voice via Devanagari
        sys.path.insert(0, HERE); from g2d import gur2dev
        a, sr = kok.create(gur2dev(text), voice=VOICE_PA, speed=0.9, lang="hi")
    else:
        a, sr = kok.create(text, voice="am_michael", speed=0.92, lang="en-us")
    sf.write(path, a, sr); return len(a) / sr

def drone(seconds, path, sr=24000):
    """Soft original tanpura-like drone (D), very quiet."""
    t = np.arange(int(seconds * sr)) / sr
    out = np.zeros_like(t)
    for f, a in [(146.83, 1), (220.0, .55), (293.66, .6), (73.42, .5)]:
        for h in range(1, 6):
            out += a / h ** 1.6 * np.sin(2 * np.pi * f * h * t + h) * (0.75 + 0.25 * np.sin(2 * np.pi * (0.07 * h) * t))
    out *= 0.02 / np.abs(out).max()
    fade = np.minimum(1, np.minimum(t / 2, (seconds - t) / 2))
    import soundfile as sf
    sf.write(path, (out * fade).astype(np.float32), sr)

def main():
    j = json.load(open(sys.argv[1])); out = sys.argv[2]
    bd = os.path.join(os.path.dirname(os.path.abspath(out)), "build_hk"); os.makedirs(bd, exist_ok=True)
    bg = background()
    cards, vos = [], []
    if j.get("intro_vo"):
        cards.append(intro_card(bg, j)); vos.append(j["intro_vo"])
    for s in j["sections"]:
        im, bottom = verse_card(bg, j, s)
        if bottom > H - 330: print(f"WARNING: text too long ({bottom})", s["label_en"])
        cards.append(im); vos.append(s["vo"])
    cards.append(lesson_card(bg, j)); vos.append(j["outro_vo"])
    for i, c in enumerate(cards): c.save(f"{bd}/card_{i}.png")
    if "--stills" in sys.argv: return
    kok = None
    if j.get("voice_lang", "en") != "pa":
        from kokoro_onnx import Kokoro
        kok = Kokoro(os.path.join(HERE, "tts", "kokoro-v1.0.onnx"), os.path.join(HERE, "tts", "voices-v1.0.bin"))
    lst = open(f"{bd}/list.txt", "w"); alst = open(f"{bd}/alist.txt", "w"); total = 0
    for i, v in enumerate(vos):
        dur = tts(v, f"{bd}/vo_{i}.wav", kok, j.get("voice_lang", "en"))
        lead, tail = (0.25 if i == 0 else 0.6), 0.9
        sd = round((lead + dur + tail) * FPS) / FPS
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"anullsrc=r=24000:cl=mono:d={lead}",
                        "-i", f"{bd}/vo_{i}.wav", "-filter_complex", f"[0][1]concat=n=2:v=0:a=1,apad=whole_dur={sd}",
                        "-t", str(sd), f"{bd}/seg_{i}.wav"], check=True)
        tmp = f"{bd}/scene_{i}.tmp.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", f"{bd}/card_{i}.png", "-vf",
                        f"format=yuv420p,loop=-1:1,trim=duration={sd}," + ("" if i == 0 else "fade=in:st=0:d=0.4,") + f"fade=out:st={sd-0.4}:d=0.4",
                        "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS), tmp], check=True)
        os.replace(tmp, f"{bd}/scene_{i}.mp4")
        lst.write(f"file 'scene_{i}.mp4'\n"); alst.write(f"file 'seg_{i}.wav'\n"); total += sd
    lst.close(); alst.close()
    drone(total, f"{bd}/drone.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{bd}/list.txt", "-c", "copy", f"{bd}/video.mp4"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{bd}/alist.txt", "-i", f"{bd}/drone.wav",
                    "-i", f"{bd}/video.mp4", "-filter_complex", "[0][1]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.7:level=false,aresample=48000[a]",
                    "-map", "2:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out + ".tmp.mp4"], check=True)
    os.replace(out + ".tmp.mp4", out)
    print(f"done {out} {total:.1f}s")

if __name__ == "__main__":
    main()
