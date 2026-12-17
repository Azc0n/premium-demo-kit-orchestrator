# Android Emulator

Run `./render.sh` as described in the [root instructions](../../../README.md) for both platforms. For Android alone, use the checkout root and the project virtual environment.

Install JDK 17 and Android SDK Command-line Tools. Set `JAVA_HOME` and `ANDROID_HOME` for custom installations. Use `ANDROID_AVD_HOME` to isolate the disposable `pixel-paywall` device. Accept the Android SDK licenses before setup.

Preparation requests API 36, Build Tools 36.0.0, platform-tools, Emulator, NDK 27.2.12479018, CMake 3.22.1 and the API 36 Google APIs arm64-v8a image. The first build needs network access. With a populated Gradle cache, set `PROMO_GRADLE_OFFLINE=1`. See [bundled dependencies](../../../docs/ANDROID_VENDOR.md).

## Capture a pair

```sh
P=pipeline/localize14
python "$P/rebuild.py" prepare --platform android
python "$P/android/rebuild.py" build
python "$P/android/rebuild.py" start
python "$P/rebuild.py" run --platform android --lang de --scene business_hours --decode
python "$P/android/rebuild.py" stop
```

The default port is 5582. If occupied, pass the same free even `--port` from 5554 through 5598 to start, run and stop.

To replace a take while the emulator is running, use `python "$P/android/rebuild.py" record --lang de --scene business_hours --retake`, then repeat the run step. The old take is archived. For stale profiles or translations, run `python "$P/android/inputcheck.py"` and inspect `.local/locale14/android/inputs.json`. See [review and verification](../README.md).

## Client changes

`patch_client.py` applies the promo changes to the client checkout, including `client_chat.py`, `client_screens.py` and `client_settings.py`. After editing any of them, rebuild the APK with `python "$P/android/rebuild.py" build`. Scroll indicators stay hidden in demo mode. Before each take, `status_icons.py` restarts SystemUI demo mode if the status bar shows a duplicated or missing icon.
