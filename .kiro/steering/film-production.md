# Film production preferences (kitkung2411)

Apply to every new film made in this repo, from the film after `films/supp-card/` onward.

## Narration
- Voice: ElevenLabs voice **GarnGluay** (Thai). Use its voice ID with `tools/tts_el.py --voice <ID>`; the key is in `ELEVENLABS_API_KEY`.
  - Voice ID: `W2zHAa9mXG1beuuELFLS`.
  - It is a Voice Library voice: the API refuses it on a free ElevenLabs plan (HTTP 402 `paid_plan_required`, tested 6 Dec 2026). If that error comes back, stop and ask the user (upgrade the plan, or which voice to use instead); never switch voices silently.
  - Model: `eleven_v4`, `language_code: th`. Every line must still pass `tools/asr_th.py`.
- Earlier films (credit-vs-debit … supp-card) used Matilda (`XrExE9yKIg1WjnnlVkGX`); don't re-voice them unless asked.

## Background music
- Each film gets **its own score**: change the instrumentation, tempo, key and feel from one film to the next, chosen to suit the narrator's delivery and the topic (e.g. calm and warm for saving tips, brighter for rewards and benefits, sparser and lower for debt warnings).
- Only the background music rotates. Keep the narrator, the 9:16 frame and the facts-first approach the same.
- Stay inside the style's sound palette in `styles/<slug>/STYLE.md` (§ Sound palette); vary within it, and write down in `TREATMENT.md` which score this film uses and how it differs from the previous film's.
- Keep the mix rules: voice about 10 dB (RMS) above the music, music ducks under speech, master −14 LUFS.

## Framing: original values (Reels left-edge margin cancelled)
- The Reels left-edge margin used only in `films/loan-rejected/` (`SAFE_L = 96`, `SAFE_R = 24`) was **cancelled by the user on 7 Dec 2026**. From `films/no-payslip/` on, use the original framing in every film:
  - `cam(t)`: no extra zoom-out or shift (zoom = keyframe zoom × `SX`);
  - subtitle chip: left at `x = 56·SX` (right-aligned chips `W − 56·SX − w`), max text width `W − 200·SX`.
- Don't add a margin again unless the user asks.

## Pencil / pen foley level
- Play the sound of pen or pencil on paper at **50% of the level the style's demo mix uses (gain 0.5, −6 dB)**. This covers lines, construction lines, lettering, colouring and the lead tick at each touch-down. It does not cover gestures, punches or object sounds (coins and the like). Set by the user on 6 Dec 2026, starting with `films/card-pay-later/`.
- In `mix.py`, keep it as one constant, `PENCIL_GAIN = 0.5`, multiplied into the summed pencil layers and the tap clicks. Don't fold it into the per-layer gains, so the value stays easy to find and change.
- Check it before delivery: render the mix once more with `PENCIL_GAIN = 0` and compare. The pencil stem (mix − mix without pencil) should measure 6 dB below the demo-level stem.

## Carried-over defaults
- 9:16 (1080×1920), Thai narration and burned-in subtitles, no storyboard stop unless asked.
- Draw the real things the topic is about (cards, coins, bills, statements, calendars), no metaphors.
- Facts from the Bank of Thailand or Thai banks' own sites, listed in `FACTS.md`; calculated examples labelled "ตัวอย่าง".

## Starting a new session: read this first
1. `sh .kiro/film-tools/sandbox-setup.sh` once (foreground, several minutes): ffmpeg 7, packages, sample libraries, Whisper model. Then `. .kiro/film-tools/env.sh` at the start of **every** command.
2. Check `ELEVENLABS_API_KEY` is set and test one line (see "Sandbox setup" below).
3. New film: `sh .kiro/film-template/new-film.sh <name> <poster-second>` creates `films/<name>/` with the Tablet Sketch engine (`index.html`), `mix.py`, `build.sh`, the voice tools and the fonts.
4. Previous films: their text sources are in `.kiro/film-archive/<name>/` (TREATMENT, FACTS, CREDITS, index.html, mix.py, voice lines and timing, subtitles). `films/` itself is not in git; the rendered `.mp4` files are not kept. To rebuild one: copy its archive folder to `films/<name>/`, copy `.kiro/film-tools/*.py` into `tools/`, fetch the fonts (see `new-film.sh`), then `sh films/<name>/build.sh` (re-voices only if `out/voice/` is missing, which uses ElevenLabs credits).

## Workflow per film (what worked over 11 films)
1. **Facts first.** Search, open the primary page (BoT notifications on bot.or.th, banks' rate tables), and write `FACTS.md` with the quoted wording. Leave out any number you can't verify, and say in FACTS what was left out. Label invented numbers "ตัวอย่าง" on the page.
2. **Script** `voice/lines.json`: `sub` with digits (on screen), `tts` with numbers spelled out (spoken). Generate with `tts_el.py`, check with `asr_th.py`.
3. **Number traps** (Whisper on Thai): "หนึ่งหมื่น" is often heard as 1,000; say "หมื่นบาท"/"ราคาหมื่นบาท". "สามหมื่น" can become "30 บาท"; add "บาทถ้วน". "ศูนย์" can come out as "สูน". Long exact figures (20,888) and "72 เดือน" keep failing; say "สองหมื่นกว่าบาท"/"หกปี" and show the exact figure in `sub` and on the page. Loanwords (เครดิตบูโร, ดิจิทัล, แบล็กลิสต์, ไมล์) come back in Latin letters: put what Whisper heard in `asr`. A wrong **number** is never accepted; a wrong **meaning** (e.g. "แม้" heard as "ไม่") is also redone.
4. **Timing**: snap each line's start to the film's beat grid (`vo.json`), at least `max(speech + 0.6, 1.8) + 0.25` s after the previous line's start; then `tools/cues.py`.
5. **Treatment** `TREATMENT.md`: three candidate structures and the choice, one signature move not used before, the cue map. Then write the page section of `index.html`.
6. **Review** with stills and contact sheets (`still.mjs --range`, `core/render/sheet.py`), fix overlaps, then `readcheck.mjs` until it exits 0. The engine (`.kiro/film-template/index.html`) already has these fixes: one reused ImageData buffer (no memory crash), a right-side text clip pad of 1.1 × size (Thai tone marks and the last glyph aren't cut), subtitle wrap into 2 lines or more.
7. **Render** `events.mjs` → `video.mjs --workers 4` → `mix.py` → `mux.sh … 24 1` (separate commands).
8. **Checks before delivery**: pencil stem −6.0 dB (`PENCIL_GAIN` 1.0 / 0.0 renders), `blackdetect` = 0, `grep SAFE_ index.html` = 0, and Whisper **per line cut from the final mix** (cut at `vo − 0.15` to `vo + dur + 0.25`, pad 0.6 s, 16 kHz). Whole-file transcription of a long mix mis-hears numbers that are fine line by line. When testing a WAV with faster-whisper directly, pass a 16 kHz file or path, never a 44.1 kHz array (gives garbage).
9. **Deliver** in `films/<name>/`: `<name>.mp4`, `poster.jpg`, `subtitles_th.srt`, `TREATMENT.md`, `FACTS.md`, `CREDITS`, `build.sh`. Copy the text sources to `.kiro/film-archive/<name>/` and commit them.

## Scores already used (pick something different next)
| Film | Tempo / key | Lead and colour |
|---|---|---|
| card-pay-later | 100 · F → Dm → F | kalimba, nylon guitar, double bass, shaker |
| cash-advance | 80 · Am → C | fingerpicked nylon guitar, bass |
| salary-loan | 120 · G (Em dip) | vibraphone lead, walking bass, guitar stabs |
| zero-percent | 90 · D → Bm → D | kalimba/vibraphone call-and-response |
| loan-rejected | 76 · Cm → E♭ | double bass melody, vibraphone pads |
| no-payslip | 108 · 3/4 · B♭ (Gm) | marimba lead |
| bank-vs-app | 92 · G → Em → G | plucked harp (pluck.py), cajón |
| many-applications | 84 · A → F♯m → A | ukulele, accordion |
| credit-bureau | 78 · D♭ (B♭m) | music box (pluck.py) over strings, glockenspiel |
| loan-vs-cashcard | 88 · E♭ → Cm → E♭ | flute + clarinet, pizzicato cellos, tambourine |
| three-cards | 104 · C → D → E → C | mbira, bongos, claps; key rises per tip |

## Tools kept in the repo (`.kiro/film-tools/`)
`films/` is ignored by git, so the film-specific tools live here. `new-film.sh` copies them into each new project (`films/<name>/tools/`).
- `sandbox-setup.sh` / `env.sh` — one-time sandbox setup and the environment to source in every command.
- `tts_el.py` — Thai narration through ElevenLabs (default voice GarnGluay, model eleven_v4). Reads `voice/lines.json` (`id`, `sub` = on-screen text with digits, `tts` = spoken text with numbers spelled out, optional `asr`), writes `out/voice/<id>.wav` + `dur.json`.
- `asr_th.py` — Thai speech-to-text check with faster-whisper (`large-v3-turbo`); every line must pass. When Whisper writes an English loanword in Latin letters ("Mile", "Debit"), put what it heard in the line's `asr` field. A number heard wrong is never OK: regenerate or reword the `tts` text.
- `cues.py` — subtitle cues from `voice/vo.json` (start times) + `out/voice/dur.json`; writes `voice/cues.json` and `subtitles_th.srt`.

## Sandbox setup at the start of a session (Kiro Web)
1. `ffmpeg` 7+ is not installed and `/usr/local/bin` is read-only: download the static build into `/projects/sandbox/.tools/` and check its MD5:
   `curl -fsSL -o /tmp/ff.tar.xz https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz` (+ the `.md5` file), unpack, copy `ffmpeg` and `ffprobe` to `/projects/sandbox/.tools/`, then `export PATH=/projects/sandbox/.tools:$PATH` in every command.
2. `~/.local/share` is read-only and `/tmp` is cleared between commands, so give uv persistent folders:
   `export UV_PYTHON_INSTALL_DIR=/projects/sandbox/.tools/uv-python UV_CACHE_DIR=/projects/sandbox/.tools/uv-cache`, then `sh .kiro/skills/lemo-opuscar/scripts/setup.sh deps voice music` in the foreground (background jobs don't survive the command).
3. Fonts (OFL, downloaded into `films/<name>/fonts/` by `new-film.sh`): **Sriracha** for page lettering, **Mali SemiBold** for subtitles (all Tablet Sketch films from card-pay-later on). Earlier films also used Kanit and Sarabun. Source: `https://github.com/google/fonts/tree/main/ofl/<family>`.
4. Test the voice first: one short line through `tts_el.py` + `asr_th.py`. A `402 paid_plan_required` means the key's account can't use library voices: ask the user before going on.
5. Render with `--workers 4` (6 workers timed out on Tablet Sketch pages); run long steps (readcheck, render) as separate commands so each stays under the 30-minute limit.
