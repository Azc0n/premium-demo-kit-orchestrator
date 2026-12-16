# animated_emoji: storyboard (iOS + Android)

Sources: `premium_promo_videos/ios/animated_emoji.mp4`, `premium_promo_videos/android/animated_emoji.mp4`.
Frame numbers are SOURCE frame indices at 60 fps. Where onsets are marked "~", they come from 2–3 frame tiles; the tolerance is ±2 frames.

## 1. Summary

The clip demonstrates **Premium animated (custom) emoji in messages and in the composer**. It opens on a private chat with a pink/lavender pattern wallpaper. The visible messages are one incoming big single emoji (Utya duck in sunglasses, animated) and two incoming text messages, each with 2–3 inline animated custom emoji. The user types "I almost forgot". A stylised 3D smiley icon (an After Effects overlay, not app UI) pops out of the emoji button, flips and returns to draw attention to the button. The user taps it and the keyboard turns into the emoji panel, which shows custom-emoji packs (Telemoji, Cherry, Utya, Fox, Frog…) as live animated tiles. The user picks two Telemoji (grinning face, face screaming in fear). Each pick flies into the input field and plays as an animated emoji, and the message is sent. The user then jumps to the Fox Emoji pack through the pack strip, types "We can get one at the mall", adds two fox emoji and sends again. The viewer should notice three things: every emoji in the panel, the input field and the bubbles is animated; whole custom packs are available; and the emoji mix freely with text. The clip loops through an edited transition. The chat scrolls up into a copy of its start state while the QWERTY keyboard slides back over the panel.

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 780 × 1170 |
| duration | 10.000 s |
| frame count | 600 (0–599) |
| fps | 60 |
| region | BOTTOM of the screen: chat lower part, input panel, keyboard / emoji panel, home indicator. Old screen = 390 pt × 2 px/pt (780 px), so the visible height is ≈585 pt. |
| status bar visible | no |
| theme | light (custom pink→lavender gradient pattern wallpaper, light system keyboard) |
| seam (first vs last) | 1.92349 |
| loop clean | no (above the 0.5 threshold; the layout matches, but animated emoji phases and a sub-pixel position differ) |

### Android
| property | value |
|---|---|
| pixel size | 720 × 1074 |
| duration | 10.000 s |
| frame count | 600 (0–599) |
| fps | 60 |
| region | BOTTOM of the screen: chat lower part, input panel, keyboard / emoji panel, 3-button navigation bar |
| status bar visible | no |
| theme | light (same wallpaper; Samsung-style light keyboard) |
| seam | 1.29843 |
| loop clean | no (same causes as iOS) |

Remake target: 780 × 1170 output, with the screen 402 pt wide → 1.940 px/pt. The visible area is ≈603 pt tall at the bottom of the screen, so there is no status bar. The frame shows the chat's lower part, the composer and the keyboard down to the home indicator / nav bar, which confirms the bottom placement.

## 3. Timeline

The ring tap indicator is a large, translucent lavender ring with a thick stroke, about 1.5–2× the target size. It is added in After Effects (not iOS touch dots). It appears around the target and contracts onto it, and the action fires when it is fully contracted (the ring vanishes on the action frame). All rows list the source frame.

### iOS
| # | start | time (s) | end | dur (f) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 61 | 62 | Static hold. Chat shows "Today" pill, big duck emoji, 2 incoming messages; empty field "Message" is focused (cursor blinks); QWERTY keyboard up | no | duck custom emoji animation: the strongest early motion is at ~18–28 (lenses flash cyan, glasses lift off the eyes, a sparkle appears; motion onset 18 in motion.csv, both platforms), then the glasses drop back by ~120; 5 inline animated emoji in bubbles; caret blink (~0.5 s period) |
| 2 | 62 | 1.03 | 92 | 31 | Typing "I almost forgot", one character every ~2 frames, each character fading in. Placeholder fades out at 62. Mic button morphs into the round purple Send (↑) button (62–67). The in-field sticker icon morphs into the smiley (emoji) icon (≈64–72). | no (no key pops shown) | text, caret, mic→send morph, sticker→smiley morph, emoji animations |
| 3 | 70 | 1.17 | ~120 | ~51 | **AE overlay**: a big 3D extruded white/lavender smiley icon grows out of the in-field emoji button (70–78) and moves only a short way left of it (its centre stays in the right third of the frame, ≈65–80 % of the width), while it grows to ≈380 px and covers the field and the top keyboard rows (peak size ~96). It turns about its vertical axis (edge-on around ~84 and again ~108), then shrinks flat back into the emoji button (114–120, a grey circle remains behind the smiley at ~118–119). Overlaps #2. | n/a (attention effect, not a tap) | 3D smiley overlay (scale, position, Y-rotation); emoji animations |
| 4 | ~121 | 2.02 | 142 | 22 | Ring appears (~123–124) around the emoji button and contracts (the faster final contraction is the 137–139 motion blip) | **yes**: ring on the in-field emoji (smiley) button, right side of the field | ring; emoji animations |
| 5 | 143 | 2.38 | ~165 | ~23 | Tap fires and the keyboard is replaced by the emoji panel. The keyboard slides down while the panel appears, and the chat shifts up ~20 px because the panel is taller. The field icon becomes a keyboard icon. The pack strip appears (⊕, recents, standard, Telemoji [selected], Cherry, Utya, Fox, Frog, Skull, Hand, a partly cut 11th). Emoji tiles pop in staggered, scaling up from 0 starting top-left. | no | keyboard, panel, chat list offset, tiles scale-in, icon morph |
| 6 | ~150 | 2.50 | 180 | ~31 | Ring around Telemoji row 1 col 5 (grinning face) contracts | **yes**: ring on Telemoji 😀 (row 1, col 5) | ring; all panel tiles animate |
| 7 | 181 | 3.02 | ~195 | ~15 | The picked emoji enlarges above its cell, then flies in an arc to the field after "I almost forgot " and lands ~195 | no | flying emoji (scale ~2× → text size), caret |
| 8 | ~196 | 3.27 | 210 | 15 | Hold | no | emoji animations, caret |
| 9 | 211 | 3.52 | 269 | 59 | The panel scrolls down ~3.5 rows with a smooth decelerating fling. The "TELEMOJI" header leaves the top. | no | panel content scroll |
| 10 | ~249 | 4.15 | 271 | ~23 | Ring around 😱 (row 5 col 7 of the scrolled view) contracts (overlaps the end of #9) | **yes**: ring on Telemoji 😱 | ring |
| 11 | 272 | 4.53 | ~290 | ~19 | 😱 pops up big (≈273–278) and flies into the field after 😀 | no | flying emoji |
| 12 | ~290 | 4.83 | ~308 | ~19 | Hold: "I almost forgot 😀 😱" | no | emoji animations, caret |
| 13 | ~309 | 5.15 | 328 | ~20 | Ring around Send contracts | **yes**: ring on the round purple Send (↑) button | ring |
| 14 | 329 | 5.48 | ~347 | ~19 | Sent: the text leaves the field and becomes an outgoing lavender bubble "I almost forgot 😀 😱 9:41 ✓✓", sliding up into the chat. The chat scrolls up (duck goes out of view). The field returns to "Message". Send morphs into a chevron-up (^) button. | no | bubble, chat scroll, field placeholder, button morph |
| 15 | ~340 | 5.67 | 359 | ~20 | Ring travels onto the Fox pack tab in the strip and contracts | **yes**: ring on the Fox Emoji tab (7th icon in the strip) | ring |
| 16 | 360 | 6.00 | 389 | 30 | Panel animates a scroll through the end of Telemoji, "CHERRY EMOJI", "UTYA EMOJI", to "FOX EMOJI" at the top. The strip selection moves to Fox. | no | panel scroll, strip highlight |
| 17 | 362 | 6.03 | ~393 | ~32 | Typing "We can get one at the mall" (concurrent with #16), ~1.2 frames per character, letters fading in. The chevron becomes Send at ~363. | no | text, caret, button morph |
| 18 | ~396 | 6.60 | 421 | ~26 | Ring around Fox row 1 col 1 contracts | **yes**: ring on fox emoji (row 1, col 1, wide-eyed fox) | ring |
| 19 | 422 | 7.03 | ~438 | ~17 | Fox pops and flies into the field after "mall " | no | flying emoji |
| 20 | ~438 | 7.30 | 451 | ~14 | Ring around Fox row 2 col 8 contracts | **yes**: ring on the party fox (row 2, col 8) | ring |
| 21 | 452 | 7.53 | ~468 | ~17 | Party fox pops and flies into the field | no | flying emoji |
| 22 | ~469 | 7.82 | ~477 | ~9 | Hold | no | emoji animations |
| 23 | ~478 | 7.97 | 493 | ~16 | Ring around Send contracts | **yes**: ring on Send | ring |
| 24 | 494 | 8.23 | ~512 | ~19 | Sent: outgoing bubble "We can get one at the mall 🦊 🦊 9:41 ✓✓". The chat scrolls up and the first incoming bubble is cut off at the top. The field shows "Message" and the button becomes the chevron (^). | no | bubble, chat scroll |
| 25 | ~513 | 8.55 | 568 | 56 | Static hold on the end state | no | all emoji animations, caret blink |
| 26 | 569 | 9.48 | ~596 | ~28 | **Edited loop transition**: the whole chat scrolls up fast, revealing a copy of the START state below the sent messages ("Today" pill, duck, two incoming messages). At the same time the QWERTY keyboard slides up over the emoji panel. The pack strip collapses. The field icon goes from keyboard to sticker and the chevron becomes the mic. | no | chat scroll, keyboard slide, strip, icons |
| 27 | ~596 | 9.93 | 599 | 4 | Settles; equals frame 0 except for emoji animation phases | no | emoji animations |

### Android
Same scenario and almost frame-identical timing (both cuts were edited together). Differences per row:

| # | start | time (s) | end | dur (f) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 61 | 62 | Static hold. "Today" pill, duck, 2 incoming messages (time 10:30). Field "Message", left smiley icon, paperclip + mic on the right. Light keyboard (!#1, ↵), 3-button nav bar. | no | duck, inline emoji, caret |
| 2 | 62 | 1.03 | 92 | 31 | Typing "I almost forgot". Paperclip and mic are replaced by the purple paper-plane Send icon. | no | text, caret, icon swap |
| 3 | 68 | 1.13 | ~128 | ~61 | AE 3D smiley overlay rises from the LEFT emoji button and moves only slightly right of it (centre stays at ≈20–30 % of the width), grows large over the field and keyboard, turns edge-on (~84, ~108) and returns into the left button. While it is out, the real left smiley icon is hidden. It is longer than iOS (motion until 127, settles 128; a single 0.31 blip at 129). | n/a | overlay |
| 4 | ~130 | 2.17 | 142 | ~13 | Ring on the left smiley button (visible from ~130–131; contraction gives the 137–138 motion blip) | **yes**: left emoji button | ring |
| 5 | 143 | 2.38 | ~165 | ~23 | Emoji panel opens. The left icon becomes a keyboard icon. Strip: recents, standard, Telemoji [selected], Cherry, Utya, Fox, Frog, Skull, Hand, a dark ball/moon pack (no ⊕), so the Fox tab is the 6th icon on Android (7th on iOS). Bottom bar: search, emoji [selected, purple], GIF, stickers, backspace. Tiles pop in. | no | panel, tiles |
| 6–25 | same frames as iOS (150 … 568) | | | | Same actions: 😀 pick (ring ~150–180, fly 181–195), scroll 211–269, 😱 (ring ~249–271, fly 272–290), Send (ring ~309–328, send 329). After the first send, the right button shows ^ (348–360). Ring on the Fox tab ~340–359, scroll 360–389 (headers "Cherry Emoji", "Utya Emoji", "Fox Emoji"), typing 362–~393, fox 1 (ring ~396–421, fly 422–438), party fox (ring ~438–451, fly 452–468), Send (ring ~478–493, send 494–512). After the 2nd send the right side shows **paperclip + mic** (not ^). Hold 513–568. | yes as iOS (the Send ring is on the paper-plane icon) | as iOS |
| 26 | 569 | 9.48 | ~597 | ~29 | Same loop transition (chat scroll into a copy of the start, keyboard slides up and briefly covers the nav bar area; the pack strip collapses to dots; the left icon goes from keyboard to smiley) | no | as iOS |
| 27 | ~597 | 9.95 | 599 | 3 | Settled (motion 0.26 at 597, 0.25 at 598, 0.04 at 599) | no | emoji animations |

## 4. Screens & UI

Screens in order: (A) private chat, keyboard up → (B) same chat with the emoji panel (Telemoji section) → (B') emoji panel scrolled → (B'') emoji panel on the Fox Emoji section → (A) via the edited transition.

Visible chrome. There is no navigation bar or header (bottom region only).
- iOS composer: paperclip (attach) | rounded field "Message" with a sticker icon inside on the right | mic. With text, the sticker icon becomes the smiley and the mic becomes the purple circle ↑. With the panel open, the in-field icon is a keyboard icon. When the field is empty and the panel is open, the right button is a chevron ^.
- iOS emoji panel: pink-tinted panel. Strip: ⊕, clock, smiley outline, then 8 pack icons. Section headers in purple caps. Bottom bar: globe (system), stickers, GIF, emoji [selected], backspace. Home indicator.
- Android composer: smiley/keyboard (left) | field "Message" | paperclip + mic, or purple paper plane.
- Android emoji panel: white/very light grey. Strip: clock, smiley outline, 8 pack icons (Fox = 6th icon; the dark ball/moon pack is fully visible, unlike iOS where it is cut). On the Fox view the Frog Emoji row is cut at the bottom edge (only the tops of the frogs show), while iOS shows the whole first Frog row. Grey title-case headers. Bottom bar: magnifier (search), smiley [purple, selected], GIF, sticker, backspace. Nav bar: |||, ○, <.
- Keyboards: iOS system QWERTY (shift, ⌫, 123, space, return, globe, dictation mic). Android QWERTY (outlined shift, ⌫, !#1, blank space bar, ↵).

| text | kind | where | platform |
|---|---|---|---|
| Today | ui chrome | date pill, top centre of chat | both |
| You coming to the party tomorrow? [🤯-skull emoji][🥳] | user content | incoming bubble 1 (line break after "party") | both |
| I still need to buy her a present [frog emoji][😍][cherry emoji] | user content | incoming bubble 2 (line break after "a") | both |
| 9:41 | ui (time) | timestamps of all bubbles | iOS |
| 10:30 | ui (time) | timestamps of all bubbles | Android |
| ✓✓ (read checks) | ui | outgoing bubbles | both |
| Message | ui chrome | input placeholder | both |
| I almost forgot | user content | typed, then outgoing bubble 1 (+ 😀 😱) | both |
| We can get one at the mall | user content | typed, then outgoing bubble 2 (+ 2 fox emoji) | both |
| TELEMOJI / Telemoji | content (emoji set title) | panel section header | iOS caps / Android title case |
| CHERRY EMOJI / Cherry Emoji | content (set title) | header passed while scrolling | iOS / Android |
| UTYA EMOJI / Utya Emoji | content (set title) | header passed while scrolling | iOS / Android |
| FOX EMOJI / Fox Emoji | content (set title) | header | iOS / Android |
| FROG EMOJI / Frog Emoji | content (set title) | header at the bottom of the Fox view | iOS / Android |
| GIF | ui chrome (icon glyph) | panel bottom bar | both |
| Q W E R T Y U I O P / A S D F G H J K L / Z X C V B N M | system keyboard | keyboard | both |
| 123, space, return | system keyboard | keyboard | iOS |
| !#1 | system keyboard | keyboard | Android |

## 5. Assets

All emoji below are animated custom emoji (TGS/WebM, Premium) unless noted. Telemoji, Cherry, Utya, Fox and Frog are Telegram-made emoji packs, which are server content (not bundled in the app binaries). They must be cached offline in demo mode.

| type | description | animated | where | platform | source |
|---|---|---|---|---|---|
| custom_emoji (big, single-emoji message) | Utya-style yellow duck wearing black sunglasses (glasses lift and drop, lenses flash cyan, sparkle) | yes | incoming big emoji above bubble 1 | both | Telegram "Utya Emoji" pack (assumed from the look; exact set and id unknown) |
| custom_emoji | white skull with the top of the head bursting / mind-blown (🤯-like skull) | yes | bubble 1, 1st emoji | both | probably the "Skull" pack seen in the strip (unknown) |
| custom_emoji | party face with a purple party hat and blower (🥳) | yes | bubble 1, 2nd | both | Telemoji (probable) |
| custom_emoji | green frog face, hands at its mouth, "?!" marks (worried/thinking) | yes | bubble 2, 1st | both | Frog Emoji pack |
| custom_emoji | heart-eyes face 😍 | yes | bubble 2, 2nd | both | Telemoji (probable) |
| custom_emoji | pink cherry character crying or screaming, with tears | yes | bubble 2, 3rd | both | Cherry Emoji pack |
| custom_emoji | Telemoji 😀 grinning face (its animation squints into 😆) | yes | picked 1st; outgoing bubble 1 | both | Telemoji |
| custom_emoji | Telemoji 😱 face screaming in fear | yes | picked 2nd; outgoing bubble 1 | both | Telemoji |
| custom_emoji | orange fox, wide eyes (Fox pack row 1 col 1) | yes | picked 3rd; outgoing bubble 2 | both | Fox Emoji pack |
| custom_emoji | orange fox with confetti / party (row 2 col 8) | yes | picked 4th; outgoing bubble 2 | both | Fox Emoji pack |
| custom_emoji sets (panel content) | full grids of Telemoji (~64+ visible), Cherry Emoji, Utya Emoji, Fox Emoji (24 visible), Frog Emoji (first row) | yes | emoji panel | both | Telegram packs |
| icon (pack strip thumbnails) | Telemoji smile, Cherry, Utya duck, Fox, Frog, Skull, Hand ✋, partly cut dark ball/moon pack | yes (thumbnails animate) | panel strip | both | pack thumbnails (Skull/Hand/dark pack names unknown) |
| wallpaper | Telegram doodle pattern (party items, panda, envelope, pineapple…) over a lavender (left) → pink (right) gradient | no | chat background | both | Telegram built-in pattern wallpaper. The exact pattern slug and gradient colours are unknown and must be matched. |
| icon (AE overlay) | 3D extruded white/lavender smiley face | yes (AE) | #3 attention effect | both | custom After Effects element, not in the app |
| icon (AE overlay) | lavender contracting ring tap indicator | yes (AE) | every tap | both | custom AE element |
| avatar | none visible (private chat, no avatars) | — | — | — | — |

## 6. Loop

- Seam: iOS 1.92, Android 1.30, so neither loop is perfect (≤0.5 required). The difference images show only faint edge outlines across the frame (a sub-pixel or compression offset after the edited scroll) and stronger differences on the duck and on the 5 inline emoji (animation phase).
- The start state equals the end of the transition: chat with "Today", duck, 2 incoming messages, empty "Message" field with the keyboard up. The real end state (2 sent messages, emoji panel open) never returns in-app. The original fakes the return with an edited scroll into a duplicated start state.
- For a perfect remake:
  1. Record the scenario in-app and build the return as a real, scripted reset. The cleanest option is a demo-mode "rewind" that drops the two sent messages and switches the panel back to the keyboard with the same slide, so the end layout matches the start pixel for pixel. Alternatively, reproduce the original effect in edit: scroll the chat up into a fresh capture of the start state while the keyboard slides up.
  2. Lock all animated emoji phases so that frame 599 → frame 0 is continuous. Either make the emoji loops fit a whole number of cycles within 600 frames (the duck and inline emoji playback must restart in sync), or freeze-match by starting playback at the same phase. Demo mode should allow restarting animations deterministically at t=0.
  3. Caret blink phase at frame 599 must lead into frame 0 (caret not visible at frame 0).
  4. Wallpaper must be static (no parallax or gradient motion).

## 7. iOS vs Android

- Timing: identical frame for frame (same edit), except the 3D overlay. Android runs 68–~128 vs iOS 70–~120, so the Android emoji-button ring is shorter (~130–142 vs ~123–142). Both fire at 143.
- Emoji button position: iOS inside the field on the right; Android at the left of the field. The overlay therefore flies left on iOS and right on Android.
- Send button: iOS purple circle with ↑; Android purple paper plane (no circle).
- Idle right-side controls: iOS mic (and the sticker icon inside the field); Android paperclip + mic (attach is at the far left on iOS).
- After the 1st send both show ^. After the 2nd send iOS shows ^ but Android shows paperclip + mic.
- Emoji panel: iOS pink-tinted background, ⊕ "add" button first in the strip, caps headers, bottom bar globe / stickers / GIF / emoji / ⌫. Android white background, no ⊕, title-case grey headers, bottom bar search / emoji / GIF / stickers / ⌫.
- Time: 9:41 (iOS) vs 10:30 (Android).
- Outgoing bubble: iOS lavender; Android very light pink-white, purple checks.
- Keyboard: iOS system keyboard (123/space/return, globe + dictation row); Android keyboard with !#1 and ↵, plus a 3-button nav bar.
- Pixel size: 780×1170 vs 720×1074.
- Content and wording: identical.

## 8. Old-design elements

- iOS composer: flat translucent grey input bar with a plain rounded field, a separate paperclip and mic. Current iOS (26-style "glass") draws attach, field and mic/send as separate floating glass capsules. Current look: verify in telegram-ios-master.
- iOS emoji panel: pink-tinted panel with an ⊕ icon and uppercase section titles. The current panel may have glass backgrounds, a search field and different header styling (unknown, verify in code).
- iOS sticker icon inside the field (the sticker/emoji toggle) and the chevron ^ after send: current behaviour unknown.
- iOS keyboard: pre-iOS 26 keyboard (rectangular keys, grey function keys). iOS 26 keyboard has rounder keys and a glass look. It comes from the simulator OS, not Telegram.
- Bubbles: old bubble shape with tail; outgoing lavender from a custom theme colour. The current tail and corner radius differ slightly (unknown).
- Android: Samsung-like keyboard and a 3-button nav bar. The required recording setup uses a Pixel 10 Pro with gesture nav and Gboard, so the keyboard and nav bar will look different.
- Android emoji panel bottom bar (search / emoji / GIF / stickers): current tab layout and icons are unknown.
- Android composer smiley-left and paper-plane: likely still current, but the icons may be refreshed (unknown).
- Fonts: SF Pro (iOS) and Roboto (Android). Probably unchanged.
- Read checks colour, timestamp style: may change with the theme.
- The AE 3D smiley overlay and lavender ring are edit elements and need a decision: recreate them, or use the current standard tap indicator.

## 9. Demo-mode requirements

- Account: Premium active (custom emoji are usable; the panel shows Premium packs unlocked with no lock icons).
- Chat: one private chat, header not visible. Seeded messages, all with date "Today":
  1. incoming single-custom-emoji message (Utya sunglasses duck), shown big with no bubble;
  2. incoming "You coming to the party tomorrow? [skull-mind-blown][🥳]";
  3. incoming "I still need to buy her a present [frog][😍][cherry]".
  Timestamps: 9:41 on iOS, 10:30 on Android, matching the status-time convention of the recording skills.
- Wallpaper: pattern wallpaper with the lavender→pink gradient on this chat. Outgoing bubble colour lavender (theme accent purple).
- Emoji packs installed and cached offline, in this order in the strip: Telemoji, Cherry Emoji, Utya Emoji, Fox Emoji, Frog Emoji, Skull pack, Hand pack, dark-ball pack. All TGS/WebM files and thumbnails must be cached, because the panel must render animated tiles with no network. The recents tab can be empty.
- Send must work offline: message appears as sent and read (✓✓) immediately, with no clock icon.
- Composer starts focused with the keyboard up and the caret blinking.
- Scripted interactions (frame = 60 fps from clip start):
  - typing "I almost forgot" at 62–92;
  - tap the emoji button at 143;
  - tap Telemoji 😀 (row 1 col 5) at 181;
  - fling or scroll the panel 211–269 by about 3.5 rows so 😱 is at row 5 col 7;
  - tap 😱 at 272;
  - tap Send at 329;
  - tap the Fox pack tab at 360 (animated scroll to Fox until 389);
  - type "We can get one at the mall" at 362–393;
  - tap fox row 1 col 1 at 422;
  - tap party fox row 2 col 8 at 452;
  - tap Send at 494;
  - hold to 568;
  - return to the start (transition 569–596).
  The emoji "fly to field" animation must exist in the current app or be recreated.
- Tap indicators are visible: the ring appears ~15–30 frames before each tap and contracts.
- Optional: the 3D smiley overlay (70–120) is an edit effect.

## 10. Localization

- UI strings (app language pack): "Today" (date pill), "Message" (input placeholder), time format (9:41 / 10:30 may change with 12/24-hour locale). The system keyboard layout (letters, "space", "return", "123", "!#1") must switch to each locale's keyboard. The panel bottom-bar "GIF" glyph is an icon.
- Emoji set titles ("Telemoji", "Cherry Emoji", "Utya Emoji", "Fox Emoji", "Frog Emoji") are server set titles and are NOT in the language pack. Decide whether to keep them in English or seed localized titles in demo mode.
- Content strings (need a translation per language):
  1. "You coming to the party tomorrow?"
  2. "I still need to buy her a present"
  3. "I almost forgot"
  4. "We can get one at the mall"
- Timing notes:
  - typed string 3 occupies frames 62–92 (31 f for 15 chars) and string 4 occupies 362–393 (32 f for 26 chars). Longer translations need a faster per-character rate, or must still finish before the next tap (by 143 and by ~396).
  - Bubble line breaks will change. Incoming bubbles 1–2 wrap onto 2 lines in English; longer text can add lines and push the duck partly off the top. Short outgoing texts must stay on one line with the emoji, or the layout shifts.
  - The emoji inserted after the text must stay visible in the field, so string 4 + 2 emoji must fit one field line (about 300 pt).
  - RTL languages (ar, fa, he): the composer and bubbles mirror and emoji fly targets change.

## 11. Verification

Independent check against the frames, motion.csv, seam.txt and ffprobe of both originals.

**Checked**
- ffprobe: iOS 780×1170, Android 720×1074, both 60/1 fps, 600 frames (10.000 s). Matches section 2.
- seam.txt: iOS 1.92349, Android 1.29843. Matches.
- Region (bottom, no status bar) and theme (light): confirmed on first.png, the sheets and the native frames.
- Motion onsets (value > 0.3 after ≥ 10 quiet frames). iOS: 18, 71, 137. Android: 18, 71 (plus sub-threshold-length blips at 129 and 137). The 2nd half of the clip never goes quiet for 10 frames because the panel tiles animate all the time. So the large jumps were also checked: 144 (panel), 212 (scroll), 271–276 (😱), 330 (send), 361 (Fox tab), 421 (fox), 451 (party fox), 495 (send), 570 (loop edit), on both platforms. All of them fall within ±2 frames of a timeline row.
  - 18: the duck's sunglasses flash, lift and sparkle. It was only implied in row 1 and is now named there explicitly.
  - 71: the overlay (iOS row 3 at 70, Android row 3 at 68) ✓.
  - 137 (iOS), 129 and 137 (Android): the end of the overlay and the final contraction of the ring (row 4) ✓.
  - Every row has motion behind it. The "hold" rows still contain the emoji animations.
- Strings: compared verbatim on native frames f_00000, f_00072, f_00180, f_00336, f_00372, f_00396 and f_00516 (iOS), and f_00000, f_00084, f_00156, f_00348, f_00384 and f_00516 (Android). "Today", "You coming to the party / tomorrow?", "I still need to buy her a / present", "Message", "I almost forgot", "We can get one at the mall", 9:41 / 10:30, TELEMOJI / Telemoji, CHERRY EMOJI / Cherry Emoji, UTYA EMOJI, FOX EMOJI / Fox Emoji, FROG EMOJI / Frog Emoji, GIF, 123 / space / return, !#1: all correct, line breaks included.
- Tap targets: 😀 row 1 col 5, 😱 row 5 col 7 of the scrolled view, fox row 1 col 1, party fox row 2 col 8, and the Send / emoji buttons were all confirmed on both platforms.
- iOS vs Android differences: spot-checked and confirmed. These are the emoji button right-in-field (iOS) vs left (Android), ↑ circle vs paper plane, ^ after the 1st send on both, ^ (iOS) vs paperclip + mic (Android) after the 2nd send, ⊕ only on iOS, caps vs title-case headers, the bottom-bar order, the bubble colours and the times.
- Assets: no avatar, sticker or extra emoji is missing. The only refinement is that the Android strip's 10th icon (dark ball/moon pack) is fully visible.

**Corrected**
1. The overlay paths (iOS and Android row 3) were overstated as "swings left/right across the field and keyboard". The smiley stays near its button, travelling only about 1/5 of the width (iOS centre ≈65–80 % of the width, Android ≈20–30 %), and gets large. It turns edge-on twice (~84 and ~108). On Android the real left smiley icon is hidden while the overlay is out.
2. Row 1 now names the duck's sunglasses animation at 18–28, which is the motion onset at frame 18 on both platforms.
3. Row 4 (both platforms): ring visibility frames refined (iOS ~123–124, Android ~130–131) and the 137–139 blip attributed to the ring.
4. Android row 27: the settle frame was given as "598, motion 0.0". The real values are 0.26 / 0.25 / 0.04 at 597 / 598 / 599, so the clip settles at ~597.
5. Android Fox tab = 6th strip icon (no ⊕). On Android the Frog Emoji row is cut at the bottom of the Fox view.
6. Android row 26 now says that the pack strip collapses to dots and the keyboard slides over the nav-bar area.
7. Removed the meaningless "phone mock hangs from the top" sentence in the remake-target note.

No changes were needed to the formats, seam values, frame counts, strings, beat frames or the asset list.

