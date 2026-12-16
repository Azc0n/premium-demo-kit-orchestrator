# Storyboard: `todo` (Checklists / Group To-Do), iOS + Android

Sources: `premium_promo_videos/ios/todo.mp4`, `premium_promo_videos/android/todo.mp4`.
All frame numbers below are **source frame indices at 60 fps** (frame N = N/60 s). Motion onsets come from motion.csv: line k compares frame k+1 with frame k, so a rise on line k means the change starts at frame k+1.

## 1. Summary

The clip shows the Premium **Checklists** feature in a group chat called "John's Surprise Party". The user opens the attachment menu and picks **Checklist**. The user types the title "Surprise Party" and five tasks, each starting with an animated emoji: 🎂 Cake, 🎊 Decorations, 🍿 Snacks, 🍹 Drinks, 🪩 Music. Both permissions are on: "Allow Others to Add Tasks" and "Allow Others to Mark As Done". The user sends it as a **Group Checklist** message. Over 2.5 s, four group members tick the tasks one after another, every 0.5 s: Alice, Martin Lee, Patrick Brown, Alice again, then Emily. Each tick adds the member's avatar next to the check, the member's name under the task, a rolling "N of 5 completed" counter and a service message "<Name> marked ‘<Task>’ as done." The viewer should take away that a checklist is quick to create, that other people can complete it together, and that you can see who did what. At the end, the checklist and the five service messages dissolve with Telegram's "dust" deletion effect. The chat is then back in its first-frame state, which is what makes the loop work.

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 720 × 1070 (top corners of the phone screen rounded, black outside the corners; bottom edge square) |
| duration | 10.000 s |
| frame count | 600 |
| fps | 60 |
| region | **TOP** of the phone screen: status bar, navigation bar, chat; the input panel is at the bottom of the clip. Placement fact **confirmed**. |
| status bar | **visible**: "9:41", cellular 4 bars, Wi‑Fi, full battery (dark glyphs on a light background). While the attach and checklist sheet is open (f≈40–245) the chat shrinks into a background card, the area behind the status bar turns black and the glyphs turn white. |
| theme | light (pink, violet and orange gradient pattern wallpaper) |
| seam (first vs last) | 2.66453 |
| loop clean | **no**. The difference is the animated sticker's phase (party horn extended at f0, curled at f599) plus faint residual grain. |

### Android
| property | value |
|---|---|
| pixel size | 720 × 1070 (top corners rounded, black outside) |
| duration | 10.000 s |
| frame count | 600 |
| fps | 60 |
| region | **TOP** of the phone screen; the clip starts directly with the action bar. Placement fact confirmed (top region). |
| status bar | **NOT visible**. There is no status bar in the Android clip; the purple action bar starts at y=0. The new requirement (standard status bar for top clips) means the remake must **add** one. |
| theme | light (same wallpaper as iOS; purple action bar ≈ #8161A0, dimmed to ≈ #684E7E while the attach sheet is open) |
| seam | 3.11151 |
| loop clean | **no**. Same cause as iOS: sticker animation phase. |

## 3. Timeline

Both clips follow the **same frame schedule**: the motion.csv profiles are almost identical, so both were cut to one template. The table is for iOS; Android notes are inline.

### iOS
| # | start f | time (s) | end f | dur (f) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 5 | 6 | Opening hold: chat "John's Surprise Party" with "Today" pill, Emily's message, an incoming pug sticker, and the outgoing "Here's what we have so far" at the bottom. | no | animated sticker (pug blowing a party horn, confetti) |
| 2 | 6 | 0.10 | 30 | 25 | Tap indicator appears on the attach button. | **yes**: a thick, translucent violet ring centred on the paperclip (bottom-left, ≈x38,y1028). It grows in from about f6–9 and stays big around the button. | ring, sticker |
| 3 | 31 | 0.52 | 50 | 20 | The attachment sheet presents. It slides up from the bottom while the chat shrinks into an iOS card behind it (black band at the top, white status bar). By f48 the sheet's top edge is at y≈128, with the grey card edge of the chat visible above it (≈y100). | ring fades out (gone by ≈f45) | sheet (translate), chat card (scale), status bar colour, gallery grid |
| 4 | 44 | 0.73 | 78 | 35 | The attach tab bar scrolls left, from "Gallery · Files · Location · Poll · (Checklist)" to "Files · Location · Poll · Checklist · Contact". It eases out and is still by ≈f70. | **yes (highlight)**: a white circular **magnifier bubble** sits on the Checklist tab, showing an enlarged icon and label "Checklist", and moves with the tab | tab bar contents, highlight bubble |
| 5 | 79 | 1.32 | 100 | 22 | **Tap on Checklist.** The bubble shrinks back into the tab and the Checklist tab turns purple (selected). The sheet content crossfades from gallery to the "New Checklist" form. The header crossfades from "Close / Recents ⌄ / (…)" to "Cancel / New Checklist / Send" (Send grey, disabled). During the crossfade the sheet first **dips down** (top edge y≈128 at f78 → ≈208 at f90, revealing more of the chat card), then springs back up past its rest position (≈111 at f102) and settles at y≈124 by ≈f110. | yes (bubble collapses = the press) | bubble, tab tint, crossfade of whole sheet content, sheet dip-and-spring (vertical position) |
| 6 | 101 | 1.68 | 110 | 10 | Settle: spring overshoot of the sheet (top ≈111 at f102) eases back to ≈124. | no | sheet |
| 7 | 111 | 1.85 | 124 | 14 | Hold on the empty form (Title / CHECKLIST / Task / Add a Task / "You can add 28 more tasks." / 2 toggles on). No keyboard. | no | none (static) |
| 8 | 125 | 2.08 | 156 | 32 | Title "Surprise Party" appears character by character ("Sur" at f132, "Surpri" at f138, "Surprise P" at f144). Each glyph blurs in, about 2 frames per character. The placeholder "Title" disappears. The change is so small that motion.csv stays below 0.12 until the task insertion at f141; the beat is visible on the frames only. | no | title text |
| 9 | 141 | 2.35 | 204 | 64 | Five tasks are inserted with a stagger of about 12 frames. The task field gains Cake (onset f141), Decorations (≈f153), Snacks (≈f165), Drinks (≈f177) and Music (≈f189). Each new row grows in height, pushing "Add a Task", the hint and the settings down (the toggles end up off-screen), and the emoji and text blur in. A drag-handle "≡" appears on each filled row. **Send turns purple (enabled) between f144 (still grey) and f150 (purple).** The hint changes **28 → 24** at ≈f170 as one jump, not per task. | no | rows (height, blur/opacity), list layout, Send tint, hint text, animated emoji in the rows |
| 10 | 205 | 3.42 | 217 | 13 | Hold on the filled form. | no | animated emoji only |
| 11 | 218 | 3.63 | 240 | 23 | Tap indicator on **Send**. A violet ring appears at f219–220 and grows to its largest around Send (top-right, ≈x690,y93; at its peak ≈f228 it overlaps the status-bar battery glyph) and then contracts onto the button from ≈f233 (second motion onset) until f240. | **yes**: ring on Send | ring (grow f219–≈f230, contract f233–f240) |
| 12 | 241 | 4.02 | 275 | 35 | The sheet dismisses. The chat card scales back to full screen, and the sheet content dissolves (blurred white panel) into the new **outgoing checklist bubble**, which sharpens by ≈f264. The chat sits scrolled so the bubble is above the input bar. Only the bottom of the sticker is visible under the nav bar, and the curly-haired sender avatar is at top left. The ring fades out by ≈f255. | ring fading | sheet, card scale, bubble blur/opacity, status bar back to dark-on-light |
| 13 | 276 | 4.60 | 329 | 54 | Hold: "Surprise Party / Group Checklist", 5 unchecked rows, "0 of 5 completed", 9:41 ✓✓. | no | animated emoji (subtle) |
| 14 | 330 | 5.50 | 348 | 19 | **Alice marks "Cake".** The checkbox fills purple with a white check (pop). Alice's avatar slides out from behind the checkbox. "Alice" fades in under "Cake" and the row title shifts up. The counter digit rolls 0→1. The service message "Alice marked ‘Cake’ as done." slides in at the bottom and the chat scrolls up by its height. | no (remote action) | checkbox, avatar, subtitle, counter digit, service msg, chat scroll |
| 15 | 349 | 5.82 | 359 | 11 | Short hold. | no | emoji |
| 16 | 360 | 6.00 | 378 | 19 | **Martin Lee marks "Decorations"**: same animation set; counter 1→2. | no | same as #14 |
| 17 | 379 | 6.32 | 389 | 11 | Hold. | no | emoji |
| 18 | 390 | 6.50 | 408 | 19 | **Patrick Brown marks "Snacks"**: counter 2→3. "Here's what we have so far" scrolls under the nav bar. | no | same |
| 19 | 409 | 6.82 | 419 | 11 | Hold. | no | emoji |
| 20 | 420 | 7.00 | 438 | 19 | **Alice marks "Drinks"**: counter 3→4. | no | same |
| 21 | 439 | 7.32 | 449 | 11 | Hold. | no | emoji |
| 22 | 450 | 7.50 | 471 | 22 | **Emily marks "Music"**: counter 4→5, "5 of 5 completed". The checklist title "Surprise Party" scrolls under the nav bar. Final layout: "Group Checklist" header at the top, then 5 checked rows and 5 service messages. | no | same |
| 23 | 472 | 7.87 | 540 | 69 | Final hold. From ≈f486 to f539 the frame is **perfectly frozen** (motion 0.00), so even the animated emoji stop. This looks like a freeze-frame added in the edit. | no | none |
| 24 | 541 | 9.02 | 596 | 56 | **Loop-back.** At f541 the checklist and the 5 service messages turn into a full-chat-area cloud of pink and white **dust particles** (Telegram's delete "Thanos" effect). This is **not** a hard cut to the start offset: the remaining history (Emily's message, sticker, "Here's what we have so far") reappears **above** its start position (Emily's text at y≈190 at f546) and slides **down** into place (y≈426 f552, ≈482 f558, settled ≈492 by ≈f562–564). The "Today" pill fades back in under the dust (faint at f564, clear by ≈f590). The cloud drifts up and right and thins out; by ≈f572 the start state is readable, and residual grain fades until f596. | no | particles, list scroll-down (f541–≈f564), Today pill fade, sticker |
| 25 | 597 | 9.95 | 599 | 3 | Hold = loop seam back to f0. | no | sticker |

### Android
Same schedule and frame numbers as iOS. The differences:

| # | start f | time (s) | end f | dur | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 5 | 6 | Opening hold (same content; action-bar layout). | no | sticker |
| 2 | 6 | 0.10 | 30 | 25 | Tap indicator on the **paperclip at the right** of the input bar (≈x590,y1022). | **yes**: violet ring on the paperclip | ring, sticker |
| 3 | 31 | 0.52 | 50 | 20 | The Android attach sheet (ChatAttachAlert) slides up over the chat to y≈128, with a drag handle; the action bar stays visible above it. The chat behind is dimmed (action bar #8161A0 → #684E7E). There is **no card scaling**. | ring fades (≈f45) | sheet, dim |
| 4 | 44 | 0.73 | 78 | 35 | The coloured-circle attach bar scrolls left, from "Gallery · Durger King · Wallet · File · Location" (f42; Gallery already half off-screen) to "Location · Poll · Checklist · Contact · Music". The scroll distance is longer than on iOS, so motion.csv is higher here (≈4–5 vs ≈1.2 on iOS for f52–f66). | **yes (highlight)**: white magnifier bubble on the orange **Checklist** button (already visible at f54) | bar, bubble |
| 5 | 79 | 1.32 | 100 | 22 | **Tap on Checklist.** The bubble collapses and the Checklist button gets its selected ring. The content crossfades to the form: "New Checklist" (purple, left) / "CREATE" (purple, right), Title, "Checklist" section, "≡ Title" task placeholder, "⊕ Add a Task", "You can add 29 more tasks.", "Settings", 2 purple toggles. The sheet makes the same dip-and-spring as iOS (top y≈128 → ≈208 at f90 → ≈111 at f102 → ≈124). | yes | crossfade, sheet dip-and-spring |
| 6 | 101 | 1.68 | 110 | 10 | Settle. | no | sheet |
| 7 | 111 | 1.85 | 124 | 14 | Hold on the empty form. No keyboard. | no | — |
| 8 | 125 | 2.08 | 156 | 32 | Title "Surprise Party" blurs in character by character. | no | title |
| 9 | 141 | 2.35 | 204 | 64 | Five tasks inserted (same stagger). Each row has "≡" at the left and "×" at the right. "CREATE" is **always purple**, with no disabled state visible. The hint stays "29" and then scrolls off-screen. | no | rows, layout, emoji |
| 10 | 205 | 3.42 | 217 | 13 | Hold. | no | emoji |
| 11 | 218 | 3.63 | 240 | 23 | Tap indicator on **CREATE** (top-right): a white disc with a violet ring; grows f219–≈f230, contracts f233–f240 (two motion onsets, same as iOS). | **yes**: on "CREATE" | ring |
| 12 | 241 | 4.02 | 275 | 35 | The sheet dissolves into the outgoing checklist bubble (no card scale). | ring fading | sheet, bubble |
| 13–25 | 276… | … | 599 | | Identical to iOS #13–#25: ticks at f330, f360, f390, f420, f450; static freeze ≈f486–f539; dust loop-back with scroll-down f541–f596; hold f597–f599. One layout difference: in the final hold the bottom half of the bold "Surprise Party" title is still visible under the action bar (iOS: fully hidden; "Group Checklist" is the top line). | no | same |

## 4. Screens & UI

Order: (A) group chat → (B) attachment menu: gallery → (C) attachment menu: New Checklist form → (A′) group chat with checklist → (A″) checklist being completed → dust → (A).

### Strings (verbatim)
| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui (status bar) | status bar | iOS |
| Back | ui | nav bar, left (with chevron) | iOS |
| ← (arrow icon, no text) | ui | action bar, left | Android |
| John's Surprise Party | content (group name) | nav/action bar title | both |
| 8 members, 5 online | ui pattern + content numbers | nav/action bar subtitle | both |
| ⋮ (icon) | ui | action bar right | Android |
| Today | ui | date pill | both |
| Emily | content (sender name, teal) | incoming bubble header | both |
| Don't forget, the party is this Friday! | content | incoming bubble (2 lines: "Don't forget, the party" / "is this Friday!") | both |
| 9:41 | content (message time) | every bubble | both |
| Here's what we have so far | content | outgoing bubble (✓✓ read, purple) | both |
| Message | ui (placeholder) | input bar | both |
| Close | ui | attach sheet header left | iOS |
| Recents ⌄ | ui | attach sheet header centre (album picker) | iOS |
| (…) in circle | ui icon | attach sheet header right | iOS |
| 2:34 | content (video duration) | gallery tile 2 | both |
| 0:13 | content (video duration) | gallery tile (marina) | both |
| Gallery | ui | attach tab 1 (selected, purple) | iOS (Android: blue gallery button, label not legible) |
| Files | ui | attach tab | iOS |
| File | ui | attach button | Android |
| Location | ui | attach tab/button | both |
| Poll | ui | attach tab/button | both |
| Checklist | ui | attach tab/button (+ magnified copy in the highlight bubble) | both |
| Contact | ui | attach tab/button | both |
| Durger King | content (attach-menu bot name) | attach button 2 | Android |
| Wallet | ui/bot (attach-menu bot) | attach button 3 | Android |
| Music | ui | attach button (last) | Android |
| Cancel | ui | form header left | iOS |
| New Checklist | ui | form header title (iOS centred black; Android left, purple) | both |
| Send | ui | form header right (grey → purple at ≈f145) | iOS |
| CREATE | ui | form header right (purple, caps) | Android |
| Title | ui (placeholder) | title field | both |
| CHECKLIST | ui | section header (caps, grey) | iOS |
| Checklist | ui | section header (purple) | Android |
| Task | ui (placeholder) | empty task row | iOS |
| Title | ui (placeholder) | empty task row (sic, Android uses "Title") | Android |
| Add a Task | ui | add-row (iOS grey text; Android purple with ⊕) | both |
| You can add 28 more tasks. | ui (plural pattern) | hint under the list (start) | iOS |
| You can add 24 more tasks. | ui | hint (from ≈f170) | iOS |
| You can add 29 more tasks. | ui | hint | Android |
| Settings | ui | section header (purple) | Android |
| Allow Others to Add Tasks | ui | toggle row (on) | both |
| Allow Others to Mark As Done | ui | toggle row (on) | both |
| Surprise Party | content | title field text → checklist bubble title (bold) | both |
| Cake | content | task 1 (prefixed with animated 🎂) | both |
| Decorations | content | task 2 (🎊) | both |
| Snacks | content | task 3 (🍿) | both |
| Drinks | content | task 4 (🍹) | both |
| Music | content | task 5 (🪩) | both |
| Group Checklist | ui | checklist bubble subtitle (purple) | both |
| 0 of 5 completed … 5 of 5 completed | ui pattern (number rolls) | checklist bubble footer (purple) | both |
| Alice | content | under Cake and Drinks (small purple) | both |
| Martin Lee | content | under Decorations | both |
| Patrick Brown | content | under Snacks | both |
| Emily | content | under Music | both |
| Alice marked ‘Cake’ as done. | ui pattern + content | service message 1 (✓-circle icon; name and ‘task’ bold; curly single quotes) | both |
| Martin Lee marked ‘Decorations’ as done. | same | service message 2 | both |
| Patrick Brown marked ‘Snacks’ as done. | same | service message 3 | both |
| Alice marked ‘Drinks’ as done. | same | service message 4 | both |
| Emily marked ‘Music’ as done. | same | service message 5 | both |

### UI elements in order
- **A. Chat**: iOS: translucent light nav bar with "‹ Back", centred title and subtitle, and the group avatar (🎂 on a violet/pink circle) on the right. Android: purple action bar with ←, avatar left of the title, ⋮. Pattern wallpaper. Incoming bubble with Emily's avatar. Incoming large animated sticker (no name; sender avatar is the curly-haired man). Outgoing light-violet bubble. Input bar: iOS has 📎 on the left, a "Message" field, a sticker/clock-like icon and a mic. Android has a sticker smiley, "Message", 📎 and a camera icon.
- **B. Attach sheet (gallery)**: iOS: header "Close / Recents ⌄ / ⋯". The grid has a tall live-camera tile and photo tiles with selection circles. The bottom tab bar has icon + label tabs. Android: drag handle, 3-column grid with a camera tile, coloured round buttons with labels.
- **C. New Checklist form**: described above. The attach bar stays visible at the bottom with Checklist selected. **No keyboard is shown at any point.**
- **A′. Checklist message** (outgoing bubble): bold title, "Group Checklist", rows (radio circle, animated emoji, task text), separators, a "N of 5 completed" footer, time and ✓✓. When a task is checked: a filled violet check circle with an overlapping 22 px avatar of the member, and the name under the task.
- **Service messages**: dark translucent pills, centred.

## 5. Assets
| type | description | animated? | where | platform | source |
|---|---|---|---|---|---|
| wallpaper | Telegram pattern wallpaper (doodles: pizza, bird, dino, burger, panda, pineapple, umbrella, etc.) over a pink→violet→peach gradient | no (static in the clip) | chat background | both | Telegram bundled pattern plus a custom gradient. The exact pattern/colours must be matched (looks like the stock "doodles" pattern with a 3–4-colour gradient). |
| avatar | group photo: Apple-style 🎂 birthday cake emoji (3 lit candles) on a pink/violet circle | no | nav bar | both | custom (image) |
| avatar | **Emily**: young woman with long red/auburn hair, warm brown background (photo) | no | incoming msg, Music row | both | custom photo |
| avatar | **Alice**: young woman with dark-brown hair, light-blue background (photo) | no | Cake and Drinks rows | both | custom photo |
| avatar | **Martin Lee**: young man with dark hair and a dark T-shirt, light-grey background (photo) | no | Decorations row | both | custom photo |
| avatar | **Patrick Brown**: smiling young man with blond hair, possibly holding a party blower, yellow/blue background (photo) | no | Snacks row | both | custom photo |
| avatar | **sticker sender** (name never shown): young man with curly light-brown hair and a black top, grey background | no | next to the sticker | both | custom photo; **name unknown** |
| sticker | pug in a red/yellow striped party hat blowing a green party horn, with confetti bits | **yes** (TGS/WebM loop, about 1 s horn cycle) | incoming sticker | both | Telegram sticker set (exact set unknown, needs identifying) |
| custom emoji | 🎂 birthday cake (candles flicker) | yes | task Cake (form + bubble) | both | Telegram animated custom-emoji pack (Apple-style), premium |
| custom emoji | 🎊 confetti ball (closed orange ball → opens with streamers) | yes | Decorations | both | same |
| custom emoji | 🍿 popcorn | yes | Snacks | both | same |
| custom emoji | 🍹 tropical drink | yes | Drinks | both | same |
| custom emoji | 🪩 mirror/disco ball (rotating reflections) | yes | Music | both | same |
| photos | gallery: aerial surf/beach (video 2:34), Earth/hurricane from orbit, autumn leaves, mountain peaks above clouds, hand holding a red drink + white sweater, marina sailboats (video 0:13), aerial desert ridges, partially visible city/buildings row. Android also has a pampas-grass/reeds photo (row 2 col 1). | no (camera tile live/blurred) | attach gallery | both | custom device camera roll |
| icons | attach-bar icons (iOS mono glyphs: Gallery, Files, Location, Poll, Checklist, Contact. Android coloured circles: Gallery blue, Durger King orange burger, Wallet blue, File blue, Location green, Poll yellow, Checklist orange ✓, Contact yellow, Music red ▶) | Android buttons animate on select | attach bar | both | bundled. "Durger King" and "Wallet" are attach-menu bots: **content gates**; drop or seed them. |
| tap indicator | violet translucent ring; white magnifier bubble for the Checklist button | yes | taps | both | post-production or a demo overlay |
| effect | deletion dust (particles) | yes | f541–f596 | both | Telegram's built-in delete effect (possibly composited) |

## 6. Loop
- Seam: iOS 2.66, Android 3.11, so **not clean**. Layout, text and scroll position of first and last frames match exactly. The **only** difference is the pug sticker's animation phase (horn extended with confetti at f0, curled at f599) plus faint grain left over from the dust.
- Loop design used: the start state already shows the chat **before** the checklist. The end deletes the checklist and its 5 service messages (dust) and snaps back to the original scroll position.
- For a perfect remake: (1) after deletion, the chat must be at exactly the f0 scroll offset, with no unread badge or scroll-down button; (2) the sticker's frame at f599→f0 must be continuous. Either drive the sticker clock from the global frame (playback phase = frame mod sticker length, sticker length dividing 600 frames), or seed a sticker whose loop length divides 10 s and make sure the app does not pause or restart it while it is off-screen (f241–f540). Alternatively pick a still sticker frame, if allowed. (3) The custom emoji are not on screen at f0, so they do not matter for the seam. (4) The dust particles must be fully gone by about f590 so the final frames equal f0. (5) Status bar time stays fixed at 9:41. (6) The original loop-back is a delete animation in which the history above slides back down into place (f541–≈f564) while the dust plays; the remake should reproduce that natural scroll rather than a hard cut.
- The original already does this (no hard cut at f541): delete-for-all of the checklist and service messages scrolls the list naturally, so the content above slides back down by ≈f564. Make sure it settles at exactly the original offset.

## 7. iOS vs Android
- Status bar: iOS shows one (9:41, signal, Wi-Fi, battery); **Android has none** in the old clip.
- Nav bar: iOS has a centred title, "‹ Back" and the avatar on the right. Android has a purple action bar, ←, the avatar left of a left-aligned title, and ⋮.
- Input bar: iOS has the paperclip on the left (so the first tap is bottom-left), plus a sticker icon and mic on the right. Android has a smiley on the left and paperclip + camera on the right (first tap at the right).
- Attach sheet: iOS shrinks the chat to a background card (black top, white status bar) and has a "Close / Recents ⌄ / ⋯" header and a tab bar with mono icons. Android slides a sheet with a drag handle over a dimmed chat, with coloured round buttons. The Android bar also includes the **Durger King** and **Wallet** bots and **Music**; iOS shows Gallery/Files/Location/Poll/Checklist/Contact.
- Gallery: iOS camera tile spans 2 rows; on Android the camera tile is 1 tile, followed by an extra reeds photo.
- Form: iOS uses "Cancel / New Checklist / Send" (Send disabled until there is content), "CHECKLIST", "Task" placeholder, grey "Add a Task", "You can add 28 more tasks." → "24", green iOS toggles, and only "≡" handles on rows. Android uses "New Checklist" (purple) / "CREATE", a purple "Checklist" header, "Title" as the task placeholder, purple "⊕ Add a Task", "You can add 29 more tasks.", a "Settings" header, purple Material toggles, and "≡" left plus "×" right on rows.
- Third tap target: "Send" (iOS) vs "CREATE" (Android).
- Timing, content, wording of message and service texts, order of events and length are **identical** (same frame schedule, same names, tasks and service messages). Small layout differences: in the final hold Android still shows the lower half of the "Surprise Party" title under the action bar and "Here's what we have so far" stays partly visible longer (f402); Android's attach-bar scroll covers a longer distance.

## 8. Old-design elements (will differ in current apps)
- iOS: pre-"liquid glass" nav bar (flat translucent bar with "‹ Back" text), the old input panel (paperclip outside the field, round mic), the old attach menu (iOS-13 card presentation with "Close / Recents" header and a flat tab bar), old checkbox/radio styling and iOS-style green toggles in the form. Current telegram-ios-master may use glass/blur pills for the nav and input, a new attach panel and different sheet presentation. **Unknown** until it is run.
- Android: purple action bar with a flat colour (current Android uses a different header and status-bar handling), round coloured attach buttons, old Material toggles, and the "CREATE" caps text button. The current tmessages-beta-private layout is **unknown** until it is run.
- Bubble shapes and tails, the service-message pill style, checklist message layout (avatar-overlapping check, "Group Checklist" subtitle, footer counter) and font metrics may all have changed.
- These may be post-production rather than app behaviour (the remake should reproduce them in-app or drop them): the character-by-character blur-in typing without a keyboard, blur-in task rows, the sheet-to-bubble dissolve on send, the white magnifier bubble on Checklist, the frozen final hold (f485–f540) and the counter jump 28→24.
- Bots "Durger King" and "Wallet" in the Android attach bar are environment-specific.

## 9. Demo-mode requirements
**Seed offline**
- Account with **Premium** (checklists require Premium to create).
- Group "John's Surprise Party" with the 🎂 photo, 8 members, 5 online. Members with photos: Emily, Alice, Martin Lee, Patrick Brown, the curly-haired sticker sender (name to choose) and fillers.
- Chat wallpaper: pattern plus gradient as in the clip, applied to this chat or globally.
- History: "Today" date; Emily: "Don't forget, the party is this Friday!" 9:41; the curly-haired member: pug party sticker (sticker file plus set metadata cached); outgoing "Here's what we have so far" 9:41, read (✓✓).
- Animated custom emoji documents for 🎂 🎊 🍿 🍹 🪩, cached so they render offline.
- Photo library / gallery with the listed photos and two videos (2:34, 0:13). On the iOS Simulator and Android emulator this means importing media into the device library.
- Server-config gates: checklist (todo) feature enabled; max tasks = 30 (hint shows 28/29 at start); attach menu shows the Checklist entry; decide whether attach-menu bots are shown (Android: Durger King, Wallet).
- Clock and status bar: 9:41. iOS: full signal, Wi-Fi, full battery. Android: add a standard status bar.

**Must work without network**
- Opening the attach menu and checklist composer; "sending" the checklist locally so it renders as a delivered and read outgoing message.
- Simulated remote updates: 5 todo-completion updates from other members, each producing the checked state, the voter avatar, the name and a service message "X marked ‘Y’ as done.".
- Deleting the checklist and 5 service messages with the dust effect, without a server round-trip.

**Scripted interactions** (times relative to f0, 60 fps)
| action | frame | notes |
|---|---|---|
| tap indicator on attach button | f6 → tap fires ≈f30 | sheet starts at f31 |
| scroll attach bar to reveal Checklist | f44–f70 | in-app scroll, or set the initial offset |
| tap Checklist | ≈f79 | form crossfade f79–f100 |
| enter title "Surprise Party" | f125–f156 | about 2 f/char. The original shows no keyboard: either suppress the keyboard or decide to show one (affects the layout). |
| add 5 tasks with emoji | f141, f153, f165, f177, f189 (each ≈16 f) | programmatic insertion |
| tap Send/CREATE | ring f218, fire f241 | |
| remote ticks | f330 Alice→Cake, f360 Martin Lee→Decorations, f390 Patrick Brown→Snacks, f420 Alice→Drinks, f450 Emily→Music | each animation ≈18–20 f |
| hold | f472–f540 | |
| delete checklist + service messages (dust) | f541 → clear by ≈f590 | must restore the f0 scroll offset |

## 10. Localization
**UI strings (language pack)**: Back, Message, Today, "%d members, %d online", Close, Recents, Gallery, Files/File, Location, Poll, Checklist, Contact, Music, Cancel, New Checklist, Send, CREATE, Title, CHECKLIST/Checklist, Task, Add a Task, "You can add %d more tasks." (plural), Settings, Allow Others to Add Tasks, Allow Others to Mark As Done, Group Checklist, "%1$d of %2$d completed", "%1$s marked ‘%2$s’ as done." (service message; name and task are inserted content).

**Content strings (need a translation per language)**: John's Surprise Party; Emily; Alice; Martin Lee; Patrick Brown; the sticker sender's name (not visible); "Don't forget, the party is this Friday!"; "Here's what we have so far"; "Surprise Party"; Cake; Decorations; Snacks; Drinks; Music; attach-bot names if kept (Durger King, Wallet).

**Length and timing notes**
- The title reveal (32 f for 14 chars) should be scaled to the translated length, or its speed fixed and the later beats shifted. Keep the total at 600 f.
- Long task names may wrap to two lines in the bubble, increasing bubble height and the scroll amount per tick, which changes what is cut off under the nav bar at the end.
- Service messages with long names or tasks may wrap to 2 lines. Each tick then scrolls further, and the five pills may not fit above the input bar.
- The group name in the nav bar may truncate; "Allow Others to Mark As Done" may wrap in some languages, which shifts the form layout.
- "N of 5 completed" uses a rolling digit, so keep the number position stable across languages.

## 11. Verification

Independent check of this storyboard against the frames, motion.csv, seam.txt and ffprobe of both originals.

**What was checked**
- ffprobe: both `ios/todo.mp4` and `android/todo.mp4` are 720×1070, 60/1 fps, 600 frames, 10.000 s. Correct as stated.
- seam.txt: iOS 2.66453, Android 3.11151. Correct.
- Motion onsets (value > 0.3 after ≥ 10 frames ≤ 0.3), both platforms: iOS f141, f220, f233, f330, f360, f390, f420, f450, f541; Android f141, f219, f233, f330, f360, f390, f420, f450, f541. All are explained: f141 is task insertion (#9); f219/220 is the Send/CREATE ring appearing (#11); f233 is the ring's contract phase (#11, now described); f330–f450 are the five ticks; f541 is the dust loop-back. The early beats (f6 tap, f31 sheet, f44 bar scroll, f79 Checklist tap) are not formal onsets because the sticker animation keeps motion above 0.3 for most of f6–f30, but each one is visible as a jump in motion.csv (f31 11.3/3.0, f79–f81 1.0→9.9) and on the frames.
- Rows with no detectable motion: #8 title typing f125–f140 (motion < 0.12) is real but tiny, and has been confirmed on frames f132/f138/f144. Hold rows (#7, #10, #13, #23) are quiet as expected; #23 is exactly 0.00 from f486 to f539.
- Strings: compared verbatim on native frames iOS f0, f12, f48, f72, f84, f120–f156, f168–f210, f216–f246, f282, f330–f348, f480, f540, last; Android f0, f42, f48, f72, f84, f120–f210, f216–f246, f282, f348, f402, f480, f540, last. Every string in the table matches (names, messages, 9:41, "8 members, 5 online", Close / Recents, 2:34, 0:13, the tab and button labels, Cancel / New Checklist / Send, CREATE, Title / Task placeholders, CHECKLIST / Checklist, Settings, "You can add 28/24/29 more tasks.", both toggle labels, Group Checklist, "N of 5 completed", voter names, and the 5 service messages with curly quotes).
- Region / status bar / theme: iOS is top region with status bar 9:41, which turns black with white glyphs while the sheet is open (f≈40 to past f246, back by f276). Android is top region with **no** status bar. Both are light theme. Confirmed.
- Assets: avatars (group 🎂, Emily, Alice, Martin Lee, Patrick Brown, curly-haired sticker sender), the pug sticker, five custom emoji, wallpaper, gallery photos (Android reeds tile confirmed), Android bot buttons, service-message check icon, tap ring and magnifier bubble, and the dust effect. No missing asset found.
- iOS vs Android: spot-checked nav/action bar, input bar (iOS: 📎 left, sticker icon, mic; Android: smiley, 📎, camera), attach bar contents, gallery camera tile (2 rows on iOS vs 1 on Android), form differences (Send vs CREATE, 28→24 vs 29, ≡ vs ≡ + ×, green vs purple toggles), and ring styles. All confirmed.
- Loop note: the sticker phase at f599 has the horn tip curled, while at f0 it is fully extended. Confirmed.

**What was wrong and has been corrected**
1. iOS #5 / Android #5: the sheet does not just "grow taller by about 20 px". It dips down (top edge y≈128 → ≈208 at f90), springs up past rest (≈111 at f102) and settles at ≈124. This is the same on both platforms. #6 has been updated to match.
2. iOS #9: Send enables between f144 (grey) and f150 (purple), not "≈f145" (refined).
3. iOS #11 / Android #11: the onsets at f219/220 and f233 (two phases of the ring, grow and then contract) were not explained. They are now described.
4. iOS #24: the loop-back is **not** a hard cut to the start scroll position. The remaining history appears above its start offset and slides down into place over f541–≈f564 while the dust plays, and the Today pill fades back in. §6 now matches.
5. iOS #3 and Android #3: the sheet top (iOS said y≈60 at f46, Android y≈60) is at y≈128 (not y≈60). The action-bar colour is ≈#8161A0 (not #7E67A8), dimmed to ≈#684E7E. §2 has been corrected.
6. Android #4: the bar at f42 already has Gallery half off-screen, and the Android scroll is longer, so motion is higher than on iOS. Both are now noted.
7. The freeze-frame range has been tightened to f486–f539 (motion exactly 0.00).
8. §7 now lists small layout differences: at the final hold Android still shows the bottom half of the checklist title under the action bar, and "Here's what we have so far" stays visible longer on Android.
9. #8: noted that the title typing produces no motion onset and is verified on frames only.
