"""asr_th.py · speech-to-text check for the Thai narration (faster-whisper, language th).
  python tools/asr_th.py voice/lines.json out/voice [--model large-v3-turbo] [--threshold 0.85] [--only L01,L02]
Each WAV is padded with 0.6 s of silence, transcribed, and compared character by character (spaces, punctuation and
thousands separators removed) with both the spoken text ("tts", numbers as words) and the on-screen text ("sub", digits);
the better match counts. A line may carry an "asr" field with the expected transcription. Writes out/voice/asr.json.
Exit 0 when every line passes, 1 otherwise."""
import argparse, json, os, re, sys, difflib
import numpy as np, soundfile as sf
from faster_whisper import WhisperModel

ap = argparse.ArgumentParser()
ap.add_argument('lines'); ap.add_argument('vdir')
ap.add_argument('--model', default=os.environ.get('WHISPER_MODEL', 'large-v3-turbo'))
ap.add_argument('--threshold', type=float, default=0.85); ap.add_argument('--only', default='')
a = ap.parse_args()
lines = json.load(open(a.lines)); only = set(x for x in a.only.split(',') if x)
m = WhisperModel(a.model, device='cpu', compute_type='int8')

def norm(s):
    s = re.sub(r'(?<=\d),(?=\d{3})', '', s)
    s = re.sub(r'[\s\.\,\!\?\-\u2013\u2014\:\;\"\'\(\)%ๆ]', '', s)
    return s.replace('เปอร์เซ็นต์', '').replace('เปอร์เซนต์', '')

res, bad = {}, []
for L in lines:
    if only and L['id'] not in only: continue
    x, sr = sf.read(os.path.join(a.vdir, L['id'] + '.wav'))
    if x.ndim > 1: x = x.mean(1)
    if sr != 16000:
        from scipy.signal import resample_poly
        x = resample_poly(x, 16000, sr)
    pad = np.zeros(int(.6 * 16000)); x = np.concatenate([pad, x, pad]).astype(np.float32)
    segs, _ = m.transcribe(x, language='th', beam_size=5, vad_filter=False)
    heard = ''.join(s.text for s in segs).strip()
    cands = [L.get('asr')] if L.get('asr') else [L.get('tts', ''), L['sub'].replace('\n', ' ')]
    score = max(difflib.SequenceMatcher(None, norm(c), norm(heard)).ratio() for c in cands)
    ok = score >= a.threshold
    res[L['id']] = {'heard': heard, 'score': round(score, 3), 'ok': ok}
    print(f"{'OK ' if ok else 'BAD'} {L['id']} {score:.2f}  heard: {heard}")
    if not ok: bad.append(L['id'])
p = os.path.join(a.vdir, 'asr.json'); old = json.load(open(p)) if os.path.exists(p) else {}
old.update(res); json.dump(old, open(p, 'w'), ensure_ascii=False, indent=1)
print('all lines pass' if not bad else 'differ: ' + ','.join(bad))
sys.exit(1 if bad else 0)
