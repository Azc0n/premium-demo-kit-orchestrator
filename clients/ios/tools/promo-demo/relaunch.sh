#!/bin/zsh
# (Re)install the freshly built simulator app and launch it in the offline demo mode.
#
#   relaunch.sh [install] [--profile demo.json] [--strings ru.strings] [--language ru] [--qr-assets dir]
#
# `install` replaces the app bundle with bazel-bin/Telegram/Telegram.ipa (the CLAUDE.md recipe) and
# pre-grants the photo permission so the attachment menu shows no system prompt. Everything after
# the flags is forwarded to the app as launch arguments (see docs/promo-demos.md).
set -e
U="${DEMO_UDID:-booted}"
B=ph.telegra.Telegraph
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
ARGS=(--wallet-demo)
INSTALL=0
while [ $# -gt 0 ]; do
  case "$1" in
    install) INSTALL=1 ;;
    --profile) ARGS+=(--demo-profile "$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"); shift ;;
    --strings) ARGS+=(--demo-strings "$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"); shift ;;
    --language) ARGS+=(--demo-language "$2"); shift ;;
    --qr-assets) ARGS+=(--demo-qr-assets "${2:A}"); shift ;;
    *) ARGS+=("$1") ;;
  esac
  shift
done
xcrun simctl terminate "$U" "$B" 2>/dev/null || true
if [ "$INSTALL" = 1 ]; then
  xcrun simctl uninstall "$U" "$B" 2>/dev/null || true
  STAGE=$(mktemp -d)
  unzip -q -o "$REPO/bazel-bin/Telegram/Telegram.ipa" -d "$STAGE"
  [ -x "$STAGE/Payload/Telegram.app/Telegram" ] || { echo "no fresh bundle in bazel-bin/Telegram/Telegram.ipa"; exit 1; }
  xcrun simctl install "$U" "$STAGE/Payload/Telegram.app"
  xcrun simctl privacy "$U" grant photos "$B"
  xcrun simctl privacy "$U" grant contacts "$B" 2>/dev/null || true
fi
xcrun simctl launch "$U" "$B" "${ARGS[@]}"
sleep "${DEMO_LAUNCH_WAIT:-7}"
echo "launched with: ${ARGS[*]}"
