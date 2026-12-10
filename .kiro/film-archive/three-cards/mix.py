"""Sound for «มีบัตรเครดิต 3 ใบ ใช้ใบไหน รูดอะไร?» (0-78 s): Thai narration (ElevenLabs GarnGluay) + pencil + score.

- Foley from the page (events.json): pencil, lettering, colouring, eraser (PENCIL_GAIN = 0.5), lead ticks, gestures.
- Score: 104 bpm, mbira leads with jazz double bass and bongos; the key rises one step per tip (C -> D -> E) and
  returns to C for the closing question, with hand claps; last chord Cmaj9 at 75.0 s. Near-silences 22.4-23.0 s, 63.8-64.4 s.
- Narration ~10 dB (RMS) above the music, which ducks and dips 300 Hz-4 kHz under speech.
Run from anywhere:  $LIB/.venv/bin/python films/three-cards/mix.py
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
# 104 bpm (bar = 2.308 s): mbira leads, jazz double bass, bongos; the key rises one step per tip —
# C major (intro + tip 1) -> D major (tip 2, 23-45.6 s) -> E major (tip 3, 45.6-64.4 s) -> C major for the question,
# with hand claps on 2 and 4 under the question; last chord Cmaj9 at 75.0 s
BEAT = 60 / 104; BAR = 4 * BEAT
PROG = [0, 9, 5, 7]          # I - vi - IV - V, semitones above the key
SHAPE = {0: [0, 4, 7, 12], 9: [-3, 0, 4, 9], 5: [5, 9, 12, 17], 7: [7, 11, 14, 19]}
def key_at(t):
    if 23.0 <= t < 45.6: return 62     # D
    if 45.6 <= t < 64.4: return 64     # E
    return 60                          # C
QUIET = [(22.4, 23.0), (63.8, 64.4)]
quiet = lambda t: any(a <= t < b for a, b in QUIET)
ev = []
for b in range(33):
    t0 = b * BAR
    if t0 >= 74.9: break
    K = key_at(t0 + 0.01); deg = PROG[b % 4]; sh = SHAPE[deg]
    if quiet(t0): continue
    for k in (0, 2):
        t = t0 + k * BEAT
        if t < 2.3 or quiet(t): continue
        ev.append((t, 'jazz_bass', K - 24 + deg + (7 if k == 2 else 0), BEAT * 1.6, 0.55, -0.05, 0.95))
    # mbira: eighth-note pattern over the chord
    for i, j in enumerate([0, 2, 1, 3, 2, 1, 3, 2]):
        t = t0 + i * BEAT / 2
        if quiet(t) or t < 0.25: continue
        ev.append((t, 'mbira', K + sh[j], 0.6, 0.36 if i % 2 == 0 else 0.28, 0.2, 0.6))
    # bongos once the tips start
    if t0 >= 9.2:
        for i, v in enumerate(['bongo_low_high_velocity', None, 'bongo_high', 'bongo_high', 'bongo_low_high_velocity', None, 'bongo_high', None]):
            t = t0 + i * BEAT / 2
            if v and not quiet(t): ev.append((t, 'world_perc', v, 0.2, 0.26 if 'low' in v else 0.2, -0.25, 0.42))
    # claps under the question
    if t0 >= 64.4:
        for k in (1, 3):
            ev.append((t0 + k * BEAT, 'world_perc', 'hand_clap', 0.2, 0.3, 0.1, 0.45))
# one accent per tip and on the key numbers
for t, p, v in [(9.3, 72, 0.4), (23.2, 74, 0.4), (36.0, 81, 0.36), (42.2, 86, 0.36), (45.7, 76, 0.4), (56.8, 83, 0.38), (64.8, 79, 0.42)]:
    ev.append((t, 'vibraphone', p, 1.4, v, 0.25, 0.5))
for j, p in enumerate([48, 55, 59, 62, 64, 67]):
    ev.append((75.0 + j * 0.03, 'mbira', p + 12, 2.0, 0.4, 0.2 - j * 0.05, 0.6))
ev.append((75.0, 'jazz_bass', 36, 2.0, 0.6, 0, 1.0))
S.seed(47)
music = S.render(ev, dur=FULL + 1.0, master=False)
music = S.room(music, size=0.3, mix=0.16)[:N]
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
cr = S.credits(['mbira', 'jazz_bass', 'world_perc', 'vibraphone'])
open(os.path.join(HERE, 'out', 'instruments.txt'), 'w').write('\n'.join(cr) if isinstance(cr, list) else str(cr))
