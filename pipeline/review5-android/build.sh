#!/bin/bash
set -eu
cd "$P/tmessages-beta-private"
source Tools/promo-demo/android-env.sh
set --
if [[ -f .gradle/promo-vendor.init.gradle ]]; then set -- -I .gradle/promo-vendor.init.gradle; fi
nice -n 10 ./gradlew "$@" --offline --max-workers 3 -I Tools/promo-demo/arm64-only.init.gradle :TMessagesProj_App:assembleAfatDebug > "$W/build.log" 2>&1
cp -c TMessagesProj_App/build/outputs/apk/afat/debug/app.apk "$W/studio.apk"
