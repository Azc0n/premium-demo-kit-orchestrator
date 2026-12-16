# Promo demo mode on Android (offline, scripted, recorded from the real app)

Current client version 13.4.7 (7432) on `beta/private`, commit `ee5e9a7659a42aaea77ddd6d233b708adaab2781`.
Use [the Android README](../README.md) for dependencies and build commands. Later sections record the history of earlier captures.

The current Profile screen keeps its original ActionBar for layout. Demo navigation taps the visible
glass back button on standalone profiles and never treats the account tab’s QR action as Back.
To populate the account’s Posts grid, provide `me.posts` as an array of photos with `path`, `width`
and `height`, newest first. The app serves those local assets through its pinned stories request.
The `statusPreviewStatusBar` option also keeps the clock and system indicators dark when the
status picker takes focus over a light profile.

The animated userpics take uses a single live decoder through the dialog row, the chat header and the
first profile photo. Row and header labels slide with the circle and the title fades before the profile
takes over. The moving circle then stops drawing and the first photo uses the original decoder.

For the animated emoji take, enable warmup. The keyboard preloads the four packs seen in the recording in the keyboard
cache and one thumbnail per installed pack in the tab cache. Since local packs lack the server's small
images, the keyboard renders the first TGS frame into each tab's native bounds. The smiley rotates
at the centre of the composer button, reaching 49 dp.

## Color, glass and timestamps

A demo profile may contain a `demoLook` object. Set `control`, `link`, `quote`, `bubble`, `incomingTime`
and `outgoingTime` to hex colors for UI roles. The main theme and wallpaper remain untouched.
An explicit `bubble` value gives outgoing messages a solid fill, including in Night themes.
Omit it to keep the theme's gradient stops and animation.
`messageTime` fixes the label of ordinary messages across long captures. The Android status clock
comes from the profile’s separate `clock` section. Use `hideStickerTime` to suppress the extra
timestamp on standalone stickers and enlarged emoji.

The demo’s Liquid Glass pass blurs the underlying content before drawing foreground text. The
radius defaults to 18 dp and `glassBlurDp` accepts values from 7 to 36 dp. The standard Android
client keeps 6 dp for the scrolling chat and emoji keyboard and 7 dp for general surfaces.
The separate frosted passes remain at 40 dp and 36 dp respectively.
AI Editor uses the reference blue controls and 9:41 PM palette by default. Other features inherit
the client’s colors and message times unless their profile supplies overrides.

## Switching it on

The app process reads the system property `debug.tg.promo_demo` in `ApplicationLoader.onCreate`
(`org.telegram.messenger.promodemo.PromoDemo.installIfRequested`). Its value is a profile name
(`stories` → `<app files>/promo-demo/stories/profile.json`) or an absolute path. Launch extras refine it:

```bash
adb shell setprop debug.tg.promo_demo stories
adb shell setprop debug.tg.promo_demo_network slow        # or fast
adb shell am start -n org.telegram.messenger.beta/org.telegram.ui.LaunchActivity \
    --es demo stories --es demoNetwork slow --es demoScenario before
```

Why a system property and not only the intent extra: `SharedConfig`'s static initializer (and so the
first SharedPreferences reads) runs from `ApplicationLoader.onCreate` via `ProxyRotationController.init()`,
long before `LaunchActivity` receives the intent. The isolated context has to be in place before that.
Without the property the extra only logs an error. Everything is a no-op unless the property is set.

The profile folder is staged by `Tools/promo-demo/stories/device-setup.sh`: `adb push` into
`/data/local/tmp`, then `run-as <pkg> cp` into the app's private files dir. Files pushed into
`/sdcard/Android/data/<pkg>/files` are **not** readable by the app on API 30+ (FUSE ownership), which
cost one round of "profile not found".

## Isolation (`PromoDemoContext`)

`ApplicationLoader.applicationContext` becomes a `ContextWrapper` that prefixes every SharedPreferences
name with `promodemo_` and moves files/cache/external/database dirs into `promo-demo-data/`
sub-directories; it wipes all of that on every demo launch so each take starts identical. Almost all of
the app goes through that static (the few `activity.getSharedPreferences` call sites are in screens the
demo never shows). One cast `(ApplicationLoader) applicationContext` in `postInitApplication` was changed
to use `applicationLoaderInstance`. The real account data of the installed app is never touched.

## No network (`ConnectionsManager`)

In demo mode the constructor never calls `init()`/`native_init`, so the tgnet thread is never started;
`sendRequest`/`sendRequestSync` return a token and **never answer** (answering with errors makes
`loadCurrentState`, `registerForPush` and friends retry in a loop); `getConnectionState()` reports
`Connected` so no "Connecting…/Updating…" title overlay appears; `checkConnection()` is a no-op.
`device-setup.sh` additionally disables Wi-Fi and data on the emulator. `BuildVars.APP_ID/APP_HASH`
stay the placeholder values.

## Seeding (`PromoDemoSeeder`)

Runs at the end of `ApplicationLoader.postInitApplication` (called from `LaunchActivity.onCreate` before
the first fragment is chosen), from `Tools/promo-demo/stories/profile.json`:

* Self user (`self=true`) via `UserConfig.setCurrentUser` + `saveConfig(true)`; dialog load offsets set
  to `Integer.MAX_VALUE` for folders 0/1, `migrateOffsetId=-1`, `unreadDialogsLoaded`, `filtersLoaded`,
  pinned-loaded flags, `syncContacts=false`. These make `loadDialogs` finish without the server and keep
  the "loading" flicker row and the contacts prompt away.
* Users/chats/channels with synthetic ids (1001…, 2001…, 3001…), non-zero `access_hash`
  (`ImageLocation.getForUser` returns null otherwise), `contact=true` (the stories header drops
  non-contacts in `fixDeletedAndNonContactsStories`).
* Avatars: `TL_userProfilePhoto`/`TL_chatPhoto` with `photo_small = fileLocationToBeDeprecated(volume=-photo_id, local='a')`;
  the JPEG is copied into the image cache as `<-photo_id>_97.jpg` (+ `_99.jpg`), which is exactly the
  file name `ImageLoader` looks for, so avatars come from disk without any download.
* Dialogs/messages through `MessagesController.processLoadedDialogs(res, …, loadType 0, fromCache true)`
  after a synchronous `putUsers/putChats` (the stories code needs the users immediately), then
  `putDialogsEndReachedAfterRegistration()`. Flags for optional TL fields are set by hand because the
  generated serializers only recompute boolean flag bits (`putDialogs` serializes everything into SQLite,
  a missing flag bit is an NPE on the storage queue). Order of rows with the same displayed minute is
  forced by subtracting the `dialogOrder` index in seconds.
* Stories: `StoriesController.loadStories()` has a demo branch that feeds the profile's
  `TL_stories_allStories` through `processAllStoriesResponse(…, fromCache=true)` instead of DB/server;
  `markStoryAsRead` is a no-op so the unread rings survive the take and the last frame can match the
  launch frame. Each story is a `TL_document` (`video/mp4`, `dc_id=2`, `size` = exact file length,
  `TL_documentAttributeVideo`, `TL_photoStrippedSize` thumb).
  * **fast**: the mp4 is copied to `Telegram Stories/<dc>_<id>.mp4` (and `Telegram Video/`) and
    `document.localPath` is set; `FileLoadOperation` finishes instantly (`FINISH_CODE_FILE_ALREADY_EXIST`)
    and the viewer streams it through its normal `tg://` path.
  * **slow**: no file is placed; the download request hangs forever in the stubbed network, so the
    viewer shows its real loading state: blurred stripped thumbnail, `CellFlickerDrawable` shimmer, pulsing
    `StoryLinesDrawable`. There is no spinner in the stories viewer by design.
* Stripped thumbnails (`media/*.mp4.stripped`, made by `prepare.py`): `[1, h, w]` + JPEG scan data for
  the fixed header in `Bitmaps.java` (two quant tables, 4:2:0, standard Huffman tables). Pillow encodes
  them with `qtables=` from that header and `optimize=False`; the script decodes the result the way
  `ImageLoader.getStrippedPhotoBitmap` does to verify.
* Theme: prefs `theme`/`nighttheme` = profile `theme.base` ("Dark Blue" = the built-in dark theme with
  the dark-blue background), `selectedAutoNightType=0`, optional accent via `ThemeInfo.getAccent(true)` +
  `saveThemeAccents`, then `applyTheme` + `refreshThemeColors` before the first activity theme read.
* Language: `appLanguage` (built-in `LocaleInfo`) or `languageFile` (language-pack XML, applied with
  `LocaleController.applyLanguageFile`).

## Quiet UI

Written before anything reads prefs (`PromoDemoSeeder.writeEarlyPreferences`): `askNotificationsAfter=-2`,
`askAboutContacts/askAboutContacts2=false`, `askedAboutMiuiLockscreen`, `askedAboutFSILockscreen`,
`filterhint`, `archivehint`, `archivehint_l`, `cache_hint_showafter`, `accountswitchhint=3`,
`language_showed2`, `storiesIntroShown`, `storyReactionsLongPressHint`, `taptostorysoundhint=3`,
`taptostoryhighlighthint=3`, `storyhint=false`, `pushService=false`. Runtime permissions are granted with
`pm grant` by `device-setup.sh` so no system dialog can appear.

## Scripted actions (`PromoDemoActions`)

`adb shell am broadcast -a org.telegram.messenger.PROMO_DEMO -e cmd <prepare|reset|closeStory|ping>`.
`prepare` hides the chat list scrollbar (its fade-out otherwise differs between frames); `reset`
closes the viewer and scrolls the chat list back into its launch layout (`DialogsActivity.promoDemoResetToLaunchState`,
through the same `RecyclerListViewScroller` the app uses to snap the header, then pins the exact values).
The launch layout is "stories header and search hidden, mini avatars in the title", i.e.
`scrollY = -(81+48) dp` with `scrollAdditionalOffset = -81 dp`. The title row keeps settling for ~2 s
after that scroll (sub-pixel), so the recording keeps running until the scenario's `end` time.

Gestures are played inside the app by `PromoDemoAutopilot` (command `scenario`, `-e name before|after`):
synthesized `MotionEvent`s at ~120 Hz along a Material 3 easing curve, dispatched to the top window
(`Instrumentation.sendPointerSync` is refused without INJECT_EVENTS, so the events go to
`StoryViewer.windowView` when the viewer is open, otherwise to the activity's decor view). Things that
cost a night:

* The M3 emphasized path has a near-vertical stretch (≈20 % of the path in ≈3 % of the time); a single
  touch event jumping that far is split into intermediate events, and every swipe starts with a 10 dp step
  so the pager, not the page underneath, owns the gesture.
* `DialogStoriesCell.openOverscrollSelectedStory()` returned true even when no target cell had been picked
  yet (`overscrollSelectedView == null`), which stopped the overscroll retries - with a fast pull the viewer
  then never opened. Demo-guarded fix: report "not yet" in that case.
* `PeerStoriesView`'s bottom action bar has a `LayoutTransition` (CHANGING), and `LayoutTransition`
  animates the *parent hierarchy's* `scrollX` by default. A re-layout of that bar about a second after a
  page switch ran an `ObjectAnimator` on the pager's `scrollX` and pulled an ongoing swipe back (the second
  story switch snapped back whenever it came < 1.5 s after the first). Demo-guarded fix:
  `setAnimateParentHierarchy(false)`. Probably a real-app bug worth a look.
* The device clock is set to the profile's `clock` before each take (`adb root` + `date`), otherwise story
  dates drift ("today at 8:30 PM" turns into "Just now" after midnight); the status bar shows the same time.
* Slow-mode shimmer: `PeerStoriesView` fades the loading shimmer in over 500 ms and sweeps once per ~0.9 s;
  in demo slow mode both come from the profile (`network.shimmer`) and the sweep restarts at the left edge
  of every story, so it is visible even on a 0.8 s story.

## Real 60 fps (slow-motion capture)

Measured on frame content (not the container rate) the emulator never delivered 60 distinct frames per
second at 1280×2856; the guest itself renders with ~50 % janky frames at this size:

| Setup (emulator recorder, 60 fps) | guest 90th pct frame time | distinct fps during motion |
|---|---|---|
| headless, `-gpu host`, 4 vCPU, 25 Mbps | 28 ms | 45.7 |
| headless, `-gpu angle_indirect`, 4 vCPU | 300 ms | 37.8 |
| headless, `-gpu host`, 8 vCPU | – | 24.8 |
| windowed, `-gpu host`, 8 vCPU | 150 ms | 28.1 |

scrcpy and `adb shell screenrecord` cannot capture that size at all (the guest's software encoders refuse
it and scrcpy silently downsizes). So the takes are recorded in slow motion (`capture.timeScale` = 5) and
sped up with real frames only; `Tools/promo-demo/stories/README.md` describes the pipeline and the
acceptance test. What had to be scaled by hand because the animator duration scale does not cover it:
`AnimatedFloat` (elapsedRealtime based), the ViewPager settle `Scroller` (`AnimationUtils` clock; replaced
through reflection in `StoriesViewPager`), `CellFlickerDrawable` (wall clock; via the shimmer speed),
`StoryLinesDrawable`'s per-frame buffering pulse, the viewer's long-press/tap timers, the reset's pin
delay, ExoPlayer speed (`StoryViewer.currentSpeed = 1/scale`; `StoryViewer.open()` resets it to 1× with
`setSpeed(1f)`, so `setSpeed` keeps the demo value, and `VideoPlayerHolderBase` applies it once more after
`preparePlayer`, because the ExoPlayer instance only exists from then on - before both fixes the story
videos played at native speed during the slow-motion take and came out 5× too fast). The story player is
also created without an audio renderer in demo mode (`audioDisabled`; the viewer's own silent-mode flag
and icon are untouched), so ExoPlayer runs on its video clock and the emulator's `-no-audio` output cannot
influence timing. Measured on the delivered clip with `speed_check.py` (the viewer's progress line =
the player's position): 1.005× / 1.006× / 1.006× for the three stories, median residual 1–2 ms. (A first attempt to measure speed
by correlating clip frames with the source video gave 0.93× and 1.2× - an artifact of the static
background dominating the match, not a real drift; the audio-renderer change was made chasing it and is
kept only because it removes an emulator-only variable.) `promoDemoPrepare()` pins the chat list
into the launch layout before every take, because with a 5× animator scale the header's appearance
animation leaves the list in a different state than at 1×, and the loop seam compares against the pinned
layout.

The status bar is frozen at **10:30** (Android convention) and the device clock is set to the profile's
`clock` (10:30 PM, 2026-10-27) before every take.

Pipeline details that were only found by measuring: the emulator recorder's start re-lays out the
activity (the stories header replays its appearance animation), so the chat list is pinned *after* the
recorder starts and the clip is cut from the first gesture after the long quiet settle; a lossless MKV
intermediate has a 1 ms timebase, which makes a later `fps=60` resample duplicate a frame, so the
intermediates are MOV with a 1/60 timebase and frames are addressed by index; x264 ignores a one-frame
`zones` QP on the last frame of a stream while its lookahead is on (`rc-lookahead=0` fixes it); ffmpeg's
default frame-rate mode silently resamples the emulator's ~46 fps variable-rate capture to its nominal
60 fps by repeating frames, so addressing decoded frames by index against `ffprobe` timestamps picked
pictures up to 30 % too early - the sped-up timeline was stretched ~1.3× (story switches landed ~1 s late
in the clip although the app logged them on time). Every decode that is addressed by index now runs with
`-fps_mode passthrough`, and `record.py` verifies on the delivered clip that each scheduled story switch
is visible within 0.4 s of its profile time (`check_timing`).

## Taps and the story transition

Stories are advanced by a tap: the autopilot `tap` step injects a touch on the right two thirds of the
screen (`StoryViewer`'s `onSingleTapUp` → `switchByTap`), the clips use the `command advance` step, which
calls the same `switchByTap` directly at the scheduled millisecond (an injected tap under the 60 fps
recorder was occasionally delivered late, and a tap leaves no visible feedback in the viewer, so the
result is identical). From there `StoriesViewPager.switchToNext` → `setCurrentItem(…, true)`. Measured with
the demo's own log lines (`pager scroll start` / `pager scrolled`), the settle scroll starts within 20 ms of
the call and passes its midpoint 0.46 s later at timeScale 5 (= 92 ms real time). The settle
animation goes through the pager's `Scroller`, which the demo already replaces through reflection; with a
profile `transition` the replacement uses a fixed duration (500 ms real time, ×timeScale during capture)
and a `PathInterpolator` built from the Material 3 emphasized path, so the app's own cube transition runs
with that curve. The viewer's tap/long-press timers (150/400 ms) are scaled with the time scale so a
60 ms tap stays a tap.

## Playback starts with the animation (clip 2)

The promo's point is that stories load instantly, so in demo mode a video must be moving from the first
frame of the viewer's open animation and from the first frame of a page transition. Three gates in the
app hold it back otherwise, all bypassed only when demo mode is on:

* `StoryViewer.requestPlayer` ignores requests while `progressToOpen < 0.9`, so the first story's player
  was only created when the open animation was 90 % done and the blurred preview showed until then.
* `StoryViewer.isPaused()` is true while the viewer opens (`progressToOpen != 1`) and while the pager
  scrolls (`allowTouchesByViewpager`), so the next page's player (already prepared, first frame rendered)
  sat on its first frame during the cube rotation and only started when the pager went idle.
* With `SharedConfig.useSurfaceInStories` (default on API ≥ 30) the video is a SurfaceView, which cannot be
  drawn inside the animated/clipped container; `StoryViewer.open()` forces the TextureView path in demo
  mode (`USE_SURFACE_VIEW = … && !PromoDemo.isEnabled()`; writing the preference early is not enough,
  `SharedConfig` has already been loaded by then).
* The viewer owns exactly one player and one texture, which move to the new page at a switch: the outgoing
  page immediately falls back to its thumbnail (the video's first frame) and the incoming page, whose
  texture is drawn into the page's display list, is not re-recorded while the pager scrolls, so it showed
  a still frame until the settle ended. In demo mode `StoryViewer` keeps a second
  `AspectRatioFrameLayout`/`HwTextureView`: at a switch the running player and its texture are handed to the
  outgoing page (`promoOutgoingHolder/Scope`), the incoming story gets the other texture (preloaded
  players are rebound with `with(textureView)`), every new video frame invalidates all pages, and the
  outgoing player is released when the pager reports idle (`setAllowTouchesByViewPager(false)`), on
  `release()` and on `releasePlayer()`. `PeerStoriesView` draws a page's render view when it is active or
  still owns a player.
* Once the first gate is open, the player is requested twice: at the start of the open animation and
  again from `onAnimationEnd` (`peerStoriesView.updatePosition()`). `FileLoader.getFileReference()` hands
  out 0 on its first call, so the story's `fileReference` stays 0 and the second request carries a
  different `rid=` parameter; `StoryViewer.requestPlayer` treated it as a new URI, released the running
  player and restarted the video from 0 exactly when the viewer had opened. In demo mode the URI
  comparison ignores `rid`.
* During the open and close animations the viewer's container (`HwFrameLayout`) becomes a hardware layer
  whose `invalidate()` is swallowed, i.e. the layer keeps the picture it had when the animation started
  (the blurred preview); only devices of performance class HIGH unfreeze it at 60 %. In demo mode the
  layer stays but invalidates go through, so the running video is visible for the whole animation.
* `isPaused()` is also true while a finger is on the viewer (`isInTouchMode`, the hold-to-pause gesture);
  the scripted closing swipe would freeze the video for its 340 ms, so demo mode ignores that flag too.

Measured with the demo log lines (`requestPlayer`, `first frame rendered`, timeScale 5): the first story's
player is requested at `progressToOpen` 0.0 and renders its first frame 0.28 s later (56 ms real time,
before the open animation has reached 2 %); at each switch the next story's player is requested within
5 ms of the call and renders within 0.17 s (34 ms real time).

## Build notes

  [Signing instructions omitted. See README.md.]
  `brew install --cask android-commandlinetools`, `sdkmanager --sdk_root=$HOME/Library/Android/sdk …`
  (the cmdline-tools are copied, not symlinked, into the SDK root so `avdmanager` finds the images).
  `Tools/promo-demo/android-env.sh` holds `JAVA_HOME`/`ANDROID_HOME`.
* Submodules (13.1.1): a normal `git clone --filter=blob:none` of DrKLO/Telegram at `3de37c8` plus
  `git submodule update --init --recursive --filter=blob:none`: all 19 at their pins, including the two new
  ones (`third_party/boost-regex` 4cbcd30, `third_party/libprisma` 31a5d6f); `tgcalls` and
  `TMessagesProj_Modules/media` moved since 13.0.1, the others are unchanged.
* The prebuilt static libraries ship with the public tree in `TMessagesProj/jni/prebuild/lib/<abi>/`
  (13.1.1 adds `libprisma.a`; every other `.a` is byte-identical to the 13.0.1 export's), so
  `build_all.sh` is not needed; the Gradle CMake step builds the rest (webrtc, tgcalls, tgnet, …) from the
  checked-out sources.
* `Tools/promo-demo/arm64-only.init.gradle` restricts every module to `arm64-v8a`
  (`./gradlew -I … :TMessagesProj_App:assembleAfatDebug`, 3.5 min cold on 13.1.1, ~1–2 min incremental).
  [Signing instructions omitted. See README.md.]
  `gradle.properties`; the debug build (`org.telegram.messenger.beta`) is signed with it. (The 13.0.1 export
  shipped none and used a throwaway key, so the two APKs cannot replace each other on one device.)
* `BuildVars.APP_ID/APP_HASH` are the public tree's placeholder values; the demo never connects.
* (13.0.1 export only: `SettingsActivity.onResume` referenced an undefined `adapter`; 13.1.1 has no such
  method, nothing to fix.)
* Emulators: `pixel10pro` (the 13.0.1 stories build, port 5554) and `pixel10pro-131` (this tree, port
  5556), both from the SDK's Pixel 10 Pro definition (1280×2856, 480 dpi), API 36 Google APIs arm64, GPU
  host, 4 GB RAM, identical `config.ini`. Run them with `-no-window`: the windowed emulator crashed in Metal
  while recording at 60 fps during the app's cold start. `Tools/promo-demo/android-env.sh` points
  `ANDROID_SERIAL` at `emulator-5556` unless it is already set.

## Clip: quote replies in articles (`Tools/promo-demo/quote`)

The Android version of the iOS "Quote Replies, Now in Articles" clip (`telegram-ios-master/Tools/promo-demo/quote-replies`):
same contact (Emma Torreaux), article, quoted phrase ("Launch day 🎉", a table cell), reply ("Love this part! 🙌")
and beats. One command: `python3 Tools/promo-demo/quote/record.py` (the folder's README has the
article, the beats and the translation). Shared tooling, general for any demo:

* `Tools/promo-demo/device-setup.sh <profile-dir>` prepares the emulator for any profile folder (the stories'
  `device-setup.sh` stays as it was): the profile pushed (an article's markdown included, only `README*.md`, scripts
  and clips stay home), the clock, the status bar with only the time, Wi-Fi and the battery, the animation scales
  from `capture.timeScale`.
* `PromoDemoAutopilot` steps on named points (`target`, resolved on the UI thread when the step runs, in any of the
  app's windows: a point in the selection toolbar's popup gets its touch on that popup's root view): `tap` (finger
  down real time, Android's tap timeout is not scaled), `press` (held `durationMs` of the clip; the long-press delay
  itself stays real time, so the press fires 0.08 s into the hold at 5×), `drag` (from `target` until `anchor`
  reaches `toTarget`, e.g. the selection's end handle until the selection's end is past the 🎉), `type`.
* A message of a profile can be an article: `"markdownPath": "article.md"` makes it a rich message with the app's own
  markdown converter (`MarkdownParser.parse`, the code that opens a markdown file in a chat), so the seed is the app's
  rich-message path, not a hand-built TL tree. `[🐶](tg://emoji?name=dog)` links, which the converter leaves as links,
  become static custom emoji from the profile's `customEmoji`: a static custom emoji is drawn from its thumbnail
  (`AnimatedEmojiDrawable.initDocument`), so the webp is staged as the document's thumbnail too.
* Quiet UI for chats: `scheduledHintShows`/`scheduledOrNoSoundHintShows` = 3 ("Long tap to send your message
  later." over the send button swallowed the scripted Send), `replyingOptionsHintShown`/`forwardingOptionsHintShown`
  ("Tap here for reply options" alternates with the quote in the reply panel).

What the clip found about the app (13.1.1):

* **Text in a message can only be selected while the message is selected** (`ChatMessageCell.checkTextSelection`
  needs `drawSelectionBackground`, which only multi-select sets). A tap opens the message menu (Reply, Copy, Forward,
  Translate, Delete: no "select text"; the menu is a focusable popup, so a long press on the text only closes it);
  a long press selects the message ("1 Selected", Reply · Forward bar). So the clip, like a user, long-presses
  twice: the message, then "Launch" (word, handles, the floating toolbar Copy · Quote · Select all). Quote ends the
  message selection (`clearSelectionMode`) and fills the reply panel.
* In 13.x the composer is an "input island" placed from the window insets (`ChatInputViewsContainer`,
  `WindowInsetsStateHolder`), not from the old emoji padding: the clip's crop line is an in-app keyboard height
  (`requestInAppKeyboardHeight`, what the emoji panel uses), so the app lays out the composer on it by itself.
* The navigation to a quote (`scrollOffsetForQuote`) puts the quoted line at half the screen below the header, 70 %
  with a keyboard open (`isKeyboardVisible`, true with the in-app keyboard space): 70 % of the screen is below the
  crop line. The demo puts it at `quote.quoteLine` of the useful height.
* The quote highlight's unselect runs on a real-time `runOnUIThread(…, 2500)` and the cell's highlight fade on
  `System.currentTimeMillis()` deltas: both scaled for the slow-motion take (`PromoDemo.scaledDuration`,
  `PromoDemo.wall`), the highlight shortened to the iOS clip's 1.2 s (`quote.highlightMs`).
* `RecyclerView.smoothScrollBy` (the navigation to a message that is on screen) runs an `OverScroller` on real time,
  not on the animator scale: in a 5× take the scroll played 5× too fast and showed as three jumps. Demo mode stretches
  its duration by the time scale (`RecyclerView.ViewFlinger.smoothScrollBy`, general for every demo).
* Every sent message moves a gradient wallpaper to its next position (`ChatActivity.rotateMotionBackgroundDrawable`):
  the loop's last frame showed another background (the doodle pattern at the margins and the glass buttons over it).
  The clip keeps the wallpaper still (`quote.stillBackground`).
* The glass surfaces sample the chat through `drawListImpl`, which draws the list's children itself and ignores the
  list's clip bounds; with the crop-line keyboard space the sent reply showed through the frosted panel below the
  line. In the clip the sampling uses the list's clip (cut at the crop line, as at a keyboard's top).
* The speed-up must not pull a change into an earlier slot: the QR clip's rule "when the nearest captured frame equals
  the previous output frame, take the nearest distinct one within ±2 slots" was meant for guest stalls inside a
  motion, but at the start of a motion after a still stretch (Send) it took the first changed frame 1.8 slots early and
  showed its near-twin in the next slot (a hold in motion, found by the coordinator's per-frame luma test). The quote
  pipeline substitutes only while the picture is moving and within one slot, and fails a take on any luma hold.
* Smoothness is judged against the raw take: a frame equal to the previous one amid motion is a capture gap only
  when the emulator delivered no frame there (raw capture running and the picture unchanged = the app holding still,
  e.g. the quick-reactions bubble's entrance pauses ~0.07 s between its two phases).
* A message selected by a long press gets a quick-reactions bubble (`ChatSelectionReactionMenuOverlay`) at its top
  left; offline there are no reactions and it shows only its expand button, so the clip hides it
  (`quote.hideSelectionReactions`, at the user's request). It is an overlay of its own: nothing moves into its place.

## Lessons shared by the clips (QR on `demo/qr`, quote on `demo/quote`)

* **Copying the tree:** `cp -cR` (APFS clone), then `rm -rf <copy>/TMessagesProj/.cxx`: the CMake caches hold the
  original tree's absolute paths, and a build in the copy fails or writes into the original.
* **Host load:** the emulator renders and captures 1280×2856 at 60 fps only on a quiet Mac. With other sessions'
  builds or simulators running it drops to ~33 fps; start takes when `uptime`'s 1-minute load is under ~25 and let
  `record.py --retries` re-take.
* **Slow motion is incomplete without the app's own clocks:** the animator scale covers `ValueAnimator`s only.
  Everything else must follow the time scale: `currentTimeMillis`/`uptimeMillis`/`elapsedRealtime`/`nanoTime` deltas
  (`PromoDemo.wall/uptime/elapsed/nanos`), real-time `postDelayed`/`runOnUIThread` delays (`PromoDemo.scaledDuration`),
  Lottie (`Choreographer60FpsContent` divides its accumulated frame time), `RecyclerView.smoothScrollBy` (a real-time
  `OverScroller`; scaled in `RecyclerView.ViewFlinger` on `demo/quote`). Android's long-press and tap timeouts stay
  real time: a scripted press is held in slow motion, so it fires 0.08 s into the hold at 5×.
* **The speed-up keeps a motion's first change in its slot:** per 60 fps slot the captured frame nearest in time; a
  repeated frame may be replaced by the next distinct one only while the picture is moving and within one slot. The
  older ±2-slot rule pulled a change early at the start of a motion (the quote clip's Send) and held right after it.
  Both `record.py` fail a take on a hold in motion (`luma_holds`: mean luma difference ×1000 < 20 between > 100).
* **A bit-identical loop:** one x264 stream does not encode the same picture identically at its start and end (max 6
  levels at QP 0); `record.py` encodes the clip without its last frame and the first frame alone (IDR, QP 0) and joins
  them with the concat demuxer (`-c copy`).
* **Warm-up before the take:** first-time costs (the first selection, toolbar, magnifier) drop frames, and a screen
  can look different after a return (the Profile header recomputes its gradient on resume): play the path once,
  unrecorded (`autopilot.scenarios.warmup`).
* **Start tab:** `startTab` (`profile` / `settings`) opens on that tab (`MainTabsActivity.getStartPosition`); a tab switch
  before the take can still animate in the first frame and break the loop.
* **Named controls:** resolve with `isShown()` and a non-zero size, not `isLaidOut()` (false again after a re-attach);
  a point in a popup window is touched through that window's root view; `ActionBarLayout` ignores touches during a
  screen's open transition (the QR screen's 860 ms).
* **Custom emoji and stickers from disk:** stage TGS un-gzipped (`RLottieDrawable.parseLottieMetadata` reads the file
  as JSON) with a non-empty `thumbs` (`TL_photoPathSize`); a static (webp) custom emoji is drawn from its thumbnail, so
  stage the webp as a `TL_photoSize` thumb too; register them with `AnimatedEmojiDrawable.getDocumentFetcher(0).putDocuments`.
* **Translations offline:** `appLanguage` works for the languages bundled in the APK (`res/values-{ar,de,es,it,ko,nl,
  pt-rBR,ru,uk}`, possibly without the newest strings); any language, with current strings, comes from
  `"languageFile": "<pack>.xml"` (an Android pack exported from translations.telegram.org) in the profile folder,
  applied with `LocaleController.applyLanguageFile`.

## 13.2.0 export notes (2026-11-03)

* The private 13.2.0 export (`tmessages-beta-private`, build 7281) came without its git submodules and without the
  [Signing instructions omitted. See README.md.]
  `third_party/libprisma`, which must be at upstream `94640c6` (2026-10-31) or newer for the tree's `jni/prisma` wrapper
  (`TokenList::swap`, `LanguageTree::order()/language()`); `jni/tinylid` (new) is upstream HEAD `93dfc5c`.
  This snapshot uses the Android debug signing defaults in the app modules.

## Generic script autopilot (`PromoDemoScript`, the Premium paywall clips)

Every paywall clip is a data file: `script.json` in the clip folder (`pipeline/clips/<feature>/`, schema in
`pipeline/docs/script-schema.md`), shared with iOS. The app executes it in demo mode on its own views; nothing in the
script names a coordinate, so a translation is the same script with another profile. Everything below is behind
`PromoDemo.isEnabled()`; package `org.telegram.messenger.promodemo`: `PromoDemoScript` (loader, stages, beats, log,
taps.json, held sends), `PromoDemoTargets` (the target families), `PromoDemoWindows` (popup/dialog registry),
`PromoDemoRollIn` (the typing roll-in), `PromoDemoEffects` (the effect registry), `PromoDemoFolderTags` (the
folder_tags clip: folders, emoji status, chat-list tweaks, the spotlight's state and geometry).

**After any app change, re-record one delivered clip per start screen (chat list, chat, profile) before recording a
new one** — with `--lang entest`, so the delivered `en` files are never overwritten; compare the verify output and the
contact sheet with the delivered take, then delete the `entest` files (a safety copy of `out/` belongs outside the clip
folder: the wrapper pushes everything in the folder except `out/` to the device). The clips share the seeder and the launch
sequence, so a change made for one clip can break another clip's start state without touching its files, and such a
break shows only at launch on that start screen — no take of a different screen exercises it. The case that made the
rule (2026-11-04): `folder_tags` (delivered 2026-11-03 21:03) crashed on every launch of the build carrying the
business_hours / business_location / away_message work, ~1.6 s after the process start, on the chat list, before the
script's `ready`: `RuntimeException: Inconsistency detected. dialogsListIsFrozen=false lastUpdateAction=-1` from
`DialogsActivity`'s layout manager, which in `DEBUG_PRIVATE_VERSION` builds rethrows any `IndexOutOfBoundsException`
of the chat list's layout (the rethrow now keeps its cause; before, the real site was lost). The cause was an
ordering race with the database creation, not the later clips' code: the seeder asked for the profile's folders
(`loadRemoteFilters(true)`) right after seeding, the answer was saved by `MessagesStorage.checkLoadedRemoteFilters`,
and only then did the storage's own `loadDialogFilters()` run — it is posted to the storage queue at the end of
`openDatabase`, i.e. behind everything the seeder had queued there while the database was still being created — and
it re-read the saved rows and appended them to its in-memory list: every filter twice in
`MessagesController.dialogFilters` (`processLoadedDialogFilters remote=0` with 16 filters), and `DialogCellTags.update`
(`tags.add(i, …)` over the duplicates) threw at the first bind of a row. The storage work added for the business clips
(every seeded message stored per dialog, the history holes removed) made the race land on the wrong side every time
where the 2026-11-03 take had been lucky. The seeder now asks for the folders only once
`MessagesController.dialogFiltersLoaded` is set — the UI part of the local `processLoadedDialogFilters`, exactly where
production calls `loadRemoteFilters` itself (`PromoDemoSeeder.requestFoldersAfterLocalFilters`). General lesson: a
demo step that mirrors a server answer must also mirror *when* production asks; the storage queue is not FIFO with
respect to the work `openDatabase` posts from inside itself.

### Run

```bash
export ANDROID_SERIAL=emulator-5560          # the clip AVD (pixel-paywall, 1206x2622 @ 480 dpi = 402x874 dp), before android-env.sh
python3 Tools/promo-demo/paywall/record_android.py \
    "../../pipeline/clips/<feature>" [--profile profile.android.json] [--lang en]
```

The profile names the script (`"script": "script.json"`); `-e cmd script -e path <abs>` loads another one at run time.
The wrapper: `device-setup.sh <clip dir>` (the folder pushed except `out/`, README, scripts; status bar 10:30 with
Wi-Fi and battery only; Wi-Fi/data off; the profile's clock; animation scales = `capture.timeScale`), cold start,
`script stage=prepare` (start state, unrecorded warm-up, reset — the app logs `ready`), status bar checked on two
screenshots (exactly two icons on the right, nothing animating; SystemUI demo mode re-entered otherwise), clock set
again, `adb emu screenrecord start --fps 60 --bit-rate 10M --time-limit 600`, 3 s of stillness, `script stage=go`, wait
for `done`, recorder stopped, `autopilot.log` and `taps.json` pulled with `adb exec-out run-as`, speed-up, checks,
contact sheet, then `pipeline/tools/finish_clip.py finish … ; verify` when that tool exists. Takes wait for a 1-minute
load under `--max-load` (15) and are re-taken (`--retries`) when the capture is not smooth or a beat is late.
Outputs in `<clip dir>/out/<feature>.android.<lang>.*`: `.raw.webm` (slow-motion take), `.cut.mov` (lossless
constant-60 fps 1206x2622 intermediate, frame 0 = positioned + lead, duration + tail long), `.log` (autopilot.log +
logcat), `.taps.json`, `.sheet.png` (every 15th frame, labelled), `.take.json` (anchors; `--reencode` redoes the
speed-up, checks and finishing from the raw take), `.mp4` (delivered by finish_clip).

### Stages, time base, the flash anchor

`prepare`: `start.screen` is reached programmatically (`chatList` [+ `folder` by a synthesized tap on the folder tab],
`chat`/`profile` pushed without animation for the named `peer`, `settings` = the Settings tab, optional
`start.scroll` in dp or `"top"`), then with `warmup: true` every beat is played once unrecorded at the take's real
pace, and the state is reset: popups and dialogs dismissed, held sends confirmed and every message sent during the
warm-up deleted (the chat list preview is the seeded one again), drafts cleared, every screen above the main tabs
removed, the chat list pinned into its launch layout, the start screen opened again. The warm-up does not restore
unread counters a chat open consumed, reactions, or settings a beat toggled; seed such clips so the warm-up leaves
nothing behind (or run with `warmup: false`).

`go`: a black full-screen view is drawn for 100 ms (the recording's time anchor); the uptime of its first draw is
`positioned`, `t0 = positioned + lead × timeScale`, the beats run at `t0 + t × timeScale`, `done` is logged at
`duration + tail`. The wrapper finds the flash in the raw take (a dark, flat frame in the seconds after it sent `go`)
and cuts the intermediate from `flash + lead × timeScale`, so the lead — and the flash inside it — never reach the
delivered clip, and a beat's clip time is its script time. Every log line is JSON: a beat as
`{"beat","action","target","scheduled","actual","x","y"}` with clip seconds (`actual` = real time since t0 divided by
the time scale) and dp of the 402x874 screen from the control's live position; an unresolved target or an unknown
name is `{"beat","error"}` and fails the take.

### Press timing (convention (a): real-time timeouts)

Android's tap and long-press timeouts are not scaled by the animator scale, so the runner keeps the device's real
`long_press_timeout` (400 ms) and real finger-down times: a `tap` holds the finger 80 ms real (`tapMs` in the script)
whatever the time scale; a `longPress` lands at `t`, its recognizer fires 0.4 s real later = 0.08 s of the clip at
5x (the menu / selection appears at t + 0.08 s plus the app's own delay), and `hold` is clip seconds (the finger stays
down `hold × timeScale` real, so the hold must be longer than 0.4 / timeScale). A `drag` crosses the touch slop in
its first sample (10 dp at +1 ms; `"slop": false` for a handle that must not jump) so no long press fires under it;
`duration` and `holdEnd` are clip seconds. Never set `long_press_timeout` to 400 × timeScale with this runner (that is
convention (b) of the wallet tree); `taps.json` holds for a `press` are the script's `hold`.

### Targets (`PromoDemoTargets.resolveOnUi`, on the UI thread, in any window)

`chatList.row:<title>` (a `DialogCell` by the dialog's title, `Archived Chats` for the folder row) ·
`chatList.folder:<name>` (`FilterTabsView` tab) · `chatList.newMessage` · `chatList.search` ·
`chat.message[n]` (n-th newest of `ChatActivity.messages` without service rows, 0 = newest; the bubble's centre) ·
`chat.message:<text prefix>` · `chat.message[n].reactionButton:<emoji>` (`reactionsLayoutInBubble` button) ·
`composer.input/send/attach/sticker/emoji/mic` (`send` = the circle at the view's right end; `sticker` and `emoji`
are Android's one panel button) · `contextMenu.item:<title>` (`ActionBarMenuSubItem` in a registered popup, the
message menu included) · `reactions.item:<emoji>` / `reactions.expand` (`ReactionsContainerLayout`) ·
`nav.back/title/avatar/button:<label>` (the fragment's `ActionBar`, `ChatAvatarContainer` in a chat; a button by its
text or content description; on a screen with a `SimpleActionBar` glass header, such as `LocationActivity`, its back
pill / title / buttons) · `profile.row:<title>(.chevron|.value|.thumbnail)` (`.thumbnail` on the location row) ·
`profile.tab:<name>` · `profile.avatar` ·
`profile.action:<label>` (`ProfileActionsView`, label or key name: message, notification, call, video, gift, share, …) ·
`settings.row:<title>(.chevron|.value)` (any list of the current screen) · `sheet.button:<label>` / `sheet.row:<title>`
(`BottomSheet` windows, attached sheets too) · `alert.button:<label>` (`AlertDialog`) · `x,y` in dp. Rows and buttons
match any text-bearing view inside them (TextView, SimpleTextView, AnimatedTextView, cells, `ButtonWithCounterView`),
case-insensitively; the tap goes to the nearest clickable ancestor or the list row. A label may be an Android string
key: `contextMenu.item:@Reply`, `chatList.folder:@FilterAllChats` — resolved through `LocaleController`, so one script
serves every language. `keyboard.key:*` does not exist (hardware keyboard, no soft keyboard): use `type`.
Popups, sheets and alerts register their window root in `PromoDemoWindows` from `ActionBarPopupWindow.show*/dismiss`,
`BottomSheet.show/dismissInternal`, `AlertDialog.show/dismiss`; a touch is dispatched to the root view of the window
the target lives in. Debug a name without a take: `adb shell am broadcast -a org.telegram.messenger.PROMO_DEMO -e cmd
point -e name "chatList.row:Emma Torreaux"` (the logcat line gives the point or the reason).

### Actions on Android

`tap`/`longPress`/`drag` as above (`hidden: true` keeps a touch out of `taps.json`). `scroll` = the named list
(`chatList`, `chat`, `profile`, `settings`, `sheet`, `reactions`) scrolled with `RecyclerView.smoothScrollBy` — the
app's own curve, no finger, `by` dp (+down), `duration` clip seconds or the app's distance-based duration (the demo's
`ViewFlinger` scaling keeps it in clip time). `type` = `PromoDemoRollIn`: the text is in the composer at once through
the field's own text watcher (emoji spans, the send button), every glyph starts invisible and rolls in `stagger` s
apart (0.042), each rising 0.6 line heights while it fades in over the first 60 % of 0.42 s and sharpens from a 5 dp
`BlurMaskFilter` over the first 80 % (one `ValueAnimator`, stretched by the animator scale); spaces take a beat; an
emoji fades without the rise (replacement spans ignore the baseline shift); the composer is never focused and shows
no caret. `open` = `chat`/`profile`/`settings`/`chatList` pushed without animation (`params.page` = a fragment class
under `org.telegram.ui` on top of Settings). `back` = a real tap on `nav.back` (visible press state, not in taps.json;
`onBackPressed` when there is no back button). `effect` = `PromoDemoEffects` registry: `dimHighlight` (`target` or
`rect` [x,y,w,h] dp, `w`/`h`, `radius`, `alpha`, `fade`; ends at `until`), `dim` and `spotlight` (the folder_tags
clip, below). `command` registry: `confirmSentMessages`
(a sent text message is held with its clock until this, or `autoConfirm` clip seconds after the send when the script
sets it), `logGeometry` (the screen, its lists' offsets and first/last rows, the newest message cell — compare the
`t0` and `end` lines for a loop; on the chat list also `folderTags`: every folder tab's label rect and every row's
tag pills, dp and px; in a chat also `greeting`: the empty chat's card rect and its sticker's Lottie frame),
`clearSelection`, `closePopups`, `pinChatList`, `quietComposer`, and the chat commands of the away_message clip below:
`injectMessage`, `clearChat`, `playGreetingSticker`. `end` logs and stops. Unknown actions, commands, effects and
targets fail loudly. Script options besides `tapMs`, `keyboard`, `pressHighlight`, `locationSheetTop`, `autoConfirm`:
`"usefulHeight": <pt>` (a chat lays out as if a keyboard filled the screen below that line of the 402-pt screen — the
quote clip's `promoDemoKeyboardSpace`, applied by `open`/`start` of a chat; the list and the glass sampling are clipped
there) and `"stillBackground": true` (the wallpaper keeps its gradient position across a send).

### folder_tags: folders, the emoji status, the spotlight (`PromoDemoFolderTags`, `PromoDemoEffects`)

Profile keys (all demo-only, `pipeline/clips/folder_tags/profile.android.json` is the reference):
`"folders": [{"title", "color", "chats": [seeded names]}]` — answered to `messages.getDialogFilters` by
`PromoDemoFolderTags.respond` (a `dialogFilterDefault` first, then `dialogFilter`s with ids 2, 3, … in profile order,
`color` behind flag 27 = `Theme.keys_avatar_nameInMessage` index 0 red, 1 orange, 2 violet, 3 green, 4 cyan, 5 blue,
6 pink, `include_peers` from the seeded users); the seeder calls `loadRemoteFilters(true)` from the stage queue behind
the dialogs it stores and only once the database's own filter load has run (`MessagesController.dialogFiltersLoaded`,
`PromoDemoSeeder.requestFoldersAfterLocalFilters` — the 2026-11-04 paragraph at the top of this section: asked
earlier, the deferred local load duplicated every filter and the chat list crashed at its first bind), because
`MessagesStorage.checkLoadedRemoteFilters` reads the peers back from the database (a request that arrives before the
seed is swallowed, never answered with missing users: `loadFilterPeers` would then ask `users.getUsers`, which nobody
answers, and the tabs would never appear). `"folderTags": true` = `tags_enabled` of
that answer and the `mainconfig` `folderTags` preference. `"me": {"emojiStatus": "<customEmoji name>",
"emojiStatusAlt": "🍰"}` = `TL_emojiStatus` on the self user, the custom emoji staged as a static WEBP (the thumb
trick of the seeder; a 512×512 WEBP of Apple's 🍰 for the clip). Two tweaks of the chat list:
`"hideFolderTabCounters": true` (`DialogsActivity.getTabCounter` → 0: the counters widen the strip and push
"Feedback" off screen; the old clip has none) and `"dialogTagsMaxVisible": 3` (`DialogCellTags.draw` stops after N
pills and draws "+rest" in the grey of the row time, as iOS; Android alone fits as many pills as the row allows and
draws "+N" blue).

Effects, both on the demo clock (durations are clip seconds, evaluated against the real clock divided by the time
scale; a beat's `t` is the last unchanged frame):
`dim` — `{"to": 0.3, "duration": 0.4667, "colour": "#FFFFFF", "labelScale": 1.15, "pillScale": 1.05, "keep": [
"statusBar", "chatList.folderTab:inactive", "chatList.row:*.tag:*"]}`: a full-window view over the decor blended
towards the colour until the content keeps `to` of its strength (ease-in-out), with holes at the kept rects
(`chatList.folderTab:<name>|*|inactive`, `chatList.folderTab[<index>]`, `chatList.row:<title>.tag:*`,
`chatList.tags`); label/pill holes are inflated for the spotlight's scales plus 2 dp. A second `dim` with `to: 1`
fades the same overlay out and removes it. `spotlight` — `{"folderIndex": 1, "folder": "Orders", "labelScale":
1.15, "pillScale": 1.05, "colour": "folder", "in": 0.2167, "hold": 0.0333, "out": 0.2333}`: the tab label
(`FilterTabsView.TabView.onDraw`) grows about its centre and blends to the folder colour, the pills of that filter
(`DialogCellTags.Tag.draw`) grow about theirs; `folderIndex` is the tab position (0 = All Chats) so a translation
needs no script change. Both log what they used as `{"event":"effect", …}`: every hole of the dim and the label and
pill rects of each spotlight, as `rect` [x, y, w, h] in dp of the 402×874 screen and `px`, with the folder colour —
the reference for the pipeline-side / iOS implementation. Measured on the English take: see
`pipeline/clips/folder_tags/NOTES.android.md`.

### business_hours: a business profile (`PromoDemoBusinessHours`, the seeder's full users)

Profile keys of a contact (all demo-only, `pipeline/clips/business_hours/profile.android.json` is the reference):
`"bio"` (the "Bio" row), `"emojiStatus": "<customEmoji name>"` + `"emojiStatusAlt"` (a `TL_emojiStatus` next to the
name, the static WEBP staged as the self status is), `"businessHours": {"timezone": "device" | "<IANA id>", "weekly":
[{"day": "Mon".."Sun", "open": "09:00", "close": "18:00"}, …]}` ("00:00"–"24:00" = open 24 hours, a day absent =
closed), `"businessLocation": {"address", "latitude", "longitude"}`, `"posts": [{"type": "photo", "path", "time"}]`
(the pinned posts of the "Posts" tab: a `TL_photo` with an "m" and an "x" size, the JPEG staged under the names
`ImageLoader` looks for; not the chat list's active `stories`, so the header avatar has no story ring) and
`"sharedMediaTabs": ["media", "files", "links", "music", "voice", "gifs"]` (the tab strip without any media message).
Top level: `"mapSnapshotPath"` (the location row's 44 dp thumbnail, `ProfileLocationCell` demo branch: offline the
web file `upload.getWebFile` is never answered), `"clock": {"timezone": "Asia/Dubai", "hourFormat": "12"}`
(`device-setup.sh` sets `persist.sys.timezone` and `time_12_24` before the clock).

The seeder builds a `TL_userFull` (about, `business_work_hours`, `business_location`, `stories_pinned_available`,
empty settings / notify settings) per such contact and hands it to `MessagesController.processUserInfo` at seeding,
so the profile opens with its rows at once; `users.getFullUser` is left unanswered on purpose (an answer would replace
the object and re-lay the screen out). `PromoDemoBusinessHours.respond` answers `stories.getPinnedStories` (the
posts, newest first), `messages.getSearchCounters` (1 per named tab, 0 otherwise) and `help.getTimezonesList` (the
device's zone and every zone the hours name, offsets as of now); the same list is written to the `mainconfig`
`timezones` preference before start-up, so `ProfileHoursCell` knows the business zone's offset on its first bind and
shows no "my time / local time" pill when the hours use `"device"`.

Engine additions: `start.scroll: "infoBlockUnderNavBar"` on a `profile` start (`ProfileActivity.promoDemoPinInfo()`:
the bio row's top at the collapsed header bar's bottom, `scrollToPositionWithOffset(userInfoRow, -paddingTop)`,
pulling down disabled; the hours click's own `saveScrollPosition` keeps the rows above as the anchor, so a collapse
returns to the pixel); the target `profile.row:BusinessHours` (the `ProfileHoursCell` found by its class — no text to
translate — with `.chevron` = the centre of its arrow, which sits in the status line and does not move when the row
expands, and `.value` = the status line's right text); `logGeometry` now lists every laid-out row of each list
(`rows`: adapter position, window top and height in px and dp) and, on a profile, `profile` (`bioRow`, `hoursRow`,
`locationRow`, `sharedMediaRow`, `hoursExpanded`, `extraHeight`, the `arrow` point in dp); the script option
`"pressHighlight": false` (default true) switches the list rows' press ripple off (`RecyclerListView.positionSelector`
returns before placing the selector): at 5x the ripple's fade-out changes its alpha every other frame only, which the
sped-up take reports as holds in motion, and the old clips show no press feedback besides the composited ring. The
`infoBlockUnderNavBar` start also expands a bio collapsed behind "more" (`AboutLinkCell.promoDemoExpand()`, the state
a tap on "more" leaves). The expand and collapse are the app's own: the cell re-measures at once
(`setSupportsChangeAnimations(false)`), the day texts fade in over 320 ms and the rows below move over 320 ms
`EASE_OUT_QUINT` (1.6 s real at 5x). Measured on the English take: `pipeline/clips/business_hours/NOTES.android.md`.

### business_location: the Location screen offline (`LocationActivity` demo map, the thumbnail target, glass headers)

The same Sweet Bakery seed as business_hours (`pipeline/clips/business_location/profile.android.json` reuses it
verbatim) plus one top-level key, `"mapImagePath"` (`PromoDemoBusinessHours.mapImage()`, decoded once, ≤ 4096 px):
`LocationActivity` then adds a `PromoDemoMapView` to its `mapViewClip` under the map's glass buttons — the image drawn
1 px per screen px with its centre at the camera's point (the centre of the map view above its bottom padding, where
the map provider would put the marker), the land colour behind it, and the app's `map_pin2` with its tip there — and
**does not initialise the map provider at all** (`map` stays null: no tiles, which never arrive offline, no GL surface,
no renderer thread; the `MapView` object still exists for the layout code). The overlay rides with the map view's
parallax (`updateClipView`) and is drawn into the glass capture (`captureMap`), so the header pills and the sheet's
frosted glass sample it. The thumbnail of the profile row is the centre of the same image (`mapSnapshotPath`), as in
the old clip.

Script option `"locationSheetTop": <dp>` (demo-only, Android): the screen rests with the sheet's top edge that many dp
from the screen's top. 13.2 rests a shared place's sheet at ≈ 699 dp of 874 whatever offset `fixLayoutInternal` asks
for (`top = 73`): the two rows (`SharingLiveLocationCell`, `LocationDirectionCell`) end at the screen's bottom and the
list clamps the scroll there, so in a top 603 dp window the panel is not in the clip at all. With the option,
`applyInsets` pads the list's bottom by the display height and `fixLayoutInternal` scrolls to
`overScrollHeight − mapSheetTopOffset − dp(sheetTop)` (`demoSheetOffset`); the sheet's glass already extends to the
list's bottom, so the area under the rows is the plain sheet, as in the old clip. The elements are the app's, their
resting place is not — drop the key for the app's own layout. The business_location clip uses 448 (the old clip's
panel top, 431 pt of its 580 pt window, scaled to 603).

Targets: `profile.row:Location` (also `BusinessLocation`; the `ProfileLocationCell` found by its class, language-neutral)
with `.thumbnail` = the centre of its 44 dp map thumbnail (`ProfileLocationCell.promoDemoThumbCenter()`: right inset
16 dp, top 8 dp) and `.value` = the address text; the whole row is the control, so a tap on the thumbnail opens the
map (`ProfileActivity.openLocation` → `LocationActivity(3)` pushed with the app's own transition: the new screen fades
in while sliding 48 dp from the right, `DecelerateInterpolator(1.5)`, 150 ms × the time scale = 9 clip frames; the
close is the reverse on the closing screen). `nav.back` / `nav.title` / `nav.button:<label>` now also resolve on a
screen whose header is a `SimpleActionBar` (`getActionBar()` is null there: `LocationActivity`, the call log, data
usage, …) — `PromoDemoTargets.simpleNav`, the glass back pill (centre (29, 80) dp on the Location screen). `logGeometry`
on a profile adds `thumb` (the thumbnail's point) next to `arrow`. The script's `"tapMs": 130` keeps the finger down
130 ms real (default 80) so the click fires in the slot after the touch-down and the app reacts two clip frames after
the ring lands, as the old business_location clip did; with 80 ms the pop's first frame (a 16 % blend) followed the
ring's landed frame directly and `finish_clip.py verify` flagged that frame as a hold in motion. Measured on the English
take: `pipeline/clips/business_location/NOTES.android.md`.

### away_message: an empty chat, the greeting sticker, a local reply, the in-app loop reset (`PromoDemoAway`)

The customer side of a Business away message is a plain private chat that starts empty: the greeting card ("No
messages here yet..." + a sticker), a typed message, the sent bubble, the automatic reply, and — for the loop — the
chat emptied again. Profile keys (`pipeline/clips/away_message/profile.android.json` is the reference), all demo-only:
`"greetingSticker": "assets/greeting.tgs"` (+ `"greetingStickerEmoji"`, default 👋) — `PromoDemoAway.stage()` (after
the seeder) writes the TGS un-gzipped under an animated sticker document's file name in the cache and the files dir
(`application/x-tgsticker`, a sticker attribute with an empty set, 512×512, a file name, and a 1×1 transparent PNG as
its "m" thumb: `isAnimatedStickerDocument` wants a thumb), answers `messages.getStickers` for the greeting emoticon
(👋⭐, `MediaDataController.TYPE_GREETINGS`) with it, and the script runner hands it to
`ChatActivity.setPreloadedSticker(sticker, true)` whenever it opens a seeded chat that has no messages (`ChatActivity`
builds the greeting card only with a preloaded sticker and skips the history load, as `DialogsActivity` does for a chat
without a dialog; offline the request would never be answered and an empty chat shows only the small "No messages here
yet..." pill). The runner's `waitFor` accepts an empty chat whose empty view is laid out
(`ChatActivity.promoDemoEmptyShown()`). A contact's `"lastSeen": "8h"` (`<n>m|h|d`) seeds `TL_userStatusOffline` that
long before the demo's now — the header reads the app's own "last seen at 2:30 PM" (`formatDateOnline`, same day) —
and `"outgoingRead": true` puts the contact into `MessagesController.dialogs_read_outbox_max` at a very high id, so the
message the viewer sends shows check-check at its confirmation (a chat without history has no dialog to seed the read
state from; `SendMessagesHelper` reads that map). `"chatThanos": false` writes the LiteMode preset without
`FLAG_CHAT_THANOS`: a deleted message then fades through the item animator (250 ms) instead of the GL dust effect,
whose clock is not the take's.

Commands: `injectMessage` (`params.from` = a seeded user, `params.text` with `**bold**` spans, `dateOffset` s) builds a
`TL_updateShortMessage` with the next message id, `pts = lastPts + 1` on the stage queue and `processUpdates` — the
chat inserts the incoming bubble with its own animation and the list scrolls (the id is remembered with the sent ones:
the warm-up reset and `clearChat` delete it); `clearChat` confirms held sends and deletes every message the script
sent or injected in the open chat locally (`deleteMessages(…, cacheOnly)`: the bubbles fade out, the empty view comes
back with `RecyclerListView`'s 150 ms alpha + scale 0.7 → 1 — the app's own reset in place of the old clip's post-made
split-push); `playGreetingSticker` (`params.frame`, default 0) drives the card's `RLottieDrawable` from the first 60 fps content
tick (`Choreographer60FpsContent`, the Lottie clock, scaled with the take) at or after the beat's time — armed 400 ms
real ahead, logged with `wasFrame`, `cardShown`, `lateMs` — and on every tick after it: the frame for the tick
(`frame` + the ticks elapsed, by time) is decoded synchronously (`setCurrentFrame(f, false, true)`), so the tick's own
draw shows it. A plain restart was not enough: the drawable decodes asynchronously and swaps either at the next vsync
or at the next tick depending on thread timing, which put the sticker one frame apart at the two ends on one take in
two. Driven, two restarts an exact number of clip frames apart leave the sticker in the same phase at both ends of the
loop: the clip restarts it 19 frames before t0 (in the lead) and 19 frames before the last frame (f250, after the card
is back), and `logGeometry`'s `greeting.drivenFrame` at `t0` and `end` must be equal (`stickerFrame` is the drawable's
own counter, the next frame to decode). The driver stops at the next `playGreetingSticker` or the stage's end. One
residual: the content ticks sit a whole number of vsyncs after the clip's frame grid (`lateMs` mod 83 ≈ 0, 17, 33, 50,
67 at 5x); at ≈ 0 the sticker's swap coincides with the frame grid and the recorder's nearest frame can fall on either
side of it at the two ends — `check_beats.py` prints a note, and the finisher's seam diff (≤ 0.5/255) is the judge. Two things the first dark-theme clip found:
`record_android.py`'s flash detection now ignores the bottom navigation strip as it ignored the status bar (the
gesture pill is white over a dark window and survives the black flash: the frame's std was 8.0 against the `< 8`
test), and a beat whose first visible change would land one frame after an x264 IDR frame of the delivered file
(`-g 60`: f60, f120, f180, f240) should fire a frame earlier — the IDR's re-encode step (~0.17/255) followed by one
static frame and then the motion reads as a hold to `finish_clip.py verify` (take 1 of this clip: the clear at f241,
flagged `f241 (169|0|52)`; the clear now fires at f239). Measured on the English take:
`pipeline/clips/away_message/NOTES.android.md`.

### greeting_message: away_message's chat, light theme, the moving wallpaper gradient (2026-11-04)

The same path as away_message (empty chat with the greeting card, type, send, `injectMessage`, `clearChat`,
`playGreetingSticker`; `pipeline/clips/greeting_message/profile.android.json` + `script.json`), on the light Blue theme,
with the user's "Hi" dino as the greeting sticker. One engine change: the chat wallpaper's gradient is allowed to move.
`MotionBackgroundDrawable.updateAnimation` now reads `PromoDemo.elapsed(SystemClock.elapsedRealtime())` (demo time; real
time without the demo), so its 500 ms step after a send runs at its natural speed in a slow-motion take (before, it ran
5× too fast once sped up — every earlier chat clip used `stillBackground` and never showed it). `clearChat` takes
`params.rotateBack` (+ `params.fast`, default true = 300 ms): after the local delete it calls
`ChatActivity.promoDemoRotateBackgroundBack(fast)` — `switchToPrevPosition` on the wallpaper's and the outgoing bubbles'
`MotionBackgroundDrawable`, the reverse of `rotateMotionBackgroundDrawable` — so a loop that sent one message ends in the
start's gradient phase (the log's `chat cleared` event carries `rotatedBack`). Leave `stillBackground` off for it; one
send = one step forward, one `rotateBack` = one step back (the drawable ignores a switch while a step is running, so the
reset must come ≥ 500 ms after the send).

### profile_badge: message media, folders by type, a pushed chat (2026-11-04)

A chat with media → back → the chat list → the row → the chat again (`pipeline/clips/profile_badge`). New, all
demo-only: **message media** (`messages[].media`, `PromoDemoMedia`): `voice` (ogg; `transcription` fills the
message's custom `voiceTranscription*` fields, finished and open), `sticker` (TGS), `file` (name, mime). Three traps
found on the way, all general: a message sticker is a sticker only with a set reference (`TL_inputStickerSetShortName`;
`TL_inputStickerSetEmpty` makes it a file); `TL_document` serializes its thumbs only with `flags & 1` (without it the
database copy of the document has no thumb and `isAnimatedStickerDocument` fails); and a staged file must be
registered in the file-path database (`FileLoader.getFileDatabase().putPath(id, dc, MEDIA_DIR_AUDIO|DOCUMENT, 0, path)`)
— the per-type media dirs are not set up while the seeder runs, `getPathToAttach` asks the database first, and an
incoming message's `attachPath` is not read back from the database (only outgoing ones keep it). Profile key
`loopStickers: false` (a chat's stickers play once per appearance). Folders take `groups` / `channels` / `bots`. The
seeder pins every `HintsController` hint at its limit ("Hold to record audio. Tap to switch to video." appeared after a
chat's open transition with a 20 % chance). `ChatActivity.onResume` applies the script's `usefulHeight` to every chat,
also one the app pushes itself (a tapped row). A pushed chat waits for its first messages before its open animation
(`needDelayOpenAnimation`, app behaviour); in demo mode that wait's timeout is `scaledDuration(500)` instead of 200 ms
real (`ActionBarLayout`): the emulator needs 1.3–1.9 s real for a chat's history (with or without media), the
real-time timeout expired first and the chat opened empty with a spinner for ~15 clip frames — so a script taps the row
~0.3 s of take time before the push should start. A ring landing on a still screen one frame before the app reacts can
read as a hold to `finish_clip.py verify` (f29: 30|10|10028 here); moving that ring's `t` one frame later puts its
landing on the reaction frame. Measured: `pipeline/clips/profile_badge/NOTES.android.md`.

### advanced_chat_management: archive, folder reorder, reset cross-fade (2026-11-04)

Contact key `"archived": true` → `folder_id = 1`; the seeder then creates the archive folder dialog and re-sorts the
list (`ensureFolderDialogExists(1)`, `sortDialogs`, `dialogsNeedReload`). Commands: `armTabReorder` (the next
touch-down on a folder tab starts `FilterTabsView`'s ItemTouchHelper drag at once — the runner's drag crosses the touch
slop in its first sample, so the long-press drag never starts by itself; no editing look; the release saves the
order), `animateListUpdates {on}` (DialogsActivity's reloads go through its `DialogsItemAnimator`: after an action-mode
archive the app rebinds the list without animation, the rows vanish in one frame), `resetToStart {unarchive, settle,
fade}` (PixelCopy snapshot over the window; the chats back to folder 0, the first two tabs swapped back, All Chats,
the undo bar hidden, the list pinned to its launch layout — also 60 / 140 ms of take time later, because the tab switch
replaces the page — then the snapshot fades out). Both the fade's start delay and duration are scaled by the device's
animator scale: wrapping a ViewPropertyAnimator delay in `PromoDemo.scaledDuration` scales it twice. Closing the action
mode collapses the large header (`hideActionMode` → `setScrollY(-max)`), which the reset undoes. Notes:
`pipeline/clips/advanced_chat_management/NOTES.android.md`.

Stage 2 (2026-11-14, DECISIONS 35/36, the iOS twin's design; no finger, no rings): `archiveFly {rows, delays, scales,
frames}` / `unarchiveFly {rows, delays, frames, landingLead}` (`PromoDemoArchiveFly`: each row drawn into a bitmap,
drawn as a card — white rounded plate, shadow layer, BitmapShader picture — in the decor's overlay on the old clip's
track, frames counted on the demo clock; the chat archived at its card's takeoff / unarchived `landingLead` frames
before it lands, with `promoDemoAnimateListUpdates` on so the list's own animator moves the rows; the card fades out
once the row under it is in place), `dragTab {from, onto, duration, select}` (`FilterTabsView.promoDemoDragTab`: the tab
lifts as an opaque white pill with its label — a bitmap at 1.5× drawn smaller with filtering — carried to its slot
after the swap; the adapter swaps at 40 %, the pill cross-fades into the tab over the last fifth, the order is saved as
the editing release does; `select` "onto" = the neighbour's page slides in at 15 %, "dragged" = the dragged tab's page,
from the side it moves to: `promoDemoSelectTab(position, forward)` forces the slide's direction). **The folder page
switch had no demo clock:** `FilterTabsView`'s indicator step adds 17 ms per run (`lastAnimationTime` is never set) and
re-posts at once, so the slide took as many runs as the looper managed — 4 clip frames at 5×; in demo mode it now runs
its 320 ms on real time × timeScale, one run per frame (every clip that switches folders shows the app's own slide). **A demo
animation on the 5× clock must use continuous time, not a rounded clip-frame count:** the capture keeps every 5th display
frame, so `n = round(elapsed / frameMs)` sometimes left two captured clip frames on the same step — a held frame in
the middle of a fade (take acm_and_s2_1 f166, the pill's fade: steps 58, 89, 4, 27, 36, 106). `promoDemoDragTab`,
`PromoDemoArchiveFly` and `PromoDemoChatDissolve` take `(now − start) / frameMs` as a double (frame-indexed pictures
such as the star flight's stay rounded: they have no in-between). On the way back the cards fade out together 12 frames
after the last landing (a row's avatar fades in over ~2 frames after its insertion: a card faded at its own landing
showed it pale).

### business_intro: intro cards, chat wallpapers, animated statuses, chat switches (2026-11-04)

Contact keys `businessIntro {title, text, stickerPath, emoji}` → `TL_userFull.business_intro` (flags2.4) and
`wallpaper {patternPath, colors, intensity, rotation}` → `TL_userFull.wallpaper` (flags.24; the doodle SVG as an
`application/x-tgwallpattern` document, `ChatThemeController.getDialogWallpaper` reads it when the chat opens). A TGS
in `customEmoji` becomes an animated custom emoji (emoji statuses): give it a `TL_photoSizeEmpty` thumb, not a path
thumb (a tiny path thumb crashes the header's `SwapAnimatedEmojiDrawable`: "Underflow in restore"). An empty seeded chat
opens with `forceEmptyHistory()`, and in demo mode ChatActivity takes the seeded full user at creation (its `userInfo`
otherwise only arrives with the swallowed `users.getFullUser`: the card shows "No messages here yet…"). Profile key
`businessIntroFooter: false`. Script: effect `cardPop`, commands `switchChat {peer, settle, fade}` and
`restartIntroSticker {frame}`. `switchChat` must not wait for anything (the script's `open()` ends with a 1.8 s real
settle): snapshot, push without animation, keyboard space set at once (`requestInAppKeyboardHeightNow`; the normal
request animates the inset and the composer slides during the dissolve), a linear fade that starts one step in (a
full-opacity first frame repeats the previous one: a hold), the old chat removed after the fade. The start check needs
`stableMaxPixels` (the card's sticker loops). Notes: `pipeline/clips/business_intro/NOTES.android.md`.

Stage 2 (2026-11-14, DECISIONS 37): `switchChat {…, style: "lines"}` (`PromoDemoChatDissolve`): the old chat as two
PixelCopy pictures — as it is, and with its card's title / text / sticker and its name hidden (two frames drawn between
the copies) — drawn as one view over the window: the second under the first, the first kept only below an edge that
wipes down the card (5–45 % of the switch, a soft band of 18 % of the card's height) and, in the header, fading with the
old name (30–50 %); the pair fades out from 35 %; the new chat underneath has its name (50–70 %) and card title / text /
sticker (45–60 / 50–85 / 50–75 %) faded in on the demo clock — never two cards' texts or two names at once (the old
clip's switch; the plain cross-fade laid text over text). Profile key `statusBarIcons: "dark" | "light"`
(`PromoDemo.chatStatusBarIcons`, read in ChatActivity's `onUpdateBackgroundDrawable`): a chat takes its status-bar
icons from its wallpaper's top colour, so the icons flipped at the switches. `cardPop` lifts the clipping of the
card's parents (up to the fragment view) while it pops: the parents clipped the scaled card to its own size (it grew
only sideways, corners cut square).

### business_links: links to chat, the offline website, a link into a chat (2026-11-05)

`PromoDemoBusinessLinks` answers `account.getBusinessChatLinks` (profile `businessLinks`), `createBusinessChatLink`
(`businessLinksDemo.newLinkSlug`, never drawn: `BusinessLinksActivity.fillItems` skips it; `forgetNewLink` drops it),
`resolveBusinessChatLink` (`resolve`), and the phone privacy keys (`phoneLink`: the footer's second link). The in-app
browser's WebView loads the website with `loadDataWithBaseURL(<real url>)`; the page's timeline is started by
`webEval {js}` (all its durations × the capture's time scale, a token the loader replaces). Targets `composer.done`
and `web.button`: the rect is measured by `webEval` ahead (targets resolve on the UI thread, where a JavaScript answer
cannot be awaited). A chat opened by the app for an empty seeded user gets `forceHistoryEmpty`. The header Lottie of
the list: `parkHeaderLottie` — **`RLottieDrawable.setCurrentFrame(frame, async, resetFrame = true)` sets the
animation running**, so park with `resetFrame` false and stop; `TopViewCell.promoDemoParkedFrame` keeps a re-attached
cell parked. `backToLinks` drops the screens between the top and the list and pops the top. Pin `aihintshown` (the
"Rewrite, translate…" tooltip over a composer with text). Notes: `pipeline/clips/business_links/NOTES.android.md`.

### business_bots: a business chatbot, scripted arrivals, the loop's fresh screen (2026-11-05)

`pipeline/clips/business_bots` (`NOTES.android.md`). Start: Settings + `page` `org.telegram.ui.Business.ChatbotsActivity`.
- Contacts `"bot": true, "businessBot": true` seed a business-capable bot; `"managedByBot": "<bot>"` (+ `"botPaused"`)
  writes the Notifications prefs `dialog_botid` / `dialog_botflags` the chat's "bot manages this chat" panel reads
  (`PromoDemoBots.seedManagedChats`; the warm-up reset restores them).
- Profile `"bots": {"search": [names], "robotSet": {"name", "path", "emoji"}}`: `contacts.search` finds the named bots by
  username, `account.getConnectedBots` is empty (Save works), `messages.getStickerSet` answers the header's set.
- Profile `"arrivals": [{peer, incoming, text, photos, viaBusinessBot}]` + script command `deliver {"message": n}`: the
  arrival as an updateNewMessage batch (photos = one album, `via_business_bot_id`, `[x](tg://emoji?name=…)` custom emoji;
  seeded texts take the same links). The ids join the sent ones, so the reset deletes them.
- `open chat` with `params.animated`: the app's push, the crop line applied at once, the beat does not wait to settle.
- `type` target `chatbots.field`; `params.glyph` = one glyph's roll-in seconds. Targets `chatbots.field`, `chatbots.add`,
  `chat.botPause`.
- `returnToStart {fade, drift, page}`: a fresh copy of the bottom screen (default) pushed without animation under a
  window snapshot fading out; park the header first (`parkHeaderLottie`: any TopViewCell on the stack).
- **Demo-wide:** `ImageLoader` no longer limits Lottie animations of 90 dp or less to 30 fps in demo mode (a 30 fps
  animation repeats every other frame of a take; the 160 px size cap stays).

### quick_replies: shortcuts offline, plain typing, the reset slide (2026-11-05)

`pipeline/clips/quick_replies` (`NOTES.android.md`). Start: chat Evelyn.
- Profile `"quickReplies": [{shortcut, messages: [{text, media}]}]` → `messages.getQuickReplies`; a row tap's
  `messages.sendQuickReplyMessages` (sent with no callback) is answered by delivering the shortcut's messages as
  updates (`PromoDemoQuickReplies`). `"quickRepliesDemo": {"panelHeightDp", "animatedEmoji": {"👋": tgs}}`: the "/"
  panel's first height and the AnimatedEmoji set (big animated emoji messages).
- **A script-set "/" never opened the panel**: the composer's watcher runs the mention search while the cursor is
  still at 0; `PromoDemoRollIn` re-runs it at the text's end (`ChatActivity.promoDemoSearchMentions`).
- `type` with `rollIn: false` and a `stagger`: plain typing, one character per step (`params.append` keeps the text in
  front). Two frames per character leaves every other frame of a take still — type one per frame.
- `drag` with `params.by` [dx, dy] dp. Targets `mentions.row:/name`, `mentions.list`. `file` media takes
  `thumbnailPath`.
- `slideReset {duration}`: the loop as a list scroll. **The glass header/composer keep a stale blur of a list that is
  translated rather than scrolled** — the command re-captures them every frame (`promoDemoInvalidateGlass`); it also
  turns the list's scrollbar off (the deletions flash it).
- A tap ring that lands on a still frame right before the app reacts reads as a hold (profile_badge's artefact): move
  that ring one frame later and re-finish.
- Stage 2 (2026-11-14, DECISIONS 40): **`slideReset` started 132 dp low** (the "jump back" of quick_replies f558,
  voice_to_text f601, animated_emoji f570): the cover was placed with `setY(list.getY())` before layout, but
  `ChatActivityFragmentView.onLayout` puts an unknown TOP|LEFT child under the action bar (top 108 dp) while
  chatListView sits at `-blurredViewTopOffset` (−24 dp), and the first absolute `setTranslationY(-distance * f)` wiped
  the offset. The cover is now placed from its own laid-out frame every step (`place`: translation = list top + base −
  cover top − distance·f). `distance` (dp) keeps a slide's spacing (quick_replies 790). The ghost bubble and speckles
  under the first slide frames were the deleted messages' **Thanos dust** (quick_replies' profile lacked
  `"chatThanos": false`; the adapter re-arms the item animator on every notify, so `setItemAnimator(null)` never holds).
- Stage 2: **no spell-check marks** — `EditTextBoldCursor.isSuggestionsEnabled()` returns false in demo mode, so the
  framework never creates a SpellChecker for any demo-typed field (the demo types by `setText` with the caret at 0, so
  each half-typed word was checked at once and came back red-underlined; the keyboard still gets the field's
  inputType). **A driven big AnimatedEmojies emoji** (`playSticker {message: "emoji"}`) is set to loop on every tick
  (`setAutoRepeat(1)`): as a play-once drawable (autoRepeat 2/3) it stopped and the restart tick could not swap — a held
  frame per stop.

### todo: Checklists in a group, remote ticks, the dust loop (2026-11-05)

`pipeline/clips/todo` (`NOTES.android.md`). Start: group chat "John's Surprise Party".
- Groups: the seeder now gives a `TL_chat` default rights (without them the composer read "The admins of this group
  have restricted you from writing here"). `"onlineCount"` or `"wallpaper"` on a group seeds its full chat (every member
  a participant: "8 members, 5 online" — online contacts plus self; the chat's own wallpaper); `"outgoingRead"` works on
  groups (the sent checklist reads ✓✓).
- `theme.accent` picks the theme's own accent preset when the colour is one (Blue's purple `#7F63C3` with its bubble
  colours); other colours recolour the default accent as before.
- Profile `"richEditor": false` hides the "Rich text" attach button (debug builds always show it); `"inappCamera": false`
  makes the gallery's first tile the static camera button (a live preview lights the status bar's camera indicator);
  `"devicePermissions": [...]` are granted by `device-setup.sh` (READ_CONTACTS / READ_MEDIA_AUDIO: else the attach bar
  badges Contact and Music). The emulator's gallery: `pipeline/clips/todo/push_gallery.sh` (once per emulator).
- Script `"sheetInCrop": true` lays the attach sheet out inside `usefulHeight` (its container measures that tall);
  `"sheetTopDp"` opens the gallery and the checklist page with their top there (the pages' "2/5 of the height" term;
  calibrated: gallery 29 dp, checklist 9 dp below the term). Keep the checklist page's top below ≈ 92 dp or the
  alert switches to its full-screen page with its own header.
- `scroll` target `attachBar` (`params.until` a label, `easing`): the button row scrolled horizontally.
- `type` targets `todo.title` / `todo.item[n]` (`PromoDemoRollIn.typeTodo`): the text set unfocused (no keyboard), a
  task row after the last one added first (as "Add a Task", without the focus), `[🎂](tg://emoji?name=cake)` → an
  `AnimatedEmojiSpan` of the profile's custom emoji. The emoji pops in with its row; the letters roll in.
- The checklist's `messages.sendMedia` is held and confirmed like a text send.
- Command `remoteTodoCompletion {itemId, by}` (`PromoDemoTodo`): the cell runs the local tap's own animation with the
  member as the completer (`ChatMessageCell.promoDemoRemoteTodoCheck`), the completion is stored, and the service
  message (a reply to the checklist) arrives as `updateNewMessage`; its id joins the sent ones.
- The loop: `clearChat` deletes the checklist and its pills with the real **Thanos** dust (sent state, ≥ 2 s old).
  **ThanosEffect advanced its own clock in real time** (5× too fast in a take): demo mode divides its Δt by the time scale.
- `playSticker {message: "sticker", frame}`: the greeting driver on a chat message's sticker, its cell looked up every
  tick (off screen skipped). Restart it once while the sticker is off screen so its phase at 10.0 equals t0's.
- `"stableMaxPixels"` must allow the looping sticker on the start screen, or the wrapper never finds a still start.
- **A group chat draws a loading skeleton** (pale bubbles, avatar circles, a shimmer) until its first messages are in;
  its 200 ms fade is timed by the wall clock, which the recorder sets back before a take, so it stayed for the whole take
  (and its shimmer behind the glass header made holds). Demo mode hides it at once in group chats only: a peerless chat
  (business_links' editor) keeps the app's behaviour, because the skeleton's state also drives its wallpaper rotation.

### voice_to_text: incoming voice / round video, transcription, recording, a reaction (2026-11-05)

`pipeline/clips/voice_to_text` (`NOTES.android.md`). Start: chat with Emma Torreaux.
- Arrivals (`PromoDemoBots.arrival`, command `deliver`) take a `media` spec — `{"type": "voice" | "round", "path",
  "duration", "thumbnailPath", "size", "transcription", "transcriptionDelay"}` — delivered unread (`media_unread`, the
  dot). `PromoDemoMedia` has the type `round` (video/mp4, `round_message`, a thumbnail, the video dir).
- `PromoDemoVoice` answers `messages.transcribeAudio` with the message's transcript after its delay (an arrival's own,
  else `voiceToText.outgoingTranscription` / `outgoingDelay` for a voice the account recorded), upload parts with
  `boolTrue`, and `messages.getAvailableReactions` with `voiceToText.reaction` (the designers' files). **A reaction
  document needs an empty thumbnail list**: a fake vector thumb broke the reaction button's draw (`Underflow in
  restore` in `ChatActivity.dispatchDraw`).
- Command `setActivity {peer, action: recordAudio | typing | none}`: `updateUserTyping`, re-sent every 3 s while on (the
  app drops an activity after a few seconds).
- Command `addReaction {emoji, from, avatars, unread, effect: "long", effectDelay}` on the newest outgoing message:
  `updateMessageReactions`, then the app's own `ReactionsEffectOverlay` (a local update does not raise the
  unread-reaction counter, so the chat never starts the effect itself).
- Target part `.transcribe` (`chat.message[n].transcribe`, `TranscribeButton.promoDemoBounds`).
- The mic: `longPress composer.mic` with `hold` records for real on the emulator (`devicePermissions` RECORD_AUDIO; the
  AVD has no audio input, the file is silent). `voiceToText.recordedDuration` overrides the sent duration and waveform
  in **every** recorder stop path (`MediaController`, including `updateAudioRecorderV2Document`). Confirm the send right
  after the release (`confirmSentMessages` at release + 0.05 s), or the bubble keeps the sending circle.
- The record panel's timer (`ChatActivityEnterView.TimerView`) runs on the take's clock in demo mode (it read 5× fast).
- `device-setup.sh` turns the status bar's microphone/camera privacy chip off (`device_config privacy
  camera_mic_icons_enabled false`).
- Profile `"chatThanos": false` when the loop is `slideReset` (else the deleted messages dust under the slide).

### ai_compose: the AI Editor offline, two sends, the dust loop (2026-11-05)

`pipeline/clips/ai_compose` (`NOTES.android.md`). Start: chat with Emily Parker.
- Profile `"aiEditor": {"aiStyles": [{"title", "emoji": <customEmoji name>, "tone"}], "aiResponses": [{"mode": "stylize"
  | "fix", "tone", "emojify", "latencyMs", "text", "entities": [{"type": "customEmoji", "name", "offset", "length"}],
  "diff": [{"type": "replace" | "insert", "offset", "length", "old"}]}]}` (shared with iOS). `PromoDemoAiCompose` answers
  `aicompose.getTones` (the styles as `aiComposeToneDefault`, icons = the seeded animated custom emoji) and
  `messages.composeMessageWithAI` (Fix = `proofread`; Style = tone slug + emojify; offsets in UTF-16 units) after the
  entry's latency.
- `BottomSheet.promoDemoInCrop` (the AI Editor opts in): with the script's `sheetInCrop` the sheet's window is
  `usefulHeight` tall, so it rests on the clip's bottom edge. The "Choose a style" hint (no pref, every open) and the
  one-time ✨ hint are off in demo mode; the ✨ sparkle delay is on the take's clock.
- Targets `composer.ai` (the ✨ button, shown from the field's third line), `sheet.send` (the round send button);
  chips, tabs and "emojify" are TextViews: `sheet.button:<label>`.
- **A lone (custom) emoji message is an animated sticker in `MessageObject`** (`emojiAnimatedSticker*`): `playSticker`
  now takes `message: "sticker"` (a real sticker message) or `"emoji"` (the big emoji), runs one driver per kind, and
  `rate` (sticker frames per clip frame: 1296 / 1169 plays the 144-frame frog exactly 9 times in 19.5 s; faster never
  repeats a frame). Re-seek a driven animation only where it is out of sight (under a sheet).

### animated_emoji: installed emoji packs, the keyboard, the emoji panel (2026-11-05)

`pipeline/clips/animated_emoji` (`NOTES.android.md`), bottom window. Profile `"emojiPacks": [{title, shortName, dir}]`
(`<nn>_<alt>.tgs` files) → `PromoDemoEmoji` builds installed `messages.stickerSet`s of animated custom emoji, taken by
`MediaDataController.loadStickers(TYPE_EMOJIPACKS)`; items are also custom emoji `pack:<shortName>/<n>` for message
texts. Targets `emoji.tile:<shortName>:<n|alt>`, `emoji.tab:<shortName>`, scroll list `emoji`. Script `"keyboard": true`
+ command `openKeyboard`: the composer keeps focus and the soft keyboard (no caret); typing does not bring the keyboard
back while the emoji panel is up. **The panel lists the standard emoji before the packs** (`emojiPanelToPack`, retried
until laid out) and **its pack strip slides under the composer as the grid scrolls** (kept in place in demo mode: a tab
tap landed on the text field). `restartCustomEmoji {frame}` sets the chat's big and inline emoji to a frame (the loop's
phase). Gboard: Text correction › Show suggestion strip off on the AVD (once).

### effects: message effects offline, the send preview, the effect picker (2026-11-06)

`pipeline/clips/effects` (`NOTES.android.md`), top window, 18.0 s. Profile `"messageEffects": {"manifest":
"assets/effects.json"}` (shared with iOS; `assets/make_assets.py` builds it from the designers' reaction packs and
`PREMIUM STICKERS 5`) → `PromoDemoMessageEffects` answers `messages.getAvailableEffects`: an emoji effect = icon TGS
(`effect_sticker_id`) + full-screen TGS (`effect_animation_id`); a premium sticker effect = the sticker with its effect
as the video size "f", staged un-gzipped as **`-<document id>_1102.tgs`** (the location `VideoSize.TLdeserialize` gives
a document's size: volume `-id`, local `1000 + 'f'`) in the cache and images dirs, and **no `effect_animation_id`**
(that is what lists it under "Effects from stickers"). Arrivals take `"effect": "🦄" | "sticker:<n>" | <id>`.
Targets: the bar is the existing `reactions.item:<emoji>` / `reactions.expand` (`MessageSendPreview` and
`CustomEmojiReactionsWindow` now register their windows), `effectPicker.item:<emoji>`, `effectPicker.sticker[n]` (only a
cell wholly in view), scroll list `effectPicker`, `sendMenu.send`. Long press `composer.send` at 0.92 s, hold 0.10.
**Three traps:** (1) the expanded picker lays a full-window "tap outside to close" layer over the preview, so a touch
on the preview's Send only closes the picker — `sendMenu.send` sends its touch to the button itself; (2) that button
reacts on its drawn circle only (its right end, as `composer.send`); (3) a message sent from the preview tries its
effect while it is held without a server id and never again — command `playMessageEffect {message: lastOutgoing}`
after `confirmSentMessages` (it still showed nothing in the delivered take: probably the preview's finished Lottie is
reused from the memory cache; see the clip's NOTES). With `messageEffects` the preview and its menu rest above the
script's `usefulHeight` (`MessageSendPreview.layout`) and a new message's effect may start while another plays (the
chat's `isIdle()` gate). Loop: `finish_clip.py finish --dissolve-to-start 16`.

### faster_download: scripted downloads, inline video, the bubble zoom, a scroll loop (2026-11-06)

`pipeline/clips/faster_download` (`NOTES.android.md`), top window, 9.0 s. A message's media with
`"download": {"curve": [[clip s since the tap, fraction], …]}` (types `file` and the new `video`; declared `size`)
keeps its data staged outside the loader's paths (`PromoDemoDownloads`): `FileLoadOperation.start` of that document is
driven along the curve on the take's clock (`promoDemoProgress` → the cell's ring and "X / Y" counter) and finishes by
copying the staged file into the operation's final file (`promoDemoFinish`, as a real load ends). A video plays inline,
muted, from the staged file as soon as its download starts (`ChatMessageCell.promoDemoAutoplayFrom`; the stock cell
autoplays a manual download only when complete), and a running scripted download counts as a loading video so the chip
keeps the streaming "X / Y" state. The warm-up reset deletes the finished copies. Targets
`chat.message[n].fileButton` / `.mediaButton`; scroll beat `params {toMessage, topOffset (dp of the screen), easing}`;
`start.scroll "message:<n>:<y>"`; script `hidePagedown`; effect `bubbleZoom {message, scale, duration}`;
`playSticker {message: "allStickers", rate}` (every sticker message on one clock: two copies across a scroll loop —
three loops must fit **duration − 1 frame**, the last frame is compared with the first). **Traps:** an inline video at
5× is decoded on the take's clock (`Choreographer60FpsContent`): a 30 fps source repeats every other frame and a large
one is decoded late on the emulator (holds) — 60 fps, ≤ 640 px; a glass header blurs whatever scrolls under it, so a
scroll loop needs the same content above the start as above the end (block 0).

### more_upload (not delivered yet): the attach sheet's File tab, a 4 GB send, replies, the rewind (2026-11-06)

Profile section `moreUpload` (`PromoDemoMoreUpload`): `recentFiles [{name, size, ageMinutes}]` become sparse files in the
app's **external** files dir (`promodemo-recent`), which `ChatAttachAlertDocumentLayout.loadRecentFiles` lists as
"Recent files" — scoped storage hides shell-pushed Downloads, and `SendMessagesHelper` silently refuses to send anything
under `/data/data/<pkg>` (`AndroidUtilities.isInternalUri`): the sheet closes and nothing is sent. `singleTapSends`: a
tap on a row sends it at once and empties the composer (2022; 13.2 selects and needs Send). `instantUploads` (default
on): `FileUploadOperation.start` reports the file uploaded at once. `attachInInput` (default on): in a plain 13.2 chat a
typed draft moves the paperclip to the **action bar** (`ChatActivity.isAttachInSideButtons()` false →
`setSideButtonsForAttach(null)`); the demo takes the scheduled-chat layout instead (in the field, or the side island's
`BUTTON_ATTACH` while the text has more than one line), and `composer.attach` resolves whichever is shown. Seeder:
`messages[].replyTo` (index in the chat) → `TL_messageReplyHeader` — the flag 8 is set after the seeder's
`msg.flags = 512` (set before it, the reply silently vanished). Script: commands `startDownload {message}` /
`restartDownload {message, at}` (`PromoDemoDownloads`, the faster_download curve started by the script instead of a tap),
`deleteSent {toMessage, topOffset}`; effects `pillZoom {message, scale, in, hold, out}` (the video pill drawn scaled,
`ChatMessageCell.promoDemoPillScale`) and `sizePulse {label, scale, …}` (a TextView grown, bold purple). A `start.scroll
"message:n:y"` records every laid-out bubble's top; a later `scroll {toMessage}` to a message that is no longer laid
out (the chat jumped to the bottom on a send) moves a laid-out one by their start offset. `promoDemoAutoplayFrom` sets
the staged file even on a cell still marked as playing (after the warm-up reset such a cell drew nothing). Status: 5
cycles used, best take in `pipeline/clips/more_upload/android-take5/`, fixes applied for the re-take
(`pipeline/clips/more_upload/NOTES.android.md`).

### animated_userpics (in progress): video avatars offline (2026-11-04)

Contact keys `avatarVideoPath` (MP4) and `profilePhotos` (JPEGs): the user photo gets `has_video`, the seeded full user a
`profile_photo` with the same id (sizes a/c + a video size "u" located at `<-photoId>_118.mp4`), and `photos.getUserPhotos`
is answered with it + the extra photos (`PromoDemo.handleRequest`). Two staging lessons, general: files named by a
photo or video size must exist in the **per-type media dir** too (Telegram Images / Video), which ImageLoader only sets up
after the seeder ran — `PromoDemoSeeder.stageSize` stages to the cache at once and `FileLoader.setMediaDirs` calls
`PromoDemoSeeder.stageInMediaDirs()` to copy each file to its final path (and drop stale `.temp` partials, which the
external cache keeps across launches); and ImageLoader **always** decodes an "avatar" video through a download stream
(`<name>.temp`, operator precedence in the cache-file choice) — in demo mode a complete file is kept and decoded directly
(`notCreateStream`). `ChatAvatarContainer` asks the header avatar to animate in demo mode. Commands
`restartAvatarVideos` and `popToRoot` (animated). Target part `chatList.row:<title>.avatar`. **Open:** the drawable
decodes and advances but its frames do not reach the screen (list row, header, profile) — see
`pipeline/clips/animated_userpics/NOTES.android.md`.

### What the engine test found in 13.2.0 (general for every chat clip)

* **Message gestures.** A *tap* on a message opens its menu (the `ActionBarPopupWindow` with the reactions bar and
  Reply / Copy / Forward …, registered in `PromoDemoWindows`); a *long press* selects it ("1 Selected" in the action
  bar, a Reply · Forward bar at the bottom). `contextMenu.item:<title>` searches popup windows first and then the
  activity, so it finds the popup's item or the selection bar's button, whichever is open. Use `tap` for the menu,
  `longPress` for the selection.
* **The screen transition is not on the animator scale.** `ActionBarLayout.startLayoutAnimation` advances its
  progress from a real-time `System.nanoTime()` delta (150 ms, 190 ms for a preview), so a chat opened or closed during
  a 5x take changed in 2–3 clip frames and left a hold right after. Demo-guarded: the duration is multiplied by
  `PromoDemo.timeScale()` (the same family as the quote clip's `RecyclerView.smoothScrollBy` scaling).
* **The soft keyboard appears despite `hw.keyboard=yes`** when the app asks for it (Reply, Quote, a tap into the
  composer call `AndroidUtilities.showKeyboard`): Gboard filled the lower screen and its toolbar entered the top
  603 dp window. While a script is loaded `AndroidUtilities.showKeyboard` is a no-op and the composer's field has
  `setShowSoftInputOnFocus(false)` and no caret; a clip that needs the real keyboard sets `"keyboard": true` in its
  script.
* **A window's point is not a screen point.** Touches are dispatched in the coordinates of the window the target lives
  in; the log and `taps.json` add that window's position on screen (a popup is not at 0,0). The activity window is
  edge-to-edge, so its points are screen points. `screen_height_pt` comes from the window metrics (874), not
  `displaySize` (798, without the system bars).
* **A seeded chat showed only its last message.** `putDialogs` stores one message per dialog (the top one, as
  `messages.getDialogs` returns) and writes a history hole below it; the chat's first load reads "mid ≥ hole end".
  `PromoDemoSeeder` now stores every dialog's messages as a server history page (`putMessages(page, did,
  LOAD_FROM_UNREAD, 0, …)`) and deletes the dialog's `messages_holes` / `media_holes_v2` rows — posted through
  `Utilities.stageQueue` behind `processLoadedDialogs`, which reaches the storage queue from there (posted directly,
  the work ran *before* `putDialogs` and the hole came back). The loader then recreates only a harmless `0–min(mid)`
  hole. `adb shell am broadcast -a org.telegram.messenger.PROMO_DEMO -e cmd dbdump -e did <dialog id>` logs a
  dialog's stored messages, holes and counters.
* **The Settings tab is `SettingsActivity`** (13.2), not the self profile; its rows are "Privacy & Security",
  "Notifications", "Chat Settings", … — `settings.row:<title>` lists the visible rows when a title is missing. The
  profile's header buttons (⋮, back) are not `ActionBar` items: `nav.button:<label>` searches the action bar, then the
  whole screen, by text or content description (`nav.button:@AccDescrMoreOptions`, `nav.button:@Delete` in the
  selection mode).
* **`probe`** (`{"action": "probe", "target": …}`) logs a target's live position without touching it — the way to
  check a script's names on a new screen before a take.

### Last run (engine test, `pipeline/clips/_engine_test`, 2026-11-03 20:34)

Script: start = chat list; 0.5 s tap `chatList.row:Emma Torreaux`; 2.0 s longPress `chat.message[0]` hold 0.6
("1 Selected"); 3.5 s tap `contextMenu.item:Reply` (the selection bar's Reply); 4.3 s type "Love this! 🙌" (roll-in);
6.0 s tap `composer.send`; 6.3 s `confirmSentMessages` (clock → check); 8.0 s tap `nav.back`; duration 9.5 s, lead
0.5, tail 0.5, warm-up on. Host 1-min load 2.2. Raw take 3094 captured frames (5x); flash at 3.171 s; intermediate
600 frames from raw 5.671 s, max time shift 0.86 slot (14 ms real), 0 slots repeating a picture although a newer one
was due, max gap during motion 17 ms, 60.0 distinct fps, 0 repeated frames (0 the app's own), 0 holds in motion;
every beat at +0.00 frames of its schedule after the warm-up (the first run with the warm-up's cold JIT was equally
exact — the runner resolves each target 120 ms real before its time). `taps.json`: 5 touches — (201, 191.2) tap,
(156.5, 760.8) press 0.6 s, (101.5, 819) tap, (373, 819) tap, (29, 80) tap, screen 402x874 pt. finish_clip: 780x1170,
570 frames, bt709, holds 0, repeats 0 (the seam is not a loop here: the sent reply changes the chat list preview, so
the test runs with `--seam check --allow-seam`). The contact sheet shows the three seeded messages, no keyboard, no
caret, 10:30 + Wi-Fi + battery on every frame, the chat-open transition over frames 30–46.

### message_privacy (2026-11-06)

Two takes + `finish_clip.py compose` (cube rotations). `PromoDemoMessagePrivacy`: contact `requiresPremium` / `chargesStars` in the
seeded user + full user, command `setRequirement {peer, premium, stars}` (the chat's lock card refreshes on a lock → lock change,
`ChatGreetingsView.setPremiumLock`: the stock code returns when the lock state is unchanged), `me.starsBalance`, `paidMessagesNoUndo`.
`drag settings.slider → settings.sliderValue:N` drives the slider through its own `onSeekBarDrag` (`SlideIntChooseView.promoDemoDragTo`):
a touch drag on a SeekBarView lands 8 dp short of the finger (thumbDX is set where the touch slop is crossed), and moving the
finger's end did not change that. A tap with `params.click` in a dialog window = `performClick` on the view under the point, no ripple
(ripple fades read as stalls in the 5× take). `profile.script` names the clip's script.

## saved_tags (2026-11-06)

`PromoDemoSavedTags`: a saved message's `tags` become `reactions_as_tags`, `messages.getSavedReactionTags` is answered with the
counts and `tagTitles`; the tag bar needs a non-empty `availableReactions` even when only tags show. On Android a tap opens the
message menu, a long press selects. Script `menuBottomDp`: the menu ends above that line; `warmupOnly` beats, command `closeMenu`
(`PromoDemoWindows.dismissAll()` leaves the dim), `scroll searchTags {toItem, duration, easing}`. Chips of a demo TGS have no thumb:
the demo draws the first frame. After an emulator restart run `adb root` (`pipeline/tools/emu_up.sh`), or the staged files cannot be
replaced; take unattended runs through `pipeline/tools/rec_guard.sh`.

## pm_noforwards (2026-11-07)

`PromoDemoNoForwards`: `messages.toggleNoForwards` answered with `TL_updates{TL_updateNewMessage{TL_messageService out,
TL_messageActionNoForwardsToggle}}` (processUpdates sets `noforwards_my_enabled`, adds the pill, the callback pops the profile);
full-user `birthday` / `stargifts_count` / `saved_music`; a `{"type": "call"}` message is the call's service row; the profile
palette for `profileColor` (help.getPeerProfileColors never answers: without it the header is white). `sheet.button` now prefers
the clickable match (a sheet's title can read like its button); the Disable Sharing sheet is laid out in the crop with the
script's `sheetInCrop`. A tap on an album photo opens the viewer; while `popupShowsRestrictedItemsOnce` is armed the demo opens
the photo's popup. ThanosEffect's bitmap path takes one animation at a time: snapshot contiguous rows together. 13.2 Android
never prints "last seen just now" (formatDateOnline's minutes branch is commented out). `FlagSecureReason` is off in the demo.
Keep take backups outside the clip folder (it is pushed to the emulator): `pipeline/drafts-offdevice/`.

## no_ads (2026-11-08)

The channel's sponsored message (`PromoDemoNoAds`: the `messages.getSponsoredMessages` answer, placed after the profile's
`afterMessage`), poll media (`recent_voters` must be a list), target `chat.adClose`; a Premium hide plays the app's dust
(Thanos) effect and closes the gap by moving the content **above** the ad down. `noSoundHintShowed` is set early (no
volume toast over autoplay videos). A start screen with playing videos needs the script's `stableMaxPixels`. A database
left by an earlier launch can keep a broken seed (the "only 4 posts" blocker of 2026-11-07 was rows written before the
poll fix): re-seed before blaming the chat. The recorder's finish has no dissolve option: when the loop differs only in
video phase, re-run `finish_clip.py finish … --dissolve-to-start N --allow-seam` on the cut.

## last_seen (2026-11-08)

`PromoDemoLastSeen`: profile `privacy` answers the Privacy and Security requests (getPrivacy per key, kept for the
launch when the screen sets a rule — so radios that a warm-up would set are `warmup: false`; the global settings' Hide
  [Signing instructions omitted. See README.md.]
row), contact `lastSeen: "recentlyHidden"` (by_me) with profile `lastSeenPill` (the "when?" pill for a Premium viewer),
command `revealLastSeen {peer, time | hidden}`, target `profile.statusPill`. A tap with `params.touch: false` logs a ring
without touching (the control's action is a command). A radio row's press ripple fades in steps that read as near-holds:
`pressHighlight: false`. Android labels: "Privacy & Security", "Last Seen & Online"; 13.2 opens a message's menu on a tap.

## rich_formatting (2026-11-08)

Profile `richFormatting {article}` turns on `PromoDemoRichEditor`: the article is split into blank-line chunks (an image
line = a photo block of the local file), block n = chunk n (as iOS); the editor's bottom panel sits on the script's
`usefulHeight` (the rest of the screen counts as a bottom inset); nothing uploads (local media = done); the armed photo
replaces the attach sheet and the armed table the empty 2×2 one; commands `richEditorArmPhoto / ArmTable / Focus /
Insert / Send` (the send runs the editor's onSent and drops the chat's draft, else the composer gets its text back from
the database); targets `composer.expand`, `editor.toolbar:<key>`, `editor.send`, scroll list `editor.document`
(`params.toEnd`); channel `admin`. Recorder: script `statusBarFrom` (the status-bar check's left edge) when the chat's
content shows through the status bar. **A motion that starts on the encoder's keyframe (f60, f120, … of the clip) reads
as a hold at the frame before** — schedule taps that start a big motion a frame or two off those.

## wallpapers (2026-11-08)

`PromoDemoWallpapers`: profile `chatThemes` (the iOS format) + `themePattern` → TL_themes for account.getChatThemes (gift
themes answered empty), contact `chatTheme`; `wallpaperUpload {partMs}` answers a chat wallpaper's upload chain
(saveFilePart, uploadWallPaper, setChatWallPaper → the service message, remembered for deleteSent); `emojiEffects` = the
EmojiAnimations set. Sheets inside the crop with script `sheetInCrop`: `ChatThemeBottomSheet` and the wallpaper preview's
`showAsSheet` set `promoDemoInCrop`. **Literal "x,y" targets touch the activity window, never a dialog/sheet window** —
use a sheet target (`sheet.asset:<n>` for an attach sheet's gallery). A contact with a `phone` shows the number in the chat
header: leave it out. Commands `selectTheme`, `preloadGallery`, `resetWallpaperChat`.

## infinite_reactions (2026-11-08)

`PromoDemoReactions`: message `reactions` take `customEmoji` names; `addReactions {message, reactions: [{customEmoji|emoji|
mine: true, count, reactor}]}` is a local updateMessageReactions (`mine` = the pill the user picked: the panel's pack items
have other document ids than `pack:<shortName>/<n>`); `resetReactions {messages}` snapshots on its first call and restores
on later ones — reset messages while they are **off-screen** (a visible reset animates the pills away). Profile
`hideEmojiPackButton`. The expanded reaction panel: `scrollReactionPanel {section, duration}` (an eased frame-by-frame
scroll that homes on the section header; RecyclerView.smoothScrollBy is cancelled there), tap `reactions.tile:<pack
title>/<n>`, drag `reactions.barEnd` by `[-80, 0]` = the pull to expand. The hold-to-enlarge runs on the clip clock in
demo mode (the app adds 16/1500 per drawn frame, 5× too fast under `timeScale`). A warm-up that only opens the panel,
scrolls it and closes the menu (`closeMenu` `warmupOnly`, the rest `warmup: false`) loads the pack emoji before the take.

## peer_colors (2026-11-08)

`PromoDemoPeerColors`: profile `fullPeerColors` seeds 21 name + 16 profile colours on MessagesController (help.getPeerColors
never answers; pm_noforwards' one-colour profile palette is skipped then); contact `nameColor`/`backgroundEmoji`/
`profileColor`/`profileBackgroundEmoji` (the old `profileColor`-only key of saved_tags still means the name colour). Media
`webpage` = a link preview. The colour studio overlay: `studioIn {peer, message, cardBottom, profileCardBottom, zoom,
zoomCenterY, namePatterns, profilePatterns}`, `studioOut`, `resetPeerColors`; targets `studio.name|profile:rXcY`,
`studio.avatar`. Lessons: **the capture sets `animator_duration_scale` = timeScale** — give ValueAnimator /
ViewPropertyAnimator durations in clip ms and use `PromoDemo.scaledDuration` only for postDelayed / real-clock loops; a
group cell's avatar ImageReceiver has **list** coordinates, not the cell's; ChatActivity's content view lays added
children out below its bars (pin an overlay with a translation); a pushed ProfileActivity waits the demo's 500 ms open
delay (`ActionBarLayout`, meant for chats) unless `needDelayOpenAnimation` is false; resolve targets on cards at their
resting place (targets resolve ≈ 0.15 s early, while a push or pop-in still moves them).

## gifts (2026-11-08)

`PromoDemoGifts`: profile `gifts {manifest}` = the iOS qr-studio manifest with clip-local TGS (unique gifts: model /
pattern / backdrop by name from `backdrops`; plainGifts; statusGift; pinnedGiftCount; upgradablePlain; giftsTabFirst;
upgradeResult; resale); contact `profileGifts`; `starsBalance`. It answers getSavedStarGifts / getStarGiftCollections /
getStarGifts / getStarGiftUpgradePreview / upgradeStarGift / getResaleStarGifts / getStarsStatus and seeds the full
users' `stargifts_count` (`main_tab` gifts) and a collectible emoji status. Start `{"screen": "profile", "peer": "me"}`
opens the own profile (`my_profile`). Lessons: **any TGS document drawn by AnimatedEmojiDrawable must carry an empty
size thumb, not a path thumb** (else SwapAnimatedEmojiDrawable's canvas restore underflows and the app crashes); button
labels with a ColoredImageSpan read "^  Label" (matching ignores the "^"); the appearance screen's gift cells are
`PeerColorActivity.GiftCell` (id only); a sheet stays over pushed screens — dismiss it (`PromoDemoWindows.dismissAll`);
`scrollToPosition(0)` on a profile pulls its avatar open (undo a scroll by the same `by`); a profile restores its
scroll when it becomes the top screen again; a scroll needs content taller than the 874 dp screen, not the crop.

## emoji_status (2026-11-08)

`PromoDemoEmojiStatus`: profile `defaultStatusEmoji` (customEmoji names) answers messages.getStickerSet(EmojiDefaultStatuses)
and account.getDefaultEmojiStatuses (recent statuses empty); the picker's packs are the profile's `emojiPacks`
(PromoDemoEmoji). Command `setEmojiStatus {peer, emoji}` / `{peers: [{peer, emoji?}]}` (no emoji = cleared, peer "me" =
the account): the chat list row swaps the status with its own animation. Start `{"screen": "profileTab"}` = the main
tabs' Profile tab (the own profile; 13.2's Settings tab is `SettingsActivity`, whose account row has no status picker).
Targets: `profile.status` (the status icon / premium star after the own name), `status.item:<customEmoji name>` (a
default status in the picker), `status.tile:<pack title>/<n>`; `scrollReactionPanel` scrolls the last emoji picker
(`SelectAnimatedEmojiDialog.promoDemoLast`) when no reaction window is open; the status duration menu
(`SelectStatusDurationDialog`) is a registered window (`contextMenu.item:@SetEmojiStatusUntil2Days`). Note: the `open`
action reads `screen` / `peer` at the beat's top level, not in `params`.

## more_upload re-take (2026-11-08)

The warm-up's reset leaves a scripted-download video cell drawing nothing (not the image cache key: a per-run copy did
not help) → the take runs without a warm-up and loads the gallery with `preloadGallery` in the lead. `deleteSent
{toMessage, topOffset}` makes the final placement and counts `toMessage` **before** the delete; the composer still
growing after it (a retyped draft) lifts the list further — measure the end geometry (`logGeometry`) against t0 and
correct the offset. New command `recordStartTops` (the start tops again, after the lead changed the layout).

## effects re-take (2026-11-09)

The chat's message-effect overlay (`EmojiAnimationsOverlay`) asks the image cache for the same key as the send preview's
overlay, whose Lottie has just played to its end — the replay over the chat ended at once. With profile
`messageEffects` the overlay now sets a unique key prefix per drawing (demo only).


## Stage 2 (2026-11-13…): the quality pass's additions

Decisions and status: `pipeline/review-2026-11-09/DECISIONS.md` (61 approved items) and `STAGE2-PLAN.md`.

- **Emulator frame**: no camera cutout fill, no rounded-corner masks (`pipeline/tools/emu_up.sh no_decorations`:
  `setprop debug.disable_screen_decorations true` + a SystemUI restart after every boot; the 52 dp status-bar inset
  stays). `record_android.py` checks it before each take and `finish_clip.py verify --status-bar android` on frame 0.
- **Composer hint fade** (every `type` beat on the composer — target `composer.input` or none):
  `EditTextBoldCursor.promoDemoFadeHint(delayMs)` fades "Message" over 100 ms of clip time starting
  `params.hintFadeLag` frames (default 2) after the beat, over the first rolled-in glyphs; `params.hintFade: false`
  opts out. **Before build `and_build_s2_16` it was armed only for beats without a target, and every script names
  `composer.input`: no earlier Android take has the fade.** With a faster roll-in (`params.glyph` 0.30 instead of the
  default 0.42 s per glyph) use `hintFadeLag: 0` (away_message: fade f29–f34 for a beat at f28).
- **Slide transitions**: `ActionBarLayout.startLayoutAnimation` slides a pushed / popped screen over the full width for
  script `slideTransitionMs` (default 400, 0 = the product's 150 ms fade).
- **Looping emoji status**: profile `loopEmojiStatus: true` (`AnimatedEmojiDrawable`: endless repeat and no first-frame
  branch for `CACHE_TYPE_EMOJI_STATUS`); `restartCustomEmoji {frame}` also restarts the chat-list title's status — put
  it inside the lead on the frame that reaches 0 at t = 0; script `stableMaxPixels` lets the start check pass.
- **business_hours**: `ProfileHoursCell` collapses with a 320 ms height animation in the demo (the product drops the
  rows in one frame); `start.scrollOffset` (dp) with `scroll: "infoBlockUnderNavBar"` puts the card below the header's
  fade. Three traps of `ProfileActivity`, all handled behind the demo pin: `settleHeader` runs on every touch-up and
  smooth-scrolls a card that is not exactly under the bar (it swallowed the second click); without a pending scroll
  position `LinearLayoutManager` anchors below the list's top padding (= the whole header), so a cell shrinking above
  the anchor slides the top rows down and opens the header — the cell re-pins the list on every animation frame
  (`promoDemoOnCollapseFrame`); a LinearLayout cell measured EXACTLY at a smaller height re-distributes its rows —
  measure it as expanded, report the animated height, clip in `dispatchDraw`.
- **away_message**: script `listClipBottom` (dp of the content view: the list's clip bounds AND the glass capture end
  there, `ChatActivity.invalidateClipRectForBackgroundAndChatList` / `drawList`). **Use the composer island's top
  edge: 550 dp** in the 603-dp-window layouts (the island spans 550.0–593.7 dp at 3 px/dp). 583 lay inside the island:
  nothing showed in the gaps, but the reply's lines went through the glass, blurred — measure the island's interior
  against a rest frame (0.0 grey levels when right, 10–16 when the list passes behind it).
  `insertAnimation {duration, curve[4]}` (`ChatListItemAnimator` add / move duration and bezier; it also stretches the
  sent bubble's own settle). Command `splitClearChat {duration, pillDelay, pillDuration}` (`PromoDemoSplitClear`): the
  message cells leave sideways as bitmaps and the date pill shrinks away (0 / 0.067 s) while `clearChat` runs; the
  pictures live in the content view's `ViewGroupOverlay`, laid out by hand — **a plain child of the chat's content view
  is placed below the action bar by its `onLayout`** (the first version's pictures stood ~103 dp below their cells).
  `type` `params.glyph` (s per rolled-in glyph, default 0.42) with `stagger` sets when the text is complete
  (0.30 / 0.022 from f28 → complete at f57). `playGreetingSticker` drives the card's sticker even while the card is
  hidden: re-phase it BEFORE the reset (a restart due on clip frame D with frame F shows F + n − D − 1 on frame n), not
  on the visible card. A tap needs t ≥ 0.45 s (f27) or its ring starts before frame 0. Profile `datePillToday`
  (`LocaleController.formatDateChat`: the current day's pill reads "Today"; off for away_message until approved).
- **business_location**: script `zoomTransition {duration, curve[4], dim, fromScale, windowBottom, thumbFade}`
  (`PromoDemoLocationZoom`): `LocationActivity` pushed from a profile's location row grows out of the row's 44 dp map
  thumbnail and shrinks back into it on Back, the profile dimmed under it — `LocationActivity.onCustomTransitionAnimation`
  returns the animator (so neither the product's fade nor `slideTransitionMs` runs for this push / pop) and
  `ActionBarLayout.drawChild` draws the screen's container under a scrim, a rounded clip and a scale about the pin
  (`beforeDrawChild` / `afterDrawChild`; no view property changes). The numbers are the old clip's: 333 ms on
  cubic-bezier(0.35, 0.05, 0, 1), dim 0.295, radius 4 dp → 0; `fromScale` = thumbnail px per screen px of the same map.
  The log gets `zoomTransition` `open start/end`, `close start/end` lines with the real uptime.
- **Hold test** (`Tools/promo-demo/takes.py`, `pipeline/tools/finish_clip.py verify`): an equal frame counts as a hold
  only when both neighbouring steps change some 8×8 block by 6+ grey levels (`FAINT_PEAK`; 3 at first, raised after
  business_hours measured 3.1–4.9 in the ripple's fade); the equal frames inside a press ripple's slow fade-out are
  listed in a `note:` line, not failed.
- **Touch-down frames** (`finish_clip.py verify --taps <taps.json>`, passed by `record_android.py`): the composited tap
  ring lands on T−1 and is held on T, the app answers on T+1; frame T therefore equals T−1 when nothing else moves, and
  the hold test listed it as a hold between the ring's last step and the app's reaction (business_bots f311). With
  `--taps` such a frame is printed in a `note:` line, not failed, when the step before it changed nothing outside the
  ring's box (48 pt around the touch point).
- **A fading placeholder stays on the first line** of a typed text of several lines (`EditTextBoldCursor.drawHint`):
  the hint is centred in a field that has already taken the text's full height, so it dropped to the middle line and was
  cut by the still-growing composer (business_links). Both hint branches hold it: `hintAnimatedDrawable` (only the
  stories' composer calls `useAnimatedTextDrawable()`) and the StaticLayout `hintLayout`, which the chat composer draws
  (`lineY` follows the measured height); the first build (`and_build_s2_20`) had only the former and did nothing for
  business_links — fixed in `and_build_s2_22`.
- **The empty chat's card fades in without an offscreen layer** (`ChatActivity.createEmptyView`: the empty-view
  container's `hasOverlappingRendering()` is false in the demo). Faded through the layer (RecyclerListView's empty-view
  fade, 150 ms alpha + scale after `clearChat`), the card's service background drew lighter and the sticker's 112-dp box
  darker until the alpha reached 1, when the card snapped to its colour (greeting_message f241-f249). Measured with a
  per-frame probe: the container's alpha and scale ran smoothly and the sticker image was loaded throughout.
- **business_links**: profile `businessLinksDemo.website.close {duration, curve}` (`PromoDemoWebClose`,
  `ArticleViewer.Sheet.dismiss` / `animateDismiss`): a link tapped on the page closes the in-app browser the way its own
  close button does instead of minimising it into the bottom tab strip (60 dp that every screen is then laid out
  above — an empty panel under the chat's composer in a top-window take).
- **business_bots**: profile section `bots` (`PromoDemoBotsStage2`): `searchDelay` (clip s; the product's debounce is
  800 ms real), `searchPlaceholder: false` (no spinner / "Chatbot not found" cell), `selectDelay` (the tapped bot is
  selected that much later, under the pushed chat), `headerAttach: false` (no mini paperclip in the chat header's ⋮),
  `hintFade` / `hintFadeLag` for the Chatbots field (TextView's native hint: a bitmap of it fades in the parent's
  overlay).
- **`command starFlight {kind: "pop" | "push", row, track, dir}`** (`PromoDemoStarFlight`, profile_badge): the 3D star
  between the chat header's Premium badge and the row `row`'s, frames and track from the clip folder (`assets/star`,
  `star_flight.json`, rendered on the host by `pipeline/clips/profile_badge/tools/star_flight.py`; the same frames as
  iOS). Starts on the transition's first moving frame (the watched header's ancestors' translation changes), so the
  push's variable wait for the chat's messages does not matter; positions are the badges' rest positions (the
  transition's translations removed).
- **A contact with only a `"chatTheme"` gets a full user** (`PromoDemoSeeder.seedFullUsers`): the chat reads its theme
  from `userFull.theme`; before, such a chat stayed on the default wallpaper (profile_badge's 💜).
- **Press ripples are on in every script** (DECISIONS 5): the key `pressHighlight: false` is gone from all of them; a
  ripple takes ~0.75 s of clip time (it follows the animator scale) and is ~18 grey levels on a white card.
- A start screen with a sticker that never rests needs script `stableMaxPixels` (60000 for a greeting card's sticker),
  or the recorder stops with "the start screen never became still".

- **pm_noforwards (DECISIONS 52, 2026-11-15)**: `removeRestrictedItems` collapses each dusted row into a spacer that
  shrinks to 0 — the spacer must have the row's width: the popup's WRAP_CONTENT LinearLayout sizes itself from its
  non-MATCH_PARENT children once one child is not MATCH_PARENT (`alternativeMaxWidth`), so a 0-wide spacer made the list
  0 px wide and the remaining rows (Reply, Delete) vanished for the whole collapse.
- **saved_tags (DECISIONS 51)**: `savedTags.authorOnMedia` applies in Saved Messages itself (chatMode DEFAULT with the
  self user) — the cell's `isSavedChat` is true only in a saved sub-dialog (MODE_SAVED).
- **no_ads (DECISIONS 53)**: a channel's `wallpaper` is applied too (`PromoDemoSeeder.seedFullChats` saves it with
  `ChatThemeController.saveChatWallpaper(-id, …)`; only groups had it). `PromoDemoMedia` stores a staged file's
  file-path entry under the type `getPathToAttach` asks with (audio / video / document by the document's attributes):
  videos were stored as documents, never found, and a video that had not started playing showed "0 KB / 497.6 KB".
  Seeded reactions get icons from profile `availableReactions` [{emoji, title, path}] (one TGS for every slot).
- **device-setup.sh push (2026-11-15)**: besides `out/`, the host-only take archives `drafts/`, `drafts-*`,
  `android-take*`, `delivered*` stay on the Mac (message_privacy/drafts alone is 763 MB and filled the emulator's
  /data with its run-as copy: INSTALL_FAILED_INSUFFICIENT_STORAGE on 11-15).
- **message_privacy (DECISIONS 50)**: 13.2 shows the stars-balance `AlertDialog` with `DialogNoAnimation` and the
  window manager's dim at once (a one-frame pop in the 5x take). In demo mode `AlertDialog.show()` drops the system dim
  and animates its own (the fullscreen container's background 0 → 60 % black) with the dialog and the balance cloud
  (alpha, scale 0.9 → 1, 220 ms on the animator clock); `dismiss()` first plays it back (180 ms).
- **A full-screen translucent overlay window shifts the whole captured frame ~1 level for single frames** (22, 11-15:
  verify "single-frame glitches" in 2 of 3 takes while the ThanosEffect window was MATCH_PARENT). Size such windows to
  the area that animates (`PromoDemoNoForwards.remove`: the rows' band, 140 dp above and 80 dp below).
- **rich_formatting (DECISIONS 55)**: `RichEditorListView.promoDemoAppend` expands list blocks with `flattenBlocks` (a
  whole `pageBlockList` in one row drew blank) and lays out every appended row (extra layout space); `scroll
  {toEnd: true}` takes the exact distance from the last row (`PromoDemoRichStage2.remainingToEnd`, log `scroll toEnd`)
  instead of LinearLayoutManager's range estimate (overshot ~30 %: a stop at full speed); composer `type`
  `params.maxLines` lifts the 6-line cap before the beat (`PromoDemoRichStage2.composerMaxLines`).
- **emoji_status (DECISIONS 59 / 14 / 6 / 4)**: profile `statusPreviewStatusBar` keeps the status bar while the
  long-press status preview is up (`SelectStatusDurationDialog` without FLAG_FULLSCREEN / SYSTEM_UI_FLAG_FULLSCREEN, a
  light status bar; the content still lays out under the bar). `PromoDemoEmojiStatusStage2`: `statusQuietReset {peers}`
  clears statuses without the swap and makes every chat-list row re-read its status (`DialogsActivity.updateVisibleRows`
  returns while the list is paused, so rows changed by the warm-up behind a chat kept their statuses into the take);
  `statusBurst {peer, where: chatList|members, sizeDp, rate, particles, seed}` = AnimatedStatusView's status-set effect
  (the bundled `custom_emoji_reaction` Lottie + 7 copies of the emoji on AnimatedEmojiEffect's particle law) on the
  60 fps content clock, in the row's list overlay (a pushed screen covers it; the product's copies step per real frame
  and its effect dies after 2.5 s of wall time: 30 frames in a 5x take); `statusReturn {step: cover, tab, peers}` then
  `{step: slide, duration}`: a PixelCopy picture over the window, the start state rebuilt under it, the picture slid off
  to the right on EASE_OUT_QUINT. A status rests on its first frame after two plays (`autoRepeatCount` 2): an emoji whose
  first frame is not its pose needs a static TGS (emoji_status: the supplied static palm, the same file as iOS).

