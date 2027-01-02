#!/usr/bin/env python3
"""Daily Hukamnama meaning video. usage: make_hukam.py day.json out.mp4 [--stills]"""
import hashlib, shutil, time
import json, os, re, subprocess, sys, wave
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

def border(d):
    d.rounded_rectangle((34, 34, W - 34, H - 34), 36, outline=GOLD_D, width=3)
    d.rounded_rectangle((48, 48, W - 48, H - 48), 28, outline=(90, 70, 35), width=1)

def background(frame=True):
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    top, bot = np.array([14, 22, 52], np.float32), np.array([6, 9, 22], np.float32)
    img = (top * (1 - yy[..., None]) + bot * yy[..., None]).repeat(W, axis=1)
    # warm glow, drawn at quarter size
    q = np.zeros((H // 4, W // 4), np.float32)
    cv2.circle(q, (W // 8, 70), 150, 1.0, -1)
    q = cv2.GaussianBlur(q, (0, 0), 70); q = cv2.resize(q, (W, H)) * 0.35
    img = img + q[..., None] * np.array([110, 78, 22], np.float32)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    if frame: border(ImageDraw.Draw(im))
    return im

def header(d, j):
    d.text((W / 2, 120), "ਅੱਜ ਦਾ ਹੁਕਮਨਾਮਾ", font=gfont(64, "Bold"), fill=GOLD, anchor="ma")
    d.text((W / 2, 222), "TODAY'S HUKAMNAMA  ·  SRI HARMANDIR SAHIB", font=lfont(30, "SemiBold"), fill=WHITE, anchor="ma")
    d.text((W / 2, 268), f"{j['date_en']}  ·  Ang {j['ang']}", font=lfont(28), fill=SOFT, anchor="ma")
    d.line((W / 2 - 160, 328, W / 2 + 160, 328), fill=GOLD_D, width=2)

USED = None  # voice that really narrated this video, once it is known

def voice_label():
    if USED: return USED
    sys.path.insert(0, HERE); import sam_voice
    return "AI-cloned voice" if sam_voice.available() else "AI voice (Meta MMS)"

def ai_label():
    p = os.path.join(HERE, "..", "photos", "list.json")
    ai = os.path.exists(p) and any(x.get("ai") for x in json.load(open(p)))
    return voice_label() + (" and AI picture" if ai else "")

def footer(d):
    d.text((W / 2, H - 300), "ਸਰਲ ਅਰਥ  ·  Meaning in simple words  ·  " + ai_label(), font=gfont(24), fill=(130, 140, 165), anchor="ma")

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

PHOTO_BASE = H - 325  # the photo ends here, just above the footer, on every card

def verse_card(bg, j, s):
    """With a photo the text gets smaller step by step, until the whole photo fits under it."""
    ph = daily_photo(j)
    if ph:
        q = Image.open(os.path.join(HERE, "..", ph["file"])); room = PHOTO_BASE - (W - 156) * q.height // q.width - 40
    for z in (1, 0.95, 0.9, 0.86, 0.82, 0.78) if ph else (1,):
        im = bg.copy(); d = ImageDraw.Draw(im); header(d, j); n = lambda v: round(v * z)
        y = chip(d, 380 if z == 1 else 362, s["label_pa"], s["label_en"]) + n(46)
        for g in s["gurmukhi"]: y = block(d, y, g, gfont(n(58), "SemiBold"), GOLD, lh=1.5) + n(10)
        y += n(22); d.line((W / 2 - 120, y, W / 2 + 120, y), fill=GOLD_D, width=2); y += n(40) if z == 1 else n(28)
        d.text((W / 2, y), "ਅਰਥ", font=gfont(n(34), "Bold"), fill=GOLD_D, anchor="ma"); y += n(62)
        y = block(d, y, s["pa"], gfont(n(42)), WHITE, lh=1.55) + (30 if z == 1 else 16)
        d.text((W / 2, y), "MEANING", font=lfont(n(28), "Bold"), fill=GOLD_D, anchor="ma"); y += n(52)
        y = block(d, y, s["en"], lfont(n(40)), SOFT, lh=1.4)
        if not ph or y <= room: break
    if ph:
        if y > PHOTO_BASE - 230: print("WARNING: no room for the photo, split this section:", s["label_en"])
        else: photo(im, y - 4, PHOTO_BASE, ph, os.path.join(HERE, ".."))
    footer(d); return im, y

def photo(im, y, base, ph, folder):
    """A real photo in a gold frame between the text and the footer, cropped to fit, never stretched, credit on the picture."""
    p = Image.open(os.path.join(folder, ph["file"])).convert("RGB")
    x0, w = 78, W - 156
    if "whole" not in ph and base - y - 44 < 0.85 * min(640, w * p.height / p.width): ph = {**ph, "whole": [0, 0, 1, 1]}  # little room: shrink, don't cut off domes
    if "whole" in ph:  # show this part [x0, y0, x1, y1] (0 to 1) completely, never cropped further: for the Darbar Sahib
        q = ph["whole"]; p = p.crop((int(q[0] * p.width), int(q[1] * p.height), int(q[2] * p.width), int(q[3] * p.height)))
        w = int(min(w, (base - y - 44) * p.width / p.height)); x0 = (W - w) // 2
    h = int(min(base - y - 44, 640, w * p.height / p.width)); y0 = base - h if ph.get("bottom") else y + 44 + (base - y - 44 - h) // 2
    if h < 230: print(f"WARNING: no room for the photo ({h}px), shorten the text")
    k = max(w / p.width, h / p.height)
    if k > 1.35: print(f"WARNING: photo too small, it will look blurry (x{k:.1f}):", ph["file"])
    p = p.resize((max(w, round(p.width * k)), max(h, round(p.height * k))), Image.LANCZOS); fx, fy = ph.get("focus", [0.5, 0.5])
    a, b = int((p.width - w) * fx), int((p.height - h) * fy); p = p.crop((a, b, a + w, b + h))
    m2 = Image.new("L", (w * 2, h * 2), 0); ImageDraw.Draw(m2).rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), 48, fill=255)
    f = lfont(22, "Medium"); d = ImageDraw.Draw(p, "RGBA"); t = "Photo: " + ph["credit"]; tw = d.textlength(t, font=f)
    if tw > w - 60: print("WARNING: photo credit too long")
    if ph["credit"]:
        d.rounded_rectangle((w - tw - 34, h - 46, w - 12, h - 10), 10, fill=(0, 0, 0, 150))
        d.text((w - 23, h - 28), t, font=f, fill=WHITE, anchor="rm")
    im.paste(p, (x0, y0), m2.resize((w, h), Image.LANCZOS))
    ImageDraw.Draw(im).rounded_rectangle((x0, y0, x0 + w - 1, y0 + h - 1), 24, outline=GOLD_D, width=3)

def daily_photo(j):
    """The Darbar Sahib photo for this day from photos/list.json: [{"file","credit","focus","link"}]; None if there is none."""
    p = os.path.join(HERE, "..", "photos", "list.json"); L = json.load(open(p)) if os.path.exists(p) else []
    return L[sum(map(ord, j["date_en"])) % len(L)] if L else None

def lesson_card(bg, j):
    ph = daily_photo(j); im = bg.copy(); d = ImageDraw.Draw(im); header(d, j)
    y = chip(d, 390 if ph else 430, "ਅੱਜ ਦੀ ਸਿੱਖਿਆ", "TODAY'S LESSON") + (50 if ph else 90)
    y = block(d, y, j["lesson_pa"], gfont(52 if ph else 58, "SemiBold"), GOLD, lh=1.45 if ph else 1.55) + (26 if ph else 60)
    y = block(d, y, j["lesson_en"], lfont(42 if ph else 48, "Medium"), WHITE, lh=1.35) + (36 if ph else 120)
    d.text((W / 2, y), "ਵਾਹਿਗੁਰੂ ਜੀ ਕਾ ਖ਼ਾਲਸਾ", font=gfont(46, "SemiBold"), fill=GOLD, anchor="ma")
    d.text((W / 2, y + (68 if ph else 80)), "ਵਾਹਿਗੁਰੂ ਜੀ ਕੀ ਫ਼ਤਹਿ", font=gfont(46, "SemiBold"), fill=GOLD, anchor="ma")
    y = block(d, y + (144 if ph else 200), f"Full Shabad: Sri Guru Granth Sahib Ji, Ang {j['ang']}", lfont(28), SOFT)
    if ph and H - 325 - y > 300: photo(im, y - 22, PHOTO_BASE, ph, os.path.join(HERE, ".."))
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

LEAD0, LEAD, TAIL = 0.2, 0.1, 0.25   # silence before the first card's voice, before each later one, after each one (s)
PACE, META_RATE = 33, 0.92  # Sam, Dec 21 2026: 20% slower than before (about 36 bytes of text a second once pauses are trimmed, was 45; Meta rate 1.5; 0.92 measures 20% slower because the model rounds sounds up)
MAX_PAUSE = 0.2                      # longest silence allowed inside a card's narration (s)
ZOOM, MIX = 0.05, 6                  # zoom per card (in, then out, and so on); frames of cross-dissolve between cards

def tighten(path):
    """Trim silence at both ends and cap every pause inside the narration at MAX_PAUSE. Returns the new length."""
    import soundfile as sf
    a, sr = sf.read(path, dtype="float32"); n = sr // 100
    e = np.sqrt((a[:len(a) // n * n].reshape(-1, n) ** 2).mean(1)); loud = np.where(e > 0.012 * np.abs(a).max())[0]
    a0, a1 = max(0, loud[0] - 3), min(len(e), loud[-1] + 6); cap = int(MAX_PAUSE * 100)
    parts, start = [], a0
    for p, q in zip(loud[:-1], loud[1:]):
        if q - p - 1 > cap:  # keep half of the cap on each side of the cut
            parts.append(a[start * n:(p + 1 + cap // 2) * n].copy()); start = q - (cap - cap // 2)
    parts.append(a[start * n:a1 * n].copy()); f = np.linspace(0, 1, n, dtype=np.float32)
    for x in parts: x[:n] *= f; x[-n:] *= f[::-1]
    a = np.concatenate(parts); sf.write(path, a, sr); return len(a) / sr

# How the voice must SAY a word (Sam, Jan 2 2027, chosen by ear, for ALL his Punjabi videos). narrate() applies it, so the
# Hukamnama and Sikh History both get it. Only the narration changes, never the words on the screen; day files keep the normal spelling.
SAY = {"ਫ਼ਤਹਿ": "\u0a5eਤੇਹ", "ਵਾਹਿਗੁਰੂ": "ਵਾਹੇਗੁਰੂ"}   # the closing words get Sam's chosen take: sam_voice.CLOSING

def say(text):
    """Whole words only, so ਫ਼ਤਹਿਗੜ੍ਹ stays as it is."""
    fa = lambda s: s.replace("\u0a2b\u0a3c", "\u0a5e"); text = fa(text)
    for w, s in SAY.items(): text = re.sub(r"(?<![\u0a00-\u0a7f])" + fa(w) + r"(?![\u0a00-\u0a7f])", s, text)
    return text

def narrate(vos, bd, j, pace=PACE, meta_rate=META_RATE):
    """Speak every card (pace None = as fast as Sam speaks in his own recording). If Sam's voice fails on any card, the whole video uses the Meta voice, and it says so."""
    global USED
    lang = j.get("voice_lang", "en"); kok = None; path = lambda i: f"{bd}/vo_{i}.wav"
    if lang != "pa":
        from kokoro_onnx import Kokoro
        kok = Kokoro(os.path.join(HERE, "tts", "kokoro-v1.0.onnx"), os.path.join(HERE, "tts", "voices-v1.0.bin"))
        USED = "AI voice"
        for i, v in enumerate(vos): tts(v, path(i), kok, lang)
    else:
        vos = [say(v) for v in vos]
        sys.path.insert(0, HERE); import sam_voice; why = "his voice clip is not in " + sam_voice.DIR
        if sam_voice.available():
            try:
                t0 = time.time(); limit = float(os.environ.get("MAX_MINUTES", "0")) * 60
                for i, v in enumerate(vos):  # finished cards are kept, so the same command can be run again to go on
                    key = hashlib.sha256(f"{v}|{pace}".encode()).hexdigest()[:16]; done = f"{bd}/sam_{key}.wav"
                    if not os.path.exists(done):
                        if limit and time.time() - t0 > limit:
                            print(f"NOT FINISHED: {i} of {len(vos)} cards spoken. Run the SAME command again now to continue.", flush=True); sys.exit(3)
                        sam_voice.speak(v, done + ".part.wav", pace=pace); os.replace(done + ".part.wav", done)
                    shutil.copy(done, path(i))
                USED, why = "AI-cloned voice", ""
            except Exception as ex: why = repr(ex)
        if why:
            print("VOICE FALLBACK: Meta voice used, not Sam's:", why, flush=True)
            from mms_pa import speak
            for i, v in enumerate(vos): speak(v, path(i), rate=meta_rate, steady=True)
            USED = "AI voice (Meta MMS)"
    print("VOICE USED:", USED, flush=True)
    return [tighten(path(i)) for i in range(len(vos))]

def film(cards, frames, path, plate=None):
    """One continuous shot: slow zoom, drifting gold dust, fixed gold border, short dissolves, never black, never still.
    plate: a still background shown outside the gold frame, for cards whose picture reaches the frame."""
    line = Image.new("L", (W, H), 0); d = ImageDraw.Draw(line)
    d.rounded_rectangle((34, 34, W - 34, H - 34), 36, outline=255, width=3)
    mask = np.array(line) > 0
    rim = Image.new("RGB", (W, H)); border(ImageDraw.Draw(rim)); rim = np.array(rim); mask |= rim.any(2)
    if plate is not None:
        inner = Image.new("L", (W, H), 0); ImageDraw.Draw(inner).rounded_rectangle((48, 48, W - 48, H - 48), 28, fill=255)
        rim = np.where(mask[..., None], rim, np.array(plate.convert("RGB"))); mask |= np.array(inner) == 0
    rng = np.random.default_rng(5); N = 26
    px, py, vy = rng.uniform(70, W - 70, N), rng.uniform(0, H, N), rng.uniform(18, 46, N)
    ph, rad = rng.uniform(0, 6.28, N), rng.integers(3, 7, N)
    dots = {}
    for r in set(rad.tolist()):
        g = np.zeros((8 * r + 1, 8 * r + 1), np.float32); cv2.circle(g, (4 * r, 4 * r), r, 1.0, -1, cv2.LINE_AA)
        dots[r] = cv2.GaussianBlur(g, (0, 0), r * 0.8)[..., None] * np.array(GOLD, np.float32)
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-crf", "21", "-preset", "fast", "-maxrate", "4M", "-bufsize", "8M", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    arr = [np.array(c.convert("RGB")) for c in cards]; k = 0
    def zoomed(i, z):
        return cv2.warpAffine(arr[i], np.float32([[z, 0, W / 2 * (1 - z)], [0, z, H / 2 * (1 - z)]]), (W, H),
                              flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    for i, n in enumerate(frames):
        for f in range(n):
            u = f / n; z = 1 + ZOOM * (u if i % 2 == 0 else 1 - u)
            im = zoomed(i, z)
            if i and f < MIX: im = cv2.addWeighted(im, (f + 1) / (MIX + 1), zoomed(i - 1, z), 1 - (f + 1) / (MIX + 1), 0)
            t = k / FPS; k += 1
            for a in range(N):
                r = int(rad[a]); s = 4 * r; x = int(px[a] + 22 * np.sin(0.5 * t + ph[a])); y = int((py[a] - vy[a] * t) % H)
                if s < y < H - s - 1 and s < x < W - s - 1:
                    roi = im[y - s:y + s + 1, x - s:x + s + 1]
                    roi[:] = np.minimum(255, roi + dots[r] * (0.30 + 0.18 * np.sin(1.3 * t + ph[a]))).astype(np.uint8)
            im[mask] = rim[mask]
            ff.stdin.write(im.tobytes())
    ff.stdin.close()
    if ff.wait(): raise RuntimeError("ffmpeg failed while filming the cards")

def assemble(cards, durs, bd, out, plate=None):
    """Put the narration files vo_*.wav, the drone and the moving cards together. Returns the length in seconds."""
    import soundfile as sf
    frames, sound, sr = [], [], 24000
    for i, dur in enumerate(durs):
        lead = LEAD0 if i == 0 else LEAD; tail = 0.8 if i == len(durs) - 1 else TAIL
        n = int(np.ceil((lead + dur + tail) * FPS)); a, r = sf.read(f"{bd}/vo_{i}.wav", dtype="float32"); assert r == sr
        seg = np.zeros(n * sr // FPS, np.float32); at = int(lead * sr); seg[at:at + len(a)] = a
        frames.append(n); sound.append(seg)
    total = sum(frames) / FPS; sf.write(f"{bd}/voice.wav", np.concatenate(sound), sr)
    drone(total, f"{bd}/drone.wav"); film(cards, frames, f"{bd}/video.mp4", plate)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{bd}/voice.wav", "-i", f"{bd}/drone.wav",
                    "-i", f"{bd}/video.mp4", "-filter_complex", "[0][1]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.7:level=false,aresample=48000[a]",
                    "-map", "2:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out + ".tmp.mp4"], check=True)
    os.replace(out + ".tmp.mp4", out)
    print(f"done {out} {total:.1f}s", flush=True); return total

def main():
    j = json.load(open(sys.argv[1])); out = sys.argv[2]; stills = "--stills" in sys.argv
    bd = os.path.join(os.path.dirname(os.path.abspath(out)), "build_hk"); os.makedirs(bd, exist_ok=True)
    vos = ([j["intro_vo"]] if j.get("intro_vo") else []) + [s["vo"] for s in j["sections"]] + [j["outro_vo"]]
    durs = None if stills else narrate(vos, bd, j)  # first, so that the cards name the voice really used
    bg = background(frame=False); cards = []
    if j.get("intro_vo"): cards.append(intro_card(bg, j))
    for s in j["sections"]:
        im, bottom = verse_card(bg, j, s)
        if bottom > H - 330: print(f"WARNING: text too long ({bottom})", s["label_en"])
        cards.append(im)
    cards.append(lesson_card(bg, j))
    for i, c in enumerate(cards):
        c = c.copy(); border(ImageDraw.Draw(c)); c.save(f"{bd}/card_{i}.png")
    if stills: return
    assemble(cards, durs, bd, out)

if __name__ == "__main__":
    main()
