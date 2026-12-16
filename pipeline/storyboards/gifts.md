# Storyboard — "gifts" (Telegram Premium paywall feature demo)

Sources: `premium_promo_videos/ios/gifts.mp4`, `premium_promo_videos/android/gifts.mp4`.
Frame numbers below are SOURCE frame indices at 60 fps (0-based, 0…1139). Note: in `motion.csv` the line k (0-based) is the diff of frame k+1 vs frame k, so a value at line k means motion arriving in frame k+1. All onsets below are already converted to frame numbers.

## 1. Summary

The clip is a fast, edited montage (not one continuous take) of Telegram's collectible-gift features, shown on the user's own profile "Ron Walters". It begins on his expanded profile, where the header shows the pinned gifts circling the avatar, and a gift is his emoji status. The profile scrolls up to the Gifts tab grid and a "Send Gifts to Friends" button morphs in. A tap on a plain (not upgraded) Papakha gift opens the "Upgrade Gift" card. A tap on "Upgrade" starts the slot-machine reveal: model, symbol and backdrop spin, confetti bursts, and the result is "Papakha, Collectible #2893". A cut follows to the Profile-appearance screen ("Profile | Name", "USE A GIFT"). Tapping two collectibles there changes the profile backdrop and flies each gift into the emoji-status slot. The clip then slides to another user's (Jennifer Brown) Gifts tab, where tapping collection chips switches collections (Snoop Dogg, then Pepe, then Indigo). Next, the "Neko Helmet" resale marketplace sheet slides up and scrolls. Finally, the montage returns to the opening profile for the loop. The viewer should notice that gifts can be upgraded into unique collectibles, worn (backdrop plus emoji status), organised into collections, shown on the profile, and bought or sold on the marketplace.

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 720 × 1070 |
| duration | 19.000 s |
| frame count | 1140 (0…1139) |
| fps | 60 (constant; segment 916–1110 has content updating at 30 fps: every other frame is a duplicate) |
| region | TOP of the phone screen (status bar, then nav bar, then content). Placement fact CONFIRMED. |
| status bar | visible throughout: "9:41" left, Dynamic Island centre, cellular 4 bars + Wi-Fi + full battery right; no other icons. White glyphs over the dark profile header (0–~70 and ~1112–1139), crossfades to black glyphs ~72–90 when the header collapses to light; black glyphs on the dimmed grey over the upgrade card; white glyphs on black while the resale sheet (card-stack) is up (~900–1110). |
| theme | light (the profile header and cards are dark/coloured because of gift backdrops; all lists are light grey/white) |
| seam (first vs last) | 0.984 |
| loop clean | no (close but not ≤0.5: last frame is the same screen with a residual sub-pixel/1 px scale/position mismatch of the profile after the final scale-up; visually near-seamless) |

### Android
| property | value |
|---|---|
| pixel size | 720 × 1070 |
| duration | 19.000 s |
| frame count | 1140 (0…1139) |
| fps | 60 (same 30-fps content segment 916–1110) |
| region | TOP of the phone screen. Placement fact CONFIRMED (the top of the screen, with the action bar/header at the very top). |
| status bar | NOT visible. The top ~40 px is the header/background with no clock or icons. During the avatar-collapse (≈45–95) a black camera punch-hole dot appears at top centre (x≈360, y≈28) and the avatar morphs into it (Telegram Android's avatar-into-camera effect). |
| theme | light |
| seam (first vs last) | 0.366 |
| loop clean | yes (≤0.5) |

## 3. Timeline

Both clips were cut from the same edit: their motion curves match frame for frame, so the frame numbers apply to both platforms unless noted. Tap indicators are a soft light-blue (≈#3D8BFF at ~20–30 % alpha) touch marker. A filled disc (~180–200 px diameter) means "finger down"; it shrinks while pressed and turns into an expanding/fading ring on release. A large ring that contracts onto the target is used for the chip taps.

### iOS
| # | start | time (s) | end | dur (f) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 30 | 31 | Static hold: own profile "Ron Walters", expanded header (dark navy gift backdrop with crown pattern, pinned gifts circling the avatar), music bar, info card, tabs "Gifts / Posts / Archived Posts", chip row. | no | nothing (motion 0.0, stickers frozen) |
| 2 | 31 | 0.517 | 85 | 55 | Auto-scroll starts (ease-in, no finger shown). Header collapses: the avatar shrinks and blurs and is sucked into the Dynamic Island (black blob ~60–85), pinned gifts and the name shrink and move up, the header background crossfades navy→light grey, "Edit", "+" and the round back button fade out, and the classic nav bar fades in ("Back", title "Ron Walters" + emoji status, subtitle "30 gifts", filter icon). | no | whole page scroll, avatar, pinned gift stickers, name, rating badge, music bar, header bg, status-bar glyph colour (72–90), nav bar fade |
| 3 | 86 | 1.433 | 130 | 45 | During the scroll the bottom button builds itself: a blue disc rises from the bottom edge at x≈360 (86–96), stretches into a pill (102–108), and the label morphs from a blurred/stretched glyph soup into "Send Gifts to Friends" (108–120), full width; it then narrows to its resting width ~620 px (≈124–130). | no (the blue disc is the button, not a touch) | button shape/scale/label, page scroll |
| 4 | 90 | 1.500 | 179 | 90 | Scroll continues (peak speed ~frame 111) then decelerates. The tab bar pins under the nav bar (~125) and the chip row scrolls away under it. Rest position: 4 grid rows (rows 1 partially cut, rows 2–3 full, row 4 under the button). | no | page scroll, gift stickers start animating |
| 5 | 160 | 2.667 | 180 | 21 | Finger down on the plain Papakha gift (row 3, centre, "1 of 15K"); the disc grows and then contracts (press). | yes: filled disc centred on the Papakha tile, ≈(360, 705) | indicator only |
| 6 | 181 | 3.017 | 195 | 15 | Release: the indicator becomes an expanding ring. The tile zooms (blurred) into a centred card, the page dims to grey, and the card grows to near full width: "Upgrade Gift". | yes: release ring at the same spot, fading out by ~195 | card scale/blur, dim overlay, ring |
| 7 | 196 | 3.267 | 217 | 22 | Hold on the "Upgrade Gift" card (blue backdrop with a pattern of small hooded-head/helmet glyphs with a sparkle, Papakha preview model: white fur hat with black "MMA" boxing gloves). | no | sticker animation (subtle) |
| 8 | 218 | 3.633 | 239 | 22 | Finger down on "Upgrade". | yes: soft ring/disc centred on the Upgrade button ≈(360, 990) | indicator |
| 9 | 240 | 4.000 | 276 | 37 | Release: upgrade starts. The header becomes a horizontal carousel of motion-blurred random models, the backdrop/pattern colour cycles (blue→purple paws→gold crowns…), the feature list crossfades into the attributes table (Owner / Model / Symbol / Backdrop / Availability) whose values roll like a slot machine, and the button label shows a spinner (≈250–270), then "OK" (~276). | yes: release ring on the Upgrade button, 240–~250 | carousel, backdrop colour, pattern, table values, button content |
| 10 | 277 | 4.617 | 365 | 89 | Carousel keeps spinning and slowing. Backdrops: green stars → teal → beige → pink → grey → silver-blue clover. "Backdrop" locks to "Silver Blue 1%" (~312), "Symbol" locks to "Clover 1%" (~366). | no | carousel, table rolling values |
| 11 | 366 | 6.100 | 396 | 31 | Confetti cannon bursts from the left/right edges. The carousel lands on the final model, a fur papakha with a black scarf on a Silver Blue backdrop with a clover pattern. The title "Papakha" and the subtitle "Collectible #2893" fade in (~384–396). "Model" locks to "Stealth Hood 1%" (~410–430). | no | confetti particles, carousel settle, title fade, model value |
| 12 | 397 | 6.617 | 478 | 82 | Hold on the result card with falling confetti; sticker loops (scarf flutters). | no | confetti, sticker |
| 13 | 479 | 7.983 | 495 | 17 | Montage transition (no OK tap): the card slides down out of view while the dim lifts, revealing the Profile-appearance screen ("Back", segmented "Profile" (selected) / "Name"). Confetti keeps falling over the new screen until ~510. | no | card translate, dim fade, confetti |
| 14 | 496 | 8.267 | 514 | 19 | Hold: preview card "Ron Walters / online" on the navy crown backdrop with the pedestal-hat emoji status; "USE A GIFT" with chips; the first tile (pedestal hat) is selected (white outline). | no | stickers |
| 15 | 515 | 8.583 | 539 | 25 | Finger down on the purple cap tile (row 1, centre). | yes: filled disc inside the cap tile ≈(360, 912) | indicator |
| 16 | 540 | 9.000 | 555 | 16 | Release: the selection outline moves to the cap tile, the cap sticker flies in an arc from the tile up to the emoji-status slot after the name (scaling down), the previous status fades, and the preview backdrop crossfades navy→green with a leaf pattern. | ring fades on release | cap sticker flight, backdrop colour/pattern, selection outline |
| 17 | 556 | 9.267 | 579 | 24 | Hold (green). | no | stickers |
| 18 | 580 | 9.667 | 599 | 20 | Finger down on the black Plush Pepe tile (row 1, right). | yes: filled disc inside the Pepe tile ≈(565, 912) | indicator |
| 19 | 600 | 10.000 | 616 | 17 | Release: the outline moves to the Pepe tile, Pepe flies to the emoji-status slot, and the backdrop crossfades green→purple with a sparkle/star pattern. | ring fades | Pepe flight, backdrop, outline |
| 20 | 617 | 10.283 | 699 | 83 | Hold (purple). | no | stickers (very low motion); the one-frame blip at 660 is an encoder keyframe (GOP = 60), not content |
| 21 | 700 | 11.667 | 720 | 21 | Montage slide (not a native push): Jennifer Brown's profile, Gifts tab, collection "Snoop Dogg" selected, slides in from the LEFT, pushing the previous screen out to the right (ease-out). | no | both screens translate horizontally |
| 22 | 712 | 11.867 | 734 | 23 | A ring contracts onto the "Pepe" chip (finger down; the large faint ring is already visible ~712–750 over the tabs/chips). Note: on Jennifer's profile the tab order is "Posts / Archived Posts / Gifts" (Gifts is the LAST tab, selected), unlike Ron's "Gifts / Posts / Archived Posts". | yes: large ring contracting to the "Pepe" chip ≈(475, 305) | indicator |
| 23 | 735 | 12.250 | 755 | 21 | "Pepe" chip becomes selected (grey pill), the chip row scrolls left, and the grid swipes left (5 Snoop Dogg gifts out, 3 Pepe gifts in). | ring fades | chip row scroll, chip highlight, grid horizontal page |
| 24 | 756 | 12.600 | 795 | 40 | Hold on the Pepe collection. The three Pepe stickers start playing at ~767 (motion onset 767, peak ~772, no layout change). | no | stickers |
| 25 | 796 | 13.267 | 824 | 29 | Ring contracts onto the "Indigo" chip. | yes: ring on the "Indigo" chip ≈(545, 305) | indicator |
| 26 | 825 | 13.750 | 845 | 21 | "Indigo" selected, the chip row scrolls left (shows "+ Add Collection" fully), and the grid swipes left to 6 Indigo gifts. | ring fades | chip row, grid |
| 27 | 846 | 14.100 | 881 | 36 | Hold on the Indigo collection (stickers animate). | no | stickers |
| 28 | 882 | 14.700 | 915 | 34 | Montage: from ~882 the screen starts to scale down slightly and its corners round over black (card-stack pre-roll, motion onset 882); from 895 the "Neko Helmet" resale sheet slides up from the bottom while the underlying screen scales into the iOS card-stack (the status bar turns white on black). No tap shown. | no | sheet translate, underlying card scale, bg |
| 29 | 916 | 15.267 | 1032 | 117 | Hold on the resale grid (3 columns × 3 visible rows), helmets shimmer (content at 30 fps). | no | helmet stickers (glint) |
| 30 | 1033 | 17.217 | 1110 | 78 | Grid auto-scrolls up about 2.5 rows (no finger shown, 30-fps content, decelerating). | no | grid scroll |
| 31 | 1111 | 18.517 | 1128 | 18 | Montage return: the card behind the sheet is now Ron Walters' expanded profile. The sheet slides down off-screen and the profile card scales up to full screen; the black bg disappears. | no | sheet translate, profile scale, corner radius |
| 32 | 1129 | 18.817 | 1139 | 11 | Static hold on the start screen (loop point). | no | nothing (0.0–0.1) |

### Android
Same frame numbers, events and tap positions as iOS (the motion curves are identical to ±1 frame). Platform-specific content per row:

| # | start | time (s) | end | dur (f) | event (Android specifics) | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 30 | 31 | Static: Ron Walters expanded profile, "←" top-left and "⋮" top-right (no Edit/+), music bar, "Info" section (value over label rows), tabs, chips. No status bar. | no | nothing |
| 2 | 31 | 0.517 | 85 | 55 | Auto-scroll and header collapse. The avatar shrinks into a black camera punch-hole dot at top centre (the dot is visible ~45–95), and the header crossfades to white. The collapsed action bar fades in: "←", "Ron Walters" + emoji, "30 gifts" (left-aligned), "⋮". | no | scroll, avatar→hole morph, header bg |
| 3 | 86 | 1.433 | 130 | 45 | The bottom button builds from a blue disc into a light-blue rounded rectangle (not a pill) with a gift icon + "Send Gifts to Friends", full width with 20 px margins. | no | button |
| 4 | 90 | 1.500 | 179 | 90 | Scroll decelerates; the tabs pin under the action bar. | no | scroll |
| 5 | 160 | 2.667 | 180 | 21 | Finger down on the Papakha tile. | yes: disc ≈(360, 705) | indicator |
| 6 | 181 | 3.017 | 195 | 15 | Zoom into the "Upgrade Gift" card. The card is full width (no side margins) with rounded top corners. | yes: release ring | card, dim |
| 7–12 | 196 | 3.267 | 478 | 283 | Same as iOS 7–12: Upgrade tap ring 218–250, spinner, "OK", carousel, confetti, result "Papakha / Collectible #2893". The button is a flat light-blue rectangle with small corner radius. | yes (Upgrade) | as iOS |
| 13 | 479 | 7.983 | 495 | 17 | Card slides down revealing the Profile-appearance screen: full-bleed coloured header (no card), "←" and centred segmented pill "Profile" (white, selected) / "Name". | no | as iOS |
| 14–20 | 496 | 8.267 | 699 | 204 | Same as iOS 14–20: cap tap ≈(360, 912) → green; Pepe tap ≈(565, 912) → purple. The whole header bleeds behind the top bar. | yes (2 taps) | as iOS |
| 21 | 700 | 11.667 | 720 | 21 | Slide-in from the left of Jennifer Brown's profile ("←", "Jennifer Brown", "30 gifts", "⋮"). | no | as iOS |
| 22–27 | 712 | 11.867 | 881 | 170 | Same chip taps: "Pepe" ≈(475, 282), "Indigo" ≈(545, 282) (Android chip row sits ~22 px higher than iOS, y≈282). Tab order "Posts / Archived Posts / Gifts". | yes (2 taps) | as iOS |
| 28 | 882 | 14.700 | 915 | 34 | Card-stack pre-roll from ~882 (scale-down + rounded corners), then 895: "Neko Helmet" resale sheet slides up with an iOS-style card-stack and black bg (an edit effect, not native Android). Header: "←", "Neko Helmet", "1,318 for resale", "⋮" (no Balance). | no | as iOS |
| 29–32 | 916 | 15.267 | 1139 | 224 | Same as iOS 29–32 (hold, scroll, return to the start profile, hold). The motion blip at 1139 (0.39) is an encoder keyframe (Android GOP restarts at 899/959/…/1139), not content. | no | as iOS |

## 4. Screens & UI

Screens in order: (A) own profile, expanded header → (B) own profile collapsed, Gifts tab grid with "Send Gifts to Friends" → (C) "Upgrade Gift" card (modal over dim) → (D) upgrade-in-progress / result card ("Papakha") → (E) Profile appearance "Profile | Name" with "USE A GIFT" → (F) Jennifer Brown profile, Gifts tab, collection chips → (G) "Neko Helmet" resale sheet → back to (A).

| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui chrome (status bar) | status bar left | iOS |
| Edit | ui | expanded header, top-right pill | iOS |
| (back chevron button, "+" circle button) | ui icon | expanded header top-left / top-right | iOS |
| ← / ⋮ | ui icon | header/action bar | Android |
| Ron Walters | content (name) | expanded header title; collapsed nav title; Owner row; preview card | both |
| 5 | ui (rating/level badge, hexagon) | before "online" in the expanded header | both |
| online | ui | under the name (expanded header, preview card) | both |
| Swan Lake, OP 20, Act II No. 13 - Orchestra | content (profile music track - artist) | music bar under the header, with ♫ icon and ">" chevron | both |
| anonymous number | ui (row label, above value) | info card | iOS |
| +888 992 911 | content | info card (blue on iOS, black on Android) | both |
| username | ui | info card | iOS |
| @ron | content | info card | both |
| location | ui | info card | iOS |
| Vienna, Austria 🇦🇹 | content (flag emoji only on iOS) | info card, with map thumbnail | both (no flag on Android) |
| Info | ui (section header, blue) | Android info section | Android |
| Username / Anonymous number / Location | ui (labels under values) | Android info rows | Android |
| Gifts | ui (tab) | profile tabs (followed by 3 gift-emoji icons); first tab on Ron, LAST tab on Jennifer | both |
| Posts | ui (tab) | profile tabs | both |
| Archived Posts | ui (tab) | profile tabs | both |
| All Gifts | ui (chip) | collection chips, Ron + Jennifer | both |
| Electric Purple | content (collection name) | Ron chip 2 | both |
| Plush Pepe | content (collection name) | Ron chip 3 | both |
| In… (truncated at right edge; full name not visible) | content | Ron chip 4 (blue book icon) | both |
| Back | ui | nav bar left | iOS |
| 30 gifts | ui (plural format + number) | collapsed nav subtitle (Ron) | both |
| 1 of 15K, 1 of 3K, 1 of 5K / 1 of 5K, 1 of 10K, 1 of 50K / 1 of 4.1K, 1 of 15K, 1 of 3K / 1 of 35K, 1 of 15K, 1 of 90K | ui format (number is content) | ribbons on Ron's grid tiles, rows 1–4 | both |
| Send Gifts to Friends | ui | bottom floating button | both |
| Upgrade Gift | ui | card header title | both |
| Unique | ui | feature 1 title | both |
| Get a unique number, model, backdrop and symbol for your gift. | ui | feature 1 text (iOS wraps after "backdrop"; Android after "backdrop and") | both |
| Transferable | ui | feature 2 title | both |
| Send your upgraded gift to any of your friends on Telegram. | ui | feature 2 text (iOS wraps after "your"; Android after "on") | both |
| Tradable | ui | feature 3 title | both |
| Sell or auction your gift on third-party NFT marketplaces. | ui | feature 3 text (iOS wraps after "third-party"; Android after "NFT") | both |
| Upgrade (+ circled double-chevron icon) | ui | card button | both |
| Owner | ui | attributes table | both |
| change | ui (small blue pill) | after the owner name | both |
| Model | ui | table | both |
| Symbol | ui | table | both |
| Backdrop | ui | table | both |
| Availability | ui | table | both |
| 14,500/15,000 issued | ui format (numbers are server data) | Availability value | both |
| rolling values seen: Silver Symbol, Boom Fists, Star, Coral Red, Highland Valor, Sun, Caramel, Amber, Buffalo, Fire, Cappuccino, Steel Chin, Trophy, Desert Sand, Silver Blue 2%, Stealth Hood 1%, Clover 1%, Strawberry 4%, Coin, Sparks 3%, Planet 5%, Fleur-de-lis 4%, Summer Vibes 5%, Hat Pyramid 4%, Radar, Pixel, Rosewood (with blurred % badges) | server data (gift attribute names) | slot-machine rows, motion-blurred | both |
| OK | ui | card button after the spinner | both |
| Papakha | server data (gift name) | result card title | both |
| Collectible #2893 | ui format + number | result card subtitle | both |
| Stealth Hood 1% / Clover 1% / Silver Blue 1% | server data + % | final table values | both |
| Profile / Name | ui (segmented control) | appearance screen top bar | both |
| USE A GIFT | ui (section header, caps) | appearance screen | both |
| My Gifts | ui (chip) | "USE A GIFT" chip row | both |
| Snoop Dogg | content (collection name) | "USE A GIFT" chip 2 and Jennifer's chip 2 | both |
| Swag Bag | content (collection name) | "USE A GIFT" chip 3 | both |
| Snc… (truncated) | content | "USE A GIFT" chip 4 (cigar icon) | both |
| Jennifer Brown | content (name) | Jennifer nav title | both |
| 60 gifts | ui plural format | Jennifer subtitle | iOS |
| 30 gifts | ui plural format | Jennifer subtitle | Android |
| Pepe | content (collection) | Jennifer chip 3 | both |
| Indigo | content (collection) | Jennifer chip 4 | both |
| + Add Collection | ui | Jennifer chip row end | both |
| 1 of 600K, 1 of 240K, 1 of 120K, 1 of 24K, 1 of 12K | ui format | Snoop Dogg collection tiles | both |
| 1 of 3K ×3 | ui format | Pepe collection tiles | both |
| 1 of 35K, 1 of 35K, 1 of 90K, 1 of 50K, 1 of 5K, 1 of 100K | ui format | Indigo collection tiles | both |
| Neko Helmet | server data (gift name) | resale sheet title | both |
| 1,297 for resale | ui format + number | resale subtitle | iOS |
| 1,318 for resale | ui format + number | resale subtitle | Android |
| Balance / ⭐ 91,531 | ui + account data | resale sheet top-right | iOS only |
| (× close button) | ui icon | resale sheet top-left | iOS |
| Price / Model / Backdrop / Symbol (with sort/updown chevrons) | ui (filter chips) | resale sheet | both |
| #3164 ★3,638 · #8669 ★3,713 · #13951 ★3,713 · #4604 ★3,724 · #14126 ★3,724 · #5545 ★3,937 · #8402 ★3,937 · #12332 ★4,043 · #3587 ★4,244 · #5504 ★4,244 · #9125 ★4,255 · #4544 ★4,256 · #4598 ★4,256 · #6278 ★4,256 · #6524 ★4,256 · #8346 ★4,256 · #8962 ★4,256 · #9158 ★4,256 | server data (number ribbon top-right in a font with slashed zero "Ø" — do not misread as 8; price pill bottom; TON diamond icon top-left) | resale grid tiles in order | both |
| Text inside sticker art: "XXIX" (pedestal), "MEME" (bag), "DOGGYSTYLE" (record), "SNOOP DOGG" (car stand), "You're the best" (notebook), "SMOKE" (perfume), "PAPAKHA" (rug on one model), "MMA" (boxing gloves on the Papakha preview model) | asset artwork (not localizable) | gift stickers | both |

## 5. Assets

| type | description | animated? | where used | platform | bundled vs custom |
|---|---|---|---|---|---|
| avatar | Ron Walters: photo of a young man with short dark hair, stubble, dark high-collar jacket/scarf, teal-cyan studio lighting with magenta rim light; circular | no | expanded header, preview card, Owner row (small) | both | custom content (photo needed) |
| avatar | Jennifer Brown: not visible in the clip (only her Gifts tab is shown) | – | – | both | custom (only the name needed) |
| gift (collectible, upgraded) | White fur hat on a marble pedestal with gold laurel, "XXIX", navy backdrop with crown pattern. Ron's emoji status and the selected tile on the appearance screen. Name not visible (looks like a "Papakha"-family or trophy model). | yes (TGS) | status emoji, Gifts tab icon, Ron grid r1c1, USE A GIFT tile 1 | both | Telegram server gift (needs offline copy: model TGS + pattern + backdrop) |
| gift | Plush Pepe, black/grey model, purple backdrop with sparkle pattern | yes | pinned in header, Ron r1c2, USE A GIFT tile 3, emoji status after tap | both | server gift |
| gift | Purple cap with Telegram paper-plane logo (Durov's Cap-like), green backdrop with leaf pattern | yes | pinned in header, Ron r1c3, USE A GIFT tile 2, emoji status after tap | both | server gift |
| gift | Golden Spartan helmet, steel-blue backdrop | yes | Ron r2c1 | both | server |
| gift | Black handbag with "MEME" graffiti and Pepe, rust-red backdrop | yes | Ron r2c2 | both | server |
| gift | Silver/crystal glove hand sign, cyan backdrop | yes | header pinned, Ron r2c3 | both | server |
| gift (plain, not upgraded) | Chibi muscular man with cape; dog with cap & shades in red jersey; white fur hat (Papakha base) | yes | Ron r3 (white tiles, blue ribbon) | both | server |
| gift | Black notebook + pen (teal), golden scroll/cigar (pink), golden apple/peach (purple) | yes | Ron r4 | both | server |
| gift (pinned) | Green holly bow with red berries, silver wristwatch, plus cap, glove, Pepe | yes | orbiting the avatar in the expanded header | both | server |
| gift model | Papakha upgrade preview (white fur hat with black "MMA" boxing gloves) and ~15 random model variants in the carousel (e.g. fur hat on a rug with tea cup and plate); final "Stealth Hood" (fur hat + black scarf) | yes | upgrade card | both | server (upgrade preview data) |
| backdrop + pattern | Blue with hooded-head/helmet-glyph pattern (preview), cycling backdrops (purple/paws, gold/crowns, green/stars, teal, beige, pink, grey), final Silver Blue + Clover pattern | static colour + pattern glyphs | upgrade card header | both | server |
| backdrop + pattern | navy/crowns, green/leaves, purple/sparkles | – | appearance preview card | both | server (from worn gift) |
| gift (Snoop Dogg collection) | pink dog with flower crown & star shirt (purple); cup of cash (olive); "DOGGYSTYLE" record with cigar (green); lowrider on "SNOOP DOGG" stand (maroon); hand with green slime sign (pink) | yes | Jennifer grid | both | server |
| gift (Pepe collection) | Plush Pepe blue (purple bg), gold (teal bg), pink glitter (brown bg) | yes | Jennifer grid | both | server |
| gift (Indigo collection) | holographic ring box, world-map handbag, rainbow cigar, "You're the best" notebook, green winged cap, "SMOKE" perfume, all on indigo backdrop | yes | Jennifer grid | both | server |
| gift (resale) | Neko Helmet (cat-ear motorcycle helmet), 18 variants with different colours/backdrops | yes (shine) | resale sheet | both | server marketplace data |
| custom emoji / icons | collection chip icons (purple electric skull, Pepe, blue book, Snoop dog, Swag Bag, cigar, Indigo figure) = first gift of each collection; Gifts tab icons = 3 pinned gifts. iOS Jennifer: brown handbag, blue Pepe, propeller cap; Android Jennifer: purple plum/orb, purple perfume bottle, rose under a glass dome | small renders of gift stickers | chips/tabs | both | derived from gifts |
| emoji | 🇦🇹 flag | no | location row | iOS | Apple emoji |
| map | location map thumbnail (dark map, red pin, street "…ELGASSE", "PARKRING", "STATTE…") | no | info card | both | app-generated (needs offline tile/snapshot) |
| music | profile music track "Swan Lake, OP 20, Act II No. 13" by "Orchestra" | no (audio not heard) | music bar | both | custom content (audio file metadata) |
| icons | QR icon, filter icon (iOS nav), diamond, transfer arrows, gavel, upgrade double-chevron, star (Telegram Stars), TON diamond, ×, ←, ⋮, gift icon (Android button), ♫ | no | various | both | app bundled |
| effect | confetti (blue, green, orange, pink circles and streamers) | yes | upgrade result | both | app bundled |
| rating badge | hexagon with "5" | no | before "online" | both | app UI + account data |

## 6. Loop

- iOS seam 0.984 (not clean): first and last frames show the same screen (expanded Ron profile, identical content), but the last frame (1139) is ~1 px off in scale/position after the AE scale-up of rows 31–32. Android seam 0.366 (clean).
- The scenario returns to its start by a montage cut (the resale sheet dismisses onto the opening profile), not by undoing the changes. Inside the story, the emoji status (pedestal hat → cap → Pepe) and the backdrop (navy → green → purple) are changed and never changed back on screen, and the Papakha upgrade is never undone.
- For the remake to loop: the final state must be the expanded own profile at scroll offset 0, header backdrop navy/crowns, emoji status = pedestal-hat gift, same pinned gifts, no sheet. Options: (a) keep the montage approach: record the start profile segment separately and end on a cut/transition back to it (as the original does), with ≥10 static frames at start and end and the end frame pixel-identical to frame 0 (render the last ~10 frames from the same still); (b) in-app: after the resale sheet, dismiss it to Ron's profile with the status/backdrop restored (seed so that the appearance screen's last tap selects the pedestal hat again, or reset state off-camera before the final segment). Stickers must be frozen (or at the same frame) at frame 0 and 1139: the original has motion 0.0 at 0–30 (stickers not playing).

## 7. iOS vs Android

- Status bar: iOS shows "9:41", DI, signal/Wi-Fi/battery; Android shows none (the camera punch-hole appears only during the avatar morph).
- Profile header buttons: iOS round back + "+" + "Edit"; Android "←" + "⋮".
- Info section: iOS inset card with label above value ("anonymous number", "username", "location", blue values, QR icon on username, 🇦🇹 flag); Android "Info" header, value above label ("@ron / Username", "+888 992 911 / Anonymous number", "Vienna, Austria / Location"), different row order (username first), no QR icon, no flag.
- Collapsed bar: iOS centred title + "Back" + filter icon; Android left-aligned title + "←" + "⋮".
- "Send Gifts to Friends": iOS saturated-blue pill; Android light-blue rounded rectangle with a gift icon.
- Upgrade card: iOS inset card (≈10 px margins, all corners rounded); Android full width, top corners rounded. The buttons follow the same split: iOS pill, Android flat rectangle in lighter blue. The feature texts wrap at different words.
- Appearance screen: iOS preview card with margins + "Back" + segmented control with blue-tinted "Profile"; Android full-bleed header, white "Profile" pill.
- Jennifer subtitle: iOS "60 gifts", Android "30 gifts"; Gifts-tab icons differ (iOS: handbag, blue Pepe, propeller cap; Android: purple plum/orb, perfume bottle, rose under glass dome). Collection chips sit at y≈304 (iOS) vs y≈282 (Android).
- Resale sheet: iOS "1,297 for resale" + "Balance ⭐ 91,531" + "×"; Android "1,318 for resale", "←", "⋮", no balance.
- Timing, order, tap positions, and length are identical (same edit timeline).

## 8. Old-design elements

- iOS: collapsed nav bar is the classic flat iOS bar ("< Back" text, hairline). Current Telegram iOS on iOS 26 uses Liquid-Glass round buttons and glass nav and tab bars, so this will differ. The expanded header buttons already look glass-like, but whether they match the current build is unknown.
- iOS "Upgrade Gift" as a centred inset card: the current app presents gift upgrades as a sheet. The exact current layout (header art, feature icons, button "Upgrade" with price/free) is unknown until it is recorded; feature texts may have changed.
- The gift-info table style (Owner/Model/Symbol/Backdrop/Availability with "change" pill and % pills) may have changed in current versions (e.g. extra rows like "Value" or "Status"). Unknown.
- Resale sheet: current marketplace UI may differ (filter chips, sort options, prices in Stars/TON toggle, Balance placement). Unknown.
- Profile tab names "Posts / Archived Posts" and gifts-tab collections: current order/naming may differ (e.g. Gifts tab position, "All Gifts" chip style).
- Android: flat light-blue buttons (#5DA9E8-like) and the old action bar; current Android uses newer button styles (rounded, more saturated) and possibly a new profile header. The Android profile in the original has no status bar; the requirement now is a standard status bar.
- The card-stack sheet effect on Android is an edit effect, not native; the remake should use the native Android bottom sheet.
- The "Send Gifts to Friends" morphing-button animation and the montage transitions (slide-from-left, zoom-into-card, card-drops-away) are After-Effects edits, not app animations. They will be absent unless reproduced in the app or edited in post.
- The "5" rating badge, profile music bar and pinned-gifts-around-avatar exist in current builds (2025+); their exact visuals in the current builds are unknown.

## 9. Demo-mode requirements

Seed offline (both apps):
- Own account "Ron Walters" (Premium; username @ron; anonymous number +888 992 911; location "Vienna, Austria" with map preview; profile music "Swan Lake, OP 20, Act II No. 13 - Orchestra"; rating level 5; online status; avatar photo).
- Ron is wearing the pedestal-hat collectible: emoji status = that gift, profile colour/backdrop navy with crown pattern. Pinned gifts on the profile: purple cap, glove, holly bow, watch, Plush Pepe (+ the pedestal hat), and 3 gift icons on the Gifts tab.
- Ron's saved gifts: 30 total, the first 12 in the exact order of Section 4/5, including the plain (non-upgraded) Papakha (1 of 15K) that is upgradable. Collections: "Electric Purple", "Plush Pepe", "In…" (4th name unknown).
- Upgrade flow offline: Papakha upgrade preview (models/backdrops/symbols for the carousel); upgrade result fixed to Papakha "Collectible #2893", Model "Stealth Hood 1%", Symbol "Clover 1%", Backdrop "Silver Blue 1%", Availability "14,500/15,000 issued", Owner Ron Walters. The upgrade must succeed without network (a stubbed payment/upgrade).
- Appearance screen: "USE A GIFT" list with chips "My Gifts", "Snoop Dogg", "Swag Bag", "Sn…"; tiles pedestal hat (selected), cap, Pepe, …. Wearing a gift must work offline (changes the preview backdrop and emoji status with the fly animation).
- Contact "Jennifer Brown" with Gifts tab: collections "Snoop Dogg" (5 gifts), "Pepe" (3), "Indigo" (6), plus "+ Add Collection" (should not appear for another user in the real app; it suggests the original used an own-profile view; flag for review). Total "60 gifts" (iOS) / "30 gifts" (Android). Pick one value for both platforms.
- Resale marketplace for "Neko Helmet": count (1,297/1,318: pick one), balance ⭐ 91,531, ≥24 listings with numbers/prices from Section 4, all models/backdrops/patterns cached.
- Server-config gates: gifts/upgrades/resale/collections enabled, Stars balance, TON price display.
- All gift TGS stickers, backdrops, patterns, and the map image must be cached locally.

Scripted interactions (60 fps, timings from Section 3):
- 0–30 hold; 31–179 programmatic scroll to the gifts grid (ease-in-out, ~2.5 s); tap Papakha (down 160, up 181); open the upgrade screen; tap Upgrade (down 218, up 240); upgrade animation ~240–396 (app-native timing; must land at ~6.6 s), hold to 478.
- Navigate to the appearance screen (~479–495); tap cap (down 515, up 540); tap Pepe (down 580, up 600); hold to 699.
- Open Jennifer's Gifts tab (700–720); tap "Pepe" chip (down 712, up 735); tap "Indigo" chip (down 796, up 825); hold to 881.
- Open the Neko Helmet resale sheet (card-stack pre-roll 882–894, sheet slide 895–915); hold; scroll the grid 1033–1110; dismiss to the start screen (1111–1128); hold 1129–1139.
- Tap indicators must be rendered (disc on press, ring on release) at the coordinates listed; screen recorded at 402 pt width; final output 780 × 1170.

## 10. Localization

UI strings (from the language pack): Back, Edit, online, anonymous number, username, location, Info, Username, Anonymous number, Location, Gifts, Posts, Archived Posts, All Gifts, "%d gifts" (plural: 30/60), "1 of %s" (with K-abbreviation), Send Gifts to Friends, Upgrade Gift, Unique, "Get a unique number, model, backdrop and symbol for your gift.", Transferable, "Send your upgraded gift to any of your friends on Telegram.", Tradable, "Sell or auction your gift on third-party NFT marketplaces.", Upgrade, Owner, change, Model, Symbol, Backdrop, Availability, "%1$s/%2$s issued", OK, "Collectible #%d", Profile, Name, USE A GIFT, My Gifts, + Add Collection, "%s for resale", Balance, Price, number formatting (14,500 · 91,531 · 3,638) per locale.

Content strings (need a per-language translation or decision): Ron Walters, Jennifer Brown, @ron (keep), +888 992 911 (keep), Vienna, Austria, "Swan Lake, OP 20, Act II No. 13" / "Orchestra", collection names (Electric Purple, Plush Pepe, In…, Snoop Dogg, Swag Bag, Sn…, Pepe, Indigo).

Server data (normally English-only; decide whether to keep): gift names Papakha, Neko Helmet; attribute names Stealth Hood, Clover, Silver Blue and all rolling values.

Length/timing notes: "Send Gifts to Friends" must fit the pill (long in DE/RU/UK/IT); the "Upgrade Gift" feature texts wrap to 2 lines in EN and may wrap to 3 lines in DE/RU, which pushes the button down. "Archived Posts" tab and collection chips may overflow: the chip row is horizontally scrolled to bring "Pepe"/"Indigo" into view, so the scroll distance per tap changes with label width. "%d gifts" plural forms. "Profile/Name" segmented widths. Number separators (14 500, 91.531) change widths in table cells.

## 11. Verification

Independent check against the frames, motion.csv, seam.txt and ffprobe of both originals.

**Checked**
- ffprobe: both 720 × 1070, h264 yuv420p bt709, ~4.0 Mb/s, 60/1 fps, 1140 frames, 19.000 s. Keyframes every 60 frames (iOS 0, 60, … 1080; Android 0 … 840, then 899, 959, 1019, 1079, 1139). Seam: iOS 0.984, Android 0.366 (as stated). A difference image of the iOS last vs first frame shows edges over the whole frame, status bar included, so the mismatch is a global sub-pixel scale/position offset, as described in Section 6.
- Motion onsets (value > 0.3 after ≥ 10 quiet frames; frame = csv line + 1). iOS: 32, 235, 518, 577, 660, 701, 767, 882. Android: 33, 220, 518, 577, 701, 767, 882, 1139.
  - 32/33 → row 2 (31). 220/235 → rows 8/9 (both clips ramp from 219; the iOS threshold crossing falls at 235, just before the 240 release). 518 → row 15 (515). 577 → row 18 (580). 701 → row 21 (700).
  - 660 (iOS, single frame) and 1139 (Android, single frame): encoder keyframes, not content. Now noted in rows 20 and 29–32.
  - 767: no row explained it before. The three Pepe stickers start playing (layout is static). Now added to row 24.
  - 882: no row explained it before (13 frames before row 28). The screen starts scaling down and its corners round over black before the sheet slides up at 895. Row 28 now starts at 882 on both platforms, and row 27 ends at 881.
  - Rows with no motion of their own: the finger-down at 160 sits inside the scroll motion; 712 sits inside the slide. Both are visible on the frames (disc at frame 174, ring at frames 720 and 750), so they are kept.
- Strings, compared verbatim on native frames 0, 66, 114, 174, 210, 300, 456, 510, 690, 720, 750, 786, 888, 960, 1050, 1104 and 1116 (both platforms). All profile, info-card, tab, chip, grid-ribbon, Upgrade Gift feature text (wrap points included), attribute table, appearance, Jennifer, collection-tile and resale header/filter strings match. Exceptions are listed below.
- Region (top), status bar (iOS 9:41 with DI and black/white glyph switching; Android none, with the punch-hole dot visible at frame 66), light theme: confirmed.
- iOS vs Android differences spot-checked: header buttons, Info layout and order, collapsed bar alignment, button style (pill vs flat light-blue with gift icon), card margins, appearance-screen layout, 60 vs 30 gifts, 1,297 vs 1,318 for resale, Balance on iOS only. All confirmed.

**Wrong → corrected**
1. Resale ribbon numbers misread (the font draws zero as a slashed Ø): "#4684" → **#4604**, "#8482" → **#8402**, "#5584" → **#5504** (Section 4, and in the structured summary). A note on the slashed zero was added.
2. Papakha upgrade-preview model: it is not "fur hat with dark headphones" but a **white fur hat with black "MMA" boxing gloves**. The preview pattern is hooded-head/helmet glyphs with a sparkle, not gems. Rows 7 and 5, the asset table and the sticker-text list were fixed.
3. Row 28 start 895 → **882** (card-stack pre-roll), and row 27 end → 881. This applies to both platforms and to Section 9.
4. Unexplained onset 767 → explained as the Pepe stickers starting to play (row 24). Keyframe blips at 660 (iOS) and 1139 (Android) are documented.
5. Jennifer's profile tab order was omitted. It is **Posts / Archived Posts / Gifts**, with Gifts last and selected, unlike Ron's. Added to rows 22 and 22–27 and to the string table.
6. Android chip-tap y was 290; measured **≈282** (iOS ≈304).
7. Jennifer's Gifts-tab icons: iOS handbag, blue Pepe, propeller cap; Android purple plum/orb, perfume bottle, rose under a glass dome. The earlier descriptions ("rocket", "figure") were wrong.
8. Structured summary only: the beat at frame 179 ("scroll comes to rest") is listed before the 160 tap. The order should be by frame (160 before 179). The truncated USE A GIFT chip 4 reads "Snc…" on screen (it is "Snoop…" clipped). Section 4 has it correctly.

**Not changed / open**
- The 4th Ron collection name ("In…") and the 4th USE A GIFT chip stay truncated in every frame, so their full names are unknown.
- The model of the pedestal-hat collectible (emoji status) is still unnamed. Its name is never visible.
