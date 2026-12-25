#!/usr/bin/env python3
"""English narration in Sam's own cloned voice, for his Watchdog channel videos only (he recorded his permission, Dec 25, 2026).
Model: Chatterbox (Resemble AI, MIT license). The voice clip is PRIVATE: ref_en.wav in CAWATCHDOG/sam-voice, never copied here.
On/off switch: tools/voice.json {"voice": "sam"} or {"voice": "stock"}.
About 6 s of computing per second of speech on 2 CPUs. Finished sentences are cached, so if it stops with
"NOT FINISHED" (exit code 3), run the same render command again until it finishes."""
import difflib, hashlib, json, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(os.environ.get("SAM_VOICE_DIR", "/home/claude/sam-voice"), "ref_en.wav")
VENV, CACHE = "/home/claude/vc/v", "/home/claude/tts/sam_cache"
PY = VENV + "/bin/python"

def wanted():
    try: return json.load(open(os.path.join(HERE, "voice.json")))["voice"] == "sam"
    except Exception: return False

def setup():
    if subprocess.run([PY, "-c", "import chatterbox, faster_whisper"], capture_output=True).returncode if os.path.exists(PY) else True:
        print("Installing the voice model (a few minutes, once)...", flush=True)
        subprocess.run([sys.executable, "-m", "venv", "--system-site-packages", VENV], check=True)
        subprocess.run([PY, "-m", "pip", "install", "-q", "chatterbox-tts", "faster-whisper"], check=True)

def get_ref():
    """Fetch the newest private voice sample if this machine doesn't have it yet."""
    if os.path.exists(REF): return True
    d = os.path.dirname(REF); q = dict(capture_output=True, timeout=120)
    if os.path.isdir(d + "/.git"):
        subprocess.run(["git", "-C", d, "fetch", "-q", "--depth=1", "origin", "main"], **q)
        subprocess.run(["git", "-C", d, "checkout", "-q", "FETCH_HEAD", "--", "ref_en.wav"], **q)
    else: subprocess.run(["git", "clone", "-q", "--depth=1", "https://github.com/CAWATCHDOG/sam-voice", d], **q)
    return os.path.exists(REF)

def stop_once(kind, msg):
    """First time: stop so the problem can be fixed. Second time: carry on, so a day's video is never lost."""
    os.makedirs(CACHE, exist_ok=True); mark = f"{CACHE}/stopped_{kind}_{time.strftime('%Y%m%d')}"
    if os.path.exists(mark): return
    open(mark, "w").close(); print("STOPPED, NOT FINISHED: " + msg, flush=True); sys.exit(3)

SEC_PER_WORD = 0.317   # measured on the Rep Report of Dec 25, 2026
def prepare(texts, wavs):
    """Speak every text into its wav. Returns True if Sam's voice was used, False for the stock voice."""
    if not wanted(): return False
    t0 = time.time()
    print("Sam's voice: allow 10 minutes per run (timeout 600000 ms). If it stops or says NOT FINISHED, run the SAME command again; finished sentences are kept.", flush=True)
    try: ok = get_ref()
    except Exception: ok = False
    if not ok: stop_once("voice", "Sam's private voice sample is missing, and Sam wants his own voice and face in this video. Fix: add_repo(owner CAWATCHDOG, repo sam-voice, access read), "
        "clone it to /home/claude/sam-voice (private: never copy or publish its files), then run the SAME command again. Only if that is impossible, run it again anyway: the stock voice is used; tell Sam.")
    if not ok: print("VOICE FALLBACK: ref_en.wav not found (add the repo CAWATCHDOG/sam-voice, read access), stock voice used"); return False
    secs = sum(len(t.split()) for t in texts) * SEC_PER_WORD + 0.45 * len(texts)
    if secs > 87: stop_once("length", f"the text would run about {secs:.0f} s and the limit is 88 s. Fix: shorten the vo texts to about {int((85 - 0.45 * len(texts)) / SEC_PER_WORD)} words in all (outro included), then run the SAME command again.")
    try: setup()
    except Exception as e: print("VOICE FALLBACK: install failed,", e); return False
    os.makedirs(CACHE, exist_ok=True); job = CACHE + "/job.json"
    json.dump([texts, wavs], open(job, "w"))
    rc = subprocess.run([PY, os.path.abspath(__file__), job], env={**os.environ, "HF_HUB_DISABLE_XET": "1", "PYTHONDONTWRITEBYTECODE": "1", "TQDM_DISABLE": "1", "SAM_T0": str(t0)}).returncode
    if rc == 3: sys.exit(3)
    if rc: print("VOICE FALLBACK: the voice model failed, stock voice used"); return False
    print("VOICE USED: Sam's AI-cloned voice"); return True

# Hard names: spellings to try, and the sounds (IPA) that must be heard. Checked against Sam's own recording ("Lodi" = loh-DYE).
SAY = {"TREES": ["Trees"], "Lodi": ["Low dye"], "Nguyen": ["Wynn", "Noo-win", "Nwin", "Oo-win", "Win"]}
SOUND = {"Lodi": r"l o[ʊː]? ?[dɾ] a ?ɪ", "Nguyen": r"(?<!v )\bw [ɪᵻiɛ]ː? n"}
def sentences(t, limit=190):
    out = []
    for s in re.findall(r"[^.?!]+[.?!]*", t):
        s = s.strip()
        if not re.search(r"\w", s): continue
        if out and len(out[-1]) < 45 and len(out[-1]) + len(s) < limit: out[-1] += " " + s
        else: out.append(s)
    return out

def spell(s, k):
    for a, b in SAY.items(): s = re.sub(rf"\b{a}\b", b[k % len(b)], s)
    return s

_p = None
def sounds(a16):
    """What was really said, as IPA sounds."""
    global _p
    import torch
    if _p is None:
        from transformers import Wav2Vec2ForCTC, Wav2Vec2FeatureExtractor
        from huggingface_hub import hf_hub_download
        N = "facebook/wav2vec2-lv-60-espeak-cv-ft"
        _p = (Wav2Vec2FeatureExtractor.from_pretrained(N), Wav2Vec2ForCTC.from_pretrained(N).eval(),
              {v: k for k, v in json.load(open(hf_hub_download(N, "vocab.json"))).items()})
    fe, m, voc = _p
    with torch.inference_mode(): ids = m(fe(a16, sampling_rate=16000, return_tensors="pt").input_values).logits[0].argmax(-1).tolist()
    return " ".join(voc[i] for k, i in enumerate(ids) if (k == 0 or i != ids[k - 1]) and voc[i][0] not in "<|")

def worker(job):
    import numpy as np, soundfile as sf, torch, librosa
    texts, wavs = json.load(open(job)); t0 = float(os.environ.get("SAM_T0", time.time())); limit = float(os.environ.get("MAX_MINUTES", "7")) * 60
    m = w = None; total = sum(len(sentences(t)) for t in texts); n = 0
    sig = hashlib.sha1(open(REF, "rb").read()).hexdigest()
    norm = lambda s: re.sub(r"[^a-z ]", "", s.lower().replace("-", " ")).split()
    for text, wav in zip(texts, wavs):
        parts = []
        for s in sentences(text):
            p = f"{CACHE}/{hashlib.sha1((sig + s + str([SAY[k] for k in SAY if k in s])).encode()).hexdigest()}.wav"
            if not os.path.exists(p):
                if time.time() - t0 > limit:
                    print(f"NOT FINISHED: {n} of {total} sentences spoken. Run the same command again.", flush=True); sys.exit(3)
                if m is None:
                    torch.set_num_threads(os.cpu_count())
                    from chatterbox.tts import ChatterboxTTS
                    from faster_whisper import WhisperModel
                    m = ChatterboxTTS.from_pretrained("cpu"); w = WhisperModel("base.en", compute_type="int8")
                    m.prepare_conditionals(REF, exaggeration=0.5)
                best = None
                names = [k for k in SOUND if re.search(rf"\b{k}\b", s)]
                for k, seed in enumerate((7, 11, 23) if not names else (3, 7, 11, 23, 5, 31, 42, 17, 29, 61)):
                    torch.manual_seed(seed); a = m.generate(spell(s, k), exaggeration=0.5, cfg_weight=0.4)[0].numpy()
                    a, _ = librosa.effects.trim(a, top_db=38)
                    heard = " ".join(x.text for x in w.transcribe(librosa.resample(a, orig_sr=m.sr, target_sr=16000))[0])
                    # compare without number words, which are written back as digits
                    num = set("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion point first second third fourth fifth seventh a b s".split())
                    x, y = ([k for k in norm(z) if k not in num] for z in (s, heard))
                    r = difflib.SequenceMatcher(None, " ".join(x), " ".join(y)).ratio()
                    if names:
                        h = sounds(librosa.resample(a, orig_sr=m.sr, target_sr=16000)); good = sum(bool(re.search(SOUND[z], h)) for z in names)
                        r = min(1.0, r + 0.08) if good == len(names) else r - 0.5   # the name must sound right first
                        print("  name check", names, "ok" if good == len(names) else "retry", "|", h, flush=True)
                    if best is None or r > best[0]: best = (r, a, heard)
                    if r > 0.93: break
                if best[0] < 0.8: print(f"WARNING: check this sentence ({best[0]:.2f}): {s!r} was heard as {best[2]!r}", flush=True)
                sf.write(p + ".tmp.wav", best[1], m.sr); os.replace(p + ".tmp.wav", p)
            a, sr = sf.read(p); parts += [a / max(1e-6, np.abs(a).max()) * 0.9, np.zeros(int(sr * 0.22))]; n += 1
        a = np.concatenate(parts[:-1]); sf.write(wav + ".raw.wav", a, sr)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav + ".raw.wav", "-af", f"atempo={os.environ.get('SAM_TEMPO', '1.12')}", wav], check=True)
        os.remove(wav + ".raw.wav")

if __name__ == "__main__": worker(sys.argv[1])
