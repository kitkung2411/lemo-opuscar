#!/bin/sh
# One-time setup of a fresh Kiro Web sandbox for making films (run in the foreground, takes several minutes):
#   sh .kiro/film-tools/sandbox-setup.sh
# Installs a static ffmpeg 7 into /projects/sandbox/.tools (system dirs are read-only), the library's packages
# (core, voice, music), the sample libraries the films use, and the Whisper model for the Thai speech check.
# Afterwards, in every command:  . .kiro/film-tools/env.sh
set -e
ROOT=$(cd "$(dirname "$0")/../.." && pwd); TOOLS=/projects/sandbox/.tools
mkdir -p "$TOOLS"
if [ ! -x "$TOOLS/ffmpeg" ]; then
  cd "$TOOLS"
  curl -fsSL -o ff.tar.xz https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz
  curl -fsSL -o ff.tar.xz.md5 https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz.md5
  echo "$(cut -d' ' -f1 ff.tar.xz.md5)  ff.tar.xz" | md5sum -c
  tar xf ff.tar.xz && cp ffmpeg-*-static/ffmpeg ffmpeg-*-static/ffprobe . && rm -rf ff.tar.xz* ffmpeg-*-static
fi
. "$ROOT/.kiro/film-tools/env.sh"
cd "$ROOT"
sh .kiro/skills/lemo-opuscar/scripts/setup.sh deps voice music
for l in freepats karoryfer vcsl vsco2ce; do sh tools/fetch.sh instruments $l; done
.venv/bin/python -c "from faster_whisper import WhisperModel; WhisperModel('large-v3-turbo', device='cpu', compute_type='int8')"
[ -n "$ELEVENLABS_API_KEY" ] && echo "ELEVENLABS_API_KEY is set" || echo "! ELEVENLABS_API_KEY is not set: add it to the sandbox environment before making voices"
ffmpeg -version | head -1
echo "sandbox ready"
