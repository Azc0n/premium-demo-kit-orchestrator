# saved_tags — storyboard (Telegram Premium paywall demo: "Tags in Saved Messages")

Sources: `premium_promo_videos/ios/saved_tags.mp4`, `premium_promo_videos/android/saved_tags.mp4`.
Frame numbers are SOURCE frame indices at 60 fps (frame N = N/60 s). Motion onsets come from motion.csv (line k of the csv = change between frame k and k+1, i.e. it is attributed to frame k+1 here).

## 1. Summary

The clip demonstrates **tags in Saved Messages**. The viewer starts on the chat list, opens **Saved Messages**, which already holds several messages tagged with emoji tags (some named, e.g. "🏆 Goals", "📚 Study"). They long-press the newest message ("Anniversary tomorrow. Buy gift, not just plant!"). The context menu opens with the tag picker header "You can add a tag to the message". They pick ✅, and the emoji flies into the bubble as a green tag chip. Next they tap the tag-search button in the header. The header turns into a search field with a horizontal row of tag chips, each showing an emoji, an optional name and a count. The row auto-scrolls left. They tap "✈️ Travel 4", which filters to a travel post from "Rwanda Awaits", then "🛍 5", which filters to shopping/packing-list messages. Finally the chat pops back to the chat list, which is the starting state. What the viewer should notice: (1) adding a tag takes one tap from the message menu, (2) tags show on bubbles as coloured emoji chips with optional names, (3) the chip row with counts lets you filter Saved Messages by tag instantly.

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 1178 × 1752 (≈ 393 × 584 pt at @3x; the width is 1 px short of 1179) |
| duration | 10.0167 s (601 frames, 0–600) |
| fps | 60 |
| region | TOP of the phone screen (status bar → nav bar → content); confirms the placement fact |
| status bar | visible. Shows "9:41" on the left; full cellular bars, Wi-Fi and a full black battery on the right; dark glyphs. Present in every frame |
| theme | light (Day). White/light grey bars, green gradient chat wallpaper, light-green outgoing bubbles |
| seam (first vs last) | 1.288 |
| loop clean | no, almost. Frame 600 is still the last eased frame of the back (pop) transition; frames 597/599/600 vs frame 0 = 6.5 / 1.68 / 1.29. The content (chat list) is identical, so the visible jump is about one frame of settle |

### Android
| property | value |
|---|---|
| pixel size | 720 × 1074 (≈ 360 × 537 dp at 2.0x) |
| duration | 10.0167 s (601 frames, 0–600) |
| fps | 60 |
| region | TOP of the phone screen (status-bar band → action bar → content); confirms the placement fact |
| status bar | The band (~50 px ≈ 25 dp) is visible but **empty**: no clock, no icons. It is blue (#5A7FA3-ish, same as the action bar) in chat list/chat and white in search mode. Not a standard status bar |
| theme | light, classic blue theme. Blue action bar, white list, green gradient wallpaper, light-green outgoing bubbles |
| seam | 0.321 |
| loop clean | yes (≤ 0.5). Frame 599 vs frame 0 = 1.17, and frame 600 ≈ frame 0 |

Timing of the two platforms is identical to within ±1–2 frames (same scenario, same take timing).

## 3. Timeline

Tap indicator, used on both platforms: a semi-transparent light-blue ring (≈ #8EC5F5 at ~40–60 % opacity). It fades in large and thin (outer diameter ≈ 100 pt), shrinks and thickens to a ~60 pt donut by the moment of the action, stays ~10–15 frames after the action, then fades out. It is not a tap highlight drawn by the app.
Periodic motion spikes of 0.2–0.4 at frames 120, 180, 240, 300, 360, 420, 480 and 540 are encoder keyframe (GOP) artifacts, not content.

### iOS
| # | start | time (s) | end | dur (fr) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 37 | 38 | Static hold on chat list (Edit / "3 stories" / compose; Search bar; chats) | no | nothing |
| 2 | 38 (ring faintly visible from ~36) | 0.633 | 60 | 23 | Tap on the "Saved Messages" row (ring centred over the preview text "…tomorrow. Buy…", x≈185 pt, y≈240 pt) | yes: ring on the Saved Messages row | tap ring only (row gets no highlight) |
| 3 | 61 | 1.017 | 90 | 30 | Push transition: chat slides in from the right over the chat list; the list parallaxes left and dims. Nav bar cross-fades to "‹ 23   Saved Messages   [tag-search icon]". The chat opens scrolled to the bottom | ring stays and fades over the row position (~61–72) | chat screen, chat list, nav bar items, back badge "23", ring |
| 4 | ~82 (faint at 82, clear at 84) | 1.37 | 120 | ~40 | Long-press on the last outgoing bubble "Anniversary tomorrow. Buy gift, not just plant!" (ring at bubble bottom-centre, ≈ x 255 pt, y 538 pt). The bubble shows date "Feb, 9:41" (the leading "1 " is clipped) | yes: ring on the last outgoing bubble (hold ≈ 40 frames) | ring only |
| 5 | 121 | 2.017 | 139 | 19 | Context menu opens. Background blurs and whitens. The bubble lifts to the upper middle (y≈195–250 pt). The tag panel ("You can add a tag to the message" + emoji row ❤️ ⭐ ✅ 💬 💡 ✍️ 🗂 + expand chevron) scales in above the bubble with a thought-bubble tail. The action menu (Reply, Copy, Edit, Pin, Forward, Delete, Select) expands below | ring persists (now over "Select") then fades (~135) | blur/background, bubble position, tag panel scale-in, emoji pop-in, menu expand, ring |
| 6 | 140 | 2.333 | 187 | 48 | Menu open, hold. Emoji in the tag panel play their animated-reaction animations (💡 flickers yellow↔grey, ✅ and ✍️ animate) | no | animated emoji in the tag panel |
| 7 | 188 (ring faint at 188, clear by 190) | 3.133 | 210 | 23 | Tap on ✅ (3rd emoji in the tag panel, x≈143 pt, y≈166 pt) | yes: ring on ✅ in the tag panel | ring, animated emoji |
| 8 | 211 | 3.517 | 229 | 19 | Tag applied and menu dismissed. A large ✅ flies from the panel down into the bubble's new tag slot. The menu shrinks/fades toward the bubble. Blur fades out. The bubble returns to the bottom and grows by one line, now showing a green "✅" tag chip and date "1 Feb, 9:41". The list shifts up ≈ 33 pt | ring fades out at the ✅ position (~211–222) | flying ✅, menu, panel, blur, bubble height, list offset |
| 9 | 230 | 3.833 | 247 | 18 | Static hold on chat with the new tag | no | nothing (tiny settle) |
| 10 | 248 (ring faint from ~246) | 4.133 | 271 | 24 | Tap on the tag-search icon (magnifier + tag) at the right of the nav bar (x≈360 pt, y≈82 pt) | yes: ring on the nav-bar tag-search icon | ring |
| 11 | 272 | 4.533 | 280 | 9 | Search mode opens. Title/back fade out. A search field "🔍 Search" + "Cancel" slides/fades in at the nav-bar position. Below it a row of tag chips appears; the header grows ≈ 45 pt and the chat moves down under it | ring fades at the Cancel position (~276–285) | nav bar contents, search field, Cancel, chip row, chat offset |
| 12 | 281 | 4.683 | 299 | 19 | Static hold in search mode; chips start "⭐ 9, 🎓 9, 🔑 Passwords 9, 💼 8, ✅ 8, ✍️ 7…" | no | nothing |
| 13 | 300 | 5.000 | 360 | 61 | Chip row scrolls horizontally to the left (ease-in-out, fastest ≈ 307–326) by ≈ 410 pt, until "⏰ 6" is the first chip and "💸" is clipped at the right | no (scroll without indicator) | chip row |
| 14 | 361 | 6.017 | 367 | 7 | Static | no | nothing |
| 15 | 368 | 6.133 | 390 | 23 | Tap on the "✈️ Travel 4" chip (x≈255 pt, y≈122 pt) | yes: ring on "Travel 4" chip | ring |
| 16 | 391 | 6.517 | 409 | 19 | Filter "Travel" applied. "Travel 4" chip turns solid blue with white text. A "✈️•" tag token appears inside the search field before "Search". Chat content cross-fades (391–400) to the filtered result: the "Rwanda Awaits" photo post. It appears slightly smaller and settles to full size 401–409 | ring fades at the chip (~391–405) | chip fill, search token, content cross-fade, result bubble scale |
| 17 | 410 | 6.833 | 457 | 48 | Static hold on the Travel result | no | nothing |
| 18 | 458 (ring ~457) | 7.633 | 480 | 23 | Tap on the "🛍 5" chip (x≈95 pt, y≈122 pt) | yes: ring on the shopping-bags chip | ring |
| 19 | 481 | 8.017 | 499 | 19 | Filter "🛍" applied: 🛍 chip turns blue and Travel turns grey; the token in the search field changes to 🛍. Content cross-fades (481–490) to the shopping results and settles (492–499) | ring fades (~481–495) | chips, token, content cross-fade/scale |
| 20 | 500 | 8.333 | 570 | 71 | Static hold on the 🛍 results (packing list, "Wife" forward, Grocery list) | no | nothing |
| 21 | 571 | 9.517 | 600 | 30 | Back/pop transition: the chat (still in search mode with chip row) slides off to the right; the chat list slides in from the left parallax and un-dims; the chat-list nav (Edit / 3 stories / compose / Search) cross-fades in. Ends ≈1 frame before full rest | no tap indicator (no back-button tap or swipe is shown) | whole screen |

### Android
| # | start | time (s) | end | dur (fr) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 37 | 38 | Static hold on chat list (≡ "Telegram" 🔍 action bar; chats Saved Messages … Mark) | no | nothing |
| 2 | 38 (~36) | 0.633 | 60 | 23 | Tap on the "Saved Messages" row (ring over "…tomorrow. Buy…", x≈185 dp, y≈330 px/≈165 dp) | yes: ring on Saved Messages row | ring (no ripple visible) |
| 3 | 61 | 1.017 | 90 | 30 | Push: chat slides in from the right over the list (list parallax + dim). Action bar becomes "← [bookmark avatar] Saved Messages [tag-search] ⋮" | ring fades (~61–72) | chat, list, action bar, ring |
| 4 | 98 (faint at 98, clear at 100) | 1.633 | 121 | 24 | Long-press on the last outgoing bubble (ring at bubble lower-middle, ≈ x 300 px, y 965 px) | yes: ring on last outgoing bubble | ring |
| 5 | 122 | 2.033 | 140 | 19 | Context menu opens. The screen is dimmed (grey overlay, no blur) and the bubble stays in place. The tag panel ("You can add a tag to the message" + ❤️ ⭐ ✅ 💬 💡 ✍️ 🗂 ⌄) appears at y≈335–460 px with a tail toward the menu. Below it a white popup menu (Reply, Copy, Forward, Pin, Delete) with icons on the left | ring persists and fades (~122–135) | dim overlay, panel scale-in, emoji pop-in, menu expand |
| 6 | 141 | 2.350 | 187 | 47 | Hold; tag-panel emoji animate | no | animated emoji |
| 7 | 188 | 3.133 | 210 | 23 | Tap on ✅ in the tag panel (≈ x 238 px, y 405 px) | yes: ring on ✅ | ring, emoji |
| 8 | 211 | 3.517 | 229 | 19 | Tag applied: ✅ flies to the bubble; panel and menu fade out; dim fades. The bubble grows with a green ✅ chip and "1 Feb, 9:41"; the list shifts up | ring fades | flying ✅, menu/panel, dim, bubble, list |
| 9 | 230 | 3.833 | 247 | 18 | Static hold | no | nothing |
| 10 | 248 | 4.133 | 270 | 23 | Tap on the tag-search icon in the action bar (≈ x 605 px, y 98 px) | yes: ring on tag-search icon | ring |
| 11 | 271 | 4.517 | 280 | 10 | Search mode: the action bar turns white with "←  Search"; the chip row appears below; the status-bar band turns white; the content moves down | ring fades | action bar colour/contents, chip row, content offset |
| 12 | 281 | 4.683 | 299 | 19 | Static hold (chips ⭐ 9, 🎓 9, 🔑 Passwords 9, 💼 8, ✅ 8, ✍️ …) | no | nothing |
| 13 | 300 | 5.000 | 360 | 61 | Chip row auto-scrolls left (≈ 350 dp) until "⏰ 6" is first | no | chip row |
| 14 | 361 | 6.017 | 367 | 7 | Static | no | nothing |
| 15 | 368 | 6.133 | 390 | 23 | Tap on the "✈️ Travel 4" chip (≈ x 470 px, y 178 px) | yes: ring on Travel chip | ring |
| 16 | 391 | 6.517 | 409 | 19 | Travel filter: chip turns light blue with white text; "✈️•" token appears before "Search"; content cross-fades to the Rwanda post and settles | ring fades | chip, token, content |
| 17 | 410 | 6.833 | 457 | 48 | Static hold | no | nothing |
| 18 | 458 | 7.633 | 480 | 23 | Tap on the "🛍 5" chip (≈ x 160 px, y 178 px) | yes: ring on 🛍 chip | ring |
| 19 | 481 | 8.017 | 499 | 19 | 🛍 filter: chip states swap, token changes, content cross-fades to the shopping results | ring fades | chips, token, content |
| 20 | 500 | 8.333 | 570 | 71 | Static hold | no | nothing |
| 21 | 571 | 9.517 | 600 | 30 | Back transition: chat slides out to the right and the chat list returns; ends at rest (frame 600 ≈ frame 0) | no | whole screen |

## 4. Screens & UI

Screen order (both platforms): Chat list → Saved Messages chat (message view) → message context menu with tag panel → chat with new tag → Saved Messages tag search (chip row) → filtered "Travel" → filtered "🛍" → chat list.

### 4.1 Chat list
| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui (status bar) | status bar left | iOS |
| Edit | ui | nav bar left | iOS |
| 3 stories | ui | nav bar title, right of 3 overlapping story avatars | iOS |
| Search | ui | search bar placeholder (with magnifier) | iOS |
| Telegram | ui | action bar title (≡ left, 🔍 right) | Android |
| Saved Messages | ui (chat title) | row 1 title (blue bookmark avatar) | both |
| Anniversary tomorrow. Buy gift, not just plant! | content | row 1 preview (2 lines: "…not just" / "plant!") | both |
| 9:41 | content (time) | row 1, with green ✓✓ (read) | both |
| NY24 Party | content | row 2 title (group) | both |
| Jennie | content | row 2 sender | both |
| 10 Photos | ui+content ("%@ Photos" with 3 thumbnails) | row 2 preview | both |
| 9:40 | content | row 2 time | both |
| 2 | content (unread badge) | row 2 badge, blue | both |
| Sarah | content | row 3 title (avatar has unseen-story ring, blue/green) | both |
| Did anyone watch the latest keynote? | content | row 3 preview | both |
| 9:35 | content | row 3 time | both |
| Jessica | content | row 4 title | both |
| I hope you're enjoying your day as much as I am. | content | row 4 preview (2 lines) | both |
| 9:30 | content | row 4 time | both |
| Foodie Friends | content | row 5 title (group) | both |
| Ryan | content | row 5 sender | both |
| Anyone know a good vegan restaurant... | content (truncated with ellipsis by layout) | row 5 preview | both |
| 9:40 | content | row 5 time | both |
| 7 | content (unread badge) | row 5 badge | both |
| David | content | row 6 title | both |
| Photo | ui ("Photo" media label, with thumbnail) | row 6 preview | both |
| 9:21 | content | row 6 time | both |
| Mark | content | row 7 title (partially visible) | Android |
| Mind if I invite my friend? | content | row 7 preview (cut off at bottom) | Android |
| 9:20 | content | row 7 time | Android |

### 4.2 Saved Messages chat (message view, scrolled to the bottom)
| text | kind | where | platform |
|---|---|---|---|
| 23 | content (total unread counter) | blue badge on the back button "‹" | iOS |
| Saved Messages | ui | nav title (iOS centred; Android with bookmark avatar left of the title) | both |
| (tag-search icon: magnifier + tag) | ui icon | nav bar right (iOS); before ⋮ (Android) | both |
| ⋮ | ui icon | action bar right | Android |
| sets of 10 reps. | content | msg 1 (incoming forward, white bubble) top visible line; earlier lines are off-screen and **not readable** | both |
| 3. **Bent Over Barbell Row** (Back, Biceps): 3 sets of 10 reps. | content (numbered list, bold entity) | msg 1 | both |
| 4. **Shoulder Press** (Shoulders): 3 sets of 10 reps. | content | msg 1 | both |
| 5. **Plank** (Core): 3 sets, hold for 30 seconds each. | content | msg 1 | both |
| 🏆 Goals | content (tag with name) | msg 1 tag chip, blue | both |
| ❗ | content (tag without name) | msg 1 tag chip, blue | both |
| 1 Feb, 8:00 | content (date) | msg 1 time | both |
| Study underwater to enhance focus and escape distractions. | content | msg 2 (outgoing, green) | both |
| 💡 | content (tag) | msg 2 chip, green | both |
| 📚 Study | content (tag with name) | msg 2 chip, green | both |
| 1 Feb, 8:25 ✓✓ | content | msg 2 time | both |
| Life Goals | content (forward source name, green) | msg 3 header | both |
| Become a millionaire. Plan: Win lottery. Backup Plan: Become a billionaire. | content | msg 3 (incoming forward) | both |
| ✍️ | content (tag) | msg 3 chip, blue | both |
| 1 Feb, 9:41 | content | msg 3 time | both |
| Anniversary tomorrow. Buy gift, not just plant! | content | msg 4 (outgoing, last) | both |
| Feb, 9:41 ✓✓ | content (date with "1 " clipped by layout before tagging) | msg 4 time | both |
| ✅ / 1 Feb, 9:41 ✓✓ | content (new tag + full date after tagging) | msg 4 after frame ~229 | both |
| (share/"go to original" round arrow buttons) | ui icon | right of msgs 1 and 3 | both |

### 4.3 Context menu
| text | kind | where | platform |
|---|---|---|---|
| You can add a tag to the message | ui | tag panel header | both |
| ❤️ ⭐ ✅ 💬 💡 ✍️ 🗂 + ⌄ | ui (available tags = default reactions, animated) | tag panel row + expand button | both |
| Reply | ui | menu item 1 | both |
| Copy | ui | menu item 2 | both |
| Edit | ui | menu item 3 | iOS |
| Pin | ui | iOS item 4 / Android item 4 | both |
| Forward | ui | iOS item 5 / Android item 3 | both |
| Delete | ui (red on iOS, black on Android) | iOS item 6 / Android item 5 | both |
| Select | ui | iOS item 7, after a separator gap | iOS |

### 4.4 Tag search
| text | kind | where | platform |
|---|---|---|---|
| Search | ui | search field placeholder (iOS with 🔍; Android after ←) | both |
| Cancel | ui | right of search field | iOS |
| ⭐ 9 · 🎓 9 · 🔑 Passwords 9 · 💼 8 · ✅ 8 · ✍️ 7 · ⏰ 6 · 🛍 5 · 📚 Study 5 · ✈️ Travel 4 · 💡 3 · 💸 (count cut off) | content (tag names/counts) + ui (chip) | chip row, in this order | both |
| ✈️• / 🛍• | ui token (selected tag) | inside the search field before "Search" | both |
| Rwanda Awaits | content (forward source, orange) | Travel result header | both |
| A land of stunning hills and majestic gorillas, promising an unforgettable adventure in the heart of Africa. | content (photo caption) | Travel result | both |
| ✈️ Travel | content (tag) | Travel result chip, blue | both |
| 23 Dec 2023, 8:55 | content | Travel result time | both |
| Tent, Sleeping Bag, Hiking Boots, Backpack, Water Bottle, Trail Mix, First Aid Kit, Map and Compass, Flashlight, Rain Gear | content | 🛍 result 1 (outgoing) | both |
| 🛍 | content (tag) | result 1 chip, green | both |
| 24 Jan, 7:45 ✓✓ | content | result 1 time | both |
| Wife | content (forward source, magenta) | result 2 header | both |
| Alexander | content (reply author, purple, with a pattern of ghost-shaped emoji in the quote background) | result 2 reply quote | both |
| What to buy at the mall? | content | result 2 reply quote text | both |
| Just two things: a map and a compass. Now you can finally find the trash can and the laundry basket without asking for directions. / (blank line) / Love, Your Wife 😄 | content | result 2 text | both |
| 🛍 · 🤡 | content (tags) | result 2 chips, blue | both |
| 28 Jan, 11:30 | content | result 2 time | both |
| Grocery List: Milk, bread, the thing that I'll forget as soon as I enter the store. | content (bottom cut; "store." visible only on Android) | result 3 (outgoing) | both |

## 5. Assets

| asset | type | description | animated? | where | platform | origin |
|---|---|---|---|---|---|---|
| Saved Messages avatar | icon | blue gradient circle with white bookmark | no | chat list row 1; Android chat header | both | Telegram bundled |
| Story avatars ×3 | avatar | woman with rainbow hair (= Sarah), dark-skinned man, man with glasses, each with a story ring | no | iOS nav title "3 stories" | iOS | custom (AI-style portraits) |
| NY24 Party | avatar | reindeer in a tuxedo with champagne at a night party, starry | no | row 2 | both | custom |
| NY24 photo thumbs ×3 | photo | purple concert/party, blue stage lights, orange crowd/fireworks | no | row 2 preview | both | custom (needs ≥10 photos in that chat) |
| Sarah | avatar | smiling woman with rainbow hair, colourful background; unseen-story ring | no | row 3 | both | custom |
| Jessica | avatar | woman with glasses, white earmuffs, knitted sweater | no | row 4 | both | custom |
| Foodie Friends | avatar | cartoon girl surrounded by food icons, cream background | no | row 5 | both | custom |
| David | avatar | bearded man in cycling helmet | no | row 6 | both | custom |
| David photo thumb | photo | sunset/landscape thumbnail | no | row 6 | both | custom |
| Mark | avatar | smiling man, city background (cut off) | no | row 7 | Android | custom |
| Fitness source avatar | avatar | muscular man from behind lifting a barbell, dark/white | no | msg 1 forward avatar | both | custom |
| Life Goals | avatar | 🎯-style target with arrow (red/white/teal) | no | msg 3 | both | custom (looks like the Apple 🎯 emoji drawn as an image) |
| Rwanda Awaits | avatar | Rwanda flag circle (blue/yellow/green bands) | no | Travel result | both | custom |
| Rwanda photo | photo | painted landscape: misty volcano, terraced hills, thatched round huts, gorilla (≈ 1:1, very slightly wider than tall; ~250 × 242 pt on iOS) | no | Travel result | both | custom |
| Wife | avatar | woman with headband pointing at camera | no | 🛍 result 2 | both | custom |
| Reply quote pattern | custom emoji | ghost-shaped emoji pattern behind the "Alexander" reply (peer colour + background emoji); exact emoji not certain | no | 🛍 result 2 | both | Telegram custom emoji / peer colour profile (Premium) |
| Chat wallpaper | wallpaper | gradient: deep green left, light green upper-right, brown/orange lower-right; no pattern visible | no (static within clip) | chat screens | both | probably a Telegram gradient wallpaper; exact one unknown |
| Tag emoji (on bubbles/chips) | emoji (reactions as tags) | 🏆 ❗ 💡 📚 ✍️ ✅ ✈️ 🛍 🤡 ⭐ 🎓 🔑 💼 ⏰ 💸 | static on bubbles/chips | bubbles + chip row | both | Telegram's standard reactions (static thumbnails) |
| Tag panel emoji | animated emoji | ❤️ ⭐ ✅ 💬 💡 ✍️ 🗂, played as animated reactions; flying ✅ effect on selection | yes | context menu | both | Telegram bundled/default reactions (must be available offline) |
| 😄 | emoji | inline in "Love, Your Wife 😄" | no | 🛍 result 2 | both | Apple emoji (Android also renders Apple-style) |
| UI icons | icon | back, tag-search (magnifier+tag), compose, ≡, 🔍, ⋮, menu icons (reply, copy, edit, pin, forward, trash, select), share-arrow buttons, ✓✓ | no | throughout | both | Telegram bundled |
| Tap ring | overlay | light-blue ring, see §3 | yes | 6 taps | both | demo/recording overlay (not app UI) |

## 6. Loop

- Seam: iOS 1.288 (not clean, ≈1 frame of pop easing left; frame 599 → 1.68, frame 597 → 6.5); Android 0.321 (clean).
- Start state = end state = chat list at rest with an identical row set. The only state change in the scenario, the ✅ tag added to "Anniversary tomorrow…", is invisible in the chat list, so the loop works visually.
- For the remake:
  - End the clip with the back transition fully settled one frame before the loop point. Render 600 frames (0–599) where frame 599 → frame 0 is the last easing step, or 601 frames with frame 600 == frame 0, as in the old Android file.
  - Back the pop transition with the same chat list snapshot as frame 0: same unread badges, the same story header, and no "typing"/online changes.
  - The demo script must reset the tag (remove ✅ from that message) and the search/filter state before each take, so every take starts from the same seeded state.
  - Freeze chat-list animations (story rings, premium/emoji status animations) or make them loop with a period that divides the clip length.
  - The search state is still active when the chat pops; that's fine, but the search state must not persist into the chat list.

## 7. iOS vs Android

| aspect | iOS | Android |
|---|---|---|
| status bar | real: 9:41, signal, Wi-Fi, battery | empty coloured band (no clock/icons) |
| chat-list header | Edit · stories avatars "3 stories" · compose; separate Search bar | ≡ "Telegram" 🔍 (no stories, no search bar) |
| chat-list rows visible | 6 (David partially) | 7 (Mark partially) |
| chat header | "‹ 23" back with unread badge, centred title, tag-search icon | ← bookmark avatar + title, tag-search icon, ⋮ |
| long-press ring | starts ≈ frame 82 (≈39-frame hold) | starts ≈ frame 98 (≈24-frame hold) |
| context menu open | frame 121; background blurred and whitened, bubble lifted to the top area, menu under the bubble | frame 122; dim overlay, bubble stays in place, panel + menu float above/over it |
| menu items | Reply, Copy, Edit, Pin, Forward, Delete (red), Select (7) | Reply, Copy, Forward, Pin, Delete (5); icons on the left |
| search mode | search field with 🔍 + "Cancel" | white action bar "← Search", no Cancel; status band turns white |
| selected chip | saturated blue (#1A8CFF-ish) | lighter blue (#5AA7E6-ish) |
| tag chips on bubbles | blue incoming / green outgoing, arrow-tag shape with dot | same, lighter blue |
| fonts | SF Pro | Roboto |
| search opening | 272–280 | 271–280 |
| everything else (scenario, order, content strings, durations, chip order and counts, filter timings 391/481, pop 571) | identical | identical |

## 8. Old-design elements

- iOS (2024-era UI; current telegram-ios-master likely differs, verify in a build):
  - Opaque light nav bar with hairline. Current builds may use the iOS 26 "glass" nav/search/back-button style (**unknown, verify**).
  - Chat-list header "Edit / 3 stories / compose" and the separate grey search bar; current layout of the stories header and search field may differ.
  - Back button with an unread badge "23".
  - Context menu look: blurred whitened background, rounded white menu with separators, red Delete, separate Select block. The current menu may have a new material, corner radius and item set (e.g. extra items like "Copy Link", "Translate", "Info").
  - The tag panel/reaction-picker style and the "You can add a tag to the message" placement.
  - Search bar with "Cancel" text button (current might use an icon or glass capsule).
  - Tag-chip style (tag shape with dot) in bubbles and in the search row.
  - Bubble tails and corner radii.
  - Clipped timestamp "Feb, 9:41" — an old layout bug; the current app will show "1 Feb, 9:41" or another format.
- Android:
  - Classic blue action bar (#517DA2-family) and the blank status band. The current beta may use a new header/search style, Material-3 popups and a new chat-list header with stories (**unknown, verify**).
  - Popup menu style (white card, left icons), dim instead of blur.
  - White "← Search" header with the hint "Search". The current strings.xml has `SavedTagSearchHint` = "Search messages or tags", so the placeholder text will probably change.
  - Light-blue selected chip.
- Both:
  - In current apps Saved Messages can open as a list of saved dialogs ("view as chats"). The demo needs the message view.
  - Old wallpaper/bubble colours may differ from current default themes.
  - Date formats may differ from the current ones.
  - Whether current apps still show the 3-dot "go to original" buttons is **unknown**.

## 9. Demo-mode requirements

Seed offline:
- Account is **Premium** (tags in Saved Messages are Premium-only; reply peer-colour pattern too).
- Chat list in this exact order and content: Saved Messages (last msg 9:41, read ✓✓), NY24 Party (group, sender Jennie, album of 10 photos, 9:40, unread 2), Sarah (9:35, with an unseen story), Jessica (9:30), Foodie Friends (group, Ryan, 9:40, unread 7), David (photo, 9:21), Mark (9:20; visible on Android). The total unread counter on the iOS back button = 23, so other chats below need unread counts adding up to 23 total (2 + 7 + 14 more, or another distribution; the exact rows below Mark are unknown).
- iOS stories header: 3 users with active stories (Sarah + 2 men) so the title reads "3 stories".
- Saved Messages in **message view**, scrolled to the bottom, containing at least (old → new) the ones visible in the chat:
  1. Workout list forwarded from a user with the barbell avatar (lines 1–2 not visible; author must write them), tags 🏆 "Goals" + ❗, date 1 Feb 8:00.
  2. Outgoing "Study underwater…", tags 💡 + 📚 "Study", 1 Feb 8:25.
  3. Forward from channel "Life Goals", tag ✍️, 1 Feb 9:41.
  4. Outgoing "Anniversary tomorrow…" with **no tag** at start, 1 Feb 9:41 (preview time 9:41).
  - Plus, off-screen, enough tagged messages to give these chip counts: ⭐ 9, 🎓 9, 🔑 "Passwords" 9, 💼 8, ✅ 8 after tagging (7 before), ✍️ 7, ⏰ 6, 🛍 5, 📚 "Study" 5, ✈️ "Travel" 4, 💡 3, 💸 n, and 🏆 "Goals", ❗, 🤡 tags.
  - The newest ✈️ message = photo post forwarded from channel "Rwanda Awaits" (23 Dec 2023 8:55).
  - The 🛍 result list must end with: outgoing packing list (🛍, 24 Jan 7:45), forward from "Wife" with a reply to "Alexander: What to buy at the mall?" (🛍 + 🤡, 28 Jan 11:30), outgoing "Grocery List…" (🛍, later date unknown).
  - Tag names: Goals, Passwords, Study, Travel.
- Wallpaper (green gradient) set for Saved Messages/global; light theme; classic colours.
- Available reactions/tags list in default order: ❤️ ⭐ ✅ 💬 💡 ✍️ 🗂 … with their animations cached locally.
- Server-config gates to bypass offline: Saved-tags feature flag, premium status, available-reactions list, emoji status/peer colours.

Must work without network: opening Saved Messages; the context menu with the tag panel; adding a tag (local apply plus the fly animation, with no server failure/rollback); tag-search mode; chip counts; local filtering by tag; media (photo) loading from cache; back navigation.

Scripted interactions (source frames; keep for 60 fps):
- tap on Saved Messages row: ring 36–60, action at 61;
- long-press on the last bubble: ring ~82 (iOS) / 98 (Android) to 120, menu at 121/122;
- tap ✅ in the tag panel: ring ~188–210, apply at 211;
- tap tag-search icon: ring ~246/248–270, open at 272 (iOS) / 271 (Android);
- programmatic horizontal scroll of the chip row: 300–360, ≈ 400 pt, ease-in-out, no ring;
- tap "Travel" chip: ring 368–390, apply at 391;
- tap "🛍" chip: ring 458–480, apply at 481;
- back navigation (no ring) 571–600, ending at the exact start state.

Recording spec for the remake: output 780 × 1170, screen 402 pt wide (≈1.94 px/pt), so ≈ 603 pt of the top of the screen is visible. The standard status bar (9:41, full signal/Wi-Fi/battery) must show on both platforms.

## 10. Localization

UI strings (from the language pack; candidate keys from current sources):
- "Search" — iOS `DialogList.SearchLabelCompact` / `Common.Search` / `ChatSearch.SearchPlaceholder`; Android `Search`. Android Saved tag search hint now `SavedTagSearchHint` = "Search messages or tags".
- "Edit" `Common.Edit`; "Cancel" `Common.Cancel`.
- "%d stories" — iOS stories-header key (`StoryFeed`/`ChatList` story count; exact key to confirm).
- "Telegram" — Android `AppName`.
- "Saved Messages" — iOS `DialogList.SavedMessages` / `Conversation.SavedMessages`; Android `SavedMessages`.
- "%@ Photos" — iOS `ChatList.MessagePhotos_any`; Android plural for album preview.
- "Photo" — iOS `Message.Photo`; Android `AttachPhoto`.
- "You can add a tag to the message" — iOS `Chat.ForwardToSavedMessageTagSelectionTitle` (or the message-context equivalent); Android `SavedTagReactionsHint`.
- Context menu: Reply (`Conversation.ContextMenuReply` / `Reply`), Copy (`Conversation.ContextMenuCopy` / `Copy`), Edit (`Conversation.Edit`), Pin (`Conversation.Pin` / `PinMessage`), Forward (`Conversation.ContextMenuForward` / `Forward`), Delete (`Conversation.ContextMenuDelete` / `Delete`), Select (`Conversation.ContextMenuSelect`).
- Date/time formats ("1 Feb, 8:00", "23 Dec 2023, 8:55", "9:41") are generated by locale formatting.
- Status bar "9:41" is not translated.

Content strings (need a translation per language):
- Chat names: NY24 Party, Sarah, Jessica, Foodie Friends, David, Mark, Life Goals, Rwanda Awaits, Wife, Alexander.
- Sender names: Jennie, Ryan.
- Message texts/previews: Anniversary tomorrow. Buy gift, not just plant!; Did anyone watch the latest keynote?; I hope you're enjoying your day as much as I am.; Anyone know a good vegan restaurant…; Mind if I invite my friend?; the workout list (all 5 lines incl. bold exercise names; lines 1–2 must be authored); Study underwater to enhance focus and escape distractions.; Become a millionaire. Plan: Win lottery. Backup Plan: Become a billionaire.; the Rwanda caption; the packing list; What to buy at the mall?; Just two things… Love, Your Wife 😄; Grocery List…
- Tag names: Goals, Study, Passwords, Travel.

Length-sensitive notes:
- The last message must stay 2 lines before tagging and 2 lines + a tag row after, so the list shift and the menu layout keep their timing.
- Tag names change chip widths. The auto-scroll distance (frames 300–360) must be computed so "Travel" and "🛍" chips end at tappable on-screen positions; tap coordinates must be derived from layout, not hard-coded.
- "You can add a tag to the message" may wrap in long languages, which changes the panel height.
- Long chat names/previews truncate in the list (fine).
- Filtered results must still fill the screen: the Rwanda caption has 3 lines, the Wife message has 7 lines.
- RTL languages mirror the layout and the scroll direction of the chip row.

## 11. Verification

Independent check against the frames, motion.csv, ffprobe and the originals (both platforms).

What was checked
- ffprobe: iOS 1178 × 1752, Android 720 × 1074, both 60/1 fps, 601 frames, 10.016667 s. Matches §2.
- seam.txt: iOS 1.28797, Android 0.321224. Matches §2/§6. Motion 599→600 is still 0.37 (iOS) and 0.80 (Android): on both platforms frame 600 is the last step of the pop. On Android that step lands on frame 0 (seam 0.32); on iOS about one more frame is missing.
- Motion onsets (value > 0.3 after ≥ 10 quiet frames). iOS: 54, 121, 203, 272, 303, 384, 466, 480, 540, 571. Android: 61, 121, 204, 271, 303, 384, 480, 540, 571. Every one falls inside or within ±6 frames of a timeline row. 54/203/384/466 (iOS) and 204/384 (Android) are the second pulse (shrink/thicken) of the tap ring inside tap rows 2/7/15/18. 480 is the step just before the 🛍 filter at 481. 540 is a GOP artifact (120/180/240/300/360/420/480/540, as §3 says). iOS 61 is hidden inside the ring pulse (54); the push starts at 61 on both. No unexplained onsets remain. Every timeline row that claims motion shows motion; the static rows read ≤ 0.2 apart from GOP spikes.
- Frame-exact ring starts (cropped native frames): tap 1 ≈ 38–39; long-press iOS faint at 82 / clear at 84, Android faint at 98 / clear at 100; ✅ faint at 188 / clear at 190; tag-search faint at 246 / clear at 248; Travel ≈ 369; 🛍 ≈ 459.
- Strings: compared verbatim on native frames f_00000, f_00090, f_00150, f_00240, f_00288, f_00366, f_00438 and f_00540 for both platforms. Checked the chat list, chat, context menu, tag panel, chip row (before and after the scroll), the Travel result and the 🛍 results. All the strings in §4 match exactly, including the dates, the clipped "Feb, 9:41", the chip counts and order, "Grocery List: … enter the store." (Android) and the 5-item Android / 7-item iOS menus.
- Region/status bar/theme: iOS top region with 9:41 / signal / Wi-Fi / battery in every checked frame. Android top region with an empty colour band (blue, dimmed under the menu, white in search mode). Light theme on both. Confirmed.
- Assets: every asset seen in the frames is in §5 (avatars, NY24 thumbs, David thumb, Mark, barbell man, 🎯 Life Goals, Rwanda flag, Rwanda painting, Wife, the ghost-pattern reply quote, green gradient wallpaper, tag emoji including 💸 and 🤡, 😄, tag-panel emoji including 🗂, tap ring). Found no omitted asset.
- iOS vs Android (§7): checked menu items and order, Delete colour, blur vs dim, bubble lift vs in-place, Cancel vs ← Search, white status band in search, selected-chip blue shades, Mark row on Android only, stories header on iOS only. All confirmed.

What was wrong → corrected
1. ✅ tap ring (row 7, both platforms) was given as starting at 178 (~180). The frames show it first at 188 (clear by 190); motion ramps from 187. The 180 spike is a GOP artifact. Corrected: row 6 hold 140/141–187, row 7 188–210 (3.133 s, 23 fr), and §9.
2. iOS search-mode opening was given as 274–284. Motion shows it at 272–280 (0.58 at 272, quiet from 281). Corrected rows 10–12 (tap 248–271, open 272–280, hold 281–299), §7 and §9. Android open adjusted from 272 to 271 (onset 271), tap row 10 ends at 270.
3. Long-press ring starts made frame-exact: iOS ~82 (was ~80, "visible in f_84"), Android ~98 (was 99). The iOS-vs-Android difference itself is real.
4. Rwanda photo aspect was given as "≈ 3:4 portrait". It is about square (≈ 1:1, very slightly wider than tall) on both platforms. Corrected in §5.

Not changed: everything else in §1–§10 checked out.

