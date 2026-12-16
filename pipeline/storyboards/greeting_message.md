# greeting_message — storyboard (iOS + Android)

Sources: `premium_promo_videos/ios/greeting_message.mp4`, `premium_promo_videos/android/greeting_message.mp4`.
Frame numbers are SOURCE frame indices at 60 fps. motion.csv line k is the diff of frame k+1 against frame k, so "rises at frame N" means frame N is the first frame that differs.

## 1. Summary

The clip demonstrates **Telegram Business: Greeting Messages**, which automatically send a greeting to new customers (iOS `Premium.Business.Greetings.Title/Text`, Android `PremiumBusinessGreetingMessages/Description`: "Create greetings that will be automatically sent to new customers."). We are a new customer who opens an empty chat with the business **"Sweet Bakery 🍰"**. The empty-chat card says "No messages here yet... / Send a message or tap on the greeting below." and shows an animated "Hi" dinosaur greeting sticker. The customer types and sends "Good morning!". The empty-state card fades away, the green outgoing bubble flies up with a "Today" date pill, and about 0.5 s later the business's long auto-greeting ("Welcome to **Sweet Bakery**! 🍰 …") slides in from the bottom. The viewer should notice that **the reply comes instantly and automatically, as soon as the first message is sent**. The clip then holds 1.5 s and returns to the empty chat through a hand-made reset transition, which a real app would never show.

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 720 × 1070 |
| duration | 4.500 s |
| frame count | 270 (frames 0–269) |
| fps | 60 |
| region | TOP of the phone screen: status bar, nav bar, chat, input bar at the bottom edge of the crop. No keyboard visible. |
| status bar | visible (y≈0–95 px): "9:41" on the left; cellular signal (4 bars, full), Wi-Fi (full), battery (full, black) on the right. No carrier name, no percentage. |
| theme | light (default day theme, green/yellow gradient pattern wallpaper) |
| seam (first vs last, mean abs diff) | 1.02528 |
| codec | H.264 Main, yuv420p, bt709, ~5.2 Mbit/s, keyframes every 60 frames (0, 60, 120, 180, 240) |
| loop clean | no. The frames look the same to the eye, but the seam is above the 0.5 threshold. The difference comes from the sticker's animation frame plus compression noise on the wallpaper pattern edges. |

### Android
| property | value |
|---|---|
| pixel size | 720 × 1070 |
| duration | 4.500 s |
| frame count | 270 (frames 0–269) |
| fps | 60 |
| region | TOP of the phone screen: blue toolbar starts at y=0, then chat and input bar at the bottom edge of the crop. No keyboard visible. |
| status bar | **NOT visible.** The toolbar (y≈0–150 px) starts at the very top. This partly refutes the placement fact: the region is the top of the screen, but there is no status bar. The remake must add the standard Android status bar. |
| theme | light (blue toolbar, same green/yellow pattern wallpaper as iOS) |
| seam | 1.0374 |
| codec | H.264 Main, yuv420p, bt709, ~5.2 Mbit/s, keyframes every 60 frames |
| loop clean | no (same reason as iOS) |

Placement fact: **confirmed for the top region on both platforms.** The status bar is only present on iOS.

Below the header, the chat content (wallpaper, card, sticker, bubbles) sits at identical pixel positions on both platforms. motion.csv is nearly identical frame for frame. So the Android clip was composited from the same chat animation as iOS, with only the header, input bar and fonts swapped.

## 3. Timeline

Both platforms share the **same timeline** (motion curves match within ±0.4 at every frame). Times are frame/60.

### iOS
| # | start frame | time (s) | end frame | duration | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 29 | 30 f (0.50 s) | Empty chat with "Sweet Bakery 🍰". Centered empty-state card: "No messages here yet..." / "Send a message or tap on the greeting below." with the animated dino sticker. Input shows the "Message" placeholder, paperclip, smiley and mic. | no | Greeting sticker (dino with mouth open, "Hi" speech balloon; the balloon shrinks and disappears, the mouth closes into a grin). motion ≈0.5–0.7. |
| 2 | 30 | 0.500 | 33 | 4 f | The placeholder "Message" disappears (field becomes active, empty). Mic icon turns blue and morphs into the blue circular send button (frames 31–35, completes by ~36). | no (in the original). Remake: add a tap on the input field just before frame 30. | Placeholder, mic→send morph, sticker |
| 3 | 34 | 0.567 | 57 | 24 f (0.40 s) | Typing "Good morning!" character by character: G@34, Go@37, Goo@39, Good@41, "Good "@43, Good m@44, Good mo@45, Good mor@47, Good morn@49, Good morni@50, Good mornin@52, Good morning@54, Good morning!@57 (about 1.8 frames per character, 33 chars/s). | no | Input text, sticker |
| 4 | 58 | 0.967 | 90 | 33 f (0.55 s) | Hold with typed text. The sticker keeps playing: the dino grins, raises its head and peeks with one eye. Stronger sticker motion from frame 84 (motion 1.1–1.25). | no | Sticker only |
| 5 | 91 | 1.517 | ~104 | ~14 f | **Send.** At 91 the text nudges right. At 92–93 the text detaches from the field as a green outgoing bubble "Good morning! 9:41 ✓✓" and flies up/right to the bottom of the chat. The "Message" placeholder returns at 93. Send button morphs back to mic (93–99). "Today" date pill appears above the bubble (from ~94). The empty-state card scales down and fades out with the sticker (shrink starts ~91, card-region diff rises at 90–91; mostly gone by ~101; the dino appears to sink into the water). The wallpaper gradient starts its shift animation at ~93. | no (in the original; the send tap is implied). Remake: add a tap on the Send button at ~frame 89–91. | Bubble (flight from input to list), placeholder, send/mic morph, date pill, card scale+fade, sticker, wallpaper gradient |
| 6 | ~105 | 1.75 | 121 | ~17 f | Bubble settled. The wallpaper gradient finishes easing (motion falls 0.7 → 0.04 at 117–118). Frame 120 has a tiny whole-frame blip: it is an H.264 keyframe (GOP 60), not content. | no | Wallpaper gradient (ease-out) |
| 7 | 122 | 2.033 | 150 | 29 f (0.48 s) | **Auto-greeting arrives.** The incoming white bubble "Welcome to **Sweet Bakery**! 🍰 …" (timestamp 9:41) enters from the bottom edge and slides up (top edge first visible at 123, "Welcome to" line at 124). It pushes "Today" and "Good morning!" up about 367 px (Today pill centre y≈879 → 512, outgoing bubble y≈938 → 572 native px) until the full bubble is visible above the input bar (motion peak 13.5 at ~130–131, ease-out, 0 at 151). The wallpaper gradient animates again. | no | Incoming bubble, outgoing bubble + date pill (scroll up), wallpaper gradient |
| 8 | 151 | 2.517 | 240 | 90 f (1.50 s) | **Static hold** on the final state. Frames 180 and 240 have a tiny 0.14 blip: these are H.264 keyframes (keyframes at 0, 60, 120, 180, 240; GOP 60), i.e. an encoder artifact, not content. | no | nothing |
| 9 | 241 | 4.017 | ~253 | ~13 f | **Loop-reset transition (edited, not app behaviour).** The greeting bubble slides out to the LEFT and "Good morning!" slides out to the RIGHT (thin remnants still at both edges at 252, fully off by ~253). "Today" fades (gone by ~244). At the same time the empty-state card fades and scales in at the center (faint at ~244, full by ~249–250), with the sticker already mid-animation (peeking pose). The wallpaper gradient moves back to the start position, abruptly (wallpaper-only region diff ~12–15 per frame at 241–246, much faster than the app's own gradient animation). motion peak 11.4 at 243–244. | no | Both bubbles (horizontal slide-out), date pill fade, card scale/fade-in, sticker, wallpaper gradient |
| 10 | ~254 | 4.233 | 269 | ~16 f | The sticker plays to the clip's start pose: mouth opens, "Hi" balloon pops in (visible from ~262), matching frame 0. Wallpaper settles (motion ≈0.5–0.8). | no | Sticker, residual gradient |

### Android
| # | start frame | time (s) | end frame | duration | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 29 | 30 f | Same as iOS #1. Android chrome: blue toolbar with back arrow, avatar, "Sweet Bakery 🍰" / "last seen just now", ⋮ menu. Input: emoji/sticker icon on the left, "Message", paperclip, mic. | no | Sticker |
| 2 | 30 | 0.500 | 33 | 4 f | Placeholder disappears. Mic turns blue and morphs into the blue paper-plane send icon (32–35). The paperclip shrinks/fades out (32–~39; tiny remnant visible until 38). | no (remake: tap on field) | Placeholder, mic→send morph, attach icon fade |
| 3 | 34 | 0.567 | 57 | 24 f | Typing "Good morning!" with the same character onsets as iOS. | no | Text, sticker |
| 4 | 58 | 0.967 | 90 | 33 f | Hold with text, sticker plays. | no | Sticker |
| 5 | 91 | 1.517 | ~104 | ~14 f | Send. Same as iOS. The paperclip reappears and the plane morphs back to the mic (93–~98). | no (remake: tap on the send plane ~89–91) | Same as iOS #5 + attach icon |
| 6 | ~105 | 1.75 | 121 | ~17 f | Settle | no | Wallpaper gradient |
| 7 | 122 | 2.033 | 150 | 29 f | Greeting bubble slides in from the bottom (same as iOS) | no | Same as iOS #7 |
| 8 | 151 | 2.517 | 240 | 90 f | Static hold (blips at 180, 240 = 0.15/0.14 are H.264 keyframes, GOP 60) | no | nothing |
| 9 | 241 | 4.017 | ~253 | ~13 f | Reset transition (same as iOS) | no | Same as iOS #9 |
| 10 | ~254 | 4.233 | 269 | ~16 f | Sticker returns to the start pose | no | Sticker |

## 4. Screens & UI

One screen on both platforms: **a private chat with the business "Sweet Bakery 🍰"**, seen from the customer side. In order: empty state, typing, sent message, greeting received, then the reset transition back to the empty state.

Elements in order of appearance:
- iOS: status bar; nav bar with "‹ Back" (blue), centered title "Sweet Bakery 🍰" (bold, black), subtitle "last seen just now" (grey); round avatar on the right.
- Android: blue toolbar with a white ← back arrow, round avatar, title "Sweet Bakery 🍰" (white, bold) and subtitle "last seen just now" (light blue-white), ⋮ overflow on the right.
- Wallpaper: green/yellow gradient with the default Telegram doodle pattern.
- Empty-state card: semi-transparent dark rounded rectangle with a bold white title, a white two-line subtitle and the animated sticker.
- Input bar. iOS: paperclip, rounded field "Message" with a smiley inside, mic, which becomes a blue circular ↑ send button. Android: smiley/sticker icon, "Message", paperclip, mic, which becomes a blue paper plane.
- "Today" date pill (semi-transparent dark, white text).
- Outgoing bubble: light green, "Good morning!", time "9:41" and green double check (read).
- Incoming bubble: white, multi-line greeting, time "9:41", tail at the bottom left.

| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui chrome | status bar time | iOS (Android: no status bar) |
| Back | ui chrome | nav bar back button | iOS |
| Sweet Bakery 🍰 | user content (business name with emoji) | nav bar / toolbar title | both |
| last seen just now | ui chrome | title subtitle | both |
| No messages here yet... | ui chrome | empty-state card title | both |
| Send a message or tap on the greeting below. | ui chrome | empty-state card subtitle (2 lines: "Send a message or tap on the" / "greeting below.") | both (NB: current Android string is "Send a message or tap the greeting below.") |
| Hi | sticker artwork (baked into the sticker) | speech balloon in the sticker | both |
| Message | ui chrome | input placeholder | both |
| G → Go → Goo → Good → Good m … → Good morning! | user content (typed) | input field | both |
| Today | ui chrome | date pill | both |
| Good morning! | user content | outgoing bubble | both |
| 9:41 | ui chrome (message time) | outgoing bubble, with ✓✓ | both |
| Welcome to **Sweet Bakery**! 🍰 | user content (greeting line 1; "Sweet Bakery" bold) | incoming bubble | both |
| (empty line) | user content | incoming bubble | both |
| We're thrilled to have you here. If you have any questions about our menu, special dietary options, or would like to place an order, please let us know. Our team is here to help you find the perfect treat. How can we make your day sweeter? | user content (greeting body) | incoming bubble. Wraps on both into 7 lines: "We're thrilled to have you here. If you / have any questions about our menu, / special dietary options, or would like / to place an order, please let us know. / Our team is here to help you find the / perfect treat. How can we make your / day sweeter?" | both |
| 9:41 | ui chrome (message time) | incoming bubble | both |

No counters, badges or unread marks are visible.

## 5. Assets

| asset | type | description | animated | where | platform | source |
|---|---|---|---|---|---|---|
| Sweet Bakery avatar | avatar | Circle: the Apple-style 🍰 shortcake emoji artwork (cream/sponge layers, strawberry on top), enlarged, on a flat bright pink/magenta (#F070F0-like) background. Diameter ≈66 px on iOS (nav bar right), ≈84 px on Android (toolbar, x≈128–212) | no | nav bar right (iOS) / toolbar left (Android) | both | custom content (needs file, square JPG/PNG ≥ 640 px; can be produced from the 🍰 emoji on pink) |
| Greeting "Hi" dino sticker | sticker | Green cartoon dinosaur/crocodile with a red back crest, yellow belly, standing in a small blue water pool. Opens its mouth with a "Hi" speech balloon, closes it, grins, peeks with one eye, sinks/emerges | yes (TGS/Lottie, 60 fps) | empty-state card | both | Telegram's greeting sticker (server-provided greeting stickers list, not bundled). Needs the exact .tgs file + document id. The set name is not identifiable from the frames. |
| 🍰 shortcake emoji | emoji (static Apple-style) | Slice of shortcake | no | in the title next to the name, and in the greeting line 1 | both | Unicode emoji. Telegram's bundled emoji image on Android; system Apple emoji on iOS. Not a custom emoji. |
| Chat wallpaper | wallpaper | Telegram default pattern ("doodles": food, animals, toys) over a 4-colour gradient in green/yellow tones that shifts when messages are sent or received | yes (gradient animation on send/receive) | chat background | both | Telegram's own default wallpaper (iOS built-in default; Android must be set to the same pattern and colours) |
| Read double check ✓✓ | icon | green double check | no | outgoing bubble | both | bundled |
| Input bar icons | icons | iOS: paperclip, smiley, mic, blue circular ↑ send. Android: sticker-smiley, paperclip, mic, blue paper plane | morphs | input bar | per platform | bundled |
| Status bar | system | 9:41, signal, Wi-Fi, battery | no | top (iOS only) | iOS (Android needs one in the remake) | system / demo-mode override |

## 6. Loop

- Seam: iOS 1.025, Android 1.037. Both are above 0.5, so **not a perfect loop**. To the eye the first and last frames are identical: same empty card, same "Hi" sticker pose, empty input. The residual difference is the sticker sub-frame pose plus encoding noise across the wallpaper pattern. The loop is closed artificially by an edited reset transition (frames 241–269: bubbles slide out sideways, card scales back in).
- Required equality for a perfect remake loop: the empty chat, with no messages and no "Today" pill. Also equal: the empty-state card at full opacity, the sticker at exactly the same animation frame, the input empty with the "Message" placeholder and mic (not send), and the same wallpaper gradient phase.
- How to design the return:
  - (a) Keep the original idea: after the hold, delete or clear the two messages. Choose one of two ways. One is a real "Clear history"/delete, which the app animates with its own deletion animation, after which the empty-state card reappears. The other is an AE reset transition like the original. With either, the sticker must be at the same TGS frame at clip frame 269 as at clip frame 0, so start the recording with the sticker at a known frame. Either force the sticker to a fixed frame and play it with a fixed period (the sticker loop length must divide evenly into the time the card is visible), or crossfade the last ~10 frames into the first in the edit.
  - (b) Make the empty state's start frame be the frame the card reappears in, and cut the video so that the first frame equals the post-reset frame.
  - The wallpaper gradient animates on every send/receive in the app (iOS), so the gradient phase changes by one step per message. Two messages plus deletions do not necessarily return to the same phase. Either disable the gradient animation in demo mode, or force the gradient phase back at reset.

## 7. iOS vs Android

- Scenario, order, timing and content are **identical** (same frame onsets for every beat; the chat area is the same composite).
- Chrome differs:
  - iOS shows the status bar (9:41, signal, Wi-Fi, battery); Android has none.
  - iOS nav bar: light grey with "‹ Back", centered title, avatar on the right. Android: blue toolbar with ←, avatar on the left, left-aligned title, ⋮.
  - iOS input: paperclip on the left, smiley inside the field, mic → blue circle ↑. Android input: sticker-smiley on the left, paperclip + mic on the right, mic → blue paper plane, paperclip hides while typing.
- Fonts: iOS SF Pro; Android Roboto (the bubble text on Android is Roboto, at the same positions).
- Android's visible chat area is taller: the toolbar ends at y≈150 vs y≈188 on iOS, and more wallpaper shows at the top.
- Wording: both show "Send a message or tap on the greeting below." The current Android string (`NoMessagesGreetingsDescription`) is "Send a message or tap the greeting below.", so the remake text will differ on Android.
- Length: both 270 frames.

## 8. Old-design elements

- iOS:
  - Classic opaque light-grey nav bar with a text "‹ Back" button and the avatar on the right. Current iOS builds (iOS 26-era Telegram) may use the glass/floating header with round buttons. **Unknown until checked in the telegram-ios-master build.**
  - Old input panel: separate paperclip outside the field, smiley inside, mic. The current panel may be a floating rounded/glass panel with different icon shapes. Unknown.
  - The blue circular send arrow style may differ.
  - The status bar has a full-black battery and no Dynamic Island area. On iPhone 18 Pro (402 pt) the status bar is taller and the time is offset around the island.
- Android:
  - The flat blue (#527DA3-like) toolbar with a white title is the classic default blue theme. The current default theme may render differently (colour, avatar size, title weight). Unknown.
  - No status bar.
  - The empty-state wording is outdated.
  - The input bar icon set (sticker-smiley, paperclip, mic, plane) may have changed shape/positions.
- Both:
  - Bubble shapes with tails, the date pill style, the empty-state card size/radius/opacity and the greeting-sticker card layout may differ in current builds.
  - Bubble/empty card corner radii unknown.
  - The wallpaper gradient colours/pattern may differ from the current default.
  - The send animation (bubble flying out of the input) exists in current iOS. On Android the bubble-from-input animation is also native, but the old Android clip reused the iOS motion, so real Android timing will differ.
  - The reset transition (bubbles sliding apart sideways) is not an app animation.

## 9. Demo-mode requirements

Seed offline:
- Own account (the customer). Premium status is not needed for the customer. The feature belongs to the business account, which has Business/Premium.
- Peer user "Sweet Bakery 🍰": a user, not a bot, with the avatar photo and the presence/status "last seen just now". Ideally marked as a business account with a greeting message configured (text and entities as in §4, with a bold entity on "Sweet Bakery").
- Chat with this peer: **empty history**, so that the empty-state "greeting sticker" card is shown.
- Greeting sticker list: the specific dino "Hi" sticker document (TGS) must be returned as the chat's greeting sticker deterministically, not randomly.
- Wallpaper: default pattern + gradient (same on both platforms). Light theme.
- Time 9:41 for the status bar and message times. Date "Today".

Must work without network:
- Sending a text message: it goes immediately to sent, then read (✓✓ green), with no clock icon/spinner.
- An injected incoming message arrives ~30 frames (0.5 s) after the send animation starts. In the original, the send starts at 91 and the greeting begins at 122. It should play the normal "new incoming message" insertion and scroll animation.
- Empty-state card disappearance animation on the first message.
- Greeting sticker playback.
- Wallpaper gradient animation, or a deterministic version of it.
- A reset path for looping: delete/clear both messages, then the empty state returns.

Scripted interactions (source-frame timing to preserve):
1. Tap on the input field at ~frame 26–29. Needs a visible tap indicator. The field must activate (placeholder clears at 30). Keyboard handling: the original crop has no keyboard, and the input bar sits at the bottom edge of the crop. Decide whether the keyboard opens (in a 402 pt-wide, 603 pt-tall top crop of an 874 pt screen, an open keyboard would put the input bar mid-crop and show the keyboard's top), or whether the field is focused without a keyboard (hardware-keyboard mode on the simulator, `-hideKeyboard` / demo flag). **Open decision.**
2. Type "Good morning!" from 34 to 57 (13 characters, ~1.8 f each).
3. Hold until ~90.
4. Tap Send at ~frame 89–91 (with a tap indicator).
5. Incoming greeting injected so its animation starts at 122 and settles by 150.
6. Hold 151–240.
7. Reset to the empty state, 241–269, ending exactly at frame-0 state.

## 10. Localization

UI strings (from the app language packs):
- iOS:
  - "Back" `Common.Back`
  - "last seen just now" `LastSeen.JustNow`
  - "No messages here yet..." `Conversation.EmptyPlaceholder`
  - "Send a message or tap on the greeting below." `Conversation.GreetingText`
  - "Message" `Conversation.InputTextPlaceholder`
  - "Today" (date header; `Weekday.Today` or the chat date formatter)
  - time "9:41" (locale time format; may become 09:41 in 24 h locales)
  - status bar time
- Android:
  - "last seen just now" (`LastSeenFormatted` + `LessMinuteAgo`, or the equivalent; key to confirm in code)
  - "No messages here yet..." `NoMessages`
  - "Send a message or tap the greeting below." `NoMessagesGreetingsDescription`
  - "Message" `TypeMessage`
  - "Today" (date header formatter; key to confirm)
  - message time "9:41"

Content strings (need a translation per language):
- Business name "Sweet Bakery" (+ 🍰 emoji, keep the emoji)
- Typed/outgoing message "Good morning!"
- Greeting line 1 "Welcome to **Sweet Bakery**! 🍰" (bold range must follow the translated name)
- Greeting body "We're thrilled to have you here. If you have any questions about our menu, special dietary options, or would like to place an order, please let us know. Our team is here to help you find the perfect treat. How can we make your day sweeter?"

Length/timing notes:
- The typed "Good morning!" takes 24 frames at ~1.8 f/char. Longer translations (e.g. "Доброе утро!" 12, "Bom dia!" 8, "Guten Morgen!" 13, "صباح الخير!") change the typing duration. Either keep the per-character rate and shift later beats, or fix the window to frames 34–57 and vary the per-char rate. The second keeps the 270-frame clip length.
- The greeting body is 7 lines in English and fills almost the whole visible chat. Long languages (de, ru, uk, es, pt, it, fr) may wrap to 8–10 lines and push "Good morning!" and "Today" off the top of the 603 pt crop, or above the nav bar. Keep translations at about the same character count (~240 chars), or allow it if the top of the outgoing bubble still remains visible.
- The empty-state subtitle can wrap to 3 lines in some languages, which changes card height.
- RTL languages (ar, fa, he) mirror bubble sides and the input bar.

## 11. Verification

Independent check against the frames, motion.csv, ffprobe and region-cropped frame diffs (iOS and Android).

What was checked:
- **Format.** ffprobe on both originals: 720×1070, 60/1 fps, 270 frames, H.264 Main yuv420p bt709, about 5.2 Mbit/s, keyframes at 0/60/120/180/240. seam.txt: iOS 1.02528, Android 1.0374. All confirmed.
- **Region, status bar and theme.** iOS: status bar y≈0–95 (9:41, 4-bar signal, Wi-Fi, full black battery), nav bar to y≈188. Android: no status bar, blue toolbar y=0–150. Light theme, same green/yellow doodle wallpaper. All confirmed.
- **Motion onsets.** Strict rule (>0.3 after ≥10 frames ≤0.3), both platforms: one onset, at frame 241, which is row 9. Near-onset at frame 122 (9 quiet frames 112–120), which is row 7. The sticker keeps motion at 0.45–1.25 through frames 0–110, so rows 2–5 cannot show onsets in the global curve. I checked them on input-bar crops instead:
  - placeholder clears at 30
  - mic→send 31–35
  - every typing onset G@34 … !@57 confirmed on both platforms
  - input bar changes at 91
  - Android paperclip shrinks from ~33, with a remnant until 38
  
  Rows with no motion: row 8 (by design). No unexplained onsets.
- **Strings.** Read on iOS f_00000, f_00090, f_00120, f_00156 and the typing/send/reset strips. Read on Android f_00000, f_00156 and the typing/send/toolbar strips. All §4 strings match verbatim, including the 7-line wrap of the greeting body and "Send a message or tap on the / greeting below." on both platforms.
- **Assets.** No missing asset (avatar, Hi dino TGS, 🍰 emoji, doodle wallpaper, bundled icons).
- **iOS vs Android differences.** Header, input bar, fonts (Roboto in Android bubbles), toolbar heights (188 vs 150) and identical chat-area positions (Today pill y≈512, bubbles identical on f_00156) are all confirmed.

What was wrong, and what I corrected:
1. Row 7 (iOS): the scroll distance was "about 545 px". The measured value is **~367 px** (Today pill 879→512, outgoing bubble 938→572). I also added that the greeting's top edge is first visible at 123.
2. Rows 6 and 8: the blips at 120, 180 and 240 were "cause not visible". They are **H.264 keyframes (GOP 60)**, i.e. encoder artifacts. I added the codec row to §2.
3. Row 9: bubbles "fully off by ~252" → remnants still at 252, off by ~253. Card "faint at 243" → ~244. I added that the wallpaper gradient snaps back abruptly (region diff 12–15 per frame at 241–246).
4. Row 5: I made the card shrink start more precise (~91) and the wallpaper gradient start (~93).
5. §5 avatar: the avatar is the Apple-style 🍰 emoji artwork, enlarged on a flat pink/magenta circle. I added its sizes (≈66 px iOS, ≈84 px Android).

What did not change: the timeline structure, all typing frames, the strings, loop analysis, demo requirements and localization.
