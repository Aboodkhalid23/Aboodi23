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

# كاشف اللهجة (اختياري، تقريباً 3 دقايق و600 ميغا): scripts/setup-tools.sh --dialect
if [ "${1:-}" = "--dialect" ]; then
  pip install -q torch --index-url https://download.pytorch.org/whl/cpu >/dev/null 2>&1 && pip install -q camel-tools >/dev/null 2>&1
  mkdir -p ~/camel_data && CAMELTOOLS_DATA=~/camel_data camel_data -i dialectid-model26 >/dev/null 2>&1 || true
fi
