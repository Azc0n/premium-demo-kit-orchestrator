# Storyboard — Premium feature "effects" (Message Effects)

Sources: `premium_promo_videos/ios/effects.mp4`, `premium_promo_videos/android/effects.mp4`. Frame numbers are source frame indices at 60 fps. iOS and Android follow the same edit: their motion.csv curves match frame for frame (every peak lands on the same frame ±1). So the timeline is given once in full for iOS and repeated for Android, with only the differences changed.

## 1. Summary

The clip shows **Message Effects**: a full-screen animation attached to a message when it is sent. In a 1:1 chat with "Emma" (Premium, star badge), the user has drafted a birthday wish. They **long-press Send**, and the send-options menu opens with an **"Add an animated effect"** bar of 7 emoji. They tap ❤️ and preview the heart burst. They expand the bar into the full effect picker and tap 🍾 (champagne burst). Then they scroll to the **MESSAGE EFFECTS** section of premium animated-sticker effects and tap the strawberry-with-gift sticker (balloons, plush bunny, teddy bears, chocolates). Finally they **tap Send**: the message lands in the chat with a "Today" date pill and the chosen effect replays over the chat. Emma then answers with a text that carries a 🦄 effect (rainbow cat, fairy, clouds), and then a **round video message** with a ❤️ effect. The clip holds, then crossfades back to the start. Viewers should notice three things. Any message (text or video note) can carry an effect. Effects play full screen over the UI. A message with an effect shows a tiny effect emoji next to its timestamp (❤️, 🍾, 🎂-like, 🦄).

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 1178 × 1752 |
| duration | 18.000 s |
| frame count | 1080 (0–1079) |
| fps | 60 |
| region | TOP of the phone screen (status bar → nav bar → chat → input → upper 2 keyboard rows). Confirms the placement fact |
| status bar | visible in chat states: "9:41" (left), cellular 4 bars, Wi‑Fi, full black battery. Hidden under the blur while the send menu / effect picker is open (frames ~60–606) |
| theme | light (Day). Chat wallpaper = green→yellow→teal→blue 4-colour gradient with the Telegram "math formulas" doodle pattern |
| seam (first vs last) | 2.81 |
| loop clean | no (end is a hand-made ~16-frame crossfade; residual difference 2.81 > 0.5) |

### Android
| property | value |
|---|---|
| pixel size | 1178 × 1752 |
| duration | 18.000 s |
| frame count | 1080 (0–1079) |
| fps | 60 |
| region | TOP of the phone screen (status-bar area → action bar → chat → input → keyboard suggestion row + first key row) |
| status bar | area present (blue band, y≈0–100 px) but **empty**: no time, no icons |
| theme | light (default blue Telegram Android action bar), same math-pattern gradient wallpaper |
| seam | 3.72 |
| loop clean | no (same crossfade method) |

Scale note: 1178 px across the screen width. At 402 pt that is ≈2.93 px/pt, so the 1752 px height ≈ 598 pt of the screen top. The required 780 × 1170 output is 402 pt wide × ≈603 pt high (1.94 px/pt), which is almost the same visible region.

## 3. Timeline

Recurring tap indicator (both platforms): a translucent light-blue circle. It first shows as a **ring** larger than the target, shrinks onto the target, and ends as a **filled translucent disc** while the finger is "down". The disc fades after the release. Motion spikes at every whole second — the change into frames ≡ 0 (mod 60): 120, 180, …, 1020 (motion.csv rows with pts_time = n.000; the jump is clearest in static stretches, e.g. 0.90 at #120 and 1.23 at #1020) — are **encoding artefacts** (GOP/keyframe), not beats. (Corrected in §11: earlier text said ≡ 59.)

### iOS
| # | start | time (s) | end | dur (fr) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 5 | 6 | Static opening: chat with Emma, keyboard up, draft "Happy Birthday! …" in the input field, Send (blue circle ↑) visible | no | particles of the partly visible animated sticker at the top (pink lips, yellow sparkle) |
| 2 | 6 | 0.10 | 59 | 54 | **Long-press on Send**: ring appears ~#9–12, grows to max ~#24, shrinks ~#30–36 into a filled disc that stays on Send to #60 | yes: ring→held disc on the Send button | tap ring; top-sticker particles (motion 0.04–0.30) |
| 3 | 60 | 1.00 | 100 | 41 | **Send-options menu opens** (fast part 60–78, settles ~100). Whole chat, status bar, nav bar and keyboard blur to a pale frosted backdrop. The draft becomes a floating green outgoing-style bubble preview (right-aligned, Send button beside it). Above it is the effect bar ("Add an animated effect" + 👍 👎 ❤️ 🔥 🎉 💩 🥰 + grey ⌄ chevron); below it is a menu: "Send Without Sound" 🔇, "Schedule Message" ⏰ (2nd item faded by the bottom fade). | disc on Send fades by ~#72 | blur, bubble preview, effect bar, menu (move/scale-in) |
| 4 | 101 | 1.68 | 126 | 26 | Static hold on the open menu | no | nothing |
| 5 | 127 | 2.12 | 150 | 24 | **Tap ❤️** in the effect bar: a small ring appears ~#128 over 👎/❤️, **grows** to its maximum ~#143–145 (motion onset #143, ≈0.35; Android peak 0.99 at #145), then shrinks onto ❤️; disc at #148–150 | yes: ring→disc on ❤️ (3rd emoji) | ring |
| 6 | 151 | 2.52 | 251 | 101 | **❤️ effect preview**: glossy hearts (red, pink, magenta, purple, blue, teal, green, yellow, orange) burst from the bubble and float up across the whole screen. A small red ❤️ indicator appears at the bubble's bottom-right ~#152. The ❤️ cell in the bar now looks smaller (selected) | no | hearts, bubble indicator |
| 7 | 252 | 4.20 | 269 | 18 | **Tap ⌄ chevron** (right end of the bar): ring ~#252–264, disc #264–270 | yes: ring→disc on the chevron | ring, hearts |
| 8 | 270 | 4.50 | 287 | 18 | **Effect bar expands into the full effect picker** (motion peak #274): the panel grows upward into a rounded card (y≈390–1080 native) with the search row "Search Effect" + category icons (♡, 🎉 outline, 👍, 👎, 😁 partial) and a 4-row × 8 emoji grid (see §4). The bubble preview stays below | no | panel morph, hearts |
| 9 | 288 | 4.80 | 300 | 13 | **Tap 🍾** (row 3, col 6): ring ~#288–294, disc #300 | yes: ring→disc on 🍾 | ring, falling hearts |
| 10 | 301 | 5.02 | 390 | 90 | **🍾 effect preview**: cream "pop" cloud with a yellow star burst over the bubble/Send (~#306–320). 5+ champagne bottles fly and spray foam bubbles, then champagne coupes/flutes rise and clink. The bubble indicator changes from ❤️ to a tiny 🍾. Last hearts leave the top | no | bottles, foam bubbles, glasses, indicator |
| 11 | 391 | 6.52 | 431 | 41 | **Picker scrolls** (fast fling, peaks #397/#407): the grid scrolls up through more emoji rows (sampled: 💔 🤨 😐 🍓 🫠? 💋 🖕 😈; 😴 😭 🤓 👻 🧑‍💻 👀 🎃 🙈; 😇 😨 🤝 ✍️ 🤗 🫡 🎅 🎄; ☃️ 💅 🤪 🗿 🆒 💘 🙉 🦄; 😘 💊 🙊 😎 👾 🤷‍♂️ 🤷 🤷‍♀️; 🎆 🎈 🏴‍☠️ 🐾 😛 👋 👑 👮; 💃 💎 💐 💥 💸 🔝 🔞 🕺; 🖖 😊 😫 😵‍💫 🤍 🤎 🤑 🥴; approximate, read during motion). It stops at ~#432 with the last emoji row at the top and the **"MESSAGE EFFECTS"** section header plus 2½ rows of sticker effects below | none visible | grid content, glasses, confetti |
| 12 | 432 | 7.20 | 450 | 19 | **Tap the strawberry-with-blue-gift sticker effect** (MESSAGE EFFECTS row 2, col 3): ring ~#432–444, disc ~#450 | yes: ring→disc on that sticker cell | ring, confetti |
| 13 | 451 | 7.52 | 581 | 131 | **Sticker-effect preview**: purple smoke puffs and yellow streaks burst from the bubble (#456–480). Then these float up and around: a big pink heart balloon, a brown plush bunny, yellow and blue balloons, an orange teddy bear with green bow, a tan teddy with green hat and vest, chocolate candies, love-letter envelopes, kiss lips, small hearts (red, blue, yellow, green), white coconut sweets. The bubble indicator changes to a tiny cake-like icon (white cake with red berries, likely 🎂). The sticker cell in the grid also animates | no | all listed effect objects |
| 14 | 582 | 9.70 | 600 | 19 | **Tap Send** (blue ↑ beside the preview bubble): ring ~#582–594, disc #600 | yes: ring→disc on Send | ring, effect tail (teddies, balloon) |
| 15 | 601 | 10.02 | 616 | 16 | **Message sent**: blur dissolves. The bubble flies into the chat as an outgoing message under a new **"Today"** date pill (time 9:41, ✓✓ read, 🎂-like indicator). Status bar, nav bar and keyboard reappear. The input is now empty: "Message" placeholder, sticker icon, mic. The sticker effect **restarts** from its burst over the chat. The wallpaper gradient begins to shift toward teal/blue | no | blur fade, bubble flight, chat scroll, effect, wallpaper gradient |
| 16 | 617 | 10.28 | 749 | 133 | Sticker effect plays over the chat (balloons/bunny/bears drift up and out). It is **not** finished before the next message: at #732–750 the yellow balloon, the plush bunny and both teddy bears are still on screen (motion 0.5–2), and the orange teddy is still visible at #762, overlapping the start of the 🦄 effect | no | effect objects, wallpaper gradient |
| 17 | 750 | 12.50 | 766 | 17 | **Incoming text from Emma** slides in at the bottom (motion jump at #751); the chat scrolls up ≈1 bubble. Its 🦄 effect starts (pink cloud puff trail from the left/bottom, green fairy) while the tail of the sticker effect (orange teddy) is still visible until ~#765 | no | chat scroll, new bubble, effect |
| 18 | 767 | 12.78 | 899 | 133 | **🦄 effect**: a rainbow-bodied orange cat flies an arc over the bubbles, trailing a rainbow. Also: pink cloud trail, white clouds, a green fairy, butterflies (blue, green, purple, orange), soap bubbles, iridescent heart/star balloons, sparkles. A 🦄 indicator sits beside the bubble's 9:41. Fades by ~#899 | no | effect objects, wallpaper |
| 19 | 900 | 15.00 | 915 | 16 | **Incoming round video message** from Emma: the chat scrolls up ≈ one video height, and the circle (woman with headphones) appears below the 🦄 message. Its ❤️ effect starts | no | chat scroll, video note, effect |
| 20 | 916 | 15.27 | 1019 | 104 | **❤️ video effect**: yellow ring and light rays around the circle, pink/magenta hearts and heart-shaped smoke, purple confetti, sparkles. A ❤️ indicator sits beside the video's 9:41 pill. Fades by ~#1019 | no | effect, video content |
| 21 | 1020 | 17.00 | 1063 | 44 | Hold on the final chat. The video note keeps playing (slight head/hand motion, motion ≈0.1) | no | video-note pixels only |
| 22 | 1064 | 17.73 | 1079 | 16 | **Loop crossfade**: full-frame dissolve from the final state into the opening state (peak #1067–1068). Frame 1079 ≈ frame 0 with a faint residual | no | whole-frame dissolve |

### Android (same frames; differences in content only)
| # | start | time (s) | end | dur | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 5 | 6 | Static opening: blue action bar (← back, avatar, "Emma" + star, "online", ⋮), keyboard up, draft in the input, paper-plane Send (blue) | no | top-sticker particles |
| 2 | 6 | 0.10 | 59 | 54 | Long-press on Send: ring→held disc, as on iOS | yes: on the paper-plane Send | ring, particles (motion up to 0.73) |
| 3 | 60 | 1.00 | 100 | 41 | Send menu opens; blur; effect bar "Add an animated effect" + same 7 emoji + chevron; menu "Schedule Message" (calendar icon) first, then "Send Without Sound" (crossed bell) faded. Send button = blue circle with white paper plane | disc fades by ~#72 | as iOS |
| 4 | 101 | 1.68 | 126 | 26 | Static hold | no | — |
| 5 | 127 | 2.12 | 150 | 24 | Tap ❤️ | yes: on ❤️ | ring |
| 6 | 151 | 2.52 | 251 | 101 | ❤️ effect preview; red ❤️ indicator in bubble | no | hearts |
| 7 | 252 | 4.20 | 269 | 18 | Tap ⌄ chevron | yes: on chevron | ring |
| 8 | 270 | 4.50 | 287 | 18 | Expansion to full picker: search row "Search" + icons ♡ 👍 👎 🎉 👋 (partial next); same grid | no | panel |
| 9 | 288 | 4.80 | 300 | 13 | Tap 🍾 | yes: on 🍾 | ring |
| 10 | 301 | 5.02 | 390 | 90 | 🍾 effect | no | as iOS |
| 11 | 391 | 6.52 | 431 | 41 | Fling scroll to "Message Effects" (title case) | none visible | as iOS |
| 12 | 432 | 7.20 | 450 | 19 | Tap strawberry-gift sticker | yes | ring |
| 13 | 451 | 7.52 | 581 | 131 | Sticker-effect preview | no | as iOS |
| 14 | 582 | 9.70 | 600 | 19 | Tap Send | yes: on Send | ring |
| 15 | 601 | 10.02 | 616 | 16 | Sent; "Today" pill; empty input = sticker-face icon, "Message", 📎, mic; effect restarts | no | as iOS |
| 16 | 617 | 10.28 | 749 | 133 | Effect over chat | no | as iOS |
| 17 | 750 | 12.50 | 766 | 17 | Incoming 🦄 text | no | as iOS |
| 18 | 767 | 12.78 | 899 | 133 | 🦄 effect | no | as iOS |
| 19 | 900 | 15.00 | 915 | 16 | Incoming round video | no | as iOS |
| 20 | 916 | 15.27 | 1019 | 104 | ❤️ video effect | no | as iOS |
| 21 | 1020 | 17.00 | 1063 | 44 | Hold | no | video note |
| 22 | 1064 | 17.73 | 1079 | 16 | Crossfade to start | no | dissolve |

## 4. Screens & UI

Screens in order: (A) chat with Emma, keyboard up, draft in input → (B) send-options menu with effect bar (blurred backdrop) → (C) expanded effect picker (emoji effects) → (D) picker scrolled to Message Effects (sticker effects) → (A') chat after sending, then two incoming messages.

**Chat history (top → bottom, start state):** partly visible incoming animated sticker (only its lower edge: white body, orange/red outline, small feet, with pink-lips and sparkle particles; cannot be identified); incoming "Hey!"; incoming invite text ending in 💃; outgoing reply ending in 🥰 (✓✓). After sending: "Today" pill, outgoing wish (🎂-like effect icon, ✓✓); incoming thanks (🦄 icon); incoming round video (❤️ icon).

**Effect bar emoji (B):** 👍 👎 ❤️ 🔥 🎉 💩 🥰 + ⌄.
**Full grid (C), rows 1–4:** 👍 👎 ❤️ 🔥 🎉 💩 🥰 👏 / 😁 🤔 🤯 😱 🤬 😢 🤩 🤮 / 🙏 👌 🕊 🤡 🥱 🍾 😍 🐳 / ❤️‍🔥 🌚 🌭 💯 🤣 ⚡ 🍌 🏆.
**Last emoji row above MESSAGE EFFECTS (D):** grey round emoji (partial, unidentified), 🫠, 🫦, 😮‍💨-like, 🤜-like, 🫶, 🍑, 🍆 (identity of items 1, 4 and 5 uncertain).
**Message Effects stickers (D), rows:** (1) red horned blob [👍 badge], two red horned blobs [❤️], yellow duck laughing [😂], yellow duck with party hat & horn [🎉], red heart character with crown [❤️]; (2) flame character riding a firework rocket [🎆], peach/tomato character [😍], **strawberry with blue gift** [🎂-like] (tapped), pink cat/blob [❤️], green crocodile on a beach [partial]; (3) partially visible (red item, "ON" text item, pink heart-shaped item, blue item, …).

### Strings
| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui chrome | status bar time | iOS |
| Back | ui chrome | nav bar back button (with ‹ chevron) | iOS |
| Emma | content | nav bar title (+ blue Premium star) | iOS, Android |
| online | ui chrome | nav subtitle | iOS (blue), Android (light blue on blue bar) |
| Hey! | content | incoming bubble 1 | both |
| I'm celebrating my birthday this Saturday at 7 PM and would love for you to join! Let me know if you can make it. 💃 | content | incoming bubble 2 (line breaks: "…birthday this / Saturday at 7 PM and would love / for you to join! Let me know if you / can make it. 💃") | both |
| Thanks for the invite! I'm excited to celebrate with you. See you Saturday! 🥰 | content | outgoing bubble (lines: "…I'm excited / to celebrate with you. See you / Saturday! 🥰") | both |
| 9:41 | content/ui | timestamps in every bubble (outgoing + ✓✓) | both |
| Happy Birthday! Wishing you a day filled with happiness and a year filled with joy. | content | draft in input, then preview bubble, then sent bubble (lines: "Happy Birthday! Wishing you a / day filled with happiness and a / year filled with joy.") | both |
| I / The / I'm | ui chrome (system keyboard) | QuickType suggestions | iOS |
| Q W E R T Y U I O P / A S D F G H J K L | ui chrome (system keyboard) | keys (uppercase) | iOS |
| Home / hey / Cat / ••• | ui chrome (system keyboard) | Gboard suggestions | Android |
| q w e r t y y u o p | ui chrome (system keyboard) | key row: **mock bug**, "y" duplicated and "i" missing | Android |
| Add an animated effect | ui chrome | effect bar title | both |
| Send Without Sound | ui chrome | send menu (1st on iOS, 2nd on Android) | both |
| Schedule Message | ui chrome | send menu (2nd on iOS, 1st on Android) | both |
| Search Effect | ui chrome | picker search placeholder | iOS |
| Search | ui chrome | picker search placeholder | Android |
| MESSAGE EFFECTS | ui chrome | picker section header | iOS |
| Message Effects | ui chrome | picker section header | Android |
| TOP / COOL / 100 | emoji glyph text | inside emoji (🔝, 🆒, 💯) | both |
| Today | ui chrome | date pill above the sent message | both |
| Message | ui chrome | empty input placeholder | both |
| Thank you so much! I appreciate your kind wishes and look forward to a joyful year ahead. | content | incoming bubble with 🦄 effect (lines: "…I appreciate your / kind wishes and look forward to a joyful / year ahead.") | both |
| 9:41 | content | time pill on the round video (with ❤️) | both |
| MINIS… (partial) | content (in avatar photo) | text printed on the avatar person's red shirt | both |

## 5. Assets

| type | description | animated? | where used | platform | origin |
|---|---|---|---|---|---|
| avatar | Emma's avatar photo: person in a white cap/helmet holding a white rectangular object over the lower face, red shirt with white "MINIS…" lettering, light sky background (odd fit for "Emma"; consider replacing) | no | iOS nav bar right; Android action bar left of the name | both | custom |
| icon | Premium star badge after the name (blue on iOS, white/grey on Android) | no | nav bar | both | Telegram bundled |
| sticker | partly visible incoming animated sticker at the top of the chat (white/orange body with red outline, with lips/sparkle/heart particles) — identity unknown | yes | above "Hey!" | both | Telegram/third-party sticker pack (unknown) |
| emoji | 💃 (dancer) inline, 🥰 inline | no (static Apple-style emoji) | bubbles 2 and 3 | both | system/Telegram emoji font |
| wallpaper | 4-colour gradient (green, yellow-green, teal, blue) + "math formulas" doodle pattern; gradient animates on send/receive | yes (gradient shift) | chat background | both | Telegram bundled pattern wallpaper |
| animated_emoji | effect-bar / grid emoji (👍 👎 ❤️ 🔥 🎉 💩 🥰 👏 😁 🤔 🤯 😱 🤬 😢 🤩 🤮 🙏 👌 🕊 🤡 🥱 🍾 😍 🐳 ❤️‍🔥 🌚 🌭 💯 🤣 ⚡ 🍌 🏆 …) shown as static icons; tapping plays the effect | static in grid | effect bar & picker | both | Telegram server (available effects list) |
| other (effect animation) | ❤️ effect: multicolored glossy hearts rising | yes | preview #151 | both | Telegram server effect (Lottie/TGS) |
| other (effect animation) | 🍾 effect: pop cloud + champagne bottles + foam bubbles + glasses | yes | preview #301 | both | Telegram server effect |
| sticker (premium effect) | strawberry with blue gift box sticker effect (🎂-like emoji badge): purple smoke, heart balloon, bunny plush, teddy bears, balloons, chocolates, envelopes, lips, hearts | yes | preview #451, replay on send #601 | both | Telegram server premium sticker effect |
| sticker (premium effect) | other MESSAGE EFFECTS thumbnails (horned blobs, ducks, crowned heart, firework rider, peach, pink cat, crocodile, …) | yes (thumbnails animate) | picker | both | Telegram server |
| other (effect animation) | 🦄 effect: rainbow cat, rainbow, pink clouds, fairy, butterflies, bubbles, sparkles | yes | incoming text #750 | both | Telegram server effect |
| other (effect animation) | ❤️ effect on a video note: yellow ring/rays, pink hearts, heart smoke, sparkles (looks different from the multicolour ❤️ preview at #151; may be the effect's alternate/"premium" layer; exact effect ID unknown) | yes | incoming video #900 | both | Telegram server effect |
| video | round video message: young woman, long brown hair (a plait is not clearly visible), black over-ear headphones around her neck, smiling and waving one hand, sunny outdoor background | yes (plays) | last incoming message | both | custom (stock-like) |
| icon | effect indicators beside timestamps: ❤️, 🍾, 🎂-like cake, 🦄 | no | bubbles | both | Telegram bundled (effect emoji) |
| icon | tap indicator: translucent light-blue ring → disc | yes | 6 taps | both | promo overlay (not in app) |
| icon | iOS input: paperclip, smiley (with draft), sticker icon + mic (empty), blue Send ↑; Android: sticker-face, paper-plane Send, paperclip, mic; menu icons: muted speaker, clock (iOS), calendar, crossed bell (Android) | no | input bar, menu | both | Telegram bundled |

## 6. Loop

- Seam: iOS 2.81, Android 3.72, so **not** a perfect loop.
- How the original loops: the scenario never returns to its start (three messages are added, the input is emptied, the wallpaper gradient has shifted). The editor added a ~16-frame dissolve (#1064–1079) from the final chat back to the opening frame. The last frame still carries a faint residue of the end state (most visible in the wallpaper pattern and the area around the attach icon).
- What must match: opening frame = chat with only the three old bubbles (+ partial sticker), the draft text in the input, keyboard up, Send visible, no "Today"/new messages, wallpaper gradient in its start phase, no effect particles, no tap indicator.
- Options for the remake:
  1. **Keep the crossfade** (as the original): a 16-frame dissolve whose last frame is exactly 100 % of frame 0. The start is static for frames 0–5, so a 1-frame duplicate is invisible and the seam becomes 0. The top sticker's particle animation should be frozen or phase-matched at frame 0 (or the sticker avoided) so the dissolve has no visible jump.
  2. **Natural reset** (seamless without a dissolve): after the hold, scripted state restore (delete the 3 new messages without animation, restore the draft and the wallpaper phase). This needs an in-app hard cut, so a dissolve is still the practical choice.
  - In both cases the wallpaper gradient phase must be reset (Telegram animates the gradient on every send/receive; 3 shifts happen here).

## 7. iOS vs Android

- **Scenario, order, timing and length are identical** (same 1080 frames, same beat frames). Android motion is slightly higher in static parts (animated-sticker particles, compression).
- Status bar: iOS shows 9:41 / signal / Wi‑Fi / battery. Android shows an empty blue status-bar area.
- Header: iOS has a centered title with "Back" on the left and the avatar on the right. Android has a blue action bar with ←, the avatar left of the name, "online" below it, and ⋮.
- Star badge colour: blue (iOS) vs white/grey (Android).
- Input: iOS has a rounded field with 📎 outside left, ☺ inside, and a blue ↑ circle. Android has a flat field with a sticker-face icon at left and a blue paper plane (no circle in the chat; a blue circle with a white plane in the menu).
- Keyboard: iOS keyboard (uppercase, suggestions "I / The / I'm"). Android Gboard (lowercase, suggestions "Home / hey / Cat / •••", with a **wrong key row** "q w e r t y y u o p").
- Send menu order: iOS = Send Without Sound, Schedule Message. Android = Schedule Message, Send Without Sound. The icons differ.
- Picker search placeholder: "Search Effect" (iOS) vs "Search" (Android). Category icons: iOS ♡ 🎉 👍 👎 😁…; Android ♡ 👍 👎 🎉 👋 ….
- Section header: "MESSAGE EFFECTS" (iOS, uppercase) vs "Message Effects" (Android).
- Empty-input icons after sending: iOS 📎, sticker icon, mic. Android sticker-face, 📎, mic.
- Chat content, emoji, effect selections, video, texts and line breaks are the same. Android's header is shorter (≈265 px vs ≈310 px native), so after the first scroll (#601–616) "Hey!" is still visible on Android (e.g. #744) but cut off on iOS; after the last scroll (#900+) both show the same content (🦄 message + video).

## 8. Old-design elements

- **iOS nav bar**: flat translucent bar with "‹ Back" text, centered title and avatar. Current Telegram iOS (iOS 26 / "glass" design) uses floating glass capsule buttons and a different title/avatar layout. Exact current look: verify in the telegram-ios-master build.
- **iOS input panel**: flat bar with 📎 outside the field and a ☺ inside. The current app uses a glass capsule input with different icon placement. The Send button style may differ.
- **iOS keyboard**: old (pre-iOS 26) keyboard look. The simulator keyboard in iOS 26 has a different background and key shapes.
- **Send-options menu & effect bar**: 2024-era context menu styling (frosted blur, rounded white cards, 7-emoji bar with a grey chevron). Current builds may restyle these (glass menu, different blur, item order). Unknown until recorded.
- **Effect picker**: search row and category icons; the "MESSAGE EFFECTS" header style. The available effects list and its order come from the server and have certainly changed since recording (which sticker effects exist now, and their order, is unknown).
- **Android**: old blue action bar with an empty status bar. The current tmessages build may use a different header (avatar size, title font, possible new design). The keyboard was a mock with a bug. The current skill standard is a real status bar (time + Wi‑Fi + battery).
- **Bubbles**: classic tailed bubbles, outgoing light green. Shapes, corner radii and tails may differ in the current builds. The timestamp/✓✓ style and the effect-indicator placement may differ.
- **Date pill "Today"** and the effect indicator icons: style may differ.
- **Tap indicator**: blue ring→disc overlay. Keep it, since the requirements include taps.
- **Fonts**: SF Pro (iOS) / Roboto (Android). The current apps are the same families, but sizes and weights may differ.
- **Emoji set**: Apple-style emoji on both platforms (Telegram's own on Android). The current set may have updated glyphs.

## 9. Demo-mode requirements

**Seed offline:**
- Own account with **Telegram Premium** active (effects require Premium; otherwise sticker effects are locked).
- Contact/user "Emma" with a Premium star, the avatar photo, and status "online".
- Chat history (dated **yesterday**, so a "Today" pill appears for new messages; shown time 9:41): incoming animated sticker (or remove it), "Hey!", invite text with 💃, outgoing reply with 🥰 marked read ✓✓.
- Draft text in the input at start, and the keyboard open with the draft.
- Wallpaper: math pattern + 4-colour gradient (gradient animation on send/receive must work, and its phase must be resettable).
- **Available message effects** list (server `messages.getAvailableEffects`) cached locally, with every effect animation and preview file used: ❤️, 🍾, the full emoji grid, the MESSAGE EFFECTS sticker effects (at least the visible 2½ rows) including the strawberry-gift effect, 🦄, and the ❤️ used on the video note.
- Two **scripted incoming messages**: a text with the 🦄 effect at ~12.5 s, and a round video with the ❤️ effect at ~15.0 s (local video file, playing, with effect auto-play on arrival).
- Status bar override: iOS 9:41 full bars and battery; Android standard demo status bar (time + Wi‑Fi + battery).

**Must work without network:** effect picker opening/expansion/scroll with thumbnails, effect preview playback, sending a message locally with an effect (and a fake success: ✓✓ read), the effect replay on the sent message, receiving fake incoming messages with effects, video-note playback.

**Scripted interactions (60 fps frames):**
| action | frame (s) |
|---|---|
| long-press Send (finger down) | #6 (0.10), held until the menu opens at #60 (1.00) |
| tap ❤️ in the effect bar | down ~#128, up ~#150 (2.50) |
| tap ⌄ expand chevron | ~#252–270 (4.2–4.5) |
| tap 🍾 | ~#288–300 (5.0) |
| fling-scroll the picker to MESSAGE EFFECTS | #391–431 (6.5–7.2) |
| tap the strawberry-gift sticker effect | ~#432–450 (7.5) |
| tap Send | ~#582–600 (10.0) |
| incoming 🦄 text | #750 (12.5) |
| incoming ❤️ video note | #900 (15.0) |
| hold | #1020–1063 |
| loop dissolve | #1064–1079 |

## 10. Localization

**UI strings (from the language pack / system):** "Back" (iOS), "online", "Add an animated effect", "Send Without Sound", "Schedule Message", "Search Effect" (iOS) / "Search" (Android), "MESSAGE EFFECTS" / "Message Effects", "Today", "Message" (placeholder). Also the time format "9:41" (24 h vs 12 h per locale; the status bar stays 9:41/10:30). The system keyboard layout and suggestions must match each language (e.g. ЙЦУКЕН for Russian, Arabic RTL layout).

**Content strings (need a translation per language):** "Emma" (name, may be localized), "Hey!", "I'm celebrating my birthday this Saturday at 7 PM and would love for you to join! Let me know if you can make it. 💃", "Thanks for the invite! I'm excited to celebrate with you. See you Saturday! 🥰", "Happy Birthday! Wishing you a day filled with happiness and a year filled with joy.", "Thank you so much! I appreciate your kind wishes and look forward to a joyful year ahead." The avatar shirt text "MINIS…" is in the photo; consider a neutral avatar.

**Length/timing notes:**
- The draft must fit the floating preview bubble (3 lines) and leave room for the effect bar above. Longer languages (de, ru, uk, pt, es, it) may need 4 lines, which shifts the bar and the tap targets (❤️, chevron, 🍾, sticker cell, Send). Tap coordinates must come from the live layout, not hard-coded pixels.
- The first three messages must keep the effect area visible: about 3–4 lines each. If they grow, less of the old chat is visible but the timing is unaffected.
- RTL languages (ar, fa, he) mirror the bubbles, the effect bar and the Send button position; the tap path must follow.
- "Send Without Sound" / "Schedule Message" and "Add an animated effect" can be much longer (e.g. de "Ohne Ton senden", ru "Отправить без звука"). They are only shown, so there is no timing impact, but check truncation.
- "Today" pill and "Message" placeholder are short in all languages.

## 11. Verification

Independent check against the frames, motion.csv, seam.txt and ffprobe of both originals.

**Checked**
- ffprobe (both): 1178 × 1752, 60/1 fps, 18.000 s, 1080 frames — matches §2.
- seam.txt: iOS 2.81, Android 3.72 — matches.
- Region/status bar/theme: iOS top region with 9:41 / signal / Wi‑Fi / battery, light theme; Android top region, empty steel‑blue status band, light theme — matches (f_00000, f_00744, f_01062).
- Motion onsets (value > 0.3 after ≥ 10 frames below 0.3; frame = pts_time × 60):
  - iOS: #23 (long‑press ring growing to its max ~#24, row 2), #60 (menu opens, row 3), #120 (encoding artefact), #143 (❤️ tap ring growing, row 5), #1065 (loop dissolve, row 22).
  - Android: #60, #120, #143, #1065 (same explanations; the long‑press ring on Android rises above 0.3 already at #7 without a 10‑frame quiet lead‑in, row 2).
  - All other beats (#151/152, #252, #271–275, #300–306, #391–397, #432, #451–456, #578/582, #601–603, #751, #901) fall inside continuously high motion (effects playing), so they are not formal onsets but each shows a clear local jump at the stated row start.
  - Unexplained onsets: none. Rows without motion: only row 4 (#101–126, static hold, motion 0.00–0.04 — intended).
- Strings compared verbatim on native frames #0, #120, #288, #450, #600, #744, #924, #1062 (both platforms): Back, Emma, online, Hey!, the invite text with 💃, the reply with 🥰, 9:41, the draft/sent wish, I / The / I'm, Home / hey / Cat / •••, q w e r t y y u o p (Android bug confirmed), Add an animated effect, Send Without Sound / Schedule Message (order per platform confirmed), Search Effect / Search, MESSAGE EFFECTS / Message Effects, Today, Message, the 🦄 thank‑you text — all match.
- Assets: avatar, star badge, partial top sticker, wallpaper, effect grid emoji, last emoji row, MESSAGE EFFECTS thumbnails and badges, effect animations, effect indicators, round video, tap indicator, input/menu icons — all present in §5; nothing additional found.
- iOS vs Android differences (§7) spot‑checked on #0, #24, #120, #288, #450, #744, #1062: header layout, star colour, input icons (Android start state: sticker‑face + paper plane, no paperclip; empty state: sticker‑face, Message, 📎, mic), keyboard, menu order and icons, search placeholder and category icons, section header case — all confirmed.

**Wrong → corrected**
1. Encoding‑artefact frames were given as ≡ 59 (mod 60); the spikes are on frames ≡ 0 (mod 60) (#120 … #1020). Fixed in §3.
2. Row 5 (tap ❤️): the ring does not only shrink — it grows from ~#128 to a maximum at ~#143–145 (the motion onset), then shrinks onto ❤️. Fixed.
3. Row 16: "mostly finished by ~#735; quiet 735–749" was wrong — the balloon, bunny and teddies are still on screen through #750 and the orange teddy until ~#762–765, overlapping the 🦄 start. Fixed in rows 16–17. Remake note: the sticker effect's tail overlaps the incoming message; keep the incoming at #750 regardless of the effect length.
4. Avatar shirt string was "MINIST…" in the string table; only "MINIS…" is legible. Fixed.
5. §7 "'Hey!' stays visible on Android after the scrolls" was imprecise — true only after the first scroll; at the end both platforms show identical content. Fixed.
6. Round‑video asset: "hair in a plait" is not clearly visible; softened.
