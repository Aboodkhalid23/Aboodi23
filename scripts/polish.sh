#!/usr/bin/env bash
# مساعدين الإنتاج: يشتغلون على الفيديو الي صوّره صاحب القناة (كلها مجانية وبدون حسابات).
# النتيجة تروح لريموشن أو لبرنامج المونتاج.
#
#   scripts/polish.sh audio   <دخل> <خرج>        تنظيف الصوت: يشيل الوشة والضجة، يخفف السين الحادة، ويضبط العلو لمستوى يوتيوب
#   scripts/polish.sh color   <دخل> <1-7> <خرج>  تلوين بفلتر من فلاتر القناة السبعة (studio/camera/luts)
#   scripts/polish.sh stable  <دخل> <خرج>        تثبيت اللقطة إذا الكاميرا ترجف
#   scripts/polish.sh cut     <دخل> <خرج>        يقص السكتات والوقفات الطويلة تلقائياً
#   scripts/polish.sh scenes  <دخل>              يطبع جدول أوقات كل لقطة (وين يتغير المشهد)
#   scripts/polish.sh loud    <دخل>              يقيس علو الصوت (يوتيوب يحب حوالي -14)
#   scripts/polish.sh all     <دخل> <1-7> <خرج>  الصوت + التلوين بخطوة وحدة
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODEL="$ROOT/tools-cache/sh.rnnn"
LUTS="$ROOT/studio/camera/luts"

need_model() {
  [[ -f "$MODEL" ]] && return 0
  mkdir -p "$(dirname "$MODEL")"
  curl -sSfL -o "$MODEL" https://raw.githubusercontent.com/GregorR/rnnoise-models/master/somnolent-hogwash-2018-09-01/sh.rnnn
}

# سلسلة الصوت: قص الهمهمة الواطية ← تنظيف بالذكاء (RNNoise) ← تخفيف السين ← ضغط خفيف ← علو يوتيوب
audio_chain() {
  need_model
  echo "highpass=f=80,arnndn=m='$MODEL':mix=0.85,deesser=i=0.4,acompressor=threshold=-20dB:ratio=3:attack=10:release=150:makeup=2,loudnorm=I=-14:TP=-1.5:LRA=9"
}

lut() {
  local f="$LUTS/$1.cube"
  [[ -f "$f" ]] || { echo "✗ ما اكو فلتر رقم $1 (من 1 لـ7)" >&2; exit 1; }
  echo "lut3d=file='$f'"
}

case "${1:-}" in
  audio)
    ffmpeg -hide_banner -loglevel error -y -i "$2" -c:v copy -af "$(audio_chain)" -c:a aac -b:a 256k "$3"
    echo "✓ الصوت نظيف: $3" ;;
  color)
    ffmpeg -hide_banner -loglevel error -y -i "$2" -vf "$(lut "$3")" -c:v libx264 -crf 16 -preset slow -pix_fmt yuv420p -c:a copy "$4"
    echo "✓ تلوّن بالفلتر $3: $4" ;;
  stable)
    tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
    ffmpeg -hide_banner -loglevel error -y -i "$2" -vf "vidstabdetect=shakiness=6:accuracy=15:result=$tmp/t.trf" -f null -
    ffmpeg -hide_banner -loglevel error -y -i "$2" -vf "vidstabtransform=input=$tmp/t.trf:smoothing=20:zoom=2,unsharp=5:5:0.6" \
      -c:v libx264 -crf 16 -preset slow -pix_fmt yuv420p -c:a copy "$3"
    echo "✓ اللقطة ثابتة: $3" ;;
  cut)
    auto-editor "$2" --margin 0.25s --no-open -o "$3" >/dev/null
    echo "✓ انقصت السكتات: $3" ;;
  scenes)
    scenedetect -i "$2" detect-adaptive list-scenes -n 2>/dev/null | grep -E '^ *\| ' ;;
  loud)
    ffmpeg -hide_banner -i "$2" -af ebur128=framelog=quiet -f null - 2>&1 | grep -E "^\s+I:" | head -1 ;;
  all)
    ffmpeg -hide_banner -loglevel error -y -i "$2" -vf "$(lut "$3")" -af "$(audio_chain)" \
      -c:v libx264 -crf 16 -preset slow -pix_fmt yuv420p -c:a aac -b:a 256k "$4"
    echo "✓ الصوت نظيف والصورة متلوّنة: $4" ;;
  *)
    sed -n 2,11p "$0"; exit 1 ;;
esac
