# Telegram Premium demos

Generate 32 offline demos in 20 languages for iOS Simulator and Android Emulator. The full run produces 1,280 H.264 clips at 780 × 1170 and 60 fps, with 784,680 frames in total. The source tree includes the client code, [capture plan](pipeline/localize14/bootstrap/scenes.json), language packs, scene inputs, device bezels and the [Android build dependencies](docs/ANDROID_VENDOR.md). Reference films, completed exports and signing credentials are excluded.

[Инструкция на русском](pipeline/localize14/README.md) · [iOS](pipeline/localize14/ios/README.md) · [Android](pipeline/localize14/android/README.md)

The wallpaper demo has a 17.5-second timeline on both platforms. The two theme previews, gallery and photo selection are spaced one second apart. Rebuild the iOS client after updating this version, since the offline history now uses the demo clock for the wallpaper confirmation. The final checks cover the order of the messages, the keyboard handoff, the gift sheet, channel captions and the Android date label across all languages.

## Prepare

Use a short checkout path without spaces on Apple Silicon, Python 3.9, Xcode with the iOS Simulator SDK and Metal compiler, FFmpeg with libx264 and ffprobe. For Android install JDK 17, SDK 36, Build Tools 36.0.0, NDK 27.2.12479018, CMake 3.22.1, the emulator and its Android 36 Google APIs arm64-v8a image. See the platform guides for SDK environment variables. Plan for hundreds of GB for a full run. For the supplied iOS device defaults, install the iOS 27.2 simulator runtime with the iPhone 18 Pro device type. The Android setup uses the newest available Pixel Pro preset from generations 10, 9 and 8, with fixed display geometry. First-time tool installation and native builds need network access for public dependencies. The offline check expects the tools and Python packages to be installed.

Run these commands from the checkout root.

```sh
python3 -m venv .venv
source .venv/bin/activate
P=pipeline/localize14
python -m pip install -r "$P/requirements.txt"
python "$P/rebuild.py" plan | tail -1
python tools/prepare.py --hashes --check
python "$P/rebuild.py" prepare --offline
```

## Capture and verify

Use a disposable simulator and AVD. The example starts with English and German, then runs the full matrix. Previously confirmed steps can be reused. With one platform available, pass `--platform ios` or `--platform android` to prepare and run, and skip the other client commands. Only a full set can pass final verification.

```sh
python "$P/rebuild.py" prepare
python "$P/ios/build_simulator.py"
python "$P/ios/rebuild.py" device --device 1 --ipa clients/ios/bazel-bin/Telegram/Telegram.ipa
python "$P/ios/rebuild.py" references --device 1
python "$P/android/rebuild.py" build
python "$P/android/rebuild.py" start --port 5582
python "$P/rebuild.py" run --scene no_ads --lang de --device 1 --port 5582 --decode
python "$P/rebuild.py" run --device 1 --port 5582 --decode
python "$P/android/rebuild.py" stop --port 5582
```

Review `.local/output/Review-16/index.html` beside the English take. If checks flag a pair, compare both captures at the specified frames. Use [the review guide](pipeline/localize14/README.md) to record an inspected difference or repeat a capture. Verify the full set with `python "$P/rebuild.py" check --decode`. Timing depends on the local simulator and encoder. A new capture can have a different file hash. Each verification file is tied to the files from its own run.

## Refreshing an existing checkout

For the iOS channel demo, keep the iPhone simulator running during the finish step. It needs an iOS 26 or newer SDK and runtime. The helper uses UIKit to render both controls over each distinct registered chat background. Search is inset 28 points. The render uses the simulator slot selected with `--device`. Dedicate a device to each parallel capture. For a standalone test after recording the English master and preparing the strings, run the following from the checkout root.

```sh
PREMIUM_DEVICE=1 python "$P/art/run.py" iOS en no_ads --test
```

The worker builds and installs an ad hoc simulator app, then stops it and removes transient frames. To remove the helper app too, run `xcrun simctl uninstall "$(cat .local/locale14/ios/dev/1)" org.premiumdemo.ChannelGlass` after all jobs finish.

For an older Android checkout with cached takes, prepare and rebuild the client before recording again. The effects scene needs a fresh conversation profile so all messages use the same date. After the prepare, build and start steps above, refresh each previously recorded locale. The example uses French.

```sh
python "$P/android/rebuild.py" record --port 5582 --lang fr --scene effects --retake
python "$P/rebuild.py" finish --platform android --lang fr --scene effects
python "$P/rebuild.py" export --platform android --lang fr --scene effects
```

## Delivery

```sh
base="${PREMIUM_PROJECT:-.local/output}"
python "$P/group_delivery.py" "$base/Review-16" "$base/Final-16"
python "$P/group_delivery.py" "$base/Review-16" "$base/Final-16" --verify
```

The five groups contain 256 MP4 files each. Example path is `ar-be-nl-en/english/iOS/ai_compose.mp4`. The catalog treats `pt-br` as one language code. Keep the original playlist and verification file with the review.

The included clients and dependencies retain their upstream notices. Check the distribution terms for code, bundled libraries, fonts and demo artwork before redistributing them.
