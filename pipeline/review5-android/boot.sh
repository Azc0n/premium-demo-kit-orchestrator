#!/bin/bash
source "$P/pipeline/tools/env.sh"
for n in "$@"; do 
 emulator -avd pixel-paywall -read-only -no-window -no-boot-anim -no-snapshot -no-audio -gpu host -port "$n" > "$W/emu-$n.log" 2>&1 &
 sleep 1
done
for n in "$@"; do
  (
  export ANDROID_SERIAL="emulator-$n"
  timeout 75 adb wait-for-device || exit 1
  for t in $(seq 1 60); do 
    if [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = "1" ]; then break; fi
    sleep 1
  done
  adb root; adb wait-for-device; adb shell setprop debug.disable_screen_decorations true; adb shell pkill -f com.android.systemui 
  adb shell wm size; adb shell pm path org.telegram.messenger.beta; adb shell df -h /data; echo "$n ready"
  ) &
done
wait
