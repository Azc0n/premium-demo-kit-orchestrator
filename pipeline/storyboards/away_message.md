# away_message — storyboard (iOS + Android)

Sources: `premium_promo_videos/ios/away_message.mp4`, `premium_promo_videos/android/away_message.mp4`.
All frame numbers are SOURCE frame indices at 60 fps (0-based, 0..269).
Note on motion.csv: it has 269 lines; line *i* (0-based) is the difference between frame *i+1* and frame *i* (its pts_time column = frame *i+1*). All onsets below have been cross-checked against exact frames extracted with `select=eq(n,N)`.

## 1. Summary

The clip demonstrates **Away Messages** (Telegram Business): the viewer is a customer opening an empty chat with the business "Sweet Bakery" (last seen 8 hours ago, i.e. the business is away). The chat shows the standard empty-chat greeting placeholder ("No messages here yet..." + a greeting sticker). The customer types "Good evening!" and sends it; the empty state dissolves, the message lands at the bottom of the chat under a "Today" date pill, and about half a second later a long automatic reply from Sweet Bakery slides in ("Thank you for reaching out to **Sweet Bakery**! 🌙 At this moment, we are not available..."). What the viewer must notice: the business is offline, yet the customer instantly receives a polite, personalised automatic reply. The clip then resets (edit-level push transition) to the empty state so it loops.

## 2. Format

### iOS
| Property | Value |
|---|---|
| Pixel size | 720 × 1070 |
| Duration | 4.500 s |
| Frame count | 270 |
| fps | 60 |
| Region | TOP of the phone screen (status bar, nav bar, chat). NB: the input panel is also visible at the bottom edge of the crop (y≈990–1070), i.e. the chat is laid out in a short (~557 pt) window rather than being a literal crop of a full-height screen |
| Approx. scale | ≈1.92 px/pt → layout ≈375 pt wide, visible height ≈557 pt (estimated from status bar 54 pt + nav bar 44 pt ≈ 188 px) |
| Status bar | Visible, static: "9:41" (left), cellular 4 bars, Wi-Fi, battery full (no percentage), white glyphs on #1A1A1C; no Dynamic Island drawn |
| Theme | Dark (night), dark "math" pattern wallpaper, cyan-blue outgoing bubbles (#25A9D7) |
| Seam (first vs last) | 1.02393 |
| Loop clean | Yes in practice (motion-continuous): last→first difference 0.83 equals a normal one-frame step of the animating sticker (frame 268→269 is also 0.83). Strictly > 0.5 only because the sticker keeps animating across the seam |

### Android
| Property | Value |
|---|---|
| Pixel size | 720 × 1070 |
| Duration | 4.500 s |
| Frame count | 270 |
| fps | 60 |
| Region | TOP of the phone screen (status-bar band, action bar, chat), input panel visible at the bottom edge, same short-window layout as iOS |
| Approx. scale | action bar + status band ≈150 px (≈80 dp) → ≈1.88 px/dp → ≈384 dp wide |
| Status bar | Band present (~0–40 px, #212123) but EMPTY: no clock, no icons |
| Theme | Dark (night), same math wallpaper, periwinkle/indigo outgoing bubbles (#646BEF) |
| Seam | 1.02974 |
| Loop clean | Yes in practice (motion-continuous, same reasoning as iOS: last→first 0.84 ≈ normal sticker step 0.81) |

## 3. Timeline

Both platforms share exactly the same timing (motion curves match within ±0.5 per frame); one table each for completeness.

### iOS
| # | start frame | time (s) | end frame | duration | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 29 | 30 f / 0.50 s | Empty chat with Sweet Bakery. Centre card: "No messages here yet..." / "Send a message or tap on the greeting below." + greeting sticker (blue heart balloon). Input bar idle with "Message" placeholder. Sticker in "hearts" phase: eyes closed smiling, pink hearts float around (f0–~24), then hearts disappear and it winks (~f36). | no | greeting sticker (animated TGS) only |
| 2 | 30 | 0.500 | 33 | 4 f | Input field becomes active WITHOUT a keyboard: "Message" placeholder disappears at f30; mic button shrinks (f31–32) and the blue circular send button (white up-arrow) pops in (f33 small → full size by ~f37). No caret visible. | no | placeholder, mic→send morph, sticker |
| 3 | 34 | 0.567 | 57 | 24 f / 0.40 s | Typing "Good evening!" (≈1.8 f/char). Visible text onsets: f34 "G", f37 "Go", f39 "Goo", f41 "Good", f44 "Good e" (space not separately visible), f45 "Good ev", f47 "Good eve", f49 "Good even", f50 "Good eveni", f52 "Good evenin", f54 "Good evening", f57 "Good evening!". | no | input text, send button scale-in finishing, sticker (eyes open, looking around from ~f48) |
| 4 | 57 | 0.950 | 90 | 34 f / 0.57 s | Hold with full text "Good evening!" in the field, send button visible. | no | sticker only |
| 5 | 91 | 1.517 | 113 | 23 f / 0.38 s | SEND. f91 text nudges right; f92 an outgoing bubble "Good evening! 9:41 ✓✓" appears over the field (text-to-bubble transition); f93 "Message" placeholder returns, send button morphs back to mic (f93–97), "Today" pill fades in; bubble rises to the bottom of the message list (settles at y≈478 px centre by ~f104); simultaneously the empty-state card (with sticker) shrinks and fades out (f92–~101, gone by f102). Double checkmarks are shown immediately (read). Residual motion < 0.15 from f110. | no (no tap ring; the send happens with no visible touch) | outgoing bubble (position/scale), Today pill (fade), empty-state card (scale-down + fade), mic/send morph, placeholder |
| 6 | 114 | 1.900 | 119 | 6 f | Near-static: sent bubble at bottom, rest of chat empty. | no | — |
| 7 | 120 | 2.000 | 150 | 31 f / 0.52 s | AWAY MESSAGE ARRIVES. Incoming bubble (12 lines) slides up from behind the input panel, pushing "Today" and "Good evening!" up (outgoing bubble from y≈478 px to y≈237 px; Today pill from y≈448 to y≈207). Settles at f150 (spring-like ease-out; largest movement f126–f136). | no | incoming bubble, outgoing bubble, Today pill (whole list scroll) |
| 8 | 151 | 2.517 | 240 | 90 f / 1.50 s | Static hold on the result (header, Today, outgoing, full away message, idle input). Only an imperceptible 0.18 blip at f180 (encoding noise; nothing visibly changes). | no | nothing |
| 9 | 241 | 4.017 | ~253 | ~13 f / 0.22 s | LOOP RESET (edit-level transition, not an in-app animation): the whole message layer (Today pill + both bubbles) accelerates to the right and pushes off-screen (f241 +4 px, f243 ≈+20 px, off-screen sliver still visible at the right edge at f250–252); the empty-state card zooms in: first appears faint and small near the top centre at f244, ~85 % size at its place by f245, full size ~f250. Header, wallpaper, input bar stay still. The greeting sticker is in its "hearts" phase as it appears. | no | message layer (x-translate), empty-state card (scale + fade-in), sticker |
| 10 | ~253 | 4.217 | 269 | ~17 f | Empty state again, sticker animating (hearts phase: eyes closed smiling, hearts appear) — continues seamlessly into frame 0. | no | sticker only |

### Android
| # | start frame | time (s) | end frame | duration | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 29 | 30 f | Empty chat, same card + sticker as iOS. Input bar idle: sticker/emoji icon (left), "Message", paperclip, mic. | no | sticker |
| 2 | 30 | 0.500 | 33 | 4 f | Placeholder disappears (f30); mic morphs into the paper-plane send icon (#646BEF) f31–33; paperclip shrinks and fades away (f31–~38). No keyboard, no caret. | no | placeholder, mic→send, paperclip scale-out, sticker |
| 3 | 34 | 0.567 | 57 | 24 f | Typing "Good evening!" — identical onsets to iOS (f34 G, f37 Go, f39 Goo, f41 Good, f44 Good e, f45 Good ev, f47 Good eve, f49 Good even, f50 Good eveni, f52 Good evenin, f54 Good evening, f57 Good evening!). | no | text, sticker |
| 4 | 57 | 0.950 | 90 | 34 f | Hold with full text. | no | sticker |
| 5 | 91 | 1.517 | 113 | 23 f | SEND: bubble emerges from the field (f92), placeholder returns (f93), send→mic and paperclip back (f93–~98), "Today" pill fades in, bubble rises to bottom of list (~f104), empty-state card shrinks/fades (f92–~101). ✓✓ immediately. | no | same as iOS |
| 6 | 114 | 1.900 | 119 | 6 f | Near-static. | no | — |
| 7 | 120 | 2.000 | 150 | 31 f | Away message slides in from below, list pushes up; settles f150. | no | incoming bubble, outgoing bubble, Today pill |
| 8 | 151 | 2.517 | 240 | 90 f | Static hold (imperceptible 0.12 blip at f180). | no | nothing |
| 9 | 241 | 4.017 | ~253 | ~13 f | Loop reset: messages push right off-screen, empty-state card zooms in (same as iOS). | no | message layer, card, sticker |
| 10 | ~253 | 4.217 | 269 | ~17 f | Empty state, sticker animating → loops to f0. | no | sticker |

## 4. Screens & UI

Single screen throughout: the chat with "Sweet Bakery", in two states (empty state ↔ conversation).

Elements in order of appearance:
- iOS: status bar → nav bar (‹ Back | centred title "Sweet Bakery" + 🍰 icon, subtitle "last seen 8 hours ago" | round avatar right) → wallpaper → centred empty-state card (rounded dark translucent panel ~440×470 px) with title, subtitle and greeting sticker → input panel (paperclip outside, black capsule field "Message" with sticker/smiley icon inside on the right, mic outside right; while text present the mic becomes a cyan circle send button with up arrow) → after send: "Today" date pill, outgoing bubble (cyan, tail bottom-right, "9:41 ✓✓") → incoming bubble (very dark translucent #0A100A-ish, white text, "9:41" bottom-right, no checks).
- Android: blank status band → action bar (← back arrow | round avatar | "Sweet Bakery" + 🍰 icon / "last seen 8 hours ago" | ⋮ menu) → wallpaper → empty-state card (same) → input panel (flat #1C1C1C bar: sticker/emoji face icon left, "Message", paperclip, mic; while typing paper-plane send icon, paperclip hidden) → "Today" pill, outgoing bubble (#646BEF, "9:41 ✓✓"), incoming bubble.

| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui chrome | status bar clock | iOS |
| Back | ui chrome | nav bar back button | iOS |
| Sweet Bakery | user content (name) | nav bar / action bar title | both |
| 🍰 (cake slice icon right after the name) | user content (emoji status or emoji in name — undeterminable from frames; drawn in the same flat illustration style as the avatar, so most likely a custom-emoji EMOJI STATUS) | after title | both |
| last seen 8 hours ago | ui chrome (presence) | nav bar subtitle | both |
| No messages here yet... | ui chrome | empty-state card title (bold) | both |
| Send a message or tap on the greeting below. | ui chrome | empty-state card subtitle (2 lines: "Send a message or tap on the / greeting below.") | both |
| Message | ui chrome | input placeholder | both |
| G / Go / Goo / Good / Good e / Good ev / Good eve / Good even / Good eveni / Good evenin / Good evening / Good evening! | user content (typed) | input field, frames 34–57 | both |
| Good evening! | user content | outgoing bubble | both |
| 9:41 | ui (message time) | outgoing bubble, followed by double check ✓✓ | both |
| Today | ui chrome | date pill above the first message | both |
| Thank you for reaching out to **Sweet Bakery**! 🌙 At this moment, we are not available. Please be assured that we will return shortly to add a touch of sweetness to your day! Your interest in our treats means the world to us, and we're excited to serve you as soon as we're back. Stay tuned for our return, and we promise to make your wait worthwhile with our delightful sweets. Thank you for your patience and understanding! | user content (away message; "Sweet Bakery" is bold, the "!" after it is regular; 🌙 = crescent-moon emoji) | incoming bubble | both |
| 9:41 | ui (message time) | incoming bubble, bottom-right, no checks | both |

Line breaks of the away message (for checking layout):
- iOS (12 lines): "Thank you for reaching out to Sweet / Bakery! 🌙 At this moment, we are / not available. Please be assured that / we will return shortly to add a touch / of sweetness to your day! Your / interest in our treats means the world / to us, and we're excited to serve you / as soon as we're back. Stay tuned for / our return, and we promise to make / your wait worthwhile with our / delightful sweets. Thank you for your / patience and understanding!"
- Android (12 lines): "Thank you for reaching out to Sweet / Bakery! 🌙 At this moment, we are not / available. Please be assured that we / will return shortly to add a touch of / sweetness to your day! Your interest / in our treats means the world to us, / and we're excited to serve you as / soon as we're back. Stay tuned for / our return, and we promise to make / your wait worthwhile with our / delightful sweets. Thank you for your / patience and understanding!"

## 5. Assets

| asset | type | description | animated | where | platform | source |
|---|---|---|---|---|---|---|
| Sweet Bakery avatar | avatar (photo) | Circle, bright pink/magenta background (#FF70E0-ish) with a flat illustration of a strawberry shortcake slice (cream/yellow sponge layers, white frosting, red strawberry with green leaves) | no | nav bar right (iOS) / action bar left (Android) | both | custom content — must be supplied (square PNG/JPG ≥640 px) |
| 🍰 cake slice after the name | custom_emoji (emoji status) or emoji in name — unknown | Small slice of strawberry cake in the same flat style as the avatar | cannot tell (static in all frames) | after the title | both | if emoji status: a custom emoji document (TGS/WebM/static) must be supplied/seeded; if part of the name: system emoji 🍰. Needs decision |
| Greeting sticker | sticker (animated TGS) | Light-blue heart-shaped balloon with a cute face (closed smiling eyes / wink / big open eyes with lashes), pink cheeks, yellow ribbon bow and string; pink hearts float around in the first phase | yes | empty-state card | both | Telegram's greeting-sticker set (served by the server as random greeting) — pack name not determinable from frames; the exact .tgs file is required and must be pinned deterministically |
| 🌙 crescent moon | emoji (system/Apple-style) | Yellow crescent moon | no | inside the away message text | both | bundled emoji font (Android Telegram uses Apple-style emoji) |
| Wallpaper | wallpaper | Telegram "math" pattern (formulas, geometry doodles) on near-black, with a faint purple tint top-right — dark pattern wallpaper | no | chat background | both | Telegram's own pattern wallpaper (exact slug and gradient colours to be identified/seeded) |
| UI icons | icon | Back chevron, paperclip, smiley/sticker icon, mic, send (iOS up-arrow in cyan circle / Android paper plane), ⋮, ←, double check; iOS status-bar glyphs (cellular, Wi-Fi, battery) | morphs (mic↔send) | input panel / header | both | bundled app icons |

## 6. Loop

- Seam: iOS 1.024, Android 1.030 (> 0.5), but the difference last→first (0.83/0.84) is identical to the normal per-frame change of the animating greeting sticker (frame 268→269: 0.83/0.81). Header, wallpaper, card, input are pixel-identical; only the sticker differs by one animation step. So the loop is motion-continuous ("clean" to the eye).
- What makes it loop: the end state is reset to the start state by an edit-level transition at f241–~253 (messages pushed out right, empty-state card zoomed back in), and the sticker's animation phase at f270 equals its phase at f0.
- For the remake to loop perfectly: (a) the chat must return to EMPTY (both messages removed, "Today" pill gone, input empty with "Message" placeholder, mic shown, Android paperclip shown); (b) the empty-state card and sticker must be at exactly the frame-0 geometry; (c) the greeting sticker must be at the same animation frame at clip frame 270 as at frame 0 — either restart the sticker at the reset with an offset of (sticker frame at clip f0) − (270 − reset frame), or record with the sticker playing a loop whose length divides the clip, and start the capture at the matching phase. Recommended in-app reset: delete/clear history of the two messages (scripted, local only) with a custom push-right animation, or reproduce the push/zoom transition in the renderer. The start must not contain the result (the scenario is "empty → reply"), so the reset is unavoidable.

## 7. iOS vs Android

- Scenario, order, timing, texts and content are identical (same frame onsets for every beat; Android was evidently produced from the same timeline).
- Status bar: iOS shows "9:41 / signal / Wi-Fi / battery"; Android shows an empty band (no clock/icons).
- Header: iOS centred title + "‹ Back" + avatar on the right; Android ← + avatar on the left + left-aligned title/subtitle + ⋮.
- Input panel: iOS paperclip outside a black capsule field with smiley inside + mic → cyan round send button; Android flat bar with sticker icon left, paperclip + mic right → paper-plane send, paperclip hides while typing.
- Outgoing bubble colour: iOS #25A9D7 cyan; Android #646BEF periwinkle.
- Away-message wrapping differs (font metrics), both 12 lines; line ends differ (see §4).
- Fonts: SF Pro (iOS) vs Roboto (Android).

## 8. Old-design elements

- iOS (compare with telegram-ios-master): opaque dark nav bar with text "‹ Back" — current iOS 26-era Telegram uses Liquid-Glass style floating controls (round glass back button, glass title capsule, glass avatar button) — VERIFY in the current build; input panel style (paperclip outside capsule, mic outside) — current input panel is a glass capsule — VERIFY; send button design; date pill style; bubble colours depend on the chosen night theme accent (cyan #25A9D7 is not necessarily the current default) — VERIFY; empty-state card styling — VERIFY.
- Android (compare with tmessages-beta-private): action bar layout, flat input bar, paper-plane icon — current design UNKNOWN until recorded; the current English string is "Send a message or tap the greeting below." (NoMessagesGreetingsDescription) — the old clip says "tap ON the greeting"; current Android presence formatting shows "last seen today at h:mm" (LocaleController: the "LastSeenHours" branch is commented out), so "last seen 8 hours ago" will not appear as such; current Android date separators come from formatDateChat (e.g. "November 3"), so "Today" may become a date — VERIFY.
- Both: Android status bar must become a standard visible status bar (time, Wi-Fi, battery) per the remake requirements.
- Unknown: whether the current apps render the away message with any extra label (none in the old clip), whether the business empty state now shows a Business intro instead of the generic greeting.

## 9. Demo-mode requirements

Seed offline:
- Own account (customer) — premium status irrelevant for the shown screen; any account with night theme.
- User "Sweet Bakery" (business account): avatar photo (cake slice on pink), optional 🍰 emoji status (custom emoji doc), presence "last seen 8 hours ago" (iOS: presence timestamp = now − 8 h; Android: needs a forced string or a patch, since current code prints "last seen today at …").
- Chat history empty at start; date of messages = today, time 9:41; system clock 9:41.
- Greeting sticker: the server-provided greeting sticker list must be replaced by a deterministic local .tgs (the blue heart balloon) — no network.
- Theme: dark/night, math pattern wallpaper with the same tint, outgoing bubble accent (iOS cyan / Android periwinkle, or current defaults — decide).
- Sending must work offline: the outgoing message is marked as sent AND read (✓✓) immediately.
- Incoming away message injected locally 29 frames (~0.48 s) after send onset, with entity bold on "Sweet Bakery" and 🌙.

Scripted interactions (60 fps clip frames):
- f30: focus input without showing the keyboard (placeholder hides, send button appears).
- f34–57: type "Good evening!" programmatically at the listed per-char onsets.
- f91: trigger send (no tap ring in the original; the user's requirements ask for tap indicators in the remake — add a tap on the send button at ~f86–91 and, optionally, a tap on the field at ~f26–30).
- f120: inject incoming away message (list scroll/insert animation ~30 f).
- f151–240: hold.
- f241: reset to the empty state (scripted local delete with animation or renderer transition), sticker phase aligned to f0.
- Layout: the original shows the input panel at the bottom of a ~557 pt tall visible window. With the target 780×1170 at 402 pt width (1.94 px/pt) the visible area is ≈603 pt. To keep the scenario the app must be laid out so its input panel sits at the bottom of the visible 603 pt (e.g. constrained window/safe-area height, keyboard suppressed), or the scenario must be adapted (e.g. keyboard visible below the crop). Decide before recording.

## 10. Localization

UI strings (language pack):
- iOS: "Back" (Common.Back), "last seen 8 hours ago" (LastSeen.HoursAgo_* plural, %@ = 8), "No messages here yet..." (Conversation.EmptyPlaceholder), "Send a message or tap on the greeting below." (Conversation.GreetingText), "Message" (Conversation.InputTextPlaceholder), "Today" (date header; Weekday.Today), time "9:41" (locale time format).
- Android: "No messages here yet..." (NoMessages), "Send a message or tap the greeting below." (NoMessagesGreetingsDescription), "Message" (TypeMessage), presence (LastSeenFormatted + TodayAtFormatted, or HoursAgo_* if patched), date header (formatDateChat), time format.
Content strings (need a translation per language): "Sweet Bakery" (name; also appears bold inside the away message — must match), "Good evening!" (typed), the away-message paragraph (with 🌙 kept after "Sweet Bakery!").
Timing-sensitive notes:
- Typing window f34–f57 (13 chars). Longer/shorter translations: keep send at f91 and spread chars over a fixed window (or keep ~1.8 f/char and shift the start, keeping ≥0.5 s hold before send).
- The away message is 12 lines at ~375 pt; longer languages could push "Today" and the outgoing bubble out of the visible top area — cap at a length that keeps both bubbles visible (shorten translation, keep ≤ ~12 lines at 402 pt).
- Empty-state subtitle wraps to 2 lines; check 3-line wraps in long languages (card height changes).
- RTL languages mirror bubble sides and header.

## 11. Verification

Independent check against the frames and the original MP4s (both platforms).

**Checked**
- ffprobe: both files 720×1070, 60/1 fps, 270 frames, 4.500 s. Matches §2.
- seam.txt: iOS 1.02393, Android 1.02974. Matches.
- Motion onsets (value > 0.3 after ≥ 10 frames ≤ 0.3) in motion.csv, which has 269 lines (line i is frame i+1 vs frame i):
  - iOS: f64 (0.31), f121 (0.39), f241 (10.56). Android: f64 (0.31), f121 (0.38), f241 (10.88).
  - f64 is the greeting sticker's animation building up again during the text hold (row 4, "sticker only"; the motion peaks at 0.92 around f76). It is not a UI event. f121 is row 7 (away message, f120). f241 is row 9 (loop reset). The send at f91 (1.87 → 4.6) comes straight after a stretch of sticker motion between 0.25 and 0.72, so the threshold rule does not count it as an onset, but it is row 5. **No unexplained onsets.** Rows 6 (f114–119, motion 0.12 → 0.03) and 8 (f151–240, ≈ 0, one blip at f180: iOS 0.178, Android 0.118) are correctly described as near-static and static.
  - The motion curves for iOS and Android match within about 0.05 on almost every frame. This confirms they share one timeline.
- Typing onsets: checked frame by frame on iOS (f33–58, input crop): f34 G, f37 Go, f39 Goo, f41 Good, f44 Good e, f45 Good ev, f47 Good eve, f49 Good even, f50 Good eveni, f52 Good evenin, f54 Good evening, f57 Good evening!. These match §3 exactly. Android shows the same text at f48 ("Good eve") and f57.
- Strings: compared against native frames f0, f37, f48, f92, f96, f156, f243–252, f269 on both platforms. These all match the §4 table verbatim: 9:41, Back, Sweet Bakery, last seen 8 hours ago, No messages here yet..., Send a message or tap on the greeting below. (on Android too, as the clip shows it), Message, Good evening!, Today, 9:41 ✓✓, and the away-message paragraph. The 12-line wrapping in §4 was checked line by line for both iOS and Android and is correct.
- Status bar: iOS shows 9:41 with cellular, Wi-Fi and battery on a dark band. Android has a dark band (~#232325) with no clock or icons. Both match.
- Bubble colours, measured as the dominant pixel in the outgoing bubble at f180: iOS #25A9D7, Android #646BEF. Both match.
- Input panels: iOS mic → cyan round up-arrow (f33 small, f37 full). Android mic → paper plane with the paperclip hidden (paperclip still visible at f30, plane visible at f33/f37 without the paperclip; paperclip back at f96). Both match.
- Loop reset (iOS f241–252, frame by frame): messages slide right (still partly visible at f244, a sliver at the right edge at f246–252). The card is faint and small at f244 in the upper-middle of the chat area, about 85–90 % size at f245–246, and full size around f249–250. The sticker is in the hearts phase. This matches row 9.
- Assets: the avatar, the cake-slice icon after the name, the heart-balloon greeting sticker, the 🌙 emoji, the math wallpaper and the icons are all present and described.

**Wrong / corrected**
- §5 UI icons: added the iOS status-bar glyphs (cellular, Wi-Fi, battery), which the asset list left out. These are system rendering and need no supplied file.
- Note for the structured summary: the 🌙 entry is typed "animated_emoji" there but is a static system emoji ("emoji" in §5). §5 is correct.
- No timing, string, size, seam or platform-difference errors were found. The storyboard is otherwise accurate.
