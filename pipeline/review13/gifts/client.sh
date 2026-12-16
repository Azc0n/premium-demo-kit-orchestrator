#!/bin/zsh
# Build only the snapshot under the working directory. The checkout stays untouched.
set -eu
R="${0:A:h:h:h:h}"
X="$R/.local/create13/gifts"
cd "$X"
if [[ ! -d android ]]; then cp -cR "$R/clients/android" .; fi
cd android
"$R/.venv/bin/python" "$R/.local/current-android/android-vendor.zip"
J=TMessagesProj/src/main/java/org/telegram/ui/Stars/StarGiftSheet.java
sed -i '' 's/symbolRoller.stepPreview(realTime, planned \* \.92f, 18)/symbolRoller.stepPreview(realTime, planned * .92f, 5)/' "$J"
source Tools/promo-demo/android-env.sh
./gradlew --max-workers 3 --no-daemon -I .gradle/promo-vendor.init.gradle -I Tools/promo-demo/arm64-only.init.gradle :TMessagesProj_App:assembleAfatDebug
