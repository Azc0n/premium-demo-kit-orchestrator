# business_links: storyboard (iOS + Android)

Sources: `premium_promo_videos/ios/business_links.mp4` and `premium_promo_videos/android/business_links.mp4`.
All frame numbers are SOURCE frame indices at 60 fps (frame N = N/60 s). Pixel coordinates are in the 1178 px wide source frame (1 pt ≈ 2.93 px when the screen is 402 pt wide).

## 1. Summary

The clip demonstrates **Telegram Business "Links to Chat"**. A business owner opens *Links to Chat* (Settings › Telegram Business), taps **Create a Link to Chat**, types a preset message ("Hello! Are there any seats available for the next flight to Mars, and could you provide the price details?") and taps Done (✓). An After Effects transition then switches to the **customer's point of view**. The preset-message field flies onto the business's website (*teleport.to.mars*, open in a mobile browser) and turns into an orange button. The button first types out the new link `t.me/m/HFyrJH87434`, then decodes into the label "Contact Tour Operator". The customer taps the button. The Telegram chat with **Teleport Travel 🚀** opens with the preset message **already in the input field**, above the business's Intro card (animated astronaut sticker). The customer taps Send, the intro disappears, the message becomes an outgoing bubble, and the business replies with prices. A back-swipe card transition returns to the *Links to Chat* list (the loop point). The viewer should notice three things: (1) a link carries a pre-written first message, (2) the link can be placed anywhere, such as a website button, and (3) tapping it opens a chat where the customer only has to press Send.

The scenario and timing are the same on both platforms (the same AE template). Only the native screen transitions and the native chrome differ.

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 1178 × 1752 |
| duration | 9.000 s |
| frame count | 540 (0–539) |
| fps | 60 |
| region | TOP of the phone screen (status bar → nav bar → content; the bottom of the screen is cut off at about 598 pt). Matches the code: `PhoneDemoComponent(position: .top, model: .island, decoration: .business)` in `PremiumLimitsListScreen.swift` |
| status bar | visible in the app screens: **"9:41"** at left, plus cellular (4 bars), Wi-Fi and a full battery without percentage at right. Black glyphs on the light screens (0–65, ~372–539). White glyphs on a black backdrop while the page sheet is presented (~66–216). **Absent** during the website segment (~222–371): the web page artwork runs to the top edge |
| theme | light (the website content is dark artwork) |
| seam (first vs last) | 9.12685 |
| loop clean | **no**. Frame 539 is still in the final card transition (scale ≈0.99, rounded corners, 4 px offset), so 539→0 jumps visibly |

### Android
| property | value |
|---|---|
| pixel size | 1178 × 1752 |
| duration | 9.000 s |
| frame count | 540 (0–539) |
| fps | 60 |
| region | TOP of the phone screen (action bar at the top, content below; the bottom is cut off). Same placement as iOS |
| status bar | **not visible**. The top ~90 px of the blue action bar (status-bar area) is empty blue with no time or icons. The chat header is the same. No status bar is shown in any segment |
| theme | light (old default blue theme: steel-blue action bar ≈ #517DA2, light grey background) |
| seam | 7.62516 |
| loop clean | **no**, for the same reason as iOS |

## 3. Timeline

`ring` = the AE tap indicator: a thin semi-transparent ring appears, grows to about 90 pt diameter as a thick soft ring, then contracts into a filled soft disc (the "press") and fades. It is light blue (≈#4FA3F7 at about 25% alpha) on light UI and turns warm yellow when composited over the orange button.

### iOS
| # | start | time (s) | end | dur (f) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 32 | 33 | *Links to Chat* list at rest. The header Lottie (chain) rotates and wobbles | no | header Lottie `MessageLinkEmoji` (silver 3D chain) |
| 2 | 33 | 0.55 | 60 | 28 | Tap on "Create a Link to Chat". During the tap the header Lottie morphs: the chain shrinks into a small speech bubble (≈36), which grows into a big 3D white speech bubble holding the chain (≈48) and settles (60) | yes: ring centred on the row, over the word "Link" (x≈590, y≈1000 px). Appears at 33, largest about 44–48, contracts to a disc 54–64 | ring, header Lottie |
| 3 | 61 | 1.02 | 91 | 31 | iOS page-sheet presentation. The *Link To Chat* sheet slides up from the bottom. The *Links to Chat* screen behind it scales down to a grey-dimmed card with rounded top corners. The area above it turns black and the status bar turns white | ring residue fades (to ≈66) | sheet (translate Y), parent card (scale + dim), status-bar colour |
| 4 | 92 | 1.53 | 122 | 31 | Static hold on the sheet. The input shows the placeholder "Add a preset message…" and the ✓ button is light (disabled). Single-frame blips (motion.csv) at 100, 103, 116 (≤0.07) and 120 (0.34) are probably the text cursor (not resolvable) | no | (cursor?) |
| 5 | 123 | 2.05 | 161 | 39 | Typing of the preset message, about 2.7 characters per frame (122 placeholder, 123 "He", 124 "Hell", 125 "Hello!", 129 "Hello! Are there a", 131 "…seats", 134 "…available", 136 "…available / fo", 140 "…for the next", 152 three lines, 158 "…price deta"). The ✓ button turns solid blue over 123–125. The input-height animation to 2 lines starts at 133 (motion jumps 0.06 → 1.33; this is the motion.csv onset of the row) and the second line appears at 136; 3 lines at ~152, pushing the wallpaper/info card up | no | input text, input height, preview area offset, ✓ button colour |
| 6 | 162 | 2.70 | 189 | 28 | Static hold, full message typed (blip at 179 is probably the cursor) | no | — |
| 7 | 190 | 3.17 | 211 | 22 | Tap on the ✓ (Done) button | yes: ring on the ✓ button at the right end of the input (x≈1105, y≈1660 px). Starts at 190, contracts to a disc 206–212 | ring |
| 8 | 212 | 3.53 | 239 | 28 | AE scene change to the customer's side. The sheet slides down and away (212–~232; its header "Close / Link To Chat / Edit" is last seen at the bottom at ~228), revealing the Safari web page *teleport.to.mars* behind it. The status bar disappears at ~218–222. The message text block detaches as a white rounded pill and moves down to the button slot of the web page. Its text is erased from the start ("ext flight to Mars, and could you provide the price details?" → "you provide the price details?" → "ice details?" at 234) | no | sheet, web page (slight zoom settle), white text pill (position, size, text) |
| 9 | 240 | 4.00 | 261 | 22 | The pill becomes the orange web button: orange fill grows from the centre inside the white pill (240–246). The link types in: "t.m" (240), "t.me/m/H" (246), "t.me/m/HFyrJH8743" (258) | no | button fill, button text |
| 10 | 262 | 4.37 | 306 | 45 | The link text scrambles and decodes into the label: "d.me/m/HFyrJH87434" (264), "Co ?HFyrJH87434" (270), "Contao 9434" (276), "Contact Tod" (282), "Contact Tour Op" (288), "Contact Tour Operat" (294), "Contact Tour Operatou" (300), "Contact Tour Operator" (≈306). A light shimmer sweeps across the button about 284–305 | no | button text (decode effect), shimmer gradient |
| 11 | 307 | 5.12 | 337 | 31 | Static hold on the website | no | — |
| 12 | 338 | 5.63 | 361 | 24 | Tap on "Contact Tour Operator" (on Android the ring over the orange button stays under 0.3 until the disc phase, so the motion.csv onset is 353) | yes: ring centred on the button (x≈590, y≈1270 px). Starts at 338 and contracts to a disc 356–361. Looks yellow over the orange | ring |
| 13 | 362 | 6.03 | 392 | 31 | AE card-carousel transition. The browser card shrinks (rounded corners) and slides left. The *Teleport Travel* chat card slides in from the right, scaled down, and expands to full screen (~392). At the same time the orange button pill flies down into the chat input and morphs back into the white input text "Hello! Are there any seats available…" (it collides visually with the text at ~372). The status bar (dark, "9:41") returns at ~372–378 | no | browser card, chat card (translate + scale), pill/input morph |
| 14 | 393 | 6.55 | 421 | 29 | Chat at rest. The business Intro card "Welcome to Teleport Travel / Pioneering interstellar journeys" plays its animated astronaut sticker (thumbs up, floating). The prefilled message sits in the input with the blue ↑ send button. The AE display-corner mask (black rounded top corners, radius ≈150 px on iOS) is visible here and stays until frame 539 (it is already present on the black-backdrop sheet and website segments 66–371; only 0–65 is square) | yes (rows 14–15 overlap) | astronaut sticker (TGS) |
| 15 | 398 | 6.63 | 423 | 26 | Tap on Send | yes: ring on the blue ↑ send button (x≈1105, y≈1660 px). Starts at ~398 and contracts to a disc ~416–423 | ring |
| 16 | 422 | 7.03 | 451 | 30 | Send. The input text flies into a green outgoing bubble at the bottom right ("9:41 ✓✓"). The intro card and sticker fade and shrink out (422–~440). The "Today" date pill fades in above the bubble. The input resets to the "Message" placeholder with 📎 and 🎤 | no | outgoing bubble (fly-in), intro card (fade/scale), date pill, input panel buttons |
| 17 | 452 | 7.53 | 461 | 10 | Static hold | no | — |
| 18 | 462 | 7.70 | 491 | 30 | The incoming reply bubble "Hello Space Explorer! 🚀 …" (4 lines, "9:41") slides up from below the input and pushes the outgoing bubble and "Today" up | no | incoming bubble, message list offset |
| 19 | 492 | 8.20 | 511 | 20 | Static hold on the finished conversation | no | — |
| 20 | 512 | 8.53 | 539 | 28 | AE back-swipe card transition (loop). The chat card shrinks (rounded corners) and slides right. The *Links to Chat* card comes in from the left (partly offscreen at 522–528) and scales up to full screen. At 539 it is still about 1% short of full size, so the cut to frame 0 is not perfect | no | chat card, Links card (translate + scale), corner radius |

### Android
The frame numbers are the same as iOS for every row, within one frame per motion.csv. Only the rows below differ in what is shown.

| # | start | time (s) | end | dur (f) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 32 | 33 | *Links to Chat* (Android) at rest. Header Lottie chain rotates | no | header Lottie |
| 2 | 33 | 0.55 | 61 | 29 | Tap on "Create a Link to Chat". The header morphs from the chain into the speech bubble with the chain | yes: ring on the row, over "Link" (x≈590, y≈920 px) | ring, Lottie |
| 3 | 62 | 1.03 | 91 | 30 | Android push: the *Link to Chat* screen slides in from the right edge. The old screen moves left slightly (parallax) and darkens | ring residue | new screen (translate X), old screen (parallax, dim) |
| 4 | 92 | 1.53 | 122 | 31 | Static hold. Placeholder "Add a preset message…", light ✓ (cursor blip at 120, tiny ones at 104 and 107; the 123 rise is the first typed character) | no | — |
| 5 | 123 | 2.05 | 161 | 39 | Typing, same text and cadence as iOS (input-height animation from 133, as iOS). The input grows to 3 lines | no | input text and height, ✓ colour |
| 6 | 162 | 2.70 | 188 | 27 | Static hold | no | — |
| 7 | 189 | 3.15 | 209 | 21 | Tap on ✓ (same as iOS: ring first visible at 189, motion from 190, disc ~204–209, ✓ dims at 211–212). Motion stays below 0.3 (max 0.17), so motion.csv shows no onset | yes: ring on ✓ (x≈1105, y≈1660 px) | ring |
| 8 | 210 | 3.50 | 239 | 30 | AE card-carousel. The *Link to Chat* screen shrinks to a rounded card and slides left out of view. The browser card slides in from the right (216: Telegram card at left, website at right). The white message pill detaches and its text collapses as on iOS | no | cards, pill |
| 9–12 | 240–361 | 4.00–6.02 | — | — | As iOS rows 9–12 (button morph, link typing, decode to "Contact Tour Operator", shimmer, hold, tap). The browser chrome is a dark Android browser: URL pill "teleport.to.mars" with a share icon, then a toolbar ← → ＋ [1] ⋯ | tap at 338–361 on the button | as iOS |
| 13 | 362 | 6.03 | 392 | 31 | As iOS row 13. The chat card slides in with the Android chat header (← avatar "Teleport Travel 🚀" / "online" ⋮) | no | as iOS |
| 14–15 | 393–421 | — | — | — | Chat with Intro and sticker. Input: 🙂 (sticker/emoji) icon, prefilled text, blue paper-plane send. Tap ring on send from ~398 | yes: ring on the paper-plane send (x≈1105, y≈1660 px) | sticker, ring |
| 16 | 422 | 7.03 | 450 | 29 | As iOS. The input resets to 🙂 "Message" 📎 🎤 | no | as iOS |
| 17 | 451 | 7.52 | 461 | 11 | Hold | no | — |
| 18 | 462 | 7.70 | 491 | 30 | Reply bubble slides in | no | as iOS |
| 19 | 492 | 8.20 | 511 | 20 | Hold | no | — |
| 20 | 512 | 8.53 | 539 | 28 | Back-swipe card transition to *Links to Chat* (Android), same geometry as iOS | no | cards |

Android corner mask: the AE rounded-corner mask (black corners, radius ≈60–90 px, smaller than iOS) is present from the carousel at ~210 through 539 (website, chat and the return). Frames 0–209 are square.

## 4. Screens & UI

Screens in order: (A) Links to Chat list (owner) → (B) Link to Chat preset editor (owner; iOS page sheet, Android pushed screen) → (C) website teleport.to.mars in a mobile browser (customer) → (D) chat with Teleport Travel, prefilled input and business Intro (customer) → (D') the same chat after sending, with the reply → (A).

| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui chrome | status bar, left | iOS |
| Back | ui chrome | nav bar, left, with chevron (screens A and D) | iOS |
| ← (arrow) | ui chrome (icon) | action bar, left (A, B, D) | Android |
| Links to Chat | ui | nav/action bar title (A) | both |
| Give your customers short links that start a chat with you – and suggest the first message from them to you. | ui | header text under the Lottie (A). iOS shows an en dash "–"; Android shows "—" | both |
| Create a Link to Chat | ui | blue action row with a link-plus icon (A) | both |
| You can also use a simple link for a chat with you — t.me/port or t.me/+441234567890. | ui template + content (username "port", phone "+441234567890") | iOS: footer directly under the Create row. Android: footer under the links list. The links are blue | both |
| LINKS TO CHAT | ui | section header (A) | iOS only |
| Safety | content | link 1 title (A) | both |
| no clicks | ui | link 1 counter | both |
| How does Teleport Travel ensure the… | content | link 1 preset-message preview (truncated). On Android the ellipsis renders oddly as ".:." | both |
| t.me/m/ZLsoBO93623 | content | link 2 title (no name, so the URL is shown). Letter O, not zero (checked at native size) | both |
| 293 clicks | ui template + content number | link 2 counter | iOS |
| 54 clicks | ui template + content number | link 2 counter | Android |
| What training do I need before… | content | link 2 preset preview (truncated) | both |
| Close | ui | sheet nav bar, left (B) | iOS |
| Link To Chat | ui | sheet title, with a capital "To" (B) | iOS |
| Link to Chat | ui | action bar title (B) | Android |
| Edit | ui | sheet nav bar, right (B) | iOS |
| Copy Link | ui | sheet secondary bar, left (B) | iOS |
| Share Link | ui | sheet secondary bar, right (B) | iOS |
| Link to Chat | ui | title of the info card over the wallpaper (B) | both |
| Add a message that will be entered in the message input field for anyone who starts a chat with you using the link: | ui | info card body (B) | both |
| t.me/m/HFyrJH87434 | content (generated slug) | info card, link chip (B). Later typed into the web button (C) | both |
| Add a preset message... | ui | input placeholder (B) | both |
| Hello! Are there any seats available for the next flight to Mars, and could you provide the price details? | content | typed into the input (B). It is then the floating pill (C), the prefilled chat input (D) and the outgoing bubble (D') | both |
| AA | ui chrome (Safari) | address bar, left (C) | iOS |
| teleport.to.mars | content (domain) | browser address bar, with a lock on iOS (C) | both |
| (reload icon), < > share, bookmarks, tabs | ui chrome (Safari) | Safari toolbar (C) | iOS |
| ← → ＋ 1 ⋯, share icon | ui chrome (browser) | Android browser toolbar and URL pill (C) | Android |
| TELEPORT / TRAVEL | content (in the hero image) | website hero logo (C) | both |
| 1 Apr | content | website card, left date | both |
| EARTH | content | website card, under the left date (green) | both |
| Travel time: 214 days | content | website card, centre (muted), above a gradient bar ending in a rocket | both |
| 10 Nov | content | website card, right date | both |
| MARS | content | website card, under the right date (orange) | both |
| Contact Tour Operator | content | website orange button (C) | both |
| Teleport Travel 🚀 | content | chat header title (D) | both |
| online | ui | chat header subtitle (D) | both |
| Welcome to Teleport Travel | content | business Intro title (D) | both |
| Pioneering interstellar journeys | content | business Intro description (D) | both |
| Today | ui | date pill (D') | both |
| 9:41 (with ✓✓) | ui / content time | outgoing bubble timestamp, green double check (D') | both |
| Message | ui | input placeholder after sending (D') | both |
| Hello Space Explorer! 🚀 / Mars seats for June 12, 2024 - / Economy: $1.2M, Business: $2.5M. / Join us for a cosmic journey! | content | incoming reply bubble, 4 lines (D') | both |
| 9:41 | ui / content time | incoming bubble timestamp | both |

UI elements in order:
- **(A)** iOS: grouped inset list on #EFEFF4-ish, white rounded cells, blue (#007AFF) action row, 40 pt blue circle link icons, separators. Android: blue action bar, white cells without insets, a grey header block with the Lottie and text, and a grey footer.
- **(B)** iOS: page sheet with Close/Edit, a second toolbar (Copy Link | Share Link), a chat-wallpaper preview with a centred translucent info card (link-plus-bubble icon), and a bottom input pill with a round ✓ button. Android: pushed screen with the same wallpaper and info card, a full-width input bar with ✓. No Copy/Share bar.
- **(C)** Full-bleed dark website. iOS Safari bottom bar (classic pre-iOS 26, dark). Android browser bottom bar (dark).
- **(D)** iOS chat: nav bar with Back, centred title/subtitle, avatar at right; input 📎 [text] ↑. Android chat: blue header ← avatar title/subtitle ⋮; input 🙂 [text] ➤ (then 📎 🎤 when empty).

## 5. Assets

| type | description | animated | where | platform | source |
|---|---|---|---|---|---|
| animated_emoji / icon | `MessageLinkEmoji` Lottie: a silver 3D chain that turns into a white 3D speech bubble holding the chain | yes | header of screen A (0–60 morph; the remake must restart it at the loop) | both | Telegram bundled (iOS `LottieComponent.AppBundleContent(name: "MessageLinkEmoji")`; Android has an equivalent raw resource) |
| icon | link-plus glyph ("Item List/AddLinkIcon" on iOS; outlined link with a "+" on Android) | no | Create row (A) | both | bundled |
| icon | link glyph in a blue filled circle | no | link list rows (A) | both | bundled |
| icon | info-card illustration: white link glyph in a rounded square plus a white speech bubble | no | info card (B) | both | bundled |
| icon | ✓ confirm button (light when disabled, blue when enabled) | no (colour fade) | input (B) | both | bundled |
| wallpaper | gradient pink → violet → blue (light) with a line-art **space doodle pattern** (planets, astronauts, UFO, rockets, aliens, satellites) | gradient static | screen B preview background | both | Telegram cloud pattern wallpaper (pattern file plus gradient colours needed offline). The exact colours are not determinable from the frames; sample them |
| wallpaper | 4-colour gradient: pink (top left), yellow (top right), cyan (bottom right), violet (bottom left), with the same space doodle pattern | no visible animation (Telegram's gradient may animate on send: not visible) | chat D | both | Telegram cloud pattern plus custom colours (needed offline) |
| photo | Teleport Travel website hero: Mars and a starfield, a silver spacecraft with X-shaped panels, the "TELEPORT TRAVEL" wordmark | no | website C | both | custom artwork (needs the source PNG, ideally without the baked-in wordmark so it can be localised) |
| other | website layout: dark rounded card with dates, a gradient progress line with a 🚀 at its end, and the orange (#E8831C-ish) button | button text morph + shimmer (AE) | C | both | custom HTML/mock (needs rebuilding as a local web page or overlay) |
| other | browser chrome: iOS Safari dark bottom bar; Android dark browser bottom bar | no | C | iOS / Android | 3rd-party UI. In the remake, decide between a real browser, a mock, or Telegram's in-app browser |
| avatar | Teleport Travel: round badge, dark navy/black ring, white rocket over a red planet, red/white design | no | chat header D (iOS right, Android left) | both | custom image |
| sticker | astronaut in a white suit with blue gloves and boots, thumbs up, floating, with a small pink planet and twinkling stars | yes (TGS/Lottie loop) | business Intro card, D | both | custom sticker (needs the .tgs). Might be from a public pack; unknown |
| emoji | 🚀 rocket (Apple-style glyph on both platforms) | no | chat title and reply text | both | system/Telegram emoji set. It is unknown whether the title rocket is part of the name or an emoji status; it looks like a plain emoji glyph |
| icon | tap indicator ring (light blue, about 90 pt) | yes | 4 taps | both | AE overlay (to be generated by the remake pipeline) |

## 6. Loop

- **Seam:** iOS 9.13, Android 7.63. **Not** a perfect loop (the threshold is ≤0.5).
- **What differs:** frame 539 shows the *Links to Chat* card at ~99% scale. It has rounded top corners, a black margin at the top corners and right edge, and is shifted about 4 px left/up. motion.csv is still 4.1 at the last frame. Frame 0 is the full-bleed screen with square corners. The header Lottie is at the chain pose in both frames, so it matches.
- **End state that must equal the start:** *Links to Chat* list with exactly the same two links ("Safety", no clicks; "t.me/m/ZLsoBO93623", N clicks), the header Lottie on its first frame (chain), no ring, the status bar identical, and the scroll position identical.
- **Content consistency:** the link created in the clip (HFyrJH87434) never appears in the list at the end. In a real-app remake, saving the link adds a third row. Options: (a) the demo-mode script deletes the new link (or never commits it) before returning; (b) the start state already contains a third row "t.me/m/HFyrJH87434 — Hello! Are there any seats…" so that the end, with the link saved, equals the start. Option (b) is more honest but changes the first frame.
- **Recommendation:** finish the return transition at frame ≤530 and hold the exact rest state until 539. Restart the header Lottie at frame 0 of the loop: either it is paused on its first frame during the last hold, or the return screen is the same instance with the animation reset. Then render 0–539 so that frame 539 → 0 is a static-to-static cut.

## 7. iOS vs Android

- Same scenario, same order, same 540 frames, same beat timings (within 1–2 frames).
- **Transition into the editor (61–91):** iOS uses a modal page sheet sliding up, with the parent scaled behind it and a black status-bar area. Android uses a standard push from the right with parallax.
- **Transition out of the editor (210–240):** iOS slides the sheet down and away to reveal the website behind. Android shrinks the screen to a card and slides it left in a carousel while the website card comes in from the right.
- **Editor UI:** iOS has "Close / Link To Chat / Edit" plus a "Copy Link | Share Link" bar. Android has only "← Link to Chat".
- **Title capitalisation:** iOS "Link To Chat" (sheet). Android "Link to Chat".
- **Link counters:** iOS "293 clicks", Android "54 clicks" on link 2.
- **List order:** on iOS the footer "You can also use…" sits under the Create row and the list has a "LINKS TO CHAT" header. On Android the footer is under the list and there is no header.
- **Dash:** iOS header text uses "–", Android "—".
- **Ellipsis:** Android shows "the.:." for link 1 (rendering glitch).
- **Status bar:** iOS has a real status bar (9:41) except during the website segment. Android has no status bar icons at all (empty blue area).
- **Browser chrome:** iOS Safari ("AA", lock + domain, reload; < > share bookmarks tabs). Android generic browser (domain + share; ← → ＋ [1] ⋯).
- **Chat header:** iOS centred title, avatar at right, "Back". Android avatar left of the title, ⋮ menu.
- **Input panel:** iOS 📎 … ↑ (send) / 🎤. Android 🙂 … ➤ (send) / 📎 🎤.
- **Tap positions** are equivalent. Android tap 1 is ~80 px higher because its Create row sits higher on screen.

## 8. Old-design elements

- **iOS nav bars:** opaque, with a text "< Back" button. The current telegram-ios-master has the iOS 26 Liquid Glass components (`GlassBarButtonComponent`, `GlassBackgroundComponent`), so the back button and chat header will probably be glass capsules or a chevron without text. **Verify in the build.**
- **iOS list:** classic inset-grouped cells with a small corner radius. The current design probably uses larger radii and different spacing (unknown).
- **iOS editor:** the "Link To Chat" page sheet with Close/Edit and a Copy Link/Share Link bar is the 2024 UI. The current string is `Business.Links.EditLinkTitle` = "Link to Chat" and the info text is now "…using **this** link:" (`Business.Links.PreviewText`). The presentation style and the Copy/Share bar may have changed. **Verify.**
- **iOS input panel:** flat bar with 📎 and a white pill. The current version is probably a glass input panel with a different send button. Unknown.
- **iOS chat header:** "Back" text, avatar in the nav bar. Current: glass. Unknown.
- **Bubbles:** classic green outgoing / white incoming bubbles with tails. The tail shapes are probably the same; the colours depend on the wallpaper. Unknown.
- **Android action bar:** flat old default blue (#517DA2-ish) with an empty status-bar area. The current tmessages-beta-private theme or colours may differ. **Verify.**
- **Android strings changed:** the placeholder is now `BusinessLinksEnter` = "Add Preset Message" (old: "Add a preset message..."). The intro is now `BusinessLinksIntro` = "…entered in the message field…" (old: "message input field").
- **Browsers:** iOS Safari's pre-iOS 26 bottom toolbar is old (iOS 26 Safari has a compact floating bar). The Android browser UI is unidentified. Telegram now has its own in-app browser on both platforms, so the remake could open the site there. Decision needed.
- **Status bar:** the iOS status bar uses the old Dynamic Island-era layout. The new spec requires a standard status bar.
- **Fonts:** SF Pro (iOS) and Roboto (Android), unchanged.
- **Device mask:** the AE corner rounding (393–511) and the card carousel are AE effects, not app UI.

## 9. Demo-mode requirements

Seed offline:
1. **Owner account** (business side, screens A and B): Premium plus Telegram Business enabled; username **port**; phone **+44 1234567890** (footer links); display name probably "Teleport Travel". Two existing business chat links: (1) title "Safety", message starting "How does Teleport Travel ensure the…" (full text unknown: needs authoring), 0 clicks; (2) no title, slug `ZLsoBO93623`, message starting "What training do I need before…" (full text unknown), 293 clicks on iOS / 54 on Android (choose one value for both). Creating a link must work offline: the mock server returns slug `HFyrJH87434` instantly. Saving the preset message must work offline.
2. **Preset editor wallpaper:** the owner's chat wallpaper, a pink-to-blue gradient with the space pattern.
3. **Customer side** (screens C and D): a second account/session, or a demo hack, showing the chat with the business **Teleport Travel 🚀** (avatar as described, status "online", Business Intro: title "Welcome to Teleport Travel", description "Pioneering interstellar journeys", the animated astronaut sticker), chat wallpaper with the 4-colour gradient and space pattern, an empty history, and opening via `t.me/m/HFyrJH87434` resolving offline to that chat with the input prefilled.
4. **Scripted reply:** after Send, deliver the incoming message "Hello Space Explorer! 🚀 / Mars seats for June 12, 2024 - / Economy: $1.2M, Business: $2.5M. / Join us for a cosmic journey!" ~0.65 s later (frame 462 vs send at ~422). Time 9:41 on all messages, outgoing marked read (✓✓), date pill "Today".
5. **Website:** a local HTML page "teleport.to.mars" (hero image, dates card, button), either in the system browser or Telegram's in-app browser, or composited in post. The button-morph and text-decode effects (typed link → "Contact Tour Operator", shimmer) are post-production, not app behaviour.
6. **Network-free:** link list, link creation, preset save, link resolution, intro display, sticker playback, message send, incoming message.

Scripted interactions (frames at 60 fps; the remake should keep these):
- Tap "Create a Link to Chat": press 33 → release ~58; the editor opens at 61.
- Typing the preset message: 123–161 (106 characters, ≈2.7 chars/frame; the input grows to 3 lines).
- Tap ✓: press 189/190 → release ~208 (both platforms); the scene changes at 212 iOS / 210 Android (post).
- Tap "Contact Tour Operator": press 338 → release ~358; the chat opens at 362.
- Tap Send: press ~398 → release ~420; the message flies into a bubble at 422.
- Reply arrives at 462. Back transition to the list 512–~530, then hold.

## 10. Localization

**UI strings (language pack):**
- iOS: `Business.Links` "Links to Chat"; `Business.Links.Text`; `Business.Links.CreateAction`; `Business.Links.LinksSectionHeader`; `Business.Links.SimpleLinkInfoUsernamePhone`; `Business.Links.ItemNoClicks`; `Business.Links.ItemClickCount_any` "%2 clicks"; `Business.Links.EditLinkTitle` "Link to Chat"; `Business.Links.PreviewTitle`; `Business.Links.PreviewText`; `Chat.Placeholder.BusinessLinkPreset` "Add a preset message..."; `Common.Close`; `Common.Edit`; Copy Link / Share Link (for example `GroupInfo.InviteLink.CopyLink` / `ShareLink`, if that bar still exists); `Presence.online`; `Weekday.Today` or the chat date header; `Conversation.InputTextPlaceholder` "Message"; "Back".
- Android: `BusinessLinks`, `BusinessLinksInfo`, `BusinessLinksAdd`, `BusinessLinksFooterTwoLinks`, `NoClicks`, `Clicks_other`, `BusinessLink`, `BusinessLinksIntro`, `BusinessLinksEnter`, `Online`, `TypeMessage`, the date header "Today".
- Browser chrome strings (Safari "AA") are system UI and follow the device locale.

**Content strings (per language):**
- link title "Safety";
- link 1 and 2 preset texts ("How does Teleport Travel ensure the…", "What training do I need before…");
- the preset message "Hello! Are there any seats available for the next flight to Mars, and could you provide the price details?";
- website: "Travel time: 214 days", "1 Apr", "10 Nov", "EARTH", "MARS", "Contact Tour Operator", the "TELEPORT TRAVEL" wordmark (baked into the image; decide whether to localise it);
- business name "Teleport Travel" (brand; can stay);
- intro "Welcome to Teleport Travel" / "Pioneering interstellar journeys";
- the reply "Hello Space Explorer! 🚀 …" (prices and the date "June 12, 2024" need a locale format; consider a future date).
- Keep these unlocalised: the domain "teleport.to.mars", the slugs and the phone number.

**Timing-sensitive lengths:**
- The preset message drives the typing duration (39 frames). Keep the duration fixed and scale chars/frame. It must stay at most 3 lines in the input (iOS and Android at 402 pt), otherwise the preview layout shifts differently.
- "Contact Tour Operator" must fit on one line of the web button; the decode effect length depends on it.
- The reply bubble should stay at about 4 lines so the final layout (and the 462–491 push) is the same.
- "Create a Link to Chat" and the iOS header text wrap (3 lines) affect tap-1 coordinates.
- The intro title/description must fit the intro card width.
- "Link to Chat" titles are short and pose no risk.

## 11. Verification

Independent pass over motion.csv, the contact sheets, native frames and ffprobe for both platforms.

**Checked and confirmed**
- ffprobe: both are h264 yuv420p, 1178×1752, 60/1 fps, 540 frames (9.000 s). Seam: iOS 9.12685, Android 7.62516. Neither loops cleanly. Frame 539 is still mid-transition (motion 4.09 iOS, 3.82 Android).
- Region is the top of the screen on both. iOS status bar "9:41" with cellular, Wi-Fi and battery. Android has no status bar (empty blue strip). Light theme on both.
- Motion onsets (above 0.3 after at least 10 frames below 0.3). iOS: 37, 120, 133, 213, 285, 341, 463, 513. Android: 37, 120, 211, 287, 353, 463, 513. Every onset falls inside a timeline row. 37 is the tap-1 ring and Lottie morph (row 2; the slow rise begins at ~28 from the Lottie). 120 is a cursor blip. 133 is the input growth inside typing (row 5). 213/211 is the scene change. 285/287 is the shimmer. 341/353 is the tap-3 ring. 463 is the reply. 513 is the back transition. The rises at 62/63 (editor presentation) follow a gap shorter than 10 frames, so they are not counted as onsets, but row 3 explains them.
- Rows with no motion above 0.3: row 7, the ✓ tap, on both platforms (max 0.17). The ring is visible in the frames. On Android, the tap-3 ring stays below 0.3 until 353. The send tap (row 15) sits inside a continuous sticker-motion segment (363–447).
- Strings compared verbatim on native frames 0, 96–180 (sheet), 228–360 (web), 396, 432, 498 and 539 on both platforms. All of these match the string table: list texts, "LINKS TO CHAT" (iOS only), "293 clicks" (iOS) / "54 clicks" (Android), "t.me/m/ZLsoBO93623", the Android "the.:." glitch, "Link To Chat" (iOS) / "Link to Chat" (Android), "Copy Link" / "Share Link", info card text, "t.me/m/HFyrJH87434", "Add a preset message...", the preset message, the website strings, the decode samples (264 "d.me/m/HFyrJH87434", 276 "Contao 9434", 288 "Contact Tour Op", 300 "Contact Tour Operatou"), the chat title, Intro, "Today", the reply and the timestamps.
- iOS vs Android differences confirmed on the frames: sheet vs push, the Copy/Share bar, title casing, click counts, footer position, dash style, browser chrome, chat-header layout, input icons (Android sticker-face icon, paper plane).
- Assets: no omitted asset found. Seen in the frames: Lottie chain → bubble, link icons, info-card illustration, the two pattern wallpapers, hero image, website card with rocket, browser chrome, rocket avatar, astronaut sticker (with small planet and stars), 🚀 emoji, tap ring.

**Wrong and corrected**
1. Typing samples (iOS row 5). The text said "126 Hello!", but frame 126 shows "Hello! Ar"; "Hello!" is at 125. The ✓ turns blue over 123–125, not 123–127. The input begins growing to 2 lines at 133, with the second line at 136, not ~140. The 133 onset is now explained in the row.
2. Cursor blips. iOS showed 102/119; the actual values are 100, 103, 116 and 120. Android showed "119 and 122"; the actual blip is 120, and 123 is the first typed character.
3. Android ✓ tap (row 7). The storyboard started it at 192 with the hold until 191. The ring is visible from 189 and motion rises from 190, the same as iOS. Corrected to 189–209, with the hold at 162–188. Section 9 is updated to match.
4. Corner mask. The storyboard said the rounded corners appear only at 393–511. On iOS the black rounded top corners are present from 66 to 539. On Android they are present from ~210 to 539, with a smaller radius. Only the opening frames are square, which is one more reason the 539 → 0 cut is visible.
5. The Android tap-3 motion onset at 353 is now noted in row 12.

The structured summary is consistent with the corrected file. Only the Android tap-2 start moves (190 → 189 is within one frame of the summary, which already said 190–209).
