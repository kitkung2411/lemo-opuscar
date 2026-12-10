#!/bin/sh
# One command: «สินเชื่อเงินสด vs บัตรกดเงินสด ต่างกันยังไง?» (Tablet Sketch Explainer, 9:16, 82 s).
#   sh films/loan-vs-cashcard/build.sh
# Needs: ffmpeg 7+ on PATH, the library's .venv (setup.sh deps voice music), ELEVENLABS_API_KEY for the voice
# (only if out/voice/ is missing), sample libraries freepats, karoryfer, vcsl (sampler.py fetches them if missing).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
LIB=${LIB:-$(cd "$HERE/../.." && pwd)}
export LIB
[ -f "$LIB/core/render/video.mjs" ] || { echo "set LIB to the library folder"; exit 1; }
PY="$LIB/.venv/bin/python"; NAME=loan-vs-cashcard; SIZE=1080x1920; WORKERS=${WORKERS:-4}
cd "$LIB"
"$PY" core/audio/sampler.py --need "$HERE/mix.py"

# fonts (OFL), not in git
G=https://github.com/google/fonts/raw/main/ofl
[ -f "$HERE/fonts/Sriracha-Regular.ttf" ] || curl -sfL -o "$HERE/fonts/Sriracha-Regular.ttf" "$G/sriracha/Sriracha-Regular.ttf"
[ -f "$HERE/fonts/Mali-SemiBold.ttf" ] || curl -sfL -o "$HERE/fonts/Mali-SemiBold.ttf" "$G/mali/Mali-SemiBold.ttf"

# voice: ElevenLabs GarnGluay (eleven_v4, th); every line must pass the Thai speech check
(cd "$HERE" && "$PY" tools/tts_el.py voice/lines.json out/voice)
(cd "$HERE" && "$PY" tools/asr_th.py voice/lines.json out/voice)
(cd "$HERE" && "$PY" tools/cues.py)              # voice/cues.json + subtitles_th.srt

node core/render/events.mjs "$HERE" --size $SIZE
node core/render/video.mjs "$HERE" --size $SIZE --fps 24 --workers "$WORKERS" --out "$HERE/out/video.mp4"
"$PY" "$HERE/mix.py"
sh core/render/mux.sh "$HERE/out/video.mp4" "$HERE/out/mix.wav" "$HERE/$NAME.mp4" 24 1
node core/render/readcheck.mjs "$HERE" --size $SIZE > "$HERE/out/readcheck.txt" && echo "readcheck ok" || echo "readcheck: see out/readcheck.txt"

# poster: the finished page, no stylus or subtitle
node core/render/still.mjs "$HERE" 81.5 --size $SIZE --q clean=1 --out "$HERE/out/poster" > /dev/null
ffmpeg -v error -y -i "$HERE/out/poster/t_81.5.jpg" -q:v 3 "$HERE/poster.jpg"
echo "done: $HERE/$NAME.mp4"
