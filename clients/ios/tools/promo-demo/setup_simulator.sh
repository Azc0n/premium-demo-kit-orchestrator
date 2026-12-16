#!/bin/zsh
# Creates (once) and boots the dedicated demo simulator with a clean status bar and the given locale.
#
#   setup_simulator.sh [device type] [runtime] [locale] [language]
#   setup_simulator.sh "iPhone 18 Pro" com.apple.CoreSimulator.SimRuntime.iOS-27-0 en_US en
#
# Prints the UDID; export it as DEMO_UDID for the other scripts. The status bar override (9:41, full
# battery and signal) is the blog look; it survives reboots of the simulator, not a recreate.
set -e
TYPE="${1:-iPhone 18 Pro}"; RUNTIME="${2:-com.apple.CoreSimulator.SimRuntime.iOS-27-0}"
LOCALE="${3:-en_US}"; LANGUAGE="${4:-en}"
NAME="Telegram Demo ${TYPE#iPhone }"
U=$(xcrun simctl list devices | /usr/bin/grep "$NAME (" | sed -E 's/.*\(([0-9A-F-]+)\).*/\1/' | head -1)
if [ -z "$U" ]; then
  U=$(xcrun simctl create "$NAME" "$TYPE" "$RUNTIME")
fi
xcrun simctl boot "$U" 2>/dev/null || true
xcrun simctl bootstatus "$U" -b > /dev/null
xcrun simctl spawn "$U" defaults write .GlobalPreferences AppleLocale -string "$LOCALE"
xcrun simctl spawn "$U" defaults write .GlobalPreferences AppleLanguages -array "$LANGUAGE"
xcrun simctl spawn "$U" defaults write .GlobalPreferences AppleICUForce12HourTime -bool true
xcrun simctl shutdown "$U"; xcrun simctl boot "$U"; xcrun simctl bootstatus "$U" -b > /dev/null
xcrun simctl status_bar "$U" override --time "9:41" --batteryState discharging --batteryLevel 100 --cellularMode active --cellularBars 4 --wifiBars 3 --operatorName ""
xcrun simctl ui "$U" appearance light
echo "$U"
