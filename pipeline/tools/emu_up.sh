#!/bin/bash
# Starts the pixel-paywall AVD only (port 5560) if it is not running, waits for boot.
export ANDROID_SERIAL=emulator-5560
cd "@PROJECT@/tmessages-beta-private"
source Tools/promo-demo/android-env.sh
if ! adb devices | grep -q "emulator-5560.*device"; then
  # a previous instance still shutting down would take the new one with it (lesson 2026-11-09): wait for it to go
  for i in $(seq 1 30); do pgrep -f "avd pixel-paywall" >/dev/null || break; sleep 1; done
  nohup emulator -avd pixel-paywall -no-window -no-boot-anim -no-snapshot -no-audio -gpu host -port 5560 > "$1/emu.log" 2>&1 &
fi
# Stage 2 (DECISIONS.md item 9): no camera cutout and no rounded screen corners in the frame. The Pixel 10 Pro
# emulation overlay makes SystemUI paint both; debug.disable_screen_decorations turns ScreenDecorations off while the
# 52 dp status-bar inset stays (the scripts' geometry does not move). The property does not survive a boot.
no_decorations() {
  if [ "$(adb -s emulator-5560 shell getprop debug.disable_screen_decorations | tr -d '\r')" != "true" ]; then
    adb -s emulator-5560 shell setprop debug.disable_screen_decorations true
    adb -s emulator-5560 shell pkill -f com.android.systemui
    sleep 12
    echo "screen decorations off (SystemUI restarted)"
  fi
}
for i in $(seq 1 90); do
  [ "$(timeout 5 adb -s emulator-5560 shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = "1" ] && { echo booted after $((i*2))s; adb -s emulator-5560 root >/dev/null; adb -s emulator-5560 wait-for-device; no_decorations; exit 0; }
  sleep 2
done
echo boot timeout; exit 1
