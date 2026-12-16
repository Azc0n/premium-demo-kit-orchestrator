# Promo demo clips from the real app (offline demo mode)

How the 20 s / 1920×1920 / 60 fps looping clips in the style of the telegram.org blog are made from the
**real** iOS app, with **no network at all**, and how to make the next one for another feature, another
language or another client. The first clip (the Money wallet) lives in `wallet-demo-video/` as a worked
example; the tooling is `tools/promo-demo/`.

The pipeline is four independent stages. Each has one artifact, so a stage can be redone alone:

| Stage | Artifact | Tool |
|---|---|---|
| 1. Offline demo mode in the app | a build that boots straight into a fabricated account | `--wallet-demo` launch flag (`TelegramOfflineDemo`) |
| 2. Scripted take on the simulator | `simulator-take.mp4` (native resolution) | `tools/promo-demo/record.sh` + the simulator MCP taps |
| 3. Timeline | `config.js` (take offset, tap markers, camera, loop seam) | `tools/promo-demo/changes.py` to find the moments |
| 4. Composite | `clip.mp4` | `tools/promo-demo/render.js` (headless Chrome + ffmpeg) |

## 1. Offline demo mode

Launch argument `--wallet-demo` (the name is historical; it is the general offline demo switch,
`TelegramOfflineDemo.isEnabled` in `submodules/TelegramCore/Sources/Network/OfflineNetworkEngine.swift`).
Nothing in it is reachable without the flag.

What it does, in launch order:

1. **Separate data directory.** `AppDelegate` uses `<app group>/telegram-data/wallet-demo/` as the root and
   wipes it on every launch, so each take starts from the same state and the real data is never touched.
   It must live *inside* `telegram-data`: `performAppGroupUpgrades` (run by the app) and the extensions
   prune every other directory of the app group, which silently deleted the first attempt mid-session.
2. **Fabricated authorized account.** `bootstrapOfflineDemoAccount` (`TelegramCore/Sources/Account/OfflineDemoAccount.swift`)
   creates the account record (`createRecord` + `setCurrentId` + `removeAuth`, the same trio `switchToAuthorizedAccount` uses)
   and seeds the Postbox through `accountTransaction` *before* `SharedAccountContext` starts observing records:
   `AuthorizedAccountState` with a fake peer id and master DC 2, the self user, contacts, presences, avatars
   (local JPEG data stored in the media box through `LocalFileMediaResource`), messages, read states,
   chat-list inclusion. No auth key is needed because the network never connects.
3. **No network.** `resolveNetworkEngine` returns `OfflineNetworkEngine`: sessions report themselves connected
   and *accept but never complete* any request (completing them with an error would make `retryRequest`
   spin). `Account.networkState` is pinned to `.online` because `AccountStateManager.isUpdating` only
   turns false after `updates.getDifference`, which never answers — without the pin the title reads
   "Updating…" forever. A side effect worth knowing: the ~40 sync jobs gated on `isUpdating == false` never start.
4. **The feature's own mocks.** The wallet is the model: `WalletContext` keeps the real
   implementation but publishes the state of a `WalletDemoContext` (`submodules/WalletContext/Sources/WalletDemo.swift`)
   instead, and the public operations the screens call (fee estimate, register/prepare/submit transfer,
   user addresses, load more) short-circuit into it. The demo transfer confirms locally after 2.4 s and
   replaces the pending chat bubble with a permanent message (`offlineDemoCompleteTransfer`, reusing the
   same reconciliation the server path uses), so the bubble does not vanish after 90 s.
5. **Quiet UI.** `offlineDemoSuppressTips` pre-sets the one-time notices that would pop up on a fresh install
   (notifications warning badge on Settings, the "hold to record audio" tooltip); `relaunch.sh install`
   pre-grants the photo permission so the attachment menu opens without a system sheet.

### Things seeded data must get right (each one cost a debugging round)

- **Remove the holes.** A fresh Postbox has a chat-list hole and a lazily created history hole per peer;
  offline they never fill and show a permanent spinner. `replaceChatListHole(... hole: nil)` for root and
  archive, `removeHole(peerId:threadId:nil, namespace: Cloud, space: .everywhere, range: 1...Int32.max-1)` for every peer.
- **Cached user data.** A private chat waits for the peer's `CachedUserData.businessIntro` to be `.known`
  before it shows history (`ChatHistoryViewForLocation`, `isPossibleIntroLoaded`). Seed
  `CachedUserData().withUpdatedBusinessIntro(nil)` for every user or the chat spins forever.
- **Message ids** of private chats are global (`globalMessageIdsPeerIdNamespaces`): use one increasing
  counter across all chats. Users need a non-nil `accessHash`, otherwise sending marks messages failed.
- **Keep `appConfiguration` unset** (nothing fetches it): that keeps the permission splash off.
- The wallet needs `WalletConfiguration.isAvailable`, which the demo forces; other server-gated features
  will need their own force in the same style.

### Call translation demo (private calls)

The second feature with its own mocks is live translation in a private call. Opening a contact's
profile and tapping Call runs `PresentationCallManagerImpl.requestDemoCall`, which skips the call
session manager, CallKit and the microphone prompt entirely and publishes a `DemoPresentationCall`
(`submodules/TelegramCallsUI/Sources/DemoPresentationCall.swift`) through the same `currentCallSignal`
the real call uses, so the regular `CallController` and `PrivateCallScreen` present it in the current
design. The call rings, connects after ~4.6 s and then plays a scripted Spanish/English conversation
in a loop (the script is in that file; the contact speaks Spanish, the account English).

What is mocked and where the real implementation would plug in:

- `PresentationCallTranslationHost` (TelegramCallsUI) is the surface the call screen talks to: a
  `CallTranslationState` signal plus the user's choices (translation on/off, source language, record,
  rewind). `CallControllerNodeV2` wires it to the screen only when the call conforms, so a real call
  without the pipeline shows no translate button.
- `CallTranslationState` (CallScreen) is pure rendering input: the captions on screen (with per-word
  reveal while `isFinal` is false; with translation on only the translation is put on screen, so the
  panel reads in English), the detected and chosen languages, the recording start time and the rewind
  offset. The screen renders one "more" button (top-right, SF `ellipsis`, 16pt from the edge like the
  back button), the captions panel above the call buttons, and the recording notices. The menu itself
  is the app's own `ContextController`, built in `CallControllerNodeV2.presentCallMenu` in the iOS
  order — Create Group Call / Record Call / Captions / Enable Translation, with the 24pt
  `Call/Menu*` icons — and opened with `morphsIntoContextMenu`, so on
  iOS 26+ UIKit morphs the glass button into the menu. Captions and translation are separate toggles
  (`isEnabled`, `isTranslating`); translation implies captions. With the panel open the avatar and
  the name move up 36pt and the panel keeps 24pt to the call buttons.
- **Glass.** Every chrome element of the call screen is liquid glass through `GlassBackgroundView`
  (`GlassBackgroundComponent`, with its own pre-iOS 26 fallback), all in the `.clear` tint: the 44pt
  top buttons (back, more; `GlassIconButtonView`), the 56pt call buttons (`ContentOverlayButton`), the
  notice pills and the captions panel. The waves around the avatar are `CallGlassWavesLayer`, a
  `LiquidGlassShapesLayer` driven by the audio level with the chat voice-recording blob's motion. Captions
  stream in with `StreamingTextView`: appended words pop in (blur, rise, scale) over a bitmap masked to
  the text already shown, the same look as a bot's streamed reply.
- The recording tone is the group-call one (`voip_group_recording_started.mp3`) played through
  `AVAudioPlayer`; the "<name> has been notified" notice stands in for the tone the real call plays into
  the outgoing stream for the other party.
- Rewind is DVR-style: each tap on the panel's rewind control moves the caption playhead 15 s back
  while the call runs on; LIVE returns to the present. No audio is replayed in the demo.

### Making a demo for another feature

The account/chat seeding and the network stub are feature-independent; a new feature needs only its mocks:

1. Find the feature's state source (for the wallet it was one class, `WalletContext`; `Explore` agents are
   good at this) and the narrowest public surface the screens call.
2. Add a `<Feature>DemoContext` that publishes scripted state and short-circuits those calls when
   `TelegramOfflineDemo.isEnabled`. Keep the real implementation constructed but unobserved, so nothing
   else in the app changes shape.
3. If the feature is gated by app configuration, force it on in the gate (as `WalletConfiguration.with` does).
4. Seed any extra Postbox data the feature reads (messages with the right media, cached peer data, notices)
   in `bootstrapOfflineDemoAccount`, or from the feature's demo context on first use.
5. Profile data (account name, contacts, their chats) comes from `--demo-profile <file.json>`, so a new
   script usually needs **no rebuild** — see "Launch arguments" below.

### Launch arguments

```
xcrun simctl launch <udid> ph.telegra.Telegraph --wallet-demo \
    [--demo-profile /abs/path/profile.json] [--demo-strings /abs/path/ru.strings] [--demo-language ru]
```

- `--demo-profile`: account, contacts and chats (JSON, see `OfflineDemoProfile.swift`; avatars are an emoji
  on a gradient, rendered at launch, or a photo: `"avatarPath"` is a JPEG/PNG next to the JSON, re-encoded to
  640×640; a contact may also carry a `"username"`). Without it the built-in Alex Mercer / Alicia Torres
  profile is used. `tools/promo-demo/call-translation/profile.json` is the call translation demo's profile
  (the contact is Angelina, @lina, with a photo).
- `--demo-strings` / `--demo-language`: UI language, see "Other languages". The simulator shares the Mac's
  file system, so absolute host paths work; `relaunch.sh` resolves relative ones.

`tools/promo-demo/relaunch.sh [install] [--profile f.json] [--strings f.strings] [--language xx]` wraps
all of it (install = copy the fresh `bazel-bin/Telegram/Telegram.ipa` in, per the CLAUDE.md recipe).

### App Store screenshot profile (`tools/promo-demo/appstore/`)

The third profile seeds everything the seven App Store mockups show (Figma `Ibcmwk25Lav9wcomE9KnNB`,
page iOS, frames "iOS 1 EN" … "iOS 7 EN"): stories, folders, a supergroup with a poll, voice and
sticker messages, a photo album, a secret chat with a timer and a screenshot notice, a profile with
bio / emoji status / blue header / media grid / music, live location, dice, round video, channels
and an Instant View article. `profile.json` is the only input; its assets sit beside it (`avatars/`,
`photos/`, `stickers/`, `emoji/`, `wallpapers/`, `media/`, `dice/`), all exported from the mockups or
generated with the bundled ffmpeg. Launch:

```
tools/promo-demo/relaunch.sh install --profile tools/promo-demo/appstore/profile.json
```

**Profile JSON.** Everything the old profiles had still works (`contacts` with `emoji`/`avatarPath`,
`messages` with `age`); the App Store profile adds, in one file:

| Key | Seeds |
|---|---|
| `premium`, `username`, `walletDemo: false` | the account itself; `walletDemo` keeps the "25 Grams sent" bubble out of the first chat |
| `customEmoji: {name: file.webp\|.tgs}` | custom emoji files (media table, cloud file ids) referenced by name from `emojiStatus`, `profileBackgroundEmoji` and folder `titleEmoji` |
| `dicePack: [7 .tgs]` | the 🎲 sticker pack (`ManagedDiceAnimationNode` reads only the cached pack: rolling animation, then faces 1…6) |
| `mapSnapshotPath` | drawn as every map snapshot; `MKMapSnapshotter` has no tiles offline (`TelegramOfflineDemo.mapSnapshotData`) |
| `storyOrder` | the stories row order (newest first) |
| contact: `verified`, `premium`, `emojiStatus`, `bio`, `music` (`{"type": "audio", "path", "title", "performer", "duration"}` — the header strip; `type` is required by the decoder, a missing one rejects the whole profile and the app falls back to the built-in Alicia/Ben/Nina contacts), `wallpaperPath`, `pinned`, `muted`, `unread`, `stories`, `lastSeen` (`recently`/`justNow`/`online`), `profileColor` (0 red, 1 orange, 2 violet, 3 green, 4 cyan, 5 blue, 6 pink — all seven palettes are seeded), `profileBackgroundEmoji`, `profileGifts: N` (the first N collectibles of the `--qr-assets` manifest, or of the built-in set without it, all pinned, so the header floats them around the avatar — the cover shows up to 12 pinned unique gifts and leaves out the one worn as the status; also sets the cached gift count the Gifts tab is gated on), `statusGift: "PlushPepe-831"` (one of them as the emoji status: the header takes its backdrop colours and pattern, so no `profileColor` is needed; the contact's custom-emoji `emojiStatus` is overridden), `phone: ""` (a hidden number: no phone row), `contact: false` (a user who is not in Contacts) | |
| `savedMessages`, `secretChats` (`contact`, `timer`), `groups` (`memberCount`, `onlineCount`, `members`), `channels` (`verified`, `subscriberCount`, `live`), `folders` (`titleEmoji`, `chats`, `groups`/`channels`/`bots`/`contacts`) | peers of every kind; message authors in groups are `from: "Name"` |
| message `time: "9:41 PM"` / `"21:41[:30]"` | today's local time, instead of `age`; `daysAgo: 1` or `weekday: "Fri"` move it to an earlier day; `replyTo` (index), `reactions`, `views`, `media` |
| `accentColor`, `wallpaperPath` (top level) | the theme preset and the global chat wallpaper, applied by the report demo's loader; chats with their own `wallpaperPath` keep it |
| `media.type` | `photo` (+`ttl` = self-destructing in a secret chat), `album`, `video`, `round`, `voice`, `audio` (title/performer feed the Now Playing bar), `file`, `sticker`, `poll`, `dice`, `liveLocation` (`remaining` seconds at launch, "updated just now"), `call`, `webpage` (+`instantView` = INSTANT VIEW button and a local article), `service` (`joined`, `screenshot`, `timer`, `liveStream` with `text`) |
| `reportDemo.reactions` | reaction icons, seeded by the report demo's loader (`OfflineDemoReportProfile.swift`); without it reaction buttons have counts but no icons |

The full schema is in the header comment of `OfflineDemoProfile.swift`; the model it becomes is
`OfflineDemoProfile` in `OfflineDemoAccount.swift`, and `OfflineDemoSeeder` there is the one place
that knows how each kind of data is written.

What had to be learned to seed it (none of it is a build error):

- **A group's "736 online" is a server count.** For supergroups over 50 members the title asks
  `messages.getOnlines`, which never answers offline, so the header would say "2,503 members" only.
  `_internal_chatOnlineMembers` answers from `TelegramOfflineDemo.onlineMemberCounts` instead.
- **Stories row = three tables.** A peer appears with an unseen ring only with `setStoryItems`, a
  `setPeerStoryState(maxReadId: 0)` *and* its id in `replaceAllStorySubscriptions(key: .filtered)`.
  The "LIVE" badge (stories row and chat-list avatar) is a story whose media is
  `TelegramMediaLiveStream`; it is not the channel's active call.
- **Dice are a sticker pack**, cached under `.dice("🎲")`; no pack, no die. The placeholder TGS in
  `dice/` are generated (plain faces); swap in the real pack when the user supplies it.
- **Secret chats** use `SecretIncoming` (incoming) and `Local` (outgoing) namespaces with
  index-based read states, the `TelegramSecretChat.messageAutoremoveTimeout` field drives the "1m"
  in the input bar, and a photo with `AutoremoveTimeoutMessageAttribute(countdownBeginTime: nil)`
  renders blurred with the static timer. Their chat background is the global one (cached data of a
  secret chat has no wallpaper).
- **Profile header colours come from the server palette** (`peerColorOptions` cache); without it
  every `profileColor` falls back to red. The seed stores one blue option (key 5).
- **Custom emoji** (statuses, folder names, header pattern) resolve through the media table under
  `Namespaces.Media.CloudFile` ids (`storeMediaIfNotPresent`); static WebP is enough.
- **A gift-status profile's header pattern** (the symbols behind the avatar) used to appear in place during the
  expansion from a chat, vanish and only then fly out of the avatar. Three things, all in product code: the
  header's 0.2 s `animateIn` timer elapsed while the screen was prepared off screen, so the cover now holds its
  pattern (`PeerInfoHeaderNode.pendingCoverAnimateIn`) until the expansion lands (`landExpansionCover`, called from
  `PeerInfoExpansionDestination.returnExpansionDestination`) or, for a plain push, the first layout in a window;
  the cover's own layout pass reset the pattern layers' alpha on every update, so it respects the hold
  (`isHeldForAnimateIn`); and a pattern image arriving during the hold no longer fades itself in
  (`updatePatternLayerImages`), while an image arriving after `animateIn` replays the fly-out.
- **The chat list's "+" story button** is `StoriesConfiguration.posting`, read from the app configuration's
  `stories_posting`; offline the configuration stays at its default (`.disabled`) and the button is missing, so
  `StoriesConfiguration.with` answers `.enabled` under `TelegramOfflineDemo.isEnabled` (AccountContext).
- **"Last seen just now"** is `.present(until: now - 1)`: it reads "just now" for 60 s after launch,
  then "N minutes ago", so take that screenshot first.
- **Messages of one second sort by namespace.** A chat orders messages by (timestamp, namespace, id);
  in a secret chat outgoing messages (`Local`) would all sort before incoming ones (`SecretIncoming`)
  of the same second, so the seeder gives every message a timestamp strictly after the previous one.
- **A channel's posts are incoming.** A message without `from` and without `incoming` would be
  seeded as the account's own: read ticks in the chat list, an author signature on every post and no
  unread badge. The seeder marks channel posts incoming.
- **Shared media panes have their own holes.** The profile's Media / Files / Links / Music panes read
  tag-filtered history views, and `removeHole(space: .everywhere)` leaves the per-tag holes of
  `seedConfiguration.messageHoles` in place, so the panes stay "loading" and never appear.
- **A profile's panes wait for the stories cache.** `PeerInfoData` sets `availablePanes = nil` until
  `PeerStoryListContext.state.hasCache` is true, i.e. until an item cache entry
  (`cachedPeerStoryListHeads`, key = peer id + archived flag) exists; the seeder writes one per user,
  empty where the user has no stories (`CachedPeerStoryListHead` was made internal for this). A user
  with stories gets them as the "Posts" pane.
- **Unread badges are stored counts.** The seed reads every message by id and stores the badge count
  separately, so a chat opens without the "Unread Messages" separator; opening a chat still clears
  its badge, so take screen 1 before the chats, or relaunch between screens.
- **Folder badges count chats, the tab badge counts messages.** "Groups 6" needs six groups with an
  unread message, not six unread messages; six small hidden groups (older than the visible rows) do it.
- **Lottie draws the first shape on top**: in the generated dice faces the dots come before the die
  body in `shapes`, or they are hidden behind it.
- **Two mockups disagree** and one profile cannot satisfy both: the chat-list rows of screen 1 show
  the last message of each chat, while screens 3 and 6 end on an earlier bubble (Penelope's row
  reads "Incoming Call", Emma's chat ends on "Bob says hi." and its live location sits one screen
  above the input bar, so scroll a little for screen 6); the folder bar of screen 1 (All, Groups,
  WORK, Bots) and of screen 7 (All Chats, Channels, Groups, Bots) are different folder sets — the
  profile uses screen 1's, with Channels last; the Chats tab badge is the real unread sum; the
  stories row puts a premium contact (Emma) first regardless of `storyOrder`; screens 2 and 4 are
  dark in the mockups (switch the simulator appearance before those two).

### App Store screenshots on the iPhone Duo simulator

App Store Connect takes a separate screenshot set for the iPhone Duo display class: outer display
1398×2034 (or 2034×1398), inner display 2007×2853 (or 2853×2007), PNG/JPEG without alpha. The Duo
simulator (Xcode 27.1, iOS 27.1) exposes both panels as framebuffer ports, so one app state can be
captured on either:

```
xcrun simctl io <udid> enumerate            # "Class: Display" ports: width 1398 = outer, 2007 = inner
xcrun simctl io <udid> screenshot --display=<port UUID> out.png
xcrun devicectl device orientation set --device <udid> landscapeLeft
```

The port UUIDs change on every boot. The inner display renders black until the device is unfolded,
and Xcode 27.1 has no command-line fold control (DeviceHub only), so unfold it by hand first. Taps
through the simulator MCP use the outer display's 466×678 point space while folded. `simctl`
screenshots carry an alpha channel; flatten them (the `shots/` set was flattened to RGB) before
uploading. The App Store profile sets `"qrStudio": false` so the emoji keyboard shows the system
emoji instead of the QR demo's packs.

### Other languages

The app bundles only English strings (`Telegram/BUILD` generates **empty** `Localizable.strings` for the
other `.lproj`s); every other language is a language pack downloaded from the server into
`SharedDataKeys.localizationSettings`. Offline, the demo seeds that entry itself:
`offlineDemoLocalizationSettings(stringsPath:languageCode:)` parses an iOS `.strings` file (the format of
`en.lproj/Localizable.strings`; plural forms as `Key_0/_1/_2/_3_10/_many/_any`) into a `Localization` and
`applyOfflineDemoLocalization` stores it exactly as `downloadAndApplyLocalization` would.

Where to get the file: the iOS export of a language on translations.telegram.org, or a copy of the app's
own `Localizable.strings` with the keys the clip shows translated (a partial file is fine — missing keys
fall back to English). Set the simulator locale to match (`setup_simulator.sh … ru_RU ru`) so dates and
the keyboard follow. RTL languages work the same way (`ar`, `fa`).

Seeded content (names, messages) is per-profile JSON, so one profile per language.

## 2. Recording the take

- Dedicated simulator: `tools/promo-demo/setup_simulator.sh "iPhone 18 Pro" <runtime> en_US en` creates it,
  sets the locale and the blog status bar (9:41, full battery, no carrier) and prints its UDID; export it
  as `DEMO_UDID`. The iPhone 18 Pro simulator exists only on the iOS 27.0 runtime of Xcode 27.1.
  Recording resolution is 1206×2622 (402×874 pt), which is exactly the hole of the iPhone 17 Pro / 18 Pro bezel PNGs.
- Build once (`Make.py … --configuration=debug_sim_arm64`, fake codesigning is enough for the simulator),
  then `relaunch.sh install`. Re-launch between takes: the data directory is recreated, so every take starts identical.
- Drive the UI with the simulator MCP (`control` taps in points) or XcodeBuildMCP; `simctl` cannot tap.
  **Leave 1–1.5 s between taps that trigger a sheet or keyboard animation** — a tap during the animation
  lands on whatever is moving underneath (the first wallet take typed "50" instead of "25" that way).
- `record.sh start take.mp4` / `record.sh stop` around the scripted taps. `simctl recordVideo` has a
  variable frame rate; the compositor resamples to 60 fps, so that is fine. Hold the first and last screen
  for ~2 s: the loop needs identical start and end states.
- For a seamless loop the script must **end where it started**. The wallet clip starts on a chat that
  already contains a "25 Grams sent" bubble; the send in the middle deletes that bubble and produces its
  own, so the final frame equals the first. Design the script around such a fixed point.

## 3. Timeline (`config.js`)

`changes.py take.mp4 [threshold]` prints the seconds where the screen starts changing; a tap is ~0.1 s
before each. Set `offset` (take second shown at t = 0), the `taps` (clip time, x/y in points), `camera`
keyframes and `seam`. Preview a few seconds with `node render.js <clip dir> --preview 2,5.5,12` and look
at `preview_*.png`; iterate until the markers sit on the controls.

Camera: `scale` is relative to the bezel PNG. 1.0 is the blog look (phone cut at the bottom), but it
hides the bottom third of the screen; when the keypad or the attachment bar matters, use ~0.68 (whole
phone) or a keyframed zoom.

## 4. Compositing

`node render.js <clip dir>` renders 1200 PNGs with headless Chrome (one frame per `seek(t)`, so the
output is deterministic) and encodes H.264 (crf 15, yuv420p). Layers, bottom to top: WebGL mesh gradient
(control points on closed orbits with integer multiples of 2π/loop, so frame 0 == frame loop),
the recording inside the bezel's screen hole (rounded by the preset's radius), the bezel PNG, tap
markers, captions. The **seam** cross-fades the last `seam` seconds of the clip into the take frames right
before `offset`; with a scripted fixed point the measured first/last frame difference is ~0.02/255.

Device presets are in `devices.js` (bezel canvas, screen hole, corner radius, px per point); add one with
`measure_bezel.py <png>`, which reads the alpha channel. Bezel PNGs: `~/Documents/PNG Device Bezels`
(iPhone 17 Pro / 18 Pro / Air, Pixel 10 Pro, Galaxy S25; its README has resolutions and the blog/story scale factors).

## Android and other clients

Stages 2–4 are client-agnostic: a take at native resolution + a `devices.js` preset. For Android use
`PLATFORM=android record.sh` (adb `screenrecord`, or scrcpy `--record` for better quality) and the
`pixel10pro` / `galaxys25` presets (taps are given in dp, `ptScale` converts). What has no equivalent yet
is stage 1: Telegram-Android would need its own "no network, fabricated account" switch — the shape is
the same (a `ConnectionsManager` that never connects and reports connected, a seeded `MessagesStorage`,
feature mocks) and the lessons above (holes/placeholders, cached peer data, first-run tips, permissions)
transfer directly.

## Pitfalls that are not visible in the code

- `simctl install` does not replace a bundle with the same build number; `relaunch.sh install` uninstalls first.
- `xcrun simctl privacy grant` kills the running app; grant before launching (the script does).
- `--ui-test` points the app at the **test** servers, which is still network. Test-DC logins
  (99966X numbers, code X×5) returned `PHONE_CODE_INVALID` for this build; the offline mode replaced that approach entirely.
- The first attempt put the demo directory next to `telegram-data`; it was deleted ~1 minute into the
  session by the app-group cleanup, which looked like a wallet error ("Transfer Failed").
- Reading `api_id`/`api_hash` from the build configuration for scripted accounts was refused by the
  session's permission policy; the offline mode needs neither.

### QR code generator demo (Settings ▸ QR code)

The third feature with its own seed is the QR generator (`QrStudioScreen`). Nothing in it is mocked at the
screen level: `OfflineDemoQrStudio.swift` (TelegramCore) writes the server data the screen reads into the
demo Postbox — the animated emoji pack (`ItemCollection.CloudAnimatedEmoji`), installed custom emoji packs
(`CloudEmojiPacks`), the share-theme backdrops cache entry (the Colors tab) and the account's collectible
gifts cache entry (`cachedProfileGifts`, the Gifts tab). The account is premium and has the username
`telegram`, so the code encodes `https://t.me/telegram`.

**Real assets without a rebuild:** `relaunch.sh --qr-assets <dir>` (launch argument `--demo-qr-assets`)
points at a folder with `qr-studio.json` and the TGS files it names — see
`tools/promo-demo/qr-studio/assets-example/`. Sections: `emoji` (the Unicode emoji offered, each a TGS),
`packs` (custom emoji packs), `gifts` (title, number, slug, model TGS, pattern TGS, backdrop colours as
`#rrggbb`: center/edge/pattern/text), `backdrops` (the Colors tab). A missing section keeps the built-in
data. Only TGS (gzipped Lottie, 512×512) works: the screen drops static and video emoji. A real gift's
parts are the sticker documents of its `model` and `pattern` attributes and the colours of its `backdrop`
attribute. Without the argument the built-in set is used: genuine animated emoji bundled in the app plus
four vector animations authored for the demo (`Telegram-iOS/Resources/Demo*Emoji.tgs`, generated by
`tools/promo-demo/qr-studio/make_*_tgs.py`).

**From public links:** `tools/promo-demo/qr-studio/fetch_assets.py <dir> https://t.me/nft/<slug> …` builds
such a folder. A gift page gives the model TGS, the four backdrop colours, the names and the issued count;
its symbol exists there only as a 128×128 WebP, so the script vectorises the alpha mask (marching squares)
into a TGS the pattern layer can tint — for a pixel-exact symbol put the real pattern TGS into the folder
instead. `t.me/addemoji/<name>` pages carry no files; with `BOT_TOKEN` (any @BotFather bot) the script reads
the set through the Bot API (`getStickerSet` + `getFile`, animated emoji only). Verified with
`https://t.me/nft/PlushPepe-831` (phase1-shots/8-gift-from-link-plushpepe.png).

**The demo's own data set** is `tools/promo-demo/qr-studio/assets/` (`relaunch.sh --qr-assets tools/promo-demo/qr-studio/assets`):
the official Animated Emoji set (997 TGS, `t.me/addemoji/RestrictedEmoji` through the Bot API), six real
collectibles (Plush Pepe #831, Resistance Dog #4293, Algorithm Cup #163, Durov's Cap #1704, Neko Helmet #12714,
Jolly Chimp #68652; symbols vectorised from the pages' WebP) and the 80 collectible backdrops in upgrade-list
order (`backdrops80.json`; all 80 with the real centre/edge/pattern/text from t.me/nft gift pages, centre/edge
cross-checked against fragment.com). The same 80 are the built-in
list in `OfflineDemoProfile.swift`. In demo mode the Emoji tab hides the pack strip and the search field
(`QrStudioEmojiTabView.emojiOnly`, gated on `TelegramOfflineDemo.isEnabled`), so only the emoji grid shows.

**Account for the QR clip:** `tools/promo-demo/qr-studio/profile.json` (Alicia, photo `alicia.jpg`, anonymous
number +888 911 922, username `telegram` so the code still encodes `https://t.me/telegram`). In demo mode the
Settings header shows the number only (no `• @username`) and groups a +888 number by three, both in
`PeerInfoHeaderNode` behind `TelegramOfflineDemo.isEnabled`. Launch:
`relaunch.sh install --profile tools/promo-demo/qr-studio/profile.json --qr-assets tools/promo-demo/qr-studio/assets`.
The clip is to be recorded in the dark theme.

**Scripted take (autopilot).** Half-second steps cannot be paced with simulator taps (each MCP call takes
seconds), so with `--demo-qr-script` the QR screen drives itself from `startDemoScriptIfNeeded()`
(`QrStudioScreen.swift`, gated on `TelegramOfflineDemo.isEnabled`): it calls the same handlers the tabs
use (`openTab`, `colorsTab.selected`, `emojiTab.toggle`, `giftsTab.selected`, `dismiss`), scrolls the colour
grid with an eased `contentOffset` animation, and feeds a diagonal drag through `QrStudioPan` so the pattern
flows and springs back exactly as under a finger. Timeline (seconds after the screen appears): Colors 0.9, Fire Engine 1.7, scroll 2.2 (0.4 s), Cyberpunk 2.7, close 3.5, Emoji 4.5, three picks 5.3/5.8/6.3, close 7.1, pattern drag 7.4–8.3, Collectibles 8.4 (opens on Durov's Cap, the first gift in the manifest), Plush Pepe 10.5, close 11.4, pattern drag 11.7–12.6, pill 13.6 (the fee is lifted, the fuse pours in, the code sweeps to the token link, toast), pill again 16.8 (its menu: Reset / Disable Timer / Restore Fee), menu closed 18.6 (a tap aside), save to Photos 20.0 (toast), dismiss 23.0. The colour grid scrolls on a critically damped spring (stiffness 400, damping 40, on the scroll view's bounds); an ease curve read as wooden. Recording a take:
`relaunch.sh install --profile … --qr-assets … --demo-qr-script`, tap Settings, `record.sh start`, tap the
QR button, `record.sh stop` after ~30 s; `tools/promo-demo/qr-studio/clip/config.js` holds the markers
(`offset` = the QR tap in the take − 0.7, `loop` = the close + 1 s − `offset`). In demo mode Settings also hides the status/colour/photo block.

**Paid messages (2026-10-25).** The clip's account charges 400 Stars per message from non-contacts
(`"paidMessages": 400` in the profile → `OfflineDemoProfile.paidMessageStars` → the `GlobalPrivacySettings`
preferences entry, which `account.updateGlobalPrivacySettings` would otherwise never deliver offline), so the
generator shows its "remove fee" pill. The pill's token requests are answered locally
(`offlineDemoNoPaidMessagesToken`, hooked into `_internal_exportNoPaidMessagesToken`): a fresh
`https://t.me/<username>?free=<token>` each time, after a 0.35 s round trip, so the code sweeps to the new matrix as
it does online; a temporary token expires in 60 s — the pill's default fuse (`QrStudioCodeState.lifetime`), chosen so
the fuse visibly burns within a clip, not a statement about the server's lifetime. `QrStudioCodePillView.demoTap()`
is the autopilot's finger on the pill (press, release, then the same branch as a real tap: lift the fee while paid,
open the menu while free); the menu is closed through the kept `ContextController` (`demoDismissCodeMenu`), which is
what a tap beside it does.

**iPhone Duo cuts (2026-10-25).** The same take recorded on the Duo simulator's two panels:
`qr-studio/clip-duo-outer/` (folded cover screen, 466×678 pt, 1398×2034) and `qr-studio/clip-duo-inner/` (unfolded
portrait, 669×951 pt, 2007×2853). `record.sh` takes `DEMO_DISPLAY=<port UUID>` (from `simctl io <udid> enumerate`,
width 1398 = outer, 2007 = inner; the UUIDs change on every boot) and passes it to `recordVideo --display`. What has
no command line is the fold: `simctl`/`devicectl` cannot unfold (devicectl only *monitors* the hinge angle;
SpringBoard's `SBDisplayToolService`, which can swap displays and replay hinge samples, refuses unauthorized clients),
and powering a panel off with `simctl io screenConfig` only blanks both panels until a reboot. So the inner take needs
the device unfolded and turned to portrait by hand in DeviceHub; `devicectl device orientation set` alone leaves the
unfolded device in the two-column landscape layout. The simulator MCP's taps land in whichever panel is active
(466×678 pt folded, 669×951 pt unfolded). The Duo simulator shows a system "Apple Account Verification" alert on
boot; dismiss it with Not Now before recording.

**The inner panel cannot be captured smoothly.** Every capture of the 2007×2853 panel stalls for 100–300 ms a
couple of times a second: 22–26 such gaps in a 25 s take, about 4 s of frozen picture, even on a static screen
(~100 ms every 2 s; the glass sheets stretch it to 250 ms). Measured and ruled out: the app (its main thread is
94 % idle under `sample`), the codec (HEVC is the same), the mask policy, the host load (the other simulator shut
down, DeviceHub hidden), the capture path (`devicectl device capture screen-record` has the same gaps and
`screenConfig geometry` offers no 2x or even-sized mode; the file comes out 2006×2852, i.e. the odd panel is
cropped per frame), and quitting DeviceHub, which simply shuts the device down (booted headless it is folded
again). The cover panel (1398×2034) and the 18 Pro record without a single gap. Filling the gaps with
VideoToolbox's frame-rate conversion (`VTFrameRateConversionConfiguration`) was tried and rejected: where a gap
swallows a transition the processor dissolves instead of moving, and the user found the result worse than the
stalls. The inner clip ships as recorded. Measure a take's gaps before trusting it: ffmpeg `showinfo`
timestamps, gaps > 34 ms. The raw inner file carries a 180° display matrix (the panel is stored rotated); ffmpeg
applies it, a custom reader must.

### Gift deletion demo (`tools/promo-demo/gift-delete/`)

My Profile scrolled to the Gifts tab, a tap on a regular gift, its sheet's "…" → Delete Gift → Delete, and the
card dissolves into dust on the profile as a deleted message does. The clip is `gift-delete/clip/telegram-gift-delete.mp4`
(11.8 s). It uses the QR demo's profile and assets, launched with `--demo-gift-delete-script`: the host cues the
opening beat (`xcrun simctl spawn <udid> notifyutil -p ph.telegra.demo.giftsPlayOnce` → every card plays its model
once, `GiftsListView.demoPlayAllOnce`), a simulator MCP tap opens the gift (with DeviceHub closed taps land within
~0.2 s; with its device window streaming they arrived up to 9 s late), and the sheet drives itself from there —
"…" 1.15 s after it appears (`GiftViewScreen.demoOpenMore`, set by the component's `makeState`), Delete Gift 1 s
after the menu, Delete 0.7 s after the alert — half the pace of hand taps. While the menu is up the "…" capsule is
hidden (it showed through the clear-glass menu) and comes back on dismissal.

What was needed, none of it a build error:

- **Regular gifts on the profile.** `qr-studio.json` gained `"plainGifts": [{"title", "file", "stars"}]`
  (`OfflineDemoQrStudioData.PlainGift`): seeded after the collectibles as `StarGift.Gift` with `availability: nil`,
  which is what makes a gift deletable (`GiftViewScreen.canDeleteGift`), sent by the first contact.
- **The Gifts tab is gated on the cached count.** `PeerInfoData` shows the tab only for
  `CachedUserData.starGiftsCount > 0`, which the server's full-user answer would set, so the seed sets it on the
  account's cached data; the QR screen never needed it because it reads the gifts context directly.
- **`ProfileGiftsContext.reload()` is a no-op offline.** My Profile calls it on open; it empties the context's
  list and waits for the server *without pushing state*, so the UI kept the cached eight gifts while the model was
  empty, and the deletion then published the empty model: every card vanished. Guarded on `TelegramOfflineDemo.isEnabled`
  in both `reload()` implementations in `StarGifts.swift`.
- **The dust itself is new** (a product change, not demo-gated): `GiftViewScreen.giftDeleted` tells the presenting
  `GiftsListView` the reference right before the context drops it, the removal pass snapshots the card and hands it
  to a `DustEffectLayer` over the visible list instead of the scale-and-fade, the remaining cards glide into the gap
  on a spring (`.spring(duration: 0.9)` while a dust removal is pending — a 0.55 s spring settled in ~0.3 s and
  read as a jump at normal speed; `.easeInOut(0.25)` otherwise). One card still jumped: UIKit derives `frame`
  from position and bounds, so a card in the first column reads back as x = 16.000000000000007 for a frame set to
  16.0, and `ComponentTransition.setFrame` skips a frame only on an exact match — the immediate relayout that follows
  every state update rewrote that card's frame and removed its in-flight animation. The list now skips an immediate
  `setFrame` for a card within 0.001 pt of its target (pixel-snapping the frames does not help: the mismatch is in the
  read-back, not the write), and the
  deletion waits 0.4 s for the sheet to dismiss. The sheet's "…" menu now morphs out of its glass capsule (iOS 26
  liquid morph: the reference view is `GlassControlGroupComponent.View.capsuleView` with `morphsIntoContextMenu`,
  the items clear glass), and "Gift Deleted" is the QR generator's glass toast (`GlassToastController` gained a
  `.center(offset:)` placement) 70 pt below the middle of the screen, 0.5 s after the deletion, with the dust. The plain gift is seeded second in the
  list so that collectibles surround it. Two things cost a cycle each: the snapshot must be a standard-range
  8-bit image — `UIGraphicsImageRendererFormat.preferred()` gives a 16-bit extended-range one on a P3 screen and
  `DustEffectLayer.addItem` silently drops an item whose Metal texture fails to load — and the layer is added inside a
  transaction with actions enabled, because `SimpleLayer.isInHierarchy`, which gates the dust animation, is learnt
  from the `kCAOnOrderIn` action.

**Screen-only output.** `screenOnly: true` in `config.js` makes `render.js` emit just the phone screen (no mesh background, no bezel; taps and the seam stay), which is what the QR generator clip ships as (`telegram-qr-studio-screen.mp4`).

**Sheet close and the card.** `animateSheetProgress` applies the card's final model values and adds the
keyframes that lead there inside one explicit `CATransaction`. Before 2026-10-20 the model went through its own
transaction first; when that was the first transaction of a run-loop pass it was flushed to the render server on
its own and the keyframes arrived a frame later, so the card was drawn at its lowered position for one frame
before animating from the top (seen on the emoji and gifts closes in the demo takes). `record.sh stop` now also
re-times the take to a constant 60 fps (`take.mp4`; the raw recording is `take-raw.mp4`).

**Mesh background that follows the screen.** `tools/promo-demo/mesh_palette.py <clip>` samples the average colour
of the band above the QR card per clip frame (offset/loop/fps from `config.js`), smoothed by a critically damped
second-order filter so a one-frame colour change on screen reaches the background over ~1 s (`TRANSITION`), into
`mesh-palette.json`; `render.js <clip> --config mesh-config.js` with `meshOnly: true` and
`meshPalette: 'mesh-palette.json'` renders just the 1920×1920 mesh (60 fps, same length as the clip) whose six
colours keep their roles (tints, hue neighbours, one saturated anchor) but are pulled toward the screen colour
(blended in continuously with the screen's saturation, so a black backdrop keeps the pastel palette and nothing flips),
so the background turns red on Fire Engine and violet on Cyberpunk and Plush Pepe. Output `mesh-1920.mp4`, for
compositing in After Effects together with the bare screen clip.

**Press feedback in the scripted take.** The autopilot does not call handlers directly any more; it taps the way a
finger does: `QrStudioGlassButtonView.demoTap()` and `QrStudioSheetView.demoTapTab(_:)` play the glass press through
`GlassBackgroundView.simulatePress(at:hold:completion:)` (a `TouchEffect` lift under the touch point, 0.12 s, then
the action), and `QrStudioEmojiTabView.demoTap(item:)` shrinks the emoji cell to 0.7 and springs it back exactly as
`EmojiPagerContentComponent` does on a tap. `GlassBackgroundView` now keeps its highlight recognizer on native glass
too (so `simulatePress` works there), but for real touches it stays enabled only with the legacy glass: the native
`UIGlassEffect` is interactive by itself.

### Report-a-message demo (`tools/promo-demo/report/`)

Long-press a channel post → Report → Illegal goods → Other goods → comment → Send Report → the
"Telegram moderators will study your report" toast. The screens are the app's own (`ContentReportScreen`,
the chat's context menu); what the demo supplies is in `OfflineDemoReportDemo.swift` (TelegramCore) and
`OfflineDemoReportProfile.swift` (TelegramUI):

- **`"reportDemo"`** in the profile JSON (schema in the TelegramUI file's header): a broadcast channel the
  account is a member of (title, username, `subscribers`, avatar as a photo or emoji/colors,
  `directMessages: true` sets `hasMonoforum` so the bottom bar shows the message button next to Mute), one
  photo post (caption, `views`, `time` "09:41" today, builtin `reactions` with counts) and a sticker message
  (TGS or WebP, `delay` seconds after the post, its own `views`). Keep every `time`/`delay` at or before the
  status bar's 9:41. Channel message ids are per channel, so they do not touch the global counter.
- **`"reactionPack"`** + **`"reactions"`**: the bar of the context menu offers the listed emoji in order and
  the count pills draw them. The bar renders only animated TGS (`ReactionNode` waits for an appear animation
  to complete; a static WebP never completes and stays invisible), and each reaction has one TGS per role as
  the server's set does. `reactionPack` points at the designers' pack folder (one folder per emoji, name
  starting with the emoji); the loader picks the roles by file name: "Появление" → appear, "Подергивание" →
  select (idle in the bar), "Реакция MINI" → center (the pill), "Нажатие" → activate, "SUPER" → effect and
  around, the plain emoji TGS → static icon. Both the `AvailableReactions` cache entry and the
  `CloudTopReactions` list are seeded, or the bar is empty. An entry `{"emoji", "path"}` uses one file for
  every role; a bare emoji without a pack renders a system-font WebP (pills only).
- **`"accentColor"`** at the top level (`purple`, `pink`, `green`, `mint`): the day theme's colour preset,
  applied like Appearance ▸ Color. The preset's pattern is a server file, so offline only its gradient shows.
- The mocked `messages.report` answer (`offlineDemoReportContent`) is a fixed options tree; a leaf asks for a
  comment and a comment reports after 0.5 s. 👮 and 🚓 are the bundled `Cop.tgs` / `PoliceCar.tgs`.
- Demo mode stores an empty "en" localization pack (`offlineDemoDefaultLocalizationSettings`): without one
  `defaultPresentationStrings` has no grouping separator ("45394 subscribers"). With it the subtitle is the
  production path, `Conversation_StatusSubscribers(memberCount)` → "45,394 subscribers".

The report success toast is now the glass toast (`submodules/TelegramUI/Components/GlassToast`,
`GlassToastController` presented `in: .current` like `UndoOverlayController`, placed above the layout's
input insets): the QR studio's lens motion (`QrStudioToastView`) generalized with a full-colour Lottie icon.

Recording: Xcode 27 has no `Simulator.app` (DeviceHub), the device runs headless and "Connect Hardware
Keyboard" has no effect, so the launch argument **`--demo-no-keyboard`** (`TextFieldComponent`: every text
field takes an empty input view) keeps the software keyboard out of the take while the simulator MCP types
the comment with key events — or, better, **`--demo-report-comment "<text>"`** makes the comment page type
the text itself (48 ms per character with the field's spring animation, 0.5 s after the page appears) and
send the report 0.5 s later, so the take needs no typing or Send tap and its timing is deterministic. The
report toast holds 2.2 s. The comment does not type character by character: the text is set at once and a
demo overlay flies every glyph in from below-right while un-blurring, 30 ms apart (the look of the 2024 clip;
`DemoTypewriterView`, snippets of one bitmap of the line so the glyphs match the field pixel for pixel).
**Sticker loop:** chat stickers stop whenever the chat loses focus to the context menu or a sheet
(`disableStickerAnimations`), so the unicorn's phase would never match at the loop point. With
`--demo-report-comment`, `ChatMessageAnimatedStickerItemNode` keeps playing regardless of focus (the menu's blur
is a live `UIVisualEffectView`, so the sticker stays visible behind it), and the clip is cut to exactly 12.0 s,
four of the sticker's 3 s loops: frame 720 then equals frame 0. Check it with the sticker-region difference
between the take at `start` and `start + 12.0` (the last frame of the clip is one frame earlier, so comparing
first and last frames of the output always shows one frame of motion). Restarting the sticker instead (a
notification after the toast) looked like a jerk at the seam and was dropped.
Without the keyboard the sheet is taller: Send Report sits at y≈811 pt. Other
profile knobs used for the mockup's layout: `post.photoAspectRatio` (centre-crop, 1.5 keeps the "Today"
badge clear of the card with the full-size sticker) and `sticker.asEmoji` (an animated-emoji text message
at the smaller emoji size instead of a sticker). Drive with ~1.5 s between sheet pushes; trim the take at
the end frame that best matches the start frame; `config.js` carries the tap times.

The delivered clip is recorded with `--strings tools/promo-demo/report/en.strings`: the 2024 toast wording
"Telegram moderators will review\nyour report. Thank you!" (the explicit line break balances the two lines;
`GlassToastView` hugs the longer line and sets the text in medium weight).

### Money card stickers demo (`tools/promo-demo/wallet-stickers/`)

Settings ▸ Money ▸ Collectibles: hold the first gift ▸ Apply Color (the card takes its backdrop and the gift
lands on it), then drag the other five gifts onto the card as stickers. The new wallet (`WalletContextImpl`,
an actor talking to the server and toncenter) has its own offline branch, `WalletOfflineDemo.swift`:

- `WalletContext.init` wires no server state, card, transfer or TON Connect signals in demo mode; it waits for
  `TelegramOfflineDemo.walletGiftsSignal` and publishes a `.wallet` phase with `TelegramOfflineDemo.walletBalance`
  (`"walletBalance": 420.69` in the profile, in Grams), the account's seeded collectible gifts as NFTs carrying
  their `StarGift.UniqueGift` (so the grid and the stickers render from local TGS, no web files), and a fixed
  Gram/USD rate. The gifts are the QR generator's (`--demo-qr-assets tools/promo-demo/qr-studio/assets`), collected
  in `seedOfflineDemoQrStudio`; the card holder name is the account's first name.
- `canUseNetworkRuntime` and the toncenter streaming demand are false in demo mode. Streaming matters: it is plain
  URLSession, not MTProto, so on a simulator with internet it would really connect.
- Card sticker edits stay local (`scheduleCardStickerSave` and `refreshCard` return early).
- `WalletConfiguration.with` forces `isAvailable` and lists every seeded gift's collection in
  `cardBackgroundGiftCollections`; without that Apply Color is missing from the menu.
- `offlineDemoSuppressTips` sets the Gram tooltip and the card-stickers tutorial notices.

Recording notes, all measured on the simulator:

- The sticker gesture claims a touch on a grid gift after 0.25 s (0.3 s on a card sticker) and opens the gift's
  menu at that moment; moving sooner fails it and scrolls the page. With **two fingers** the menu is dismissed
  in the same pass that claims the gift, but its dismissal is animated, so it still flashed for a few frames
  (and with one finger until the finger moves 8 pt). Demo mode therefore defers the menu by 0.2 s after a grid
  gift is claimed and skips it if the gift has moved (`WalletGiftStickerCoordinator.beginTouch`); a long press
  still opens it. Two fingers also set scale (finger distance) and rotation (finger angle) during the drag, so every drag
  in the take is a two-finger `touch2_path` (`wallet-stickers/gestures.py`).
- A manual drop lands exactly under the finger midpoint with the drag's scale and angle; the solver only picks a
  spot for Apply Color / Add to Card, and on an empty card that spot is nearly fixed (60 % / 68 % of the card).
- Stacking is placement order: the last placed sticker is on top, and re-grabbing a card sticker raises it. So
  the eggs go on before Pepe is moved onto them.
- Scale is clamped to 0.38–1.1 of the default size (`CardSticker.minimumScale/maximumScale`, also enforced by
  `CardSticker.validated`). The take reproduces a Figma mockup in which the eyes and eggs are a quarter of
  Pepe's size, so demo mode lowers the minimum to 0.24; `wallet-stickers/gestures.py` converts the mockup's
  layer centres, sizes and rotations into card coordinates.
- Grid gifts animate once, when their tile is created. In demo mode
  `xcrun simctl spawn <udid> notifyutil -p ph.telegra.demo.playGifts` replays them all
  (`WalletCollectiblesGridView`), so a take can open on the animations after the navigation is done.
- The balance diamond responds to a press at once: holding grows it, a fast horizontal flick on release spins it.

## 13.2 port notes (2026-11-03)

The demo mode was ported from the 13.1 export (`~/Developer/telegram-ios-master`, git-less) into this 13.2 tree by a
three-way merge against the gitlab commit the export came from (`1dd3e7f4`, 2026-10-20): 50 touched files plus the demo-only
sources (`OfflineDemo*.swift`, `OfflineNetworkEngine.swift`, `WalletOfflineDemo.swift`, `GlassToast/`), the
`Demo*Emoji.tgs` resources and `tools/promo-demo/`. Unrelated 13.1 work (news feed, API schema, tests) was not brought
over. Only one adaptation was needed: 13.2 has no `LottieSettings` module, so `GlassToast` and `GiftViewScreen` lost the
`lottieSettings` plumbing. `debug_sim_arm64` builds clean (PostboxImportCheck untouched) and `--wallet-demo
--demo-profile tools/promo-demo/appstore/profile.json` boots to the seeded chat list on an iPhone 18 Pro / iOS 27.0
simulator ("iPhone 18 Pro Paywall"). Not yet exercised in 13.2: the QR, quote, gift-delete and report autopilots, the
wallet demo. Visible 13.2 differences: the tab bar is Calls / Chats / Settings (Contacts moved into Settings).
The fake-codesigning profiles were re-signed to 2036 (`tools/promo-demo/resign_fake_profiles.py`).

## Generic script autopilot (`--demo-script`, 2026-11-03)

The Premium paywall clips are data files: one `script.json` per clip (schema:
`$PW/pipeline/docs/script-schema.md`, shared with the Android autopilot) that
the app plays by itself in the offline demo mode, on the real screens, with fabricated touches that go through the
real gesture recognizers. The quote-replies autopilot (`OfflineDemoQuoteAutopilot.swift`) stays as the model of the
control-specific fallbacks (roll-in typing, selection knobs); everything else is generic. Four files in
`submodules/TelegramUI/Sources/`, all inert without `--wallet-demo --demo-script`:

| File | What |
|---|---|
| `OfflineDemoScript.swift` | the `Decodable` model of the schema (`feature, region, duration, theme, language, start {screen, peer, folder, scroll, path}, lead, tail, warmup, beats[…]`), loaded from `--demo-script`; `--demo-script-out` is the output directory |
| `OfflineDemoTouch.swift` | `OfflineDemoSyntheticTouch` (a real `UITouch` through `UIApplication.sendEvent`, see below) and `OfflineDemoFinger` (a finger's down / moves / up on the clock) |
| `OfflineDemoTargets.swift` | the dotted target names → a live view and its frame in its window |
| `OfflineDemoScriptRunner.swift` | the start-state navigation, the warm-up and its reset, the display-link clock, the beats, the log and `taps.json`, the effect and command registries |

### Launch

```
xcrun simctl launch <udid> ph.telegra.Telegraph --wallet-demo --demo-profile <abs profile.json> \
    --demo-script <abs script.json> --demo-script-out <abs dir> [--demo-strings xx.strings --demo-language xx]
```

`ApplicationContext` starts `OfflineDemoScriptRunner` once the root tabs exist. The runner waits for the chat list,
navigates to `start` (without animation), and then:

1. with `"warmup": true`, plays every beat once, unrecorded, at the script's own timing (the first menu, sheet and
   send of a process pay for loading and drop frames), then resets: overlays dismissed, every message the session
   sent in the chats it touched deleted (`offlineDemoDeleteSessionMessages`: `Local` ids and cloud ids ≥ 1 000 000, the
   ones `offlineDemoConfirmSentMessages` gives), their composer state cleared (`ChatInterfaceState.update`), the stack
   popped to the root, the start state navigated to again. What a reset cannot undo: a chat opened in the warm-up is
   read (its unread badge is gone) — use `"warmup": false` when a badge must show;
2. logs the start geometry and `positioned {"wall", "lead", "duration", "tail", …}`;
3. waits for the recorder: the Darwin notification `ph.telegra.demo.scriptGo` (`xcrun simctl spawn <udid> notifyutil
   -p ph.telegra.demo.scriptGo`, sent by the wrapper once `recordVideo` runs), or 10 s; logs `go`;
4. waits `lead`, then plays the beats on a 60 Hz `CADisplayLink` clock: each fires on the first frame at or after its
   `t` (clip seconds; t = 0 is `go` + `lead`, the clip's first frame). A finger beat's target is resolved one frame
   early and cached, so the resolution's cost (a hierarchy walk, up to a few ms) never delays the touch; `actual`
   is taken right before the touch-down event is sent. `DispatchQueue.asyncAfter` is never used for a beat (≈10 %
   leeway → drift). Measured on the engine test clip (debug build): every beat within +1 ms of its schedule
   (0.06 frame), the touch handled in 2.5–7 ms;
5. at `duration + tail` (or 0.5 s after the last beat if later) logs the end geometry, writes `taps.json`, logs `done`.

A target that does not resolve, an unknown action, effect or command, or a start state that cannot be reached logs
`error: …` and ends the take at once (`done` follows, so the recorder stops; the wrapper fails on the `error:` line).

### Touch synthesis (the private API, verified on iOS 27.0)

`OfflineDemoSyntheticTouch` fabricates a `UITouch` the way KIF does and sends it as the only touch of the process's
own `UITouchesEvent` (`-[UIApplication _touchesEvent]`) through `UIApplication.sendEvent`, so UIKit treats it as a
touch from the screen: `UIControl` highlight and `.touchUpInside`, `UITapGestureRecognizer`, `ContextGesture` (the
long-press menu), `UIScrollView` pans, selection knobs. The private setters are called through their `IMP`s
(`class_getMethodImplementation` + `unsafeBitCast` to a `@convention(c)` function), which needs no Objective-C shim.
Present on the iOS 27.0 simulator (Xcode 27.1; probed with a standalone app, then with the engine test clip):

| Selector | Role |
|---|---|
| `setWindow:`, `setView:` (the window's `hitTest` at the point), `setPhase:`, `setTapCount:`, `setTimestamp:` | the public-looking setters |
| `_setLocationInWindow:resetPrevious:` | the location; `resetPrevious: YES` on the down, `NO` on moves (pan velocity) |
| `_setIsFirstTouchForView:`, `_setPathIndex:` (1), `_setPathIdentity:` (2), `_setType:` (0, direct), `_setSenderID:` (`0x0acefade00000002`) | what KIF sets for iOS 13+ |
| `UITouchesEvent`: `_clearTouches`, `_addTouch:forDelayedDelivery:`, `_setTimestamp:` | the event |

Gone in iOS 27: `setGestureView:`, `_setPreviousLocationInWindow:`, and KIF's lower-case `_setHidEvent:`
(`_setHIDEvent:` exists but no HID event is needed: taps, long presses, buttons and drags all work without one).
A missing selector is skipped and listed in the `positioned` line's `missingSelectors`, so check that first when a
beat does nothing.

Timing of one touch on the clock: a `tap` is down at `t` and up 0.08 s later (5 frames); a `longPress` is down at
`t` and up after `hold` (the `ContextGesture` begins at 0.12 s, activates at ≈0.32 s, and the menu takes the lift as
on a device); a `drag` is down at `t`, moves every frame from `from` to `to` over `duration` along `easing`
(`easeInOut` default, `linear`, `easeIn`, `easeOut`; the eased end speed is zero, so a list is left where the finger
stops, no fling), and lifts 0.05 s after the last move.

### Targets (`OfflineDemoTargets`)

Resolved on the main thread when the beat fires, in any window (the keyboard window first, where global overlays
live while the keyboard is up, then the scene's windows by level, each walked topmost view first). The app's own
classes first; a generic walk of the accessibility labels the screens set (also what VoiceOver reads) is the
fallback for every family, and the whole resolution for `sheet.*`, `alert.*`, `tabBar.*` and unknown families.

| Family | Resolved from |
|---|---|
| `chatList.row:<title>` | `ChatListControllerImpl.demoChatListNode` → `ChatListItemNode` by `titleNode.currentText` or the peer's name (exact, then prefix); the row must be hit-testable (not under the header) |
| `chatList.folder:<name>` | `demoFolderTabsView` (the `HorizontalTabsComponent` strip) → its accessibility elements by title; `All` also matches "All Chats" |
| `chatList.newMessage`, `chatList.search` | the header's `rightButtonViews["compose"]`; `searchContentNode.placeholderNode` |
| `chat.message[n]`, `chat.message:<text prefix>` | the current `ChatControllerImpl`'s `historyNode.forEachVisibleMessageItemNode`, sorted newest first (`[0]` = the newest *visible* message); frame = `contentFrame()` (the bubble) clipped to the band between the navigation bar and the composer |
| `chat.message[n].reactionButton:<emoji>` | `targetReactionView(value: .builtin(emoji))` → its `ReactionButtonAsyncNode` |
| `composer.input/send/attach/sticker/emoji/mic` | `ChatTextInputPanelNode`: `textInputNodeClippingContainer`, `sendActionButtons.sendButton` (only while shown), `attachmentButton`, `frameForStickersButton()` / `frameForEmojiButton()`, `micButton` |
| `contextMenu.item:<title>` | `ContextControllerActionsListActionItemNode` (the glass menu rows; `accessibilityLabel` = the item's text) in any window, then any labelled element |
| `reactions.item:<emoji>`, `reactions.expand` | `ReactionNode` by label (the emoji), the `ReactionContextNode`'s "Show All" element |
| `nav.back`, `nav.title`, `nav.button:<label>`, `nav.avatar` | the top screen's `NavigationBarNode` (`backButtonFrame(in:)`, `titleView`, `rightButtonView(for:)`) or the chat list's `NavigationBarComponent.View`; labels ("Back", "Close", the bar items' titles, "Open Profile") as the fallback |
| `profile.row:<title>[.chevron|.value]`, `settings.row:<title>` | `PeerInfoScreenDemoRow` (a public protocol the disclosure, labeled-value, action and switch row nodes adopt: the title and the part frames), then any `AccessibilityAreaNode`-labelled row (ItemListUI rows included); `.chevron`/`.value` without a known node are approximated at the row's right |
| `profile.tab:<name>`, `profile.action:<label>`, `profile.avatar` | the pane tabs' accessibility elements; the header buttons' labels ("Message", "Call", …); `PeerInfoScreenImpl.demoAvatarView` |
| `sheet.button:<label>`, `sheet.row:<title>`, `alert.button:<label>`, `tabBar.item:<title>` | the label walk over all windows: `ButtonComponent`, `SolidRoundedButtonNode` (trailing space trimmed), `ActionSheetButtonNode`, `AlertActionComponent`, `TextAlertContentActionNode`, tab bar items |
| `x,y`, `[x, y]`, `{"x":…,"y":…}` | a point of the full 402×874 pt screen, in the main window |

Label matching is case-insensitive with collapsed whitespace: an exact match beats a prefix match, an accessibility
element beats a plain labelled view, and the topmost of equals wins. `keyboard.key:` is refused (no keyboard in a take).

**Adding a target.** Prefer a label: a screen that sets `accessibilityLabel` on its control is already reachable by
`<anything>.<element>:<label>`. For a control without one, add a demo-only accessor on the screen behind
`TelegramOfflineDemo.isEnabled` (as `ChatListControllerImpl.demoChatListNode`, `PeerInfoScreenImpl.demoAvatarView`,
the `PeerInfoScreenDemoRow` conformances) and a case in the family's `resolve…` function of `OfflineDemoTargets`.

### Actions, effects, commands

`tap`, `longPress` (`hold`), `drag` (`from`, `to`, `duration`, `easing`), `scroll` (`target`: `chat.history`,
`chatList`, `profile`/`settings` or any target; `by` pt, + down; `duration`; a programmatic eased scroll of the
list's own scroll view — a `ListView`'s `scroller`, otherwise the largest scroll view under the target; best effort,
a `drag` is the finger's way), `type` (`text`, `rollIn` default true, `stagger` default 0.042: the text is set into
the composer at once and `OfflineDemoRollInTextView` rolls the glyphs in; the composer stays unfocused, no keyboard —
`ChatControllerNode.ensureInputViewFocused` is a no-op while a script runs, which covers the reply, quote and
mention paths), `open` (`screen`: `chatList` (+`folder`),
`chat` (+`peer`), `profile` (+`peer`), `myProfile`, `settings` (+`params.path`: row titles tapped one after another),
`params.scroll`, `params.animated`), `back` (a real tap on `nav.back`, unrecorded unless `"hidden": false`; a pop or
dismiss when there is no back button), `wait`, `effect` (`name`, `params`, `until`), `command` (`name`, `params`), `end`.

Registries in `OfflineDemoScriptRunner`: `effects` (`none` built in) and `commands`: `confirmSentMessages` (every
pending outgoing message on screen → sent, in place), `setNetworkOnline` (`params.online`: the pinned network state,
`TelegramOfflineDemo.networkOnline`, so the title can read "Connecting…"), `logGeometry` (`params.label`),
`dismissOverlays`, `folderTagsGeometry` (`params.tag`; `OfflineDemoFolderTagsGeometry.swift`: one line
`folderTagsGeometry {"event":"geometry","tag":…,"folderTags":{…}}` with the status bar, the header band, the folder
tab strip, every tab's label rect with its folder colour, every tag pill of every visible row and the rows, in pt and
px — the input of `pipeline/tools/spotlight.py`, the folder_tags clip's post-production spotlight; the same shape as
the Android autopilot's geometry line). Add one with `OfflineDemoScriptRunner.effects["dimHighlight"] = { runner, params, until in … }`
(from any demo file; `runner.targets`, `runner.now`, `runner.log(_:)` are available).

### The log and `taps.json`

`<out>/autopilot.log`, one line per event (the warm-up's lines are prefixed `warmup `), also in the system log as
`ScriptDemo: …`:

```
script _engine_test loaded: 8 beats, duration 9.5, lead 0.5, tail 0.5, warmup true; start chatList All; out …
geometry start: top=ChatListControllerImpl stack=1 overlays=0+0 rows=["Emma Torreau"=… …]
positioned {"duration":9.5,"lead":0.5,"missingSelectors":[],"tail":0.5,"uptime":…,"wall":1762188000.1}
go {"lead":0.5,"source":"notification","wall":1762188001.6}
beat {"action":"tap","actual":0.501,"beat":0,"handledMs":6.9,"hit":"_ASDisplayView","kind":"ChatListItemNode \"Emma Torreaux\"","late":0.017,"scheduled":0.5,"target":"chatList.row:Emma Torreaux","x":201,"y":329}
…
geometry end: …
taps.json: 5 finger beats
done {"aborted":false,"at":10.003}
```

`scheduled` and `actual` are clip seconds (t = 0 = `go` + `lead`); `actual` is the moment the touch-down was sent,
`handledMs` how long the app took to handle it, `late` how far after its frame the display-link callback ran (a
constant ≈17 ms on the simulator, i.e. the callback for the previous vsync), `hit` the view the window's hit test
returned under the finger.
`taps.json` is `{"screen_width_pt": 402, "taps": [{"t", "x", "y", "kind": "tap|press|drag", "hold"?, "to"?,
"duration"?}]}` from every finger beat without `"hidden": true`, at the control's live centre in points, `t` = the
actual time.

A still clip (folder_tags: no finger beat at all) cannot anchor its clock on a touch, and need not:
`normalize_take.py` then repeats the last captured frame into every slot (`--static`, implied when no beat touches
the screen) and fails if the capture moves. The folder_tags profile keys `folders[].color`, `folderTags`,
`emojiStatus`, `folderTabCounters: false` and `folderTabInset` (the last two are demo tweaks: no per-folder counters
in the tab strip, 12 pt item insets instead of 16) are described in `OfflineDemoProfile.swift`; the clip's notes are in
`pipeline/clips/folder_tags/NOTES.ios.md`.

The business_hours clip (a profile with a Telegram Business hours row, expanded and collapsed by two taps): the profile keys
`contacts[].businessHours` (`{"timezone": "device"|"<IANA id>", "weekly": [{"day": "Mon".."Sun", "open": "09:00", "close":
"18:00"}, …]}` → `CachedUserData.businessHours`), `contacts[].businessLocation` (`{"address", "latitude", "longitude"}`; the
map is `mapSnapshotPath`, the app draws its own pin over it) and `demoNow` (`"yyyy-MM-dd HH:mm"` in the device zone →
`TelegramOfflineDemo.referenceDate`, the "now" of the hours row: the 13.2 row lists the six days *after* today, so the day
list and the "Open" status depend on it, not on the Mac clock). The hours row node adopts `PeerInfoScreenDemoRow` as
`profile.row:BusinessHours` (language-neutral; `.chevron` = the arrow, `.value` = today's hours, `.status` = "Open"); a
`tap` on it goes through the row's real gesture recognizer, which fires on the touch-up — so with the normalizer's anchoring
the script's `t` is where the first changed frame lands (`pipeline/clips/business_hours/ios/script.json`). `logGeometry`
on a profile lists the demo rows with their window y, height and chevron centre. Notes: `pipeline/clips/business_hours/NOTES.ios.md`.

The business_location clip (the same profile; a tap on the location row's map thumbnail opens the Location screen, a
tap on its glass close (X) returns): the address row adopts `PeerInfoScreenDemoRow` as `profile.row:Location`
(`.thumbnail` = the map thumbnail, `.value` = the address; `ItemListAddressItemNode.demoFrame(part:)`), and `nav.back`
falls back to any "Close" / "Back"-labelled control of the top screen when it has no navigation bar (the Location card's
glass X carries the VoiceOver label "Close"). The screen itself is `LocationViewController`, a `.modal` card (slides up
0.5 s spring, down 0.25 s ease-in-out, 38-pt top corners, the profile dimmed behind it), and offline it needs the
profile's demo keys: `mapImagePath` (the picture `LocationMapNode` draws in the annotation container under the pin,
centred on the map's centre at 1 image px per screen px — `MKMapView` has no tiles offline), `location.user` (the
viewer's position for "N km away"; CoreLocation has no fix), `location.etaSeconds` (the driving / walking buttons,
shown at once without the shimmer; `MKDirections` needs Apple's servers), `location.distanceLocale` ("en_GB":
kilometres whatever the simulator's region), `location.panelShowsAddress: false` (the panel subtitle is the distance
alone; the design's one line "address • distance" cuts the distance after a long address) and `location.sheetTop`
(pt from the screen's top where the sheet rests, 448 as the old clip framed it; the design rests it at the card's
bottom, below the clip's 603-pt window). All in `TelegramOfflineDemo.*`, read by `LocationViewControllerNode`,
`LocationMapNode`, `LocationUtils` and `TelegramStringFormatting/Geo.swift`. `logGeometry` on the card logs
`close=x,y,w,h sheetTop=y mapCenter=x,y panel=x,y,w,h listOffset=y`; on the profile the rows also carry `thumb=cx,cy`.
Notes: `pipeline/clips/business_location/NOTES.ios.md`.

The away_message clip (an empty chat with a business, a text rolled into the composer and sent, the business's automatic
reply arriving, the chat cleared again for the loop): profile keys `greetingStickerPath` (a TGS seeded as the one greeting
sticker of every empty private chat: the `CloudGreetingStickers` ordered list, which only `messages.getStickers` fills,
feeds `ChatEmptyNode`'s greeting card; the file needs the sticker mime type and a `.tgs` file name to animate),
`sendTime` ("9:41:30 PM", today: `TelegramOfflineDemo.fixedSendTimestamp`, the timestamp every message sent in the
session gets at enqueue, so the pending bubble already reads it) and `contacts[].lastSeen: "8h"` ("last seen 8 hours
ago": a presence 8 h before launch, which the string needs on the same calendar day). Script keys `usefulHeight` (the
chat lays out as if a keyboard filled the screen below that height, the quote clip's `layoutWithKeyboardSpace` made
generic) and `stillBackground` (the wallpaper's gradient does not rotate on a send, a list transition or a layout change
— the three `animateEvent` sites of `ChatControllerNode`; without it the loop's last frame differs from its first by
1.4/255 everywhere and a 0.7 s gradient animation after the clear interleaves a second 60 Hz animator with the sticker's
frames); a `tap` beat with `"touch": false` logs the ring at the control's live centre without sending the touch (the
typing's touch on the composer, which for real would focus it). Commands: `confirmSentMessages` with `params.read`
(check-check; it polls the Postbox every frame for up to 0.5 s for the pending message, so it can be scheduled one tick
after the send's touch-up), `injectMessage` (`params.text` with `**bold**`, `params.timestampOffset` seconds after
`sendTime`; `offlineDemoAddIncomingMessage`: a cloud message with an id ≥ 1_900_000, read at once, so the warm-up
reset's delete rule covers it), `clearChat` (`offlineDemoDeleteSessionMessages` on the chat on screen; the list's own
removal and the greeting card's 0.2 s fade), `playGreetingSticker` (`params.frame`: `animationNode.play(fromIndex:)` on
the card's sticker, `ChatEmptyNode.demoGreetingContent`; a loop whose sticker animates across the seam restarts it N
frames before t0 and N frames before the last frame, so the phase matches at both ends — the sticker's own 60 Hz timer
still lands its frames ±1 display frame against the two restarts, so the delivered seam is exact in about half of the
takes and one sticker frame short in the others). `logGeometry` in a chat adds `greeting=x,y,w,h sticker=x,y,size
stickerFrame=i/n`. The start state `chat` now accepts an empty chat (`historyNode.loadState == .empty`), and
`resolvePeer` reads the seeded users by their deterministic ids (`2_000_000_000 + index × 7_919`) when the name is in
neither the chat list nor the contacts (the Postbox name index covers only those). The runner's clock is aligned to
the display link's first callback since this clip: a beat at `t` fires on the tick exactly t × 60 frames after t0
(before, every beat of a take ran the same random 0–16 ms late). `normalize_take.py --anchor-region x,y,w,h`
(pt) restricts the first-reaction search and the ring retiming to a rectangle (the composer band here), because the
greeting sticker never lets the whole screen rest; `--anchor-beat` may name a `type` beat; `record_ios.sh --normalize
"<options>"` passes them through. Notes: `pipeline/clips/away_message/NOTES.ios.md`.

The greeting_message clip (2026-11-04) is away_message's path on the light theme with the user's "Hi" dino as the
greeting sticker; it found two things about `playGreetingSticker`. (1) A restarted greeting sticker on a card rebuilt by
`clearChat` shows its frames one display tick later than a sticker that has been playing for a while, so the two
restarts must be one frame further apart than the clip's ends (pre-roll −25 frames, end restart 26 frames before the
last frame); the sticker rectangle of f269 vs f0 is the judge (< 0.5/255). (2) `params.drive` (default false):
`DefaultAnimatedStickerNodeImpl.demoExternalClock` makes `play` store its frame step instead of starting the 60 Hz timer,
and the runner calls `demoStepFrame()` once per display-link tick. Tried and not used: the step decodes on the sticker's
queue and renders through `Queue.mainQueue().async` and the renderer, so its frames reach the screen with more jitter
than the timer's (which itself repeats a frame every ~2 s against the display). A phase-locked sticker would need a
synchronous decode + render on the display link. Notes: `pipeline/clips/greeting_message/NOTES.ios.md`.

The profile_badge clip (2026-11-04): media key `transcription` on a `voice` message seeds a finished
`AudioTranscriptionMessageAttribute`, and in demo mode the voice bubble lays out expanded from its first layout
(`ChatMessageInteractiveFileNode`); profile key `"loopStickers": false` turns Power Saving's sticker looping off in
`offlineDemoSuppressTips` (a chat's sticker plays once per appearance and rests on its last frame — a loop seam without a
moving sticker). A take whose first finger beat's reaction is preceded by another change (here the sticker's last step
before the pop) defeats normalize's stillness test: `--anchor-region` on the area only that reaction touches (the header
for a back tap) fixes the anchor, and `--no-retime` keeps the rings at the touch-downs (the region also limits the
retiming). A ring needs T ≥ frame 27 (finish_clip starts it 27 frames earlier) or it fades in across the seam. Notes:
`pipeline/clips/profile_badge/NOTES.ios.md`.

The advanced_chat_management clip (2026-11-04): contact key `"archived": true` puts the chat into the Archive group
(the archive row then lists the archived first names). In demo mode the chat list's Edit only selects chats (the folder
strip does not enter editing). Commands: `archiveSelected` (the selection toolbar's Archive — the toolbar sits below a
top window, so no ring), `dragTab {from, onto, duration}` and `resetToStart {unarchive, settle, fade}`. **A synthetic
touch on the 13.2 glass folder strip is cancelled by the system mid-drag** (the reorder recognizer never sees the end;
the lifted tab stays over its neighbour and the next take starts broken), so `dragTab` drives the strip's own
`beginReordering` / `updateReordering` / `endReordering` on a display-link clock (smoothstep, the finisher's ring
curve) and logs the drag ring from the tab's own path. `HorizontalTabsComponent`'s swap test flip-flops in the `.fill`
layout (the passed tab still overlaps the lifted one from its new slot): a scripted drag only swaps in its direction.
`resetToStart` covers the window with a snapshot, restores the archive, the folder order and All, dismisses the undo
toast and fades the snapshot. Peers are looked up in the Archive too. Notes:
`pipeline/clips/advanced_chat_management/NOTES.ios.md`.

Stage 2 of advanced_chat_management (2026-11-14, DECISIONS 35/36: a staged in-app animation, 4.75 s, no finger):
`archivePrepare {rows}` makes the row cards ahead on a still screen and `archiveFly {rows, delays, scales, frames}`
flies them into the archive row (`OfflineDemoArchiveFly`: a row snapshot on a white rounded plate with a shadow path,
CAKeyframeAnimations on the render server; each chat archived at its card's takeoff). Building three cards at the
takeoff cost 31 ms of main thread — two frames in which nothing could move — hence the prepare step. `dragTab` takes
`select` ("onto": the tab dropped onto is selected 15 % into the move, the app's own page slide; "dragged": the dragged
tab is selected then, its page sliding in from the side the tab moves to — `ChatListController.demoSlidePage`, a
picture of the list area slid out while the pager slides in on its own curve, `.spring` 0.35 s, because the app slides
by the tabs' current order, which the drop changes only later) and `ring` (false: no drag ring — a programmatic step,
DECISIONS 7). The lifted tab is an opaque white pill with the tab's title (a snapshot of the tab came back empty) in the
window; its lift (1.5× in the first fifth), travel (smoothstep, to the dragged tab's slot after the swap) and set-down
(cross-fade into the tab over the last fifth) are keyframe animations added with the plate — driven from the display
link it waited for the link's first tick, a frame late in half the takes (a held frame at the drag's start).
`unarchiveFly {rows, delays, frames, landingLead}` is the way back: the cards kept from the archive flight come out of
the archive row and land in their rows, each chat unarchived `landingLead` s before its card lands; the card fades
out once the list shows the row under it (MY-REMARKS 07 (3): the return by reverse animations, not a dissolve).

The business_intro clip (2026-11-04): contact keys `businessIntro {title, text, stickerPath, emoji}` (→
`CachedUserData.businessIntro`) and `wallpaper {colors, intensity, rotation}` (→ the app's default pattern over that
gradient, `defaultBuiltinWallpaper(data: .default, …)`, served from the bundle offline); top-level
`"businessIntroFooter": false`. Commands `cardPop {scale, up, hold, down}` and `switchChat {peer, fade}`. **A window
snapshot is not a faithful cover** for a cross-fade between chats: `snapshotView` loses the chat wallpaper's and the
glass header's compositing, and the dissolve starts with a visibly darker frame. `switchChat` therefore replaces the
stack without animation and takes the previous chat's still-live view from `NavigationContainer.demoLeavingController`
(called in the same pass that shows the successor) to fade it out over the window; the fade starts with the new chat's
ready signal, ~0.14 s after the command (schedule the command that much earlier). The main thread builds the new chat in
those ~130 ms, so the old chat's sticker pauses (normalize: "pause, not a drop"). A clip without finger beats needs
`--anchor-beat` (else normalize treats it as a still clip) and an anchor region that only the anchor beat touches.

Stage 2 of business_intro (2026-11-14, DECISIONS 37): `switchChat {…, style: "lines"}` (`OfflineDemoChatDissolve`) plays
the old clip's switch with Core Animation. From the command, on the old chat while it is still the live top screen, a
gradient mask wipes its card's content (title, text, sticker) away top to bottom (0–40 % of the switch) and its name
fades (20–40 %); the next chat is pushed at 25 % (built in ~0.13 s, handed over at ~45 %), so the old view handed over
by the navigation container — put over the window and faded out until the end — has an empty card. **A handed-over
view's sticker restarts when its view changes parent** (it jumped to another pose and stood two frames: the held
frames at each switch's start); with the card wiped first nothing shows it. The new chat's name (50–70 %) and card
title / text / sticker (48–62 / 52–88 / 52–78 %) fade in with `fillMode .both` animations added as soon as its card
exists — never two cards' texts or two names at once. A node's view is a plain display view: the card's content node is
found through `asyncdisplaykit_node`. The script's switch beats are at the old clip's onsets (the wipe starts with the
command); a sticker restart must come after the push it targets.
Notes: `pipeline/clips/business_intro/NOTES.ios.md`.

The business_links clip (2026-11-05): top-level `businessLinks` (the Links to Chat list) and `businessLinksDemo
{newLinkSlug, resolve {slug: {peer, message}}, website {url, htmlPath}}`: `createBusinessChatLink` answers with the
slug without adding it to the list, `editBusinessChatLink` locally, `resolveMessageLink` with the seeded peer; the
in-app browser loads the website with `loadHTMLString(baseURL: <real url>)` and shows it at once (its fade-in waits for a
progress update an instant load never sends) over the page's background, and a link from the page closes the browser.
Start screen `businessLinks` (Settings › Telegram Business pushes nothing offline). Commands `openWebsite`,
`dismissEditor` (before `openWebsite`: a browser pushed into the editor's modal container would go down with it),
`webEval {js, measure}` (waits for the page: WebKit's first page of a session takes ~1 s), `webClick` (a synthetic touch
does not reach WebKit's links; the ring is a `touch: false` tap on `web.button`, the rect `webEval` measured),
`restartHeaderLottie` / `parkHeaderLottie`, `backToLinks`. `usefulHeight` now counts a modal card's offset. Two 13.2
English strings are broken in the bundle ("%2 clicks", a literal `\u{2060}`): the clip passes `ios/en-fixes.strings`.
A page animation that changes every other frame reads as holds in a real-time take: change every frame, and keep a
compositor animation running across it. Notes: `pipeline/clips/business_links/NOTES.ios.md`.

Stage 2 of business_links (2026-11-14, DECISIONS 38): `openWebsite {url, under: true}` puts the BrowserScreen in the
stack just below the preset editor as a plain screen (`navigationPresentation = .default`, inserted with
`setViewControllers` before the editor, no animation): it loads while the editor is up, and the editor's card sliding
down reveals the page — no black page (a card-presented browser showed its empty page ~0.4 s after it slid up), as the
old clip revealed the site behind the editor. `BrowserWebContent.minimizeBeforeOpening` keeps such a browser when a
t.me link on the page opens (demo): the chat is pushed over the site (it slides away left, the old clip's change) —
closing it first showed the owner's Links to Chat list. `restartHeaderLottie {frame}` with frame > 1 plays the header
on from that frame (`OfflineDemoLottieStepper`; `LottieComponent.playOnce` always restarts at 0): MessageLinkEmoji is
60 fps / 125 frames, frame 1 a speck, the whole chain ~24 (the old clip opens on the chain). **Typing into a composer
that grows** (a multi-line text): the roll-in cuts its glyphs from a picture of the text view's model layer
(`layer.render`) as it is when it starts, so it waits until the field's model height holds every line (1-2 frames after
the beat; the text hidden meanwhile) — before, the lines below the first were cut off and popped in when the roll-in
ended. It does not wait for the grow animation: the overlay is in the panel's view, so the glyphs ride up with the
field's top as it grows (waiting for the presentation to settle as well left the grown field empty for ~12 frames, the
spring's sub-point tail). `params.blur false` for a long text: ~100 blur filters animating at once dropped the render
server to 30 fps.

The business_bots clip (2026-11-05): contact keys `bot` / `businessBot` (`TelegramUser.botInfo` with `.isBusiness`;
a bot's username is put into the resolved-by-name item cache, so `t.me/<name>` resolves offline) and `managedByBot` /
`botPaused` (`CachedUserData.peerStatusSettings.managingBot`: the chat's STOP / START panel; the warm-up reset restores
it, `TelegramOfflineDemo.managedByBot`). Plain message texts take `[🧨](tg://emoji?name=…)` custom emoji
(`offlineDemoCustomEmojiText`). Top-level `arrivals` + the script command `deliver {"message": n}`
(`offlineDemoAddArrival`: photos = one album, `InlineBusinessBotMessageAttribute` for `viaBusinessBot`, stamped a
second apart before `sendTime` so the reply sorts after them). Start screen `chatbots` (the Chatbots screen pushed
over Settings); `type` target `chatbots.field` (the field's own `setText`, the roll-in over a text view laid out like
it; `params.glyph`); targets `chatbots.field`, `chatbots.add`, `chat.botPause`; `parkHeaderLottie` /
`restartHeaderLottie` find the Chatbots robot too and set `TelegramOfflineDemo.holdHeaderAnimation` (a fresh screen's
robot then rests on frame 0); `returnToStart {fade, drift}` replaces the stack with a fresh Chatbots screen while the top
screen's live view (the navigation container's hand-over) fades out. The bot-message tooltip is suppressed. Notes:
`pipeline/clips/business_bots/NOTES.ios.md`.

Stage 2 of business_bots (2026-11-14, DECISIONS 39): `restartHeaderLottie {frame, renderServer: true}` plays a
LottieComponent's prerendered frames (`demoPrerender` first) as a contents keyframe animation
(`LottieComponent.View.demoPlayOnRenderServer`, ends on the last frame; `parkHeaderLottie` removes it): the Chatbots
robot moves from the clip's start although the field's update at the typing beat blocks the main thread ~40 ms. In demo
`ChatbotSetupScreen.updateBotQuery` shows no `.searching` skeleton and skips its 0.4 s delay: the result row comes out
with the answer. **A history update right as a push ends is not animated** (album 1 came in one frame): push earlier.
Typing (`type`) takes `params.blur` (false: the glyphs only rise and fade in — 100+ glyphs rolling in within ~0.6 s, each
with a blur filter, dropped the render server to 30 fps).

The quick_replies clip (2026-11-05): top-level `quickReplies` [{shortcut, messages}] → `PreferencesKeys.shortcutMessages()`
+ the messages in `QuickReplyCloud` (thread = shortcut id, with the tag summary the "+N more" reads); a row tap's
`sendMessageShortcut` copies them into the chat in demo mode (`offlineDemoSendShortcut`). `type` with `rollIn: false`
and a `stagger` types plainly (one character per step; `params.append`); `drag` takes `params.by` [dx, dy] pt; targets
`quickReplies.row:/name`, `quickReplies.list` (rows above the composer only). `slideReset {duration}` is the loop as a list
scroll — **the chat history view is turned by 180°: a snapshot of it must take its transform**. A 0.367 s press on a list
row is a long-tap (nothing sent): tap. A plainly set "/" is drawn one frame before the panel moves (a still frame): roll
it in. Notes: `pipeline/clips/quick_replies/NOTES.ios.md`.

Stage 2 of quick_replies (2026-11-14, DECISIONS 40): **the "/" list's filter collapse** — on a filter step that
changes the row count `ListView` (AnimateCrossfade + AnimateTopItemPosition) fades a picture of the old rows in 0.12 s
and springs the new ones down 0.4 s from the old top (`sublayerTransform`), while `CommandChatInputContextPanelNode`
put its glass at the new place at once: rows were drawn over the chat. In demo the glass rides the same spring (the
list's `didScrollWithOffset` → an additive `makeSpringAnimation("position")` on the glass with the list's speed
formula; `.animated(_, .spring)` on a layer is a bezier for any duration but 0.5) and is a panel height taller, so it
still covers the panel when it starts above it. `type {params.filterOnce: true}` (plain typing) holds the list's rows
until its query is the whole typed name (`OfflineDemoScriptRunner.commandPanelHoldQuery`, checked in `updateResults`;
released a second after the last character at the latest): the prefix filter collapsed it at the first letter and each
letter after restarted it. **Contact key `initials: true`**: no photo at all, so the app draws its own initials avatar
(DECISIONS 11; a contact without `avatarPath` otherwise gets a generated emoji picture, 🙂 by default). The big 👋 is
driven by `playSticker {message: "emoji"}`; its file waves over frames 0-117 and is static from 120, so its phase is
put in the static part at the loop point (the clip's last frame is a copy of the first).

The todo clip (2026-11-05): script keys `sheetInCrop` (the attachment sheet laid out inside `usefulHeight`:
`TelegramOfflineDemo.attachmentSheetHeight`), `sheetTopInset` (the card's resting inset; its top = the inset + ≈ 73 pt),
`dustServiceMessages` (the deletion dust takes service pills too, snapshotted by a layer render), `dustSpeed`
(`DustEffectLayer.demoTimeScale`: the whole effect — its grains live a fixed 2.1 s after the sweep). `type` targets
`todo.title` / `todo.item[n]` (`ComposeTodoScreen.demoSetText`, rolled in over the field, custom emoji from
`[🎂](tg://emoji?name=…)`); target `todo.done` (the glass ✓). Commands `remoteTodoCompletion {itemId, by}`
(`offlineDemoRemoteTodoCompletion`), `playSticker {frame}` (a chat sticker on the greeting driver; **an off-screen sticker
node is dropped by the list** — the phase clock is kept and a re-created node picked up in phase), `freezeHistory` (the
history under a snapshot of itself until the next dust has started: the deletion's snapshots block the main thread
≈ 70 ms), `clearChat {dust: true}`. **A small group (≤ 50) takes its header count from the member list, which is empty
offline** ("group"): `recentOnlineSmall` answers from the seed. Notes: `pipeline/clips/todo/NOTES.ios.md`.

The voice_to_text clip (2026-11-05): profile `arrivals` take a `media` (`{"type": "voice" | "round", "path",
"duration", "thumbnailPath", "transcription", "transcriptionDelay"}`, stored with the unplayed dot) and `voiceToText
{outgoingTranscription, outgoingDelay, recordedDuration}`; `reportDemo` with only `reactionPack` + `reactions` seeds the
designers' reaction set without a report channel. **Offline `transcribeAudio` never answers**: demo mode answers it
with the scripted transcript after its delay (`Transcription.swift`: wait first, then write). Commands `setActivity
{peer, action: recordAudio | recordRound | typing | none}` (`Account.offlineDemoSetPeerActivity`) and `addReaction
{emoji, from, big}` (`offlineDemoAddIncomingReaction` on the newest outgoing message: one unseen reactor, so the open chat
plays the effect itself). Target part `chat.message[n].transcribe`. The composer's mic records for real on the simulator
(`record_ios.sh` grants the microphone); the sent voice gets `recordedDuration` and a scripted waveform
(`ChatControllerMediaRecording`). **Deleting runtime arrivals under an open chat left them on screen** (the database no
longer held them; the history view kept them): `slideReset` reloads the history view (`demoReloadHistoryAtEnd`) and
starts the slide once the list shows none of the session's messages; it also slides a playing reaction effect (a
`StandaloneReactionAnimation` on the chat node, not in the list) with the conversation. The runner logs main-thread
stalls (`stall: N ms before t`). Sticker driver: `demoStepFrame()` on the main thread runs the step inline (take, convert,
set the layer within the tick), and the driver counts its frames from the tick's vsync time (`tickClipTime`; the clock at
the tick jittered across a frame boundary: a 0-step tick next to a 2-step one = a near-hold in verify). Normalise with
`--anchor-beat 2 --anchor-region 150,90,105,14 --still 1.0 --threshold 40 --no-retime` (the subtitle; the glass header
flickers below threshold 40; retiming on that region moved the rings). Notes: `pipeline/clips/voice_to_text/NOTES.ios.md`.

The ai_compose clip (2026-11-05): profile `aiEditor {aiStyles, aiResponses}` (shared with Android): the styles are written
into the cloud styles cache at bootstrap (`offlineDemoSeedAIStyles`; icons = the seeded custom emoji) and
`_internal_composeAIMessage` answers with the scripted result after its latency (Fix = `.proofread`; Style = the standard
type + emojify; custom emoji and diff ranges in UTF-16). With the script's `sheetInCrop` the AI Editor is laid out over a
keyboard filling the screen below the clip's window (`TextProcessingScreen.containerLayoutUpdated`); the "Select Style"
tooltip notice is pre-set. Target `composer.ai` (`ChatTextInputPanelNode.demoAIButton`). **13.2's style row scrolls**
(Prompt, Add Style, the styles): a swipe shows the later ones. `playSticker {message: "sticker" | "emoji", frame, rate}`:
one driver per kind, target-based (the node brought to the frame due each tick), and **a plain `play()` on a driven node
no longer steps a frame** (`AnimatedStickerNode`: the item node resumes on visibility changes; each resume had added a
frame). **The big custom emoji of a message is not drawn by the animated-sticker node** (the emoji driver finds no node):
driving it is still to do. Notes: `pipeline/clips/ai_compose/NOTES.ios.md`.

The animated_emoji clip (2026-11-06): installed emoji packs come from a `qr-studio.json` manifest (`packs`) passed by
`record_ios.sh --qr-assets <dir>`; their items' file ids are recorded for the targets `emoji.tile:<pack>:<n|alt>` and
`emoji.tab:<pack>` (`EmojiPagerContentComponent.View.demoItemFrame`, `EntityKeyboardTopPanelComponent.View.demoItemView`);
`composer.keyboard` is the in-field toggle back to the keyboard (a re-focus keeps the emoji keyboard); command
`openKeyboard` focuses the composer (caret hidden); scroll root `emoji`; the warm-up reset clears recently used emoji.
Simulator: keyboard prediction off via global defaults + reboot. **The keyboard rise is the raw take's first motion**:
normalise from a copy of the raw trimmed after it. Notes: `pipeline/clips/animated_emoji/NOTES.ios.md`.

The effects clip (2026-11-06): profile `messageEffects.manifest` (a JSON shared with Android: `emoji` [{id, emoticon,
icon, effect}], `stickers` [{id, emoticon, sticker, effect, premium}]) → `TelegramOfflineDemo.messageEffects`, seeded into
the `availableMessageEffects` cache (a sticker effect's full-screen TGS is the sticker's `videoThumbnails[0]` and it
has no `effectAnimation`, which lists it under MESSAGE EFFECTS); arrivals take `"effect"`. Targets `reactions.item:<emoji>`
(an effect is `.custom(effect id)`, `ReactionNode.demoReactionValue`), `effectPicker.item:<emoji>`, `effectPicker.sticker[n]`,
`sendMenu.send` (`ChatSendMessageContextScreenDemo.sendButton`), scroll root `effectPicker`. With the effects seeded the
send-options screen rests above the script's `usefulHeight` (`TelegramOfflineDemo.contextMenuBottom`). **Traps:** the
picker's item handler returns early without the account's reaction list (`ReactionContextNode.performItemAction`
`guard let availableReactions`) — seed one reaction (`reportDemo.reactions: ["👍"]`); its cells also ignore a synthetic
tap while marked as placeholders, so the runner performs the cell's item action (`EmojiPagerContentComponent.View.demoTapItem`);
an incoming effect plays only inside the chat's unread range and once per message id — `deliver` opens the range and
forgets the warm-up's arrival ids (they are reused after its reset); `deliver {after: true}` dates an arrival after the
fixed send time. Normalise with `--anchor-beat 0` (the draft is the take's first change). The outgoing effect replays
on pending → sent by itself. Notes: `pipeline/clips/effects/NOTES.ios.md`.

The faster_download clip (2026-11-06, **not delivered yet**: see its NOTES): scripted downloads — a profile media
`size` + `download.curve` makes `OfflineDemoMedia.scripted` (the file keeps its complete local data; its status from
`messageMediaFileStatus` is `.Remote` until the tap, then `.Fetching` along the curve, then `.Local`; the interactive
fetch starts the clock instead of fetching), and a scripted video plays inline only once its download started (the
media bubble's autoplay gate). **The 13.2 chat history runs on the CoreList backend: there is no UIScrollView to set an
offset on** — `ChatHistoryListNodeImpl.demoScroll(by:)` moves it through the backend's own scroll (direction calibrated
by the runner), after one `scrollToMessage(…, .top)` jump for an item not laid out. Targets `chat.historyMessage[n]`
(n from the newest of the loaded history) `.fileButton` / `.mediaButton` (match AsyncDisplayKit nodes through the
view's `asyncdisplaykit_node`: their views are `_ASDisplayView`); `start.scroll "message:<n>:<y>"`; scroll beat
`params {toMessage, topOffset}`; command `bubbleZoom`; `playSticker {message: "allStickers", rate}`; script
`hidePagedown` (`ChatHistoryNavigationButtons.demoHideDownButton`). Open: re-storing messages (to re-run the autoplay
gate) during the take re-lays the list out — re-store only video messages and wait for it in the reset.

The more_upload clip (2026-11-06, in progress): commands `startDownload {message}` / `restartDownload {message, at,
videoAt}` (a scripted download started by the script, its clock and the inline video put back for the rewind —
`restartScriptedDownload`, `ChatMessageInteractiveMediaNode.demoSeekVideo`); **only a user-initiated fetch starts a
scripted download** (the chat's auto-download would start the clock seconds before the take); a scripted download keeps
the pill's "X / Y" and its ring while the muted autoplay plays (stock shows them only while buffering). "Recently Sent
Files" offline: `searchMessages(.sentMedia)` answers from Saved Messages' outgoing files (newest first);
`getMessagesLoadIfNecessary(.cloud(skipLocal: true))` reads locally; a profile file with `size` and no download keeps
the declared size. Script keys `draftAsCaption` (a single tap on a recent file sends it with the composer's draft as
caption and empties the composer — 2022; 13.2 sends it bare) and `fileRowsSizeOnly` ("4 GB", no date). The composer
`type` beat turns `[🎉](tg://emoji?name=…)` into the profile's animated custom emoji (also typed glyph by glyph).
Effects `pillZoom {message, scale, in, hold, out}` (the video's pill about its top-left) and `sizePulse {title, …}` (a
file row's size, scaled, purple through a mask of the text's own rendering); command `deleteSent`. A `message:` start
scroll records every laid-out bubble's top; a scroll to a message off the laid-out range moves a laid-out one by their
start offset, and `params.track` makes the scroll follow the message's live top every tick (a deletion below, a
growing composer). Normalizing: the take's recorder adds compression noise (20–33 grey levels) every ~0.5 s on a
screen that never rests — `--threshold 40`, and anchor on the tapped control itself (the paperclip highlights at
once; the send button's area reacts only when the sheet covers it, 0.27 s later).

The translations clip (2026-11-06, best take; the Arabic step open): with the profile's `translationLatency` the chat
translation feature is forced on (`TranslationConfiguration`), a message's `translations` (markdown-lite) answer the
translate requests as stored `TranslationMessageAttribute`s after that delay, and the history's translation batches run
after 0.12 s instead of 1 s. `markdownText`: `**bold**`, `_italic_`, `[text](url)` and custom emoji links in plain texts.
Command `deliverIncomingMessage {peer, from, text, translations}` stores an incoming message read and feeds the app's
own in-app notification (a demo pipe merged into `AccountStateManager.notificationMessages`); **date it after the
chat's newest message** — a higher id with an older date (the Mac's clock vs the seeded 9:41 PM) made the history list
it twice and CoreList's `applyChanges` trapped ("items must be mutually unique by identity"; the stripped release binary
was matched to `libCoreList.a` by the trap's instruction bytes). A chat opened from that notification keeps the stack
(`keepStack: .always`). Commands `resetTranslation {peer}`, `pop {repin}`; a beat's `"warmup": false`; `scroll {by}` on
the chat moves the CoreList backend; the demo's scrolls keep a running displacement, so a message laid out only later
(CoreList unloads rows outside its visible area, also under the glass header) is known in start coordinates.

The message_privacy clip (2026-11-06, best take): two takes composed with cube rotations (`finish_clip.py compose`).
Profile: contact `requiresPremium` / `chargesStars`, `"phone": ""` for a non-contact (the title reads the name, not the number),
`starsBalance`, `paidMessagesDefaultStars` (implies paid messages on), `removeFeeExceptions`; start screen `messagePrivacy`
(Privacy ▸ Messages pushed without animation). Targets `settings.slider`, `settings.sliderValue:N`: a `drag` between them drives
the slider directly (eased). Command `setRequirement {peer, premium, stars}` switches the chat live; `deliver {message, now: true}`
dates an arrival now. `sendTime` + `sendTimeAdvances: true` is an advancing demo clock: every new message (a send at enqueue, a
`deliver {now}`) takes `sendTime` + 1 s more than the one before, so bubbles never read the Mac clock and keep their order.
A type beat costs ~33 ms on the main thread (the composer's update); inside other motion that is a dropped frame. 13.2's lock card
animates: a screen with it never rests, anchor normalize on a region (`--anchor-region`). Roll-in: stagger 0.01 for a message that
is sent 0.75 s later (the overlay must end before the field empties, or it stays over the empty composer until it ends).

The saved_tags clip (2026-11-06): a saved message's `tags` (customEmoji names) become `ReactionsMessageAttribute(isTags: true)`,
`tagTitles` the `SavedMessageTags` titles; **a custom tag has its own history hole** (the whole id range, created on the first
read), so the seeder removes it per used tag, or the filtered chat stays empty under a spinner. Script `menuBottom` (pt): a
message's context menu ends above that line. `tagSearchUnfocused`: the search field opens without focus and a tag filter lands on
the newest messages (the app keeps the top visible message). A beat's `warmupOnly` runs only in the warm-up; `scroll` on `searchTags`
with `toItem`. A chat-list row's highlight lags the touch, so with that tap as the anchor the later beats appear ~0.17 s before
their logged times: compare the measured onsets with the plan, not the log.

The pm_noforwards clip (2026-11-07): `messages.toggleNoForwards` is answered locally (`offlineDemoToggleCopyProtection`:
the cached `.myCopyProtectionEnabled` + the outgoing `.copyProtectionToggle` service message after the chat's newest; disabling
removes it). Profile `keepCopyProtectionSheet` (the suppressed tips would skip the sheet), `hideSendMoney`, `recordProtectedChats`
(13.2 hides a protected chat's list and menus from captures; the demo keeps them recordable); contact `birthday` ("MM-dd"),
`pinnedGifts`, `storiesSeen`. Commands `contextMenuShowsRestrictedItemsOnce`, `redHighlight {items: "A,B|C"}`,
`removeRestrictedItems {items}` (row snapshots → `DustEffectLayer`, then `setItems` with the real list + the copy-protection tip),
`hideMessages`, `showMessages`, `resetNoForwards`. Targets take the visible label (`contextMenu.item:Disable Sharing`), not a
string key. The album's index counts the service pill and the call bubble (`chat.message[3]`). `finish_clip.py scene` composes
the Screenshot Blocked scene.

The no_ads clip (2026-11-07): a channel's `sponsored {title, text, buttonText, url, canReport, afterMessage}` is written to
`cachedAdMessageStates` (`offlineDemoSeedAdMessage`, a day-ahead timestamp); `afterMessage` places the fixed ad after that post
(`ChatHistoryEntriesForView`). Offline the ad state comes from the cache alone, so after `remove(opaqueId:)` the demo reads the
cache again (else nothing disappears). In 13.2 the ad's ✕ is the side capsule (✕ over ⋯), target `chat.adClose`; a synthetic tap
there does not fire, so the clip runs command `openNoAdsDemo` with a touch-less ring. CoreList lays out only rows near the
screen: `scroll toMessage` fails for far messages — measure with a probe (scroll `by` steps + `logGeometry`) and scroll `by`
distances (easing `fling`). Autoplaying 30 fps videos read as holds: use 60 fps stand-ins.

The last_seen clip (2026-11-07): profile `privacyStub` answers `requestAccountPrivacySettings` locally (else every Privacy
row reads "Loading" and Last Seen does not open); a message's `readTime` answers `messageReadStats` (the menu's "read today at");
contact `lastSeen: "recentlyHidden"` shows "last seen recently" + the "when?" pill (target `profile.subtitleBadge`); command
`revealLastSeen {peer, time}` / `{peer, hidden: true}` (a revealed presence persists across launches: reset it at t 0);
`settings.row:<title>.switch` taps an item-list switch (a row tap does not toggle it). A warm-up tap on a global privacy switch is
saved locally — make such beats `warmup: false`. Two-segment clips: `finish_clip.py compose` with `swap:` card swaps.

The rich_formatting clip (2026-11-07): channel `admin: true` makes the account the owner ("Broadcast" composer); a
`![](path)` line in a message's markdown becomes a photo block (the line turns into a `TGDEMOIMAGE<n>` paragraph that the seeder
swaps for an image block; the converter itself drops local images). Script `editorInCrop` puts the article editor's toolbar on
the `usefulHeight` crop line; target `composer.expand` (the field's expand button), `editor.toolbar:<add|list|table|attach|emoji>`,
`editor.send`, `editor.document`; commands (`OfflineDemoRichFormatting.swift`) build the editor's content from the seeded article's
own top-level blocks: `richEditorFocus {caret: titleEnd|end}` (first responder with `EmptyInputView`, no keyboard; Heading
restyles only the caret's block), `richEditorArmPhoto {photo}` / `richEditorArmTable {blocks}` (the next attach / table tap inserts
them, no attachment menu), `richEditorInsert {blocks | from, atEnd, stagger, suppressReveal}`, `richEditorSend` (the glass Send
button ignores a synthetic touch; the send is swallowed while a script runs: the editor closes and the composer empties).
`scroll` takes `params.toEnd`. Pre-upload is off in the demo. Use `stillBackground` (the default gradient turns on the send).

The wallpapers clip (2026-11-07): script `windowHeight` makes the main window that tall from the top of the screen
(`displayDemoWindowHeight` in Display: the window's safe area keeps the island inset, no home indicator), so sheets, the photo
picker and modal screens lay out inside the clip's crop. Profile `chatThemes` (authored day/night variants: accent, outgoing
colours, the app's pattern over a gradient) fill `SharedDataKeys.chatThemes`; contact `chatTheme` is the chat's theme;
`emojiEffects {emoji: tgs}` seed the `.animatedEmojiAnimations` pack (an incoming lone emoji plays it: `deliver {unseen: true}`).
Applying a chat wallpaper offline runs a 0.6 s progress, then sets the chat's wallpaper and stores the "set a new wallpaper"
service message (`PendingPeerMediaUploadManager` demo branch). Commands: `selectTheme {emoticon}` (the theme sheet's carousel),
`applyForBothLock {lock}` (the lock on "Apply for Me and <name>" for a Premium account, then its unlock), `setPresence {peer,
state}`, `followChatWallpaper` (the chat reads its wallpaper once; run it at t 0), `resetWallpaperChat {peer}`. Gallery photos:
`xcrun simctl addmedia` oldest-first (+ `simctl privacy grant photos`). The wallpaper preview's buttons have no labels: tap points.

The infinite_reactions clip (2026-11-08): message `reactions` take `{customEmoji, count, chosen, reactors}` (custom-emoji
pills, the own selected one, avatars when every reaction is listed); message `readStats {reactionCount, peers}` answers
`messageReadStats` (the menu's "N reacted" row); group `creator: true` (Pin/Delete; no anonymous posting); profile
`premiumReactionsPerMessage` (3: the per-user limit, unset offline = 1), `topReactionCount` (the rest of `reportDemo.reactions`
show under POPULAR), `hideEmojiPackTip`. Pack items get manifest names (`emojiPackItemNames`): target `reactions.tile:<pack>:<name>`,
`chat.message:<prefix>.reactionButton:<customEmoji or pack item name>`. Commands: `scrollReactionPanel {section}`,
`pullReactionBar {distance, duration}` (the menu's pull-down; a synthetic drag does not reach the menu's scroll view),
`addReactions {message, reactions}`, `snapshotReactions {messages}` / `resetReactions`. A screen that never rests (animated
emoji everywhere) cannot anchor normalize: measure frame 0 from a clear event and pass `normalize_take.py --frame0 <s>`.
The Android twin (2026-11-08) runs the same timeline (`pipeline/clips/infinite_reactions/NOTES.android.md`; taps instead
of long presses, the pull = a drag on the bar's end; `tmessages-beta-private/docs/promo-demos-android.md` "infinite_reactions").

The peer_colors clip (2026-11-08): contact `nameColor` (0…20) + `backgroundEmoji` (pattern); profile `fullPeerColors`
seeds 21 name / 16 profile colours (authored); `offlineDemoSetPeerColors` changes a contact's colours live. Commands:
`studioIn {peer, message, namePatterns, profilePatterns, cardBottom, zoom, zoomCenterY}` (the colour studio overlay of
`OfflineDemoPeerColorStudio.swift`: a blurred chat, the zoomed message + avatar, a card of the app's swatches; the zoomed
avatar opens the profile with a frosted profile-colour card), `studioOut`, `resetPeerColors {peer, nameColor, backgroundEmoji,
profileColor, profileBackgroundEmoji}`; targets `studio.name:rXcY`, `studio.profile:rXcY`, `studio.avatar`. UIView animations
disable touches on the animating view: pass `.allowUserInteraction` for a control tapped while it settles.
The Android twin (2026-11-08): `PromoDemoPeerColors` (`pipeline/clips/peer_colors/NOTES.android.md`), same timeline, same
palette and studio geometry (the card drawn like PeerColorGrid).

The gifts clip (2026-11-08): the `qrStudio` manifest keys `pinnedGiftCount`, `upgradablePlain`, `upgradeResult`,
`giftsTabFirst`, `resale` (see `OfflineDemoQrStudio.swift`); the upgrade preview and commit are answered offline and the
reveal's durations are fixed in the demo; commands `openAppearance`, `openPeerGifts {peer}`, `openResale`,
`resetStartScroll`, `popToStart {animated}`; start screen `myProfile` opens the profile in `.myProfile` mode. **An offline
answer must not be pushed again from inside a consumer's update**: the resale store calls `loadMore` as it scrolls near
the end, and a synchronous re-push re-entered `ComponentHostView._update` (a trap in release); answer once.
The Android twin (2026-11-08): `PromoDemoGifts` (`pipeline/clips/gifts/NOTES.android.md`), the same manifest and timeline.

The emoji_status clip (2026-11-08): profile `showSetStatusRow` (Settings shows the "Set / Change Emoji Status" row alone),
`defaultStatusEmoji` [customEmoji names] (the picker's statuses after the star, `CloudFeaturedStatusEmoji`; recents
cleared); the own status is written locally in the demo (`_internal_setAccountEmojiStatus`: the offline engine never
answers); a group's `members` are its profile's member list (`channels.getParticipants` answered from them, the account as
owner). Commands (`OfflineDemoEmojiStatus.swift`): `setEmojiStatus {peer | "me", emoji?, burst: <row target>, delay}` or
`{peers: [{peer, emoji?}]}` (the reset, also returning the finished bursts to their pool), `statusBurst {target}` (the app's
generic status-set effect with the emoji's copies at the row's status icon; the views are built in the warm-up and
replayed: building one stalls a few frames), `rowPulse {target, scale, up, down}`. Targets `status.item:<customEmoji or
pack item name>` (an emoji grid item wholly in view, so a file listed twice resolves to the visible copy),
`settings.status` / `profile.status` (the icon after the header's name); the duration menu's items by title
(`contextMenu.item:Set for 2 days`). `scrollReactionPanel` takes `offset`. Known: a PeerInfo profile's scroll view did not
move under a programmatic offset nor a synthetic drag (the group profile, emoji_status takes 2–5).
The Android twin (2026-11-08): `PromoDemoEmojiStatus` (`pipeline/clips/emoji_status/NOTES.android.md`), the same timeline from the Profile tab.

### Recording: `tools/promo-demo/paywall/record_ios.sh`

```
tools/promo-demo/paywall/record_ios.sh <clip dir> [--profile p.json] [--strings xx.strings] [--language xx] [--release] [--loop]
```

Picks the saved "iPhone 18 Pro Paywall" simulator (`$DEMO_UDID`, the scratch `sim-udid.txt`, by name, or creates
one), sets the 9:41 status bar and the script's `theme`, (re)installs the freshly built app (whole-`.app` copy; the
debug build unless `--release`; it checks which configuration `bazel-bin` points at and falls back to that
configuration's own `bazel-out/ios_sim_arm64-{dbg,opt}-*/bin/Telegram/Telegram.ipa`), launches with the arguments
above, waits for `positioned`, starts `simctl io recordVideo --codec h264`, sends `scriptGo` 1.5 s later, stops
0.6 s after `done`, prints the recorded pass of the log, then `normalize_take.py <out dir>`:

- frame 0 of the clip is found from the first tap or press: the first captured frame that differs from the stillness
  before it is that beat's reaction (its highlight shows on the touch-down), so frame 0 = its time − the beat's
  logged `actual`. `taps.json` (the app writes each finger's touch-down time) is then retimed: every visible tap or
  press that follows a still screen gets the time of its own first visible reaction, so the finisher lands each ring
  one frame before the app reacts also when latencies differ (business_location: the row's tap builds the Location
  screen, ≈0.2 s on the debug build, the card's close reacts at once); the app's file stays as `taps.logged.json`,
  `--no-retime` keeps it. Start a clip with a tap or a press when possible; a clip whose first finger beat is a drag
  needs `--anchor-offset` (the lag between the touch-down and the first visible motion, measured once), and
  `--anchor-beat` picks another beat. The recording's `creation_time` tag has only second precision, so it cannot
  anchor a frame;
- `duration × 60` slots are mapped onto captured frames by timestamp (the quote clip's `finish.py` logic: the
  earliest unused frame that appeared by mid-slot and is at most a refresh old, else a repeat) and encoded once into
  `take.mp4` (1206×2622, 60/1, H.264 CRF 14, the take's Display P3 / sRGB tags); `take.json` summarizes it;
- it prints the scheduled-vs-actual table (worst delta in frames), the dropped-frame and repeated-frame checks (as
  the quote clip's) and, with `--loop`, the seam; exit code 2 on a failure.

If `pipeline/tools/finish_clip.py` exists and `python3` has numpy and Pillow, it finishes
`final.mp4` (`finish --in take.mp4 --taps taps.json --region <region>`); otherwise it stops at the intermediate.
Outputs land in the clip directory (`<clip dir>/<language>` with `--language`).

The engine test clip is `$PW/pipeline/clips/_engine_test/script.json`
(chat list → Emma's chat → long press → Reply → roll-in → send → confirm → back; 9.5 s, warm-up on). Verified on
the debug build, 2026-11-03: all seven targets resolved through the app's own nodes (`ChatListItemNode`,
`ChatMessageBubbleItemNode`, `ContextControllerActionsListActionItemNode`, the send button, `NavigationBarNode`'s
back button), every beat fired +1 ms after its schedule, the row and menu-row press highlights and the clock → tick
of the confirmed send land on the frames `taps.json` names, 570 frames at 60/1 with 0 drops and 0 repeats, the
start and end geometry equal, `taps.json` with the five visible taps at (201, 329), (309, 775), (270, 583),
(353, 826), (49, 86) pt. A real take still wants the release build: the debug build's menus can take more than a
frame to draw (the autopilot keeps the schedule, the picture may skip).

faster_download re-take (2026-11-08): delivered without a warm-up. Lesson: a warm-up reset that re-stores messages
(`offlineDemoTouchMessage`) sends late history updates that move a CoreList history under the take; when the warm-up
pass itself runs clean, try the take with `"warmup": false` before changing code.

translations re-take (2026-11-09): `ChatHistoryListNode` collects messages to translate only on a displayed-range
change, so a second target language over the same range is never requested in time — the demo re-processes the range
once the transaction with the new language is applied (`demoReprocessForTranslation`). Profile `retranslationLatency`
(s, default `translationLatency`) answers a new language over existing translations.


## Stage 2 (2026-11-13…): the quality pass's additions

Decisions and status: `pipeline/review-2026-11-09/DECISIONS.md` (61 approved items) and `STAGE2-PLAN.md`.

- **Composer placeholder fade** (every `type` beat on the composer): the runner calls
  `ChatTextInputPanelNode.offlineDemoFadePlaceholder(duration: 0.1)` 5 frames before the beat, so the placeholder fades
  over 100 ms and the first glyph lands on its last frame. A clip that anchors frame 0 on its type beat now passes
  `--anchor-offset -0.0833 --threshold 6` to `normalize_take.py` (the first visible change is the fade's first step,
  ~12 grey levels).
- **`command playTitleEmojiStatus`** (folder_tags): the emoji status beside the Chats title plays again from its frame 0
  (`EmojiStatusComponent.View.playOnce()` on the status found above y = 120 pt). The product plays a fresh status twice
  and rests; give the script a `lead` long enough for it to rest (8 s for a 3.5 s status).
- **`normalize_take.py`**: a gap in the capture counts as stillness before the anchor's first motion (simctl writes a
  frame only when the screen changes).
- **Script keys of away_message** (`OfflineDemoScript.swift`): `plainGreetingCard` + `greetingCardColor` ("#RRGGBB[AA]";
  the empty chat's card with a plain fill — a portal / blur background does not take part in the node's fade and
  "blinked"), `listClipBottom` (pt of the screen: a mask on the chat list at the input capsule's top, so an inserted
  bubble rises from that edge and nothing shows through or beside the glass panel).
- **The typed send in an empty chat** (any clip whose sent message is the chat's first of the day, i.e. carries the
  date header): the product starts the flight's clipping window and the bubble's fill (`ChatMessageBubbleItemNode.
  animateContentFromTextInputField`, `ChatMessageBubbleBackdrop.animateFrom`) at the input field background's y taken
  as ITEM coordinates, although it is relative to the bubble; with a header above the bubble the start is the header's
  height (36.3 pt) too high, so the fill flew above the input panel and the window cut the text away ("the background
  apart from the text, above the field" of the stage-1 clips). Under `TelegramOfflineDemo.isEnabled` the start is taken
  relative to the bubble; the product's own path is unchanged. Found 2026-11-14 by freezing a demo take mid-flight
  (lldb: every window's layer at speed 0.02 from just before the send, then 0, single layers toggled between
  screenshots). The earlier explanations (a portal the simulator does not draw; the portal's 0.14 s hold; the list mask)
  were wrong and their code is gone (`sendAboveComposer` / `sendAboveComposerMode` are no longer parsed).
- **`command starFlight {kind: "pop" | "push", row, delay, dir, track}`** (`OfflineDemoStarFlight.swift`, profile_badge):
  pre-rendered frames of the app's Premium star model (`dir`, default `../assets/star`, relative to the script; rendered
  by `pipeline/clips/profile_badge/tools/star_flight.py`) fly between the chat header's Premium badge and the chat list
  row `row`'s, along the track in `track` (`../star_flight.json`), `delay` s after the beat (put the beat on the tap, before
  the transition moves the source). Played as one layer's discrete keyframe animations on the render server (a
  display-link driver froze in the transitions' main-thread stalls). During a push / pop the title's content lives in
  the navigation bar's platter transition (`ChatTitleGlassPillContentWrapperView`), and a pushed chat joins the
  navigation stack only when the push ends.
- **Demo chat themes' accent is ARGB** (`OfflineDemoProfile.offlineDemoTelegramTheme`): MakePresentationTheme reads
  `TelegramThemeSettings.accentColor` with `UIColor(argb:)`, so a profile's `"accent": "7d5ce0"` gets the alpha byte
  added; without it every accent-coloured control of a themed chat was transparent (title badges, "online", the voice
  note's play button).
- **`command splitClearChat {duration, curve, distance, cardScale, cardDuration}`** (`OfflineDemoSplitClear.swift`): the
  old clips' ending — the messages leave sideways (own to the right, others to the left) as `makeContentSnapshot`
  pictures while the chat is cleared under them, and the greeting card grows from `cardScale` as the app fades it in.
  The pictures take ~90 ms to make: schedule the beat ~5 frames before the motion's first frame.
- **`playGreetingSticker {drive: true}`** is needed for an exact loop phase (the default free-running sticker lands a
  frame apart at the two ends); away_message restarts it 25 frames before f0 on frame 0 and at t = 4.1 on frame 3 (the
  split's ~100 ms of snapshots delay a restart placed right after it by a tick; f269 = f0's phase, and the finisher then
  copies f0 into f269), so `record_ios.sh` runs WITHOUT `--loop` for such a clip (the normalizer compares f270) and the
  delivery is made by an explicit `finish_clip.py finish … --seam force`.
- **Script key `zoomTransition`** (business_location, DECISIONS 26; `OfflineDemoLocationZoom.swift`): `{duration, curve[4],
  dim, fromScale, thumbFade, thumbRadius, peakRadius, cornerRadius}`. The Location screen grows out of the profile's map
  thumbnail and shrinks back into it when its close button is touched. `PeerInfoScreen.openLocation` hands the
  controller to `LocationViewController.offlineDemoPush` (a static hook in LocationUI); the zoom presents it over the
  root window (`present(in: .window(.root))`) instead of pushing the modal card, so the profile stays live and unscaled
  under it and the status bar keeps its style, and drives one progress from a display link: a mask on the screen's
  layer (the card), the layer's transform (scale about the map's centre) and a black view under it (the dim).
  `LocationViewController.offlineDemoDismiss` starts the way back; the controller is dismissed unanimated at its end.
  While it is up the screen is NOT on the navigation stack: `OfflineDemoTargets.topController` returns it
  (`OfflineDemoLocationZoom.presentedController`), so `nav.back` and `logGeometry` find it.
- **`type` beat `params.glyph`** on the composer too (seconds per rolled-in glyph, default 0.42; build `ios_build_s2_11`):
  with `stagger` it sets the frame on which the typed text is complete (away_message: 0.30 / 0.022 from f27 → ~f56).
- **`playSticker {renderServer: true, period, rate}`** (voice_to_text, DECISIONS 42): the chat sticker's frames are
  prerendered (rlottie at the node's 384 px, off the main thread; warm-up ~50 ms, cached per file) and played as a
  `contents` keyframe animation of the sticker node's image view, key k = clip frame k (mod `period`, default the
  file's frame count; with `rate` ≠ 1 the clip length − 1) from half a frame before its vsync. A main-thread step lands
  3-5 ms after the render server's vsync picture in the simulator, and the normaliser then shows the older picture for
  some slots (holds); on the render server both pictures of a refresh show the same frame. A loop fitted to the clip:
  one play from the lead with `rate` = loops × frames / (N − 2) and `period` N − 2 — the normaliser maps f0 from a fresh
  capture and the rest of the clip one capture behind, so f(N−1) shows key N − 2 (voice_to_text: frame 95, rate
  672/658, period 658 → phase 30 at f0 and f659). A re-phase beat is only invisible while the sticker is off screen.
- **`confirmSentMessages {newest: true}`** (voice_to_text): the sends are numbered above the chat's top cloud id instead
  of 1_000_000 + local id (TelegramCore `offlineDemoConfirmPendingMessages(newest:)`). Postbox re-sorts a cloud space by
  id whenever it refills it (`OrderedHistoryViewEntries.fixMonotony`; any in-place update of a message is a remove +
  insert), so a send numbered below the scripted arrivals (1_900_000 up) jumped above them at its next update.
- **Hidden one-frame holds**: `finish_clip.py verify` tests holds on the whole frame, so a sticker animating anywhere
  masks a stalled slide or effect. `pipeline/tools/local_holds.py <video> --scale 1` lists frames where most of the
  blocks moving on both sides stand still for one frame (turning points of a waving sticker also show: look at them).
- **pm_noforwards (DECISIONS 52)**: script `sheetInCrop` also lays the Disable Sharing sheet (`PeerCopyProtectionInfoScreen`)
  out compactly (46 pt less) with its button 10 pt above `usefulHeight`. `removeRestrictedItems {items, speed,
  hideAfterFrames, collapseDelay, tipDelay}` (`OfflineDemoNoForwardsDust.swift`): the rows' pictures go to the dust at
  their own frames, the rows hide `hideAfterFrames` display frames later, and the menu is updated IN PLACE — the armed
  menu carries the id `offlineDemo.noForwards`, each removed row becomes an empty action 0 pt high (same count and kinds,
  so `ContextControllerActionsStackNode.replace` keeps the list and relayouts with its spring instead of pushing a new
  list sideways), and `tipDelay` s later the same list with the footer, which a demo branch of that in-place path takes.
- **peer_colors (DECISIONS 58)**: 13.2's push lifts both bars' contents into a layer above the two screens
  (`NavigationTransitionCoordinator.maybeCreateNavigationBarTransition`), so anything added to the lower screen's view
  (the colour studio) is drawn under its own bar during the push. `ChatControllerImpl.demoSlidesNavigationBar` (set by
  the studio's profile push, cleared by `studioOut`) returns no `navigationBarTransitionSource`: the bar slides with its
  screen. A profile colour / pattern change on `PeerInfoScreen` lays out immediately under one 0.17 s CATransition
  fade of the screen (`PeerInfoScreenNode.updateData`, demo only): production animates such updates on a 0.3 s spring
  (its business-hours comparison is inverted, so `infoUpdated` is true for every user without hours) while the cover
  switches at once, so the buttons, the bar's glass and "online" showed the old colour for 5-10 frames.
- A clip whose screen never rests and whose first motion is a whole-screen change (the studio's blur at 0.5 s) cannot
  use the region anchor for a later beat: the anchor is the FIRST motion after `--still` of stillness in the region.
  Measure the beat's first change in the raw take and pass `--frame0` (peer_colors: push onset − tap − 0.064 s).
- **`prerenderEffects`** (effects, DECISIONS 46): message effects play from prerendered frames on the render server —
  `ChatMessageItemView.offlineDemoEffectLayer`; the first play of an effect file (the warm-up pass) renders its lottie
  frames off the main thread at the renderer's 1.4 px/pt and lets the app play it; later plays are a discrete
  `contents` keyframe animation whose key k starts half a frame before the k-th vsync (`displayLink.targetTimestamp -
  0.5/60`; an unaligned begin aliased into holds). Removed the simulator renderer's periodic drops (1 frame in ~10).
- **`historyPreloadMargin {margin}`** (no_ads, experimental): widens CoreList's load band of the chat history
  (`CoreVirtualListView.preloadMargin`, default 160 pt) via `ChatHistoryListNodeImpl.offlineDemoSetPreloadMargin`. It
  did not cure the flings' stalls (the rows' synchronous display on entering the visible rect is the cost); unused.
- **rich_formatting (DECISIONS 55)**, `OfflineDemoRichFormattingReveal.swift`: `richEditorAnimate {italicBlock, photo,
  photoDuration, fade}` arms a pass; `demoWrapInsert('photo'|'table')` wraps the editor's inserts (photo flight out of the
  paperclip on CA above the toolbar, riding the scroll; the real block shown at landing); `richEditorReveal {blocks,
  atEnd, stagger, fade}` inserts blocks under a cover in the screen colour and fades it; `richEditorScroll {from, to,
  curve[4], renderServer, endOffset}` = one bounds.origin.y CA animation of the editor's scroll view with the model
  offset following per tick (the warm-up measures the document end; it stops measuring 0.1 s before the scroll ends).
- `OfflineDemoScript.debugLog` — a line for `autopilot.log` from code that has no runner at hand.
- **emoji_status (DECISIONS 59)**, `OfflineDemoEmojiStatusReturn.swift`: `profileScroll {by, duration, easing, wait}` scrolls
  the profile on top by setting its scroll view's offset every frame (the screen collapses its header as under a finger);
  a profile opened from a chat's title is lent to the expansion until that spring rests (~0.77 s after the push starts)
  and puts every offset back meanwhile (`PeerInfoScreenNode.isLentToExpansion` — why the stage-1 scroll and drag did
  nothing), so the clock starts on the first frame whose offset stays. `selectRootTab {tab}` selects a root tab under the
  pushed screens (its switch animations removed: off the window Core Animation would start them on the pop's first
  frames) so a later `open settings` pops straight onto it; it arms `PeerInfoScreenImpl.demoImmediateOffWindowUpdates`
  (an off-window profile / Settings lays its data updates out at once). The script key `usefulHeight` also puts a
  group's newest message (a sticker) above the composer inside the 603-pt window.
- **wallpapers (DECISIONS 56)**, `OfflineDemoWallpapersStage2.swift`: `wallpapersSetup {deferUpload, uploadDuration,
  holdUploadingWallpaper, prerenderEffect}` — `deferUpload` arms `OfflineDemoWallpaperUpload.deferStart`
  (WallpaperGridScreen `uploadCustomPeerWallpaper`, an `.asset` only): "Apply for Me and …" closes the preview at once
  and the upload (whose offline progress starts when it is added; `uploadDuration` =
  `TelegramOfflineDemo.wallpaperUploadDuration`) waits for `startWallpaperUpload`, so "Setting new wallpaper… N%" counts
  from 0 % in the visible chat; `holdUploadingWallpaper` keeps the chat's wallpaper during the upload (ChatControllerImpl's
  uploading-wallpaper signal; the product shows the uploading picture at once): the peer's data brings the new one at
  100 % with the background's own 0.3 s cross-fade; `prerenderEffect` renders an emoji's full-screen effect off the
  main thread in the warm-up. `playEmojiEffect {emoji, fadeAt, fade, prerendered}`: the newest incoming lone emoji plays
  its effect (`.animatedEmojiAnimations` index 1, the profile's `emojiEffects`) at the product's frame, from those frames
  on the render server (`ChatMessageItemView.offlineDemoEffectLayer`), faded out from `fadeAt`. A custom-emoji file (the
  demo's ❤️‍🔥) plays no effect of its own on arrival: the product plays it only for an emoji drawn as text. In a chat
  with a demo theme, everything accent-coloured depends on the accent fix above (not on this code): the theme sheet's
  Apply Theme / Choose Wallpaper from Photos button (the stage-1 take predates the fix: a blank sheet), the profile's
  username and phone values, "online".
- Build cost: an edit in `TelegramCore` rebuilds nearly everything (~35 min); keep new flags in TelegramUI or as a static
  on the leaf UI class (`ChatEmptyNode.offlineDemoPlainCardColor`).
