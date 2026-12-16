# emoji_status: storyboard (iOS + Android)

Sources: `premium_promo_videos/ios/emoji_status.mp4`, `premium_promo_videos/android/emoji_status.mp4`.
All frame numbers are SOURCE frame indices at 60 fps (frame N = N/60 s). Motion onsets come from motion.csv. Row k of motion.csv is the diff of frame k against frame k-1, with k counted from 1. Tap-ring onsets were read from 3-frame-step tiles and are accurate to ±2 frames.

## 1. Summary

The clip demonstrates **Emoji Status** (Premium): the user can put any emoji, including animated custom emoji from packs, next to their name in place of the Premium star, optionally for a limited time, and everyone sees it wherever the name appears. The scenario has four parts:
1. On her own profile, Elizabeth taps **Set Emoji Status**, picks a game controller from the default statuses, and it flies next to her name with a particle burst.
2. She taps the status again, scrolls the picker down into the **Duck Emoji** pack, long-presses the graduation-cap duck, and picks **Set for 2 days** in the duration menu. The duck flies to her name with a burst.
3. In the chat list, the title shows her new status. Her contacts' Premium stars turn into their own statuses one after another (gift, palm tree, mask duck), each with a coloured ring burst.
4. In the group "Digital Nomads" the statuses appear next to sender names in bubbles. She joins the video chat, and each participant's status plays its effect in the participant list.
The clip ends back on the profile with the plain star, ready to loop.

The viewer should notice four things: the status replaces the star, animated custom emoji can be statuses, a status can have a duration, and the status is visible to others (in chat lists, messages and group calls).

## 2. Format

| Property | iOS | Android |
|---|---|---|
| Pixel size | 780 × 1170 | 720 × 1074 |
| Duration | 20.017 s | 19.500 s |
| Frame count | 1201 (0–1200) | 1170 (0–1169) |
| fps | 60 | 60 |
| Region | TOP of phone screen (status bar, nav bar, content). Confirmed | TOP of phone screen (drawer header / action bar at top). Confirmed |
| Status bar visible | YES: "9:41", 4-bar cellular, Wi-Fi, full battery. Dark glyphs on light screens; white glyphs on black during the video-chat sheet (930–1160) | NO: the top ~60 px are present but empty. The blue header colour runs under the status bar area and no icons are shown (also the dark area in the video chat) |
| Theme | Light. The Video Chat sheet is dark by design | Light. The Video Chat screen is dark by design |
| Seam (first vs last, 0–255) | 0.755 | 0.898 |
| Loop clean | Visually yes: a 6× amplified diff of first.png vs last.png is black. Numerically not perfect (>0.5), from encoding noise; the clip ends with a 30-frame static hold equal to frame 0 | Visually yes: the amplified diff is black. Numerically not perfect (>0.5): the final drawer slide-in is still settling on the last frame (motion 0.20 on frame 1169) and there is no closing hold |

The new requirement is 780 × 1170 output with a 402 pt-wide screen on both platforms and a standard status bar (top-region clip). The old Android clip is 720 × 1074 and has no status bar, so it must be re-framed.

## 3. Timeline

Tap indicator (both platforms): a soft, translucent light-blue thick ring (outer diameter ~380 px, band ~90 px wide on the 780-px iOS frame; e.g. iOS frame 66). It scales/fades in over ~3–6 frames, then contracts onto the touch point (to ~200 px) over the next ~10–15 frames and fades; the contraction phase is itself a small motion onset in motion.csv (Android 68 and 233). For the long-press it stays on the target until the preview opens. No indicator is shown for scrolls, the drawer closing, chat opening or the final transitions.

### iOS

| # | start | time (s) | end | dur (f) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 64 | 65 | Settings/profile screen. The "Set Emoji Status" row pulses: the card, icon and label scale up (~1.15×, label looks bold) over 0–30, then scale back to normal over 31–64 | no | Set Emoji Status card |
| 2 | 53 | 0.88 | 79 | 27 | Tap on "Set Emoji Status" | yes: ring on the Set Emoji Status row (centre ~x=393,y=540 of 780×1170, i.e. on the word "Emoji") | ring |
| 3 | 78 | 1.30 | 100 | 23 | Emoji-status popover opens under the name. It grows from the star, with thought-bubble dots trailing from the star. It shows the category tab row (Recent clock selected + pack icons), the default status grid (3 rows × 8; the 24th cell is the "+25" chip) and the "DUCK EMOJI" section header with 2 rows of ducks | no | popover scale/fade; grid emoji start animating |
| 4 | 99 | 1.65 | 119 | 21 | Tap on the game controller (row 2, col 2 of the default grid) | yes: ring on 🎮 | ring; animated emoji |
| 5 | 120 | 2.00 | 140 | 21 | Popover fades out. The controller enlarges (~2×) and flies to the slot right of "Elizabeth", replacing the blue star. The row label crossfades to "Change Emoji Status" (~124–131) | no | popover, flying emoji, star → controller, row label |
| 6 | 143 | 2.38 | 218 | 76 | Status-set effect: a burst of ~10 controller copies plus colourful confetti (cubes, triangles, dots, soft colour blobs) around the name and avatar, then fading | no | particles |
| 7 | 219 | 3.65 | 230 | 12 | Last particles fade; static on frame 230 | no | particles |
| 8 | 219 | 3.65 | 244 | 26 | Tap on the controller status next to the name | yes: ring on the status emoji | ring |
| 9 | 242 | 4.03 | 265 | 24 | Popover opens again (same layout) | no | popover |
| 10 | 266 | 4.43 | ~412 | ~147 | Fast scripted fling of the picker grid upward. It passes the default statuses and goes through the whole Duck Emoji pack, decelerating, until "HAND EMOJI" shows near the bottom. The category tab bar switches its highlight to the duck tab. Grid emoji keep animating | no | grid scroll, tab highlight, animated emoji |
| 11 | 413 | 6.88 | 465 | 53 | Long-press on the graduation-cap duck (last full row, col 6) | yes: ring appears ~413, contracts and stays on the duck (long press) | ring; animated emoji |
| 12 | 466 | 7.77 | 490 | 25 | Preview: the whole screen blurs. The grad duck is shown enlarged (~3×) and animating above a context menu: "Set for 1 hour / Set for 2 hours / Set for 8 hours / Set for 2 days / Other" | no | blur, enlarged duck (animated), menu scale-in |
| 13 | 490 | 8.17 | 512 | 23 | Tap on "Set for 2 days" | yes: ring on "Set for 2 days" | ring; duck |
| 14 | 510 | 8.50 | 528 | 19 | Menu collapses and fades. The duck shrinks and flies to the status slot next to "Elizabeth". The blur clears | no | menu, duck, blur |
| 15 | 532 | 8.87 | 607 | 76 | Status-set effect for the grad duck: ~10 duck copies plus purple/blue sparkles and rings burst around the name and avatar | no | particles |
| 16 | 608 | 10.13 | 630 | 23 | Static hold: profile with grad-duck status, "Change Emoji Status" | no | none |
| 17 | 631 | 10.52 | 650 | 20 | Transition to the Chats tab. The settings layer slides right and fades out while the chat list fades in. This is an edited crossfade, not the in-app tab switch | no | both layers |
| 18 | 651 | 10.85 | 703 | 53 | Chat list. The title is "Chats" + own grad-duck status. Monica's blue star does a 3D flip/spin and turns purple (and larger) over ~650–712, then returns to the blue star. Sydney's star starts the same purple flip ~680. These flips are low-luma (motion.csv stays <0.1 over 651–706), so they produce no motion onset | no | Monica's star, Sydney's star |
| 19 | 704 | 11.73 | 731 | 28 | Sydney's star is replaced by a 🎁 gift (custom emoji), with a green ring burst plus small green circles | no | Sydney badge, ring |
| 20 | ~714 | 11.90 | 760 | ~47 | Katie's star flips purple (~714–732), then becomes a palm tree (blue status icon) with a blue ring burst plus "×/+" sparks (733–760) | no | Katie badge, ring |
| 21 | ~740 | 12.33 | ~800 | ~60 | Brian's star flips purple (~740–757), then becomes a duck-with-medical-mask: a yellow fill blob ~758–762, then a yellow ring plus dots expands (motion onset 769) and fades; the faint ring is still visible at 792 and gone by ~800 | no | Brian badge, ring |
| 22 | ~800 | 13.33 | 809 | ~10 | Static hold on the chat list (motion <0.05 from 783; the yellow ring finishes fading ~783–800) | no | none |
| 23 | 810 | 13.50 | 830 | 21 | Transition into the group "Digital Nomads": the chat list fades out, the chat fades in while scaling down from ~1.1× (edited crossfade-zoom). No tap; the group is not in the visible list | no | both layers |
| 24 | 830 | 13.83 | 905 | 76 | Group chat. The animated sticker (orange cat with party hat blowing a party horn, confetti) plays and loops; the loop has a ~15-frame pause (886–900) and restarts at 901 (motion onset 903, together with the JOIN ring fade-in). Everything else is static | no | sticker |
| 25 | ~906 | 15.10 | 931 | ~26 | Tap on "JOIN" in the Video Chat bar (ring first visible ~906–908, full at 911) | yes: ring on JOIN | ring; sticker |
| 26 | 930 | 15.50 | 956 | 27 | The dark Video Chat sheet slides up from the bottom. The chat recedes into a scaled card behind it (iOS sheet presentation) and the status bar turns white-on-black | no | sheet, background card |
| 27 | 957 | 15.95 | 1018 | 62 | Katie's palm status plays the status effect: palm copies burst up over the header, with an orange ring and purple arcs | no | particles |
| 28 | 1019 | 16.98 | 1080 | 62 | Brian's mask-duck status effect: mask-duck copies burst, with a blue/purple ring | no | particles |
| 29 | 1081 | 18.02 | 1153 | 73 | Elizabeth's grad-duck status effect: duck copies, a blue ring and sparkles spill down over "Invite Members" | no | particles |
| 30 | 1155 | 19.25 | 1170 | 16 | The sheet slides down. Behind it is the Settings screen as a scaled rounded card (composited; it was the chat in reality), which expands to full screen. The status is back to the blue star with "Set Emoji Status" | no | sheet, card scale |
| 31 | 1171 | 19.52 | 1200 | 30 | Static hold, identical to frame 0 (loop point) | no | none |

### Android

| # | start | time (s) | end | dur (f) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.00 | 5 | 6 | Static: navigation drawer open over the chat list (motion <0.1 until frame 6) | no | none |
| 2 | 6 | 0.10 | ~58 | ~53 | The "Set Emoji Status" drawer item pulses: grows ~6–22 (motion onset 11), holds enlarged 23–38 (quiet), shrinks 39–~55 (motion onset 39). Unlike iOS (no hold), Android holds the enlarged state ~16 frames | no | drawer item |
| 3 | 55 | 0.92 | 75 | 21 | Tap on "Set Emoji Status": ring fades in 55–58, then contracts 66–75 (motion onset 68) | yes: ring on the drawer item | ring |
| 4 | 76 | 1.27 | 100 | 25 | Popover opens under the name in the drawer header (dots tail from the star); it pops in abruptly at 76 (motion jumps to 3.25), not the gradual iOS grow. Section header "Duck Emoji" (title case) | no | popover |
| 5 | ~100 | 1.67 | 118 | ~19 | Tap on 🎮 (row 2, col 2); ring first visible ~100–101 | yes: ring on 🎮 | ring |
| 6 | 121 | 2.02 | 140 | 20 | Popover closes. The controller enlarges and flies to the name, replacing the star | no | popover, emoji |
| 7 | 143 | 2.38 | ~212 | ~70 | Controller status-set burst plus confetti in the header (last confetti dots until ~219) | no | particles |
| 8 | ~220 | 3.67 | 243 | ~24 | Tap on the controller status in the drawer header: ring fades in ~220–225, contracts 233–240 (motion onset 233) | yes: ring on the status | ring |
| 9 | 241 | 4.02 | 265 | 25 | Popover reopens. The section header now reads "DUCK EMOJI" (upper case) | no | popover |
| 10 | 266 | 4.43 | ~412 | ~147 | Scripted fling through the Duck Emoji pack down to "HAND EMOJI" (same distance and curve as iOS) | no | grid, tab highlight |
| 11 | 418 | 6.97 | 460 | 43 | Long-press on the grad duck (last row, col 6) | yes: ring held on the duck | ring |
| 12 | 461 | 7.68 | 490 | 30 | Blur. The enlarged duck and the duration menu appear: "Set for 1 hour / Set for 2 hours / Set for 8 hours / Set for 2 days / Other" | no | blur, duck, menu |
| 13 | 490 | 8.17 | 508 | 19 | Tap on "Set for 2 days" | yes: ring | ring |
| 14 | 510 | 8.50 | 528 | 19 | Menu collapses; the duck flies to the name | no | menu, duck, blur |
| 15 | 531 | 8.85 | 597 | 67 | Grad-duck status-set burst | no | particles |
| 16 | 600 | 10.00 | 627 | 28 | The drawer slides closed to the left (600–614) and the scrim fades. Chat list with "Telegram" + grad duck in the action bar. Monica's star flip starts ~609 | no | drawer, scrim, Monica badge |
| 17 | 628 | 10.47 | 664 | 37 | Chat list. Monica's star finishes its purple flip (~609–660) and returns to blue. Sydney's star flips purple ~640–664 | no | badges |
| 18 | 665 | 11.08 | 691 | 27 | Sydney → 🎁 gift, green ring burst | no | badge, ring |
| 19 | ~670 | 11.17 | 720 | ~51 | Katie's star flips (~670–692), then → palm, blue ring burst (693–720) | no | badge, ring |
| 20 | ~700 | 11.67 | 748 | ~49 | Brian's star flips (~700–723), then → mask duck, yellow ring burst (724–748) | no | badge, ring |
| 21 | 749 | 12.48 | 768 | 20 | Static hold | no | none |
| 22 | 769 | 12.82 | 786 | 18 | Opens "Digital Nomads": the hamburger icon morphs into a back arrow and the chat slides/fades in from the right (in-app style transition, no tap; the group is not in the visible list) | no | action bar, both layers |
| 23 | 786 | 13.10 | ~876 | ~91 | Group chat, sticker animation looping; loop pause 846–860, restart at 861 (motion onset 863) | no | sticker |
| 24 | ~877 | 14.62 | 900 | ~24 | Tap on "Join" (ring first visible ~877–878, full at 882) | yes: ring on Join | ring |
| 25 | 900 | 15.00 | 928 | 29 | The dark Video Chat screen slides up from the bottom over the chat | no | screen |
| 26 | 929 | 15.48 | 990 | 62 | Katie's palm status effect | no | particles |
| 27 | 991 | 16.52 | 1049 | 59 | Brian's mask-duck status effect | no | particles |
| 28 | 1050 | 17.50 | 1115 | 66 | Elizabeth's grad-duck status effect | no | particles |
| 29 | 1116 | 18.60 | 1139 | 24 | Static hold (motion <0.15) | no | none |
| 30 | 1140 | 19.00 | 1169 | 30 | Composite transition: the Video Chat slides out to the right (1140–~1150), revealing the chat list, in which all four contacts already show the plain blue star again while the action-bar title still shows "Telegram" + grad duck (visible 1142–1146); the drawer slides in from the left over it (1143–~1160) and lands on the frame-0 state (star status, "Set Emoji Status"). Residual settling 1161–1169 (motion 0.1–1.3; 0.20 on the last frame) | no | video chat, drawer, scrim |

## 4. Screens & UI

Screens in order. iOS: Settings (own profile) → status picker popover → Settings → picker (scrolled) → long-press preview with duration menu → Settings → Chats list → group chat "Digital Nomads" → Video Chat sheet → Settings. Android: drawer over chat list → picker popover → drawer → picker (scrolled) → preview + duration menu → drawer → chat list → group chat → Video Chat screen → drawer.

| text | kind | where | platform |
|---|---|---|---|
| 9:41 | ui chrome | status bar | iOS |
| Edit | ui | Settings nav bar right | iOS |
| (QR code icon) | ui | Settings nav bar left | iOS |
| Elizabeth | content | profile name; drawer header; video chat row | both |
| +44 0123 45689 • @beth | content | under the name (Settings) | iOS |
| +44 0123 45689 | content | drawer header under the name | Android |
| Set Emoji Status | ui | Settings row (iOS); drawer item (Android) | both |
| Change Emoji Status | ui | Settings row after a status is set (iOS only; Android keeps "Set Emoji Status") | iOS |
| Saved Messages | ui | Settings row; drawer item; chat list row | both |
| Recent Calls | ui | Settings row | iOS |
| Devices | ui | Settings row | iOS |
| 3 | content | Devices counter | iOS |
| Folders | ui | Settings row | iOS |
| Notifications and Sounds | ui | Settings row | iOS |
| Privacy and Security | ui | Settings row (cut at bottom) | iOS |
| New Group | ui | drawer item | Android |
| Contacts | ui | drawer item | Android |
| Calls | ui | drawer item | Android |
| People Nearby | ui | drawer item | Android |
| Settings | ui | drawer item | Android |
| (moon icon, expand chevron) | ui | drawer header | Android |
| Bots / Sun / 10:30 / 1 / 2 / Mon / …ay? / …rvatory tests | ui+content | chat list visible behind the drawer scrim | Android |
| DUCK EMOJI | ui (pack title from server) | picker section header (iOS both times; Android 2nd opening) | both |
| Duck Emoji | ui (pack title) | picker section header, 1st opening | Android |
| HAND EMOJI | ui (pack title) | picker section header after the scroll | both |
| +25 | ui | "show more" chip at the end of the default statuses | both |
| Set for 1 hour | ui | duration menu | both |
| Set for 2 hours | ui | duration menu | both |
| Set for 8 hours | ui | duration menu | both |
| Set for 2 days | ui | duration menu (tapped) | both |
| Other | ui | duration menu | both |
| Edit | ui | Chats nav bar left | iOS |
| Chats | ui | Chats nav title (+ own status emoji) | iOS |
| (compose icon) | ui | Chats nav bar right | iOS |
| Search | ui | search field placeholder | iOS |
| All Chats | ui | folder tab (selected) | iOS |
| All | ui | folder tab (selected) | Android |
| Telegram | ui | action bar title (+ own status emoji) | Android |
| Work | content (folder name) | folder tab | both |
| Groups | content (folder name) | folder tab | both |
| 2 | content | badge on the Groups tab | iOS |
| Channels | content (folder name) | folder tab | both |
| Bots | content (folder name) | folder tab | both |
| Saved Messages | ui | pinned chat title | both |
| docs.pdf | content | Saved Messages preview (paperclip icon) | both |
| Sun | ui (date) | Saved Messages time | both |
| Monica Woods | content | chat list; bubble sender; video chat row | both |
| What are we doing for Jen’s birthday on Friday? | content | Monica's preview and message (typographic apostrophe ’) | iOS |
| What are we doing for Jen’s bday? | content | Monica's preview and message (typographic apostrophe ’) | Android |
| 9:41 | content (time) | chat list times, bubble times | iOS |
| 10:30 | content (time) | chat list times, bubble times | Android |
| 1 | content | Monica's unread badge (blue iOS, green Android) | both |
| Sydney Parks | content | chat list; bubble sender | both |
| 🎉 in the office? | content | Sydney's preview and message (party-popper emoji + text) | both |
| Katie | content | chat list; bubble sender; video chat row | both |
| Let’s do that! | content | Katie's preview and message (typographic apostrophe ’) | both |
| 2 | content | Katie's unread badge (blue iOS; grey = muted on Android) | both |
| Brian Garner | content | chat list; video chat row | both |
| Sticker | ui | Brian's preview (with the sticker thumbnail) | both |
| Garth Yates | content | chat list row 6 | Android |
| Latest gravitational wave observatory tests | content | Garth's preview | Android |
| Mon | ui (date) | Garth's time | Android |
| 3 | content | back-button unread badge in the chat | iOS |
| Digital Nomads | content | group title | both |
| 24 members, 7 online | ui (pluralised, with numbers) | group subtitle | both |
| Video Chat | ui | group-call bar title; call screen title | both |
| 3 participants | ui | group-call bar subtitle | both |
| JOIN | ui | group-call bar button | iOS |
| Join | ui | group-call bar button | Android |
| Today | ui | date pill | both |
| 4 participants | ui | Video Chat sheet subtitle | iOS |
| speaking | ui | Katie's call status (green) | both |
| 23 y.o. designer from San Francisco | content (bio) | Brian's call row | both |
| listening | ui | Monica's call status | both |
| tap to add bio | ui | Elizabeth's call row (blue on iOS, grey on Android) | both |
| Invite Members | ui | call list footer (blue on iOS, grey on Android) | both |
| video | ui | call button label | iOS |
| Camera | ui | call button label | Android |
| Unmute | ui | big mic button label | both |
| leave | ui | call button label | iOS |
| Leave | ui | call button label | Android |
| (••• menu, collapse chevron) | ui | Video Chat sheet header | iOS |
| (back arrow, ⋮ menu) | ui | Video Chat header; chat header | Android |

## 5. Assets

| type | description | animated | where used | platform | source |
|---|---|---|---|---|---|
| avatar | Elizabeth: young woman with long curly dark hair blown by wind, white T-shirt, city skyscrapers and blue sky | no | profile, drawer, video chat | both | custom content |
| avatar | Monica Woods: woman with auburn/red-brown hair, hand on cheek, light background | no | chat list, bubble, call bar, video chat | both | custom |
| avatar | Sydney Parks: woman with long brown hair holding a green leaf over her face | no | chat list, bubble | both | custom |
| avatar | Katie: woman with dark hair, dark hat, black top, dark green background | no | chat list, bubble, call bar, video chat (green speaking ring) | both | custom |
| avatar | Brian Garner: man with glasses and beard, striped shirt, hand on chin | no | chat list, sticker sender avatar, call bar, video chat | both | custom |
| avatar | Garth Yates: young man with brown hair | no | chat list | Android | custom |
| avatar | Digital Nomads group: sunset photo, purple/pink sky over a horizon | no | chat header | both | custom |
| icon | Saved Messages bookmark avatar (light-blue circle) | no | chat list | both | bundled |
| custom emoji | Default emoji statuses grid: ★ star, waving hand, zzz, minus/no-entry, palm tree, fork & knife, blue bag, briefcase (blue mono row); eyes, game controller, hands with nail polish, grinning face, grad-cap duck, red apple/strawberry, frog with laptop, face in egg; teacher, raised hand, mangosteen, see-no-evil monkey, beach island, robot, popcorn | yes (animated) | picker | both | Telegram server default statuses (must be cached offline) |
| custom emoji | Picker category tab row icons: recent clock, duck pack and further packs (thumbs-up, frogs, fox, smiley, moon, sunglasses, skull) | yes | picker tabs | both | Telegram emoji packs |
| custom emoji | Duck Emoji pack (the Utya duck set, about 100+ items, emotions); the selected item is the graduation-cap duck with books and pencil | yes | picker grid, own status, burst particles | both | Telegram-owned pack (server) |
| custom emoji | Hand Emoji pack (first rows peeking) | yes | picker bottom | both | Telegram pack |
| custom emoji | 🎮 game controller (black) | yes | first own status, burst | both | default statuses |
| custom emoji | 🎁 gift (green/purple gift boxes) | yes | Sydney's status | both | Telegram pack (exact pack unknown) |
| custom emoji | palm tree (blue/tinted status icon) | yes | Katie's status, call effect | both | default statuses |
| custom emoji | duck with medical mask | yes | Brian's status, call effect | both | Duck Emoji pack (confirmed: it is in the Duck Emoji grid, 3rd visible row col 7, at iOS frame 414 / Android 430) |
| icon | Premium star badge (blue); a purple flipping star variant in the chat list | yes (flip) | names | both | bundled |
| sticker | Orange round cat/fox character with a striped party hat, blowing a party horn, confetti | yes (TGS) | Brian's message in the group; chat list preview thumbnail | both | Telegram sticker (exact pack unknown) |
| emoji | 🎉 party popper (Apple style on iOS, Telegram/Apple set on Android) | no | Sydney's message | both | system/app emoji |
| effect | Status-set particle burst (emoji copies + confetti / sparkles) | yes | own profile after setting; video chat rows | both | app effect (status "effect"/generic animation); confirm in current apps |
| effect | Coloured ring burst (green / blue / yellow) when a contact's status appears | yes | chat list | both | unknown: in-app or added in post |
| wallpaper | Green gradient with the doodle line pattern (Telegram default pattern) | no | group chat | both | bundled |
| icon | Settings icons (bookmark, phone, devices, folder, bell, lock); drawer icons; call buttons (camera-off, mic-off, X / hang-up) | no | UI | both | bundled |
| other | Tap indicator ring (light blue, translucent) | yes | taps | both | post overlay / touch indicator |

## 6. Loop

- Seam: iOS 0.755, Android 0.898. Amplified diffs of first vs last are visually black, so both loop visually; neither is numerically ≤0.5.
- iOS: the last 30 frames (1171–1200) are a static hold equal to frame 0. Android: no hold; the final transition is still settling at frame 1169 (0.20 motion), so the seam includes residual movement. On Android the chat list revealed under the closing Video Chat (1142–1146) already shows all contacts back on the plain star, i.e. the original reset the contacts' statuses before the end transition.
- Start state = end state: own status is the plain Premium star, the row reads "Set Emoji Status", the picker is closed, the profile (iOS) or open drawer (Android) is at rest.
- How the scenario returns: the status is set twice (controller, then grad duck) and then must be reset to "no status" offscreen. The original hides the reset by compositing the start screen under the dismissing call sheet (iOS) or the drawer slide-in (Android). For the remake: (a) clear the emoji status (set to none) while the video chat is on screen, so that the Settings/drawer returning in the final transition already shows the star; (b) reset the contacts' statuses back to the star (they are not visible at the end, but they must be the star at the start of the next take); (c) end with ≥10 static frames identical to frame 0 and/or begin with the same static frames, so the cut is invisible; (d) the chat list must be back at the default scroll, and the picker scroll position reset.

## 7. iOS vs Android

- Entry point: iOS uses the Settings tab, own profile, "Set Emoji Status" row. Android uses the side drawer, "Set Emoji Status" item, with the popover anchored in the drawer header.
- Label after setting: iOS changes to "Change Emoji Status". Android keeps "Set Emoji Status".
- Picker header: iOS shows "DUCK EMOJI" both times. Android shows "Duck Emoji" the first time and "DUCK EMOJI" the second time.
- Leaving the profile: iOS crossfades/pushes to the Chats tab (631–650). Android slides the drawer closed (600–627).
- Chat list: iOS title is "Chats" + status with a search bar and "All Chats" tab; 5 rows visible. Android title is "Telegram" + status, no search bar, "All" tab, 6 rows (adds Garth Yates). Times: 9:41 (iOS) vs 10:30 (Android). Katie's badge is blue (iOS) vs grey/muted (Android). The Groups tab has a "2" badge on iOS only.
- Message text: iOS "What are we doing for Jen’s birthday on Friday?" vs Android "What are we doing for Jen’s bday?"
- Chat open: iOS uses an edited crossfade-zoom. Android uses a hamburger→back morph and slide-in.
- Join button: "JOIN" (iOS) vs "Join" (Android). The video chat is a dark bottom sheet with "4 participants" subtitle, •••/chevron on iOS, and a full-screen dark activity with back arrow, ⋮ and no subtitle on Android. Buttons: "video / Unmute / leave" (iOS) vs "Camera / Unmute / Leave" (Android); the Android Leave is a red hang-up icon, iOS is a red X.
- Ending: iOS shows the sheet dismissing onto the Settings card, then a 30-frame hold. Android shows the video chat sliding right while the drawer slides in, with no hold.
- Timing: identical through frame ~528 (same scroll curve). From the chat list on, Android runs ~36–41 frames earlier (e.g. Sydney burst 704 vs 665, chat open 810 vs 769, Join tap ~906 vs ~877, final transition 1155 vs 1140). Lengths: 1201 vs 1170 frames.
- Status bar: shown on iOS, absent on Android.

## 8. Old-design elements

Verify each against the current builds; items marked (?) are unknown.
- iOS Settings: header layout (small QR button + "Edit" text button, 80 pt avatar, name + phone • username) and the separate "Set Emoji Status" card. Current iOS 12.x (iOS 26 style) uses glass nav buttons and a different profile header (?).
- iOS tab/nav chrome: classic opaque nav bar with "Edit" text and compose icon, and a grey search field under the title. Current builds use Liquid Glass buttons and may move search (?). The tab bar is not visible in the clip.
- iOS folder tabs: text tabs with an underline indicator ("All Chats"). Newer builds may use capsule/glass tabs (?).
- iOS video chat: the old dark sheet with ••• / chevron and the "video / Unmute / leave" round buttons. The group-call UI was redesigned in 2025 (?).
- iOS bubbles: old bubble tails and sender-name styling; status icons in sender names are tinted.
- The emoji-status popover: thought-bubble dots tail, tab row with Recent clock, "+25" chip. The current picker layout may differ (search field, status packs) (?).
- Duration context menu: old iOS context-menu look with a blurred background.
- Android drawer: blue header (#5682A3-like) with moon toggle, and the items "New Group, Contacts, Calls, People Nearby, Saved Messages, Settings". People Nearby was removed in 2024 and current drawers contain other items (My Profile etc.) (?).
- Android action bar: classic blue bar with hamburger and "Telegram" title, tabs "All / Work / …" with a white underline.
- Android "Join" pill, the dark Video Chat activity, the "Camera / Leave" buttons.
- Android: no status bar (current requirement: standard status bar).
- Fonts: SF Pro (iOS) / Roboto (Android) of that era. Colours: classic blue accent.
- The purple star flip and ring bursts in the chat list may be post-production (?).

## 9. Demo-mode requirements

Seed offline:
- Own account "Elizabeth", phone +44 0123 45689, username @beth, avatar photo, Telegram Premium active, no emoji status at start (Premium star).
- Default emoji-status list (account.getDefaultEmojiStatuses) with the grid in exact order (star, wave, zzz, minus, palm, cutlery, bag, briefcase / eyes, 🎮, nails, grin, grad duck, apple, frog-laptop, egg-face / teacher, hand, mangosteen, monkey, island, robot, popcorn, +25). Recent statuses: empty or matching.
- Emoji packs cached: Duck Emoji, Hand Emoji and the others in the tab row, with animated files. These are needed for the picker, the preview and the bursts.
- Status-set effect animations available offline.
- Contacts: Monica Woods (Premium, no status), Sydney Parks, Katie, Brian Garner (Premium, statuses set by the script to gift / palm / mask duck at fixed times), Garth Yates (Android). All with avatars.
- Chat list: Saved Messages pinned (docs.pdf, Sun); Monica (1 unread); Sydney; Katie (2 unread; muted on Android); Brian (sticker); Garth (Android). Folders Work, Groups (2 unread on iOS), Channels, Bots.
- Group "Digital Nomads" (sunset avatar, 24 members, 7 online) with messages from Monica, Sydney and Katie, a sticker from Brian, the "Today" date, and an active video chat with 3 participants (Katie speaking, Brian, Monica). Joining makes 4 participants with Elizabeth. Brian's bio "23 y.o. designer from San Francisco". 3 unread elsewhere for the back badge (iOS).
- Wallpaper: green doodle pattern.

Must work without network: setting/clearing an emoji status (locally applied), the status picker with packs, the duration menu, the group call UI (join without a real call, fake speaking state), and status-change propagation for contacts.

Scripted interactions (iOS frames; Android in parentheses):
- Row pulse 0–64 (6–~55, with a hold 23–38)
- Tap Set Emoji Status 53–79 (55–75)
- Tap 🎮 99–119 (~100–118)
- Tap status next to name 219–244 (~220–243)
- Fling scroll 266–412
- Long-press grad duck 413–465 (418–460)
- Tap "Set for 2 days" 490–512 (490–508)
- Navigate to Chats 631–650 (drawer close 600–627)
- Contact status changes at 704 / ~731 / ~758 (665 / 693 / ~722), with star flips before each
- Open the group 810–830 (769–786)
- Tap Join ~906–931 (~877–900)
- Status effects in the call 957 / 1019 / 1081 (929 / 991 / 1050); Android effect 3 ends ~1115
- Reset own status, then the return transition 1155–1170 (1140–1169)

## 10. Localization

UI strings (from the language pack): Set Emoji Status; Change Emoji Status; Edit; Saved Messages; Recent Calls; Devices; Folders; Notifications and Sounds; Privacy and Security; New Group; Contacts; Calls; People Nearby; Settings; Set for 1 hour; Set for 2 hours; Set for 8 hours; Set for 2 days; Other; Chats; Telegram; Search; All Chats / All; Sticker; Today; Video Chat; N participants; JOIN / Join; N members, N online; speaking; listening; tap to add bio; Invite Members; video / Camera; Unmute; leave / Leave; Sun / Mon (dates); time format 9:41 / 10:30 (locale-dependent).

Content strings (need a translation per language): Elizabeth; @beth (keep); +44 0123 45689 (maybe localise the format); Monica Woods; Sydney Parks; Katie; Brian Garner; Garth Yates; Digital Nomads; Jen (in the message); "What are we doing for Jen’s birthday on Friday?" (iOS) / "What are we doing for Jen’s bday?" (Android); "in the office?" (after 🎉); "Let’s do that!"; "Latest gravitational wave observatory tests"; "23 y.o. designer from San Francisco"; docs.pdf; folder names Work, Groups, Channels, Bots; pack titles "Duck Emoji" / "Hand Emoji" (server-side pack titles; probably stay English unless localized packs exist).

Length risks: "Set Emoji Status" (row pulse and tap target size); "Change Emoji Status"; the duration menu items (menu width; "Set for 2 days" must stay the tapped row, 4th item); folder tabs (5 tabs may overflow into scrolling on iOS); the Monica message wraps to 2 lines on iOS (it may become 3, changing row heights and bubble layout); the call row bio may truncate; "24 members, 7 online" and "JOIN" pill width; drawer header name + status position (the popover anchor and the fly-to target move with the name width).

## 11. Verification

Independent check against the originals (ffprobe), motion.csv, the contact sheets, native frames and new 3-frame-step tiles extracted from the source MP4s.

**Checked and correct (no change)**
- ffprobe: iOS h264 780×1170, 60/1 fps, 1201 frames, 20.017 s; Android h264 720×1074, 60/1 fps, 1170 frames, 19.500 s. motion.csv has 1200 / 1169 rows. Seam: iOS 0.755, Android 0.898 (seam.txt).
- Region TOP on both. iOS status bar 9:41 + cellular/Wi-Fi/battery, dark glyphs, white on the dark Video Chat sheet (~938–1160). Android: no status-bar icons; the blue header (and the dark call screen) runs under the empty top area. Light theme, dark call UI on both.
- iOS final 30-frame hold 1171–1200 (motion 0.00). Android last frame still moving (0.20).
- Strings verified verbatim on iOS frames 0, 66, 100, 414, 480–499, 792, 830–929, 996, 1150–1200 and Android frames 0–100, 102, 264, 430, 484–499, 598–778, 756, 862–906, 960, 1112–1169: names, phone "+44 0123 45689 • @beth", menu items, folder tabs, chat previews, times 9:41 / 10:30, "24 members, 7 online", "3 participants", "4 participants" (iOS only), JOIN/Join, call labels video/Camera, Unmute, leave/Leave, "Duck Emoji" (Android 1st opening) vs "DUCK EMOJI", "HAND EMOJI", "+25".
- iOS vs Android differences: spot-checked entry point, label change (iOS only), picker header case, chat-list titles/tabs/rows/badge colours, message text, chat-open transition, call screen header/subtitle/buttons, ending. All hold.
- Assets: avatars (incl. the 3 avatars in the call bar, Garth on Android), group sunset avatar, default status grid order, Duck/Hand packs, gift/palm/mask-duck, party sticker + chat-list thumbnail, 🎉, green doodle wallpaper, Saved Messages pin, bursts, tap ring. Nothing missing was found.

**Motion onsets (value >0.3 after ≥10 frames ≤0.3)**
- iOS: 534 (grad-duck burst, row 15), 631 (Chats transition, row 17), 707 (Sydney gift burst, row 19), 769 (Brian yellow ring, row 21), 810 (chat open, row 23), 903 (sticker loop restart + JOIN ring fade-in, rows 24/25). All are explained after the corrections. Before the corrections 903 was 8 frames from the JOIN row (911).
- Android: 11 and 39 (pulse grow / shrink after the hold, row 2), 68 (tap-ring contraction, row 3), 233 (tap-ring contraction, row 8), 535 (grad-duck burst), 667 (Sydney gift), 729 (Brian ring), 770 (chat open), 863 (sticker loop restart, row 23), 1140 (final transition). Before the corrections 11, 39, 68, 233 and 863 had no row within ±6 frames.
- Rows with no motion onset: the star 3D flips in the chat list (iOS 650–760, Android 609–720) are visible but low-luma (<0.1), so motion.csv cannot detect them; they were timed from the tiles.

**Corrected**
1. Tap indicator: it is ~380 px outer diameter (not ~170 px). It fades in, then contracts.
2. iOS row 2: the ring centre is ~x=393,y=540 (not x=500,y=545).
3. iOS row 3: the default status grid has 3 rows × 8 with "+25" as the 24th cell (not 4 rows).
4. iOS taps re-timed from 3-frame tiles: 🎮 99 (was 101), status 219 (221), "Set for 2 days" 490 (493), JOIN ~906 (911); long-press ring visible from ~413 (not ~416). Label crossfade ~124–131.
5. iOS chat list: Monica flip ~650–712, Sydney flip ~680. Brian's change starts ~758 and its yellow ring lasts to ~800, so the static hold starts ~800 (not 789). Group-chat sticker loop pause/restart documented.
6. Android row 1/2: static 0–5; the pulse grows ~6–22, holds 23–38 and shrinks 39–~55. The old "4–29 / 30–32 / 33–63" was wrong.
7. Android taps: Set Emoji Status 55, 🎮 ~100 (was 104), status ~220, Join ~877 (was 883). Ring contraction onsets 68/233 noted. The popover pops in abruptly at 76.
8. Android row 7: burst ends ~212 (not 228). Rows 28/29: the Elizabeth effect ends 1115 and the static hold is 1116–1139 (was 1128 / 1129–1139).
9. Android row 30: the chat list revealed under the closing call already shows the contacts on plain stars (title still grad duck). Added to §6.
10. Strings: the apostrophes are typographic ’ ("Jen’s", "Let’s") on both platforms (section 4, 7, 10). "Invite Members" is blue on iOS and grey on Android.
11. Assets: the mask duck is confirmed to come from the Duck Emoji pack (seen in the grid).
12. §7 and §9 timings updated to match.
