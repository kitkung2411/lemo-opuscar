"""Sound for «ติดเครดิตบูโร หมายความว่าอะไร?» (0-105 s): Thai narration (ElevenLabs GarnGluay) + pencil + score.

- Foley from the page (events.json): pencil, lettering, colouring, eraser (PENCIL_GAIN = 0.5), lead ticks, gestures.
- Score: 78 bpm, D-flat major; a music box (pluck.py model) carries the melody over sustained violins and cellos,
  pizzicato bass on beat 1, soft glockenspiel on each new number; B-flat minor for the ruler section (34.6-72 s);
  no guitar; last chord Dbmaj9 at 102.0 s. Near-silences 33.2-34.4 s and 90.8-92.2 s.
- Narration ~10 dB (RMS) above the music, which ducks and dips 300 Hz-4 kHz under speech.
Run from anywhere:  $LIB/.venv/bin/python films/credit-bureau/mix.py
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
# 78 bpm (bar = 3.077 s), D-flat major: a music box (plucked model) carries the melody over sustained strings
# (violins + cellos), pizzicato bass on beat 1, a soft glockenspiel on every new number; B-flat minor for the ruler
# section (34.6-72 s); no guitar at all; last chord Dbmaj9 at 102.0 s
from core.audio import pluck as P
BEAT = 60 / 78; BAR = 4 * BEAT
CH = {'Db': [61, 65, 68, 73], 'Bbm': [58, 61, 65, 70], 'Gb': [54, 58, 61, 66], 'Ab': [56, 60, 63, 68], 'Ebm': [51, 58, 63, 66],
      'Fm': [53, 56, 60, 65], 'Dbmaj9': [61, 65, 68, 72, 75]}
BASS = {'Db': 37, 'Bbm': 34, 'Gb': 30, 'Ab': 32, 'Ebm': 39, 'Fm': 41}
QUIET = [(33.2, 34.4), (90.8, 92.2)]
quiet = lambda t: any(a <= t < b for a, b in QUIET)
ev = []; box = []
for b in range(36):
    t0 = b * BAR
    if t0 >= 102.0: break
    minor = 34.6 <= t0 < 72.0
    name = ['Bbm', 'Gb', 'Ebm', 'Fm'][b % 4] if minor else ['Db', 'Bbm', 'Gb', 'Ab'][b % 4]
    vo = CH[name]
    if quiet(t0): continue
    # strings: a sustained chord, cellos low and violins high, long attacks
    for p in (vo[0] - 12, vo[1] - 12):
        ev.append(dict(t=t0, inst='cellos', pitch=max(p, 38), dur=BAR * 0.98, vel=0.32, pan=-0.2, gain=0.5, attack=0.5))
    for p in (vo[2], vo[3]):
        ev.append(dict(t=t0, inst='violins', pitch=p + (12 if p < 55 else 0), dur=BAR * 0.98, vel=0.26, pan=0.2, gain=0.42, attack=0.6))
    if t0 >= 4.0:
        ev.append((t0, 'contrabass_pizz', BASS[name] if BASS[name] >= 40 else BASS[name] + 12, BEAT * 1.4, 0.5, -0.05, 0.9))
    # music box: a falling-and-rising figure of four notes on beats 1, 2, 3, 4 (one per beat), top note on beat 3
    for k, idx in enumerate([3, 1, 2, 0]):
        t = t0 + k * BEAT
        if quiet(t) or t < 0.3: continue
        box.append((t, vo[idx] + 12, 0.5 if k in (0, 2) else 0.38))
for t, p, v in [(1.54, 85, 0.3), (5.39, 80, 0.3), (10.0, 78, 0.34), (16.15, 83, 0.32), (20.0, 85, 0.34), (28.46, 90, 0.34),
                (34.62, 85, 0.34), (35.6, 87, 0.3), (50.0, 80, 0.32), (63.85, 78, 0.34), (65.0, 70, 0.4), (66.4, 66, 0.4),
                (72.08, 85, 0.32), (94.0, 80, 0.34), (98.2, 85, 0.34)]:
    ev.append((t, 'glockenspiel', p + 12 if p < 79 else p, 1.2, v, 0.25, 0.5))
for j, p in enumerate(CH['Dbmaj9']):
    box.append((102.0 + j * 0.05, p + 12, 0.5))
ev.append(dict(t=102.0, inst='cellos', pitch=37, dur=2.4, vel=0.34, pan=-0.2, gain=0.5, attack=0.3))
ev.append(dict(t=102.0, inst='violins', pitch=68, dur=2.4, vel=0.28, pan=0.2, gain=0.42, attack=0.4))
S.seed(41)
music = S.render(ev, dur=FULL + 1.0, master=False)
hb = np.zeros_like(music)
for t, p, v in box:
    x = P.pluck('music_box', p, 1.8, vel=v)
    add(hb, x * 0.55, t, 1.0, 0.2)
music = music + hb
music = S.room(music, size=0.4, mix=0.2)[:N]
if len(music) < N: music = np.vstack([music, np.zeros((N - len(music), 2))])
music *= np.clip((FULL - tt) / 2.2, 0, 1)[:, None] ** 1.3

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
cr = S.credits(['violins', 'cellos', 'contrabass_pizz', 'glockenspiel'])
open(os.path.join(HERE, 'out', 'instruments.txt'), 'w').write('\n'.join(cr) if isinstance(cr, list) else str(cr))
