# Shared infrastructure — built once, used by many clips

2026-11-03. Everything here is demo-only (behind `TelegramOfflineDemo.isEnabled` / `PromoDemo.isEnabled()`), lives
in the two trees or in `pipeline/tools`, and is counted **once**, not per clip. Counts say how many of the 32 clips
need the item; sizes are new lines unless stated.

## 1. The iOS generic script runner (`--demo-script script.json`)

**Status: exists since 20:41 today, untested on a take.** `submodules/TelegramUI/Sources/OfflineDemoScript.swift`
(decoder, 309 lines), `OfflineDemoScriptRunner.swift` (stages, display-link beats, warm-up + reset, `positioned` /
`done`, `taps.json`, 1,074 lines), `OfflineDemoTargets.swift` (families `chatList`, `chat`, `composer`,
`contextMenu`, `reactions`, `nav`, `profile`/`settings`, `sheet`/`alert`/`tabBar`, `keyboard`, plus an
accessibility-label fallback, 826 lines), `OfflineDemoTouch.swift` (a real `UITouch` driven through the touches
event, 257 lines). Wired at `ApplicationContext.swift:258`; actions `tap longPress drag scroll type open back wait
end effect command`; start screens `chatList chat profile settings`; commands `confirmSentMessages setNetworkOnline
logGeometry dismissOverlays`; effects `none`. Go marker: `xcrun simctl spawn <udid> notifyutil -p
ph.telegra.demo.scriptGo`. Every plan still budgets a bespoke autopilot — that work is now: run the engine test,
then add per-clip targets and commands.

Needed by all 32 clips (folder_tags uses only the stages, geometry log and markers). To do, once:

| piece | clips | size |
|---|---|---|
| **iOS engine test** = the Android one (`pipeline/clips/_engine_test/script.json` on a release build): proves touches, long press, roll-in, confirm, back, geometry, taps.json, timing (±6 f) | 32 | 1–2 days of takes, fixes in the four files |
| **`record_ios.py`** wrapper (simulator create/boot per clip, locale + 12-hour, status bar 9:41, `simctl addmedia` / privacy grants, launch with the five arguments, `recordVideo`, `notifyutil` go, cut by `positioned` + lead with `-fps_mode passthrough`, taps.json pull, `finish_clip.py finish/verify`, retries on load) — the quote clip's `finish.py` has the frame mapping | 32 | ~300 Python |
| **Crop line as a script field**: generalise `OfflineDemoQuoteScript.layoutWithKeyboardSpace` (gated on `--demo-quote-script`) to `start.params.usefulHeight` / `region: top` applied in `ChatControllerImpl.containerLayoutUpdated` before `validLayout` is stored; also for `ChatbotSetupScreen`, the business-link editor chat, `TextProcessingScreen` | ~18 (every top-window chat clip with a composer) | ~20 |
| **`--demo-window-height 603`** (key window 402×603, status bar still drawn) or per-controller bottom insets, so sheets, pickers and the gift/AI sheets land inside the crop | 6 (todo, more_upload, wallpapers, gifts, effects, ai_compose) | ~30 (fallback ~15 per controller) |
| **Typing extensions**: per-word roll-in (ai_compose), typing into a sheet field (todo title/rows, business_bots chatbots field, rich_formatting), plain-cadence typing without roll-in (quick_replies D6), set-text-only "draft at t0" (more_upload, effects, rich_formatting) | 7 | ~80 |
| **Shared commands** (one file, `OfflineDemoScriptCommands.swift` + TelegramCore helpers taking an `Account`): `deliverIncoming` / `injectMessage` (text, sticker, photo, voice, round video, with bold/custom-emoji entities, read or unread, fixed timestamp), `clearChat` / `deleteMessages` (local, optional dust via `setCurrentDeleteAnimationCorrelationIds`), `resetToStart` (snapshot cross-fade + per-clip restore closure), `restartAnimations` / `playSticker {phase}` (seek visible stickers and custom emoji to a frame; keep playing under sheets and menus — the report demo's gate generalised), `setPresence`, `scrollTo {message, offset}` (hidden or animated with the list's own curve), `pop` / `popToRoot` (animated, no ring), `confirmSentMessages {timestamp, readOutbox: true}` (today it gives one ✓ and the Mac's time), `logGeometry` variants (profile scroll, strip offsets, newest cell) | 20+ | ~250 |
| **Start screens** the runner lacks: Chatbots setup, Business Links list, Privacy ▸ Messages page, profile with the avatar expanded, My Profile, Settings tab (iOS has no start-tab key), group chat by title | 8 | ~60 |
| **Target families still missing** (clip-charged, listed here so names stay consistent): `attach.tab:<label>` / `attach.recentFile[n]`, `todo.done` / `todo.close`, `emoji.tile:<set>:<i>` / `emoji.tab:<set>`, `statusPicker.*` / `statusDuration.*`, `gifts.item/chip`, `appearance.gift`, `aiEditor.*`, `chatbots.*`, `bizbot.pause`, `businessLinks.create`, `web.button`, `sendPreview.*` / `effectPicker.*`, `searchTags.item`, `mentions.row`, `preview.dayNight/slider/applyForBoth`, `sheet.theme:<emoji>`, `picker.asset[n]`, `chat.message[n].fileButton/mediaButton/transcribe`, `chat.adClose`, `chat.translateBar(.menu)`, `contextMenu.language:<code>`, `profile.statusBadge`, `profile.row:Location.thumbnail`, `nameColors/profileColors.swatch` | — | 20–60 each |

Press feedback rule (from the skills): a finger = the control's press feedback first, then its own action; long
presses through the real `ContextGesture`; the composer stays unfocused (no keyboard, no caret) unless a clip needs
the caret (rich_formatting: `customInputView = EmptyInputView()`).

## 2. The Android generic runner — gaps to close once

Exists and is engine-tested (`PromoDemoScript.java` 52 KB, `PromoDemoTargets.java` 40 KB, `PromoDemoWindows`,
`PromoDemoEffects` with `dimHighlight`, `PromoDemoRollIn`; `Tools/promo-demo/paywall/record_android.py`). The
skeptics found these gaps; each would fail a take:

| gap | clips | size |
|---|---|---|
| `open("settings")` waits for `ProfileActivity`; the 13.2 tab is `SettingsActivity` → `start.screen: settings` times out | last_seen, message_privacy_legacy, emoji_status, message_privacy | ~5 |
| `open("chat")` waits for a list child → an **empty chat** never starts (greeting card / lock card) | away, greeting, business_intro, business_links, message_privacy, message_privacy_legacy | ~10 |
| Crop line only for the quote clip: generalise `ChatActivity.promoDemoKeyboardSpace` + `stillBackground` + `drawListImplClipped` to `start.params.usefulHeight` / `keyboardSpaceBelow` / `stillBackground` | ~18 | ~15 |
| `confirmSentMessages` answers `sendMessage` only: add `sendMedia` (media echoed, `TL_updateReadHistoryOutbox` for ✓✓), `sendQuickReplyMessages`, the upload parts (`saveFilePart` → `boolTrue`), postponed paid sends, `autoConfirm` | voice_to_text, more_upload, todo, wallpapers, quick_replies, message_privacy, greeting, away | ~60 |
| `scroll`: to a row / `toTarget` / `landRowAtY`, horizontal lists (`attachBar`, `searchTags`, `reactionsPanel`), per-frame curve (`deltas`/`curve` on the Choreographer), `start.scroll` named anchors (`first`, relative to a message, `bottom`) | no_ads, last_seen, todo, saved_tags, infinite_reactions, translations, faster_download, more_upload | ~90 |
| Commands: `scrollTo`, `pop` (hidden, no ripple), `restartAnimations`, `resetToStart` (snapshot cross-fade), `deliverIncoming` via `processUpdates` (pts = last + 1, seq 0), `setPresence`/`setActivity`, `deleteMessagesWithDust` | 15+ | ~200 |
| Label matching: ignore a trailing ★ / `ImageSpan` (`"Messages  ★"`); plural keys (`_one`/`_other`) with `%d` | message_privacy_legacy, message_privacy | ~10 |
| Target grammar (`NAME`, `PromoDemoTargets.java:72`) accepts only `.chevron/.value/.reactionButton:` parts → add `.transcribe`, `.thumbnail`, `.avatar`, `.fileButton`, `.videoButton`, `.slot`, `.badge` | 6 | ~10 |
| Warm-up reset does not restore reactions, toggled settings, translations, drafts set by a prepare step, consumed unread counters → per-clip restore hook or `warmup: false` + a custom warm-up scenario | infinite_reactions, translations, message_privacy, peer_colors, more_upload, effects, no_ads (ad cache) | ~40 + per clip |
| `fragmentByName` only tries no-arg / `Bundle` constructors → pass `rulesType` etc. (`PrivacyControlActivity(int)`) | message_privacy, last_seen | ~5 |
| Effect registry: `resetChat`, `cardPop`, `bubbleZoom`, `pillZoom`, `sizePulse`, `statusDust`, `statusRollIn`, `showBanner`, `unlockLock`, `highlightMenuItems` (each ~40–150, clip-charged) | 10 | — |
| Android reads only `t` (no `androidT`/`android` overrides): clips with different Android timing or targets keep a `script.android.json` named by `profile.android.json` | 6 (infinite_reactions, profile_badge, pm_noforwards, translations, wallpapers, business_links) | convention |

## 3. Seeder gaps — iOS (`OfflineDemoProfile.swift` + `OfflineDemoAccount.swift`, TelegramCore)

| gap | clips | size |
|---|---|---|
| **Custom-emoji entities in plain text** (`[🧨](tg://emoji?name=…)` → `.CustomEmoji`), bold/italic/url markdown-lite; a single-entity message renders big | animated_emoji, infinite_reactions, peer_colors, more_upload, no_ads, business_bots, translations, wallpapers, ai_compose (verify) | ~60 |
| **Pattern wallpaper** `{patternPath (TGV / gzip of SVG), colors[4], intensity, rotation}` → `TelegramWallpaper.file(isPattern)`; the bundled default doodle is served offline (no file needed for it) | ai_compose, animated_emoji, business_intro, faster_download, more_upload, no_ads, pm_noforwards (opt.), infinite_reactions (opt.), todo/voice_to_text (purple preset, 0 lines) | ~50 |
| **Still wallpaper gradient** (skip `backgroundNode.animateEvent` at `ChatControllerNode.swift:878/2266/3744`) or restore the phase at the reset | greeting, more_upload, todo, voice_to_text, business_links, effects, wallpapers | ~6 |
| **Outgoing read state after a confirm** (`applyOutgoingReadMaxId`) and for empty chats (`maxOutgoingReadId`) | away, greeting, quick_replies, more_upload, todo, business_bots, business_links, voice_to_text, advanced_chat_management | ~10 |
| **Fixed send timestamp** ("9:41:50 PM" today) in the enqueue path, or `MTContext.setGlobalTimeDifference` from `--demo-clock` | greeting, voice_to_text, business_bots, business_links, away, effects, todo | ~15 |
| **Self `emojiStatus`** (`offlineDemoUser(emojiStatusFileId:)`) | folder_tags, message_privacy_legacy, emoji_status | ~8 |
| **Folders**: `color`, `displayTags`, archived flag (`updatePeerChatListInclusion(.archive)`), hidden tab counters | folder_tags, advanced_chat_management | ~30 |
| **Business keys**: `businessHours {timezone, weekly}`, `businessLocation`, `businessIntro {title, text, stickerPath}`, `businessLinks[]` + create/resolve stubs, `greetingStickers` (`CloudGreetingStickers`), `quickReplies[]` (`QuickReplyCloud`), bot users (`BotUserInfo.isBusiness`, resolved-by-name cache, `managingBot`), `InlineBusinessBotMessageAttribute` | business_hours, business_location, business_intro, business_links, away, greeting, quick_replies, business_bots | ~300 in all |
| **Transcription attribute** + expanded-by-default gate; `transcribeAudio` stub with delay | animated_userpics, profile_badge, voice_to_text | ~60 |
| **Media**: `media.size` declared, scripted download status (`messageMediaFileStatus` override, curve, `loopReset`), recently-sent files offline, `getMessagesLoadIfNecessary` → local; video avatar (`videoRepresentations`) + `photos.getUserPhotos` answer; `media.round`/`voice` at run time | faster_download, more_upload, animated_userpics, effects, voice_to_text | ~350 |
| **Reactions**: custom-emoji reactions with `recentPeers`, `isTags: true` tags + `SavedMessageTags`, `messageReadStats` stub, `reportDemo.topCount`, per-user limit 3, `addReactions` / `resetReactions` commands | infinite_reactions, saved_tags, voice_to_text, last_seen (read date) | ~150 |
| **Peer flags**: `requirePremium` / `chargesStars`, `nameColor` / `backgroundEmoji`, `birthday`, `pinnedGifts`, `storiesSeen`, `lastSeen: recentlyHidden`, `copyProtectionTips`, `videoCalls: false` | message_privacy, message_privacy_legacy, peer_colors, pm_noforwards, last_seen | ~60 |
| **Account stubs**: `AccountPrivacySettings` (all 17 requests), blocked count, two-step, sessions, `GlobalPrivacySettings`, `StarsContext` state + balance, `appConfig` block (`stars_paid_messages_available`, translation enabled, `reactions_user_max_premium`) | message_privacy_legacy, last_seen, message_privacy, gifts, translations, infinite_reactions | ~150 |
| **Lists and caches**: `AvailableMessageEffects` + file loader, `CloudEmojiPacks` (exists via manifest), `CloudAnimatedEmojiAnimations`, `CloudIconStatusEmoji` / featured / recent statuses, `CloudUniqueStarGifts`, peer-colour palettes (both scopes), chat themes (`SharedDataKeys.chatThemes` + `CachedUserData.chatTheme`), sponsored message cache (+ mid-history position, second unread divider), AI styles + `composeMessageWithAI` responder, canned translations in `translateMessagesByPeerId`, copy-protection toggle, quick-reply send, wallpaper upload/apply, gift catalogue / collections / upgrade preview+commit / resale | effects, animated_emoji, wallpapers, emoji_status, gifts, peer_colors, animated_userpics, no_ads, ai_compose, translations, pm_noforwards, quick_replies | each 40–120; ~900 in all |
| **Demo gates / tips**: hide Send Money row, business-intro footer, emoji search row, "contains emoji from N packs" tip, Style tooltip, chat theme preview tips, `copyProtectionTips`, capture protection off, `isLocked` toolbar | pm_noforwards, wallpapers, business_intro, animated_emoji, infinite_reactions, ai_compose | ~5 each |

## 4. Seeder gaps — Android (`PromoDemoProfile` / `PromoDemoSeeder`, responders in `PromoDemo.handleRequest`)

The seeder stores text-only messages, static-WEBP custom emoji reachable only from markdown, no `TL_userFull`, no
folders, no reactions, no wallpaper. Build these once (each estimate from the plans; the first user pays):

| gap | clips | size |
|---|---|---|
| **Message media** `media: {type: photo \| album \| sticker (TGS un-gzipped + `TL_photoPathSize` thumb) \| voice (waveform) \| round \| video (streamable, declared size, stripped thumb) \| file \| webpage \| poll}` staged at `FileLoader.getPathToAttach`, `replyTo` → `TL_messageReplyHeader`, `daysAgo`, `grouped_id` albums, service rows (call) | ~20 (every chat clip) | ~250 |
| **Animated TGS custom emoji** in `customEmoji()` (`application/x-tgsticker`, un-gzipped, thumb, `putDocuments`) + `TL_messageEntityCustomEmoji` / bold / italic / url in plain text; a helper for `AnimatedEmojiSpan`s in typed text | ~18 | ~100 |
| **`TL_userFull` seed or `users.getFullUser` answer** (bio, business hours / location / intro, birthday, saved music, `stargifts_count` + `flags2`, `stories_pinned_available`, wallpaper, `contact_require_premium`, `phone_calls_available`); must exist before the chat opens | business_hours, business_location, business_intro, business_links, animated_userpics, pm_noforwards, gifts, peer_colors, last_seen, message_privacy, message_privacy_legacy, profile_badge, wallpapers, rich_formatting (channelFull) | ~120 |
| **Emoji status on users** (`TL_emojiStatus`, `flags |= 1<<30`) with TGS or static WEBP | away, business_hours, business_intro, folder_tags, last_seen, message_privacy_legacy, pm_noforwards, peer_colors, emoji_status | ~15 |
| **Dialog filters / folders** (`TL_dialogFilterDefault` + ids 2…, colours, `tags_enabled`, archived `folder_id` + `TL_dialogFolder`) | folder_tags, advanced_chat_management, profile_badge, animated_userpics, emoji_status | ~120 |
| **Reactions**: `TL_messageReactions` on messages (counts, chosen, `recent_reactions`, `reactions_as_tags`), `getAvailableReactions` answer with role documents staged from the designers' folder (icon WebP + appear / select / activate / effect / around / center TGS), `top_reactions` prefs | infinite_reactions, no_ads, peer_colors, translations, rich_formatting, voice_to_text, last_seen, saved_tags, effects (own list) | ~200 |
| **Wallpaper**: theme override (`OverrideWallpaperInfo` from a JPEG) or pattern + 4 colours in `themeconfig`; per-chat `TL_userFull.wallpaper` / `saveChatWallpaper` | ~16 | ~80 |
| **Emoji packs / AnimatedEmojies set** (`TL_messages_stickerSet` into the stickers cache or answered to `getEmojiStickers` / `getStickerSet`, `thumb_document_id`, `EmojiAnimations` effects set) | animated_emoji, infinite_reactions, emoji_status, quick_replies, wallpapers | ~200 |
| **Group / channel full**: `TL_chatFull` participants with online statuses, megagroup `TL_channelFull` (`online_count`, `available_reactions`), channel `participants_count`, `creator`/admin rights, `call_active` | todo, infinite_reactions, peer_colors, translations, rich_formatting, emoji_status | ~100 |
| **Incoming delivery** (`TL_updates{updateNewMessage}` with pts chain, read or unread, media) + typing activity | away, greeting, business_bots, effects, voice_to_text, quick_replies, message_privacy, translations, wallpapers, todo | ~120 |
| **Request responders** (one `PromoDemo<Clip>.respond` each, chained in `handleRequest`; never answer errors): privacy set (`getPrivacy` per key, global, TTL, blocked, authorizations, password), `getOutboxReadDate`, Stars status, `getStickers` (greeting), `getQuickReplies`, `contacts.search` + `getConnectedBots`, business links ×3, `getPinnedStories` + `getSearchCounters`, `getSponsoredMessages`, `translateText`, `transcribeAudio`, `getAvailableEffects`, `toggleNoForwards`, `getDialogFilters`, `getSavedReactionTags`, `composeMessageWithAI` + `ai_styles` pref, gift set (saved gifts, collections, catalogue, upgrade, resale), wallpaper upload + `setChatWallPaper`, `getUniqueGiftChatThemes` (empty) | ~24 | 20–120 each; ~1,000 in all |
| **Early prefs / app config** passthrough (`mainconfig`: `stargifts_*`, `starsPaidMessagesAvailable`, `rich_message_posting`, `savedMessagesUnsupported`, hint counters `aihintshown`, `savedhint`, `dayNightWallpaperSwitchHint`, `MessageSeenTooltip`), `translating_dialog_languages2`, `chatTheme_<account>_<did>`, `chatthemeconfig` | ~10 | ~40 |
| **Photo stories** + `getPinnedStories` answer with sharp thumbs | business_hours, business_location, pm_noforwards, gifts | ~90 |
| **Avatars rendered from `emoji` + colours** (Android ignores `emoji` for chats and the self user): a Pillow script in the pipeline that writes the JPEG the iOS seeder would render | todo, business_intro, greeting, away, business_hours | ~30 Python |
| Small gates: `FlagSecureReason` no-op, `LiteMode` flags for play-once stickers, `performanceClass` high, hidden "Dump Canvas", `rich_message_posting: disabled`, `ThanosEffect` on the demo clock | pm_noforwards, profile_badge, todo, wallpapers, last_seen, no_ads | ~5 each |

## 5. Slow-motion clock audit (Android, 5× capture)

Real-time clocks the animator scale ignores, found by the skeptics; route through `PromoDemo.uptime/wall/elapsed`
or `scaledDuration`, Lottie through `Choreographer60FpsContent` **or** `RLottieDrawable` speed (never both):
`ThanosEffect` Δt (last_seen, pm_noforwards, no_ads, todo, wallpapers, effects), `TranscribeButton` arc,
`SeekBarWaveform` shimmer, `AnimatedFileDrawable` frame pacing (voice_to_text, faster_download, more_upload),
ExoPlayer speed re-applied after prepare (animated_userpics, faster_download), `SelectAnimatedEmojiDialog` press
progress (infinite_reactions, emoji_status), `ReactionsContainerLayout` press progress, `BottomSheet` open delay,
`AnimatedTextView`, `Bulletin` timers, `ItemTouchHelper` drag + `UndoView` (advanced_chat_management), `AiButtonDrawable`
220 ms, `justAgreedToNotAskDialogs` 5 s rule, typing-activity 5 s expiry, EditText handle timers, search debounce.
One pass ~120 lines; verify with `speed_check.py` on each first take. Also: after any click that opens a sheet or
popup the app draws no frame for 130–180 ms — tap only after animations settle.

## 6. Demo overlays for the old clips' post effects (in-app, demo-only)

Generic helpers, then clip-specific uses:

| helper | clips | size (iOS / Android) |
|---|---|---|
| **Snapshot cross-fade reset** (`resetToStart`): snapshot the window, restore state (delete messages, restore filters, scroll, presence), fade 0.2–0.45 s | advanced_chat_management, business_intro, business_bots, ai_compose, animated_emoji, quick_replies, greeting, away, wallpapers, todo, pm_noforwards, emoji_status, translations, no_ads | ~60 / ~60 + per-clip restore |
| **Scale pop / pulse** on a live node (card pop, bubble zoom with shadow, pill zoom, size pulse, button attention pulse, badge pulse, row pulse) | business_intro, faster_download, more_upload, animated_emoji, profile_badge (opt.), emoji_status | ~70 / ~70 per variant |
| **Dust / Thanos reuse** on arbitrary views (status subtitle, menu rows, service pills, lock icon) — iOS `DustEffectLayer` needs an 8-bit standard-range snapshot | last_seen, pm_noforwards, todo, wallpapers, no_ads (native), effects | ~40 / ~40 |
| **Roll-in text reveal** of a result or subtitle (word-by-word streaming, status type-on) | ai_compose, last_seen | ~60 / ~60 |
| **Red highlight box** over menu rows | pm_noforwards | ~40 / ~40 |
| **Status-set burst replay** at a row's status icon | emoji_status | ~80 / ~60 |
| **In-app notification banner** (Android has none) | translations | — / ~150 |
| **Studio overlay** (blurred chat + live scaled bubble + colour grid) | peer_colors | ~470 / ~470 (clip-specific) |
| **Lock-unlock overlay** (premium_unlock Lottie + dust + title move) | wallpapers | ~60 / ~70 |

Dropped post effects (no helper): flights of emoji/avatars/tabs into targets, 3D spinning glyphs, marker scribbles,
shimmer sweeps, hand-made pushes and cube rotations inside one take (those become pipeline steps, §8), the
duck-eats-ad animation, blur-in sheets, per-block grey→colour fades.

## 7. Devices

- **Android AVD `pixel-paywall`** (1206×2622 @ 480 dpi = 402×874 dp, GPU host, headless): exists and recorded the
  engine test. Clone per clip for parallel takes. Variants to script in `device-setup.sh`: `hw.keyboard=no` + Gboard
  suggestions off (animated_emoji; 1 clip), audio input on and no `-no-audio` + `RECORD_AUDIO` (voice_to_text; 1),
  `geo fix` + location permissions (business_location; 1), gallery push with mtimes + media scan (wallpapers, todo,
  more_upload; 3), staged private `recent/` files via `run-as` (more_upload), `persist.sys.timezone` + 12-hour
  (business_hours), gesture vs 3-button nav bar (decision), SystemUI demo-mode double-entry check (exists).
- **iOS simulator** per clip ("iPhone 18 Pro <feature>", iOS 27.0): locale + `AppleICUForce12HourTime`, status bar
  9:41, `simctl privacy grant photos/microphone/location`, `simctl addmedia` for gallery clips, `simctl location set`
  (business_location). Release `release_sim_arm64` with fake codesigning for every take.

## 8. Capture → normalise → finish pipeline (`pipeline/tools`)

Exists: `finish_clip.py finish / verify / taps` (crop, measured ring style, 780×1170 @ 60, bt709, bit-identical seam,
contact sheet), Android `record_android.py` + `takes.py normalize` (slow-motion speed-up with real frames), the
schema doc. To add, once:

| step | clips | size |
|---|---|---|
| `record_ios.py` (see §1) and a `record_all.py` that runs clip × platform × language, keeps raw takes, never overwrites a delivered file on failure | 32 | ~400 |
| **Dissolve to frame 0** (`--loop dissolve <frames>`: last N frames cross-fade into frame 0 of the same take, last frame bit-identical) | effects, greeting (fallback), away (fallback), todo (fallback), voice_to_text (fallback) | ~40 |
| **Multi-take composition**: `cardswap` (last_seen: two segments + the still hold) and `cube` (message_privacy: two takes, four rotation windows); After Effects keeps the 3D flip of message_privacy_legacy | 2 (+1 in AE) | ~300 |
| **`spotlight.py`** from the app's geometry log (dim to 30 %, label 1.17×/1.15× recolour, pill 1.05×; also the row lift of message_privacy_legacy) | folder_tags, message_privacy_legacy | ~250 |
| **`slideToStart`** / lead splice (the take's own lead frames slid in as the loop ending) | voice_to_text | ~70 |
| **Composite scene** with pipeline graphics ("Screenshot Blocked": icon, label per language, phone brackets, backdrop) | pm_noforwards | ~100 + graphics |
| Optional: `zoom` between two steady frames (business_location), `magnify` ring kind (todo), per-tap ring colour (voice_to_text), overlay-artefact tolerance in the hold test (seen once in the engine test) | 3 | ~80 each |
| **Verification runner**: ffprobe format, holds/repeats, seam, status bar mask, beat lateness vs storyboard (±6 f) and vs English (±2 f), contact-sheet review list, missing-string scan per language | 32 | ~200 |

## 9. The localization run

- UI strings: iOS `--demo-strings <lang>.strings --demo-language <lang>` + simulator locale; Android
  `"languageFile": "<lang>.xml"` (or `appLanguage` for a bundled one). Exports from translations.telegram.org per
  language, complete for every key on screen (a missing key shows English and fails review).
- Content: `profile.<lang>.json` per clip (names, messages, folder names, bios, business texts, typed replies, the
  selected word); every renamed person updated in the script's text targets. Needs a translation workflow (who
  translates ~32 × 20 files) — decision G11. Keep in English: pack titles, server data (gift and attribute names),
  business names where the plan says so.
- Timing: the same `script.json` for every language; typing clips keep the per-glyph stagger, so beats after the
  typing move by the length difference (documented per clip); everything else is layout, not timing. RTL (ar, fa):
  mirrored layout — every tap target's live position comes from the runner, the crop window stays.
- Batch: `record_all.py` (one simulator/AVD per clip, languages in sequence), verification per file, a review sheet
  (first frame, longest strings, RTL) per language. Budget: ~32 × 2 × 20 = 1,280 takes; at ~3–5 min each with
  retries, ~80–100 machine-hours; needs the generic runners stable first.
- Language list: **TBD** (the previous blog clips used 20).

## 10. Asset tooling

`prepare.py` (Android stripped thumbs), a TGS → un-gzipped JSON + `TL_photoPathSize` thumb staging step in the Android
record script, `fetch_assets.py` (emoji sets by short name with a bot token; collectible gifts from t.me/nft pages),
`make_heart_tgs.py` (flat template emoji), the emoji-avatar renderer (§4), a gradient-wallpaper renderer (saved_tags,
translations, business_intro colours), an `MKMapSnapshotter` one-off (business_location, business_hours), a
first-frame WEBP 100×100 renderer for static statuses (cake), `ffmpeg` helpers (loop a video to 194 s, trim an OGG to
6 s, derive a JPEG still from an MP4). Export procedures from a signed-in client for chat themes, the peer-colour
palette and the Papakha upgrade preview must be written down once (`assets-needed.md` §9).
