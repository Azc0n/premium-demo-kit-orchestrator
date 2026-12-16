# peer_colors: storyboard (iOS + Android)

Sources: `premium_promo_videos/ios/peer_colors.mp4`, `premium_promo_videos/android/peer_colors.mp4`. Both clips are 1178×1752, 60 fps, 420 frames (0–419), 7.000 s. All frame numbers below are source frame indices.

## 1. Summary

The clip shows the Premium feature **Name & profile colors** (peer colors). It opens on the group chat "Dragon Tales". The view zooms in on Sarah's message: it has a reply quote ("Monika Lockwood: Any character art ideas?") and a link preview ("Hero Creator / Wizard Tiefling"). The chat behind it blurs, and a white 3×7 panel of 21 **name colors** pops up below the bubble. Six picks follow. Each one recolors the reply-quote accent bar, the quote's tinted background, the quote author's name, the link-preview accent bar, the "Hero Creator" site name and the preview's tinted background. Each pick also swaps the repeated background-emoji pattern inside the quote. Single, two-tone (striped bar) and three-tone (striped bar) colors are all shown. Next, Sarah Fox's profile slides in, and a frosted 2×8 panel of 16 **profile colors** appears at the bottom. Six more picks recolor the profile header gradient and swap its emoji pattern (whales, palettes, caps, stars, bats, koalas, heart balloons). Finally the screen goes back to the chat in its starting state. The viewer should notice three things: one color choice styles your name, replies and link previews; two- and three-color styles exist; and the profile page gets its own color and pattern.

Note (scenario logic, from the frames): the author name "Sarah" stays orange throughout the chat phase, but the reply quote changes. In the real apps, the quote color follows the quoted author (Monika Lockwood, who is the account owner because the quoted message is outgoing) and the link preview follows the message author (Sarah). The original is a hand-made mock-up in which both change together. The remake must choose whose color changes (see §9).

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 1178 × 1752 (aspect 0.6724; target 780×1170 = 0.6667, so the remake shows about 1% more height relative to width) |
| duration | 7.000 s |
| frame count | 420 (0–419) |
| fps | 60 |
| region | TOP of the phone screen (status bar, navigation bar, content). Confirmed. |
| status bar | visible: "9:41" at left; cellular (4 bars), Wi-Fi, full battery at right. Dark glyphs over the chat, white glyphs over the colored profile header. Stays sharp while the chat behind it is blurred. |
| theme | light (default green/yellow gradient doodle wallpaper in chat; light grouped profile) |
| seam (first vs last) | 3.26451 |
| loop clean | no (frame 419 is still the tail of the back transition: motion 5.37 at f418 and 3.10 at f419) |

### Android
| property | value |
|---|---|
| pixel size | 1178 × 1752 |
| duration | 7.000 s |
| frame count | 420 (0–419) |
| fps | 60 |
| region | TOP of the phone screen. Confirmed. |
| status bar | status-bar AREA visible (about 75 px band at the top, the same color as the action bar or profile header) but EMPTY: no clock, no icons |
| theme | light (blue action bar, default green/yellow doodle wallpaper) |
| seam | 3.30962 |
| loop clean | no (same reason as iOS: motion 4.91 at f418 and 2.82 at f419) |

## 3. Timeline

Motion onsets come from motion.csv. In motion.csv the value at frame N is the difference between frames N−1 and N. Isolated one-frame blips at f60, f120, f180 and f360 (0.3–0.7; that is, between frames 59/60, 119/120, 179/180 and 359/360) occur every 60 frames and are encoder keyframe (GOP) artifacts, not scene events. Neither clip shows any tap indicator (no touch circle, ripple or finger). Every pick is shown only by the selection ring moving.

### iOS
| # | start f | time s | end f | dur (f) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 29 | 30 | Static hold on chat "Dragon Tales" (full screen: nav bar, Today, 5 messages). Sarah's message is in its START colors: orange quote and preview, boar-head pattern. | no | animated custom emoji only (Diana's owl emoji, the 🤩 reaction, the shiba emoji, possibly Martin's emoji); luma diff ≈ 0 |
| 2 | 30 | 0.50 | 56 | 27 | Zoom-in overlay. The nav bar, other bubbles and wallpaper blur and fade into a soft green/white gradient (status bar stays). Sarah's bubble and avatar scale up (about 1.35×) and move to the upper-middle (bubble about x190–1068, y350–1150 at rest). A white rounded panel holding the 3×7 name-color grid pops in at the bottom center: tiny at f36, then grows with an ease-out and slight overshoot to about x102–1075, y1235–1668. Orange (row 1, col 3) is shown selected (ring). | no | the whole screen: blur, bubble scale and translate, panel scale-in |
| 3 | 57 | 0.95 | 57 | 1 | hold | no | – |
| 4 | 58 | 0.97 | 68 | 11 | Pick 1: orange to VIOLET (row 1, col 5). The ring leaves orange and appears on violet. Quote, preview and pattern cross-fade to violet with a jack-o'-lantern pattern. | no (ring only) | selection ring; quote and preview accent colors; quote pattern |
| 5 | 69 | 1.15 | 81 | 13 | hold (violet) | no | animated emoji |
| 6 | 82 | 1.37 | 91 | 10 | Pick 2: violet to GREEN two-tone (row 2, col 2). The bar becomes green/light-green stripes; crocodile pattern. | no | ring, colors, pattern |
| 7 | 92 | 1.53 | 103 | 12 | hold | no | – |
| 8 | 104 | 1.73 | 112 | 9 | Pick 3: to RED two-tone (row 2, col 4; red/salmon). Heart pattern. | no | ring, colors, pattern |
| 9 | 113 | 1.88 | 121 | 9 | hold (blip at 119 = GOP) | no | – |
| 10 | 122 | 2.03 | 132 | 11 | Pick 4: to CYAN two-tone (row 2, col 6; cyan/mint). Coffee-cup pattern. | no | ring, colors, pattern |
| 11 | 133 | 2.22 | 147 | 15 | hold | no | – |
| 12 | 148 | 2.47 | 156 | 9 | Pick 5: to THREE-TONE row 3, col 1 (blue/red with white center). Text is blue; the bar has blue, red and white stripes; small ghost-figure pattern. | no | ring, colors, pattern |
| 13 | 157 | 2.62 | 169 | 13 | hold | no | – |
| 14 | 170 | 2.83 | 177 | 8 | Pick 6: to THREE-TONE row 3, col 5 (orange/violet). Text is violet; the bar has violet and orange stripes; arched-cat pattern. | no | ring, colors, pattern |
| 15 | 178 | 2.97 | 209 | 32 | hold (blip at 179 = GOP) | no | – |
| 16 | 210 | 3.50 | 239 | 30 | Push to Sarah Fox's profile. The profile slides in from the right (left edge at about x900 at f216, x330 at f222 and x110 at f228). The zoomed chat with its palette slides left and darkens slightly. The name-color panel leaves with the chat. A frosted rounded panel holding the 2×8 PROFILE-color grid pops in at the bottom center from about f224 (not yet visible at f222, small at f228) and is full size by about f234 (about x92–1085, y1420–1715), overlapping the shared-media tabs and grid. Header starts BLUE (row 1, col 1 selected) with a whale pattern. | no | whole screen horizontal push; palette scale-in |
| 17 | 240 | 4.00 | 249 | 10 | Profile pick 1: BLUE to GREEN (row 1, col 2). Header gradient cross-fades to green with a paint-palette pattern. Starts right as the push settles; no hold in between. | no | ring, header gradient, header pattern, button and "Edit" pill tints, emoji-status tint |
| 18 | 250 | 4.17 | 264 | 15 | hold | no | animated emoji status (waving hand) |
| 19 | 265 | 4.42 | 274 | 10 | Pick 2: to ORANGE (row 1, col 3); graduation-cap pattern | no | same as #17 |
| 20 | 275 | 4.58 | 289 | 15 | hold | no | – |
| 21 | 290 | 4.83 | 299 | 10 | Pick 3: to RED (row 1, col 4); star pattern | no | same |
| 22 | 300 | 5.00 | 314 | 15 | hold | no | – |
| 23 | 315 | 5.25 | 324 | 10 | Pick 4: to VIOLET two-tone (row 2, col 5; violet/magenta); bat pattern | no | same |
| 24 | 325 | 5.42 | 339 | 15 | hold | no | – |
| 25 | 340 | 5.67 | 349 | 10 | Pick 5: to CYAN two-tone (row 2, col 6; teal/mint); koala-face pattern | no | same |
| 26 | 350 | 5.83 | 363 | 14 | hold (blip at 359 = GOP) | no | – |
| 27 | 364 | 6.07 | 374 | 11 | Pick 6: to PINK two-tone (row 2, col 7; magenta/pink); heart-balloon pattern | no | same |
| 28 | 375 | 6.25 | 389 | 15 | hold (pink) | no | – |
| 29 | 390 | 6.50 | 419 | 30 | Back (pop) to the chat. The chat slides in from the LEFT and the profile (with its palette) slides out to the right, moving together. The chat that comes back is the ORIGINAL un-zoomed chat in its START colors (orange, boars), not the zoomed or violet state. Motion is still 5.37 at f418 and 3.10 at f419, so the last frame is not fully settled. | no (no tap on Back shown) | whole screen horizontal pop |

### Android
The timing matches iOS frame for frame; the motion bursts line up within ±1 frame.
| # | start f | time s | end f | dur | event | tap | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 29 | 30 | Static hold on chat "Dragon Tales" (blue action bar with back arrow, group avatar, title, subtitle, ⋮). Start colors orange. | no | animated emoji |
| 2 | 30 | 0.50 | 56 | 27 | Same zoom and blur overlay plus the 3×7 name-color panel pop-in (identical layout to iOS; the status band area blurs into the gradient) | no | whole screen |
| 3 | 57 | 0.95 | 57 | 1 | hold | no | – |
| 4 | 58 | 0.97 | 68 | 11 | orange to violet (row 1, col 5), pumpkins | no | ring, colors, pattern |
| 5 | 69 | 1.15 | 81 | 13 | hold | no | – |
| 6 | 82 | 1.37 | 91 | 10 | to green two-tone (row 2, col 2), crocodiles | no | same |
| 7 | 92 | 1.53 | 103 | 12 | hold | no | – |
| 8 | 104 | 1.73 | 114 | 11 | to red two-tone (row 2, col 4), hearts (ends with a 0.57 spike at f114) | no | same |
| 9 | 115 | 1.92 | 121 | 7 | hold (GOP blip at f120–121) | no | – |
| 10 | 122 | 2.03 | 132 | 11 | to cyan two-tone (row 2, col 6), cups | no | same |
| 11 | 133 | 2.22 | 147 | 15 | hold | no | – |
| 12 | 148 | 2.47 | 156 | 9 | to three-tone row 3, col 1 (blue/red), ghosts | no | same |
| 13 | 157 | 2.62 | 169 | 13 | hold | no | – |
| 14 | 170 | 2.83 | 179 | 10 | to three-tone row 3, col 5 (orange/violet), cats | no | same |
| 15 | 180 | 3.00 | 209 | 30 | hold | no | – |
| 16 | 210 | 3.50 | 249 | 40 | Push to Sarah Fox's profile (from the right; old Android profile with a left-aligned avatar and a collapsed blue header with whales). The 2×8 profile-color panel pops in from about f224 (small at f228) and is full by about f234, at about y1405–1710. The header keeps its height during the push (it does not expand). The motion runs until about 239, then low-level motion 240–249 is the first color change (blue to green, palettes). | no | push; palette; header |
| 17 | 250 | 4.17 | 264 | 15 | hold green | no | emoji status |
| 18 | 265 | 4.42 | 274 | 10 | to orange, caps | no | ring, header gradient, pattern, status-band color |
| 19 | 275 | 4.58 | 289 | 15 | hold | no | – |
| 20 | 290 | 4.83 | 299 | 10 | to red, stars | no | same |
| 21 | 300 | 5.00 | 314 | 15 | hold | no | – |
| 22 | 315 | 5.25 | 324 | 10 | to violet two-tone, bats | no | same |
| 23 | 325 | 5.42 | 339 | 15 | hold | no | – |
| 24 | 340 | 5.67 | 349 | 10 | to cyan two-tone, koalas | no | same |
| 25 | 350 | 5.83 | 363 | 14 | hold | no | – |
| 26 | 364 | 6.07 | 374 | 11 | to pink two-tone, heart balloons | no | same |
| 27 | 375 | 6.25 | 389 | 15 | hold | no | – |
| 28 | 390 | 6.50 | 419 | 30 | Back: the chat (original, orange) slides in from the LEFT while the profile slides out to the right. Not settled at 419. | no | whole screen |

## 4. Screens & UI

Order: (A) group chat "Dragon Tales" → (B) zoomed message with the name-color panel (overlay, not an app screen) → (C) Sarah Fox's user profile with the profile-color panel (overlay) → (A) again.

Panels (both platforms, identical):
- Name-color panel (B): white rounded rectangle (corner radius about 40 px). Row 1 has 7 solid colors: blue, green, orange, red, violet, cyan, pink. Row 2 has 7 two-tone diagonal splits: blue/light-blue, green/light-green, orange/yellow, red/salmon, violet/pink, cyan/mint, crimson/peach. Row 3 has 7 three-tone circles with a white or pale diamond center: blue+red, green+orange, orange+blue, red+green, orange+violet, green+teal, peach+teal. The selected circle has a same-color ring with a white gap.
- Profile-color panel (C): frosted, semi-transparent rounded rectangle (light green-to-pink tint; content blurred behind it). Row 1 has 8 solids: blue, green, orange, red, violet, cyan, pink, grey. Row 2 has 8 two-tone splits: blue/light-blue, green/light-green, orange/yellow, red/salmon, violet/pink, teal/mint, magenta/pink, dark-grey/light-grey.
- The panels hold no text.

| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui (status bar) | status bar, all screens | iOS |
| Back | ui | chat nav bar, left (blue, with chevron) | iOS |
| Dragon Tales | content (group title) | chat nav title | iOS, Android |
| 127 members, 42 online | ui (formatted plural; numbers are content) | chat nav subtitle | iOS, Android |
| Today | ui | date pill | iOS, Android |
| Martin Copper | content (name) | sender name of 1st message (green) | iOS, Android |
| Playing DND next week | content | 1st message text, followed by a custom emoji | iOS, Android |
| 12:39 | content/ui (time) | message times (msgs 1–4) | iOS, Android |
| I decided to be a Tiefling | content | outgoing msg 2 (light-green bubble, ✓✓ read) | iOS, Android |
| Any character art ideas? | content | outgoing msg 3 (✓✓), and the quoted text in Sarah's reply | iOS, Android |
| Sarah | content (name as shown in group) | sender name of msg 4 (orange, never changes) | iOS, Android |
| Monika Lockwood | content (account owner name) | reply-quote author (color changes) | iOS, Android |
| Check this site for character creation. Sample tags below | content | Sarah's message text (2 lines, ends with the shiba custom emoji) | iOS, Android |
| Hero Creator | content (site name) | link-preview site name (colored) | iOS, Android |
| Wizard Tiefling | content (title) | link-preview title (bold) | iOS, Android |
| Bold Line Art, Vibrant Colors, Intricate Panel Layouts, Tiefling, Green Cape, Leather Armour… | content (description; truncated with "…" after 3 lines) | link-preview description | iOS, Android |
| 8 | content (count) | 🔥 reaction pill | iOS, Android |
| 5 | content (count) | 🤩 reaction pill | iOS, Android |
| Diana | content (name) | sender of last msg (GREEN on iOS, RED on Android) | iOS, Android |
| Wow, I love it! | content | last msg + owl custom emoji | iOS |
| Wow, I love it | content (no "!") | last msg + owl custom emoji | Android |
| 12:42 | time | last msg time | iOS, Android |
| Edit | ui | profile nav, right pill | iOS |
| Sarah Fox | content (full name) | profile title (white), followed by the waving-hand emoji status | iOS, Android |
| online | ui | profile status | iOS, Android |
| call · video · mute · search · more | ui | 5 action buttons under the header | iOS |
| username | ui | info card row 1 label | iOS |
| @sarahfox1995 | content | username value (blue), QR icon at right | iOS, Android |
| bio | ui | info card row 2 label | iOS |
| Artist from London. | content (with period) | bio value | iOS |
| Artist from London | content (no period) | bio value | Android |
| Info | ui | section header (blue) | Android |
| Bio | ui | caption under bio | Android |
| Username | ui | caption under username | Android |
| Notifications | ui | row title, toggle ON at right | Android |
| On | ui | caption under Notifications | Android |
| Posts · Media · Files · Music · Voice · Links | ui | shared-media tabs (Media selected, blue); mostly covered by the palette | iOS |
| Posts · Media · Files · Links · Voice · Music | ui | shared-media tabs (Media selected, blue underline) | Android |

Other UI elements: iOS chat nav (flat translucent bar, "‹ Back", centered title and subtitle, round group avatar at right); bubbles with tails and the sender avatar beside the last bubble of a group; reaction pills (light blue, emoji plus count); iOS profile with a round translucent back-chevron button at top left (no "Back" text) and an "Edit" pill at top right, a large centered avatar, centered name and status, 5 rounded translucent action buttons, a white rounded info card, then the media tabs and a 3-column media grid. Android chat: blue action bar with ←, group avatar, title/subtitle, ⋮. Android profile: standard (non-expanded) colored header with ←, phone icon, ⋮; avatar at left with the name and status; a white circular "message" FAB on the header edge; list rows; tabs; media grid.

## 5. Assets

| type | description | animated | where | platform | source |
|---|---|---|---|---|---|
| avatar | "Dragon Tales" group: colorful purple/blue/teal dragon illustration on a red-orange-pink round background | no | chat nav (iOS right, Android left) | both | custom |
| avatar | Martin Copper: photo, bearded man in a dark beanie and round glasses, neon blue/purple light | no | beside msg 1 | both | custom |
| avatar | Sarah Fox: photo, young woman with long brown hair, hand at her temple, looking up; cyan/teal background with a pink accent at bottom right | no | beside msg 4, zoom view, profile (large) | both | custom |
| avatar | Diana: photo, woman with auburn hair, hand by her face, dark teal background | no | beside the last msg | both | custom |
| custom_emoji | pink/red round face with nerd glasses and a small teal horn or tuft | unknown (no visible change) | after "Playing DND next week" | both | custom emoji pack (unknown which) |
| custom_emoji | shiba-inu/fox face (orange/white, tongue out) | yes | after "Sample tags below" | both | custom emoji pack |
| custom_emoji | owl/hamster-like face with big round glasses, red-white | yes (pose changes at f0/f12/f24) | after "Wow, I love it(!)" | both | custom emoji pack |
| animated_emoji | 🔥 reaction | no visible animation (static reaction icon) | reaction pill 1 | both | Telegram bundled reaction |
| animated_emoji | 🤩 reaction (star-struck) | yes (face changes between frames) | reaction pill 2 | both | Telegram bundled reaction |
| custom_emoji | emoji status: waving hand 👋, tinted to the header color (light blue, green, orange…) | yes (waving) | after "Sarah Fox" on the profile | both | custom emoji (Premium emoji status); tinting suggests a text-color (adaptive) emoji |
| photo | link-preview thumbnail: illustrated tiefling girl, curly red hair, pointed ears or horns, orange/green skin tones, green cape | no | link preview | both | custom |
| photo | shared media grid: comic-style fantasy art (green-skinned elf/orc with white hair; red-haired elf woman; horned red-haired demon or tiefling) | no | profile Media tab (partly hidden by the palette) | both | custom (at least 3 to 6 images) |
| wallpaper | Telegram default chat wallpaper: green-to-yellow gradient with line-art doodle pattern | no (static here) | chat background; blurred in the zoom view | both | Telegram bundled default |
| pattern | reply-quote and link-preview background emoji per name color: boar heads (orange), jack-o'-lanterns (violet), crocodiles (green two-tone), hearts (red two-tone), coffee cups (cyan two-tone), ghosts (blue/red three-tone), arched cats (orange/violet three-tone) | no | quote block (and faintly the preview) | both | custom emoji used as reply background emoji (set by the user); bundled or collectible pack not determinable |
| pattern | profile header background emoji per profile color: whales (blue), paint palettes (green), graduation caps (orange), stars (red), bats (violet two-tone), koala faces (cyan two-tone), heart balloons (pink two-tone) | no | profile header | both | custom emoji as profile background emoji |
| icon | iOS: back chevron, ✓✓ read checks, QR code, call, video, bell (mute), magnifier (search), ••• (more); Android: ←, ⋮, phone, message FAB, QR, toggle | no | – | both | app bundled |
| other | name-color and profile-color swatches (21 and 16) | no | overlay panels | both | colors come from the server app-config peer-color lists; the panels themselves are mock-up overlays (not app screens) |

## 6. Loop

- Seam: iOS 3.26, Android 3.31, so not a perfect loop (threshold 0.5).
- What differs: frame 419 is still mid-way through the final back transition. Motion is 5.37 at f418 and 3.10 at f419 on iOS (4.91 and 2.82 on Android). The chat is slightly soft or blurred, and faint remnants of the sliding profile show. Frame 0 is the fully settled chat. The content (colors, layout) is otherwise the same: orange quote and preview, boar pattern.
- The start state that must be reached at the end: the un-zoomed chat "Dragon Tales", the same scroll position, no overlay or palette, and Sarah's message in the START color (orange, row 1 col 3) with the boar pattern.
- Problem in a real-app remake: the chat phase leaves the name color on three-tone orange/violet, and the profile phase leaves the profile color on pink. Returning to the chat would show the violet name color.
- Ways to fix it:
  1. Recommended: while the profile covers the chat (f210–389), silently reset the changed peer's name color and background emoji to the start value (orange, boars) in demo mode, and remove the zoom and blur overlay. The pop-back (f390–419) then reveals the true start state. The original does the same.
  2. Alternative: end the chat-phase pick sequence on orange. This changes the scenario, so it is not preferred.
- Make the back animation finish exactly on frame 419, so that frame 419 to frame 0 continues the motion curve with no stall. That means about 1 frame of residual motion at the end, or the transition ends at 418 with 419 equal to frame 0. Keep the animated emoji (owl, shiba, 🤩) in the same animation phase at frames 0 and 419, or freeze them at the cut. Frames 0–29 are static, so the seam falls inside a static hold if the transition completes by about f416.
- The profile color resets to blue on each loop. It is not visible at the seam, so no constraint.

## 7. iOS vs Android

- Scenario, order, timing and pick sequence: identical (same 12 picks, same frames within ±1–2 frames, same 420 frames).
- Status bar: iOS shows "9:41", signal, Wi-Fi and battery. Android shows an empty status band with no icons. The remake must use a standard Android status bar, as the user requires for top-of-screen clips.
- Chat header: iOS has "‹ Back" text, a centered title and the avatar at right. Android has ←, the avatar at left, title and subtitle, and ⋮.
- Diana's name color: green on iOS, red on Android.
- Diana's text: "Wow, I love it!" on iOS, "Wow, I love it" (no "!") on Android.
- Profile: iOS has a large centered avatar, "Edit", 5 action buttons (call/video/mute/search/more) and an info card with "username"/"bio" labels above the values; the bio reads "Artist from London.". Android has a collapsed header with a left avatar, phone and ⋮, a message FAB, "Info", "Artist from London" / "Bio", "@sarahfox1995" / "Username", and "Notifications" / "On" with a toggle.
- Media tab order: iOS Posts, Media, Files, Music, Voice, Links. Android Posts, Media, Files, Links, Voice, Music.
- The profile palette sits at about y1420–1715 on iOS and y1405–1710 on Android. The chat-phase zoom layout is the same on both.
- Fonts: SF Pro on iOS, Roboto on Android.

## 8. Old-design elements

- iOS chat nav bar: flat translucent bar with a text "‹ Back" button. Current iOS (26, Liquid Glass) builds use glass circular buttons and a different title layout. Verify against telegram-ios-master in demo mode.
- iOS profile: 2023–24 style. It has a big avatar on a colored header, 5 tinted rectangular action buttons labelled call/video/mute/search/more, an "Edit" pill, a grouped white info card with "username"/"bio" labels, and media tabs Posts/Media/Files/Music/Voice/Links. The current app's button set, labels, glass styling, tab set and order are UNKNOWN from the frames; verify in the current build.
- Android action bar: solid blue (#517DA2-like) old ActionBar with ⋮. The Android profile uses the old collapsed-header layout (left avatar, round message FAB on the header edge, "Info" section with captioned rows, Notifications toggle row). Current Android builds may use a redesigned profile; UNKNOWN, verify in tmessages-beta-private.
- Bubble shapes and tails, reaction-pill style, link-preview and reply block styling (striped bars for two- and three-tone colors, emoji pattern in the quote), date pill, and default wallpaper: may differ slightly in current builds (corner radii, reply-block padding, pattern density). UNKNOWN in detail.
- The name-color and profile-color panels are After Effects-style overlays: a white card, and a frosted card. They are not real app UI. The current apps pick colors in Settings → Appearance → Name Color / Profile Color (with a preview), which looks different. The remake needs an in-app demo overlay that mimics these panels, or a scripted equivalent.
- Peer-color palette: the 21 name and 16 profile swatches and their order come from the server config, so the current palette may differ in count, order or tones. UNKNOWN; check the cached app config.
- The emoji-status tint and the header gradient rendering may differ in the current builds.

## 9. Demo-mode requirements

Seed offline:
- Account: Monika Lockwood (the account owner, since the quoted message is outgoing), Premium = true.
- Group "Dragon Tales": avatar, 127 members, 42 online.
- Users:
  - Martin Copper: avatar, green name color.
  - Sarah ("Sarah Fox"; shown as "Sarah" in the group, so set the first name "Sarah" or check how the name is shown): avatar, username sarahfox1995, bio "Artist from London(.)", online, emoji status 👋 (custom emoji), contact (iOS shows "Edit"), profile color and profile background emoji, name color and reply background emoji.
  - Diana: avatar, green on iOS or red on Android. Choose ONE in the remake; same peer-color id for both.
- Messages (all "Today"):
  1. Martin, 12:39: "Playing DND next week" + custom emoji.
  2. Outgoing, 12:39, read: "I decided to be a Tiefling".
  3. Outgoing, 12:39, read: "Any character art ideas?".
  4. Sarah, 12:39: reply to msg 3, text + shiba custom emoji, a link with a webpage preview (site "Hero Creator", title "Wizard Tiefling", description, small photo), reactions 🔥 8 and 🤩 5 (not chosen by me).
  5. Diana, 12:42: "Wow, I love it(!)" + owl custom emoji.
- Sarah's shared media: at least 6 photos for the Media tab.
- Server config: the peer_colors and profile color lists (with the dark/light palettes) must be cached or bundled. Custom emoji documents (message emoji, emoji status, 7 reply-background emoji and 7 profile-background emoji) must be available offline with their animations. The default wallpaper must be available.
- Must work without a network: rendering of the reply-quote and link-preview colors and patterns for any peer-color id, profile header color and pattern rendering, applying a color change live (without server round-trips), reactions, and custom emoji playback.

Scripted interactions (timings from the original; the remake should add visible tap indicators because the user requires taps, and the original has none):
- f30: trigger the zoom-and-blur overlay with the name-color panel. Optional tap or long-press on Sarah's bubble or name about 6–10 frames before, for example a tap ring at f20–30.
- Name-color picks, each a tap on the swatch with the color cross-fade starting at the same frame: f58 (r1c5), f82 (r2c2), f104 (r2c4), f122 (r2c6), f148 (r3c1), f170 (r3c5). Show the tap ring about 4–6 frames before each onset and centered on the swatch.
- f210: open Sarah's profile with a push (tap on Sarah's avatar or name, about f200–208).
- Profile-color picks (taps on swatches): f240 (r1c2), f265 (r1c3), f290 (r1c4), f315 (r2c5), f340 (r2c6), f364 (r2c7).
- While the profile is visible: reset Sarah's name color and reply background emoji to orange and boars, and remove the overlay.
- f390: back navigation (tap on Back or ← about f380–388, or a scripted pop), finishing by f418 or f419.
- Decide which peer the name-color changes apply to. To match the frames (the quote AND the preview change, but the "Sarah" name does not), the demo must override the colors. Real-app behavior: if Sarah's color changes, the "Sarah" name and the link preview change, but the quote (Monika's) does not. Suggested options:
  - Make the quoted message also Sarah's own.
  - Accept that the name changes too, which is more correct.
  - Have the owner (Monika) change her own color, so that only the quote changes.

## 10. Localization

UI strings (from the language pack):
- iOS: "Back"; "Today"; "%d members, %d online" (plural forms); "online"; "Edit"; "call", "video", "mute", "search", "more"; "username"; "bio"; tabs "Posts", "Media", "Files", "Music", "Voice", "Links".
- Android: "Today"; "%d members, %d online"; "online"; "Info"; "Bio"; "Username"; "Notifications"; "On"; tabs "Posts", "Media", "Files", "Links", "Voice", "Music".
- Status bar time "9:41" stays.
- Message times 12:39 and 12:42 follow the locale's 12h/24h format.

Content strings (translate per language):
- group title "Dragon Tales"
- names "Martin Copper", "Sarah", "Sarah Fox", "Monika Lockwood", "Diana" (localized name equivalents)
- "Playing DND next week"
- "I decided to be a Tiefling"
- "Any character art ideas?" (appears twice: outgoing message and quote; must match)
- "Check this site for character creation. Sample tags below"
- link preview: site "Hero Creator", title "Wizard Tiefling", description "Bold Line Art, Vibrant Colors, Intricate Panel Layouts, Tiefling, Green Cape, Leather Armour…"
- "Wow, I love it!"
- bio "Artist from London."
- username "@sarahfox1995" (usually kept)
- the counts 127, 42, 8, 5 (numerals per locale)

Length and timing notes:
- Sarah's message is the zoom subject. A longer translation can add a line and make the bubble taller. The zoomed bubble plus the 3-row panel must still fit in 1170 px.
- Keep the link description at 3 lines with "…".
- A longer "Hero Creator" / "Wizard Tiefling" may overlap the thumbnail.
- Group subtitle plurals vary in length.
- iOS action-button labels and the media tabs can truncate; the tabs are mostly hidden by the palette anyway.
- Name lengths affect the quote header.
- No typing occurs, so text length does not change the timing. All beats are time-based.

## 11. Verification

Independent check against the frames, motion.csv, seam.txt and ffprobe of both originals.

What was checked:
- **ffprobe** (both): h264, yuv420p, 1178×1752, 60/1 fps, 7.000 s, 420 frames. Matches §2.
- **Seam**: iOS 3.26451, Android 3.30962. Matches.
- **Motion onsets** (rise above 0.3 after at least 10 quiet frames; frame N = diff N−1→N):
  - iOS: f31 (zoom, row 2), f120 (GOP blip), f153 (pick 5, row 12), f173 (pick 6, row 14), f211 (push, row 16), f266, f291, f316, f341 (profile picks, rows 19–25), f391 (back, row 29).
  - Android: f31, f114 (end of pick 3), f172, f211, f266, f292, f316, f342, f365, f391.
  - Every onset is explained by a timeline row within ±6 frames. No onset is unexplained.
  - The chat-phase picks at f58, f82, f104 and f122 (and iOS f364) show real low-level motion (0.1–0.3, or below the 10-frame quiet rule). They are not formal onsets, but no row is motionless.
- **Strings**: checked against first.png and f120 and sheets 0–2 (iOS), and first.png, f324 and sheets 1–2 (Android). These cover the chat, the zoom view, the iOS profile (f300) and the Android profile. Every string in §4 matches verbatim, including the platform differences: "Wow, I love it!" vs "Wow, I love it", "Artist from London." vs "Artist from London", the tab orders, and Diana green vs red.
- **Region, status bar, theme**: both are TOP regions, light theme. iOS 9:41 with signal, Wi-Fi and battery stays visible in the zoom view (dark glyphs) and on the profile (white glyphs). The Android status band is empty in every frame checked.
- **Assets**: all visible assets are listed in §5. No avatar, emoji, sticker, pattern or wallpaper is missing.
- **iOS vs Android differences**: spot-checked the chat header, Diana's color and text, the profile layout, the tab order and the bio punctuation. All confirmed.

What was wrong and is now corrected:
1. The residual motion at the end was given as "2.8 at f418". The real values are iOS 5.37 at f418 and 3.10 at f419, and Android 4.91 at f418 and 2.82 at f419. Fixed in §2, §3 and §6.
2. Profile-color panel pop-in: the storyboard said it starts about f220 and is full by about f228. In fact it is not visible at f222, still small at f228, and full size by about f234 (both platforms). Fixed in §3 (iOS row 16, Android row 16).
3. iOS push position: the profile's left edge is at about x900 at f216, not x1010 (it is about x330 at f222 and x110 at f228). Fixed.
4. Android pick 2 started at "f80". The motion starts at f83, the same as iOS, so the row now starts at f82 and the previous hold ends at f81. Android pick 3 ends at f114 (0.57 spike), not f113; the hold row was adjusted to 115–121.
5. GOP blip frame numbers were stated as 59/119/179/359. They are now given in the motion.csv convention (f60, f120, f180, f360) with an explanation.
6. iOS profile UI: added the round translucent back-chevron button at top left (no "Back" text) and the "Edit" pill. The Android profile header is the standard non-expanded header, not a "collapsed" one, and it keeps its height during the push.

Not changed (confirmed correct): the scenario, the pick order and swatch positions, the patterns, the 3×7 and 2×8 panel contents, and the loop analysis and fixes in §6 and §9.
