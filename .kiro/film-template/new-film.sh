#!/bin/sh
# Start a new Tablet Sketch film from the template.
#   sh .kiro/film-template/new-film.sh <name> [poster-second]
# Creates films/<name>/ with the engine (index.html), mix.py, build.sh, the Thai voice tools, the OFL fonts and an
# example voice/lines.json. Run from the library root. Then: write voice/lines.json, generate + check the voice,
# write voice/vo.json, run tools/cues.py, edit the page section of index.html, write the score in mix.py.
set -e
NAME="$1"; POSTER_T="${2:-0}"
[ -n "$NAME" ] || { echo "usage: sh .kiro/film-template/new-film.sh <name> [poster-second]"; exit 2; }
case "$NAME" in *[!a-z0-9-]*) echo "name: lowercase letters, digits and hyphens only"; exit 2;; esac
ROOT=$(cd "$(dirname "$0")/../.." && pwd); T="$ROOT/.kiro/film-template"; P="$ROOT/films/$NAME"
[ -e "$P" ] && { echo "films/$NAME already exists"; exit 1; }
mkdir -p "$P/tools" "$P/voice" "$P/fonts"
cp "$T/index.html" "$T/mix.py" "$P/"
sed "s/__NAME__/$NAME/; s/__POSTER_T__/$POSTER_T/g; s#films/<name>/build.sh#films/$NAME/build.sh#" "$T/build.sh" > "$P/build.sh"
cp "$ROOT"/.kiro/film-tools/*.py "$P/tools/"
cp "$T/voice/cues.json" "$P/voice/cues.json"
cat > "$P/voice/lines.json" <<'EOF'
[
 {"id":"L01","sub":"ตัวเลขบนจอเป็นตัวเลข 10,000 บาท","tts":"ตัวเลขในเสียงสะกดเป็นคำ หนึ่งหมื่นบาท"}
]
EOF
G=https://github.com/google/fonts/raw/main/ofl
curl -sfL -o "$P/fonts/Sriracha-Regular.ttf" "$G/sriracha/Sriracha-Regular.ttf"
curl -sfL -o "$P/fonts/OFL-sriracha.txt" "$G/sriracha/OFL.txt"
curl -sfL -o "$P/fonts/Mali-SemiBold.ttf" "$G/mali/Mali-SemiBold.ttf"
curl -sfL -o "$P/fonts/OFL-mali.txt" "$G/mali/OFL.txt"
echo "created films/$NAME (edit voice/lines.json first)"
