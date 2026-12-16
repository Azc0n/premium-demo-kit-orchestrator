# ai_compose: storyboard (Telegram Premium paywall feature demo, "AI Editor")

Sources: `premium_promo_videos/ios/ai_compose.mp4` and `premium_promo_videos/android/ai_compose.mp4`. Both are 720×1070, 60 fps, 1170 frames, 19.5 s, h264 yuv420p, encoded with HandBrake 1.11.1, created 2026‑03‑25.
Frame numbers below are SOURCE frame indices (0‑based, 60 fps). In motion.csv, line k is the difference between frame k+1 and frame k.

## 1. Summary

The clip shows the AI Editor in a one-on-one chat with "Emily Parker". Two long draft replies are rewritten by AI before they are sent:
1. The user types a reply. An "✨Ai" button appears in the expanded input field, with a burst of scribbling markers around it. The user taps it and the **AI Editor** sheet opens on the **Style** tab. The user taps **Biblical** and the text is rewritten into King‑James style, streaming in word by word. The user taps **Short** and gets a brief version, then turns on **Emojify**, which inserts 🌛 and 🌞. The user taps the round Send button in the sheet. The sheet closes and the rewritten message lands in the chat.
2. The user types a second reply with typos and grammar errors. The user taps "✨Ai", switches to the **Fix** tab, and the corrected words animate in with wavy underlines. The user taps Send and the corrected message is sent.
3. Both sent messages are deleted with the dust ("Thanos") effect, and the chat returns to the opening state, so the clip loops.

What the viewer should notice:
- AI can restyle text in one tap (Biblical, then Short).
- Emojify adds fitting emoji.
- Fix corrects grammar and spelling, and each correction is highlighted.
- The result can be sent straight from the sheet.
- The feature lives in the message input field (the Ai button).

## 2. Format

**PLACEMENT:** confirmed. The clip shows the TOP part of the phone: status bar (iOS), navigation bar, then content. The input panel, and later the AI Editor sheet, are anchored to the **bottom of the visible area**. At 720 px = 402 pt (1.791 px/pt) the visible height is about 597 pt, against a full iPhone 17 Pro height of 874 pt. So either the clip was made at a reduced viewport height, or the keyboard area was cut away. The keyboard is never visible. **In the real app the sheet sits at the bottom of the full screen**, so the remake must emulate a shortened viewport of about 603 pt (780×1170 at 402 pt = 1.940 px/pt gives 603 pt). Cropping the top 603 pt of a full screen would cut off the input panel and the Apply button.

| iOS | value |
|---|---|
| Pixel size | 720 × 1070 |
| Duration | 19.500 s |
| Frame count | 1170 |
| fps | 60 |
| Region | top (status bar + nav bar + chat). Input panel and sheet sit at the visible bottom. |
| Status bar visible | yes: "9:41" left; cellular (4 bars), Wi‑Fi, full black battery right |
| Theme | light (custom gradient pattern wallpaper) |
| Seam (first vs last) | 2.06941 |
| Loop clean | no (> 0.5). Visually near-identical; residue is mostly encoding softness (frame 0 = I-frame, 1169 = GOP end) plus sticker/😋 phase and their freeze at the end (see §6). |

| Android | value |
|---|---|
| Pixel size | 720 × 1070 |
| Duration | 19.500 s |
| Frame count | 1170 |
| fps | 60 |
| Region | top (header + chat). Input panel and sheet sit at the visible bottom. |
| Status bar visible | **no**. The top ~50 px is empty header background with no time or icons, and the header's top edge looks cropped. |
| Theme | light (same wallpaper) |
| Seam | 1.98145 |
| Loop clean | no (> 0.5), same causes as iOS |

## 3. Timeline

Both platforms follow the **same timeline**: every beat starts on the same frame. (Correction: motion.csv values do NOT differ by ≤0.5 everywhere: 63 frames differ by >0.5, max 5.98 at frame 612, clustered in the sheet open/grow/close animations 182–192, 344–368, 600–632, 785–794, 1021–1031 and in the dust 1135–1148. The send‑flight of message 1 differs visibly, see row 27.) The table is valid for both; Android-only notes are in brackets. The tap indicator is a translucent light-blue ring, about 70–90 px thick, drawn over the UI. It appears large and thin around the target, thickens, then contracts onto the target (the moment of touch), and fades as the app reacts. It lasts about 35–40 frames.

| # | start | time (s) | end | dur (f) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 32 | 33 | Opening hold: chat with "Today" chip, outgoing frog sticker, outgoing "Let's do dinner this week", incoming 😋, incoming "What day?". Empty input "Message". | no | Frog sticker (animated loop); 😋 animated emoji loop |
| 2 | 33 | 0.55 | 40 | 8 | Typing starts. iOS: mic button morphs into the blue Send button inside the field, and the sticker icon becomes a smiley. [Android: mic → blue send; paperclip still visible until ~50] | no | mic→send morph, placeholder fades |
| 3 | 36 | 0.60 | ~128 | ~93 | Text 1 is inserted word by word, each word fading in from a blur (no keyboard visible): "Thursday I'm busy, but Friday I'm free all evening – or we can do lunch on Saturday around noon instead." | no | text reveal; sticker; 😋 |
| 4 | 56 | 0.93 | 69 | 14 | Input grows 1→2 lines; chat scrolls up; "Today" chip leaves the top | no | input height, message list offset |
| 5 | 81 | 1.35 | 95 | 15 | Input grows 2→3 lines. At ~84 the "✨Ai" button pops in at the top-right of the field (scale overshoot, rainbow ring at ~90) | no | input height, list offset, Ai button scale |
| 6 | 84 | 1.40 | ~165 | ~82 | Decorative burst around the Ai button: orange and blue felt-tip markers scribble squiggles and letters (U, G, A, T…), plus confetti dots, spilling out of the field over the chat. It fades out by ~165. | no | markers, squiggles, letters, dots |
| 7 | 104 | 1.73 | 118 | 15 | Input grows 3→4 lines | no | input height, list offset |
| 8 | 119 | 1.98 | 158 | 40 | Hold. Typed text complete (by ~128). | no | sticker, 😋, tail of the burst |
| 9 | 159 | 2.65 | 182 | 24 | Tap on the "✨Ai" button | yes: ring on the Ai button (top-right of the input field), contracts at ~177–179 | ring |
| 10 | 180 | 3.00 | 198 | 19 | AI Editor sheet opens. It appears blurred and semi-transparent, slides up ~20 px and sharpens. Chat behind dims; nav bar stays visible and dimmed. Style tab selected, no style chosen; "Original" + the typed text; "Emojify" unchecked. | ring fading over the sheet's copy icon | sheet (blur, opacity, y), dim overlay |
| 11 | 199 | 3.32 | 218 | 20 | Hold in the sheet | no | background sticker (dimmed) |
| 12 | 219 | 3.65 | 258 | 40 | Tap **Biblical**. Ring max ~228, contracts ~240, selection highlight on the chip at ~246. | yes: ring on the "Biblical" chip (5th style) | ring, chip highlight |
| 13 | 246 | 4.10 | ~300 | ~55 | Processing. Original text fades into grey shimmer lines (3 lines). iOS label "Original" → "Result" [Android keeps "Original"]. Small yellow ✨ sparkles animate next to "AI Editor". | no | shimmer sweep, sparkles |
| 14 | ~300 | 5.00 | ~408 | ~108 | Biblical result streams in word by word: "Thursday I am bound by toil, but Friday at sundown I go free. Or let us break bread at Saturday’s high sun. For verily it is written: "A merry heart doeth good like a medicine."" (note the curly ’ in "Saturday’s"). The last word "medicine" and the closing `."` only finish at ~402–408, i.e. after the Short tap ring has started. | no | text reveal; sparkles |
| 15 | 340 | 5.67 | 357 | 18 | Sheet grows upward (3→4 text lines) | no | sheet top, card height |
| 16 | 360 | 6.00 | 377 | 18 | Sheet grows again (4→5 lines); sheet top now about 88 px from the frame top | no | sheet top, card height |
| 17 | 378 | 6.30 | 398 | 21 | Sheet size settled; the tail of the Biblical text is still streaming ("…like a medicin" at 396, complete `medicine."` at ~408). Not a full hold. | no | last words fading in |
| 18 | ~399 | 6.65 | ~435 | ~37 | Tap **Short**. Ring max ~408, contracts ~420, selection moves Biblical→Short at 421. | yes: ring on the "Short" chip (2nd style) | ring, selection highlight |
| 19 | 421 | 7.02 | ~450 | ~30 | Short chip bounces (icon and label scale up ~1.3× at ~444, then back). Result text turns into shimmer (5 lines). Sparkles by the title. | no | chip scale, shimmer, sparkles |
| 20 | 450 | 7.50 | 479 | 30 | Shimmer loading (5 lines) | no | shimmer |
| 21 | 480 | 8.00 | 498 | 19 | Sheet shrinks down to a 2-line card; sheet top returns to about 147 px | no | sheet top, card height |
| 22 | 492 | 8.20 | ~530 | ~38 | Short result streams in: "Thursday I can't, so either Friday evening or Saturday afternoon" | no | text reveal |
| 23 | ~522 | 8.70 | ~558 | ~36 | Tap **Emojify**. Ring max ~528, contracts ~540, checkbox checked at ~550. | yes: ring on the Emojify checkbox (right of the "Result"/"Original" label row) | ring, checkbox fill |
| 24 | 550 | 9.17 | ~575 | ~25 | Emoji pop into the text: "evening 🌛 or Saturday afternoon 🌞". Text reflows. | no | emoji scale-in, text reflow |
| 25 | 576 | 9.60 | ~581 | ~6 | Short hold | no | – |
| 26 | ~582 | 9.70 | ~604 | ~23 | Tap the round **Send** button (right of Apply) | yes: ring on the sheet's blue paper-plane button, bottom-right | ring |
| 27 | 599 | 9.98 | ~625 | ~27 | Sheet slides down and closes; dim fades. The message is sent. **iOS:** the sheet's result card lifts out of the sheet and morphs into the bubble, which overshoots upward (bubble top ~y 400 at 605–610) and then settles down onto its slot by ~620. **Android:** the bubble slides up from the bottom straight to its slot, settled by ~612 (lower motion values 607–630). Time + ✓✓ fade in ~624–636. Input resets to "Message" with mic. | ring fading | sheet, dim, new bubble, list offset, send→mic morph |
| 28 | 626 | 10.43 | 662 | 37 | Hold: chat shows the new outgoing message "Thursday I can't, so either Friday evening 🌛 or Saturday afternoon 🌞" 9:41 PM ✓✓ | no | sticker, 😋 |
| 29 | 663 | 11.05 | ~756 | ~94 | Typing 2 (word-by-word blur reveal; mic→send morph at 663–666): "I should of said that im also available sunday and monday –there my days off. Wear do you want to go?" | no | text reveal |
| 30 | 685 | 11.42 | 698 | 14 | Input grows 1→2 lines | no | input height, list |
| 31 | 710 | 11.83 | 722 | 13 | Input grows 2→3 lines. "✨Ai" button pops in (~715 small, ~720 overshoot, ~725 settled). **No marker burst this time.** | no | input, list, Ai button scale |
| 32 | 733 | 12.22 | 747 | 15 | Input grows 3→4 lines | no | input, list |
| 33 | 748 | 12.47 | ~759 | ~12 | Hold, text complete | no | sticker, 😋 |
| 34 | ~760 | 12.67 | ~782 | ~23 | Tap the "✨Ai" button | yes: ring on the Ai button | ring |
| 35 | 780 | 13.00 | 798 | 19 | AI Editor opens (same blur/slide-in). Style tab, no style selected, "Original", text 2 (3 lines), Emojify unchecked. | ring fading | sheet, dim |
| 36 | 799 | 13.32 | ~821 | ~23 | Hold | no | – |
| 37 | ~822 | 13.70 | ~852 | ~31 | Tap **Fix** tab. Ring max ~828, contracts ~840. | yes: ring on the "Fix" segment (right) | ring |
| 38 | 841 | 14.02 | 851 | 11 | Segment highlight slides Style→Fix (stretching pill). Content morphs into Fix layout: style row and Emojify fade out; "Original: English" (iOS) / "Original" (Android) with a 1-line truncated original + "more"; divider; "Result" with the text. | no | segment pill, card relayout |
| 39 | 852 | 14.20 | ~950 | ~99 | Corrections animate word by word: each wrong word cross-fades to the corrected one and gets a blue wavy underline. Order: have (~858), I'm (~870), Sunday (~885), Monday (~898), they're (~912), Where (~930). | no | per-word crossfade, underline draw |
| 40 | 951 | 15.85 | ~999 | ~49 | Hold on the fixed result: "I should have said that I'm also available Sunday and Monday – they're my days off. Where do you want to go?" | no | – |
| 41 | ~1000 | 16.67 | ~1022 | ~23 | Tap the round **Send** button | yes: ring on the sheet's paper-plane button | ring |
| 42 | 1019 | 16.98 | ~1043 | ~25 | Sheet closes and message 2 is sent (bubble at ~1032, time/✓✓ fade in by ~1044) | ring fading | sheet, dim, bubble, list |
| 43 | 1044 | 17.40 | 1108 | 65 | Hold: chat with both new messages | no | sticker, 😋 |
| 44 | 1109 | 18.48 | ~1150 | ~42 | Both new outgoing messages are deleted with the dust effect. Both bubbles turn into particles in place (~1114). The list animates back down to the start position ("Today" chip returns, ~1114–1122). The particle cloud drifts up and to the left across the 😋, "Let's do dinner", the sticker and the header, fading out by ~1146–1150. | no (no context menu or confirmation is shown) | particles, list offset, "Today" chip |
| 45 | 1151 | 19.18 | 1169 | 19 | Settle and hold, equal to the start state in layout | no | nothing: motion ≈0 from ~1153 (sticker and 😋 are NOT animating here, while at frames 0–32 they animate, motion 0.6–1.8) |

## 4. Screens & UI

Order: chat screen → (input field expanded + Ai button) → AI Editor sheet, Style tab → chat → AI Editor sheet, Style → Fix tab → chat.

**iOS chat screen**
- Status bar: 9:41, signal, Wi‑Fi, battery.
- Nav bar (floating glass): round back-chevron button on the left; centered glass pill with "Emily Parker" + blue Premium star and "online" (blue, small) below; round avatar on the right with a light ring.
- Date chip "Today" (translucent brown pill).
- Messages: outgoing sticker (no bubble), outgoing light-yellow bubble with tail, incoming large animated emoji, incoming white bubble with tail. Outgoing bubbles show "9:41 PM ✓✓" (green-olive); incoming show "9:41 PM" (grey).
- Input panel: round glass paperclip button (left); glass field with "Message" placeholder and a sticker icon (half-moon/"clock"-like) inside on the right; round glass mic button (right). While typing: the sticker icon becomes a smiley, the mic becomes a blue round Send button inside the field, the field grows to 4 lines, and the "✨Ai" button sits in the field's top-right.

**Android chat screen**
- Header: flat cream/white (no status-bar icons); "←" back; round avatar; "Emily Parker" + blue star; "online" blue; "⋮" menu.
- Same chip and messages; Roboto font.
- Input panel: one rounded frosted field with a smiley on the left, "Message" placeholder, paperclip on the right inside the field, and a blue round mic button. While typing: blue send button, paperclip hidden, "✨Ai" in the top-right of the field.

**AI Editor sheet, iOS**
- Grabber; round "✕" (left); title "AI Editor" (centered; yellow ✨ sparkles animate to its right while processing); round "?" (right).
- Segmented control (white pill): Translate (文A icon) | Style (magic pen) | Fix (magnifier with check). Selected segment has a light grey pill.
- Card: style row of 6 chips with emoji icon + label (selected chip has a light grey rounded fill); divider; label row "Original"/"Result" (grey) with "◯ Emojify" checkbox on the right; text body (17 pt-ish); blue copy icon at the bottom right.
- Bottom: wide blue pill "Apply" + round blue paper-plane Send button.

**AI Editor sheet, iOS Fix tab**
- Card part 1: "Original: " (grey) + "English" (blue, link); 1-line truncated original (fades at the end) + "more" (blue); divider.
- Card part 2: "Result" (grey); corrected text with blue wavy underlines; copy icon.

**AI Editor sheet, Android**
- No grabber. "AI Editor" title left-aligned (sparkles to its right while processing); "✕" on the right; no "?".
- Segmented control: selected segment has a light-blue fill, blue icon and blue label.
- Selected style chip: light-blue fill, blue label.
- Labels "Original"/"Result" are bold black. Checkbox label is "emojify" (lowercase).
- Fix tab shows "Original" (no language). "more" sits right-aligned.
- Copy icon is an outline.

### Strings

| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui chrome | status bar time | iOS |
| Emily Parker | user content | nav title / header | both |
| online | ui | nav subtitle | both |
| Today | ui | date chip | both |
| Let's do dinner this week | user content | outgoing bubble (pre-existing) | both |
| What day? | user content | incoming bubble (pre-existing) | both |
| 9:41 PM | ui (time format) / content (time value) | every bubble timestamp | both |
| Message | ui | input placeholder | both |
| Thursday I'm busy, but Friday I'm free all evening – or we can do lunch on Saturday around noon instead. | user content | typed text 1 (input + sheet "Original") | both |
| Ai (with ✨) | ui (icon glyph) | AI button in the input | both |
| AI Editor | ui | sheet title | both |
| Translate | ui | segment 1 | both |
| Style | ui | segment 2 | both |
| Fix | ui | segment 3 | both |
| Formal | server content (tone title) | style chip 1 (🤝) | both |
| Short | server content | style chip 2 (🎯) | both |
| Tribal | server content | style chip 3 (🍖) | both |
| Zen | server content | style chip 4 (🗿) | both |
| Biblical | server content | style chip 5 (🕯️) | both |
| Corp | server content | style chip 6 (💼) | both |
| Original | ui | label above the text | both |
| Result | ui | label after processing (iOS in Style and Fix; Android only in Fix) | both |
| Emojify | ui | checkbox | iOS |
| emojify | ui | checkbox | Android |
| Apply | ui | primary button | both |
| Thursday I am bound by toil, but Friday at sundown I go free. Or let us break bread at Saturday’s high sun. For verily it is written: "A merry heart doeth good like a medicine." | content (AI output) | Biblical result | both |
| Thursday I can't, so either Friday evening or Saturday afternoon | content (AI output) | Short result | both |
| Thursday I can't, so either Friday evening 🌛 or Saturday afternoon 🌞 | content (AI output) | Short + Emojify; then sent bubble | both |
| I should of said that im also available sunday and monday –there my days off. Wear do you want to go? | user content | typed text 2 (note "–there" without a space; the input wraps "monday –" / "there…" on iOS) | both |
| Original: | ui | Fix tab label | iOS |
| English | ui (language name) | detected language link | iOS |
| I should of said that im also available | content | truncated original (Fix) | both |
| more | ui | expand link | both |
| I should have said that I'm also available Sunday and Monday – they're my days off. Where do you want to go? | content (AI output) | Fix result; then sent bubble 2. Underlined: have, I'm, Sunday, Monday, they're, Where. | both |

Line wraps: input 1, iOS: "Thursday I'm busy, but Friday / I'm free all evening – or we can / do lunch on Saturday around / noon instead." Android: "Thursday I'm busy, but Friday I'm / free all evening – or we can do / lunch on Saturday around noon / instead." Sheet "Original" (both): "Thursday I'm busy, but Friday I'm free / all evening – or we can do lunch on / Saturday around noon instead." Sent bubble 1 (both): "Thursday I can't, so either Friday evening / 🌛 or Saturday afternoon 🌞". Sent bubble 2 (both): "I should have said that I'm also available / Sunday and Monday – they're my days / off. Where do you want to go?". Input 2, iOS: "I should of said that im also / available sunday and monday – / there my days off. Wear do you / want to go?". Android: "… also / available sunday and monday / –there my days off. Wear do you / want to go?".

## 5. Assets

| type | description | animated | where | platform | source |
|---|---|---|---|---|---|
| avatar (photo) | Emily Parker: young woman with long red/auburn hair, looking back over her shoulder, dark brown background | no | nav bar right (iOS) / header left (Android) | both | custom content (need the image file) |
| sticker | Green cartoon frog in red boots holding 4 heart balloons (small magenta, orange, big red-pink, magenta). It waves, blinks and closes its eyes in a loop. | yes (TGS) | outgoing, first message | both | sticker pack not identified; need the .tgs + set |
| animated_emoji | 😋 face savoring food: blinks, squints, tongue moves | yes | incoming, large single-emoji message | both | Telegram animated emoji set (server) |
| wallpaper | 4-colour gradient (magenta/pink top-left, yellow-orange top-right, teal/cyan bottom-right, lavender bottom-left) with Telegram's "games" doodle pattern (gamepads, Game Boy, "GAME OVER", "PRESS START", VHS, tamagotchi, WASD keys, joystick…) at low opacity. It does not animate on send (verified by pixel sampling). | no | chat background | both | Telegram pattern + custom colours (need the exact wallpaper slug/colours) |
| custom_emoji | Style icons 🤝 Formal, 🎯 Short (dart in target), 🍖 Tribal (meat on bone), 🗿 Zen (moai), 🕯️ Biblical (candle), 💼 Corp (briefcase). In current builds these come from server tones (`emoji_id`). | look static in the clip; Short bounces on selection (UI scale) | Style row | both | Telegram server (custom emoji documents) |
| animated emoji (inline) | 🌛 (first quarter moon face), 🌞 (sun with face). **Animated** (verified 546–700 on both platforms): the moon closes its eyes and emits "zzz", the sun blinks/squints; they keep animating inside sent bubble 1. | yes | Emojify result and sent bubble 1 | both | Telegram animated emoji / custom-emoji documents (need the .tgs or custom emoji ids for 🌛 and 🌞; Apple-style art on both platforms) |
| icon | Premium star badge (blue) | no | next to the name | both | app bundled |
| icon | ✨Ai button glyph | pop-in scale | input field | both | app bundled |
| other (effect) | Marker-scribble burst (orange and blue felt-tip pens drawing squiggles, letters, confetti) | yes | around the Ai button, frames 84–165, first time only | both | **unknown**: not found in a quick search of the app code; probably a post-production overlay |
| other (effect) | Tap ring (light-blue translucent ring) | yes | every tap | both | post-production / demo overlay |
| background | Dimmed chat (frog sticker + hearts) stays visible above the AI Editor sheet; on Android more of it shows because the sheet top is lower (~155 px vs ~120 px on iOS at 204) | yes | behind the sheet | both | in-app |
| other (effect) | Yellow ✨ sparkles next to the sheet title while processing | yes | sheet title | both | in-app (assumed) |
| other (effect) | Shimmer placeholder lines | yes | result area while loading | both | in-app |
| other (effect) | Dust/disintegration of deleted messages | yes | frames 1109–1150 | both | in-app deletion effect (iOS dust / Android Thanos), assumed |
| icon | Translate (文A), Style (magic pen + sparkles), Fix (magnifier + check), copy, ✕, ?, back chevron / ←, ⋮, paperclip, sticker icon, smiley, mic, paper-plane send, ✓✓ | no | UI | both | app bundled |

## 6. Loop

- Seam: iOS 2.069, Android 1.981 (verified with seam.txt and a first/last luma diff). Not a perfect loop (> 0.5).
- Verified causes: the residue is global, not only the animated items (diff by region, iOS: wallpaper 2.23, status bar 1.17, sticker 3.74, 😋 2.41; Android similar). Frame 0 is an I-frame while frame 1169 is the end of a GOP (I-frames at 0, 600, 1024), so encoding softness is the main part. In addition the sticker and 😋 are frozen in the last ~17 frames (motion ≈0) but animate from frame 0, so the loop shows a motion restart even where poses match. In the remake keep both animations running through the loop point with matching phase, and encode so that the last frame matches the first.
- The difference image between the first and last frame shows only faint outlines of the sticker, the 😋 and text edges. The layout is identical (same messages, same scroll position, empty input with mic). Residue comes from the sticker and animated-emoji animation phase and slight softness or compression. The difference from frame 0 drops from ~28 (frames 1090–1109) to ~1.1 at frame 1169 (160 px grey copy).
- Loop design: the opening state already is the final state. The two sent messages are removed with the deletion dust effect and the list scrolls back. For a perfect remake:
  - delete exactly the two messages sent in the clip;
  - land the list at the exact start scroll offset, with the "Today" chip visible;
  - leave the input empty (no draft), mic visible, Ai button hidden;
  - leave no tap ring or particles on the last frame;
  - **match the frog sticker and 😋 animation phases** at frame 1169→0. Either restart both animations so they reach their frame‑0 pose exactly at the loop point, or make the clip length a multiple of their loop periods. The periods could not be measured exactly from these frames.
- The deletion is invisible: no context menu or selection is shown. In the demo it must be triggered by script (or as a remote deletion).

## 7. iOS vs Android

- Scenario, order and beat starts: identical (one shared timeline). Motion profiles are close but not ≤0.5 everywhere: 63 frames exceed 0.5 (max 5.98 at 612). Android's quiet baseline is higher (0.2–0.8 vs 0.0–0.2 on iOS during sheet holds) because the animated sticker remains visible above Android's lower sheet.
- Send animation: iOS morphs the sheet's result card into the bubble with an upward overshoot; Android slides the bubble straight into place (see row 27).
- Status bar: iOS shows a standard status bar (9:41, signal, Wi‑Fi, battery). Android shows none: the top ~50 px is empty header colour.
- Header: iOS has a floating glass back button, a centered name pill and the avatar on the right. Android has a flat cream app bar with ←, avatar + name on the left, and ⋮.
- Input: iOS has a separate round paperclip button on the left, a sticker icon inside the field, and a separate mic button. Android has a smiley inside on the left, a paperclip inside on the right, and a blue mic button.
- Sheet header: iOS has a grabber, round ✕ on the left, centered title and a round ? on the right. Android has a left-aligned title and ✕ on the right, with no ? and no grabber.
- Selection colours: iOS uses light-grey pills and black labels. Android uses a light-blue fill with blue icon and label.
- Label behaviour: in Style mode iOS switches "Original"→"Result" once processing starts. Android keeps "Original" throughout. In Fix mode iOS shows "Original: English" and Android shows "Original".
- Checkbox: iOS "Emojify", Android "emojify".
- Fonts: SF Pro vs Roboto. Input line wraps differ (see §4). Sheet and bubble wraps match.
- Typography weight: Android labels "Original"/"Result" are bold black; iOS labels are grey regular.

## 8. Old-design elements

The clips date from 2026‑03, so most of the chrome already looks recent (iOS glass nav and input). Points to check against the current builds:
- **Android header and input:** the flat cream app bar may differ from the current glass design. The current input uses `key_glass_defaultIcon` for the Ai button, which suggests a glass input panel.
- **Android status bar is missing.** The remake requires a standard status bar.
- **AI Editor style row:**
  - Current apps load tones from the server (`getTones`: title + `emoji_id`) and support custom styles ("Add Style", "Edit Style", "Share Style").
  - The row may scroll or show more chips, or an "Add Style" item.
  - The chip set and order (Formal, Short, Tribal, Zen, Biblical, Corp) must be verified. Unknown.
- **Sheet header icons:** whether iOS still has the "?" and Android still lacks it is unknown.
- **"Original:" + language link in Fix (iOS):** current strings exist (`TextProcessing.OriginalBadge` = "Original:", `TextProcessing.OriginalStyleBadge` = "Original", `TextProcessing.ResultBadge` = "Result"). Android current strings: `AIEditorOriginal`, `AIEditorResult`, `AIEditorEmojify` = "emojify".
- **Sheet presentation animation:** the blur-in plus slight slide may differ from the current sheet transition. Unknown.
- **Ai button marker burst:** likely not in-app. Unknown.
- **Bubble shapes, tails, ticks and the date chip:** appear current. Unknown in detail.
- **Non-premium state:** "Increase Limit" / "X50" must not appear, so the account must be Premium.

## 9. Demo-mode requirements

**Seed offline:**
- Account: Premium (no AI limits, no "Increase Limit").
- Contact/peer "Emily Parker": avatar photo, Premium star badge, status "online".
- Chat history, all at 9:41 PM and read (✓✓):
  1. outgoing frog sticker;
  2. outgoing "Let's do dinner this week";
  3. incoming 😋 (animated emoji);
  4. incoming "What day?".
- "Today" date header.
- Wallpaper: 4-colour gradient with the games pattern, light theme.
- Time format: 12h "PM" for EN.
- Status bar: iOS 9:41 standard; Android standard status bar per the requirements.

**Must work offline:**
- Server-config gate enabling AI compose and the Ai button in the input (iOS `TextProcessingScreen`; Android `ChatActivityEnterView.aiButton` / `AIEditorAlert`).
- Tones list with titles + custom emoji documents cached.
- Mocked AI responses with realistic latency:
  - Stylize(Biblical) → text A;
  - Stylize(Short) → text B;
  - Stylize(Short, emojify) → text B with 🌛/🌞;
  - Fix → corrected text with correction ranges (for the underlines) and detected language "English".
- Streaming/word-reveal of results, shimmer and sparkles.
- Sending from the sheet with instant "read" ticks.
- Deleting 2 messages with the dust effect.
- Sticker and animated-emoji playback.

**Scripted interactions (frames at 60 fps):**

| # | frame | action |
|---|---|---|
| 1 | 33 | insert text 1 (word-reveal, no keyboard) until ~128 |
| 2 | ~178 | tap the Ai button |
| 3 | ~240 | tap Biblical |
| 4 | ~420 | tap Short |
| 5 | ~540 | tap Emojify |
| 6 | ~600 | tap Send in the sheet |
| 7 | 663 | insert text 2 until ~756 |
| 8 | ~779 | tap Ai |
| 9 | ~840 | tap Fix |
| 10 | ~1019 | tap Send |
| 11 | 1109 | delete the two sent messages (no UI) |

Tap-ring overlay: appear ~20 frames before each touch, contract to the touch, fade ~15 frames after.

**Viewport:** the input panel and sheet must sit at the bottom of a ~603 pt-tall, 402 pt-wide viewport with no keyboard visible.

## 10. Localization

**UI strings (language pack):**

| string | iOS key | Android key |
|---|---|---|
| "Message" | – | – |
| "online" | – | – |
| "Today" | – | – |
| "AI Editor" | TextProcessing.TitleEdit | AIEditor |
| "Translate" | TextProcessing.TabTranslate | AIEditorTabTranslate |
| "Style" | TextProcessing.TabStylize | AIEditorTabStyle |
| "Fix" | TextProcessing.TabFix | AIEditorTabFix |
| "Original" | TextProcessing.OriginalStyleBadge | AIEditorOriginal |
| "Original:" | TextProcessing.OriginalBadge | – |
| "Result" | TextProcessing.ResultBadge | AIEditorResult |
| "Emojify"/"emojify" | TextProcessing.Emojify | AIEditorEmojify |
| "more" | TextProcessing.TextExpand | – |
| "Apply" | TextProcessing.ActionApply | AIEditorApply |
| language name "English" | – | – |
| time format "9:41 PM" | – | – |

The detected language name depends on the source language of the typed text, so in other languages it becomes that language's name.

**Content strings (need a per-language translation or authoring):**
- "Emily Parker" (may stay or be localized);
- "Let's do dinner this week";
- "What day?";
- typed text 1;
- Biblical result (needs an archaic or scriptural register in each language);
- Short result;
- Short+Emojify result (emoji placement);
- typed text 2 **with natural, language-specific mistakes**;
- the Fix result with the list of corrected words to underline;
- the truncated original shown in Fix (first words + "more");
- tone titles Formal / Short / Tribal / Zen / Biblical / Corp (server-provided per language).

**Timing-sensitive lengths:**
- The reveal durations of typed texts and results scale with word count.
- Line counts drive the beats:
  - input growth 1→4 lines (beats 4, 5, 7, 30–32);
  - the Ai button appears at the 2→3 line growth;
  - Biblical sheet growth 3→5 lines (beats 15, 16);
  - Short shrink to 2 lines (beat 21);
  - Fix card 3 lines;
  - sent bubble heights, which set the scroll offset before the deletion.
- Long tone titles may truncate or overflow the 6-chip row.
- "Original: <language>" may truncate.
- Keep the same line counts per language where possible, or let the beat durations follow the real text length while keeping the total at 1170 frames.

## 11. Verification

Independent check against the frames, motion.csv, seam.txt and ffprobe of both originals (2026-11-03).

**Checked**
- ffprobe: both 720×1070, 60/1 fps, 1170 frames, 19.500 s. Correct. motion.csv has 1169 rows (row k = frame k+1 vs k). 195 native frames f_NNNNN (every 6th) + 13 sheets per platform.
- Seam: iOS 2.06941, Android 1.98145. Correct.
- Motion onsets (>0.3 after ≥10 frames <0.3):
  - iOS: 300, 340, 400, 413, 480, 519, 579, 592, 909, 999, 1014. All explained: 300 → row 14; 340 → row 15; 400 → row 18; 413 → row 18 (ring growing to max ~408–415 and the closing `."` of the Biblical text); 480 → row 21; 519 → row 23; 579 → row 26; 592 → row 26 (ring max); 909 → row 39 (they're ~912); 999 → row 41; 1014 → row 41/42 (ring contracting before the close at 1019).
  - Android: 399, 480 only. Its baseline rarely drops below 0.3, because the animated sticker stays visible above the lower sheet. Both explained (rows 18 and 21).
  - No rows without motion found. The large motion blocks (33–128 typing, 56/81/104 growth, 180–198, 340–377, 480–498, 599–636, 685–747, 780–798, 1019–1043, 1109–1150) all match rows.
- Strings: compared in native frames 0, 150, 204, 396, 576, 660, 756, 960, 1104 (both platforms) and zooms. Names, "online", "Today", both pre-existing messages, "9:41"/"9:41 PM", "Message", typed texts 1 and 2 and their wraps, "AI Editor", Translate/Style/Fix, the six tone titles, Original/Result/"Original: English", Emojify/emojify, Apply, Short, Short+Emojify, the Fix result, the truncated original + "more", and both sent bubbles. All verbatim except for the apostrophe below.
- Region/status bar/theme: iOS top region with a 9:41 status bar (4 bars, Wi‑Fi, battery). Android has no status bar (empty ~50 px band above the header). Light theme. Correct.
- Assets: avatar, frog sticker, 😋, games-pattern gradient wallpaper, tone icons, Premium star, Ai glyph, marker burst, tap ring, sparkles/shimmer, dust. Present as described.
- iOS vs Android: the Android paperclip fades out (~54) during typing; Android sheet has no grabber and no "?", a left title, light-blue selection, bold "Original" kept in Style mode and "emojify" in lowercase; the Android Fix tab shows "Original" without a language and "more" right-aligned. Confirmed on the frames.

**Wrong → corrected**
1. "Motion profiles differ by ≤0.5": false. 63 frames exceed 0.5, max 5.98 at frame 612. Corrected in §3 intro and §7.
2. Row 17 claimed a hold on the *complete* Biblical result at 378–398. The text is still streaming (frame 396 shows "…like a medicin"), and it completes at ~408. Rows 14 and 17 were corrected.
3. Biblical result uses a curly apostrophe: "Saturday’s" (U+2019), not "Saturday's". Corrected in row 14 and the string table. Other apostrophes (I'm, can't, Let's, they're) look straight.
4. 🌛 and 🌞 were listed as static app emoji. They are **animated** (the moon falls asleep with "zzz", the sun blinks), in the sheet and in sent bubble 1, on both platforms. Corrected in §5. The required asset is now the animated emoji/custom-emoji files.
5. Row 27, the send animation: iOS lifts the sheet's result card out and morphs it into the bubble with an upward overshoot, settling by ~620. Android slides the bubble straight in, settled ~612. Corrected in row 27 and §7.
6. Row 45 listed "sticker, 😋" as moving. Motion is ≈0 from ~1153, so both are frozen at the end, while they animate at frame 0. Corrected in row 45 and the loop notes (§2, §6).
7. Loop residue was attributed mainly to sticker phase. A per-region diff shows it is global (wallpaper 2.2, status bar 1.2), so it is mostly encoding (frame 0 is an I-frame, the last frame is at the end of a GOP; I-frames at 0/600/1024). Corrected in §2 and §6.
8. Asset added: the dimmed chat (sticker) visible above the sheet, with more of it showing on Android (lower sheet top).
