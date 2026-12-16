#!/usr/bin/env bash
# The todo clip's attach-sheet gallery on the Android emulator (stand-ins from the App Store seed): pushed into
# DCIM/Camera with fixed modification times (newest first = the order below) and indexed by the media scanner.
# Run once per emulator (it persists); record_android.py does not push it.
set -euo pipefail
cd "$(dirname "$0")/gallery"
SERIAL="${ANDROID_SERIAL:-emulator-5560}"
A=(adb -s "$SERIAL")
"${A[@]}" shell mkdir -p /sdcard/DCIM/Camera
m=59
for f in roxanne-9.jpg roxanne-video-2.mp4 roxanne-3.jpg roxanne-5.jpg roxanne-1.jpg roxanne-video-1.mp4 roxanne-7.jpg roxanne-8.jpg roxanne-2.jpg roxanne-6.jpg cat-1.jpg cat-2.jpg; do
  "${A[@]}" push "$f" "/sdcard/DCIM/Camera/$f" >/dev/null 2>&1
  "${A[@]}" shell touch -t "20261103$(printf %02d 19)$(printf %02d $m)" "/sdcard/DCIM/Camera/$f"
  "${A[@]}" shell am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d "file:///sdcard/DCIM/Camera/$f" >/dev/null
  m=$((m - 1))
done
echo "gallery pushed: $("${A[@]}" shell ls /sdcard/DCIM/Camera | wc -l) files"
