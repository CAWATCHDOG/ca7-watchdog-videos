#!/usr/bin/env python3
"""Corner anchor for the Watchdog videos (approved by Sam, Dec 25, 2026).
Sam stays in the corner the whole time (no full-screen shots). His face comes from ONE HeyGen clip of him
(anchor/live_face.mp4, silent) that is reused every day, so no HeyGen credits are needed: for each new narration
this picks the pieces of the clip whose mouth movements fit the sound, and blends them. It also adds
word-by-word captions in the empty band above the bottom box.
prepare() runs the analysis with the voice model's Python (it has librosa and faster-whisper).
If anything fails it returns None and the renderer uses the old looping clip."""
import difflib, json, os, re, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
CLIP, FEATS = os.path.join(HERE, "../anchor/live_face.mp4"), os.path.join(HERE, "../anchor/live_face.npz")
FPS, FW, FH = 30, 300, 375

# ---------- analysis (voice model's Python) ----------
def feats(y, n):
    import librosa
    sr = 16000; hop = sr / FPS; h = 533
    m = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13, hop_length=h, n_fft=1024)[1:]
    e = librosa.power_to_db(librosa.feature.rms(y=y, hop_length=h, frame_length=1024)[0] ** 2, ref=np.max)
    k = min(m.shape[1], len(e)); m, e = m[:, :k], e[:k]; v = e > -38
    m = (m - m[:, v].mean(1, keepdims=True)) / (m[:, v].std(1, keepdims=True) + 1e-6)
    pad = max(0, n - k)
    m = np.pad(m, ((0, 0), (0, pad)), mode="edge")[:, :n]; v = np.pad(v, (0, pad))[:n]
    return m.T.astype(np.float32), v, np.clip((np.pad(e, (0, pad), constant_values=-80)[:n] + 45) / 45, 0, 1).astype(np.float32)

def analyse(job):
    import librosa
    from faster_whisper import WhisperModel
    scenes, out = json.load(open(job)); z = np.load(FEATS)
    sm, sv, se, hand, D, awake = [z[k] for k in ("m", "v", "e", "hand", "D", "start_ok")]; N = len(sm)
    J = np.full((N, N), 1e3, np.float32)
    for i in range(N):
        J[i] = 3.2 + D[min(i + 1, N - 1)] * 0.55
        if i + 1 < N: J[i, i + 1] = 0
    w = WhisperModel("base.en", compute_type="int8"); res = []
    nz = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
    for vo, wav, dur, lead in scenes:
        n = int(dur * FPS); y = librosa.load(wav, sr=16000)[0]; k = int(round(lead * FPS))
        tm, tv, te = feats(y, n); tm, tv, te = np.roll(tm, k, 0), np.roll(tv, k), np.roll(te, k); tv[:k] = False; te[:k] = 0
        c = np.sqrt(((tm[:, None] - sm[None]) ** 2).mean(-1)) * tv[:, None] * sv[None]
        c = c + np.abs(te[:, None] - se[None]) * 2.2 + (tv[:, None] != sv[None]) * 1.6 + hand[None] * 50.0
        cost = c[0] + (~awake) * 50.0; bp = np.zeros((n, N), np.int32)      # start with open eyes (first frame = cover picture)
        for t in range(1, n):
            tot = cost[:, None] + J; bp[t] = tot.argmin(0); cost = tot[bp[t], np.arange(N)] + c[t]
        p = [int(cost.argmin())]
        for t in range(n - 1, 0, -1): p.append(int(bp[t, p[-1]]))
        T = vo.split(); st = [None] * len(T)
        hs = [x for s in w.transcribe(y, word_timestamps=True)[0] for x in s.words]
        for a, b, m in difflib.SequenceMatcher(None, [nz(x) for x in T], [nz(h.word) for h in hs], autojunk=False).get_matching_blocks():
            for q in range(m): st[a + q] = float(hs[b + q].start)
        ks = [i for i, x in enumerate(st) if x is not None]
        st = [float(x) for x in np.interp(range(len(T)), ks, [st[i] for i in ks])] if len(ks) > len(T) * 0.5 else None
        W, S2, joined = [], [], False      # captions: "S B eleven" is shown as "SB eleven", "A I" as "AI"
        for x, t in zip(T, st or []):
            letter = re.fullmatch(r"[A-Z][.,?!]?", x) is not None
            if letter and W and joined and W[-1].isalpha(): W[-1] += x
            else: W.append(x); S2.append(t)
            joined = letter
        res.append({"path": p[::-1], "words": W, "times": S2})
    json.dump(res, open(out, "w"))

# ---------- drawing (renderer's Python) ----------
def prepare(scenes, work):
    """scenes: [(vo, wav, dur, lead)]. Returns one plan per scene, or None."""
    try:
        import sam_english
        job, out = work + "/live_job.json", work + "/live_plan.json"
        if os.path.exists(out): os.remove(out)
        json.dump([[[a, os.path.abspath(b), c, d] for a, b, c, d in scenes], os.path.abspath(out)], open(job, "w"))
        subprocess.run([sam_english.PY, os.path.abspath(__file__), os.path.abspath(job)], check=True, env={**os.environ, "HF_HUB_DISABLE_XET": "1"})
        _load(); print("LOOK USED: Sam's HeyGen face in the corner, matched to the words"); return json.load(open(out))
    except Exception as e:
        print("LOOK FALLBACK: old looping clip used,", repr(e)[:300]); return None

_src = None
def _load():
    global _src
    if _src is None:
        try: import cv2
        except ImportError:
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", "opencv-python-headless"], check=True)
            import cv2
        cap = cv2.VideoCapture(CLIP); _src = []
        while True:
            ok, f = cap.read()
            if not ok: break
            _src.append(cv2.resize(f, (FW, FH), interpolation=cv2.INTER_AREA))
        assert len(_src) == len(np.load(FEATS)["v"]), "clip and features differ"
    return _src

def _morph(a, b, t):
    import cv2
    d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); ga, gb = [cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) for x in (a, b)]
    f, g = d.calc(ga, gb, None), d.calc(gb, ga, None); yy, xx = np.mgrid[0:FH, 0:FW].astype(np.float32); R = cv2.BORDER_REPLICATE
    wa = cv2.remap(a, xx - f[..., 0] * t, yy - f[..., 1] * t, cv2.INTER_LINEAR, borderMode=R)
    wb = cv2.remap(b, xx - g[..., 0] * (1 - t), yy - g[..., 1] * (1 - t), cv2.INTER_LINEAR, borderMode=R)
    return cv2.addWeighted(wa, 1 - t, wb, t, 0)

def faces(p):
    s = _load(); N = len(s); res = [s[i] for i in p]
    for t in range(1, len(p)):
        if p[t] != p[t - 1] + 1:
            for k in range(4):
                q = t - 2 + k
                if 0 < q < len(p): res[q] = _morph(s[min(N - 1, max(0, p[t - 1] + q - t + 1))], s[min(N - 1, max(0, p[t] + q - t))], (k + 1) / 5)
    return res

def encode(M, png, wav, out, dur, plan, lead=0.15, captions=True):
    """M = the renderer module (fonts, colours, sizes, levels_for)."""
    import cv2
    from PIL import Image, ImageDraw
    W, H, S = M.W, M.H, M.ASCALE
    base = np.array(Image.open(png).convert("RGB")); lv = M.levels_for(wav, dur, lead); fs = faces(plan["path"])
    m = Image.new("L", (FW * 4, FH * 4), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, FW * 4, FH * 4], 104, fill=255); m = m.resize((FW, FH), Image.LANCZOS)
    def frame(level, face):
        im = Image.fromarray(cv2.cvtColor(face, cv2.COLOR_BGR2RGB)).convert("RGBA"); im.putalpha(m)
        b = Image.new("RGBA", (340, 452), (0, 0, 0, 0)); d = ImageDraw.Draw(b); g = int(3 + 9 * level)
        d.rounded_rectangle([17 - g, 12 - g, 23 + FW + g, 18 + FH + g], 30 + g, fill=(220, 60, 60, int(80 + 150 * level)))
        b.alpha_composite(im, (20, 15))
        d.rounded_rectangle([80, 396, 260, 446], 25, fill=(220, 60, 60, 255)); d.ellipse([98, 413, 114, 429], fill="white")
        d.text((124, 402), "ON AIR", font=M.font("Bold", 28), fill="white")
        for i in range(4):
            h = int(6 + 22 * level * (0.55 + 0.45 * ((i * 37) % 10) / 10)); d.rectangle([226 + i * 7, 421 - h // 2, 230 + i * 7, 421 + h // 2], fill="white")
        return np.array(b.resize((int(340 * S), int(452 * S)), Image.LANCZOS)).astype(np.float32)
    # captions go in the lowest empty band above the bottom box; no empty band, no captions
    y0 = None
    if captions and plan["words"]:
        free = (np.abs(base.astype(int) - np.array(M.BG)).max((1, 2)) < 6)
        CB = getattr(M, "CAPTION_BAND", 95)   # renderer may ask for bigger captions placed lower (defaults = old look)
        if getattr(M, "CAPTION_Y_FIXED", None): y0 = M.CAPTION_Y_FIXED   # renderer with a fixed layout (background is not flat)
        else:
            for y in range(getattr(M, "CAPTION_Y_MAX", 1370), 1240, -5):
                if free[y - 10:y + CB + 10].all(): y0 = y; break
    chunks, cur = [], []
    for w, t in zip(plan["words"], plan["times"]):
        if cur and (len(" ".join(x for x, _ in cur)) + len(w) > 21 or cur[-1][0][-1] in ".?!,"): chunks.append(cur); cur = []
        cur.append((w, t))
    if cur: chunks.append(cur)
    flat = [(c, i, t) for c, ch in enumerate(chunks) for i, (_, t) in enumerate(ch)]; cache = {}
    def cap(c, k):
        if (c, k) not in cache:
            size = getattr(M, "CAPTION_SIZE", 62)
            while True:
                f = M.font("Black", size); im = Image.new("RGBA", (W, int(getattr(M, "CAPTION_SIZE", 62) * 1.5) + 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im); s = " ".join(w for w, _ in chunks[c]).upper()
                if d.textlength(s, font=f) <= W - 120: break
                size -= 3
            x = (W - d.textlength(s, font=f)) / 2
            for i, (w, _) in enumerate(chunks[c]):
                d.text((x, 8), w.upper(), font=f, fill=(255, 196, 61, 255) if i == k else (245, 247, 250, 255)); x += d.textlength(w.upper() + " ", font=f)
            cache.clear(); cache[c, k] = np.array(im).astype(np.float32)
        return cache[c, k]
    def put(fr, o, x, y):
        h, w = o.shape[:2]; a = o[..., 3:] / 255; r = fr[y:y + h, x:x + w]; fr[y:y + h, x:x + w] = (o[..., :3] * a + r * (1 - a)).astype(np.uint8)
    tmp = out[:-4] + ".tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
                          "-filter_complex", f"[1:a]adelay={int(lead * 1000)}:all=1,apad,atrim=duration={dur},aresample=48000[a]", "-map", "0:v", "-map", "[a]",
                          "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2", "-t", str(dur), tmp], stdin=subprocess.PIPE)
    for f in range(int(dur * FPS)):
        fr = base.copy(); put(fr, frame(lv[f], fs[min(f, len(fs) - 1)]), W - 65 - int(340 * S), getattr(M, "ANCHOR_Y", 76))
        if y0:
            now = [z for z in flat if z[2] <= f / FPS - lead + 0.03]
            if now: put(fr, cap(*now[-1][:2]), 0, y0)
        p.stdin.write(fr.tobytes())
    p.stdin.close()
    if p.wait(): raise SystemExit("ffmpeg failed")
    os.replace(tmp, out)

if __name__ == "__main__": analyse(sys.argv[1])
