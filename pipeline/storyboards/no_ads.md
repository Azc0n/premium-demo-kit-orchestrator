# no_ads — storyboard (iOS + Android)

Sources: `premium_promo_videos/ios/no_ads.mp4` (1170×1754) and `premium_promo_videos/android/no_ads.mp4` (720×1074), both 60 fps, 280 frames, 4.667 s.
Frame numbers below are SOURCE frame indices (0-based). Scroll speeds were measured by 1-D row-profile matching of consecutive frames (px per frame in the source video; iOS px / 3 = pt, Android px / 2 = dp).

## 1. Summary

The clip demonstrates **"No Ads"**: a Premium user does not see sponsored messages in channels. It shows the bottom of a gaming channel's chat ("Mute Channel" panel, light theme, colourful gradient wallpaper with a gaming doodle pattern) being scrolled through recent posts (poll "Best Game of 2022?", "Unread Messages" divider, a "Cyberduck" video post, a text post about RAM, a "Duck Souls" video post) down to an animated Utya-duck sticker. The scroll stops with a **sponsored message from "TeleGamers"** sitting under the sticker. The duck (in pink sunglasses) then grabs the ad, swaps to black sunglasses, crumples it and eats it amid star sparkles; the ad slot collapses (the chat shifts down to fill it) and the duck is left posing in black sunglasses. A second fling scrolls on to a repeat of the same posts, ending exactly on the opening frame. The viewer should notice: the ad bubble appears, is "destroyed" by the duck, and the feed continues with no ad. There are **no tap/touch indicators** in the original — both motions are programmatic scrolls; the ad-eating is an animation, not a user action.

Important: the two clips are **not screen recordings**. The Android clip follows the same timeline as iOS with the motion roughly scaled by 720/1170 (= 0.615): whole-loop displacement ratio 0.614, fling 1 0.62–0.63, collapse 0.625; the slow drift is 1 pt = 1 dp per frame (3 px vs 2 px, ratio 0.67), and the acceleration phase of fling 2 (f240–250) is only ≈0.49× on Android (119 px vs 244 px) while its peak and deceleration match (≈0.6). Frame timings are identical; both were composited (After Effects) from one timeline, with the ad-eating done as a custom animation that contains a hand-drawn copy of the ad bubble. The content repeats (two "Unread Messages" dividers in one scroll), which a real chat cannot show.

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 1170 × 1754 (= 390 × 584.7 pt @3x) |
| duration | 4.667 s |
| frame count | 280 |
| fps | 60 (embedded videos play at 24 fps: 2/3-frame cadence in motion.csv) |
| region | **bottom** of the screen: chat area + channel bottom panel "Mute Channel" + home indicator. Confirms the placement fact. |
| status bar | not visible (no nav bar either) |
| theme | light (day), custom gradient pattern wallpaper |
| seam (first vs last, mean abs diff) | 7.315 |
| loop clean | **yes, motion-continuous**: last frame = first frame scrolled 4 px lower (one normal step of the ongoing 3–4 px/frame scroll; residual after compensating the shift 0.75). Not a static ≤0.5 match because the clip is moving at the seam. |

### Android
| property | value |
|---|---|
| pixel size | 720 × 1074 (= 360 × 537 dp @2x) |
| duration | 4.667 s |
| frame count | 280 |
| fps | 60 (embedded videos 24 fps) |
| region | **bottom**: chat area + "MUTE CHANNEL" panel + 3-button system navigation bar (Samsung One UI style glyphs: `|||`, rounded square, `<`) at the very bottom (≈88 px). Confirms placement. |
| status bar | not visible |
| theme | light (day), same wallpaper as iOS |
| seam | 6.250 |
| loop clean | **yes, motion-continuous**: last frame = first frame scrolled 2 px lower (one step); residual after shift 1.04. |

## 3. Timeline

Frame timings are identical on both platforms (same composite). Speeds: iOS px/frame (Android ≈ ×0.615). "Up" = content moves up (scrolling towards newer messages).

### iOS
| # | start frame | time (s) | end frame | duration | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 60 | 61 f / 1.02 s | Slow constant drift up at 3 px/frame (1 pt/frame = 60 pt/s). Visible: bottom of poll "Best Game of 2022?" (results, reactions, 9K 9:41, forward button), "Unread Messages" divider, top of "Cyberduck" video post. | no | message list (linear), Cyberduck video playing (duck turning; "Cyberduck" logo appears ~f48–60) |
| 2 | 61 | 1.017 | 72 | 12 f / 0.20 s | Fling starts: acceleration 2 → 6 → 12 → 19 → 27 → 37 → 51 → 68 → 91 → 116 → 141 → 153 px/frame (peak f72). Cyberduck post rises; RAM post and Duck Souls video post enter. | no (none in original) | message list; Cyberduck & Duck Souls videos |
| 3 | 73 | 1.217 | 119 | 47 f / 0.78 s | Deceleration (~×0.9 per frame: 150,137,121,106,93,82,73,66,59,54,49,45,41,…,4,3,2,1,1,0). Duck sticker (pink sunglasses) enters ~f80–84, sponsored "TeleGamers" message enters from the bottom ~f88–96 and settles just above the panel. Stops at f119. Total scroll segments 1–3 ≈ 2440 px (drift 182 px + fling 2258 px ≈ 61 pt + 753 pt). On iOS only, f106–116 show a compositing glitch on the entering ad: parts of the title/body/"sponsored"/button are half-transparent or doubled (two misaligned ad layers cross-fading) — Android is clean; do not reproduce. ⚡ custom emoji after "thumbs." starts its draw-in (spark particles from ~f84). | no | message list, Duck Souls video, sticker idle, ⚡ emoji |
| 4 | 119 | 1.983 | 127 | 8 f / 0.13 s | Hold: list static (shift 0 from f119 to f127); Duck Souls video plays, sticker idle. Grab animation begins on the sticker/ad from f123. | no | Duck Souls video, sticker |
| 5 | 123 | 2.050 | 155 | 33 f / 0.55 s | Ad grab: the ad bubble lifts off its slot, tilts (~−5°…+8°) and moves up against the duck; a dashed rounded rectangle remains at the ad's original slot; white star sparkles burst under it (f138–162); sunglasses change pink → black (≈f136–140). From f128 the list collapses: content above moves **down** by ≈328 px (≈109 pt = the ad bubble plus its spacing), ease-in with a sharp ease-out: 1,1,1,1,2,2,3,3,4,5,5,6,7,8,10,12,14,17,20,26,33,42,43 (peak f148–149),30,18,9,4,1 px/frame, settled at f155. The ⚡ emoji finishes drawing (lightning bolt with smoke, full by ~f150). | no | ad bubble (transform), sticker, stars, dashed outline, whole list (down), Duck Souls video |
| 6 | 156 | 2.600 | 198 | 43 f / 0.72 s | Duck eats the ad: ad (now drawn inside the sticker animation, warped/italic) pressed under the beak (f156–174), sunglasses become pink star-shaped (f175–182), ad pushed into the mouth, cheeks stuffed (f183–188), chewing with black sunglasses + blue shine (f189–196); dashed outline rotates/fades out (gone by ~f196). | no | sticker only + Duck Souls video; list static |
| 7 | 198 | 3.300 | 240 | 43 f / 0.72 s | Hold: duck in black sunglasses, subtle idle sway (tilts right by f240); Duck Souls video (duck with winged helmet, sword and Telegram-logo shield vs dragon) keeps playing. | no | sticker idle, Duck Souls video |
| 8 | 241 | 4.017 | 253 | 13 f / 0.22 s | Second fling (first moving step f240→241): acceleration 4,11,16,20,24,27,30,33,37,43,68,123,174 px/frame (peak f253). Below the sticker a **repeat** of the poll "Best Game of 2022?" enters (~f246). The sticker's black sunglasses show a blue/purple gradient shine during the fling (~f246–258). | no | message list, sticker, videos |
| 9 | 254 | 4.233 | 279 | 26 f / 0.43 s | Deceleration 161,124,96,77,64,54,47,40,36,32,28,25,22,20,18,16,14,13,12,10,9,8,7,6,5,4 px/frame into the 3 px/frame drift of frame 0. Repeated "Unread Messages" divider and Cyberduck post arrive; f279 = f0 + 4 px. Total scroll seg. 8–9 ≈ 1560 px. | no | message list, Cyberduck video (from its start) |
| — | 279→0 | loop | | | wrap: next step (−3/−4 px) equals frame 0 | | |

Net displacement over the loop (measured, incl. the 279→0 step) ≈ −3676 px (≈1225 pt) = height of one content period (poll … sticker) without the ad; gross upward scroll ≈ 4004 px, minus the +328 px collapse.

### Android
Identical rows/frames to iOS (same composite). Scroll speeds ≈×0.615 (see §1 for exceptions): drift 2 px/frame (1 dp/frame, 121 px over f0–60); fling 1 peak 96 px/frame (f72), 1417 px total; collapse +205 px (≈102 dp) f128–155, peak 27 px/frame; fling 2 acceleration 2,5,7,9,11,12,14,16,19,24,42,75,106 px/frame (peak f253, slower start than iOS ×0.615), 923 px total; net loop −2258 px; f279 = f0 + 2 px. No iOS-style ad compositing glitch at f106–116. No tap indicators.

## 4. Screens & UI

One screen only: channel chat (subscriber view), bottom part. Order from top to bottom of the content period: poll post → "Unread Messages" divider → Cyberduck video post → RAM text post → Duck Souls video post → Utya sticker → sponsored message (removed) → [repeat].
All posts have: a bubble with tail (incoming, left), reactions row (emoji + count capsules), views (eye icon + count) and time "9:41", round forward (share) button to the right of the bubble. No channel name / sender line inside bubbles (channel posts). Bottom panel: full-width button "Mute Channel".

| text | kind | where | platform |
|---|---|---|---|
| Best Game of 2022? | content | poll question (bold) | both |
| Anonymous Poll | ui | poll subtitle | both |
| 48% | ui (computed) | poll option 1 percentage (bold), voted (blue check under it) | both |
| Duckloop | content | poll option 1 (bar full length) | both |
| 29% | ui (computed) | option 2 | both |
| Duck’s Door | content | poll option 2 (typographic apostrophe) | both |
| 23% | ui (computed) | option 3 | both |
| Residuck Evil | content | poll option 3 | both |
| 2 938 votes | ui (count is content) | poll footer, grey, centred; thin-space thousands separator | both |
| 🐳 5k · 🤡 1k · 🕊 7 | content (reactions) | poll reactions | both |
| 9K · 9:41 | content (views) / ui (time) | poll meta | both |
| Unread Messages | ui | full-width divider strip (iOS: grey Title Case; Android: blue "UNREAD MESSAGES" uppercase) | iOS "Unread Messages" / Android "UNREAD MESSAGES" |
| Playing “Cyberduck”, the new open-world RPG. Graphics 10/10, but a bit buggy 😼 | content | caption of video post 1 (curly quotes; wraps in 3 lines) | both |
| 🤡 2k · 🥴 77 | content | reactions post 1 | both |
| 7K · 9:41 | content/ui | meta post 1 | both |
| Downloaded more RAM, the next live stream will be extra-smooth. | content | text post (3 lines: "Downloaded more RAM, / the next live stream will be / extra-smooth.") | both |
| 😍 3k · 🥱 90 | content | reactions post 2 | both |
| 7K · 9:41 | content/ui | meta post 2 | both |
| Utya was the first player to beat Duck Souls without thumbs. ⚡ | content | caption of video post 3; ⚡ is an animated custom emoji | both |
| 😍 4k · 🐳 324 · 🤡 144 | content | reactions post 3 | both |
| 6K · 9:41 | content/ui | meta post 3 | both |
| TeleGamers | content (advertiser name) | sponsored message title (blue) | both |
| TeleGamers is the home for digital champions. | content (ad text) | sponsored message body | both |
| sponsored | ui | grey label bottom-right of ad bubble | both |
| VIEW CHANNEL | ui | outlined blue button in ad bubble | both |
| Mute Channel | ui | bottom panel button (blue) | iOS "Mute Channel" / Android "MUTE CHANNEL" |
| (same ad strings, hand-drawn, distorted) | content baked in animation | inside the duck sticker animation f150–190 | both |

Other chrome: iOS home indicator (black pill) under the panel; Android 3-button navigation bar (`|||`, rounded-square home, `<` back) on light grey. No nav bar, no input field, no keyboard.

## 5. Assets

| asset | type | description | animated | where | platform | origin |
|---|---|---|---|---|---|---|
| Gradient pattern wallpaper | wallpaper | 4-colour gradient (pink/magenta top-left, yellow top-right, purple mid-left, cyan right/bottom) with a gaming doodle pattern (joysticks, gamepads, consoles, Game Boy/Tamagotchi, dice, "W A S D" keys, "PRESS START", basketball, chess piece, hearts, stars). Background is fixed (does not scroll). | no (static during clip) | whole chat | both | Telegram pattern wallpaper (pattern looks like Telegram's gaming pattern) + custom colours — exact slug/colours unknown |
| Cyberduck video | video (or GIF) | 3D furry yellow duck in cyber jacket ("SPH…" collar), neon pink grid background, "Cyberduck" title in yellow Cyberpunk-style logo; no duration/GIF badge visible | yes, 24 fps, autoplay | post 1 | both | custom content |
| Duck Souls video | video (or GIF) | 3D yellow duck with winged knight helmet, sword and shield with Telegram logo, fighting a dragon in a fiery canyon | yes, 24 fps, autoplay | post 3 | both | custom content |
| Utya duck in sunglasses sticker + ad-eating animation | sticker / custom animation | Utya-style yellow duck, pink-gradient sunglasses, idle; then grabs the ad, glasses → black, → pink stars, crumples and eats the ad (contains a drawn copy of the ad bubble with its English text), stars burst, dashed placeholder; ends in black sunglasses | yes, 60 fps | after post 3 | both | Telegram's own Utya character, but the ad-eating part is a **custom** animation made for this clip (not in any sticker set as far as can be seen) |
| ⚡ custom emoji | custom emoji (animated) | lightning bolt that strikes in with sparks/smoke, then stays | yes (draw-in ~f84–150) | end of post 3 caption | both | Telegram animated emoji/custom-emoji set — exact pack unknown |
| 😼 | emoji | cat with wry smile | appears static | end of post 1 caption | both | Apple emoji (Telegram Android also uses Apple-style emoji) |
| Reaction emoji | reactions | 🐳 whale, 🤡 clown, 🕊 dove, 🥴 woozy, 😍 heart-eyes, 🥱 yawning | static in capsules | reactions rows | both | Telegram's bundled reaction set |
| Poll check icon | icon | blue filled circle with white check | no | poll option 1 | both | bundled UI |
| Eye (views) icon, forward arrow button | icon | grey eye; white arrow in translucent dark circle | no | every post | both | bundled UI |
| Stars sparkle, dashed outline | effect | white 5-point stars, dashed rounded rect at the ad slot, with a faint purple line + end dots inside it (ghost of the button/underline) | yes | f126–196 | both | custom (part of the composite) |
| Bubble tails | ui | incoming bubble tail bottom-left on every post and on the ad bubble (also on the drawn ad copy) | no | all bubbles | both | bundled UI |
| Channel avatar / sponsor avatar | avatar | **none visible** | — | — | — | — |

## 6. Loop

- Seam: iOS 7.315, Android 6.250 — above the 0.5 "static" threshold only because the scene is scrolling at the seam. The last frame equals the first frame shifted by one scroll step (iOS 4 px, Android 2 px), and the embedded Cyberduck video shows the same frame. Motion-wise the loop is seamless (the deceleration curve 6,5,4 → 3,3,3 continues).
- How it loops: content is periodic. After the sticker the scroll continues into a second copy of poll → Unread Messages divider → Cyberduck post; frame 279 is the start position one period further. The ad exists only in the first period and is removed, and its collapse (+109 pt ≈ 328 px iOS / 205 px Android, down) is included in the period arithmetic.
- For the remake: the end state must be the opening layout: poll bottom at the same y, divider, Cyberduck video at the same playback frame (its playback restarts when the second copy is used), drift speed 1 pt/frame at the seam. Ways to get there: (a) seed the channel with the post sequence twice (poll, Cyberduck, RAM, Duck Souls, sticker, poll, Cyberduck, …), put the ad after the first sticker, and compose the loop so the frame after the second fling is the same as frame 0 (record, then cut at the matching offset); the second "Unread Messages" divider must exist (seed a second divider or composite it), otherwise the start must be framed without the divider; or (b) record the scene once and join it in post (scroll period = content height without the ad), crossfading nothing. Videos: trim/loop both videos so that the Cyberduck clip is at frame 0 at the start offset.

## 7. iOS vs Android

- Scenario, order, timing, content and wording: identical (same composite, Android motion = iOS × 0.615).
- Chrome: iOS shows "Unread Messages" in grey Title Case on a white strip, "Mute Channel" Title Case, home indicator. Android shows "UNREAD MESSAGES" blue uppercase, "MUTE CHANNEL" uppercase, a grey 3-button system nav bar (Samsung-style glyphs).
- Fonts: SF Pro (iOS) vs Roboto (Android). Poll bars: iOS bright blue (#007AFF-like), Android muted blue (#4A8FCD-like); Android percentages smaller bold.
- Meta: iOS "9K  9:41" with wider gap; Android "9K 9:41".
- Resolution: iOS 1170×1754 (@3x), Android 720×1074 (@2x); Android visible area slightly taller relative to width (537 dp of 360 dp vs 584.7 pt of 390 pt, minus the 44 dp nav bar).
- Emoji: same Apple-style set on both.

## 8. Old-design elements

- Sponsored message: old layout (title "TeleGamers" in blue, body, grey "sponsored" bottom-right, outlined "VIEW CHANNEL" button). Current apps use an "Ad" label (Android strings `SponsoredMessageAd`="Ad", "what's this?", "Remove Ads"; iOS has `Message.AdSponsoredLabel`="Sponsored") and a different button style — and Premium users can hide ads. Exact current look: verify in the builds.
- Bottom panel: iOS "Mute Channel" flat translucent bar → current iOS (`Conversation.Mute` = "Mute") likely shows "Mute" in the new bottom panel (Liquid-Glass style in newer iOS builds) — verify. Android "MUTE CHANNEL" → current string `ChannelMute` = "MUTE" — verify.
- "Unread Messages" divider: style may differ in the current apps (unknown).
- Bubbles: old tails/corner radii, reactions capsules, forward-button circles, views/time metadata styling — likely changed slightly (unknown exactly).
- Poll: old poll result layout (percentage left, bar below) — current poll design may differ (unknown).
- Android system nav bar: Samsung 3-button glyphs; a Pixel emulator recording would show the Pixel gesture bar or Pixel 3-button nav — choose per requirements.
- Content dates: "Best Game of 2022?" is dated content (decide whether to update the year).
- Fonts/colours: Android old blue accent (#4A8FCD-ish) vs current Material accents (unknown).

## 9. Demo-mode requirements

- Account: Telegram Premium **disabled** for the first part if the real ad must appear (or force-show the sponsored message in demo mode regardless of premium), since the point is the ad being removed.
- Seed a public gaming channel (name never shown) where the user is a subscriber (not admin) → bottom panel "Mute". Light theme; wallpaper = gradient + gaming pattern applied to this chat (offline, bundled pattern + colours).
- Posts (incoming channel posts, all 9:41, with views and reactions as in §4): poll (closed/voted, anonymous, 3 options, 2 938 votes, own vote on option 1), "Unread Messages" divider position after the poll, 2 video posts with captions (videos autoplaying, muted, no badge), 1 text post, 1 Utya sticker, then the sequence repeated for the loop.
- Sponsored message seeded offline after the sticker ("TeleGamers", text, button "View Channel"), no network call for ads.
- ⚡ custom emoji in the caption (requires custom-emoji rendering offline; normally Premium-gated for the sender only — fine for a channel post).
- Reactions with counts (offline reaction set incl. 🐳 🤡 🕊 🥴 😍 🥱).
- Scripted interactions: (1) programmatic drift 1 pt/frame f0–60; (2) fling f61–119 with the curve in §3 (≈810 pt); (3) ad removal f123–155 (layout collapse ≈109 pt, slow ease-in, sharp ease-out); (4) hold until f240; (5) fling f241–279 (≈520 pt). Original has no touch indicators; if the remake requires visible touches, show a swipe/drag indicator for the two flings (≈ f55–64 and ≈ f235–244) and optionally a tap on the ad's close/"Ad" control right before f123.
- Ad removal: the duck-eats-ad animation is custom. Either composite a custom Lottie over the real ad bubble (localized ad text rendered as a layer, not baked), or use an in-app removal (e.g. hide ad → message disappears with the delete/dust animation) and keep the duck as a regular animated sticker. Must work without network.

## 10. Localization

UI strings (language pack):
- "Anonymous Poll" (iOS `MessagePoll.LabelAnonymous`, Android `AnonymousPoll`)
- "%@ votes" / "%1$d votes" → "2 938 votes" (number formatting per locale)
- "Unread Messages" (iOS `Conversation.UnreadMessages`, Android `UnreadMessages`)
- "sponsored" / current "Ad"/"Sponsored" label (`Message.SponsoredLabel`, `SponsoredMessage`, `SponsoredMessageAd`)
- "VIEW CHANNEL" (`Conversation.ViewChannel`, `OpenChannel`)
- "Mute Channel" / current "Mute" (`Conversation.Mute`, `ChannelMute`)
- Counters "5k / 1k / 9K / 7K / 6K" and percentages — app-formatted, locale-dependent.
- Time "9:41" (24h/12h per locale).

Content strings (need translation per language): poll question "Best Game of 2022?", options "Duckloop", "Duck’s Door", "Residuck Evil" (puns — need adaptation), captions "Playing “Cyberduck”, the new open-world RPG. Graphics 10/10, but a bit buggy 😼", "Downloaded more RAM, the next live stream will be extra-smooth.", "Utya was the first player to beat Duck Souls without thumbs. ⚡", advertiser "TeleGamers", ad text "TeleGamers is the home for digital champions." The "Cyberduck" logo inside the video is baked (probably keep). The ad copy is also baked into the ad-eating animation — must be re-rendered per language or replaced by a live layer.

Timing notes: longer captions change bubble heights → the scroll distances (fling lengths), the period height and the position at which the ad settles. Keep the scroll in time (frames), but derive distances from the actual layout per language so the ad ends above the panel and the loop period equals the real content height. A longer ad text/button label changes the collapse height (≈109 pt in EN) and the animation's grab area.

## 11. Verification

Independent re-check against the source MP4s and the extracted frames (both platforms).

**Checked**
- ffprobe: iOS 1170×1754, Android 720×1074, both 60/1 fps, 280 frames, 4.666667 s — correct.
- seam.txt: iOS 7.31501, Android 6.25045 — correct. Re-measured with a row-profile shift match: last→first = 4 px (iOS) / 2 px (Android), residual 0.64 / 1.05 — the loop is a single scroll step, confirmed.
- Region / chrome / theme: bottom of screen, no status bar, no nav bar, light theme; iOS "Mute Channel" + home indicator, Android "MUTE CHANNEL" + 3-button bar (`|||`, rounded square, `<`) — correct.
- Motion onsets (motion.csv, rule: >0.3 after ≥10 frames ≤0.3): **none** on either platform — the luma difference never stays below 0.3 for 10 frames, because the embedded 24 fps videos produce a 2/3-frame spike cadence throughout (also during the holds f119–127 and f155–240), and the drift runs at f0–60. The real motion starts were therefore taken from per-frame scroll shifts: fling 1 f61, collapse f127/128, fling 2 f240/241 — each matches a timeline row (±1 frame). No timeline row is without motion.
- Strings, compared verbatim on native frames iOS f0, f72, f108, f114, f120, f264 and Android f78, f102, f108, f114, f120, f138, f264: poll question/subtitle/options/percentages, "2 938 votes", reactions 5k/1k/7, 2k/77, 3k/90, 4k/324/144, meta 9K/7K/6K 9:41, captions with curly quotes and 😼, RAM text with its 3-line wrap, Duck Souls caption + ⚡, TeleGamers / ad body / "sponsored" / "VIEW CHANNEL", "Unread Messages" vs "UNREAD MESSAGES", "Mute Channel" vs "MUTE CHANNEL" — all correct; no string errors found.
- iOS vs Android: divider case/colour, panel label case, nav bar, muted Android poll-bar blue, tighter Android meta spacing, Roboto vs SF — confirmed on the frames.

**Wrong → corrected**
1. Layout collapse after the ad removal was stated as ≈219 px / 73 pt (Android 132 px / 66 dp) with "peak 15 px/frame, ease-in-out". Measured: **+328 px ≈ 109 pt** on iOS (f120→f156 direct match +331 px), **+205 px ≈ 102 dp** on Android (direct +208 px); curve is a slow ease-in to a **peak of 43 px/frame (iOS) / 27 px/frame (Android) at f148–149** and a sharp stop at f155. Fixed in §3 rows 5, Android paragraph, §6, §9, §10.
2. Net loop displacement was ≈ −3780 px; measured **−3676 px (≈1225 pt)** iOS, −2258 px Android. Fixed in §3.
3. "Android = iOS × 0.615 frame for frame" is only approximate: drift is 1 pt = 1 dp per frame (ratio 0.67), and fling 2's acceleration (f240–250) is ≈0.49× on Android; the peak, deceleration, fling 1, collapse and whole-loop totals do follow ≈0.615. Fixed in §1 and the Android paragraph (Android per-frame values for fling 2 added).
4. Fling 1 distance in the requirements (~810 pt) included the drift; fling alone ≈753 pt. Clarified in §3 row 3 and §9.
5. "Utya video" was used for the Duck Souls video post in rows 2–7; renamed to "Duck Souls video" (the sticker is the Utya duck).
6. Hold row 4: the list is static until f127 (collapse first moves at f127→128); row 4 now runs f119–127, with the grab starting at f123.

**Added (omitted before)**
- iOS-only compositing glitch on the entering ad, f106–116 (half-transparent/doubled ad text, "sponsored" and button outline); Android is clean. Not to be reproduced.
- Bubble tails (also on the ad bubble) as a UI asset; the faint purple line with end dots inside the dashed ad-slot outline; the blue/purple shine on the duck's black sunglasses during fling 2 (~f246–258); the duck's idle tilt by f240.

**Not changed / uncertain**
- Exact wallpaper pattern slug and gradient colours, ⚡ custom-emoji pack, and the source of the two videos remain unknown (asset files still required from the user).
- The Android fling 2 acceleration difference was measured on 60-px-wide row profiles (match error 2–4 luma); the direction of the difference is reliable, the exact per-frame values are ±1–2 px.
