"""tts_el.py · Thai narration through the ElevenLabs API (key from $ELEVENLABS_API_KEY, never printed or stored).
  python tools/tts_el.py voice/lines.json out/voice [--voice ID (default GarnGluay)] [--model eleven_v4] [--only L01,L02] [--force]
Writes one 44.1 kHz mono WAV per line (leading/trailing silence trimmed) and dur.json {id: seconds}.
Existing WAVs are kept unless --force or --only names them. Needs ffmpeg on PATH."""
import argparse, json, os, subprocess, sys, tempfile, time, urllib.request, urllib.error
import numpy as np, soundfile as sf

ap = argparse.ArgumentParser()
ap.add_argument('lines'); ap.add_argument('out')
ap.add_argument('--voice', default=os.environ.get('EL_VOICE', 'W2zHAa9mXG1beuuELFLS'))
ap.add_argument('--model', default=os.environ.get('EL_MODEL', 'eleven_v4'))
ap.add_argument('--only', default=''); ap.add_argument('--force', action='store_true')
ap.add_argument('--stability', type=float, default=0.5); ap.add_argument('--seed', type=int, default=7)
a = ap.parse_args()
KEY = os.environ.get('ELEVENLABS_API_KEY')
if not KEY: sys.exit('ELEVENLABS_API_KEY is not set')
lines = json.load(open(a.lines)); os.makedirs(a.out, exist_ok=True)
only = set(x for x in a.only.split(',') if x)

def synth(text):
    body = json.dumps({'text': text, 'model_id': a.model, 'language_code': 'th', 'seed': a.seed,
                       'voice_settings': {'stability': a.stability, 'similarity_boost': 0.75}}).encode()
    url = f'https://api.elevenlabs.io/v1/text-to-speech/{a.voice}?output_format=mp3_44100_128'
    for k in range(4):
        req = urllib.request.Request(url, body, {'xi-api-key': KEY, 'Content-Type': 'application/json', 'Accept': 'audio/mpeg'})
        try:
            with urllib.request.urlopen(req, timeout=120) as r: return r.read()
        except urllib.error.HTTPError as e:
            msg = e.read()[:300].decode('utf-8', 'replace')
            if e.code in (429, 500, 502, 503) and k < 3: time.sleep(3 * (k + 1)); continue
            sys.exit(f'ElevenLabs HTTP {e.code}: {msg}')

def trim(x, sr, thr=0.012, pad=0.05):
    env = np.convolve(np.abs(x), np.ones(int(.01 * sr)) / int(.01 * sr), 'same')
    idx = np.where(env > thr * np.abs(x).max())[0]
    if len(idx) == 0: return x
    s0, s1 = max(0, idx[0] - int(pad * sr)), min(len(x), idx[-1] + int(pad * sr))
    return x[s0:s1]

dpath = os.path.join(a.out, 'dur.json')
dur = json.load(open(dpath)) if os.path.exists(dpath) else {}
for L in lines:
    wav = os.path.join(a.out, L['id'] + '.wav')
    if os.path.exists(wav) and not a.force and L['id'] not in only and L['id'] in dur: continue
    if only and L['id'] not in only and os.path.exists(wav): continue
    mp3 = synth(L.get('tts', L['sub']))
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, 'a.mp3'); open(p, 'wb').write(mp3)
        q = os.path.join(td, 'a.wav')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p, '-ac', '1', '-ar', '44100', q], check=True)
        x, sr = sf.read(q)
    x = trim(x, sr)
    sf.write(wav, x.astype(np.float32), sr)
    dur[L['id']] = round(len(x) / sr, 3)
    print(f"{L['id']}  {dur[L['id']]:.2f}s")
json.dump(dur, open(dpath, 'w'), indent=1)
