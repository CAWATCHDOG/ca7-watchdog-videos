"""Punjabi speech with Meta MMS-TTS (facebook/mms-tts-pan). CC-BY-NC 4.0: non-commercial use only."""
import sys, re, unicodedata, numpy as np, torch, soundfile as sf
from transformers import VitsModel, AutoTokenizer
_m = _t = None
def load():
    global _m, _t
    if _m is None:
        _t = AutoTokenizer.from_pretrained("facebook/mms-tts-pan")
        _m = VitsModel.from_pretrained("facebook/mms-tts-pan").eval()
        torch.manual_seed(7)
    return _m, _t
SPEED = 1.5  # Sam, Dec 21 2026: 50% faster than the first videos (rate 0.9, pauses 0.35 s); rate 1.5 measures about 1.5x because the model rounds sounds up
def speak(text, path, rate=1.5, steady=False):
    """steady=True: even word timing, no split at commas, and a soft end on every phrase (stops choppy or clipped words)."""
    m, t = load(); sr = m.config.sampling_rate
    text = unicodedata.normalize("NFD", text).replace("—", ",")
    parts = [p.strip() for p in re.split(r"[।.!?;:]+" if steady else r"[।.,!?;:]+", text) if p.strip()]
    out = []
    for i, p in enumerate(parts):
        ids = t(p, return_tensors="pt")
        with torch.no_grad():
            m.speaking_rate = rate
            if steady: m.noise_scale_duration = 0.3; torch.manual_seed(7)
            w = m(**ids).waveform[0].numpy()
        if steady:
            w = w.copy(); n = min(len(w) // 4, int(0.04 * sr)); w[-n:] *= np.linspace(1, 0, n) ** 0.5
        out += [w, np.zeros(int(sr * (0.35 / SPEED if i < len(parts) - 1 else 0)), np.float32)]
    a = np.concatenate(out); a = a / max(1e-6, np.abs(a).max()) * 0.9
    from scipy.signal import resample_poly
    a = resample_poly(a, 3, 2).astype(np.float32)  # 16 kHz -> 24 kHz, same as the rest of the mix
    sf.write(path, a, 24000); return len(a) / 24000
if __name__ == "__main__":
    print(speak(sys.argv[1], sys.argv[2]))
