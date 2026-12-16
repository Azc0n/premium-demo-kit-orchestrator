# business_bots — storyboard (iOS + Android)

Sources: `premium_promo_videos/ios/business_bots.mp4`, `premium_promo_videos/android/business_bots.mp4`.
Frame numbers below are SOURCE frame indices at 60 fps (0-based; frame N = N/60 s).
The two clips share one After Effects timeline: their motion.csv curves match to within ±1 frame for every beat. Only content and chrome differ.

## 1. Summary

The clip demonstrates **Telegram Business → Chatbots**, a Premium feature. The business owner opens the Chatbots settings screen. The bot link `t.me/flowersbot24` is pasted into the bot field, and a "Flower Bot" result row appears. The owner taps **ADD/Add**, and the clip cuts with a slide to a customer chat with "Daniel Copper". In that chat a "Flower Bot · bot manages this chat" panel sits under the header. The bot answers the customer by itself: it sends two outgoing 2-photo albums with captions, signed with the bot name. The customer replies twice. Then the owner takes over: they tap **STOP**, the button turns into **START**, and they send their own message, "Hold on, I’ll fix your flowers!". The clip then returns to the clean Chatbots screen, which is the loop start. The viewer should notice three things: a bot can be connected to a personal account in seconds, the bot replies to customers on the owner's behalf (outgoing bubbles signed by the bot), and the owner can pause the bot at any time from the chat panel and reply in person.

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 1178 × 1752 (3.0 px/pt → 392.7 × 584 pt, an iPhone 393-pt-wide screen) |
| duration | 7.516667 s |
| frame count | 451 (0…450) |
| fps | 60 |
| region | TOP of the screen (status bar → nav bar → content). Confirms the placement fact. Note: in the chat screen the input bar is ALSO visible at the bottom of the 584-pt frame, so the chat was laid out in a short viewport (or composited). It is not a plain crop of a full-height phone screen. The Chatbots screen *is* a plain top crop (the list is cut off under "EXCLUDED CHATS"). |
| status bar | visible, standard iOS: "9:41" left, cellular 4 bars + Wi-Fi + full battery right; no Dynamic Island / notch drawn |
| theme | light (Day). Chatbots screen is grouped grey (#EFEFF4-like) with white cells. Chat uses the green-yellow gradient + doodle-pattern wallpaper |
| seam (first vs last) | 1.98861 |
| loop clean | no (seam > 0.5). Visually it is the same screen (empty Chatbots form), but the end plate is NOT the frame-0 plate: the whole frame is ≈2 luma brighter (grouped background 240 at f0 → 242–244 at f444–450) plus a faint ghost of every edge (sub-pixel offset/re-render). Measured frame 444 vs frame 0: mean diff 2.03 (frame 450 vs 0: 1.99). Frames 444–450 are static (motion ≈0), so this is not an unfinished dissolve |

### Android
| property | value |
|---|---|
| pixel size | 1178 × 1752 (≈2.9 px/dp, based on the 80-dp status+action bar = 232 px; ≈ 400–406 dp wide × ≈600 dp) |
| duration | 7.516667 s |
| frame count | 451 (0…450) |
| fps | 60 |
| region | TOP of the screen. Confirms the placement fact. The input bar is visible at the bottom in the chat, as on iOS |
| status bar | NOT visible as content: the top ≈80 px is an empty band in the action-bar colour (#517DA2-like blue), with no clock and no icons |
| theme | light (classic blue Android theme). Chatbots screen is light grey with white cells. Chat uses the same green-yellow doodle wallpaper |
| seam | 0.799075 |
| loop clean | no (0.80 > 0.5) but near. Same end screen as the start. Background levels are identical (no brightness shift); the residual is only faint edge ghosts in the content area (header band almost 0). Frame 444 vs 0: 0.81 |

## 3. Timeline

Both platforms use the same frame numbers (±1). "Ring" = the custom tap indicator: a translucent light-blue (~#8EC2F8, ~60 % alpha) thick donut. It appears small at the touch point, expands (press), shrinks back toward the button, and fades out. A thinner, paler ring trails it on release. It is an After Effects overlay, not iOS/Android system touch feedback.

### iOS
| # | start frame | time (s) | end frame | duration (f) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 33 | 34 | Chatbots screen, empty form: "Bot Username" placeholder, "All 1-to-1 Chats Except..." checked. Almost static | no | robot animated sticker: idle animation from f2 (f1 = f0), head tilt peaks ~f16–22 (motion 0.1–0.67). Every 6th frame (f7, 13, 19, 25, 31, 61) is a duplicate: the robot layer plays at a 50-fps cadence in the 60-fps clip — the remake should render it natively at 60 fps |
| 2 | 34 | 0.57 | 45 | 12 | Paste/type-in of `t.me/flowersbot24`: the placeholder fades out and the characters appear left→right, each scaling up from tiny to full size, like a text-insertion animation | no | URL text glyphs, placeholder alpha, robot |
| 3 | 40 | 0.67 | 53 | 14 | (overlaps 2) The bot field cell grows downward and reveals the result row: Flower Bot avatar, "Flower Bot" / "bot", blue "ADD" pill. Everything below (footer, CHATS ACCESSIBLE… section) slides down ≈190 px (≈63 pt); ease-out | no | cell height, result row (slides out from under the URL row), footer + sections below, robot |
| 4 | 54 | 0.90 | 62 | 9 | Hold | no | robot (tilting head) |
| 5 | 63 | 1.05 | 94 | 32 | Tap on ADD: ring appears at f63, maximum size ≈f72–80, contracts until ≈f92. No state change visible on the button | yes — ring centred on the ADD pill | ring; robot returns to its neutral pose (~f84–90) |
| 6 | 95 | 1.58 | 117 | 23 | Transition to the chat "Daniel Copper": the new screen slides in from the right (starting ≈⅓ width in) with a fade-in over the dimmed Chatbots screen. The Chatbots screen shifts slightly left and darkens. Hand-made push (not the native curve); ease-out, settles f117 | the ADD ring is still visible fading with the old screen until ≈f100 | whole chat screen (x + alpha), old screen (x + dim), ring |
| 7 | 118 | 1.97 | 126 | 9 | Hold on chat: date pill "March 8" + incoming message 1 (two paragraphs) at the bottom | no | animated custom emoji in msg 1 |
| 8 | 127 | 2.12 | 148 | 22 | Outgoing (bot) album 1 appears: a 2-photo grid + caption "Here you go! Is there something else she might like?" grows from a tiny thumbnail at the bottom-right corner to full size, while the history scrolls up by its height | no | new bubble (scale from bottom-right anchor), message list scroll, custom emoji |
| 9 | 149 | 2.48 | 178 | 30 | Hold (small blip at f156 = custom emoji frame) | no | custom emoji |
| 10 | 179 | 2.98 | 197 | 19 | Incoming msg "She did mention that she likes fireworks once…" grows from the bottom-left corner; the list scrolls up | no | new bubble (scale, bottom-left anchor), list scroll |
| 11 | 198 | 3.30 | 219 | 22 | Hold (blip f216) | no | custom emoji |
| 12 | 220 | 3.67 | 240 | 21 | Outgoing (bot) album 2 (2 photos, "fireworks" bouquets) + caption "These bouquets will surely blow her mind! 🧨" grows from the bottom-right; list scrolls up (biggest scroll) | no | new bubble scale, list scroll |
| 13 | 241 | 4.02 | 260 | 20 | Hold | no | firecracker custom emoji (fuse sparkling) |
| 14 | 261 | 4.35 | 280 | 20 | Incoming msg "Oh wow. I-I think I need some help here…" grows from the bottom-left; list scrolls up | no | bubble scale, list scroll |
| 15 | 281 | 4.68 | 287 | 7 | Hold | no | firecracker emoji |
| 16 | 288 | 4.80 | 327 | 40 | Tap on STOP: ring appears f288, max ≈f296–305, contracts to ≈f320, fades out by ≈f327. At ≈f311–316 the label crossfades "STOP" → "START" and the pill widens slightly. The status line stays "bot manages this chat" | yes — ring centred on the STOP pill in the bot panel | ring, button label crossfade + pill width |
| 17 | 328 | 5.47 | 341 | 14 | Hold. The firecracker custom emoji in the album-2 caption bursts at f337 (spark star until ≈f366) and re-forms ≈f366–384 (overlapping rows 18–20), part of its own animation | no | custom emoji only (motion onset f337) |
| 18 | 342 | 5.70 | 351 | 10 | Text "Hold on, I’ll fix your flowers!" appears in the input field with the same left→right scale-in glyph animation; the placeholder "Message" fades; the sticker icon inside the field disappears; the mic morphs into the blue round ↑ send button (≈f342–344) | no | input text glyphs, placeholder, sticker icon, send button |
| 19 | 353 | 5.88 | 369 | 17 | Tap on Send: ring appears ≈f353, max ≈f360–366 | yes — ring centred on the send button (bottom-right) | ring |
| 20 | 370 | 6.17 | 389 | 20 | Message sent: the text leaves the input field and becomes an outgoing bubble "Hold on, I’ll fix your flowers! 11:45 ✓✓" rising from the input; the list scrolls up; the input returns to the "Message" placeholder; send → mic. The ring contracts and fades by ≈f390 | ring fading (send) | new bubble (y + scale), list scroll, input panel content, ring |
| 21 | 390 | 6.50 | 429 | 40 | Static hold on the final chat state (blip f396) | no | — |
| 22 | 430 | 7.17 | 443 | 14 | Transition back to the start: the chat slides a few pt right and crossfades into the Chatbots screen in its *initial* state (empty "Bot Username" field, no bot row). This is a fast hand-made "pop + dissolve", not a native back animation (the Chatbots screen is not the post-ADD state) | no | chat screen (x + alpha), Chatbots screen (alpha) |
| 23 | 444 | 7.40 | 450 | 7 | Static hold = start screen (matches f0) | no | — |

### Android
| # | start frame | time (s) | end frame | duration (f) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 33 | 34 | Chatbots screen, empty: "Bot Username or URL" hint, radio "All 1-to-1 Chats Except…" selected | no | robot animated sticker idle |
| 2 | 34 | 0.57 | 45 | 12 | `t.me/flowersbot24` appears with the left→right glyph scale-in; the hint fades | no | text glyphs, hint, robot |
| 3 | 40 | 0.67 | 53 | 14 | A result row expands under the field: Flower Bot avatar, "Flower Bot" / "bot", blue "Add" button; content below slides down | no | row height, content below, robot |
| 4 | 54 | 0.90 | 62 | 9 | Hold | no | robot |
| 5 | 63 | 1.05 | 94 | 32 | Tap on "Add": ring expands and contracts | yes — ring on the "Add" button | ring, robot |
| 6 | 95 | 1.58 | 117 | 23 | Slide+fade transition to the chat with "Daniel" (same AE move as iOS) | ADD ring fades with the old screen | chat screen, old screen, ring |
| 7 | 118 | 1.97 | 126 | 9 | Hold: "March 8" + incoming msg 1 | no | custom emoji |
| 8 | 127 | 2.12 | 148 | 22 | Bot album 1 + caption grows from the bottom-right; list scrolls | no | bubble scale, scroll |
| 9 | 149 | 2.48 | 178 | 30 | Hold (blip f156) | no | emoji |
| 10 | 179 | 2.98 | 197 | 19 | Incoming "She did mention that she likes fireworks once…" grows from the bottom-left | no | bubble, scroll |
| 11 | 198 | 3.30 | 219 | 22 | Hold (blip f216) | no | emoji |
| 12 | 220 | 3.67 | 240 | 21 | Bot album 2 + caption "Great idea! These bouquets will surely blow her mind! 🧨" grows from the bottom-right | no | bubble, scroll |
| 13 | 241 | 4.02 | 260 | 20 | Hold | no | emoji |
| 14 | 261 | 4.35 | 280 | 20 | Incoming "Oh wow. I-I think I need some help here…" | no | bubble, scroll |
| 15 | 281 | 4.68 | 287 | 7 | Hold | no | emoji |
| 16 | 288 | 4.80 | 327 | 40 | Tap on "Stop": ring; label crossfades "Stop" → "Start" ≈f311–318; status stays "bot manages this chat" | yes — ring on the Stop pill | ring, label |
| 17 | 328 | 5.47 | 341 | 14 | Hold; firecracker emoji bursts at f337, re-forms ≈f366–384 | no | emoji |
| 18 | 342 | 5.70 | 351 | 10 | Input text "Hold on, I’ll fix your flowers!" scales in; the paperclip hides; mic → blue paper-plane send icon | no | text, icons |
| 19 | 353 | 5.88 | 369 | 17 | Tap on Send: ring | yes — ring on the paper-plane send icon | ring |
| 20 | 370 | 6.17 | 389 | 20 | Outgoing bubble rises from the input; list scrolls; input → "Message"; send → mic | ring fading | bubble, scroll, input |
| 21 | 390 | 6.50 | 429 | 40 | Hold | no | — |
| 22 | 430 | 7.17 | 443 | 14 | Pop + crossfade back to the empty Chatbots screen | no | screens |
| 23 | 444 | 7.40 | 450 | 7 | Hold = start | no | — |

## 4. Screens & UI

Screen A, **Chatbots settings** (Business → Chatbots), frames 0–117 and 430–450. Top to bottom: status bar (iOS) / blank status band (Android); nav bar; animated robot sticker (centred); description text; bot field cell; footer; section header; 2 option rows; next section header (cut off).
After the paste, the field cell contains: the URL row, a divider, then the result row (circular avatar, title "Flower Bot", subtitle "bot", blue pill button on the right).

Screen B, **chat with the customer** (frames 95–443). Top to bottom: nav bar (iOS: Back, centred title+status, avatar on the right; Android: back arrow, avatar, name+status, phone and ⋮ icons); the **business-bot panel** (bot avatar, "Flower Bot", "bot manages this chat", blue pill STOP/START, settings "sliders" icon); messages on the wallpaper; input panel.
iOS input panel: paperclip, rounded field "Message" with a sticker/emoji icon inside on the right, mic.
Android input panel: sticker/emoji smile icon, "Message", paperclip, mic.

| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui chrome | status bar | iOS |
| Back | ui | nav bar back button (both screens) | iOS |
| Chatbots | ui | nav bar title, screen A | iOS, Android |
| Add a bot to your account to help you automatically process and respond to the messages you receive. | ui | description under the robot | iOS, Android |
| Learn More › | ui (link) | end of the description | iOS |
| Learn more › | ui (link) | end of the description | Android |
| Bot Username | ui (placeholder) | bot field | iOS |
| Bot Username or URL | ui (placeholder) | bot field | Android |
| t.me/flowersbot24 | content (typed/pasted) | bot field | iOS, Android |
| Flower Bot | content (bot name) | result row title; bot panel title | iOS, Android |
| bot | ui | result row subtitle | iOS, Android |
| ADD | ui | result row button | iOS |
| Add | ui | result row button | Android |
| Enter the username or URL of the Telegram bot that you want to automatically process your chats. | ui | footer under the field | iOS |
| Enter the link to the Telegram bot that you want to automatically process your chats. | ui | footer under the field | Android |
| CHATS ACCESSIBLE FOR THE BOT | ui | section header | iOS |
| Chats accessible for the bot | ui | section header (blue) | Android |
| All 1-to-1 Chats Except... | ui | option row (checked ✓) | iOS |
| All 1-to-1 Chats Except… | ui | option row (radio selected) | Android |
| Only Selected Chats | ui | option row | iOS, Android |
| EXCLUDED CHATS | ui | section header, cut at the bottom edge | iOS |
| Excluded chats | ui | section header (blue) | Android |
| Exclude Chats | ui | first row of Excluded chats (blue, with icon), half cut at the bottom edge | Android |
| Daniel Copper | content (contact name) | chat nav title | iOS |
| Daniel | content (contact first name; the last name is not shown) | chat action bar title | Android |
| online | ui | chat header status | iOS, Android |
| bot manages this chat | ui | bot panel status (does not change after STOP) | iOS, Android |
| STOP → START | ui | bot panel button | iOS |
| Stop → Start | ui | bot panel button | Android |
| March 8 | ui (date, generated) | date pill above msg 1 | iOS, Android |
| Hi, I need a flower bouquet for my girlfriend Ariel. [jellyfish-hearts emoji] ⏎⏎ I guess she likes water lilies, kelp and corals [coral emoji] | content | incoming msg 1 (one bubble, two paragraphs with a blank line). iOS puts the jellyfish emoji after "Ariel." | iOS |
| Hi, I need a flower bouquet for my girlfriend Ariel. ⏎⏎ I guess she likes water lilies, kelp and corals [coral emoji][jellyfish-hearts emoji] | content | incoming msg 1. Android puts BOTH emoji at the end | Android |
| 11:45 | content (time) | every message | iOS, Android |
| Here you go! Is there something else she might like? | content | caption of bot album 1 (outgoing) | iOS, Android |
| 11:45, FlowerGPT ✓✓ | content (bot signature) + ui | outgoing bot bubbles footer | iOS |
| 11:45, Flower Bot ✓✓ | content (bot signature) + ui | outgoing bot bubbles footer | Android |
| She did mention that she likes fireworks once… | content | incoming msg 2 | iOS, Android |
| These bouquets will surely blow her mind! [firecracker emoji] | content | caption of bot album 2 | iOS |
| Great idea! These bouquets will surely blow her mind! [firecracker emoji] | content | caption of bot album 2 | Android |
| Oh wow. I-I think I need some help here… | content | incoming msg 3 | iOS, Android |
| Hold on, I’ll fix your flowers! | content (typed by the owner) | input field, then outgoing bubble (11:45 ✓✓, no signature) | iOS, Android |
| Message | ui (placeholder) | input field | iOS, Android |

## 5. Assets

| asset | type | description | animated? | where used | platform | bundled vs custom |
|---|---|---|---|---|---|---|
| Robot header | animated sticker (Lottie/TGS) | teal square robot head, red ears, orange antenna bulb on a purple base, round blue eyes, red triangle nose, grille mouth; tilts its head and looks around once (~f20–90), then rests | yes | Chatbots screen header | both | Telegram bundled (the app's Chatbots-screen animation; on iOS a "BotEmoji"-type bundled animation, exact name TBD from code) |
| Flower Bot avatar | avatar (photo) | illustrated flower pot (yellow-orange pot with a heart, pink/purple flowers, green leaves) on a mint/turquoise circle | no | result row, bot panel | both | custom — supply PNG/JPG ≥ 640×640 |
| Daniel Copper avatar | avatar (photo) | photo of a bearded man with glasses and a black beanie, neon purple/cyan background | no | chat header (iOS right, Android left of the name) | both | custom — supply JPG ≥ 640×640 |
| Jellyfish-with-heart-eyes emoji | custom emoji (animated) | blue jellyfish/mushroom-shaped creature with pink heart eyes, gently bobbing | yes | msg 1 | both (position differs) | custom emoji from a Premium emoji pack — need the TGS/WebM file + document id |
| Coral emoji | custom emoji (animated) | pink-magenta coral branch with a small orange/teal fish | yes | msg 1, after "corals" | both | custom emoji pack — TGS/WebM |
| Firecracker / dynamite emoji | custom emoji (animated) | red firecracker stick with a sparkling fuse; explodes into sparks/stars and re-forms (cycle ≈ 3 s; explosion ≈ f338–366) | yes | caption of album 2 | both | custom emoji pack (or Telegram animated 🧨) — TGS/WebM |
| Album 1 photo A | photo | AI-style render: underwater bouquet of pink water lilies, yellow pom-poms, shells and bubbles in a cream fluted vase, dark navy background (portrait) | no | bot album 1, left | both (same order) | custom — supply JPG, portrait ~3:4.5 |
| Album 1 photo B | photo | bouquet with a starfish, yellow coral, purple lily, seahorse and pearls in a ribbed terracotta vase on a teal background with shells (portrait) | no | bot album 1, right | both | custom JPG |
| Album 2 photo "explosion" | photo | bouquet of red/orange/green pom-poms and gummy-worm-like stems exploding like fireworks, in a bundle of red dynamite sticks tied with a black band, dark blue smoky background, colourful powder at the base | no | bot album 2 — LEFT on iOS, RIGHT on Android | both | custom JPG |
| Album 2 photo "pom-pom" | photo | dense red/orange/teal pom-pom bouquet with colourful tendrils in a red dynamite-stick vase, dark teal-to-red gradient background | no | bot album 2 — RIGHT on iOS, LEFT on Android | both | custom JPG |
| Chat wallpaper | wallpaper | green→yellow-green diagonal gradient with Telegram's grey doodle pattern (cats, pizza, birds, hearts…) | no (static) | chat | both | Telegram bundled/cloud default pattern wallpaper; must be available offline |
| Bot settings icon | icon | two horizontal "slider" lines with circles | no | right of STOP/START | both | bundled |
| Send / mic / attach / sticker icons, check marks | icons | standard | no | input, bubbles | both | bundled |
| Tap ring | overlay | translucent light-blue donut | yes | taps | both | AE overlay (to be reproduced by the demo-mode tap indicator) |
| Android action-bar icons | icons | white back arrow, phone handset, ⋮ overflow (chat); back arrow (Chatbots) | no | Android action bar | Android | bundled |
| "Exclude Chats" row icon | icon | blue outlined circle/add-user icon, half cut at the bottom edge | no | Android Chatbots screen bottom | Android | bundled |
| Date pill | ui element | green translucent "March 8" service pill (wallpaper-tinted) | no | chat | both | rendered by the app |

## 6. Loop

- Seam: iOS 1.99, Android 0.80. Both are above the 0.5 threshold, so the clips are **not perfectly clean**, though the first and last frames show the same screen: the empty Chatbots form with the robot at rest.
- What differs: iOS — the end plate (f444–450, static) is ≈2 luma brighter over the whole frame than frame 0 (grey background 240 → 242–244) plus faint ghosting of every edge; iOS f444 vs f0 = 2.03, f450 vs f0 = 1.99. Android — no brightness shift, only faint edge ghosts in the content area (f444 vs f0 = 0.81). Frame 0 is the robot at rest; f1 = f0 and the robot animates from f2.
- How the original loops: the end is a hand-made "pop + dissolve" (f430–443) from the final chat state to the **initial** Chatbots form. The bot is not really removed; the edit simply jumps back to the pre-paste state. This hides the state change.
- Requirements for the remake:
  1. The end state must be pixel-identical to frame 0: Chatbots screen, empty field with placeholder, no result row, the default option selected, the robot sticker on its first frame, the same status bar.
  2. Scenario options for a true loop: (a) after "Hold on…" is sent, navigate Back (native pop) to the Chatbots screen. Then clear the field and remove the bot (the field returns to the empty placeholder state and the row collapses), and stop recording once the robot sticker is on frame 0. (b) Reproduce the original's 14-frame dissolve between the final chat frame and a captured clean frame 0. (c) Reset the robot animation so it starts on loop, i.e. the sticker plays only from f0 and is at frame 0 at the end.
  3. The chat state is not visible at the loop point, so it does not need resetting visually. It must be re-seeded for each take: chat contains only msg 1, bot active (STOP).
  4. Keep the overall 451 frames (7.517 s) so the beat timings match.

## 7. iOS vs Android

| aspect | iOS | Android |
|---|---|---|
| timing | identical beats (±1 frame) | identical |
| status bar | 9:41 / signal / Wi-Fi / battery | none (blank blue band) |
| field placeholder | "Bot Username" | "Bot Username or URL" |
| footer | "Enter the username or URL of the Telegram bot that you want to automatically process your chats." | "Enter the link to the Telegram bot that you want to automatically process your chats." |
| link | "Learn More ›" | "Learn more ›" |
| section headers | uppercase grey ("CHATS ACCESSIBLE FOR THE BOT", "EXCLUDED CHATS") | sentence case blue ("Chats accessible for the bot", "Excluded chats") + visible "Exclude Chats" row |
| selection control | checkmark | radio button |
| buttons | "ADD", "STOP", "START" (uppercase, full pill) | "Add" (rounded rect), "Stop"/"Start" (light-blue pill) |
| chat title | "Daniel Copper", centred, avatar on the right | "Daniel", avatar left of the name, + phone and ⋮ icons |
| msg 1 emoji placement | jellyfish after "Ariel.", coral after "corals" | both emoji at the end of the 2nd paragraph (coral, then jellyfish) |
| bot signature | "FlowerGPT" | "Flower Bot" |
| album 2 caption | "These bouquets will surely blow her mind! 🧨" | "Great idea! These bouquets will surely blow her mind! 🧨" |
| album 2 photo order | explosion left, pom-pom right | pom-pom left, explosion right |
| send button | blue circle with ↑ | blue paper-plane |
| input panel layout | attach · field(sticker icon) · mic | sticker · field · attach · mic |
| input panel while text is present | attach · field (sticker icon hidden) · ↑ send | sticker · field · paper-plane (attach hidden) |
| seam residual | ≈2-luma brightness shift of the whole end plate + edge ghosts (2.0) | edge ghosts only (0.8) |

## 8. Old-design elements

- iOS (pre-"glass" Telegram iOS design, around v10.x 2024):
  - opaque blurred nav bar with a text "‹ Back" button;
  - flat white input panel with a paperclip outside the field;
  - classic bubble tails;
  - uppercase "ADD/STOP/START" pills;
  - grouped-list inset style.
  - The current telegram-ios-master likely uses the newer glass/floating nav and input controls (round back button, floating input bar). Exact current look: UNKNOWN until the build is run.
  - The status line "bot manages this chat" does not change after STOP in the old clip. The current strings include "bot paused" (`Chat.BusinessBotPanel.StatusPaused`), so the current app will show **"bot paused"** after STOP. That is a real visual difference.
  - The current iOS Chatbots screen also has a "BOT PERMISSIONS" section (`ChatbotSetup.PermissionsSectionHeader`), possibly visible lower down; not in frame in the old clip.
- Android (classic 2024 design):
  - solid blue action bar;
  - blue section headers;
  - radio buttons;
  - "Add" rectangular button;
  - light-blue Stop pill.
  - The current tmessages strings show a **renamed screen and new texts**: title "Chat Automation" (`BusinessBots2`), info "Add a bot to answer messages on your behalf.", "Choose a bot to manage your chats automatically." (`BusinessBotLinkInfo2`), header "Chats the bot can access" (`BusinessBotChats2`), options "All private chats except…" / "Only selected chats", "Select the chats the bot won’t access.", a new "Bot permissions" section, and status "bot stopped" (`BizBotStatusStopped`) after Stop. The layout and visuals of the current screen are UNKNOWN until the build is run.
- Both: the bot-signature rendering in outgoing bubbles (name next to the time) may differ in the current apps (iOS has the tooltip "Only you can see that this message was sent by the bot."). The current wallpaper default and album layout (2-up grid with caption) are probably the same but UNVERIFIED.
- The tap ring, the screen transitions (slide+fade in, pop+dissolve out) and the message pop-in-from-corner animations were made in After Effects. The real apps will use native push and message-send animations, so timings must be re-fitted to the native curves.

## 9. Demo-mode requirements

- Account: Telegram Premium active (Business features unlocked); business-bot connection allowed without a server.
- Seed a bot user "Flower Bot" (username `flowersbot24`, is_bot, business-capable, custom avatar). Resolving `t.me/flowersbot24` must work offline and return this bot (result row with ADD).
- Seed a contact "Daniel Copper" (avatar photo, status online, private 1-to-1 chat, a "customer").
- Chat history at the chat open: one incoming message (msg 1, dated March 8, 11:45) with 2 animated custom emoji (entities pointing to offline custom-emoji documents).
- Business-bot connection state for that chat: bot connected and managing (panel shows "Flower Bot · bot manages this chat · STOP"). It must be offline-togglable: STOP → START (pause) with no network.
- Scripted incoming/outgoing events, timing (frames @60):
  - f127: outgoing bot album 1 (2 local photos + caption, signature "FlowerGPT"/"Flower Bot", sent via the business bot, read ✓✓).
  - f179: incoming msg 2.
  - f220: outgoing bot album 2 (2 photos + caption with the animated firecracker custom emoji).
  - f261: incoming msg 3.
- Scripted interactions:
  - f34: paste/type the link into the bot field (the result row resolves and expands by ~f53).
  - f63: tap ADD, which must open/push the customer chat (in the original, ADD leads straight to the chat; in the real app ADD only adds the bot to the settings, so the demo script must navigate to the chat at ≈f95).
  - f288: tap STOP (label → START ≈f311).
  - f342: text "Hold on, I’ll fix your flowers!" inserted into the input.
  - f353: tap Send, the message is sent locally at ≈f370 (outgoing, ✓✓ without a network).
  - f430: return to the clean Chatbots screen (back navigation + reset of the field/bot, or an edit dissolve).
- Tap-indicator overlay must be rendered by the demo build (the ring appears at touch-down, holds ~25 frames, and fades over ~10 frames after release).
- Wallpaper: the default green pattern wallpaper must be present offline.
- Custom emoji packs and stickers: the robot animation (bundled) plus 3 animated custom emoji must be pre-cached.
- Keyboard: never shown (the text appears without a keyboard). The input panel must stay at the bottom of the visible 603-pt-high frame (see the note on target size below).
- Target output: 780 × 1170 px, 402-pt-wide screen → 1.940 px/pt → visible height ≈ 603 pt. The original chat lays out with the input bar inside the visible top region, so the remake must render the chat in a ~603-pt-tall viewport (e.g. a cropped window height) or accept that the input bar sits below the visible area. Decide per platform. iOS status bar: standard 9:41 / full signal / Wi-Fi / full battery. Android: standard demo status bar (time + Wi-Fi + battery) instead of the old blank band, as required.

## 10. Localization

UI strings (from the language packs; current keys where they were found):
- iOS:
  - `ChatbotSetup.TitleItem` "Chatbots"
  - `ChatbotSetup.Text` "Add a bot to your account … [Learn More >]()"
  - `ChatbotSetup.BotSearchPlaceholder` "Bot Username"
  - `ChatbotSetup.BotSectionFooter` "Enter the username or URL…"
  - `ChatbotSetup.RecipientsSectionHeader` "CHATS ACCESSIBLE FOR THE BOT"
  - `BusinessMessageSetup.RecipientsOptionAllExcept` "All 1-to-1 Chats Except..."
  - `BusinessMessageSetup.RecipientsOptionOnly` "Only Selected Chats"
  - "EXCLUDED CHATS" (`ChatbotSetup.Recipients.ExcludedListTitle`/section header, upper-cased)
  - `ChatbotSetup.BotAddAction` "ADD"
  - "bot" (user subtitle)
  - `Chat.BusinessBotPanel.StatusManages` "bot manages this chat"
  - `Chat.BusinessBotPanel.StatusPaused` "bot paused"
  - `Chat.BusinessBotPanel.ActionStop` "STOP"
  - `Chat.BusinessBotPanel.ActionStart` "START"
  - "online", "Back", "Message"
  - the date "March 8" (locale date format) and the time "11:45" (locale time format: 12/24 h).
- Android:
  - "Chatbots"/"Chat Automation" (`BusinessBots2`)
  - info text, `LearnMoreArrow`
  - `BusinessBotLink` "Bot Username or URL"
  - footer (`BusinessBotLinkInfo2` in the current build)
  - `BusinessBotChats2`
  - `BusinessChatsAllPrivateExcept2`, `BusinessChatsOnlySelected2`
  - `BusinessChatsExcluded`, `FilterNeverShow` "Exclude Chats"
  - "Add"
  - `BizBotStatusManages`, `BizBotStatusStopped`, `BizBotStop`, `BizBotStart`
  - "online", "Message", date and time.

Content strings (need a translation per language, supplied by us):
- bot name "Flower Bot", bot signature "FlowerGPT" (iOS) — decide whether to localize it or keep it as a brand name
- the link `t.me/flowersbot24` (keep as is)
- contact name "Daniel Copper" / "Daniel"
- girlfriend's name "Ariel"
- msg 1 (two paragraphs)
- caption 1 "Here you go! Is there something else she might like?"
- msg 2 "She did mention that she likes fireworks once…"
- caption 2 ("These bouquets…" iOS / "Great idea! These bouquets…" Android — unify)
- msg 3 "Oh wow. I-I think I need some help here…"
- owner reply "Hold on, I’ll fix your flowers!"

Length/timing notes:
- Longer translations (DE, RU, UK, PT, ES, IT, FR…) will wrap msg 1, the captions and msg 3 onto extra lines. Each extra line increases the scroll per beat, and the final chat may push album 1 off screen. The beats themselves are time-based, so timing stays the same, but check that the album-2 caption and the "Hold on" bubble stay visible at f390–429.
- The STOP/START pill width changes per language (e.g. RU "СТОП/ЗАПУСТИТЬ"). Make sure the label crossfade still fits next to the sliders icon.
- The pasted link animation length (f34–45) depends on the character count, which is the same in every language.
- The input text "Hold on…" scale-in takes 10 frames; longer translations may need a slightly faster per-glyph rate or a single-line limit (the field must not grow into 2 lines).
- RTL languages (AR, FA, HE) mirror the layout: the bubble anchors and the tap ring positions change sides.

## 11. Verification

Independent check against the frames, motion.csv, ffprobe and a re-measured seam (2026-11-03).

What was checked:
- ffprobe, both: 1178×1752, 60/1 fps, 451 frames, 7.516667 s — correct. seam.txt: iOS 1.98861, Android 0.799075 — correct.
- Motion onsets (value > 0.3 after ≥10 quiet frames). iOS: f16, 128, 180, 217, 262, 337, 371, 431. Android: f16, 36, 128, 180, 217, 262, 337, 368, 431. All are explained by a timeline row within ±6 frames: f16 robot head tilt (row 1), f36 paste (row 2, Android only — on iOS the robot keeps the curve above 0.3 so no separate onset), f128 album 1, f180 msg 2, f217 custom-emoji blip (rows 11, "f216"), f262 msg 3, f337 firecracker burst (row 17), f368 Android Send-ring growth (rows 19/20), f371 message sent, f431 return transition. Unexplained onsets: none. Rows without measurable motion: none (rows 18/19 are low, 0.1–0.3, but present). Beats on both platforms coincide frame-for-frame, confirming the shared AE timeline.
- Strings: native frames f0, f60, f120, f420 (both) plus contact sheets at f96–f444 every 12 frames. Every string in the table matched verbatim: Chatbots texts, "Learn More ›"/"Learn more ›", placeholders, footers, section headers, t.me/flowersbot24, Flower Bot / bot / ADD / Add, Daniel Copper / Daniel, online, bot manages this chat, STOP→START / Stop→Start, March 8, all four chat messages and both captions (Android "Great idea! These bouquets will surely blow her mind!"), "11:45, FlowerGPT" (iOS) / "11:45, Flower Bot" (Android), owner reply without signature. Emoji placement in msg 1 (iOS split, Android both at the end) confirmed.
- Region top, iOS status bar 9:41 / signal / Wi-Fi / battery, Android blank blue band without status icons, light theme — confirmed. Album-2 photo order swap between platforms — confirmed. Header layouts, button styles, radio vs checkmark, input panel layouts — confirmed.

What was wrong and corrected:
1. Loop residual (sections 2 and 6): the claimed "frame 444 vs frame 0 = 1.22" is wrong; re-measured 2.03 (f450 vs f0 1.99). The cause on iOS is a ≈2-luma brightness shift of the whole end plate (background 240 → 242–244) plus edge ghosts, not just compression; f444–450 are static. Android: no brightness shift, edge ghosts only (0.81). Also "robot animating from f1" → from f2 (f1 = f0).
2. Firecracker timing (row 17, both): it bursts at f337 and re-forms ≈f366–384 (not "re-forms ≈f360–366").
3. Input panel while typing (row 18, section 7): iOS hides the in-field sticker icon; Android hides the paperclip. Added.
4. Robot cadence (row 1): every 6th frame in f1–61 is a duplicate (50-fps cadence in the 60-fps clip). Added as a remake note.
5. Assets (section 5): added the Android action-bar icons (back, phone, ⋮), the "Exclude Chats" row icon and the "March 8" date pill.

Not changed: timeline frame numbers (all within ±2 of the motion data), the string table, the other asset rows and the old-design / demo-mode / localization sections.

