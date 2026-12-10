"""Sound for «กู้ธนาคาร vs กู้ผ่านแอป ต่างกันยังไง?» (0-85 s): Thai narration (ElevenLabs GarnGluay) + pencil + score.

- Foley from the page (events.json): pencil, lettering, colouring, eraser (PENCIL_GAIN = 0.5), lead ticks, gestures.
- Score: 92 bpm, a plucked harp (pluck.py physical model) leads with eighth-note arpeggios, cajon bass/slap pulse,
  double bass on beat 1; G major -> E minor for the illegal-app section (45.6-71.6 s) -> G; last chord Gmaj9 at 83.5 s.
  Near-silences 35.3-36.5 s and 76.6-77.6 s.
- Narration ~10 dB (RMS) above the music, which ducks and dips 300 Hz-4 kHz under speech.
Run from anywhere:  $LIB/.venv/bin/python films/bank-vs-app/mix.py
"""
import json, os, sys
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.environ.get('LIB') or os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, LIB)
from core.audio import sampler as S
from core.audio.sfx import SR, bp, lp, hp, add, compress, limit, click, thump, ding

D = json.load(open(os.path.join(HERE, 'events.json')))
DUR = float(D['dur']); EV = D['ev']; N = int(round(DUR * SR)); FULL = DUR
tt = np.arange(N) / SR
rng = np.random.default_rng(7)
VO = json.load(open(os.path.join(HERE, 'voice', 'vo.json')))


# ---------------- pencil foley (from the page's marks) ----------------
def activity(kinds):
    a = np.zeros(N); pw = np.zeros(N)
    for e in EV:
        if e['type'] not in kinds: continue
        i0 = int(e['t'] * SR); i1 = min(N, int((e['t'] + max(e['d'], 0.035)) * SR))
        if i1 <= i0: continue
        n = i1 - i0; env = np.ones(n); r = min(n // 3, int(0.01 * SR))
        if r > 0: env[:r] = np.linspace(0, 1, r); env[-r:] = np.linspace(1, 0, r)
        a[i0:i1] += env; pw[i0:i1] += env * e.get('pan', 0)
    pan = np.where(a > 1e-6, pw / np.maximum(a, 1e-6), 0)
    level = 1 - np.exp(-a * 1.1)
    k = int(0.015 * SR); ker = np.ones(k) / k
    return np.convolve(level, ker, 'same'), np.convolve(pan, ker, 'same')


def tooth_noise(lo, hi, grain_hz, depth, seed):
    r = np.random.default_rng(seed)
    x = bp(r.standard_normal(N), lo, hi, 2)
    g = lp(np.abs(r.standard_normal(N)), grain_hz, 1); g = g / (np.percentile(g, 95) + 1e-9)
    return x * ((1 - depth) + depth * np.clip(g, 0, 2.5))


def hand(rate, seed, sharp=1.0):
    r = np.random.default_rng(seed)
    ph = np.cumsum(rate * (1 + 2.5 * lp(r.standard_normal(N), 3, 1)) / SR) * 2 * np.pi
    return (0.5 + 0.5 * np.abs(np.sin(ph))) ** sharp


def pan_st(x, pan):
    th = (pan + 1) * np.pi / 4
    return np.stack([x * np.cos(th), x * np.sin(th)], 1)


# pencil on paper (lines, construction lines, lettering, colouring, lead ticks) at 50% of the original level (-6 dB):
# the user's standing preference for every film (.kiro/steering/film-production.md)
PENCIL_GAIN = 0.5
fol = np.zeros((N, 2))
lv, pn = activity(['pencil']); fol += pan_st(tooth_noise(700, 4200, 380, 0.9, 1) * hand(5, 2) * lv, pn * 0.5) * 0.28
lv, pn = activity(['light']); fol += pan_st(tooth_noise(1400, 5200, 500, 0.9, 3) * hand(7, 4) * lv, pn * 0.5) * 0.11
lv, pn = activity(['write']); fol += pan_st(tooth_noise(900, 4800, 450, 0.92, 5) * hand(10, 6, 1.6) * lv, pn * 0.5) * 0.27
lv, pn = activity(['color']); fol += pan_st(tooth_noise(320, 2600, 220, 0.75, 7) * hand(13, 8, 2.0) * lv, pn * 0.5) * 0.23
lv, pn = activity(['erase']); fol += pan_st(tooth_noise(250, 2200, 160, 0.7, 9) * hand(7, 10, 1.4) * lv, pn * 0.5) * 0.30   # eraser rub
fol *= PENCIL_GAIN
for e in EV:
    t, d, p = e['t'], e['d'], e.get('pan', 0)
    if e['type'] == 'tap':
        add(fol, hp(click(pitch=0.7 + rng.random() * 0.25, v=1.0), 1800) * 0.035 * PENCIL_GAIN, t, 1.0, p * 0.5)
    elif e['type'] in ('gesture', 'punch'):
        n = int(d * SR); x = lp(hp(rng.standard_normal(n), 150), 1300, 2)
        u = np.linspace(0, 1, n); env = np.sin(np.pi * u) ** 1.5
        g = np.stack([x * env, np.roll(x, 211) * env], 1) * 0.05
        i0 = int(t * SR); i1 = min(N, i0 + n); fol[i0:i1] += g[:i1 - i0]
        if e['type'] == 'punch':
            add(fol, thump(0.8, 66) * 0.2, t + 0.02, 1.0, 0)
    elif e['type'] == 'inhale':   # a breath in before the shatter
        n = int(d * SR); u = np.linspace(0, 1, n); x = lp(rng.standard_normal(n), 1800, 2) * u ** 2.2
        add(fol, x / (np.abs(x).max() + 1e-9) * 0.08, t, 1.0, 0)
    elif e['type'] == 'shatter':  # chips of colour scattering, then pattering down into the strip
        for k in range(90):
            tk = t + rng.uniform(0, d) ** 1.3 * (d / d ** 1.3)
            g = hp(rng.standard_normal(int(0.005 * SR)), 2200) * np.exp(-np.arange(int(0.005 * SR)) / (0.0014 * SR))
            add(fol, g * 0.045 * rng.uniform(0.3, 1), tk, 1.0, np.clip(rng.normal(0, 0.35), -1, 1))
    elif e['type'] == 'stamp':   # a rubber stamp hitting paper: a dry low thump and a short paper slap
        add(fol, thump(1.0, 85) * 0.26, t, 1.0, p * 0.4); add(fol, hp(click(pitch=0.5, v=1.0), 500) * 0.1, t + 0.005, 1.0, p * 0.4)
    elif e['type'] == 'land':
        add(fol, thump(0.8, 60) * 0.2, t, 1.0, 0)
    elif e['type'] == 'coins':   # small coins: three short metallic dings
        for k in range(3):
            c = hp(ding(v=1.0), 2500) * 0.05
            add(fol, c, t + k * 0.07 + rng.uniform(0, 0.02), 1.0, p * 0.5)
room = lp(rng.standard_normal(N), 420, 2) * 0.003
fol += np.stack([room, np.roll(room, 1013)], 1)

# ---------------- score ----------------
# 92 bpm (bar = 2.609 s): a plucked harp leads (core/audio/pluck.py), cajon bass/slap pulse, double bass on 1;
# G major for the table, E minor for the illegal-app section (45.6-71.6 s), G again; guitar only on the last chord (83.5 s)
from core.audio import pluck as P
BEAT = 60 / 92; BAR = 4 * BEAT
CH = {'G': [43, 50, 55, 59, 62], 'Em': [40, 47, 52, 55, 59], 'C': [48, 52, 55, 60, 64], 'D': [50, 54, 57, 62, 66],
      'Am': [45, 52, 57, 60, 64], 'B7': [47, 51, 54, 57, 59], 'Gmaj9': [43, 50, 54, 57, 59, 62]}
QUIET = [(35.3, 36.5), (76.6, 77.6)]
quiet = lambda t: any(a <= t < b for a, b in QUIET)
ev = []; harp = []
for b in range(33):
    t0 = b * BAR
    if t0 >= 83.4: break
    minor = 45.6 <= t0 < 71.6
    name = ['Em', 'C', 'Am', 'B7'][b % 4] if minor else ['G', 'Em', 'C', 'D'][b % 4]
    vo = CH[name]
    if quiet(t0): continue
    # harp: an arpeggio up the chord on eighths, the top note on beat 3 held
    for k in range(8):
        t = t0 + k * BEAT / 2
        if quiet(t) or t < 0.3: continue
        p = vo[[0, 2, 3, 4, 3, 2, 3, 1][k]] + 12
        harp.append((t, p, 0.62 if k in (0, 4) else 0.46))
    if t0 >= 5.3:
        ev.append((t0, 'jazz_bass', vo[0] - 12 if vo[0] >= 40 else vo[0], BEAT * 1.8, 0.56, -0.05, 0.95))
        for k, v in [(0, 'bass'), (1, 'slap'), (2, 'bass'), (3, 'slap')]:
            t = t0 + k * BEAT
            if quiet(t): continue
            ev.append((t, 'cajon', v, 0.25, 0.42 if v == 'bass' else 0.3, 0.0, 0.5 if not minor else 0.42))
for t, p, v in [(2.1, 76, 0.32), (12.4, 71, 0.3), (31.0, 74, 0.3), (32.6, 79, 0.34), (37.0, 64, 0.32), (41.8, 67, 0.4), (41.82, 74, 0.32),
                (48.2, 64, 0.36), (53.8, 66, 0.32), (64.8, 63, 0.32), (74.9, 74, 0.3), (78.8, 79, 0.38), (78.82, 83, 0.3)]:
    ev.append((t, 'vibraphone', p, 1.4, v, 0.25, 0.55))
for j, p in enumerate(CH['Gmaj9']):
    ev.append((83.5 + j * 0.03, 'guitar_nylon', p, 2.4, 0.42, -0.25 + j * 0.1, 0.66))
    harp.append((83.5 + j * 0.06, p + 12, 0.5))
ev.append((83.5, 'jazz_bass', 31, 2.0, 0.6, 0, 1.0))
S.seed(31)
music = S.render(ev, dur=FULL + 1.0, master=False)
hb = np.zeros_like(music)
for t, p, v in harp:
    x = P.pluck('harp', p, 2.2, vel=v)
    add(hb, x * 0.5, t, 1.0, 0.25)
music = music + hb
music = S.room(music, size=0.34, mix=0.18)[:N]
if len(music) < N: music = np.vstack([music, np.zeros((N - len(music), 2))])
music *= np.clip((FULL - tt) / 2.0, 0, 1)[:, None] ** 1.3

# ---------------- narration ----------------
voice = np.zeros((N, 2)); speak = np.zeros(N)
for vid, st in VO.items():
    x, sr = sf.read(os.path.join(HERE, 'out', 'voice', vid + '.wav'))
    if x.ndim > 1: x = x.mean(1)
    x = resample_poly(x, SR, sr) if sr != SR else x
    x = hp(x, 80)
    x = compress(x / (np.abs(x).max() + 1e-9) * 0.6, thr=0.18, ratio=3.0)
    s = int(round(st * SR)); a, b = max(0, s), min(N, s + len(x))
    voice[a:b] += np.stack([x[a - s:b - s]] * 2, 1)
    speak[max(0, s - int(0.15 * SR)):min(N, s + len(x) + int(0.25 * SR))] = 1
k = int(0.12 * SR); speak = np.convolve(speak, np.ones(k) / k, 'same')
mid = np.stack([bp(music[:, c], 300, 4000, 2) for c in (0, 1)], 1)
music = music - mid * (0.55 * speak)[:, None]
music *= (1 - 0.45 * speak)[:, None]
rms = lambda x, m: np.sqrt(np.mean(x[m] ** 2) + 1e-12)
on = speak > 0.5
vg = 10 ** (10 / 20) * rms(music.mean(1), on) / rms(voice.mean(1), voice.mean(1) != 0)
voice *= vg
mix = voice + music + fol * (1 - 0.35 * speak)[:, None] * 0.9
mix = np.stack([compress(mix[:, 0], thr=0.35, ratio=2.2), compress(mix[:, 1], thr=0.35, ratio=2.2)], 1)
mix = np.stack([limit(mix[:, 0]), limit(mix[:, 1])], 1)
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
sf.write(os.path.join(HERE, 'out', 'mix.wav'), mix.astype(np.float32), SR)
db = lambda x: 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)
print('mix', mix.shape, 'peak', round(float(np.abs(mix).max()), 3), '| voice vs music (speaking) dB', round(db(voice.mean(1)[on]) - db(music.mean(1)[on]), 1))
cr = S.credits(['guitar_nylon', 'jazz_bass', 'cajon', 'vibraphone'])
open(os.path.join(HERE, 'out', 'instruments.txt'), 'w').write('\n'.join(cr) if isinstance(cr, list) else str(cr))
