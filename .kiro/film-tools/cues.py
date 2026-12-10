"""cues.py · subtitle cues from voice/vo.json (line start times, on beats) + out/voice/dur.json (spoken lengths).
Writes voice/cues.json (read by the page) and subtitles_th.srt (the subtitles are burned in, so not <name>.srt).
Rule: a cue opens 0.1 s before its line and stays >= 1.8 s and >= speech + 0.6 s, closing 0.04 s before the next one."""
import json, os
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L = {l['id']: l for l in json.load(open(os.path.join(D, 'voice/lines.json')))}
VO = json.load(open(os.path.join(D, 'voice/vo.json'))); dur = json.load(open(os.path.join(D, 'out/voice/dur.json')))
ids = sorted(VO, key=lambda k: VO[k]); cues = []; bad = 0
for i, k in enumerate(ids):
    vo = VO[k]; t0 = round(vo - .1, 3); t1 = max(t0 + 1.8, vo + dur[k] + .6)
    if i + 1 < len(ids): t1 = min(t1, VO[ids[i + 1]] - .1 - .04)
    if t1 - t0 < max(1.8, dur[k] + .6) - 1e-6: print('WARNING: cue too short', k, round(t1 - t0, 2)); bad += 1
    if i + 1 < len(ids) and vo + dur[k] > VO[ids[i + 1]] - .05: print('WARNING: line overlaps the next', k); bad += 1
    cues.append({'id': k, 'vo': vo, 't0': t0, 't1': round(t1, 3), 'sub': L[k]['sub'], 'speech': dur[k]})
json.dump(cues, open(os.path.join(D, 'voice/cues.json'), 'w'), ensure_ascii=False, indent=1)
def ts(x): x = max(0, x); h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60; return f'{h:02d}:{m:02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}'
out = []
for n, c in enumerate(cues, 1): out += [str(n), f"{ts(c['t0'])} --> {ts(c['t1'])}", *c['sub'].split('\n'), '']
open(os.path.join(D, 'subtitles_th.srt'), 'w').write('\n'.join(out))
for c in cues: print(f"{c['id']} {c['t0']:6.2f}–{c['t1']:6.2f}  hold {c['t1']-c['t0']:.2f}s  speech {c['speech']:.2f}s")
raise SystemExit(1 if bad else 0)
