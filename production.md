# Production settings (การตั้งค่าการผลิตและการตัดต่อ)

สรุปค่าที่ใช้ตัดต่อหนังทุกเรื่องใน repo นี้ รวบรวมจาก `.kiro/steering/film-production.md`, `DIRECTOR.md`, `TECHNIQUE.md`, `core/render/video.mjs`, `core/render/mux.sh` และ `.kiro/film-tools/*.py`
ตรวจล่าสุด: 6 ธ.ค. 2026

## 1. สถานะการติดตั้ง (Kiro Web sandbox)

| รายการ | สถานะ | ที่อยู่ |
|---|---|---|
| Node | v22.23.4 ✓ (ต้องการ 20+) | ระบบ |
| ffmpeg / ffprobe | 7.0.2 static ✓ (ตรวจ MD5 แล้ว) | `/projects/sandbox/.tools/` |
| Python venv | 3.11 ✓ | `lemo-opuscar/.venv` |
| Node packages (playwright-core, three) + Chromium headless | ✓ | `node_modules/`, `~/.cache/ms-playwright/` |
| Package tiers | core ✓ · voice ✓ · music ✓ | `setup.sh deps voice music` |
| Kokoro voice model | ✓ | `core/tts/` |
| Whisper `large-v3-turbo` (สำหรับ `asr_th.py`) | ✓ ดาวน์โหลดแล้ว | `/projects/sandbox/.tools/hf-cache` |

ทดสอบ pipeline ครบแล้ว: render หน้าเว็บทดสอบ 1080×1920 4 วินาที → mux กับเสียง ElevenLabs → ได้ไฟล์ h264 + AAC 48 kHz ที่ −14.6 LUFS, peak −1.5 dB

ตั้ง environment ทุกคำสั่งใน session ใหม่:

```sh
export PATH=/projects/sandbox/.tools:$PATH
export UV_PYTHON_INSTALL_DIR=/projects/sandbox/.tools/uv-python UV_CACHE_DIR=/projects/sandbox/.tools/uv-cache
export HF_HOME=/projects/sandbox/.tools/hf-cache
```

## 2. ผลทดสอบ ElevenLabs API key ใหม่

| การทดสอบ | ผล |
|---|---|
| `GET /v1/voices/W2zHAa9mXG1beuuELFLS` (GarnGluay) | HTTP 200 ✓ |
| `GET /v1/models` | ✓ มี `eleven_v4`, `eleven_v4_turbo`, `eleven_v3`, `eleven_multilingual_v2` ฯลฯ |
| สร้างเสียงจริงด้วย `tts_el.py` (GarnGluay, `eleven_v4`, th) | ✓ ได้ไฟล์ 3.44 วินาที (key เดิมได้ 402 `paid_plan_required`) |
| ตรวจคำพูดด้วย `asr_th.py` | ✓ ผ่าน คะแนน 0.93 (เกณฑ์ 0.85) |
| `GET /v1/user/subscription` | ✗ 401: key นี้ไม่มีสิทธิ์ `user_read` จึงดูโควตาตัวอักษรที่เหลือจาก API ไม่ได้ (ไม่กระทบการสร้างเสียง) |

ประโยคที่ใช้ทดสอบ: "บัตรเครดิตมีวันปลอดดอกเบี้ยสูงสุด 45 วัน"; Whisper ได้ยิน "บัดเครดิตมีวันตลอดดอกเบี้ยสูงสุด 45 วัน" (ตัวเลขถูกต้อง)

## 3. ภาพ (Video)

| ค่า | ตั้งไว้ | ที่มา |
|---|---|---|
| ขนาดเฟรม | **1080×1920 (9:16)** ส่ง `--size 1080x1920` ให้ทุกเครื่องมือ render | steering |
| Frame rate | **24 fps** (ถ้า `STYLE.md` กำหนดค่าอื่น ใช้ค่านั้นทั้ง `--fps` และ `mux.sh`) | DIRECTOR §1 |
| Render workers | **4** (`--workers 4`; 6 ตัว timeout กับ Tablet Sketch) | steering |
| เริ่ม session ใหม่ | `sh .kiro/film-tools/sandbox-setup.sh` (ครั้งเดียว) แล้ว `. .kiro/film-tools/env.sh` ทุกคำสั่ง · คลิปใหม่: `sh .kiro/film-template/new-film.sh <name>` · ซอร์สคลิปเก่า: `.kiro/film-archive/<name>/` | steering |
| การจัดเฟรม | **ค่าเดิม**: ไม่ขยับเนื้อหาจากขอบ คำบรรยายเริ่มที่ x = 56 px · ขอบปลอดภัย Reels (ซ้าย 96 / ขวา 24 px) ที่ใช้ใน `loan-rejected` **ยกเลิกแล้ว** ตั้งแต่ `no-payslip` (7 ธ.ค. 2026) | steering |
| Codec ภาพ | H.264 `libx264`, `-preset slow`, **CRF 19**, `yuv420p`, `+faststart` | mux.sh |
| สี | ค่าเริ่มต้น full range / bt470bg; ตั้ง `LEMO_COLOR=bt709` เพื่อได้ bt709 limited range มาตรฐาน | mux.sh |
| Grain | อาร์กิวเมนต์ที่ 5 ของ `mux.sh` (ค่าเริ่มต้น 2; **0** สำหรับสไตล์ pixel/vector; พื้นสว่างใช้น้อยลง) | mux.sh, TECHNIQUE §6 |
| ภาพที่ใส่ grain มาในตัว | encode ใหม่ด้วย `-tune grain` และ CRF สูงขึ้น | TECHNIQUE §6 |
| WebGL | sandbox ใช้ software rendering (SwiftShader) สไตล์ 3D/CRT จะ render ช้า | ผลทดสอบ |

## 4. เสียงบรรยาย (Narration)

| ค่า | ตั้งไว้ |
|---|---|
| ผู้บรรยาย | ElevenLabs **GarnGluay** `W2zHAa9mXG1beuuELFLS` (หนังก่อนหน้าถึง supp-card ใช้ Matilda `XrExE9yKIg1WjnnlVkGX`) |
| Model | `eleven_v4`, `language_code: th` |
| Voice settings | stability 0.5, similarity_boost 0.75, seed 7 |
| ไฟล์ที่ได้ | ขอ MP3 44.1 kHz 128 kbps → แปลงเป็น WAV 44.1 kHz mono → ตัดความเงียบหัวท้าย (เหลือ 0.05 วินาที) |
| ข้อความ | `sub` = ตัวเลขเป็นตัวเลข (บนจอ), `tts` = สะกดตัวเลขเป็นคำ (อ่านออกเสียง) |
| ตรวจคำพูด | `asr_th.py` faster-whisper `large-v3-turbo`, เกณฑ์ **0.85**; ทุกบรรทัดต้องผ่าน และตัวเลขที่ได้ยินผิดไม่ผ่านเด็ดขาด |
| ถ้าเจอ HTTP 402 | หยุดและถามผู้ใช้ ห้ามเปลี่ยนเสียงเอง |

## 5. ดนตรีและการมิกซ์ (Music & mix)

| ค่า | ตั้งไว้ |
|---|---|
| ดนตรีประกอบ | **แต่งใหม่ทุกเรื่อง**: เปลี่ยนเครื่องดนตรี, tempo, key, อารมณ์ ให้เข้ากับหัวข้อ อยู่ใน Sound palette ของ `STYLE.md` และจดใน `TREATMENT.md` ว่าต่างจากเรื่องก่อนอย่างไร |
| ชั้นเสียง | ambience + foley (ทุก action มีเสียง) + ดนตรี |
| เสียงพูด vs ดนตรี | compress เสียงพูดก่อน แล้วให้เสียงพูดดังกว่าดนตรี **ประมาณ 10 dB (RMS)** |
| Ducking | ดนตรีลดลงใต้เสียงพูดและ foley สำคัญ |
| เสียงปากกา/ดินสอบนกระดาษ | **50% ของระดับเดิม (gain 0.5, −6 dB)** ทั้งเส้น เส้นร่าง ตัวอักษร การลงสี และเสียงแตะของปลายปากกา (ไม่รวมเสียงเลื่อนกระดาษ เสียงเหรียญ) ตั้งเป็นค่าคงที่ `PENCIL_GAIN = 0.5` ใน `mix.py` · ใช้ตั้งแต่ `card-pay-later` (6 ธ.ค. 2026) |
| ย่านเบส | 20–120 Hz ประมาณ −3 dB เทียบส่วนอื่น, ไม่ใช้ pad ต่ำกว่า MIDI 48 |
| Loudness master | two-pass loudnorm **−14 LUFS**, LRA 11, TP −1.2 → limiter −1.6 dBFS (oversample 4×) → ต้องได้ true peak ≤ −1 dB (mux.sh encode เสียงซ้ำเองสูงสุด 3 ครั้ง) |
| Codec เสียง | AAC **256 kbps, 48 kHz** |
| เสียงสั้นกว่าภาพ | เติมความเงียบให้ยาวเท่าภาพ (ไม่ตัดภาพ) |
| ความเงียบ | อย่างน้อย 2 ช่วงก่อนจุดเปลี่ยน; ใช้เสียงเป็น transition (J-cut / L-cut) อย่างน้อย 2 ครั้ง |

## 6. คำบรรยายและจังหวะ (Subtitles & pacing)

| ค่า | ตั้งไว้ |
|---|---|
| ภาษา | ไทย, burn ลงในภาพ + ส่งออก `subtitles_th.srt` (ไม่ตั้งชื่อเหมือนวิดีโอ เพื่อไม่ให้ player แสดงซ้อน 2 ชั้น) |
| สร้าง cue | `cues.py`: เปิด 0.1 วินาทีก่อนเสียงพูด, ค้างอย่างน้อย **1.8 วินาที** และ ≥ ความยาวเสียงพูด + 0.6 วินาที, ปิด 0.04 วินาทีก่อน cue ถัดไป |
| การ์ดชื่อเรื่อง | ค้างอย่างน้อย 4 วินาที |
| ตำแหน่ง | ห้ามบังวัตถุหลัก |
| ฟอนต์ที่ใช้มา (OFL) | Kanit, Sarabun, Mali จาก google/fonts ใส่ไว้ที่ `films/<name>/fonts/` |
| จังหวะ | ภาพล็อกกับ grid ดนตรี (cue map ใน `timeline.js`), สลับเร็วช้า, มีช่วงพักหายใจ 1 ครั้ง |
| กล้อง | ใช้ camera move อย่างน้อย 4 แบบ, มี signature shot 1 ช็อต, transition ทำจากตัวสื่อเอง ไม่ใช้ fade ธรรมดา |

## 7. เนื้อหา

- วาดของจริงที่หัวข้อพูดถึง (บัตร เหรียญ บิล statement ปฏิทิน) ไม่ใช้อุปมา
- ข้อมูลจากธนาคารแห่งประเทศไทย หรือเว็บไซต์ธนาคารไทยโดยตรง จดไว้ใน `FACTS.md`; ตัวอย่างคำนวณติดป้าย "ตัวอย่าง"
- ไม่หยุดรอ storyboard เว้นแต่ขอ

## 8. ไฟล์ส่งมอบ (DIRECTOR §11)

`<name>.mp4` (24 fps, ~−14 LUFS), `poster.jpg`, `subtitles_th.srt` ในโฟลเดอร์ `films/<name>/`
ตรวจก่อนส่ง: loudness ~−14 LUFS, ไม่มีเฟรมดำหรือเฟรม NaN, คำบรรยายตรงเวลาและไม่บัง action สำคัญ

## 9. ลำดับคำสั่งหลัก

```sh
mkdir -p films/<name>/tools && cp .kiro/film-tools/*.py films/<name>/tools/
cd films/<name>
../../.venv/bin/python tools/tts_el.py voice/lines.json out/voice      # เสียงบรรยาย
../../.venv/bin/python tools/asr_th.py voice/lines.json out/voice      # ตรวจทุกบรรทัด
../../.venv/bin/python tools/cues.py                                   # cue + subtitles_th.srt
cd ../.. && node core/render/readcheck.mjs films/<name> --size 1080x1920   # (คำสั่งแยก)
node core/render/video.mjs films/<name> --size 1080x1920 --fps 24 --workers 4   # (คำสั่งแยก)
sh core/render/mux.sh films/<name>/out/video.mp4 films/<name>/out/mix.wav films/<name>/<name>.mp4 24 <grain>
```
