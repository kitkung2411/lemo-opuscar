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

## Reels safe margin (left edge)
- Instagram/Facebook Reels zoom the 9:16 video slightly and crop a little off the left edge. Keep every drawing, note and subtitle clear of it, in every film from `films/loan-rejected/` on (set by the user on 7 Dec 2026).
- Values, in pixels of the 1080×1920 frame: **`SAFE_L = 96`** on the left, **`SAFE_R = 24`** on the right.
- Page films (the Tablet Sketch engine): apply the margin inside `cam(t)` so it holds in every shot. Scale the zoom by `k = (W − (SAFE_L + SAFE_R)·SX) / W`, then shift the camera so the content moves right by `(SAFE_L − SAFE_R)/2·SX` pixels. Paper grain still fills the whole frame, so no border shows. Subtitles start at `x = SAFE_L·SX`, and their maximum width is `W − (SAFE_L + 40)·SX`.
- Check it: in the contact sheet, no letter, line or subtitle chip may come within 96 px of the left edge, including at the whole-page ending.

## Pencil / pen foley level
- Play the sound of pen or pencil on paper at **50% of the level the style's demo mix uses (gain 0.5, −6 dB)**. This covers lines, construction lines, lettering, colouring and the lead tick at each touch-down. It does not cover gestures, punches or object sounds (coins and the like). Set by the user on 6 Dec 2026, starting with `films/card-pay-later/`.
- In `mix.py`, keep it as one constant, `PENCIL_GAIN = 0.5`, multiplied into the summed pencil layers and the tap clicks. Don't fold it into the per-layer gains, so the value stays easy to find and change.
- Check it before delivery: render the mix once more with `PENCIL_GAIN = 0` and compare. The pencil stem (mix − mix without pencil) should measure 6 dB below the demo-level stem.

## Carried-over defaults
- 9:16 (1080×1920), Thai narration and burned-in subtitles, no storyboard stop unless asked.
- Draw the real things the topic is about (cards, coins, bills, statements, calendars), no metaphors.
- Facts from the Bank of Thailand or Thai banks' own sites, listed in `FACTS.md`; calculated examples labelled "ตัวอย่าง".

## Tools kept in the repo (`.kiro/film-tools/`)
`films/` is ignored by git, so the film-specific tools live here. Copy them into each new project: `mkdir -p films/<name>/tools && cp .kiro/film-tools/*.py films/<name>/tools/`.
- `tts_el.py` — Thai narration through ElevenLabs (default voice GarnGluay, model eleven_v4). Reads `voice/lines.json` (`id`, `sub` = on-screen text with digits, `tts` = spoken text with numbers spelled out, optional `asr`), writes `out/voice/<id>.wav` + `dur.json`.
- `asr_th.py` — Thai speech-to-text check with faster-whisper (`large-v3-turbo`); every line must pass. When Whisper writes an English loanword in Latin letters ("Mile", "Debit"), put what it heard in the line's `asr` field. A number heard wrong is never OK: regenerate or reword the `tts` text.
- `cues.py` — subtitle cues from `voice/vo.json` (start times) + `out/voice/dur.json`; writes `voice/cues.json` and `subtitles_th.srt`.

## Sandbox setup at the start of a session (Kiro Web)
1. `ffmpeg` 7+ is not installed and `/usr/local/bin` is read-only: download the static build into `/projects/sandbox/.tools/` and check its MD5:
   `curl -fsSL -o /tmp/ff.tar.xz https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz` (+ the `.md5` file), unpack, copy `ffmpeg` and `ffprobe` to `/projects/sandbox/.tools/`, then `export PATH=/projects/sandbox/.tools:$PATH` in every command.
2. `~/.local/share` is read-only and `/tmp` is cleared between commands, so give uv persistent folders:
   `export UV_PYTHON_INSTALL_DIR=/projects/sandbox/.tools/uv-python UV_CACHE_DIR=/projects/sandbox/.tools/uv-cache`, then `sh .kiro/skills/lemo-opuscar/scripts/setup.sh deps voice music` in the foreground (background jobs don't survive the command).
3. Fonts used so far (OFL, download into `films/<name>/fonts/`): Kanit, Sarabun, Mali from `https://github.com/google/fonts/tree/main/ofl/<family>`.
4. Test the voice first: one short line through `tts_el.py` + `asr_th.py`. A `402 paid_plan_required` means the key's account can't use library voices: ask the user before going on.
5. Render with `--workers 4` (6 workers timed out on Tablet Sketch pages); run long steps (readcheck, render) as separate commands so each stays under the 30-minute limit.
