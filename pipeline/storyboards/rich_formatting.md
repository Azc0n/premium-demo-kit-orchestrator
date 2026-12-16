# rich_formatting — storyboard (iOS + Android)

Sources: `premium_promo_videos/ios/rich_formatting.mp4`, `premium_promo_videos/android/rich_formatting.mp4`.
Frame numbers below are SOURCE frame indices at 60 fps. Tap-ring onsets come from the 6-frame f_ samples, so they are accurate to about ±3 frames. Motion onsets come from motion.csv (frame-exact). In motion.csv, line N holds the difference between frame N and frame N−1.

## 1. Summary

The clip shows **rich formatting for channel posts** (the new Rich Text / "article" editor). The viewer is in the channel "Traveling Devs" and sees the end of an already published long post ("Final Thoughts" with a table above it). A plain-text draft ("Exploring the United Arab Emirates" plus a paragraph) appears in the composer. A burst of animated stationery (markers, pens, letters) draws attention to the composer's expand button, and the user taps it. The full-screen rich editor opens. The title line is selected, the user taps the block-type button (+ on iOS, Aa on Android) and picks **Heading**. The line morphs into a serif heading with a 🇦🇪 flag, and the paragraph becomes italic. The user taps the attach button and a photo of Dubai flies in. The user taps the table button and a table flies in while more sections stream in (headings, paragraphs, bulleted lists with bold words, a quote block, more tables, a second photo, dividers). The editor auto-scrolls to the end of the document, the user taps Send, and the editor collapses into the published post in the channel. That post is exactly the post visible at the start, so the clip loops. Viewers should notice that posts can now hold headings, italic and bold text, images, tables, lists and quotes, and that all of it is made in a native editor.

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 720 × 1070 |
| duration | 14.000 s |
| frame count | 840 (0–839) |
| fps | 60 |
| region | TOP of the screen (status bar → nav bar → content). **The composer sits at the bottom edge of the crop**, so the app was laid out in a viewport only about 597 pt tall (720 px / 402 pt ≈ 1.79 px/pt → 1070 px ≈ 597 pt). There is no keyboard and no home indicator. |
| status bar | visible: "9:41", cellular bars (4), Wi-Fi, full battery; black glyphs over the chat; white glyphs on black while the editor sheet is open |
| theme | light (chat wallpaper is a blue→teal→green→yellow-green gradient with a math-doodle pattern) |
| seam (first vs last) | 1.40822 |
| loop clean | no (close: same layout, ~1 px sub-pixel offset/compression — see §6) |

### Android
| property | value |
|---|---|
| pixel size | 720 × 1070 |
| duration | 14.000 s |
| frame count | 840 (0–839) |
| fps | 60 |
| region | TOP of the screen (the nav bar is at the very top), with the composer at the bottom edge of the crop, the same as iOS |
| status bar | **NOT visible**. The glass header sits at y≈60–140 px. Above it is only blurred chat content ("Best Times to Visit the UAE"). The editor screen has no status bar either. |
| theme | light (same wallpaper) |
| seam | 1.36449 |
| loop clean | no (close, same reason as iOS) |

Placement fact confirmed: the clip shows the top of the phone screen. The iOS clip has a standard status bar. **The Android clip has none, which breaks the user's requirement.** The remake must add the standard Android status bar (10:30, Wi-Fi and battery only, per the telegram-promo-android skill convention, or 9:41 to match iOS; this is the user's choice).

Target for the remake: output 780 × 1170 with a 402 pt screen width, so 1.940 px/pt and a visible height of 1170/1.94 ≈ 603 pt. The composer must sit at the bottom of that 603 pt viewport, as in the original.

## 3. Timeline

Both platforms share almost identical timing (same keyframes within ±1–4 frames).

### iOS
| # | start | time (s) | end | dur (f) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 29 | 30 | Static hold. The channel "Traveling Devs" shows the bottom of the published post: the "Best Times" table rows, divider, "Final Thoughts", the paragraph, reactions 👍19.5K 👎5.8K, "42.3K 9:41". The composer reads "Broadcast". | no | nothing |
| 2 | 30 | 0.50 | 34 | 5 | Pre-roll: the composer pill starts to change (motion 0.1–0.4). | no | composer |
| 3 | 35 | 0.58 | 53 | 19 | The draft is inserted into the composer without a tap (programmatic). The composer grows from 1 line to 8 lines (title, blank line, 6-line paragraph) with a blur/fade-in reveal of the text. The chat list scrolls up by the composer's growth: 277 px (≈154 pt at 1.79 px/pt), measured 0→54; most of it by f42 (−185 px), the last 1 px by ~f66. Mic becomes the blue Send button. The bell and sticker icons are replaced by a smiley. An "Ai" glass button appears above the paperclip, and an expand icon appears at the top-right of the field. Motion peak 24.9. | no | composer height/text, chat scroll, right button morph, Ai button |
| 4 | 51 | 0.85 | 120 | 70 | An animated "stationery burst" plays out of the expand button and loops around it: a blue blob/splash, a rainbow-gradient ring around the expand icon, a green paint cup, red/orange, blue and green markers, highlighter, pen squiggles, small 3D letters (red "A", green "T", yellow "G", cyan "C"), a yellow "!", a purple ring, cyan/blue droplets, flying around the top-right of the composer and over the bubble's time label. Motion is 0.4–1.6 (small region). | — | particle/sticker overlay |
| 5 | ~100 | 1.67 | ~120 | ~20 | Tap ring flies in and contracts onto the expand button at the top-right of the composer. | YES: pale-blue ring on the expand ([ ]) button | ring |
| 6 | 121 | 2.02 | 140 | 20 | The editor opens. The composer expands into a full-height sheet: the chat card scales back behind a black backdrop (a green strip of it stays visible under the status bar), and a white sheet with a rounded top fills the screen. Header: X (glass circle) on the left, undo/redo pill on the right with redo greyed. The draft text reflows to full width, followed by the "Write something..." placeholder. The bottom toolbar holds Ai, a pill [+, list, table, link, paperclip, smiley] and the blue Send button. The last particles fade at the right edge (~132). Motion peak 20.4. | no | sheet transform, backdrop, text reflow, particles |
| 7 | 141 | 2.35 | 157 | 17 | Hold (noise 0.1–0.4). | no | — |
| 8 | 156 | 2.60 | 180 | 25 | The first line "Exploring the United Arab Emirates" is selected programmatically. iOS selection handles appear and the end handle sweeps word by word ("Exploring" at 156, "…Un" at 168, the full line at 180) with a light-blue selection fill. | no (no ring on the text) | selection highlight, handles |
| 9 | ~162 | 2.70 | ~186 | ~24 | A tap ring enters from the lower left (large) and contracts onto the + button. | YES: ring on the "+" toolbar button | ring |
| 10 | 181 | 3.02 | 205 | 25 | The block-type menu pops out of the + button (blurred scale-up at 192, sharp by 204). It is a floating rounded card with 6 rows: Heading, Text, Quote, Pullquote, Code, Formula. **The bottom toolbar (Ai, pill, Send) disappears while the menu is open** (the toolbar morphs into the menu; absent 192–246). | no | menu, toolbar hides |
| 11 | 206 | 3.43 | 217 | 12 | Hold with the menu open. | no | — |
| 12 | 218 | 3.63 | 230 | 13 | A tap ring moves onto the "Heading" row. | YES: ring on "Heading" | ring |
| 13 | 231 | 3.85 | 240 | 10 | Press: the Heading row gets a grey highlight (visible at 240). | YES (pressed) | row highlight |
| 14 | 241 | 4.02 | 266 | 26 | The menu dismisses (shrinks into the +). The selected line morphs (old glyphs blur out, new ones blur in) into a large serif heading on 2 lines, "Exploring the United Arab / Emirates 🇦🇪" (the flag is ADDED). The paragraph re-renders in italic. The placeholder disappears and the selection is cleared. The toolbar re-appears blurred at ~252 and is sharp by 264. Motion peak 7.9. | no | menu, toolbar return, heading morph, paragraph style |
| 15 | 267 | 4.45 | 277 | 11 | Hold. | no | — |
| 16 | 278 | 4.63 | 300 | 23 | A tap ring flies in (motion onset 280) and contracts onto the paperclip in the toolbar pill; from 294 the paperclip shows a pressed glass-bubble highlight (motion onset 294, visible at 300). | YES: ring on paperclip (attach) | ring, press highlight |
| 17 | 301 | 5.02 | 336 | 36 | Photo 1 (Dubai skyline) emerges from the paperclip as a small circle (306), stretches into a rounded rectangle with liquid-glass edge distortion (318–324), and settles as a full-width image block under the paragraph (336, still inset with rounded corners; edge-to-edge by 348). The document starts scrolling at 301 (~4 px/f, measured 300→306 = 24 px) and never stops until Send at 721. Motion 5–12. | no | image morph, document scroll |
| 18 | 336 | 5.60 | 360 | 25 | Scrolling continues and the image gets its block controls ("…" top-left, "+" top-right). A tap ring flies to the table button (348 near +, 360 on the table icon). | YES: ring on the table toolbar button | scroll, ring |
| 19 | 360 | 6.00 | 402 | 43 | Content streams in below the image, with text revealing via blur/wave: heading "Dubai: The City of the Future", the paragraph, the smaller heading "Must-See Attractions". At the same time a lens-shaped glass blob carrying distorted table cells ("World-topp…", "Shopping, …") rises out of the table button (366–384), grows into a rounded table, and lands as the 2-column table (396–402). The document keeps scrolling. Motion 12–20. | no | streaming text, table morph, scroll |
| 20 | 402 | 6.70 | 430 | 29 | The heading "Things to Do" fades in (408), then the 4 bullets fade in (414–426). Scrolling continues. | no | text fade, scroll |
| 21 | 430 | 7.17 | 720 | 291 | Continuous auto-scroll through the rest of the already-present document: divider, photo 2 (Louvre Abu Dhabi, with "…"/"+" controls), "Abu Dhabi: Culture and Grandeur", paragraph, "Things to Do", 4 bullets, the quote block, "Highlights", the table, divider, "Best Times to Visit the UAE", the 3-column table (3rd column clipped/horizontally scrollable), divider, "Final Thoughts", the paragraph. Scroll speed peaks ~7 px/f (600→606 = 44 px) and slows to ~3.5 px/f (714→720 = 20 px); the motion metric eases from ~19 to ~8. The scroll does NOT stop before Send: "Final Thoughts" + paragraph are on screen from ~696, but the document is still moving at 720. | no | document scroll |
| 22 | ~696 | 11.60 | ~720 | ~24 | A tap ring flies in and contracts onto the blue Send button while the editor is still scrolling. | YES: ring on Send | ring, scroll |
| 23 | 721 | 12.02 | 744 | 24 | Send. The editor sheet collapses and fades into the chat (a glass/blur crossfade, 726–738). The chat header, wallpaper and the post bubble (now with reactions and views) reappear. The composer resets to "Broadcast" with bell, sticker and mic. | no | sheet → bubble, backdrop, header, composer |
| 24 | 744 | 12.40 | 822 | 79 | Slow ease-out settle: the chat content drifts up into its final position, measured 23 px (≈13 pt) at 744 → 14 at 756 → 8 at 768 → 3 at 786 → 1 at 804 → 0 by ~816 (motion decays 3.2 → 0.1, below 0.3 from ~805). The wallpaper gradient does not change (sampled colours constant). | no | chat list offset |
| 25 | 823 | 13.72 | 839 | 17 | Static hold, same as frame 0. | no | nothing |

### Android
| # | start | time (s) | end | dur (f) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 29 | 30 | Static hold, same post as iOS. The header is one glass pill [avatar, "Traveling Devs", "420K subscribers"], with a back-arrow circle on the left and a ⋮ circle on the right. The composer is a pill [smiley, "Broadcast", paperclip] plus a blue mic circle. | no | nothing |
| 2 | 30 | 0.50 | 33 | 4 | Pre-roll (0.1–0.2). | no | composer |
| 3 | 34 | 0.57 | 53 | 20 | The draft is inserted programmatically. The single line "Exploring the United Arab Emirates" appears first in the 1-line field (33–36) and the mic morphs to Send. The field then grows to 8 lines (title, blank, 6-line paragraph) (39–48); the chat scrolls up 277 px, the same as iOS. An "Ai" sparkle icon appears at the top-left inside the field and an expand icon (↗↙ diagonal arrows) at the top-right. The smiley moves to the bottom-left and the paperclip is hidden. The chat scrolls up. Motion peak 29.6. | no | composer, chat scroll, button morph |
| 4 | 51 | 0.85 | 120 | 70 | Same stationery burst around the expand icon as iOS. | — | overlay |
| 5 | ~100 | 1.67 | ~120 | ~20 | Tap ring on the expand icon. | YES: ring on expand (↗↙) | ring |
| 6 | 121 | 2.02 | 140 | 20 | The editor opens. The field expands to a full-screen white page with no status bar and no backdrop card. Header: ← back (glass circle) on the left, undo/redo pill on the right with redo greyed. Toolbar: Ai, a pill [Aa, list, table, link, paperclip, smiley], blue Send. Motion peak 12.0. | no | page expand, reflow |
| 7 | 141 | 2.35 | 156 | 16 | Hold. | no | — |
| 8 | 156 | 2.60 | 180 | 25 | Selection of the first line with Material teardrop handles (blue); "Exploring" already selected at 156 (motion onset 159, as iOS). The end handle sweeps across "Exploring … Emirates". | no | selection |
| 9 | ~162 | 2.70 | ~186 | ~24 | Tap ring contracts onto the "Aa" button. | YES: ring on "Aa" | ring |
| 10 | 181 | 3.02 | 199 | 19 | The block menu grows upward from Aa (at 186 only "Quote / Pullquote / Code" are visible, the full card by ~198). It has 5 rows: Heading, Text, Quote, Pullquote, Code (no Formula). The "Heading" label is bold from the moment the menu opens (current/default style). Unlike iOS, the toolbar stays visible under the menu. | no | menu |
| 11 | 200 | 3.33 | 217 | 18 | Hold. | no | — |
| 12 | 218 | 3.63 | 230 | 13 | Ring onto "Heading". | YES: ring on "Heading" | ring |
| 13 | 231 | 3.85 | 240 | 10 | Heading row pressed (grey highlight; the label was already bold). | YES | highlight |
| 14 | 241 | 4.02 | 266 | 26 | Menu dismiss + heading morph, identical to iOS ("Exploring the United Arab / Emirates 🇦🇪", italic paragraph). Motion peak 6.4 (269–271 tail). | no | morph |
| 15 | 267 | 4.45 | 277 | 11 | Hold. | no | — |
| 16 | 278 | 4.63 | 300 | 23 | Ring onto the paperclip (onset 280); paperclip pressed glass highlight from 294 (onset 294). | YES: ring on paperclip | ring, press highlight |
| 17 | 301 | 5.02 | 336 | 36 | Photo 1 emerges from the paperclip as a circle and morphs into the full-width image, with scroll. | no | image, scroll |
| 18 | 336 | 5.60 | 360 | 25 | Scroll; ring to the table button. | YES: ring on table | ring, scroll |
| 19 | 360 | 6.00 | 402 | 43 | Streaming "Dubai: The City of the Future" + paragraph + "Must-See Attractions"; the table flies out of the table button through a lens morph. | no | as iOS |
| 20 | 402 | 6.70 | 430 | 29 | "Things to Do" + bullets fade in. | no | as iOS |
| 21 | 430 | 7.17 | 720 | 291 | Auto-scroll through the rest of the document (same content); still scrolling ~3.5 px/f when Send is tapped. | no | scroll |
| 22 | ~696 | 11.60 | ~720 | ~24 | Ring onto Send. | YES: ring on Send | ring |
| 23 | 721 | 12.02 | 744 | 24 | The editor collapses into the post in the channel (glass crossfade). | no | as iOS |
| 24 | 744 | 12.40 | 822 | 79 | Ease-out settle of the chat list (23 px at 744 → 0 by ~816, same curve as iOS). | no | list offset |
| 25 | 823 | 13.72 | 839 | 17 | Static hold = frame 0. | no | nothing |

Tap-indicator style (both platforms): a translucent light-blue thick ring (≈170 px outer / 90 px inner diameter at 720 px width ≈ 95/50 pt, about 20–25 % opacity, Telegram-blue tint). It travels from the previous position and contracts as it lands on the target. There is no solid dot. It disappears as the target reacts.

## 4. Screens & UI

Screens in order: (A) channel chat "Traveling Devs" at the end of the published post → (A′) the same chat with the draft expanded in the composer → (B) the full-screen rich editor (iOS: sheet; Android: full page) → (B1) block-type menu → (B2) editor with heading → (B3) editor with photo, table and streamed content, auto-scrolling → (A) channel chat after sending.

| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui (status bar) | status bar clock | iOS |
| Traveling Devs | content (channel name) | nav bar title | both |
| 420,670 subscribers | ui (plural format) + content (count) | nav bar subtitle | iOS |
| 420K subscribers | ui + content | nav bar subtitle | Android |
| Season / Weather / Recommen… | content | table header (partly under the header/status bar at the start) | both |
| November–March / Pleasant and mild / Best time t… | content | table row 1 (3rd col clipped; full text NOT visible) | both |
| April–May / Warm / Good for sig… | content | table row 2 (clipped) | both |
| June–September / Very hot / Indoor attra… | content | table row 3 (clipped) | both |
| October / Cooling down / Less crowde… | content | table row 4 (clipped) | both |
| Best Times to Visit the UAE | content | heading (blurred under status bar at start; in editor) | both |
| Final Thoughts | content | heading | both |
| Whether you're seeking **luxury in Dubai** or **culture in Abu Dhabi**, the United Arab Emirates offers an unforgettable travel experience. The country's remarkable combination of tradition and innovation makes it one of the most fascinating destinations in the Middle East. | content (bold spans as marked) | last paragraph | both |
| 19.5K | content (count) | 👍 reaction chip | both |
| 5.8K | content (count) | 👎 reaction chip | both |
| 42.3K | content (views) | bubble footer, with eye icon | both |
| 9:41 | content (message time) | bubble footer | both |
| Broadcast | ui | composer placeholder | both |
| Exploring the United Arab Emirates | content | draft line 1 / editor first line → heading | both |
| From futuristic skylines to ancient desert settlements, the United Arab Emirates offers travelers an incredible blend of modern luxury, rich culture and breathtaking landscapes. | content | draft paragraph (becomes italic) | both |
| Ai (with sparkle) | ui (icon-label) | AI button (composer and editor toolbar) | both |
| Write something... | ui | editor placeholder for the next block (the current builds' strings say "Type something..."; see §8) | both |
| Heading | ui | block menu | both |
| Text | ui | block menu | both |
| Quote | ui | block menu | both |
| Pullquote | ui | block menu | both |
| Code | ui | block menu | both |
| Formula | ui | block menu | iOS only |
| Aa | ui (icon-label) | toolbar block-type button | Android |
| Exploring the United Arab Emirates 🇦🇪 | content | heading after transformation | both |
| Dubai: The City of the Future | content | heading | both |
| Dubai is the UAE's most famous destination, known for its towering skyscrapers, luxurious shopping and world-class entertainment venues. | content | paragraph | both |
| Must-See Attractions | content | sub-heading (smaller serif) | both |
| Where to go / What to do | content | table 1 header | both |
| Burj Khalifa / World-topping views | content | table 1 row | both |
| Dubai Mall / Shopping, dining, aquarium | content | table 1 row | both |
| Dubai Marina / Waterfront dining and nightlife | content | table 1 row | both |
| Things to Do | content | sub-heading (twice) | both |
| Visit the **Burj Khalifa**, the tallest building in the world. | content | bullet | both |
| Explore the **Dubai Mall**, one of the largest shopping centers on Earth. | content | bullet | both |
| Experience a desert safari complete with dune bashing and camel rides. | content | bullet | both |
| Relax on the sands of **Marina Beach** or **Sunset Beach**. | content | bullet | both |
| Abu Dhabi: Culture and Grandeur | content | heading | both |
| As the capital of the UAE, Abu Dhabi combines impressive architecture with cultural experiences. | content | paragraph | both |
| Tour the stunning **Sheikh Zayed Grand Mosque**. | content | bullet | both |
| Visit the **Louvre Abu Dhabi**. | content | bullet | both |
| Enjoy thrilling rides at **Ferrari World**. | content | bullet | both |
| Walk along the scenic **Corniche waterfront**. | content | bullet | both |
| The Sheikh Zayed Grand Mosque is one of the most beautiful religious buildings in the world and welcomes visitors of all faiths. | content | quote block (blue left bar, light-blue fill) | both |
| Highlights | content | sub-heading | both |
| Where to go / What to do | content | table 2 header | both |
| Sheikh Zayed Grand Mosque / Architecture | content | table 2 row | both |
| Louvre Abu Dhabi / Art and culture | content | table 2 row | both |
| Ferrari World / Theme park thrills | content | table 2 row | both |
| … / + | ui (icons) | image block controls (top-left / top-right of each photo) | both |

UI chrome without text: iOS back chevron (glass circle), avatar circle top-right; Android ← (glass circle), ⋮ (glass circle), avatar inside the title pill. iOS composer: paperclip glass circle, pill with bell (silent broadcast) and sticker icon, mic glass circle. Android composer: pill [smiley, "Broadcast", paperclip] + blue mic circle. Draft state: Ai button (iOS above paperclip; Android inside field, top-left), expand icon (iOS [ ] corners; Android ↗↙), smiley, blue Send. Editor: iOS ✕ / Android ←, undo / redo (redo disabled), toolbar Ai | +/Aa, bulleted list, table, link, paperclip, smiley | Send. Block menu icons: H (serif), T, quote icon (iOS "|≡ with quote marks"; Android "66" quote marks), pullquote (lines + quote marks), </>, Σ (iOS Formula). Dividers: short centred grey rules between sections.

## 5. Assets

| type | description | animated | where | platform | origin |
|---|---|---|---|---|---|
| avatar | Channel "Traveling Devs": a brown vintage suitcase emoji (Apple 🧳 style, with travel stickers) on a light→mid green radial gradient circle; an emoji-style profile photo. Android shows the same Apple-style image, so it is a photo, not a system emoji. | no | nav bar | both | custom content (can be built with Telegram's emoji-avatar builder: 🧳 + green background) |
| wallpaper | Pattern wallpaper: math doodles (log x, sin x, a², 6−9, equations) over a 4-colour gradient (blue top-left, teal, green right, yellow-green bottom). | no (gradient may animate on send in-app; not visible here) | chat background | both | Telegram pattern wallpaper (server-delivered pattern; exact slug/colours unknown, must be seeded offline) |
| photo | Photo 1: Dubai skyline at dusk, Burj Khalifa centred, pink/lilac sky, aerial view with highway interchange and towers (≈ 4:3 landscape, shown full width) | no | editor (inserted via attach) | both | custom content |
| photo | Photo 2: Louvre Abu Dhabi, latticed silver dome over white cubic buildings and turquoise water, clear blue sky (≈ 4:3 landscape) | no | editor (lower in document) | both | custom content |
| emoji | 🇦🇪 UAE flag (Apple emoji glyph on both platforms) | no | end of the heading | both | system/Apple emoji font (Telegram Android bundles Apple-style emoji) |
| reaction | 👍 thumbs-up, 👎 thumbs-down (static reaction chips with counts) | no (static in the clip) | post bubble | both | Telegram's own reaction assets |
| sticker/overlay | "Stationery burst": blue blob/splash, rainbow-gradient ring around the expand icon, green paint cup, red/orange, blue and green markers, highlighter, pen squiggles, small 3D letters (red "A", green "T", yellow "G", cyan "C"), yellow "!", purple ring, cyan droplets bursting from and orbiting the expand button | YES (~frames 51–135) | over the composer's expand icon and the bubble corner | both | UNKNOWN: either an in-app attention animation for the new editor or a post-production overlay; identical on both platforms, which suggests an overlay or a shared Lottie |
| icon | All toolbar, nav and menu icons (Ai sparkle, +, Aa, list, table, link, paperclip, smiley, send, undo, redo, ✕, ←, ⋮, bell, sticker, mic, H/T/quote/pullquote/code/Σ, eye) | no | UI | both | Telegram bundled |
| effect | Liquid-glass morphs: photo from the paperclip, table lens from the table button, text blur-stream reveal, heading glyph morph | YES | editor | both | in-app animations (whether they exist in current builds is UNKNOWN) or post-production |
| overlay | Tap ring (light-blue translucent donut) | YES | tap targets | both | demo/post-production overlay |
| font | Serif heading face (Georgia/Charter-like transitional serif) for headings; SF Pro (iOS) / Roboto (Android) body | — | editor and bubble | both | app-bundled / system |

## 6. Loop

- Seam: iOS 1.408, Android 1.364 (>0.5, so not perfect). The layout and content of the first and last frames are identical and the best integer vertical shift between them is 0 px (row-profile residual 0.41). The difference is spread almost evenly over the whole frame (YAVG 0.8–1.9 in every band, including the static status-bar band), so it is mainly compression (frame 0 is the keyframe) plus at most a sub-pixel residue of the settle (744–~816). No element is missing or added.
- Start state = end state: the channel at the end of the published rich post, scrolled so the bottom of the post sits above an empty composer ("Broadcast"), with the same reactions and views.
- How the scenario returns to start: the start already contains the result. The post being composed IS the post at the top of the history, and sending "replaces" it. To loop perfectly in the remake:
  1. Seed the published post (with the same reactions 19.5K/5.8K, views 42.3K, time 9:41) as the last message. Start scrolled to its bottom.
  2. After Send, do NOT really append a second message. Either intercept send and animate the editor back into the existing bubble, or delete the old copy and insert the sent one with identical id, counters and layout, so the list returns to the same offset.
  3. End the settle exactly at the start offset (snap the final frames to the frame-0 offset), and make sure the wallpaper gradient does not rotate on send (Telegram rotates gradient wallpapers on outgoing messages; disable this).
  4. Composer: reset to an empty "Broadcast" state with no draft saved. Draft insertion at frame ~35 must be scripted.
  5. Hold the identical frame for ≥ 17 frames at the end and ≥ 30 frames at the start, as in the original.

## 7. iOS vs Android

| aspect | iOS | Android |
|---|---|---|
| status bar | visible (9:41, signal, Wi-Fi, battery) | absent (the remake must add one) |
| header | separate glass back chevron + glass title pill (name, "420,670 subscribers") + avatar circle at right | glass ← circle + one pill [avatar, name, "420K subscribers"] + glass ⋮ circle |
| subscriber count format | full "420,670" | abbreviated "420K" |
| composer (idle) | paperclip circle, pill [Broadcast, bell, sticker], mic circle | pill [smiley, Broadcast, paperclip], blue mic circle |
| draft insertion | blurred block reveal, field grows straight to multi-line | first line appears in the 1-line field (33–36), then the field grows (39–48) |
| draft-state controls | Ai circle above paperclip (outside the field), paperclip stays, expand [ ] top-right, smiley + Send | Ai icon inside the field top-left, expand ↗↙ top-right, smiley bottom-left, Send; no paperclip |
| editor presentation | modal sheet with rounded top over a black backdrop, chat card peeking as a green strip; status bar on black | full-screen white page, no backdrop, no status bar |
| editor close button | ✕ | ← |
| block-type button | "+" | "Aa" |
| selection handles | iOS lollipop handles | Material teardrops |
| block menu | 6 rows incl. Formula; pops from +; the toolbar hides while it is open (192–~250) | 5 rows (no Formula), "Heading" label bold; grows upward from Aa; the toolbar stays visible |
| quote icon in menu | bar + lines with quote marks | "66" quote marks |
| timing | draft motion starts at 35 | starts at 34; editor-open peak lower (12 vs 20); menu motion ends 199 vs 205 |
| everything else | same content, wording, order, durations (±1–4 frames) | same |

## 8. Old-design elements

The clips already use the 2025–26 "liquid glass" chrome (floating glass back/title/avatar buttons, floating composer pill, glass editor toolbar). Remaining risks against the current builds:
- Placeholder text: the clips show "Write something...". The current strings are iOS `RichText.PlaceholderBody` = "Type something..." and Android `ArticleHintText` = "Type something...". The remake will show "Type something..." (expected change).
- Android block menu: the clip has no Formula row. Android has Formula strings (`AccDescrIVFormula`). Whether the current menu shows Formula is UNKNOWN; verify in the build.
- Android status bar missing in the original (an editing choice); the new version must include it.
- Composer draft state (Ai button placement, expand icon, paperclip hidden on Android) and the "stationery burst": whether current builds have them is UNKNOWN.
- Insertion animations (photo flying out of the paperclip, table lens morph, streaming text reveal, heading glyph morph, editor→bubble collapse): UNKNOWN whether native; they may need scripting or post-production.
- Real attach flow: in the clip, tapping the paperclip inserts the photo directly with no attach menu or gallery; the real app opens a picker, so the demo must short-circuit it.
- The table's third column is clipped to the right (horizontal scroll); the current table rendering may differ (column widths, header shading).
- Header details (iOS subscriber count "420,670" vs abbreviated; avatar position) and reaction chip styling: verify against the current build.
- Bubble tail and corners, the serif heading font, and the quote-block style (blue bar + light-blue fill) may differ slightly in the current IV/rich renderer: UNKNOWN.

## 9. Demo-mode requirements

Seed offline:
- Account: Telegram Premium active (rich formatting in posts requires Premium; `RichText.PremiumToastText`), so no Premium toast or paywall appears. The account must be the channel admin/owner (composer shows "Broadcast").
- Channel "Traveling Devs": emoji-avatar photo (🧳 on green), 420,670 subscribers, the math-pattern gradient wallpaper.
- The last message: the full rich post (heading with 🇦🇪, italic lead, photo 1, Dubai section, table 1, bullets, divider, photo 2, Abu Dhabi section, bullets, quote, Highlights table, divider, Best Times 3-column table, divider, Final Thoughts with bold spans), reactions 👍 19,5xx / 👎 5,8xx (displayed 19.5K / 5.8K), views 42.3K, date 9:41. Earlier messages: none needed (only this post is visible).
- Local media: photo 1 and photo 2 available offline (photo 1 is used for the insertion; both are embedded in the post).
- Server-config gates: the rich editor / article composer enabled; table, list and heading blocks enabled; any app-config flags for the "Ai" button (its presence is visible but it is never used). Send must not hit the network (local fake send).
- Disable: wallpaper gradient rotation on send, typing/online updates, "Saved draft" toasts (Android `RichEditorDraftSaved`), keyboard appearance in the editor (the keyboard never shows in the clip, even with the selection active).

Functionality that must work offline: opening the rich editor from the composer expand button; programmatic selection; the block menu; applying Heading; inserting an image block from a local file; inserting a table; inserting the remaining blocks (streamed); auto-scroll; send with collapse into the bubble.

Scripted interactions (frames at 60 fps, from the original):
1. f35 insert draft text into the composer (no tap) and grow the field (done by f53).
2. f51–135 play the stationery burst at the expand icon (if kept).
3. f~100 tap ring → f121 tap expand → editor open animation ends f140.
4. f156–180 programmatic selection of line 1, word by word.
5. f~162 ring → f181 tap + / Aa → menu fully open by f204.
6. f218 ring → f231–240 press "Heading" → f241 apply; morph done by f266. The flag 🇦🇪 is appended and the paragraph switches to italic as part of the same step.
7. f278 ring → f301 tap paperclip → insert photo 1 (morph f301–336).
8. f336–360 ring → f360 tap table → insert the table plus streamed blocks f360–430.
9. f301–720 auto-scroll the editor (smooth; peak ~7 px/f, ~3.5 px/f at the end); it is still moving when Send is tapped at f721.
10. f696 ring → f721 tap Send → collapse into the bubble f721–744.
11. f744–~816 settle (23 px → 0) to the exact frame-0 scroll offset; hold to f839.

## 10. Localization

UI strings (from the language packs):
- iOS `Conversation.InputTextBroadcastPlaceholder` / Android `ChannelBroadcast` = "Broadcast"
- subscribers plural ("420,670 subscribers" iOS; "420K subscribers" Android, abbreviated by locale rules)
- `RichText.MenuHeading` "Heading", `RichText.MenuText` "Text", `RichText.MenuQuote` "Quote", `RichText.MenuPullquote` "Pullquote", `RichText.MenuCode` "Code", `RichText.MenuFormula` "Formula" (iOS); Android `ArticleHeading`, `ArticleText`, `ArticleQuote`, `ArticlePullquote`, `ArticleCode`
- placeholder `RichText.PlaceholderBody` / `ArticleHintText` ("Type something..." in current builds; "Write something..." in the clip)
- "Ai" and "Aa" are icon labels (check whether they are localized; probably not)
- number formatting for 19.5K / 5.8K / 42.3K (the K abbreviation and the decimal separator depend on the locale in Telegram's formatter), the time 9:41 (12h/24h by locale), and the status bar clock

Content strings (need a translation per language; every text in the §4 table marked "content"):
- channel name "Traveling Devs"
- draft title and paragraph; all headings ("Dubai: The City of the Future", "Must-See Attractions", "Things to Do" ×2, "Abu Dhabi: Culture and Grandeur", "Highlights", "Best Times to Visit the UAE", "Final Thoughts")
- all paragraphs, the 8 bullets (with bold spans: Burj Khalifa, Dubai Mall, Marina Beach, Sunset Beach, Sheikh Zayed Grand Mosque, Louvre Abu Dhabi, Ferrari World, Corniche waterfront), the quote, and all table cells (headers Where to go / What to do / Season / Weather / Recommen…; the third-column texts are clipped in the original, so their full wording must be authored, e.g. "Recommendation", "Best time to visit", "Good for sightseeing", "Indoor attractions", "Less crowded" (assumed, not visible))
- proper nouns (Burj Khalifa, Dubai Mall, Louvre Abu Dhabi…) follow each language's conventions

Length and timing notes:
- The draft title must wrap to 2 lines as a heading ("…Arab / Emirates 🇦🇪") with the flag at the end of line 2. Longer translations may need 3 lines and shift the layout. Keep the title short enough for ≤2 heading lines at 402 pt.
- The draft must still fit the 8-line composer (title, blank, 6-line paragraph). Longer paragraphs make the composer taller (the max height may clip) and change the chat scroll.
- The selection sweep (f156–180) is word-paced, so scale it to the word count or keep a fixed 24-frame duration.
- The block menu width follows its longest label (e.g. "Pullquote" in de/ru), which moves the Heading row and the tap-ring target. Compute the targets from the live layout.
- Total document length changes per language, so the auto-scroll distance changes too. Keep the scroll duration fixed (f301–720) and adjust the speed, so the end screen ("Final Thoughts" + paragraph above the toolbar) is reached at f~720 when Send is tapped.
- The end/start frame shows the last table rows + "Final Thoughts" + the full paragraph. A longer paragraph pushes the table off-screen; accept a different start frame per language, but start and end must match within that language.
- RTL languages (ar, fa, he) mirror the whole layout, including the tap targets and table column order.

## 11. Verification

Independent check against the frames, motion.csv, seam.txt and ffprobe of both originals.

**Checked**
- ffprobe: both h264 yuv420p, 720 × 1070, 60/1 fps, 840 frames, 14.000 s. 140 f_ samples per platform. Seam iOS 1.40822, Android 1.36449. All match §2.
- Motion onsets (value > 0.3 after ≥ 10 frames ≤ 0.3; frame = round(pts·60)): iOS 31, 159, 219, 280, 294; Android 35, 219, 280, 294. Each is explained: 31/35 → row 2/3 (draft pre-roll/insert); 159 → row 8 (selection); 219 → row 12 (ring to Heading); 280 → row 16 (ring to paperclip); 294 → paperclip press highlight (now written into row 16). Rows that should be still are still: 0–29/33, 206–217 (iOS) / 198–217 (Android), 267–278, ~805–839. No row claims motion that is absent.
- Strings: native frames f_00000, f_00144, f_00216, f_00432, f_00564 (and the contact sheets at 48, 204, 276, 396, 420, 552, 648, 720) on both platforms. Nav title/subtitle ("420,670 subscribers" iOS, "420K subscribers" Android), "Broadcast", draft, "Write something...", the menu labels, every heading, paragraph, bullet, quote, table cell, "19.5K", "5.8K", "42.3K 9:41" match the §4 table verbatim. No string errors found.
- Region/status bar/theme: iOS top crop with 9:41 status bar (black glyphs on chat, white on black while the sheet is open); Android top crop with no status bar; light theme. Confirmed.
- Wallpaper colours sampled at 4 points over frames 0–834: constant (no gradient rotation on send).
- Scroll offsets measured by row-profile matching.

**Wrong → corrected**
1. Chat scroll at draft insertion was "~410 px" → measured 277 px (both platforms).
2. Draft composer was "7 lines (5-line paragraph)" → 8 lines (title, blank, 6-line paragraph) on both platforms (§3 rows 3, §10).
3. Editor auto-scroll "reaches the end ~700–708" → the scroll starts at 301 and never stops; it is still moving ~3.5 px/f at 720 when Send is tapped (rows 17, 21, 22; §9 item 9; §10).
4. End settle "~10–15 px" → 23 px at 744, decaying to 0 by ~816 (row 24, §9 item 11).
5. Seam explanation "≈1 px sub-pixel offset" → best integer shift 0 px; the difference is uniform over the frame (even the static status-bar band), so it is mainly compression with at most a sub-pixel settle residue (§6).
6. iOS: the toolbar hides while the block menu is open (192–~250) and returns at 252–264. This was missing (rows 10, 14, §7). Android keeps its toolbar.
7. Android: the "Heading" label is bold from the moment the menu opens, not only when pressed (rows 10, 13, §7).
8. Android selection start 157 → 156 ("Exploring" already selected at 156).
9. Unexplained onset 294 (both): the paperclip pressed glass highlight; added to row 16 on both platforms.
10. Assets: the stationery burst also contains a rainbow-gradient ring around the expand icon, a green paint cup, small 3D letters (green T, yellow G, cyan C) and a purple ring (row 4, §5).
11. Photo 1 lands at 336 still inset with rounded corners, then goes edge-to-edge by 348 (row 17).

**Spot-checked iOS vs Android differences (§7), all confirmed:** header layout and subscriber format; idle composer; draft-state controls (Android paperclip hidden, Ai inside field); sheet with black backdrop vs full page; ✕ vs ←; + vs Aa; lollipop vs teardrop handles; 6 vs 5 menu rows; editor-open motion peak 20.4 vs 12.0.
