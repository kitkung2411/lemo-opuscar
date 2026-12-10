"""Sound for «รูดก่อน จ่ายทีหลัง ทำงานยังไง?» (0-66 s): Thai narration (ElevenLabs GarnGluay) + pencil on paper + score.

- Foley is driven by the page (events.json: one event per mark, gestures, the punch-in, coins).
- Score on a 100 bpm grid (bar = 2.4 s): F major (kalimba motif, nylon guitar arpeggios, jazz double bass, egg shaker,
  soft vibraphone) → D minor for the minimum-payment section (33.6-54.6 s: no shaker, sparse guitar) → F major again
  with the kalimba motif as a bookend; last chord at 62.4 s, ringing out.
  Near-silences: 8.4-9.0 s (before the bank) and 32.0-33.6 s (breath: bass alone, one held note).
- Narration: out/voice/<id>.wav placed at voice/vo.json; compressed, then ~10 dB (RMS) above the music, which ducks and
  dips in 300 Hz-4 kHz while the narrator speaks.
Run from anywhere:  $LIB/.venv/bin/python films/card-pay-later/mix.py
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
    elif e['type'] == 'coins':   # small coins: three short metallic dings
        for k in range(3):
            c = hp(ding(v=1.0), 2500) * 0.05
            add(fol, c, t + k * 0.07 + rng.uniform(0, 0.02), 1.0, p * 0.5)
room = lp(rng.standard_normal(N), 420, 2) * 0.003
fol += np.stack([room, np.roll(room, 1013)], 1)

# ---------------- score ----------------
BEAT = 0.6; BAR = 4 * BEAT
CH = {   # voicing (guitar), bass root, bass fifth
    'Fmaj7': ([53, 57, 60, 64], 41, 48), 'Dm7': ([50, 57, 60, 65], 38, 45), 'Bbmaj7': ([53, 58, 62, 65], 34, 41),
    'C7sus': ([55, 58, 60, 65], 36, 43), 'C7': ([52, 58, 60, 64], 36, 43),
    'Dm9': ([53, 57, 60, 64], 38, 45), 'Gm7': ([53, 58, 62, 65], 43, 38), 'A7': ([55, 61, 64, 67], 45, 40), 'Fadd9': ([53, 57, 60, 67], 41, 48)}
MAJ = ['Fmaj7', 'Dm7', 'Bbmaj7', 'C7sus']
MIN = ['Dm9', 'Bbmaj7', 'Gm7', 'A7']
QUIET = [(8.4, 9.0), (32.0, 33.6)]
quiet = lambda t: any(a <= t < b for a, b in QUIET)
MINOR = (33.6, 54.6)
ev = []
nbars = int(np.ceil(FULL / BAR))
for b in range(nbars):
    t0 = b * BAR
    if t0 >= 62.4: break
    minor = MINOR[0] <= t0 + 0.01 < MINOR[1]
    name = MIN[(b - 14) % 4] if minor else MAJ[b % 4]
    vo, root, fifth = CH[name]
    for beat in range(4):
        t = t0 + beat * BEAT
        if quiet(t): continue
        # double bass on 1 and 3, from the bank (9.0 s) on
        if t >= 9.0 and beat in (0, 2):
            ev.append((t, 'jazz_bass', root if beat == 0 else fifth, BEAT * 1.6, 0.6 if not minor else 0.55, -0.05, 0.95))
    # guitar: eighth-note arpeggio in F, sparse dyads in D minor
    if t0 >= 9.0 - 1e-6 or b == 3:
        for k in range(8):
            t = t0 + k * BEAT / 2
            if t < 9.0 or quiet(t): continue
            if minor:
                if k not in (0, 4): continue
                for j, pch in enumerate(vo[1:3]):
                    ev.append((t + j * 0.012, 'guitar_nylon', pch, 0.9, 0.3, -0.2 + j * 0.1, 0.62))
            else:
                pch = vo[[0, 2, 1, 3, 2, 1, 3, 2][k]] + (12 if k in (3, 6) else 0)
                ev.append((t, 'guitar_nylon', pch, 0.5, 0.3 + 0.06 * (k % 2 == 0), -0.2 + 0.05 * k, 0.6))
# egg shaker on eighths (F sections only, from bar 2)
for i in range(int(62.4 / (BEAT / 2))):
    t = i * BEAT / 2
    if t < BAR or quiet(t) or MINOR[0] <= t < MINOR[1] + BAR: continue
    ev.append((t, 'world_perc', 'egg_shaker_soft', 0.2, 0.18 + 0.08 * (i % 2), 0.3, 0.42))
# kalimba: one note per word of the question; the same motif comes back for the answer
for t, pch, v in [(0.3, 72, 0.5), (0.75, 69, 0.45), (1.66, 65, 0.48), (2.1, 67, 0.42), (2.5, 69, 0.45), (2.76, 72, 0.5),
                  (55.8, 72, 0.5), (56.25, 69, 0.45), (56.7, 65, 0.48), (57.1, 67, 0.44), (57.6, 69, 0.46), (60.2, 72, 0.48),
                  (61.62, 69, 0.44), (62.4, 65, 0.5)]:
    ev.append((t, 'kalimba', pch, 1.6, v, 0.2, 0.7))
# vibraphone: a soft accent on each new idea
for t, pch, v in [(9.0, 77, 0.42), (9.02, 72, 0.32), (11.0, 74, 0.3), (12.3, 69, 0.3), (17.5, 72, 0.3), (21.1, 76, 0.3),
                  (24.66, 77, 0.32), (29.4, 81, 0.34), (37.3, 62, 0.3), (39.0, 57, 0.4), (39.02, 62, 0.32), (41.5, 65, 0.28),
                  (51.0, 69, 0.36), (51.02, 62, 0.28), (55.6, 77, 0.38)]:
    ev.append((t, 'vibraphone', pch, 1.6, v, 0.25, 0.55))
# breath: bass alone, one held note
ev.append((32.4, 'jazz_bass', 38, 1.2, 0.5, 0, 0.9))
# the last chord: F add9, guitar strum + bass, left to ring
for j, pch in enumerate([41, 48, 53, 57, 60, 67]):
    ev.append((62.4 + j * 0.03, 'guitar_nylon', pch, 2.8, 0.45, -0.25 + j * 0.08, 0.68))
ev.append((62.4, 'jazz_bass', 29, 2.4, 0.6, 0, 1.0))
ev.append((62.4, 'vibraphone', 72, 3.0, 0.32, 0.25, 0.55))
S.seed(11)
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
cr = S.credits(['guitar_nylon', 'jazz_bass', 'world_perc', 'vibraphone', 'kalimba'])
open(os.path.join(HERE, 'out', 'instruments.txt'), 'w').write('\n'.join(cr) if isinstance(cr, list) else str(cr))
