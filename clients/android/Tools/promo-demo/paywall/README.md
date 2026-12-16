# Paywall clips on Android: the generic script autopilot

One command per take, from the platform-neutral `script.json` of a clip folder (`pipeline/clips/<feature>/`, schema in
`pipeline/docs/script-schema.md`):

```bash
export ANDROID_SERIAL=emulator-5560        # the clip AVD, before android-env.sh
source Tools/promo-demo/android-env.sh
emulator -avd pixel-paywall -no-window -no-boot-anim -no-snapshot -no-audio -gpu host -port 5560 &   # if not running
python3 Tools/promo-demo/paywall/record_android.py "../../pipeline/clips/<feature>" [--profile profile.android.json] [--lang en]
```

The app side is `org.telegram.messenger.promodemo.PromoDemoScript` (+ `PromoDemoTargets`, `PromoDemoWindows`,
`PromoDemoRollIn`, `PromoDemoEffects`); `docs/promo-demos-android.md`, section "Generic script autopilot", has the
stages, the time base, the press-timing convention, every target family, the actions, the warm-up reset and what the
engine test found. The venv: `python3 -m venv .scratch/venv && .scratch/venv/bin/pip install numpy pillow`.

Debug a target without a take (the app running in demo mode with the clip's profile):

```bash
adb shell am broadcast -a org.telegram.messenger.PROMO_DEMO -e cmd point -e name "chatList.row:Emma Torreaux"
adb shell am broadcast -a org.telegram.messenger.PROMO_DEMO -e cmd script -e stage prepare   # start state + warm-up + reset
adb shell am broadcast -a org.telegram.messenger.PROMO_DEMO -e cmd script -e stage go        # flash, beats, taps.json (unrecorded here)
adb logcat -s PromoDemo | grep script
```

Outputs: `<clip dir>/out/<feature>.android.<lang>.{raw.webm,cut.mov,log,taps.json,sheet.png,take.json,mp4}`.
