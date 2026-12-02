#!/usr/bin/env bash
# تثبيت أدوات الاستوديو ببداية كل جلسة (الحاوية تنمسح، فلازم تنعاد).
# faster-whisper: تفريغ الصوت للنص | edge-tts: صوت عراقي يقرا السكربت
# trafilatura: سحب نص المقالات | internetarchive: البحث بأرشيف الإنترنت
# yt-dlp: نصوص وتعليقات يوتيوب (يحتاجه yt-transcript.py)
pip install -q faster-whisper edge-tts trafilatura internetarchive yt-dlp >/dev/null 2>&1 || true
# داخل حاوية Claude بس: edge-tts يحتاج شهادة البروكسي داخل certifi
if [ -f /root/.ccr/ca-bundle.crt ]; then
  CERT=$(python3 -c 'import certifi;print(certifi.where())' 2>/dev/null)
  if [ -n "$CERT" ] && ! grep -q "ccr-proxy-ca" "$CERT" 2>/dev/null; then
    { echo "# ccr-proxy-ca"; cat /root/.ccr/ca-bundle.crt; } >> "$CERT"
  fi
fi
# ريموشن (أداة الإنتاج الأساسية): كل فيديو وموشن وصورة وصوت ينصنع بيها، فتنجهز بكل جلسة
"$(dirname "$0")"/motion-kit.sh overlay >/dev/null 2>&1 || true
# إضافات ريموشن المجانية: انتقالات، رسوم Lottie، ثلاثي الأبعاد، خرائط العالم، ترجمة تلقائية بالذكاء، أشكال وخطوط تترسم، موجات صوت
if [ -d "$(dirname "$0")/../motion/_overlay/node_modules" ] && [ ! -d "$(dirname "$0")/../motion/_overlay/node_modules/@remotion/three" ]; then
  (cd "$(dirname "$0")/../motion/_overlay" && V=$(node -p "require('remotion/package.json').version") && \
   npm install --no-audit --no-fund --loglevel=error \
     @remotion/transitions@$V @remotion/lottie@$V @remotion/three@$V @remotion/noise@$V @remotion/motion-blur@$V \
     @remotion/shapes@$V @remotion/paths@$V @remotion/media-utils@$V @remotion/captions@$V @remotion/install-whisper-cpp@$V \
     @remotion/google-fonts@$V @remotion/layout-utils@$V three @react-three/fiber@8 lottie-web d3-geo topojson-client world-atlas) >/dev/null 2>&1 || true
fi
# مساعدين الإنتاج للفيديو المصوّر (scripts/polish.sh): قص السكتات، كشف اللقطات، تحليل الصوت والإيقاع، شيل الخلفية، تتبّع الوجه
pip install -q auto-editor scenedetect opencv-python-headless librosa pyloudnorm "rembg[cpu]" mediapipe >/dev/null 2>&1 || true
# نموذج تنظيف الصوت بالذكاء (RNNoise)
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
[ -f "$ROOT_DIR/tools-cache/sh.rnnn" ] || { mkdir -p "$ROOT_DIR/tools-cache" && curl -sSfL -o "$ROOT_DIR/tools-cache/sh.rnnn" https://raw.githubusercontent.com/GregorR/rnnoise-models/master/somnolent-hogwash-2018-09-01/sh.rnnn; } >/dev/null 2>&1 || true
