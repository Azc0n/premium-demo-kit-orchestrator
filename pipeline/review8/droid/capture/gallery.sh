#!/bin/bash
set -euo pipefail
port=$1
source "$P/pipeline/tools/env.sh"
avd=$(adb -s "emulator-$port" emu avd name |head -1|tr -d '\r')
[[ "$avd" == "pixel-paywall" ]] || { echo 'Unexpected demo AVD';exit 1; }
dest=/sdcard/Pictures/Wallpapers
adb -s "emulator-$port" shell mkdir -p "$dest"
for file in "$W"/clips/wallpapers/assets/gallery/*.jpg;do
 name=$(basename "$file")
 id=$((10#${name:0:2}))
 stamp=$((1796083920-60*id))
 adb -s "emulator-$port" push "$file" "$dest/$name"
 adb -s "emulator-$port" shell "touch -d @$stamp $dest/$name && am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d file://$dest/$name" > /dev/null
done
sleep 2
adb -s "emulator-$port" shell 'for a in /sdcard/Pictures/Wallpapers/*.jpg;do stat -c "%s %Y %n" "$a";done'
