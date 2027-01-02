"""Punjabi narration in Sam's own cloned voice (used with his permission, only for his videos).
Model: dheeyantra/dhee-indic-f5 (CC-BY-NC-4.0, non-commercial), fine-tuned from ai4bharat/IndicF5.
The voice clip is PRIVATE: it lives in the private repo CAWATCHDOG/sam-voice, never in this public one.
Needs: pip install f5-tts vocos safetensors soundfile. About 20 s of computing per second of speech on 2 CPUs."""
import os, re, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.environ.get("SAM_VOICE_DIR", "/home/claude/sam-voice")
REF, TXT = os.path.join(DIR, "ref.wav"), os.path.join(DIR, "ref.txt")
_c = None

def available(): return os.path.exists(REF) and os.path.exists(TXT)

def load():
    global _c
    if _c: return _c
    import torch, soundfile as sf
    from huggingface_hub import hf_hub_download
    from safetensors.torch import load_file
    from f5_tts.model import DiT, CFM
    from f5_tts.model.utils import get_tokenizer
    from vocos.feature_extractors import MelSpectrogramFeatures
    from vocos.models import VocosBackbone
    from vocos.heads import ISTFTHead
    from vocos import Vocos
    vm, n = get_tokenizer(os.path.join(HERE, "indicf5_vocab.txt"), "custom")
    m = CFM(transformer=DiT(dim=1024, depth=22, heads=16, ff_mult=2, text_dim=512, conv_layers=4, text_mask_padding=False,
                            pe_attn_head=1, text_num_embeds=n, mel_dim=100),
            mel_spec_kwargs=dict(n_fft=1024, hop_length=256, win_length=1024, n_mel_channels=100, target_sample_rate=24000,
                                 mel_spec_type="vocos"), odeint_kwargs=dict(method="euler"), vocab_char_map=vm)
    v = Vocos(MelSpectrogramFeatures(24000, 1024, 256, 100, "center"), VocosBackbone(100, 512, 1536, 8), ISTFTHead(512, 1024, 256, "center"))
    sd = load_file(hf_hub_download("dheeyantra/dhee-indic-f5", "model.safetensors"))
    part = lambda p: {k[len(p):]: x for k, x in sd.items() if k.startswith(p)}
    m.load_state_dict(part("ema_model.")); v.load_state_dict(part("vocoder.")); m.eval(); v.eval()
    a, sr = sf.read(REF, dtype="float32"); assert sr == 24000 and a.ndim == 1
    _c = (m, v, vm, torch.tensor(a)[None], open(TXT, encoding="utf-8").read().strip())
    return _c

# The closing words, exactly as Sam chose them by ear (Jan 2 2027, sample E): the SECOND Waheguru of this take is the right one,
# so it is also put in the first place. Always spoken alone, with this exact text and speed, or the take comes out different.
CLOSING = "ਵਾਹੇਗੁਰੂ ਜੀ ਕਾ \u0a16\u0a3cਾਲਸਾ, ਵਾਹੇਗੁਰੂ ਜੀ ਕੀ \u0a5eਤੇਹ।"
CLOSING_RE = "ਵਾਹੇਗੁਰੂ ਜੀ ਕਾ (?:\u0a16\u0a3c|\u0a59|ਖ)ਾਲਸਾ[,।]? *ਵਾਹੇਗੁਰੂ ਜੀ ਕੀ (?:\u0a2b\u0a3c|\u0a5e|ਫ)ਤੇਹ[।.]?"
CLOSING_LEN, CLOSING_CUT = 62726, (1.38, 1.88, 0.48)   # samples; seconds: 2nd Waheguru from, to; where the first "ji" starts

def join_closing(w):
    if abs(len(w) - CLOSING_LEN) > 480: print("WARNING: the closing words came out different from Sam's sample E; the good Waheguru was not copied"); return w
    a, b, c = (int(x * 24000) for x in CLOSING_CUT); n = 240
    seg = w[b - n:b]; c = max(range(c - 120, c + 121), key=lambda k: float(np.dot(seg, w[k - n:k]) / (np.linalg.norm(w[k - n:k]) + 1e-6)))
    f = np.linspace(0, 1, n); mix = seg * (1 - f) + w[c - n:c] * f
    return np.concatenate([w[a:b - n], mix, w[c:]])

def chunks(text, limit=170):
    """Whole sentences, joined up to the limit; a longer sentence is cut at commas."""
    text = re.sub(r"\s*[—–-]\s*", ", ", text)
    out, cur = [], ""
    for s in re.findall(r"[^।?!]+[।?!]?", text):
        for p in ([s] if len(s) <= limit else re.findall(r"[^,]+,?", s)):
            if cur and len(cur) + len(p) > limit: out.append(cur.strip()); cur = ""
            cur += p
    return [c for c in out + [cur.strip()] if c.strip(" ।,")]

def speak(text, path, steps=20, pace=None):
    """pace: the fastest speech allowed, in UTF-8 bytes of text per second. It never goes faster than Sam's own recording."""
    import torch, soundfile as sf
    m, v, vm, ref, rt = load(); out = []; t0 = time.time(); parts = re.split(f"({CLOSING_RE})", text)
    cs = [c for i, p in enumerate(parts) for c in ([CLOSING] if i % 2 else chunks(p) if p.strip(" ।,") else [])]
    for i, c in enumerate(cs):
        full = rt + " " + c; bad = {x for x in full if x not in vm}
        if bad: print("WARNING: the voice cannot read:", bad)
        L = ref.shape[-1] // 256; spb = max(L / len(rt.encode()), 93.75 / pace if pace and c != CLOSING else 0); dur = L + max(60, int(spb * len(c.encode())))
        torch.manual_seed(7)
        with torch.inference_mode():
            mel, _ = m.sample(cond=ref, text=[list(full)], duration=dur, steps=steps, cfg_strength=2.0, sway_sampling_coef=-1.0)
            w = v.decode(mel[:, L:].permute(0, 2, 1))[0].numpy()
        k = np.where(np.abs(w) > 0.02)[0]; w = w[max(0, k[0] - 1200):k[-1] + 2400]
        w = w / np.abs(w).max() * 0.9; f = np.linspace(0, 1, 240); w[:240] *= f; w[-240:] *= f[::-1]
        if c == CLOSING: w = join_closing(w)
        out += [w] + ([np.zeros(4800)] if i < len(cs) - 1 else [])
    a = np.concatenate(out).astype(np.float32); sf.write(path, a, 24000)
    print(f"Sam's voice: {len(a)/24000:.1f} s of speech in {time.time()-t0:.0f} s", flush=True)
    return len(a) / 24000
