# infinite_reactions — storyboard (iOS + Android)

Sources: `premium_promo_videos/ios/infinite_reactions.mp4` (1170×1754, 990 fr, 16.5 s) and `premium_promo_videos/android/infinite_reactions.mp4` (1176×1754, 1260 fr, 21.0 s), both 60 fps. Frame numbers are SOURCE frame indices. Tap timings are ±3 frames unless stated otherwise; onsets come from `motion.csv`.

Analysis notes:
- Frame index convention: frame n = round(pts_time × 60); the motion value at n is the difference between frames n−1 and n. With this convention iOS `motion.csv` has 1-frame spikes at n ≡ 1 (mod 60) (121, 241, 421, 541, 661, 781, 901) and Android at n ≡ 0 (mod 60) (120, 240, 360, 600, 660, 720 …). (Counted as 0-based CSV rows they are one lower: 120/240… and n ≡ 59.) These are encoder keyframe (GOP=60) artefacts, not events.
- Android also has a near-zero value every 6th frame, but ONLY from #595 to #1189 (595, 601, 607, …, 1177, 1183, 1189); frames 0–594 and 1190–1259 have no duplicates. In that middle stretch (≈9.9–19.8 s) one frame in six is a duplicate, i.e. that part was captured at about 50 fps and resampled to 60. The remake must be true 60 fps throughout.

## 1. Summary
The clip demonstrates the Premium "Infinite Reactions" feature: a Premium user can react with any emoji, including custom/animated emoji from emoji packs, not just the standard reaction set. Each reaction uses its full animated effect, and a user can put several reactions on one message.

Scenario (same on both platforms; the content differs):
1. Long-press a text message in a group chat. The context menu opens with the quick-reaction bar of 7 standard emoji and an expand chevron.
2. Tap the chevron. The full emoji panel opens; scroll through custom-emoji packs and pick a duck emoji. It flies onto the message as a selected reaction (own avatar in the pill), plays a burst effect, and other users' custom reactions pop in next to it.
3. Scroll down. Long-press a second message (a reply), then expand the bar by pulling the menu down. Pick a fox emoji with star eyes. A large full-screen effect follows, with the fox and flying stars, then a confetti burst on the pill. More reactions appear.
4. Scroll down to Henry's message. Tap 4 (iOS) or 3 (Android) existing reaction pills in a row. Each tap adds your reaction (+1, pill turns accent colour) and plays that emoji's effect. On iOS the 4th tap removes the 1st reaction (65 goes back to unselected): a 3-reactions-per-user limit.
5. Scroll back to the top. The scenario ends on the starting screen.

The viewer is meant to notice: custom animated emoji as reactions, the large panel of emoji packs, the effects, and multiple reactions per message.

## 2. Format
### iOS
| property | value |
|---|---|
| pixel size | 1170 × 1754 (390 pt × 584.7 pt @3x) |
| duration | 16.500 s |
| frame count | 990 |
| fps | 60 |
| region | TOP of the phone screen (status bar, nav bar, chat). Confirms the placement fact. |
| status bar | visible. "9:41" left; right side: cellular 4 bars, Wi-Fi, full battery. No carrier, no battery %. |
| theme | light (day). White translucent nav bar; chat wallpaper is a pink → purple → light-blue gradient with a doodle pattern. |
| seam (first vs last) | 5.88107 |
| loop clean | no (seam > 0.5) |

### Android
| property | value |
|---|---|
| pixel size | 1176 × 1754 (392 dp @3x) |
| duration | 21.000 s |
| frame count | 1260 |
| fps | 60 container. The source was about 50 fps with duplicate frames (see notes). |
| region | TOP of the phone screen (status bar area, action bar, chat). Confirms the placement fact. |
| status bar | The area is present (about 0–80 px) but EMPTY: solid header purple, no time and no icons. This is not a standard status bar. |
| theme | light, custom purple action bar (#9563A6-ish); same gradient doodle wallpaper |
| seam (first vs last) | 4.57387 |
| loop clean | no (seam > 0.5) |

## 3. Timeline
### iOS
| # | start | time (s) | end | dur (fr) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 26 | 27 | Idle on chat top: rocket sticker; Charlotte "Weekend is coming 🔥(custom)"; 4 big animated emoji (pink star-eyes, green frog, yellow duck grin, orange fox thinking); Oliver bubble partly visible at bottom | no | All animated stickers and emoji loop (motion ~2) |
| 2 | ~27 | 0.45 | 59 | 33 | Long-press on Charlotte's bubble, centre at about x=430, y=790 px | yes: a translucent blue ring appears at ~#27 and grows, with a lighter centre, over the bubble | ring; stickers keep playing; at ~#55–60 the bubble scales up slightly (press feedback) |
| 3 | 60 | 1.00 | 79 | 20 | Context menu opens. Background blurs/whitens; the reaction bar (👍 👎 ❤️ 🔥 🥰 👏 😁 + chevron) grows from the bubble with "thought" bubble dots; menu Reply/Copy/Pin/Forward/Delete/Select slides in below; nav bar disappears under the blur | ring fades | bar, menu, bubble, blur |
| 4 | 80 | 1.33 | 122 | 43 | Static hold on the menu (reaction emoji play their intro animation, motion ~0.1) | no | emoji in the bar animate once |
| 5 | ~123 | 2.05 | 179 | 57 | Tap on the expand chevron at about x=1047, y=617 px. The button swells into a large purple circle (#126–160); a release ring expands (#162–170); button shrinks (#174–177) | yes: the purple filled circle and expanding ring on the chevron | chevron highlight, ring |
| 6 | 180 | 3.00 | 203 | 24 | Bar expands into the full emoji panel (grid, 8 columns, pack-icon tab row at top). Charlotte's bubble moves down below the panel; the menu disappears | no | panel resize, bubble move |
| 7 | 204 | 3.40 | 279 | 76 | Fast scroll in the panel: first section (standard) → POPULAR → FOX EMOJI → HAND EMOJI → FROG EMOJI | no (scroll is shown without a finger indicator) | panel content scroll, tab row highlight |
| 8 | 280 | 4.67 | 358 | 79 | Second scroll: FROG EMOJI → DUCK EMOJI, decelerating to rest | no | panel scroll |
| 9 | ~340 | 5.67 | 359 | 20 | Press on the grinning duck with sweat drop (DUCK EMOJI section, visible row 4 counting the cut-off top row, column 3; about x=390, y=945 px) | yes: blue ring centred on it (#342–357) | ring |
| 10 | 360 | 6.00 | 383 | 24 | Select. The panel collapses and fades; the chosen duck flies down onto Charlotte's bubble; the chat (with nav bar) un-blurs back to the frame-0 scroll position. The chat is bottom-anchored, so when the reaction row is added Charlotte's bubble grows UPWARD (bubble top 706 → 610 px) and the rocket sticker moves up ~95 px; content below stays put | ring gone | panel, flying emoji, blur, nav bar |
| 11 | 384 | 6.40 | 449 | 66 | Reaction lands. Charlotte's bubble grows a reaction row: selected blue pill [duck + own avatar]. Blue splash/ring burst plus a duck-emoji particle effect fly around (#384–440). Other reactions pop in: [frog + avatar] at ~#396–402 and [pink round face + avatar] at ~#408–414 | no | bubble height, pill, particles, sticker animations |
| 12 | 450 | 7.50 | 478 | 29 | Scroll down (content up) about one screen: Oliver, Emma (reply), Charlotte "Wow…", apple sticker | no | chat scroll |
| 13 | ~479 | 7.98 | 499 | 21 | Long-press on Emma's bubble (centre about x=400, y=680 px) | yes: large faint blue ring over the bubble | ring, bubble scale |
| 14 | 500 | 8.33 | 519 | 20 | Context menu opens for Emma's message: reaction bar, then "♡ 45 Reactions" row with 3 stacked avatars, then Reply/Copy/Pin/Forward/Delete (Select is below the frame edge) | ring fades | blur, bar, menu |
| 15 | 520 | 8.67 | 556 | 37 | Static hold (bar emoji animate) | no | emoji |
| 16 | ~540 | 9.00 | 599 | 60 | Press on the blurred area right of the menu at about x=905, y=665 px and drag down to about x=910, y=820 px (#540–590). The whole preview (bar + bubble + menu) follows with rubber-band resistance, only ~40 px (Emma bubble top 486 → 525 px); the reaction bar stretches taller and its chevron becomes a tall pill, revealing an 8th emoji 🤔 | yes: blue ring at the finger | ring, preview offset, bar stretch |
| 17 | 600 | 10.00 | 615 | 16 | Threshold reached: the bar expands into the full emoji panel; the menu disappears; Emma's bubble moves below the panel | ring fading | panel, bubble |
| 18 | 616 | 10.27 | 640 | 25 | Panel scrolls from the top to the FOX EMOJI section | no | panel scroll |
| 19 | ~630 | 10.50 | 699 | 70 | Press and hold on the fox with star eyes (FOX EMOJI section, row 3, column 4; about x=530, y=1060 px) | yes: blue ring (#630–660), then the emoji itself enlarges ~2× (#660–699, hold-to-preview) | ring, enlarged emoji |
| 20 | 700 | 11.67 | 719 | 20 | Release/select. The panel fades; the big fox flies down onto Emma's message; the chat un-blurs, scrolled so Emma's bubble is in the middle | no | panel, fox, blur |
| 21 | 720 | 12.00 | 779 | 60 | Premium "big" reaction effect: the large star-eyed fox over Emma's bubble, gold stars fly out and outline stars expand across the screen. New pills appear on Emma: [fox 16, selected], [pink 13], [pink 9], [frog 6], [skull + avatar] | no | fox effect, stars, bubble height, pills |
| 22 | 780 | 13.00 | 839 | 60 | Confetti/burst effect on the selected fox pill: small foxes plus coloured shapes and rings | no | particles |
| 23 | 840 | 14.00 | 869 | 30 | Scroll down to Charlotte "Wow…", apple sticker and Henry's message | no | chat scroll |
| 24 | ~872 | 14.53 | 895 | 24 | Tap reaction 1 on Henry (orange fox with mind-blown/exploding head, 65). It becomes selected (blue), 66 at ~#879; effect burst | yes: faint blue ring at the pill (about x=220, y=1520 px) plus an orange ring around the pill | pill, counter, effect |
| 25 | ~896 | 14.93 | 911 | 16 | Tap reaction 2 (pink cherry face, 47 → 48, selected); pink cherry particles | yes, at about x=400, y=1520 | pill, counter, particles |
| 26 | ~912 | 15.20 | 929 | 18 | Tap reaction 3 (red angry "QUACK" duck, whose artwork also cycles to a censored-swearing "&$!#%" banner; 25 → 26, selected ~#927); yellow explosion effect | yes, at about x=585, y=1520 (dark-red ring) | pill, counter, effect |
| 27 | ~930 | 15.50 | 958 | 29 | Tap reaction 4 (purple owl/cat, 12 → 13, selected); purple faces and skull particles. At ~#934–936 reaction 1 drops back to 65, unselected (3-reaction limit) | yes, at about x=770, y=1520 (purple ring) | pills, counters, particles |
| 28 | 959 | 15.98 | 989 | 31 | Fast scroll back to the top, decelerating. Ends on exactly the frame-0 layout. Charlotte's message has NO reactions again (state reset in the edit) | no | chat scroll |

### Android
| # | start | time (s) | end | dur (fr) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | ~50 | 51 | Idle on chat top: 2 big emoji (pink angel cherry, party duck) 9:12; Maria "Weekend is coming 😎(custom pink)" 9:12; rocket sticker 9:15; Charlie bubble with reactions 14/10, 9:14; Alexandra bubble top edge | no | stickers/emoji loop |
| 2 | ~50 | 0.83 | 75 | 26 | Long-press on Maria's bubble (ring centre at about x=700, y=720 px, over "coming" + emoji) | yes: blue ring grows | ring |
| 3 | 76 | 1.27 | 94 | 19 | Popup opens: reaction bar 👍 👎 ❤️ 🔥 🥰 👏 😁 + grey chevron, above the message; white menu card Reply/Copy/Copy Link/Forward/Pin/Delete with icons overlays the chat; background dims purple | ring fades | bar, menu, dim |
| 4 | 95 | 1.58 | ~137 | 43 | Static hold | no | bar emoji animate |
| 5 | ~138 | 2.30 | 208 | 71 | Tap on the chevron (about x=980, y=470 px). The chevron turns purple and swells into a big purple circle (#144–190); release ring at #192–198 | yes: purple circle plus ring | highlight |
| 6 | 209 | 3.48 | 235 | 27 | Bar expands into the emoji panel (pack tab row, then standard rows, then "Recently Used"); the menu disappears; the dim lifts partly | no | panel |
| 7 | 236 | 3.93 | 286 | 51 | Hold on the panel (emoji animate) | no | emoji |
| 8 | 287 | 4.78 | 358 | 72 | Scroll: Recently Used → Cherry Emoji | no | scroll |
| 9 | 364 | 6.07 | 445 | 82 | Scroll: Cherry Emoji → Frog Emoji → Duck Emoji, settles | no | scroll |
| 10 | ~440 | 7.33 | 462 | 23 | Press on the grinning duck with sweat drop (Duck Emoji section, row 2, column 3; about x=440, y=955 px) | yes: pinkish/red translucent ring | ring |
| 11 | 463 | 7.72 | 479 | 17 | Select. The panel fades; the duck flies down to Maria's bubble | no | panel, emoji |
| 12 | ~480 | 8.00 | 545 | 66 | Reaction lands (motion jump at #480; pill visible by #492): selected purple pill [duck + own avatar (young smiling man)] under Maria's text; blue splash plus duck-particle burst. Unlike iOS, Maria's bubble grows DOWNWARD and pushes everything below down ~88 px (rocket 9:15 badge 1285 → 1373 px). Others pop in: [frog + purple-beanie avatar] ~#504–510, [party fox + blonde-woman avatar] ~#516 | no | bubble height, pills, particles |
| 13 | 546 | 9.10 | 593 | 48 | Scroll down: Charlie, Alexandra (reply), Michael, cat sticker | no | scroll |
| 14 | 594 | 9.90 | ~611 | 18 | Hold | no | stickers |
| 15 | ~612 | 10.20 | 636 | 25 | Long-press on Alexandra's bubble (about x=480, y=760 px) | yes: blue ring | ring |
| 16 | 637 | 10.62 | 665 | 29 | Popup opens. The bar now shows custom emoji (yellow 👍, yellow 👎, red cherry, fire face, duck with hearts, green clapping hands, pink cherry laughing with tears) + chevron; same 6-item menu (Delete in black, not red) | ring fades | bar, menu |
| 17 | 666 | 11.10 | ~689 | 24 | Hold | no | emoji |
| 18 | ~690 | 11.50 | 739 | 50 | Press right of the menu (about x=1000, y=640 px) and drag left/down to about x=880–920, y=625 px (#696–744). The popup shifts down only ~20 px; the bar stretches into a taller card and reveals an 8th emoji | yes: purple ring | ring, popup offset |
| 19 | 740 | 12.33 | 779 | 40 | Bar expands into the panel (Recently Used visible) | no | panel |
| 20 | 780 | 13.00 | ~799 | 20 | Hold | no | emoji |
| 21 | ~800 | 13.33 | 885 | 86 | Press and hold on the fox with star eyes (Recently Used row 2, column 4; about x=560, y=850 px — the 2nd panel sits higher, y≈205–1140, than the 1st). The ring shows, then the emoji enlarges (#840–885) | yes: blue ring, then the enlarged emoji | ring, emoji |
| 22 | 886 | 14.77 | 899 | 14 | Select. The panel fades; the fox flies down to Alexandra's bubble | no | panel, fox |
| 23 | 900 | 15.00 | 939 | 40 | Big fox effect with flying/outline stars over Alexandra and Michael | no | effect |
| 24 | 940 | 15.67 | 1004 | 65 | Burst on the selected [fox 12] pill; new pills: [pink 11], [cherry 10], [frog + 2 avatars], [moon + 2 avatars] | no | particles, pills |
| 25 | 1005 | 16.75 | 1040 | 36 | Scroll down to Michael, cat sticker 9:17, Henry 9:18, Daniel | no | scroll |
| 26 | 1041 | 17.35 | ~1051 | 11 | Hold | no | cat sticker |
| 27 | ~1052 | 17.53 | 1067 | 16 | Tap reaction 1 on Henry (fox, 24 → 25, selected purple). The tap ring is visible from ~#1053; the counter/selection changes ~#1077–1080; effect | yes: large faint purple ring (about x=250–280, y=1480) | pill, counter |
| 28 | ~1068 | 17.80 | 1083 | 16 | Tap reaction 2 (cherry). Ring from ~#1068; 24 → 25, selected ~#1095–1098 | yes (about x=415, y=1480) | pill, particles |
| 29 | ~1084 | 18.07 | 1189 | 106 | Tap reaction 3 (purple owl). Ring from ~#1084; 24 → 25, selected ~#1110–1116; purple and cherry particles until ~#1170. Final: 25/25/25 selected, frog 12 unselected. Note: on Android each pill's state change lags its tap ring by ~25 frames | yes (about x=580, y=1480) | pills, counters, particles |
| 30 | 1190 | 19.83 | 1242 | 53 | Fast scroll back to the top (Maria's message again WITHOUT reactions) | no | scroll |
| 31 | 1243 | 20.72 | 1259 | 17 | Idle on the start layout | no | stickers |

## 4. Screens & UI
Screen order (both platforms): group chat "Weekend Plans", then the message context menu with reaction bar, then the expanded reaction emoji panel, then the chat (reaction added), then the second context menu, then the panel, then the chat (big effect), then the chat scrolled to the last message (tapping pills), then the chat at the top.

| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui chrome | status bar | iOS |
| Back | ui chrome | nav bar back button | iOS |
| Weekend Plans | content (chat title) | nav bar title | iOS, Android |
| 256 members, 128 online | ui (pluralised template + numbers) | nav bar subtitle | iOS |
| 256 members, 114 online | ui (template + numbers) | action bar subtitle | Android |
| Charlotte | content (name) | sender name, msg 1 and msg "Wow…" | iOS |
| Weekend is coming + custom emoji (orange fox/grin, animated) | content | message text | iOS |
| 9:23 | content (time) | every message timestamp | iOS |
| Oliver | content | sender name; also the reply-quote author | iOS |
| Are there any events this weekend? + custom frog emoji | content | message text | iOS |
| 22 / 12 | content (counters) | Oliver reactions: purple cat face, pink bunny | iOS |
| Emma | content | sender | iOS |
| What are the events... | content (quote text, differs from the original!) | reply quote in Emma's msg | iOS |
| Telemoji Fest (custom yellow hand emoji before, green frog emoji after) | content | Emma message text | iOS |
| 27 / 18 | content | Emma reactions: fox "WOW", duck tongue | iOS |
| 16, 13, 9, 6 | content | new Emma reactions after the pick: fox star-eyes (selected), pink "OIO", pink cherry, frog; + skull/rainbow pill with avatar | iOS |
| Wow, is this the best motion effect related fest ever? | content | Charlotte message 2 | iOS |
| 20 / 16 | content | its reactions: pink cherry face, skull/ghost | iOS |
| Henry | content | sender | iOS, Android |
| Guys, O M G (O, M, G are coloured letter custom emoji: red O, yellow M, green G) | content | Henry line 1 | iOS, Android |
| Have you heard the farmers vetoed the fest? They said there were too many apple trees around! | content | Henry text | iOS, Android |
| 65 / 47 / 25 / 12 → 65 / 48 / 26 / 13 | content | Henry reactions: mind-blown fox (exploding head), pink cherry, red "QUACK" duck, purple owl | iOS |
| QUACK (cycles to "&$!#%") | content (text inside the emoji artwork) | red duck reaction emoji | iOS |
| Reply / Copy / Pin / Forward / Delete / Select | ui | context menu (Delete in red; separator before Select) | iOS |
| 45 Reactions | ui (pluralised) | context-menu header row with heart icon and 3 avatars | iOS |
| POPULAR / FOX EMOJI / HAND EMOJI / FROG EMOJI / DUCK EMOJI | ui (POPULAR) / content (pack titles, uppercased) | emoji panel section headers | iOS |
| Maria | content | sender | Android |
| Weekend is coming + custom pink sunglasses emoji | content | message | Android |
| 9:12, 9:15, 9:14, 9:16, 9:17, 9:18 | content | timestamps (big emoji + Maria 9:12; rocket 9:15; Charlie 9:14; Alexandra + Michael 9:16; cat 9:17; Henry 9:18) | Android |
| Charlie | content | sender; reply-quote author | Android |
| Are there any events this weekend? + frog emoji | content | Charlie message | Android |
| 14 / 10 | content | Charlie reactions: purple cat face, pink bunny | Android |
| Alexandra | content | sender | Android |
| Are there any events this… | content (auto-truncated quote, single ellipsis glyph) | reply quote | Android |
| Telemoji Fest (clapping-hand emoji before, frog after) | content | Alexandra text | Android |
| 22 / 14 → + 12 (selected), 11, 10, avatar pills | content | Alexandra reactions: fox wink, purple devil-duck; added fox star-eyes, pink face, cherry, frog + 2 avatars, moon + 2 avatars | Android |
| Michael | content | sender | Android |
| Wow, is this the best motion effect related fest ever? | content | Michael text | Android |
| 12 / 10 | content | Michael reactions: pink glasses cherry, laughing duck | Android |
| 24 / 24 / 24 / 12 → 25 / 25 / 25 / 12 | content | Henry reactions: fox, cherry, purple owl, frog | Android |
| Daniel | content | sender (last msg) | Android |
| No, these gentlemen have absolutely no dignity + duck-with-monocle emoji | content | Daniel text | Android |
| Reply / Copy / Copy Link / Forward / Pin / Delete | ui | popup menu with icons (Delete in black) | Android |
| Recently Used / Cherry Emoji / Frog Emoji / Duck Emoji | ui (Recently Used) / content (pack titles) | panel section headers | Android |

UI elements: iOS nav bar (Back chevron + "Back", centred title/subtitle, round group photo right); bubbles with tails (incoming, left avatars); reaction pills (light-blue, selected = solid blue with white count; small reactor avatars inside pills when counts are low). Context menu: blurred/whitened backdrop, reaction capsule with expand chevron, rounded menu card. Emoji panel: rounded card, tab row (recent clock + pack icons), 8 columns, no search field.

Android: purple action bar (← arrow, round group avatar, title/subtitle, ⋮); white incoming bubbles; reaction pills light purple, selected solid purple; popup menu card with Material icons.

## 5. Assets
| type | description | animated | where | platform | source |
|---|---|---|---|---|---|
| sticker | Flame/fox character riding a purple firework rocket, blowing a party horn | yes | first message (iOS top; Android 9:15) | both | Telegram sticker pack (TGS); exact pack unknown |
| sticker | Red apple/peach character with sparkly eyes, laughing | yes | after Charlotte "Wow…" (teal-bg woman) | iOS | Telegram sticker (pack unknown) |
| sticker | Dark-blue cat holding a purple crystal ball, thumbs-up, 9:17 | yes | before Henry | Android | Telegram sticker (pack unknown) |
| animated emoji (big, standalone) | 4 custom emoji: pink round face with star eyes and cyan sprout, green frog block, yellow duck grin, orange fox thinking | yes | message from teal-bg woman | iOS | custom emoji packs (cherry/frog/duck/fox "Telemoji"-style sets) |
| animated emoji (big) | 2: pink angel cherry with halo and wings, yellow duck with party hat and horn | yes | first msg (dark-hair woman) | Android | custom emoji |
| custom emoji (inline) | fox/grin (Charlotte), frog (Oliver/Charlie), yellow hand + frog (Telemoji Fest), O/M/G letters, pink sunglasses face (Maria), duck with monocle (Daniel) | yes | message texts | both | custom emoji packs |
| custom emoji (reactions) | purple cat face, pink bunny, fox WOW, duck tongue, pink cherry, skull/ghost, mind-blown fox, QUACK/"&$!#%" angry duck, purple owl (iOS); purple cat, bunny, fox wink, purple devil, glasses cherry, laughing duck, fox, cherry, owl, frog (Android); picked: duck with sweat drop, fox with star eyes; pop-ins: frog, pink face, OIO pink, rainbow skull, party fox, moon | yes | reaction pills | both | custom emoji packs. Picked emoji must be in the panel's packs |
| standard reactions | 👍 👎 ❤️ 🔥 🥰 👏 😁 (+ 🤔 revealed on stretch) | yes (Telegram animated reactions) | quick bar | both | Telegram bundled/server available reactions |
| emoji packs (panel) | iOS: POPULAR, FOX EMOJI, HAND EMOJI, FROG EMOJI, DUCK EMOJI (+ unnamed first section). Android: Recently Used, Cherry Emoji, Frog Emoji, Duck Emoji | yes | expanded panel | both | custom emoji sets (need offline copies) |
| reaction effects | duck particle burst; big fox "star eyes" effect with flying stars; per-reaction effects for Henry's pills | yes | after picks/taps | both | Telegram generic custom-emoji effect + premium big effects (app-bundled vs server: unknown) |
| avatars (iOS) | rocket sender: young man with yellow frame/glasses; Charlotte: woman in sunglasses + pink cap; teal-bg woman (big emoji + apple sticker); Oliver: dark-haired man, teal bg; Emma: person in purple beanie photographing, teal jacket; Henry: man in cap, red jacket; own avatar in pill: blonde woman; reactor avatars (dog/dark-hair woman/etc.); 3 avatars in "45 Reactions"; group: hot-air-balloon city photo | no | various | iOS | custom photos (stock) |
| avatars (Android) | dark-hair woman hand on face; Maria: woman in yellow hoodie; bearded man with glasses in neon light (rocket + Henry); Charlie: purple beanie/camera person; Alexandra: auburn-hair woman; Michael: young man in cap, red jacket; teal-bg woman (cat sticker); Daniel: not visible; own avatar in selected pills: young smiling man; reactor avatars in pills (purple-beanie person, blonde woman, others in the 2-avatar frog/moon pills); group avatar: pink cherry with glasses on yellow | no | various | Android | custom photos; group avatar is a custom image |
| wallpaper | pink-purple-blue gradient with doodle pattern (default Telegram pattern wallpaper) | yes on iOS (pattern drifts slightly) | chat background | both | Telegram built-in wallpaper |
| icons | menu icons (reply, copy, link, forward, pin, trash, select), heart, back chevron, ⋮; panel tab row: recent (clock) icon followed by pack thumbnails (fox, hand, frog, duck, cherry, moon, pink cat …) | no | menus | both | app bundled / pack thumbnails |
| other | context-menu "thought bubble" dots linking the reaction bar to the bubble | yes | context menu | both | app UI |
| tap indicator | translucent ring (blue / purple / pink); filled purple circle on the chevron tap | yes | taps | both | post-production overlay |

## 6. Loop
- Seam: iOS 5.88, Android 4.57. Neither loops cleanly.
- What differs: the layout is identical, because both clips end with a scroll back to the frame-0 scroll position. The differences are sticker/emoji animation phase (rocket sticker and big emoji are at different frames), the wallpaper pattern (fainter/washed out in the last frames, from motion blur or encoding), and the scroll still decelerating on the iOS last frame (motion 2.5 at #988).
- Cheat in the original: during the final scroll, the first message (Charlotte/Maria) has NO reactions, although the duck and others were added at beat 2. The end segment is a cut to a fresh state.
- Remake requirements:
  1. Make the end state equal the start state. Either undo the first reaction before the scroll-up (not visible), or design frame 0 to already show the end state.
  2. Better option: reset all demo state at the loop point and use a short cross-dissolve on the end scroll. Or end the scroll on a frame whose sticker and emoji phases match frame 0: loop the sticker animation lengths to divide the clip length, or freeze stickers on a phase at the start and end.
  3. The scroll must settle completely 2–3 frames before the end. Pin the wallpaper motion/parallax off, or keep it identical.
  4. Henry's reactions (and the second message) are off-screen at the start, so they don't affect the seam, but the first message's reactions do.

## 7. iOS vs Android
- Names/content: iOS Charlotte/Oliver/Emma/Charlotte/Henry; Android Maria/Charlie/Alexandra/Michael/Henry/Daniel. Group subtitle 128 online (iOS) vs 114 online (Android). Times 9:23 everywhere (iOS) vs 9:12–9:18 (Android).
- Quote text: iOS "What are the events..." (doesn't match the quoted message); Android "Are there any events this..." (real truncation).
- Second message's emoji: iOS hand + frog; Android clapping hand + frog. Big emoji: 4 (iOS) after Charlotte vs 2 (Android) before Maria. Stickers: iOS apple, Android blue cat.
- Order: iOS = rocket sticker, Charlotte, big emoji, Oliver, Emma, Charlotte 2, apple sticker, Henry. Android = big emoji, Maria, rocket, Charlie, Alexandra, Michael, cat sticker, Henry, Daniel.
- Menu: iOS has "45 Reactions" header for the 2nd message, plus a Select item; Android has Copy Link and no reactions header.
- 2nd context bar: iOS standard emoji; Android shows custom emoji (recent).
- Panel packs: iOS scrolls POPULAR → FOX → HAND → FROG → DUCK; Android Recently Used → Cherry → Frog → Duck. iOS picks the fox from the FOX EMOJI section; Android picks it from Recently Used.
- Final pill taps: iOS 4 taps (65→66, 47→48, 25→26, 12→13, then the first reverts to 65: limit of 3); Android 3 taps (24→25 ×3) on fox, cherry, owl; frog 12 untouched.
- Length: iOS 16.5 s / 990 fr; Android 21.0 s / 1260 fr. Android holds are longer (e.g. chevron press 138–208 vs 123–179).
- Status bar: iOS shows a real status bar (9:41); Android shows an empty purple area.
- Reaction-row growth: iOS bubbles grow upward (content above moves up); Android bubbles grow downward (content below moves down).
- Sender-name colours differ (iOS Henry red, Android Henry blue; iOS Charlotte violet, Android Maria green). Android menu Delete is black; iOS Delete is red.
- Android source has 1-in-6 duplicate frames between #595 and #1189 (≈50 fps capture there); the rest of Android and all of iOS are genuine 60.

## 8. Old-design elements
- iOS: opaque white nav bar with a text "Back" button. Current iOS Telegram uses a Liquid Glass-style floating nav and back button; whether the "Back" text is shown is unknown.
- iOS context menu: whitened blur backdrop, rectangular menu card with "Select" separator. Current menus have a different material, corner radius and item set (for example, an added "Copy Link", "Translate", "Report", "Save to…"). Unknown exactly.
- iOS reaction pills: light-blue tint, blue counters. The current style may differ in tint/shape.
- The expand chevron in a grey circle, and the pull-down-to-expand stretch behaviour: may have changed.
- The emoji panel had no search bar and no category bar. Current panels have a search field and a different tab row.
- Android: solid purple action bar with a custom theme colour and an empty status bar area. Current Android has an edge-to-edge status bar with icons, a new chat header/avatar layout and new popup menu styling (Material 3 icons, rounded card), and the reaction bar shape has changed.
- Android menu item set (Copy Link, Pin…) and order may differ.
- Bubble tails/shape and font: San Francisco on iOS, Roboto on Android. The new designs may change bubble radius.
- Wallpaper: same default pattern, but the current gradient colours and pattern are unknown.

## 9. Demo-mode requirements
- Account: Premium active (required for custom-emoji reactions and multiple reactions). Own avatar photo.
- Group "Weekend Plans": 256 members, N online (template), group photo. Reactions allowed: all, including custom emoji. Max reactions per user: 3 (to reproduce the iOS deselect).
- Seeded messages (see Section 4), with sender avatars, custom-emoji entities in text, big standalone emoji, stickers, reply quote, and pre-existing reactions with counts plus reactor avatars ("recent reactors"). The "45 Reactions" seen-list with 3 avatars on iOS.
- Offline: custom emoji sets (Fox, Hand, Frog, Duck, Cherry, POPULAR / Recently Used lists), their animation files, reaction effect animations (generic custom-emoji effect plus premium big effect), the available-reactions list, and sticker files.
- Scripted "other users" reactions popping in after your pick (2 on msg 1, 4–5 on msg 2) at fixed timings.
- Scripted interactions (60 fps):
  - long-press msg 1 (~33 fr)
  - hold
  - tap chevron
  - 2 scrolls in the panel with exact landing positions
  - tap duck
  - scroll chat
  - long-press msg 2
  - press-and-drag-down to expand
  - scroll the panel to the fox (iOS)
  - hold fox (preview enlarge), release
  - scroll to Henry
  - 3–4 pill taps ~20 fr apart
  - fast scroll back to top
- Tap indicator overlay rendered in-app or in post.
- Status bar: iOS 9:41 with full signal/Wi-Fi/battery. Android: standard status bar (the user requires one for top-region clips), not the empty purple band.
- Screen 402 pt wide on both platforms; output 780×1170.

## 10. Localization
UI strings (language pack):
- Back
- "%d members, %d online"
- Reply, Copy, Copy Link, Pin, Forward, Delete, Select
- "%d Reactions"
- POPULAR / Recently Used

Content strings (need a translation per language):
- Chat title "Weekend Plans"
- All names (Charlotte, Oliver, Emma, Henry, Maria, Charlie, Alexandra, Michael, Daniel). Localise or keep the per-language name list.
- Messages:
  - "Weekend is coming"
  - "Are there any events this weekend?"
  - "What are the events..." / "Are there any events this..." (quote: should come from the actual quoted text)
  - "Telemoji Fest"
  - "Wow, is this the best motion effect related fest ever?"
  - "Guys, OMG"
  - "Have you heard the farmers vetoed the fest? They said there were too many apple trees around!"
  - "No, these gentlemen have absolutely no dignity"
- Emoji pack titles (FOX/HAND/FROG/DUCK/Cherry Emoji) are set titles; they may stay English or be localised.
- The "O M G" letter emoji and the "QUACK" text inside an emoji are artwork and will not be localised (consider replacing them per language).

Length risks:
- Longer translations of Henry's message and "Wow…" change bubble heights, which moves the reaction rows. Pill tap coordinates must come from layout, not fixed pixels.
- The scroll distances must land so that the same messages are visible.
- The context menu width grows with long items (e.g. German "Weiterleiten").
- "45 Reactions" pluralisation differs per language.
- The group subtitle can wrap or truncate.

## 11. Verification
Independent check against the frames, `motion.csv`, `seam.txt` and ffprobe of both originals.

What was checked:
- ffprobe: iOS h264 1170×1754, 60/1, 16.500 s, 990 frames; Android h264 1176×1754, 60/1, 21.000 s, 1260 frames, both yuv420p. Matches Section 2.
- Seam: iOS 5.88107, Android 4.57387 (seam.txt). Matches. Last frames confirm the layout equals frame 0 and the first message has no reactions (iOS last.png, Android #1248).
- Region / status bar / theme: iOS TOP with a real status bar (9:41, 4-bar cellular, Wi-Fi, full battery), light theme. Android TOP with an empty purple status-bar band (no time/icons), light theme with purple action bar. Confirmed.
- Motion onsets (value > 0.3 after ≥ 10 frames ≤ 0.3, frame = pts×60). iOS: #121 (GOP spike, coincides with chevron tap row 5 at ~123), #171 (release ring / button shrink, row 5), #537 (drag start, row 16 at ~540). Android: #164 (chevron purple-circle swell inside row 5). All explained; no unexplained onsets. Both clips are animated almost continuously (stickers), so the remaining rows were checked against the large motion jumps instead (iOS 61, 181, 205, 281, 361, 451, 501, 601, 617, 701, 721, 841, 960; Android 73, 210, 287, 364, 464, 480, 546, 638, 741, 887, 940, 1006, 1191). All fall within ±6 frames of a row start except Android #480, which is now the start of row 12.
- Rows without their own motion onset (masked by sticker animation or by a decelerating scroll, verified visually instead): iOS rows 2, 9, 13, 24–27; Android rows 2, 10, 15, 18, 21, 27–29.
- Strings: compared verbatim on iOS f_00000, f_00096, f_00198, f_00486, f_00528, f_00642, f_00834, f_00876 and Android f_00000, f_00114, f_00264, f_00450, f_00624, f_00720, f_00996, f_01062. All names, messages, times, counters and menu items in Section 4 match (Back, Weekend Plans, 256 members, 128/114 online, Charlotte/Oliver/Emma/Henry, Maria/Charlie/Alexandra/Michael/Henry/Daniel, all 9:23 on iOS and 9:12–9:18 on Android, 22/12, 27/18, 16/13/9/6, 20/16, 65/47/25/12, 14/10, 22/14, 12/11/10, 12/10, 24/24/24/12, 45 Reactions, POPULAR / FOX EMOJI / Recently Used / Duck Emoji, Reply/Copy/Pin/Forward/Delete/Select, Reply/Copy/Copy Link/Forward/Pin/Delete).
- iOS vs Android differences in Section 7 spot-checked on the frames above: confirmed.

What was wrong and is now corrected:
1. Analysis notes: GOP-spike frame numbers were one frame early under the pts convention (iOS ≡ 1, Android ≡ 0 mod 60); the Android duplicate-frame pattern covers only #595–1189, not the whole clip (the remaining Android frames are genuine 60 fps).
2. iOS row 9: duck tap position was (430, 850); measured ring centre is ~(390, 945), row 4 col 3.
3. iOS row 10: the chat does not return exactly to the frame-0 layout after the pick; Charlotte's bubble grows upward and the rocket moves up ~95 px (bottom-anchored list).
4. iOS row 16: the finger starts at ~(905, 665) and drags to ~(910, 820); the preview moves only ~40 px (rubber band), not ~60 px with the finger at (910, 880).
5. iOS Henry reaction 1 is a mind-blown fox (exploding head), not a "fox with hat"; the QUACK duck also shows a "&$!#%" frame; tap rings on the pills are coloured (orange / dark red / purple), added. Revert of reaction 1 is at ~#934–936.
6. Android row 10: duck tap position was row 2 col 2 at (480, 840); it is row 2 col 3 at ~(440, 955).
7. Android rows 11–12: the duck lands at ~#480 (motion jump), not #487; Maria's bubble grows downward and pushes content down ~88 px; pop-in avatars identified.
8. Android row 16: 2nd bar item 5 is a duck with hearts, not a party duck; Delete is black.
9. Android row 18: press at ~(1000, 640) and drag left/down to ~(880–920, 625); popup shifts ~20 px (was "x=1000, y=580→620, ~30 px").
10. Android row 21: fox position was (570, 1080); measured (560, 850). The 2nd panel sits higher than the 1st.
11. Android rows 26–29: tap starts were ~15–20 frames late. Tap rings start at ~#1052, ~#1068, ~#1084; the counters change ~25 frames after each ring (~#1078, ~#1096, ~#1112).
12. Assets: added the Android own avatar (young smiling man) and reactor avatars, the emoji-panel tab-row pack thumbnails, and the context-menu "thought bubble" dots. Android quote uses the single ellipsis glyph "…".

Not verified / uncertain: the iOS quote "What are the events..." may be three dots or "…" (not distinguishable at this resolution); exact emoji identities inside packs are approximate because they are animated.
