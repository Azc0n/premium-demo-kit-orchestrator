#!/bin/bash
set -euo pipefail
export JOBS="${JOBS:-2}"
R="$(cd "$(dirname "$0")/../../.." && pwd)"
P="$R/pipeline/localize14/android"
D="$R/.local/locale14/android"
mkdir -p "$D"
# One client tree serves every capture worker. Serialize patching and Gradle.
if [[ -z "${PROMO_BUILD_LOCKED:-}" ]]; then
    PROMO_BUILD_LOCKED=1 exec /usr/bin/lockf -k "$D/build.lock" /bin/bash "$0" "$@"
fi
PY="${PROMO_PYTHON:-python3}"
if [ ! -d "$D/client" ]; then "$PY" "$P/rebuild.py" prepare; fi
"$PY" "$P/patch_client.py"
cd "$D/client"
source Tools/promo-demo/android-env.sh
# Gradle tracks native sources and links them in this workspace. There is
# no dependency on .so files or an APK from another checkout.
gradle_flags=()
if [[ "${PROMO_GRADLE_OFFLINE:-0}" == 1 ]]; then gradle_flags+=(--offline); fi
./gradlew ${gradle_flags[@]+"${gradle_flags[@]}"} --max-workers "${JOBS:-2}" --no-daemon -I .gradle/promo-vendor.init.gradle \
  -I Tools/promo-demo/arm64-only.init.gradle :TMessagesProj_App:assembleAfatDebug
cp TMessagesProj_App/build/outputs/apk/afat/debug/app.apk "$D/upgraded.tmp.apk"
mv "$D/upgraded.tmp.apk" "$D/upgraded.apk"
