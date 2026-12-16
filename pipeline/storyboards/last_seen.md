# last_seen: storyboard (Telegram Premium paywall clip "Last Seen & Read Time")

Sources: `premium_promo_videos/ios/last_seen.mp4`, `premium_promo_videos/android/last_seen.mp4`. All frame numbers are SOURCE frame indices at 60 fps. Times are frame/60. Pixel coordinates are in the 720-px-wide source frame.

## 1. Summary

The clip shows the Premium perk "Last Seen Times / Read Times". It runs in five steps. (1) The user is in their own **Settings** ("Stealth Duck") and opens **Privacy and Security → Last Seen & Online**. They switch it from **Everybody** to **Nobody**, and a **Hide Read Time** switch appears, which they turn on. (2) A card-swap transition (added in post-production) jumps to the profile of a contact, **Alicia**. Her status reads **"last seen recently"** with a small **"when?"** pill. (3) A tap on "when?" breaks the old status into dust, and **"last seen today at 9:41"** types in letter by letter. (4) A tap on **message** opens the chat with Alicia. A long-press on the outgoing message "Need our lecture notes?" opens the context menu, which shows **"read today at 9:30"**. That row gets a bold + shine highlight. (5) The menu closes, and the clip card-swaps back to the Settings start screen. The point for the viewer: with Premium you keep your own last seen and read time hidden, yet you still see the exact last-seen and read times of people who hide theirs.

## 2. Format

### iOS
| property | value |
|---|---|
| pixel size | 720 × 1070 |
| duration | 16.500 s |
| frame count | 990 (0–989) |
| fps | 60 |
| region | TOP of the phone screen (status bar → nav bar → content). Confirmed. |
| status bar | Visible on every screen except the context-menu state (≈788–915, where the blur covers it). Left: time **10:38**. Right: cellular (4 bars), Wi-Fi, full battery. Black on light screens, white over Alicia's photo. During the card transitions each card carries its own status bar (it scales and moves with the card; the black background shows around the rounded card corners). |
| theme | Light (iOS Day/Classic, blue accent). Chat uses the light "math doodle" pattern wallpaper on a blue→green gradient. |
| seam (first↔last) | 2.01214 |
| loop clean | **No**. The last frame is still in the card transition (rounded black top corners, slight scale). |

### Android
| property | value |
|---|---|
| pixel size | 720 × 1074 |
| duration | 16.500 s |
| frame count | 990 (0–989) |
| fps | 60 |
| region | TOP of the phone screen. Confirmed. |
| status bar | The status-bar area (~60 px) is present but **empty**: a plain teal strip with no time and no icons. On Alicia's profile the photo fills it. |
| theme | Light, old **teal/green** action-bar theme (#4a9a8c-like). Alicia's profile uses a **blue** accent instead (Info header, toggle), probably recorded separately. Chat: same math-pattern blue→green wallpaper. |
| seam | 0.8754 |
| loop clean | **No** (seam > 0.5). The last frame still shows rounded top corners from the card transition. |

## 3. Timeline

Tap indicator = a post-production translucent ring. On iOS it is light blue; on Android, teal/mint. On green chat backgrounds it reads green-tinted; over the dark photo, white/grey. It grows in about 10 frames, then contracts while the "press" registers. Stickers animate continuously whenever the chat is visible (iOS/Android 716–989, motion 1–3).

### iOS
| # | start | time (s) | end | dur (fr) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 13 | 14 | Static hold: Settings top (large header: Stealth Duck avatar, name + emoji status, phone, 3 blue action rows, Wallet/My Stories, Saved Messages) | no | nothing |
| 2 | 14 | 0.233 | 89 | 76 | Settings scroll up. Slow start 14–21, fast 22–57, decelerating 58–89 (duplicated frames inside). Large header collapses: avatar blurs/shrinks upward (≈24), compact nav bar "Stealth Duck 🎓" + search icon fades in (≈30–36). Stops with "Devices" row just under the nav bar. | no | list, header avatar, nav-bar title |
| 3 | 78 | 1.300 | 105 | 28 | Tap on "Privacy and Security": ring at ≈(360,512) grows 78–88, contracts 90–105. Row grey highlight from ≈94. | yes, ring on "Privacy and Security" row | ring, row highlight |
| 4 | 106 | 1.767 | 137 | 32 | Standard iOS push to "Privacy and Security" (slides from right, old screen parallax left, "Back" appears) | ring fades out | both screens, nav bar |
| 5 | 138 | 2.300 | 149 | 12 | Static hold | no | nothing |
| 6 | 150 | 2.500 | 196 | 47 | Post-production emphasis: the "Last Seen & Online" row lifts out (scale ≈1.05–1.07, soft shadow, white card) 150–156, holds, shrinks back 186–196 | no | that row |
| 7 | 178 | 2.967 | 204 | 27 | Tap on "Last Seen & Online": ring ≈(360,855). Grey highlight ≈196–204. | yes, ring on "Last Seen & Online" row | ring, highlight |
| 8 | 201 | 3.350 | 231 | 31 | Push to "Last Seen & Online" | no | screens |
| 9 | 232 | 3.867 | 261 | 30 | Static hold (✓ Everybody) | no | nothing |
| 10 | 262 | 4.367 | 303 | 42 | Tap on "Nobody": ring ≈(360,470), 262–285 then contracts. At ≈286 the ✓ jumps Everybody→Nobody with grey row highlight 286–296. The EXCEPTIONS row cross-fades "Never Share With"→"Always Share With". A new "Hide Read Time" section (switch off + 4-line footer) fades/slides in 286–303. | yes, ring on "Nobody" | ring, checkmark, highlight, exception label, new section |
| 11 | 304 | 5.067 | 336 | 33 | Static hold | no | nothing |
| 12 | 337 | 5.617 | 387 | 51 | Scroll up ≈250 px (Hide Read Time row y≈999→748, Nobody y≈476→225). Overshoots slightly (≈360) and springs back, settled by ≈387. Nav-bar hairline appears. Stops with "Nobody" at top and the "Hide Read Time" row at y≈748. | no | list |
| 13 | 366 | 6.100 | 410 | 45 | Tap on the Hide Read Time switch: ring ≈(615,748) from 366, max ≈378–388. The switch slides off→on (green) 390–400. Ring fades by ≈410. | yes, ring on the switch | ring, switch |
| 14 | 411 | 6.850 | 448 | 38 | Static hold (Hide Read Time ON) | no | nothing |
| 15 | 449 | 7.483 | 481 | 33 | Post-production card transition over black (each card keeps its own status bar). The Last Seen screen shrinks into a dimmed rounded card (~0.93 scale, moves up). Alicia's profile rises from the bottom as a rounded card and expands to full screen. | no | both screens, corner radius, dim |
| 16 | 482 | 8.033 | 519 | 38 | Static hold: Alicia's expanded-photo profile, "last seen recently" + "when?" pill | no | nothing |
| 16a | 520 | 8.667 | 575 | 56 | Post-production emphasis on the status text: "last seen recently" brightens/thickens glyph by glyph left→right (≈520–546), stays bright through the tap, until the dust starts. Low luma change (<0.3), so invisible in motion.csv. | no | status text weight/brightness |
| 17 | 548 | 9.133 | 576 | 29 | Tap on the "when?" pill: ring ≈(328,812) | yes, ring on "when?" | ring |
| 18 | 576 | 9.600 | 600 | 25 | "last seen recently" and the pill dissolve into white dust particles drifting right | no | particles |
| 19 | 600 | 10.000 | 640 | 41 | "last seen today at 9:41" types in glyph by glyph (each glyph scales/rotates/bounces into place) | no | glyphs |
| 20 | 641 | 10.683 | 677 | 37 | Static hold | no | nothing |
| 21 | 678 | 11.300 | 712 | 35 | Tap on "message" action button: ring ≈(88,918), white/grey on the photo. It persists into the transition. | yes, ring on "message" | ring |
| 22 | 696 | 11.600 | 720 | 25 | Profile→chat transition (probably post-production): the whole profile screen becomes a rounded card (corners from ≈696) and shrinks toward the round avatar slot at the top right of the chat nav bar (≈704–716) while the chat slides in from the right underneath. The white chat nav bar ("Back", "Alicia", "last seen today at 9:41") ends in place by ≈720. | no | photo→avatar, header, chat |
| 23 | 721 | 12.017 | 725 | 5 | Chat visible, stickers animating | no | stickers |
| 24 | 726 | 12.100 | 800 | 75 | Long-press on the outgoing bubble "Need our lecture notes?": ring ≈(470,572) appears ≈726, held until the menu opens | yes, long-press ring on the bubble | ring, stickers |
| 25 | 780 | 13.000 | 800 | 21 | Context menu opens. A small white bubble grows from the message into the reaction bar; emoji pop in left→right (≈780–800). Background blurs, and the status bar and nav bar disappear under the blur. Message bubble stays sharp. Menu expands below: "read today at 9:30", Reply, Copy, Pin, Forward, Edit, Delete (red), Select (lower items cut off). | no | blur, reaction bar, menu |
| 26 | 806 | 13.433 | 872 | 67 | Post-production emphasis on the "read today at 9:30" row: ✓✓ icon redraws (≈803–812). Text turns bold (≈812–863). A diagonal light shine sweeps left→right (≈816–872). Then it returns to regular weight. | no | icon, text weight, shine |
| 27 | 878 | 14.633 | 905 | 28 | Tap on the blurred background outside the menu: ring ≈(160,856) | yes, ring at lower-left empty area | ring |
| 28 | 900 | 15.000 | 930 | 31 | Menu dismisses: blur fades, reactions and menu collapse into the bubble, nav and status bar return (≈912 mid-blur) | no | blur, menu |
| 29 | 931 | 15.517 | 958 | 28 | Chat hold | no | stickers |
| 30 | 959 | 15.983 | 989 | 31 | Post-production card transition back: the chat card slides down. Settings (scrolled to top, as in frame 0) scales up from a dimmed rounded card. At frame 989 the top corners are still rounded (black). | no | both screens |

### Android
| # | start | time (s) | end | dur (fr) | event | tap indicator | what moves |
|---|---|---|---|---|---|---|---|
| 1 | 0 | 0.000 | 76 | 77 | Static hold: own-profile Settings (teal header: back, QR, search, ⋮; avatar, "Stealth Duck 🎓", "online"; floating camera button; Account; Settings list). **No scroll** on Android. | no | nothing |
| 2 | 77 | 1.283 | 110 | 34 | Tap on "Privacy and Security": ring ≈(258,950) | yes, ring on "Privacy and Security" | ring |
| 3 | 105 | 1.750 | 117 | 13 | Open "Privacy and Security". Fast old-Android transition (fade + short slide, main change 105–109, settle to 117). Ring still visible at 108. | ring | screens |
| 4 | 118 | 1.967 | 149 | 32 | Static hold | no | nothing |
| 5 | 150 | 2.500 | 198 | 49 | Post-production emphasis: "Last Seen & Online" row lifts out slightly (150–162), holds, back to normal ≈198 | no | row |
| 6 | 178 | 2.967 | 205 | 28 | Tap on "Last Seen & Online": ring ≈(356,1010) | yes | ring |
| 7 | 201 | 3.350 | 215 | 15 | Open "Last Seen & Online" (fast fade, settles by 215) | no | screens |
| 8 | 216 | 3.600 | 262 | 47 | Static hold (Everybody radio selected) | no | nothing |
| 9 | 263 | 4.383 | 300 | 38 | Tap on "Nobody": ring ≈(352,460). Radio switches Everybody→Nobody ≈282–294 (grey pressed state at 288). "Never Share With"→"Always Share With" text swap (288). "Hide Read Time" row (switch off) fades in below 288–294. **✓ (done) icon** appears in the action bar ≈288–294. | yes, ring on "Nobody" | ring, radios, label, new row, toolbar ✓ |
| 10 | 301 | 5.017 | 371 | 71 | Static hold | no | nothing |
| 11 | 372 | 6.200 | 409 | 38 | Tap on the "Hide Read Time" row (row centre, not the switch): ring ≈(352,976). Switch slides on (teal) ≈392–402. | yes, ring on "Hide Read Time" row | ring, switch |
| 12 | 410 | 6.833 | 449 | 40 | Static hold | no | nothing |
| 13 | 450 | 7.500 | 481 | 32 | Post-production card transition to Alicia's profile (same as iOS) | no | both screens |
| 14 | 482 | 8.033 | 519 | 38 | Static hold: Alicia's expanded-photo profile | no | nothing |
| 14a | 520 | 8.667 | 575 | 56 | Post-production emphasis: "last seen recently" brightens/thickens left→right (same as iOS 16a) | no | status text |
| 15 | 548 | 9.133 | 576 | 29 | Tap on the "when?" pill: ring ≈(328,617) | yes, ring on "when?" | ring |
| 16 | 576 | 9.600 | 600 | 25 | Status dissolves into dust | no | particles |
| 17 | 600 | 10.000 | 640 | 41 | "last seen today at 9:41" types in glyph by glyph | no | glyphs |
| 18 | 641 | 10.683 | 677 | 37 | Static hold | no | nothing |
| 19 | 678 | 11.300 | 705 | 28 | Tap on the floating "message" (chat) button at the right edge of the photo: ring ≈(632,657) | yes, ring on floating message button | ring |
| 20 | 696 | 11.600 | 730 | 35 | Profile→chat transition (probably post-production): the profile becomes a rounded card (≈696–700) and shrinks into the toolbar avatar (top-left). Chat slides in from the right. Toolbar: back, avatar, "Alicia 🦉", "last seen at 9:41", call, ⋮. | no | photo→avatar, chat |
| 21 | 726 | 12.100 | 790 | 65 | Long-press on the bubble "Need our lecture notes?": ring ≈(472,551) | yes, long-press ring on the bubble | ring |
| 22 | 778 | 12.967 | 800 | 23 | Context menu opens. White bar grows into the reaction bar (emoji pop in). Popup menu "read today at 9:30" / Reply / Copy / Forward / Pin / Edit / Delete (cut) expands **over** the bubble. Background slightly dimmed, **not blurred**. Toolbar stays visible. | no | reactions, menu, dim |
| 23 | 806 | 13.433 | 893 | 88 | Post-production emphasis: ✓✓ redraws ≈803–812. Shine sweep ≈822–880. Text bold ≈833–893. | no | icon, text, shine |
| 24 | 878 | 14.633 | 905 | 28 | Tap outside the menu: ring ≈(159,856) (on the dog sticker area) | yes | ring |
| 25 | 900 | 15.000 | 930 | 31 | Menu fades/collapses (gone by ≈916). Dim removed. | no | menu |
| 26 | 931 | 15.517 | 959 | 29 | Chat hold | no | stickers |
| 27 | 960 | 16.000 | 989 | 30 | Card transition back to Settings: fast 960–967 (chat card drops), Settings card grows 967–988. Rounded top corners remain at 989. | no | both screens |

## 4. Screens & UI

Screen order (both platforms): Settings → Privacy and Security → Last Seen & Online → Alicia profile → Chat with Alicia → message context menu → Chat → Settings.

| text | kind | where | platform |
|---|---|---|---|
| 10:38 | ui (status bar) | status bar | iOS |
| Edit | ui | Settings top-right | iOS |
| (QR icon) | ui | Settings top-left | iOS |
| Stealth Duck | content | Settings header name / compact nav title | iOS, Android |
| +888 0600 6659 | content | under name (iOS); Account row (Android) | iOS, Android |
| Change Emoji Status | ui | Settings | iOS |
| Change Profile Photo | ui | Settings | iOS |
| Set Username | ui | Settings | iOS |
| Wallet | ui | Settings | iOS |
| My Stories | ui | Settings | iOS |
| Saved Messages | ui | Settings | iOS |
| Recent Calls | ui | Settings | iOS |
| Devices / 3 | ui / content (count) | Settings | iOS |
| Chat Folders | ui | Settings | iOS |
| Notifications and Sounds | ui | Settings | iOS, Android |
| Privacy and Security | ui | Settings row, nav title | iOS, Android |
| Data and Storage | ui | Settings | iOS |
| Appearance | ui | Settings | iOS |
| Power Saving / Off | ui | Settings | iOS |
| Language / English | ui | Settings | iOS |
| Telegram Premium | ui | Settings | iOS |
| Gift Premium + badge NEW | ui | Settings | iOS |
| online | ui | Settings header status | Android |
| Account | ui | section header | Android |
| Tap to change phone number | ui | Account | Android |
| None / Username | ui | Account (no username set) | Android |
| Bio / Add a few words about yourself | ui | Account | Android |
| Settings | ui | section header | Android |
| Chat Settings | ui | Settings list | Android |
| Back | ui | nav bar | iOS |
| Blocked Users / 9 | ui / content | Privacy | iOS, Android |
| Passcode & Face ID / Off | ui | Privacy | iOS |
| Two-Step Verification / Off | ui | Privacy | iOS, Android |
| Auto-Delete Messages / Off | ui | Privacy | iOS, Android |
| Automatically delete messages for everyone after a period of time in all new chats you start. | ui | footer | iOS |
| PRIVACY | ui | section header | iOS |
| Security | ui | section header | Android |
| Passcode Lock / Off | ui | Privacy | Android |
| Devices / 4 | ui / content | Privacy | Android |
| Review the list of devices where you are logged in to your Telegram account. | ui | footer | Android |
| Privacy | ui | section header | Android |
| Phone Number / Nobody | ui | Privacy | iOS, Android |
| Last Seen & Online / Everybody | ui | Privacy row, then nav title | iOS, Android |
| Profile Photos / Everybody | ui | Privacy | iOS |
| Bio / Everybody | ui | Privacy | iOS |
| WHO CAN SEE MY LAST SEEN | ui | section header | iOS |
| Who can see my last seen time? | ui | section header | Android |
| Everybody / My Contacts / Nobody | ui | options | iOS, Android |
| You won't see Last Seen or Online statuses for people with whom you don't share yours. Approximate times will be shown instead (recently, within a week, within a month). | ui | footer (non-Premium wording) | iOS |
| Because you are a Telegram Premium subscriber, you will see the last seen and read time of all users who are sharing it with you – even if you are hiding yours. | ui | footer (Premium wording) | Android |
| EXCEPTIONS | ui | section header | iOS |
| Add exceptions | ui | section header | Android |
| Never Share With → Always Share With | ui | exception row | iOS, Android |
| Add Users | ui | exception value | iOS, Android |
| You can add users or entire groups as exceptions that will override the settings above. | ui | footer | iOS, Android |
| Hide Read Time | ui | switch row | iOS, Android |
| Hide the time when you read messages from people who can't see your last seen. If you turn this on, their read time will also be hidden from you. / This setting does not affect group chats. | ui | footer (2 paragraphs) | iOS (not visible on Android) |
| ✓ (done icon) | ui | action bar after change | Android |
| Alicia | content | profile name, chat title | iOS, Android |
| last seen recently | ui | profile status (before) | iOS, Android |
| when? | ui | pill after status | iOS, Android |
| last seen today at 9:41 | ui + content time | profile status (after), iOS chat subtitle | iOS, Android(profile) |
| last seen at 9:41 | ui + content time | chat toolbar subtitle | Android |
| message / call / mute / search / more | ui | profile action buttons | iOS |
| username | ui | first info row label (value cut off) | iOS |
| Info | ui | section header | Android |
| 25 y.o. photographer from Rome / Description | content / ui | profile bio | Android |
| @alicia / Username | content / ui | profile | Android |
| Notifications / On | ui | profile row with switch | Android |
| Today | ui | date chip | iOS, Android |
| Need our lecture notes? | content | outgoing bubble | iOS, Android |
| 9:30 + ✓✓ | content time | bubble meta | iOS, Android |
| YEP | content (in sticker art) | incoming sticker | iOS, Android |
| Here you go harvard.edu/cs50/lecture-notes-2024 | content (text + link) | outgoing bubble | iOS, Android |
| LectureNotes.pdf | content | file/preview card in bubble | iOS, Android |
| 7.6 MB | content | file size | Android (iOS cut off) |
| Key results | content (in thumbnail) | PDF thumbnail | iOS, Android |
| read today at 9:30 | ui + time | context menu header | iOS, Android |
| Reply / Copy / Pin / Forward / Edit / Delete / Select | ui | context menu (iOS order) | iOS |
| Reply / Copy / Forward / Pin / Edit / Delete | ui | context menu (Android order; Delete cut off) | Android |

## 5. Assets

| type | description | animated | where | platform | source |
|---|---|---|---|---|---|
| avatar | Stealth Duck: flat yellow duck face (black eyes, red-orange open beak, orange collar line) on a purple circle | no | Settings header | both | custom |
| custom_emoji | Emoji status of Stealth Duck: yellow duck with graduation cap, books and a pencil | probably (static in frames) | after own name | both | custom-emoji pack (identity unknown) |
| photo | Alicia profile photo: woman, windswept blonde/brown hair, round flip-up steampunk sunglasses, crescent-moon earring, light-blue turtleneck, grey background. Profile shows **5** photo segments; only the first is seen. | no | profile, chat avatar | both | custom stock photo (+4 unseen) |
| custom_emoji | Alicia's emoji status: blue owl/bird with large eyes holding an open book | probably | after "Alicia" | both | custom emoji (identity unknown) |
| sticker | Yellow waving hand with cartoon eyes and smile (outgoing) | yes (TGS) | chat, top | both | sticker pack (identity unknown) |
| sticker | Orange Pomeranian/Shiba puppy with blue "YEP" lettering (incoming) | yes (TGS) | chat | both | sticker pack (identity unknown; text baked in) |
| wallpaper | Telegram "math" doodle pattern over a blue→teal→green→yellow-green gradient | gradient may animate on send, static here | chat | both | Telegram's own pattern wallpaper |
| photo (thumbnail) | PDF first-page thumbnail: "Key results" + world-map dot chart | no | file preview in bubble | both | custom document |
| other (document) | LectureNotes.pdf, 7.6 MB, in a card with a green left accent bar (link-preview style) | no | outgoing bubble | both | custom |
| animated_emoji | Reaction bar: 👍 👎 ❤️ 🌭 🐳 💩 🤯 + expand chevron | yes (emoji pop in) | context menu | both | Telegram's own reaction set (order must be seeded) |
| icon | Settings icons (iOS coloured squares; Android outline glyphs), privacy icons, menu icons, toggles, radios, checkmarks, QR-code glyph on Alicia's username row (both) and in the Settings header (iOS top-left, Android toolbar), Android profile toolbar video/call/⋮ and floating camera / message FABs | no | settings, menu | both | bundled |
| other (effect) | Status-text brighten sweep (≈520–575), dust-dissolve particles + per-glyph type-on text | yes | profile status | both | post-production or demo hook |
| other (effect) | Tap rings, row lift/shadow pop, read-time bold + shine, card-swap transitions | yes | throughout | both | post-production |

## 6. Loop

- Seam: iOS 2.012, Android 0.875. Neither is clean (target ≤ 0.5).
- What differs: the last frame is captured inside the closing card transition. Settings still has rounded top corners on black and is very slightly scaled. The content (Settings top, same rows) otherwise matches frame 0.
- What the start state has to show: Settings at scroll offset 0. The visible rows show no privacy values, so the changed Last Seen and Hide Read Time settings do not show in the end frame.
- Remake: (a) Finish the return transition at least 10–15 frames before the end, and hold a frame identical to frame 0 (no corner radius, scale 1). Or open on the last frames of the reverse transition, so frames 0 and 989 sit inside one continuous motion. (b) Reset off-camera between takes: Last Seen → Everybody, Hide Read Time → off, Alicia's status back to "recently + when?". (c) iOS starts and ends on the large-header Settings; Android on the own-profile Settings. Status bar content (time, icons) must stay constant.

## 7. iOS vs Android

- Scroll: iOS scrolls Settings (frames 14–89) before tapping Privacy and Security; Android starts with it visible and only holds (0–76). Android's first tap is at 77 vs iOS 78.
- Screen transitions: iOS uses native pushes (~32 frames); Android uses fast fades (~13–15 frames).
- Last Seen footer: iOS shows the non-Premium "You won't see Last Seen…" text; Android shows the Premium "Because you are a Telegram Premium subscriber…" text.
- Hide Read Time: iOS has its own section with a 2-paragraph footer and needs a second scroll (337–387). Android shows a bare row with no footer and no scroll. On iOS the tap is on the switch; on Android, on the row centre.
- Android shows a ✓ save icon in the action bar after the change; iOS has none.
- Devices count: iOS Settings 3; Android Privacy 4.
- Section order: iOS Privacy = Blocked Users, Passcode & Face ID, Two-Step, Auto-Delete; Android = Two-Step, Auto-Delete, Passcode Lock, Blocked Users, Devices.
- Profile: iOS shows the five-button row (message/call/mute/search/more) and a "username" row. Android shows top-bar icons (video, call, ⋮), a floating message FAB, then Info (bio "25 y.o. photographer from Rome", @alicia, Notifications On). The "message" tap target differs.
- Chat header subtitle: iOS "last seen today at 9:41"; Android "last seen at 9:41". iOS avatar is on the right with "Back"; Android, left with back arrow, call and ⋮.
- Context menu: iOS blurs the whole background and hides the nav bar, with item order Reply/Copy/Pin/Forward/Edit/Delete/Select. Android only dims, keeps the toolbar, covers the bubble with the menu, and orders Reply/Copy/Forward/Pin/Edit/Delete.
- Emphasis timing: iOS bold ≈812–863; Android ≈833–893 (both start the ✓✓ redraw at ≈803–806).
- Status bar: iOS shows 10:38 + icons; Android shows an empty status-bar strip.
- Theme: iOS blue accent; Android teal (with a blue-accented profile).

## 8. Old-design elements

- iOS Settings: centred large-avatar header with QR (left) and Edit (right); rows "Change Emoji Status / Change Profile Photo / Set Username"; row set Wallet, My Stories, Saved Messages, Recent Calls, Devices, Chat Folders…, Gift Premium "NEW". The current build may differ (glass/"Liquid Glass" nav bar and buttons, renamed or reordered rows such as My Profile or Gifts). **Exact current layout unknown — verify in telegram-ios-master build.**
- iOS nav bars: opaque blurred bars with text "Back" + chevron. Current iOS 26-style clients use floating glass back buttons and title capsules (verify).
- iOS profile: expanded-photo header with 5 square translucent buttons, round back button and story-style photo segments. The current design may differ in button set and shape (unknown).
- iOS context menu: old reaction bar style (white capsule, little bubble tail dots) and an opaque white-green menu. The current version may be glass (verify).
- iOS list cells: inset-grouped cards with coloured square icons. Current icon set and colours may differ.
- Privacy footers: the clip's iOS text ("You won't see Last Seen or Online statuses…") is not in the current `Localizable.strings`. Current keys are `PrivacyLastSeenSettings.CustomHelp` ("Important: you won't be able to see…") and, for Premium, `Settings.Privacy.ReadTimePremiumActiveFooter`. Wording will change.
- Android Settings: old "own profile" layout (teal header with avatar left, back arrow, QR, search, ⋮, floating camera FAB, Account section with phone/username/bio, Settings section). Current Android Settings is redesigned (centred avatar header, different section layout) — **verify in tmessages-beta-private**.
- Android teal theme and action bar: the current default theme is blue/day. The remake should use the current default.
- Android Privacy screen: the current build likely adds rows (e.g. Passkeys, Login Email, Messages, Gifts, Birthday). Unknown.
- Android radio-button list with ✓ save icon in the toolbar: may persist (verify).
- Android profile: expanded avatar with floating message FAB and Info section. The current profile has a redesigned header with action buttons (verify).
- Android context menu: white popup, outline icons, reaction bar. The current version may differ in shape and blur (unknown).
- Bubble shapes and tails, chat wallpaper and stickers are probably still close to current; verify bubble colours (outgoing light green on this wallpaper).

## 9. Demo-mode requirements

**Seed offline:**
- Own account "Stealth Duck", phone +888 0600 6659, duck avatar, duck-graduate emoji status, no username, no bio, status online. Premium must be active, because the read-time and last-seen reveal and the Premium footer depend on it.
- iOS Settings rows: Devices 3, Power Saving Off, Language English. Telegram Premium and Gift Premium rows present.
- Privacy: Blocked Users 9, Passcode Off, Two-Step Off, Auto-Delete Off, Phone Number Nobody, Last Seen Everybody, Profile Photos Everybody, Bio Everybody, Hide Read Time off. Android Devices 4.
- Contact "Alicia": 5 profile photos, emoji status, bio "25 y.o. photographer from Rome", username @alicia, notifications on. Her status starts as hidden ("last seen recently" + "when?" pill) and becomes "last seen today at 9:41".
- Chat with Alicia, "Today":
  - outgoing waving-hand sticker;
  - outgoing "Need our lecture notes?" 9:30 (read, ✓✓), with read timestamp today 9:30 for the context-menu header;
  - incoming YEP-puppy sticker;
  - outgoing "Here you go harvard.edu/cs50/lecture-notes-2024" with LectureNotes.pdf (7.6 MB, thumbnail).
- Math-pattern gradient wallpaper. Top reactions order 👍 👎 ❤️ 🌭 🐳 💩 🤯.
- Server-config gates that must be satisfied locally: hidden-status badge, read-date in menu, Premium flags.

**Must work without network:**
- Privacy rule change. Selecting Nobody has to update the UI locally: ✓ moves, exceptions label swaps, Hide Read Time appears.
- Hide Read Time switch.
- Opening the profile and the chat.
- Long-press menu with read-time row and reactions.
- Sticker animation from local files.

**Scripted interactions (frames at 60 fps, from the iOS clip; Android in parentheses):**

| step | interaction | frames |
|---|---|---|
| 1 | Hold 0–13 (0–76), then scroll Settings until Privacy and Security is at y≈512 | 14–89 (iOS only) |
| 2 | Tap Privacy and Security; push | tap 78–105 (77–110); push 106 (105) |
| 3 | Row pop on Last Seen & Online | 150–196 |
| 4 | Tap Last Seen & Online; push | tap 178–204; push 201 |
| 5 | Tap Nobody; UI change | tap 262; change at ≈286 (≈288) |
| 6 | Scroll ≈250 px so Hide Read Time is at y≈748 (slight overshoot) | 337–387 (iOS only) |
| 7 | Tap the switch (Android: row); switch flips | tap 366 (372); flip 390–400 (392–402) |
| 8 | Card transition to Alicia's profile | 449–481 (450–481) |
| 9 | Status brighten sweep; tap "when?"; dust; type-on | sweep 520–575; tap 548; dust 576–600; type-on 600–640 |
| 10 | Tap message; open chat | tap 678; chat transition 700–720 (700–730) |
| 11 | Long-press bubble; menu opens | 726; menu at 780 (778) |
| 12 | Read-time emphasis | 806–872 (806–893) |
| 13 | Tap outside; menu dismisses | tap 878; dismiss 900–930 |
| 14 | Card transition back; must finish before 989 | 959 (960) |

Needs a demo hook or post-production: dust dissolve + glyph type-on, card-swap transitions, row-lift pop, bold + shine emphasis, tap rings.

## 10. Localization

**UI strings (language pack).** Keys verified in the current sources are given where found. Unconfirmed strings need key lookup.

- Settings: Edit, Change Emoji Status (`PeerInfo.ChangeEmojiStatus`), Change Profile Photo, Set Username (`Settings.SetUsername`), Wallet, My Stories, Saved Messages, Recent Calls, Devices, Chat Folders, Notifications and Sounds, Privacy and Security, Data and Storage, Appearance, Power Saving / Off, Language / English (shows the current language name), Telegram Premium, Gift Premium (`PeerInfo.GiftPremium`), NEW, online.
- Android Settings: Account, Tap to change phone number (`TapToChangePhone`), None, Username, Bio, Add a few words about yourself (`UserBioDetail`), Settings, Chat Settings.
- Privacy: Back, Blocked Users, Passcode & Face ID (`PrivacySettings.PasscodeAndFaceId`), Passcode Lock, Two-Step Verification, Auto-Delete Messages, Off, the auto-delete footer (`Settings.AutoDeleteInfo`), the devices footer (`SessionsSettingsInfo`), PRIVACY/Privacy, Security, Phone Number, Nobody, Last Seen & Online (`PrivacyLastSeen`), Everybody, Profile Photos, Bio, My Contacts.
- Last Seen: WHO CAN SEE MY LAST SEEN / Who can see my last seen time?; the iOS footer (key unknown; current `PrivacyLastSeenSettings.CustomHelp` wording differs); the Premium footer (`Settings.Privacy.ReadTimePremiumActiveFooter` / `PrivacyLastSeenPremiumInfoForPremium`); EXCEPTIONS / Add exceptions (`AddExceptions`); Never Share With (`PrivacyLastSeenSettings.NeverShareWith` / `NeverShareWith`); Always Share With (`PrivacyLastSeenSettings.AlwaysShareWith` / `AlwaysShareWith`); Add Users (`PrivacyLastSeenSettings.EmpryUsersPlaceholder` / `EmpryUsersPlaceholder`); the exceptions footer; Hide Read Time (`Settings.Privacy.ReadTime`); its footer (`Settings.Privacy.ReadTimeFooter` / `HideReadTimeInfo`).
- Profile: last seen recently (`LastSeen.Lately` / `Lately`), when? (`PeerInfo.HiddenStatusBadge` / `StatusHiddenShow`), last seen today at %@ (`LastSeen.TodayAt`), Android "last seen at %s" (key unknown), message, call, mute, search, more, username, Info, Description, Username, Notifications, On.
- Chat: Today; read today at %@ (`Chat.PrivateMessageSeenTimestamp.TodayAt`; Android shows "read today at 9:30" while the current `PmReadTodayAt` is "read at %s" — verify); Reply, Copy, Pin, Forward, Edit, Delete, Select.

**Content strings (per-language translation needed):** Stealth Duck; Alicia; 25 y.o. photographer from Rome; @alicia (probably kept); Need our lecture notes?; Here you go (the URL harvard.edu/cs50/lecture-notes-2024 is probably kept or localized); LectureNotes.pdf; "Key results" in the PDF thumbnail; "YEP" baked into the sticker art, which needs a per-language sticker or acceptance as is.

**Times and formats:** 9:30, 9:41 and status-bar 10:38 follow each locale's 12/24-h format. The phone number +888 0600 6659 is fake; keep its format.

**Length risks:**
- Long nav titles ("Privacy and Security", "Last Seen & Online") may truncate.
- The Last Seen footer, exceptions footer and Hide Read Time footer grow in DE/RU/UK/ES/PT/IT. That moves the Hide Read Time row, so the iOS scroll distance (337–387) and the tap target must be computed per language.
- "last seen recently" + "when?" pill and "last seen today at 9:41" vary in length, which changes the pill position (tap target) and the type-on duration (keep 600–640 fixed and speed up the per-glyph rate).
- "read today at 9:30" may widen the menu.
- iOS profile button labels (message/call/mute/search/more) may shrink.
- "Here you go…" may wrap differently and move the bubbles.

## 11. Verification

Independent check against the frames, motion.csv, seam.txt and ffprobe of both originals.

**Checked**
- ffprobe: iOS 720×1070, Android 720×1074, both h264 yuv420p bt709, 60/1 fps, 16.500 s, 990 frames (nb_read_frames). Matches.
- Seam: iOS 2.01214, Android 0.8754 (seam.txt). Matches. Neither loops; last.png of both shows Settings inside the return card (rounded black top corners). Confirmed.
- Region top, light theme, iOS status bar 10:38 + cellular/Wi-Fi/battery, Android empty teal status strip. Confirmed.
- Motion onsets (value > 0.3 after ≥ 10 quiet frames). iOS: 15, 155, 179, 264, 338, 450, 549, 600, 679, 693, 841, 879. Android: 79, 179, 264, 373, 451, 515, 549, 635, 679, 693. All content onsets fall within ±6 frames of a row start or inside a running tap/transition row (693 = tap-ring pulse inside the "message" tap row, followed by the transition at 696). Single-frame spikes iOS 600 and 841, Android 515 and 635 (and 575) sit exactly on H.264 I-frames (iOS GOP 0,60,…,600,…,781,841; Android …,455,515,575,635,…) and are encoder keyframe pulses, not content. Android 515 is the only one inside a static hold.
- Low-motion rows confirmed visually although they stay under 0.3: row pops (150–196), type-on (600–640, ≈0.05), read-time emphasis, and the new status brighten sweep (520–575).
- Strings: compared native frames iOS 0, 96, 144, 246, 330, 420, 522, 660, 738, 840 and Android 0, 138, 240, 420, 660, 846 plus crops (menus 774–932, emphasis 800–904, dust 546–648). Every string in §4 matched verbatim, including "last seen today at 9:41" (iOS chat) vs "last seen at 9:41" (Android chat), the iOS non-Premium and Android Premium Last Seen footers, "Who can see my last seen time?", "Add exceptions", Devices 3 (iOS Settings) / 4 (Android Privacy), "7.6 MB" (Android only), Delete (red) and Select briefly visible on iOS during menu open/close.
- iOS vs Android differences in §7 spot-checked: scroll only on iOS, ✓ toolbar icon on Android, blur vs dim menu, item order Reply/Copy/Pin/Forward vs Reply/Copy/Forward/Pin, profile buttons vs FAB + Info, avatar right vs left, teal vs blue accents. All confirmed.

**Wrong → corrected**
1. iOS status bar during card transitions: was "stays fixed on black". In fact each card carries its own status bar and scales/moves with it (§2, row 15).
2. iOS row 12 scroll distance: was ≈430 px. Measured ≈250 px (Hide Read Time y≈999→748), with a slight overshoot ≈360 and spring back (§3, §9 step 6).
3. Missing beat on both platforms: a post-production brighten/thicken sweep over "last seen recently" ≈520–575, before and during the "when?" tap. Added as rows iOS 16a / Android 14a, and in §5 and §9 step 9. The hold rows were shortened to 482–519.
4. Profile→chat transition (iOS row 22, Android row 20): started at 700. Corrected to ≈696, and the motion is now described as the whole profile becoming a rounded card that shrinks into the avatar slot (probably post-production), not just the photo.
5. Read-time emphasis timings. iOS: ✓✓ redraw ≈803–812 (was 806–818), bold ≈812–863 (was 812–872), shine ≈816–872 (was 824–878). Android: ✓✓ redraw ≈803–812 (was 812–824), shine ≈822–880, bold ≈833–893. Row 23 now starts at 806. §7 and §9 updated.
6. Android context menu opens at ≈778 (white bubble first visible), not 776.
7. Assets: added the QR-code glyphs (Alicia's username row on both platforms, Settings header), the Android profile toolbar icons, and the camera/message FABs to the icon row.

**Not changed (verified correct):** all frame counts, tap ring coordinates (spot-checked iOS 512/855/748/812/918/572, Android 950/1010/976/617/657), string table, asset list otherwise, loop notes.

