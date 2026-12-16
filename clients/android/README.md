# Android demo client

Run [`./render.sh`](../../README.md) from the repository root for current captures. Use a dedicated emulator. Capture changes network access, permissions, the clock and animation settings.

This snapshot uses [dkaraush/tmessages](https://github.com/dkaraush/tmessages/commit/ee5e9a7659a42aaea77ddd6d233b708adaab2781), version 13.4.7, build 7432. The [demo files](demo-files.txt) and [integration changes](demo-hooks.tsv) adapt the 13.2 demo to the updated profile, editor and chat UI. See the [upstream README](README-upstream.md) and [license](LICENSE).

## Manual arm64 build

The [bundled dependencies](../../docs/ANDROID_VENDOR.md) support the standard build. For a full source import, set `ANDROID_SOURCE` to the matching checkout with [pinned submodules](dependencies.lock.json). From `clients/android`, run `python3 bootstrap.py --verify-source "$ANDROID_SOURCE"` to check it, then `python3 bootstrap.py --from-dir "$ANDROID_SOURCE"` and `python3 bootstrap.py --check`.

Use JDK 17, Android SDK 36, NDK 27.2.12479018, CMake 3.22.1 and Gradle 9.9.2. Set `JAVA_HOME`, `ANDROID_HOME` and `ANDROID_AVD_HOME` for custom installations. Run in Bash from the prepared client directory.

```bash
source Tools/promo-demo/android-env.sh
extra=()
if [ -f .gradle/promo-vendor.init.gradle ]; then
    extra=(-I .gradle/promo-vendor.init.gradle)
fi
./gradlew --max-workers 3 "${extra[@]}" -I Tools/promo-demo/arm64-only.init.gradle :TMessagesProj_App:assembleAfatDebug
```

Debug builds use local Android signing. The snapshot omits production credentials and Google and Huawei service configurations. See [client automation](docs/promo-demos-android.md) and [legacy Review 5](../../pipeline/review5-android/README.md).
