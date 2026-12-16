package org.telegram.messenger.promodemo;

import android.content.Context;
import android.content.SharedPreferences;
import android.text.TextUtils;
import android.util.Log;

import org.telegram.messenger.ApplicationLoader;
import org.telegram.messenger.FileLoader;
import org.telegram.messenger.ImageLoader;
import org.telegram.messenger.LocaleController;
import org.telegram.messenger.MessageObject;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.MessagesStorage;
import org.telegram.messenger.NotificationCenter;
import org.telegram.messenger.UserConfig;
import org.telegram.messenger.Utilities;
import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;
import org.telegram.tgnet.tl.TL_account;
import org.telegram.tgnet.tl.TL_iv;
import org.telegram.tgnet.tl.TL_stories;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Components.AnimatedEmojiDrawable;
import org.telegram.ui.Components.MarkdownParser;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.lang.reflect.Field;
import java.lang.reflect.Modifier;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Map;

/**
 * Turns a {@link PromoDemoProfile} into the app's own data structures and injects them:
 * fabricated self user (account 0), users/chats/channels with local avatars, dialogs with last messages,
 * unread counts, pinned/muted state, and video stories for the chat-list stories header.
 *
 * All ids are synthetic and deterministic (same profile → same ids), so recordings are reproducible.
 */
public final class PromoDemoSeeder {

    private static final String TAG = PromoDemo.TAG;
    private static final int ACCOUNT = 0;
    private static final int DC_ID = 2;
    private static final long SELF_ID = 1000L;
    private static final long USER_ID_BASE = 1001L;
    private static final long CHAT_ID_BASE = 2001L;
    private static final long CHANNEL_ID_BASE = 3001L;
    private static final long PHOTO_ID_BASE = 5_000_001L;
    private static final long STORY_DOC_ID_BASE = 7_000_001L;

    private final PromoDemoProfile profile;
    private final boolean slowNetwork;

    private final Map<PromoDemoProfile.Peer, TLRPC.User> users = new HashMap<>();
    private final Map<PromoDemoProfile.Peer, TLRPC.Chat> chats = new HashMap<>();
    private TLRPC.User self;
    private int nextMessageId = 1;
    private long nextPhotoId = PHOTO_ID_BASE;
    private long nextDocId = STORY_DOC_ID_BASE;
    private int nextStoryId = 1;

    public PromoDemoSeeder(PromoDemoProfile profile, boolean slowNetwork) {
        this.profile = profile;
        this.slowNetwork = slowNetwork;
    }

    // ---------------------------------------------------------------- early preferences

    /**
     * Written right after the isolated context is installed and before SharedConfig/Theme load their
     * state: theme selection and every one-time hint, tooltip or permission prompt the recorded screens
     * could show. Key names are the app's own (see docs/promo-demos-android.md).
     */
    static void writeEarlyPreferences(Context ctx, PromoDemoProfile profile) {
        SharedPreferences.Editor main = ctx.getSharedPreferences("mainconfig", Context.MODE_PRIVATE).edit();
        // theme: pick the built-in base theme, disable automatic night switching
        main.putString("theme", profile.themeBase);
        main.putString("nighttheme", profile.themeBase);
        main.putInt("selectedAutoNightType", 0);
        // one-time UI on the chat list / stories viewer
        main.putLong("askNotificationsAfter", -2L);
        main.putBoolean("filterhint", true);
        main.putBoolean("archivehint", false);
        main.putBoolean("archivehint_l", true);
        main.putLong("cache_hint_showafter", Long.MAX_VALUE);
        main.putInt("accountswitchhint", 3);
        main.putString("suggestedLangCode", profile.appLanguage);
        main.putString("language_showed2", profile.appLanguage);
        main.putBoolean("storiesIntroShown", true);
        main.putBoolean("storyReactionsLongPressHint", true);
        main.putInt("taptostorysoundhint", 3);
        main.putInt("taptostoryhighlighthint", 3);
        main.putBoolean("storyhint", false);
        main.putInt("dayNightThemeSwitchHintCount", 0);
        main.putInt("fastScrollHintCount", 0);
        main.putBoolean("noSoundHintShowed", true); // no_ads: no "Press the volume buttons to turn sound on" over autoplay videos
        main.putBoolean("showFiltersTooltip", false);
        main.putBoolean("keepAliveService", false);
        // a chat's composer and reply panel: "Long tap to send your message later.", "Tap here for reply options"
        main.putInt("scheduledHintShows", 3);
        main.putInt("scheduledOrNoSoundHintShows", 3);
        main.putBoolean("replyingOptionsHintShown", true);
        main.putBoolean("forwardingOptionsHintShown", true);
        // the mic hold: "Slide up to lock recording" over the lock pill (ChatActivityEnterView.ControlsView.showTooltipIfNeed
        // shows it while SharedConfig.lockRecordAudioVideoHint < 3; voice_to_text, DECISIONS 42)
        main.putInt("lockRecordAudioVideoHint", 3);
        // HintsController's counted hints (e.g. "Hold to record audio. Tap to switch to video." after a chat's open
        // transition, shown with a 20% chance up to 3 times): every one at its limit
        main.putInt("needShowRoundHint2", 3);
        main.putInt("aihintshown", 3); // "Rewrite, translate, or correct your text using AI." over a composer with text (business_links)
        // todo: "inappCamera": false — the attach sheet's first tile is the static camera button, not a live preview
        // (the emulator's virtual scene, and the status bar's camera-in-use indicator)
        if (profile.raw != null && profile.raw.has("inappCamera")) {
            main.putBoolean("inappCamera", profile.raw.optBoolean("inappCamera", true));
        }
        if (profile.raw != null && profile.raw.has("starsPaidMessagesAvailable")) {
            main.putBoolean("starsPaidMessagesAvailable", profile.raw.optBoolean("starsPaidMessagesAvailable", true));
        }
        main.putBoolean("bizbothint", true); // "Only you can see that this message is sent by bot." at the first bot-sent bubble (business_bots)
        main.putInt("needShowRoundHintChannel2", 3);
        main.putInt("channelsuggesthint", 3);
        main.putInt("channelgifthint", 3);
        main.putInt("groupEmojiPackShownHint", 1);
        main.putInt("accountswitchhint", 3);
        main.putInt("giftMessaheHint", 3);
        main.putInt("playbackspeedhint", 3);
        main.putInt("hints_controller_GuestBotPrivacy", 3);
        // a profile may pin the device performance class: the emulator measures AVERAGE (4 vCPUs), a flagship phone is
        // HIGH (the QR screen's code intro, glass blur and immediate items)
        if ("high".equals(profile.raw != null ? profile.raw.optString("performanceClass", "") : "")) {
            main.putInt("overrideDevicePerformanceClass", org.telegram.messenger.SharedConfig.PERFORMANCE_CLASS_HIGH);
        }
        // the Liquid Glass interface (Settings > Power Saving, off by default): glass tab bar and surfaces
        // "chatThanos": false keeps the dust ("thanos") effect off a deleted message (a GL particle effect on its own clock;
        // the plain fade of the item animator is what a slow-motion take can record) — the preset the app would pick otherwise
        final boolean noThanos = profile.raw != null && !profile.raw.optBoolean("chatThanos", true);
        // "loopStickers": false — a chat's animated stickers play once per appearance and rest on their last frame (the
        // app's own Power Saving switch; profile_badge: the sticker is still at both ends of the loop)
        final boolean noLoop = profile.raw != null && !profile.raw.optBoolean("loopStickers", true);
        if (profile.raw != null && profile.raw.optBoolean("liquidGlass", false)) {
            int flags = org.telegram.messenger.LiteMode.PRESET_HIGH | org.telegram.messenger.LiteMode.FLAG_LIQUID_GLASS;
            if (noThanos) {
                flags &= ~org.telegram.messenger.LiteMode.FLAG_CHAT_THANOS;
            }
            if (noLoop) {
                flags &= ~org.telegram.messenger.LiteMode.FLAG_ANIMATED_STICKERS_CHAT;
            }
            main.putInt("lite_mode6", flags);
        } else if (noThanos || noLoop) {
            int flags = org.telegram.messenger.LiteMode.PRESET_HIGH;
            if (noThanos) {
                flags &= ~org.telegram.messenger.LiteMode.FLAG_CHAT_THANOS;
            }
            if (noLoop) {
                flags &= ~org.telegram.messenger.LiteMode.FLAG_ANIMATED_STICKERS_CHAT;
            }
            main.putInt("lite_mode6", flags);
        }
        // folder tags (Settings > Folders > Show Folder Tags): the preference MessagesController reads at start-up; the
        // seeded messages.dialogFilters answer carries the same tags_enabled (PromoDemoFolderTags)
        if (profile.raw != null && profile.raw.optBoolean("folderTags", false)) {
            main.putBoolean("folderTags", true);
        }
        // a business profile's hours: the timezone list TimezonesController reads at its first use (the device's zone,
        // so the hours cell shows no "my time / local time" switch); help.getTimezonesList is answered with the same list
        PromoDemoBusinessHours.writeTimezonesPreference(main);
        // stories render into a TextureView (not a SurfaceView), so the video is drawn inside the animated
        // container while the viewer opens and during the page transition (SharedConfig reads "userconfing")
        ctx.getSharedPreferences("userconfing", Context.MODE_PRIVATE).edit().putBoolean("useSurfaceInStories", false).apply();
        if (profile.raw != null && profile.raw.has("tagTitles")) {
            // saved_tags: isSupportedTags() needs the saved dialogs "supported" (messages.getSavedDialogs never answers
            // offline) for the tag-search icon and the tag picker's long-press menu; the one-time tag hints already seen
            main.putBoolean("savedMessagesUnsupported", false);
            main.putInt("savedhint", 1);
            main.putInt("savedsearchhint", 1);
            main.putInt("savedsearchtaghint", 1);
        }
        main.apply();

        SharedPreferences.Editor notif = ctx.getSharedPreferences("Notifications", Context.MODE_PRIVATE).edit();
        notif.putBoolean("askAboutContacts", false);
        notif.putBoolean("askAboutContacts2", false);
        notif.putBoolean("askedAboutMiuiLockscreen", true);
        notif.putBoolean("askedAboutFSILockscreen", true);
        notif.putBoolean("pushService", false);
        notif.apply();

        SharedPreferences.Editor user = ctx.getSharedPreferences("userconfing", Context.MODE_PRIVATE).edit();
        user.putBoolean("syncContacts", false);
        user.putBoolean("suggestContacts", false);
        user.apply();
    }

    // ---------------------------------------------------------------- seeding

    public void seed() throws Exception {
        buildSelf();
        buildPeers();
        placeAvatars();
        seedSelfStatus();
        seedPeerStatuses();
        seedUserConfig();
        PromoDemoPeerColors.seedPalette(profile); // peer_colors: "fullPeerColors"
        applyLanguage();
        applyTheme();
        seedDialogs();
        seedReadState();
        PromoDemoBots.seedManagedChats(this, profile);
        seedFullUsers();
        PromoDemoGifts.seed(this, users, self, fullUsers); // gifts: gift counts, the collectible status, Stars
        seedChatThemes();
        seedSelfExtras();
        seedFullChats();
        seedNoPaidMessagesExceptions();
    }

    /** The named contact's user id (0 = none). */
    long userId(String name) {
        PromoDemoProfile.Peer p = profile.findPeer(name);
        return p != null && users.containsKey(p) ? users.get(p).id : 0;
    }

    /** The named peer's dialog id (a user's id, -id for a group or channel; 0 = none); "me" is the self user. */
    long dialogId(String name) {
        if (name == null) {
            return 0;
        }
        if ("me".equalsIgnoreCase(name) || "self".equalsIgnoreCase(name) || profile.me != null && name.equals(profile.me.displayName())) {
            return SELF_ID;
        }
        PromoDemoProfile.Peer p = profile.findPeer(name);
        if (p == null) {
            return 0;
        }
        if (users.containsKey(p)) {
            return users.get(p).id;
        }
        if (chats.containsKey(p)) {
            return -chats.get(p).id;
        }
        return 0;
    }

    /** The named seeded user (business_links: the peer a chat link resolves to); null = none. */
    TLRPC.User user(String name) {
        final PromoDemoProfile.Peer p = name != null ? profile.findPeer(name) : null;
        return p != null ? users.get(p) : null;
    }

    /** True for a seeded user whose profile has no messages: its chat opens empty (no history request). */
    public boolean isEmptySeededChat(long userId) {
        for (java.util.Map.Entry<PromoDemoProfile.Peer, TLRPC.User> e : users.entrySet()) {
            if (e.getValue().id == userId) {
                return e.getKey().messages.isEmpty();
            }
        }
        return false;
    }

    /** A message id after every seeded one, as the server gives a sent message. */
    synchronized int allocateMessageId() {
        return nextMessageId++;
    }

    private volatile boolean seeded;

    /** True once the dialogs (users, chats, messages) have been handed to the app (PromoDemoFolderTags answers after that). */
    boolean isSeeded() {
        return seeded;
    }

    /** The named seeded peer as an input peer (a folder's include_peers); null = unknown. */
    TLRPC.InputPeer inputPeer(String name) {
        final long did = dialogId(name);
        if (did == 0) {
            return null;
        }
        if (did > 0) {
            final TLRPC.TL_inputPeerUser p = new TLRPC.TL_inputPeerUser();
            p.user_id = did;
            p.access_hash = did == SELF_ID ? self.access_hash : accessHash(did);
            return p;
        }
        final PromoDemoProfile.Peer peer = profile.findPeer(name);
        final TLRPC.Chat chat = peer != null ? chats.get(peer) : null;
        if (chat instanceof TLRPC.TL_channel) {
            final TLRPC.TL_inputPeerChannel p = new TLRPC.TL_inputPeerChannel();
            p.channel_id = chat.id;
            p.access_hash = chat.access_hash;
            return p;
        }
        final TLRPC.TL_inputPeerChat p = new TLRPC.TL_inputPeerChat();
        p.chat_id = -did;
        return p;
    }

    /**
     * The self user's emoji status (profile me.emojiStatus = a customEmoji name, me.emojiStatusAlt its emoji): the
     * custom emoji document staged like an article's, so the chat-list title shows it instead of the premium star.
     */
    private void seedSelfStatus() {
        final org.json.JSONObject me = profile.raw != null ? profile.raw.optJSONObject("me") : null;
        final String name = me != null ? me.optString("emojiStatus", null) : null;
        if (TextUtils.isEmpty(name)) {
            return;
        }
        final TLRPC.Document doc = customEmoji(name, me.optString("emojiStatusAlt", "⭐"));
        if (doc == null) {
            Log.w(TAG, "emojiStatus '" + name + "' has no customEmoji file");
            return;
        }
        final TLRPC.TL_emojiStatus status = new TLRPC.TL_emojiStatus();
        status.document_id = doc.id;
        self.emoji_status = status;
        self.flags |= 1073741824; // emoji_status (flag 30)
        Log.i(TAG, "emoji status: " + name + " = document " + doc.id);
    }

    /** A contact's emoji status (contact "emojiStatus" = a customEmoji name, "emojiStatusAlt" its emoji), as the self user's. */
    private void seedPeerStatuses() {
        for (Map.Entry<PromoDemoProfile.Peer, TLRPC.User> e : users.entrySet()) {
            final PromoDemoProfile.Peer p = e.getKey();
            if (TextUtils.isEmpty(p.emojiStatus)) {
                continue;
            }
            final TLRPC.Document doc = customEmoji(p.emojiStatus, p.emojiStatusAlt);
            if (doc == null) {
                Log.w(TAG, "emojiStatus '" + p.emojiStatus + "' of " + p.displayName() + " has no customEmoji file");
                continue;
            }
            final TLRPC.TL_emojiStatus status = new TLRPC.TL_emojiStatus();
            status.document_id = doc.id;
            e.getValue().emoji_status = status;
            e.getValue().flags |= 1073741824; // emoji_status (flag 30)
            Log.i(TAG, "emoji status of " + p.displayName() + ": " + p.emojiStatus + " = document " + doc.id);
        }
    }

    /**
     * A contact with "outgoingRead": every message the viewer sends it counts as read (check-check at the confirmation),
     * the server's read_outbox_max of a chat that has no history to seed it from (SendMessagesHelper reads the map).
     */
    private void seedReadState() {
        final MessagesController mc = MessagesController.getInstance(ACCOUNT);
        for (Map.Entry<PromoDemoProfile.Peer, TLRPC.User> e : users.entrySet()) {
            if (e.getKey().outgoingRead) {
                mc.dialogs_read_outbox_max.put(e.getValue().id, Integer.MAX_VALUE / 2);
                Log.i(TAG, "outgoing messages to " + e.getKey().displayName() + " count as read");
            }
        }
        for (Map.Entry<PromoDemoProfile.Peer, TLRPC.Chat> e : chats.entrySet()) { // todo: a group's sent checklist reads ✓✓
            if (e.getKey().outgoingRead) {
                mc.dialogs_read_outbox_max.put(-e.getValue().id, Integer.MAX_VALUE / 2);
                Log.i(TAG, "outgoing messages to " + e.getKey().displayName() + " count as read");
            }
        }
    }

    /**
     * todo: the full chat of a group with "onlineCount" or "wallpaper" — every member as a participant (the subtitle
     * counts them: "8 members"; the online ones, self included, make ", 5 online"), the chat's own wallpaper — handed
     * to MessagesController as the cached full chat, so the chat opens with them; messages.getFullChat stays unanswered.
     */
    /**
     * message_privacy: profile {@code "removeFeeExceptions": [names]} — the users exempt from the message fee, so the
     * Privacy > Messages page's "Remove Fee" row counts them (that list is only loaded with the privacy settings, which
     * nothing requests in the demo).
     */
    private void seedNoPaidMessagesExceptions() {
        final org.json.JSONArray names = profile.raw != null ? profile.raw.optJSONArray("removeFeeExceptions") : null;
        if (names == null || names.length() == 0) {
            return;
        }
        final TLRPC.TL_privacyValueAllowUsers allow = new TLRPC.TL_privacyValueAllowUsers();
        for (int i = 0; i < names.length(); i++) {
            final TLRPC.User u = user(names.optString(i));
            if (u != null) {
                allow.users.add(u.id);
            }
        }
        final java.util.ArrayList<TLRPC.PrivacyRule> rules = new java.util.ArrayList<>();
        rules.add(allow);
        org.telegram.messenger.ContactsController.getInstance(ACCOUNT).setPrivacyRules(rules, org.telegram.messenger.ContactsController.PRIVACY_RULES_TYPE_NO_PAID_MESSAGES);
        Log.i(TAG, "remove-fee exceptions: " + allow.users.size() + " users");
    }

    private void seedFullChats() {
        final MessagesController mc = MessagesController.getInstance(ACCOUNT);
        for (Map.Entry<PromoDemoProfile.Peer, TLRPC.Chat> e : chats.entrySet()) {
            final PromoDemoProfile.Peer p = e.getKey();
            final TLRPC.Chat chat = e.getValue();
            if (chat instanceof TLRPC.TL_channel && p.wallpaper != null) {
                // no_ads (stage 2, DECISIONS 53): a channel's own wallpaper (the chat reads the per-dialog wallpaper
                // ChatThemeController saved; channels.getFullChannel stays unanswered offline, so nothing resets it).
                // Only groups had it before, so 8Bit Times showed the default doodle pattern.
                final TLRPC.WallPaper wp = buildWallpaper(p.wallpaper, chat.id);
                if (wp != null) {
                    org.telegram.messenger.ChatThemeController.getInstance(ACCOUNT).saveChatWallpaper(-chat.id, wp);
                }
                Log.i(TAG, "channel wallpaper of " + p.displayName() + ": " + (wp != null));
            }
            if (chat instanceof TLRPC.TL_channel && p.raw != null && p.raw.optBoolean("fullChannel", false)) {
                // translations: a channel's full info, so its header reads "439,093 subscribers" (not "public channel")
                final TLRPC.TL_channelFull full = new TLRPC.TL_channelFull();
                full.id = chat.id;
                full.about = "";
                full.participants_count = p.raw.optInt("subscriberCount", chat.participants_count);
                full.flags |= 1;
                full.notify_settings = new TLRPC.TL_peerNotifySettings();
                full.chat_photo = new TLRPC.TL_photoEmpty();
                full.read_inbox_max_id = Integer.MAX_VALUE;
                full.read_outbox_max_id = Integer.MAX_VALUE;
                full.pts = 1;
                mc.putChatFull(full);
                MessagesStorage.getInstance(ACCOUNT).updateChatInfo(full, false);
                Log.i(TAG, "full channel of " + p.displayName() + ": " + full.participants_count + " subscribers");
                continue;
            }
            if (!(chat instanceof TLRPC.TL_chat) || p.raw == null || (!p.raw.has("onlineCount") && p.wallpaper == null)) {
                continue;
            }
            final TLRPC.TL_chatFull full = new TLRPC.TL_chatFull();
            full.id = chat.id;
            full.about = "";
            full.notify_settings = new TLRPC.TL_peerNotifySettings();
            if (p.raw.optBoolean("reactionsAll", false)) {
                // infinite_reactions: every reaction allowed, custom emoji too (the menu's reaction bar and its panel)
                final TLRPC.TL_chatReactionsAll all = new TLRPC.TL_chatReactionsAll();
                all.allow_custom = true;
                full.available_reactions = all;
                full.flags |= 1 << 18;
            }
            final TLRPC.TL_chatParticipants parts = new TLRPC.TL_chatParticipants();
            parts.chat_id = chat.id;
            parts.version = 1;
            final TLRPC.TL_chatParticipantCreator creator = new TLRPC.TL_chatParticipantCreator();
            creator.user_id = SELF_ID;
            parts.participants.add(creator);
            for (String name : p.members) {
                final PromoDemoProfile.Peer m = profile.findPeer(name);
                if (m == null || !users.containsKey(m)) {
                    continue;
                }
                final TLRPC.TL_chatParticipant part = new TLRPC.TL_chatParticipant();
                part.user_id = users.get(m).id;
                part.inviter_id = SELF_ID;
                part.date = now() - 86400 * 7;
                parts.participants.add(part);
            }
            full.participants = parts;
            full.participants_count = parts.participants.size();
            if (p.wallpaper != null) {
                full.wallpaper = buildWallpaper(p.wallpaper, chat.id);
                if (full.wallpaper != null) {
                    org.telegram.messenger.ChatThemeController.getInstance(ACCOUNT).saveChatWallpaper(-chat.id, full.wallpaper);
                }
            }
            mc.putChatFull(full);
            MessagesStorage.getInstance(ACCOUNT).updateChatInfo(full, false);
            Log.i(TAG, "full chat of " + p.displayName() + ": " + parts.participants.size() + " participants, wallpaper " + (full.wallpaper != null));
        }
    }

    // ---------------------------------------------------------------- business profiles (full users, posts, tabs)

    private final Map<Long, TLRPC.TL_userFull> fullUsers = new HashMap<>();

    /**
     * wallpapers: profile "chatThemes" (the iOS format) → the chat themes the theme sheet lists (PromoDemoWallpapers
     * answers account.getChatThemes with them), each with a light and a night setting over the app's doodle pattern
     * ("themePattern"); a contact's "chatTheme" (an emoticon) is its chat's theme at launch.
     */
    private void seedChatThemes() {
        final org.json.JSONArray list = profile.raw != null ? profile.raw.optJSONArray("chatThemes") : null;
        if (list == null || list.length() == 0) {
            return;
        }
        final String pattern = profile.raw.optString("themePattern", null);
        PromoDemoWallpapers.themes.clear();
        PromoDemoSceneWallpaper.cacheThumbnails(profile);
        for (int i = 0; i < list.length(); i++) {
            final org.json.JSONObject t = list.optJSONObject(i);
            if (t == null) {
                continue;
            }
            final TLRPC.TL_theme theme = new TLRPC.TL_theme();
            theme.id = 0x7e31_0000_0000L + i;
            theme.access_hash = accessHash(theme.id);
            theme.slug = "promodemo-theme-" + i;
            theme.title = t.optString("title", t.optString("emoticon"));
            theme.emoticon = t.optString("emoticon");
            theme.for_chat = true;
            theme.settings.add(themeSettings(t, false, pattern, 2 * i));
            final org.json.JSONObject night = t.optJSONObject("night");
            theme.settings.add(themeSettings(night != null ? night : t, true, pattern, 2 * i + 1));
            theme.flags |= 8 | 64; // settings, emoticon
            PromoDemoWallpapers.themes.add(theme);
        }
        final android.content.SharedPreferences.Editor emoji = ApplicationLoader.applicationContext.getSharedPreferences("chatthemeconfig_emoji", android.content.Context.MODE_PRIVATE).edit();
        for (Map.Entry<PromoDemoProfile.Peer, TLRPC.User> e : users.entrySet()) {
            final String emoticon = e.getKey().raw != null ? e.getKey().raw.optString("chatTheme", null) : null;
            if (TextUtils.isEmpty(emoticon)) {
                continue;
            }
            final long did = e.getValue().id;
            emoji.putString("chatTheme_" + ACCOUNT + "_" + did, org.telegram.ui.ActionBar.theme.ThemeKey.ofEmoticon(emoticon).toSavedString());
            final TLRPC.TL_userFull full = fullUsers.get(did);
            if (full != null) {
                final TLRPC.TL_chatTheme ct = new TLRPC.TL_chatTheme();
                ct.emoticon = emoticon;
                full.theme = ct;
                full.flags |= 32768;
                MessagesStorage.getInstance(ACCOUNT).updateUserInfo(full, false);
            }
            Log.i(TAG, "chat theme of " + e.getKey().displayName() + ": " + emoticon);
        }
        emoji.apply();
        Log.i(TAG, "chat themes: " + PromoDemoWallpapers.themes.size());
    }

    private TLRPC.TL_themeSettings themeSettings(org.json.JSONObject t, boolean night, String pattern, int index) {
        final TLRPC.TL_themeSettings s = new TLRPC.TL_themeSettings();
        s.base_theme = night ? new TLRPC.TL_baseThemeNight() : new TLRPC.TL_baseThemeClassic();
        s.accent_color = hexColor(t.optString("accent", "3390ec"));
        final org.json.JSONArray mc = t.optJSONArray("messageColors");
        for (int i = 0; mc != null && i < mc.length(); i++) {
            s.message_colors.add(hexColor(mc.optString(i)));
        }
        if (!s.message_colors.isEmpty()) {
            s.flags |= 1;
        }
        try {
            final org.json.JSONObject w = new org.json.JSONObject();
            final org.json.JSONArray colors = new org.json.JSONArray();
            final org.json.JSONArray src = t.optJSONArray("colors");
            for (int i = 0; src != null && i < src.length(); i++) {
                colors.put("#" + src.optString(i).replace("#", ""));
            }
            w.put("colors", colors);
            w.put("intensity", t.optInt("intensity", night ? -50 : 50));
            w.put("rotation", t.optInt("rotation", 0));
            if (pattern != null) {
                w.put("patternPath", pattern);
            }
            if (t.has("reviewImage")) w.put("imagePath", t.optString("reviewImage"));
            s.wallpaper = buildWallpaper(w, 0x100 + index);
            if (s.wallpaper != null) {
                s.flags |= 2;
            }
        } catch (org.json.JSONException ignore) {
        }
        return s;
    }

    private static int hexColor(String hex) {
        try {
            return (int) Long.parseLong(hex.replace("#", ""), 16) & 0xffffff;
        } catch (NumberFormatException e) {
            return 0x3390ec;
        }
    }
    private final Map<Long, TL_stories.TL_stories_stories> pinnedStories = new HashMap<>();
    private final Map<Long, List<String>> sharedMediaTabs = new HashMap<>();

    /**
     * The full user of every contact with a bio, business hours, a business location or posts, handed to
     * MessagesController as users.getFullUser's answer would be (processUserInfo: fullUsers + userInfoDidLoad), so the
     * profile opens with its info rows at once; the request itself stays unanswered (PromoDemoBusinessHours.respond).
     */
    private void seedFullUsers() {
        final MessagesController mc = MessagesController.getInstance(ACCOUNT);
        for (Map.Entry<PromoDemoProfile.Peer, TLRPC.User> e : users.entrySet()) {
            final PromoDemoProfile.Peer p = e.getKey();
            final TLRPC.User user = e.getValue();
            if (!p.sharedMediaTabs.isEmpty()) {
                sharedMediaTabs.put(user.id, p.sharedMediaTabs);
            }
            final boolean requiresPremium = p.raw != null && p.raw.optBoolean("requiresPremium", false);
            final long chargesStars = p.raw != null ? p.raw.optLong("chargesStars", 0) : 0;
            // profile_badge (stage 2): a contact with only a "chatTheme" needs its full info too — the chat takes its theme
            // from userFull.theme (seedChatThemes), the saved emoticon alone left the chat on the default wallpaper
            final boolean hasChatTheme = p.raw != null && !TextUtils.isEmpty(p.raw.optString("chatTheme", null));
            if (TextUtils.isEmpty(p.bio) && p.businessHours == null && p.businessLocation == null && p.posts.isEmpty() && TextUtils.isEmpty(p.avatarVideoPath)
                    && p.businessIntro == null && p.wallpaper == null && !requiresPremium && chargesStars <= 0 && !hasChatTheme) {
                continue;
            }
            final TLRPC.TL_userFull full = new TLRPC.TL_userFull();
            full.id = user.id;
            full.user = user;
            full.settings = new TLRPC.TL_peerSettings();
            full.notify_settings = new TLRPC.TL_peerNotifySettings();
            if (!TextUtils.isEmpty(p.bio)) {
                full.about = p.bio;
                full.flags |= 2;
            }
            PromoDemoNoForwards.applyFull(profile, full, p.raw, (int) (System.currentTimeMillis() / 1000));
            if (!p.posts.isEmpty()) {
                full.stories_pinned_available = true;
                full.flags |= 1 << 26;
                pinnedStories.put(user.id, buildPinnedStories(p, user));
            }
            if (p.businessHours != null) {
                full.business_work_hours = PromoDemoBusinessHours.workHours(p.businessHours);
                full.flags2 |= 1;
            }
            if (p.businessLocation != null) {
                full.business_location = PromoDemoBusinessHours.location(p.businessLocation);
                full.flags2 |= 2;
            }
            if (p.businessIntro != null) {
                full.business_intro = buildBusinessIntro(p.businessIntro);
                full.flags2 |= 16; // business_intro (flags2.4)
            }
            if (p.wallpaper != null) {
                full.wallpaper = buildWallpaper(p.wallpaper, user.id);
                if (full.wallpaper != null) {
                    full.flags |= 1 << 24; // wallpaper
                }
            }
            if (!TextUtils.isEmpty(p.avatarVideoPath) && user.photo != null) {
                try {
                    full.profile_photo = buildProfilePhoto(p, user);
                    full.flags |= 4;
                    userPhotos.put(user.id, buildUserPhotos(p, user, full.profile_photo));
                } catch (IOException ex) {
                    Log.w(TAG, "avatarVideoPath " + p.avatarVideoPath, ex);
                }
            }
            if (requiresPremium || chargesStars > 0) {
                // message_privacy: only Premium users / a fee per message (the chat's lock card, the paid composer)
                PromoDemoMessagePrivacy.applyRequirement(user, full, requiresPremium, chargesStars);
            }
            fullUsers.put(user.id, full);
            mc.processUserInfo(user, full, false, false, 0, null, null, 0, false);
            Log.i(TAG, "full user of " + p.displayName() + ": bio " + !TextUtils.isEmpty(p.bio) + ", hours " + (full.business_work_hours != null ? full.business_work_hours.weekly_open.size() + " periods in " + full.business_work_hours.timezone_id : "none")
                    + ", location " + (full.business_location != null) + ", posts " + p.posts.size() + ", tabs " + p.sharedMediaTabs);
        }
    }

    /** Feed the actual Posts grid for the Profile tab, without adding the self user to contacts. */
    private void seedSelfExtras() {
        final boolean posts = profile.me != null && !profile.me.posts.isEmpty();
        final boolean wallpaper = profile.saved != null && profile.saved.wallpaper != null;
        if (self == null || (!posts && !wallpaper)) return;
        TLRPC.TL_userFull full = fullUsers.get(self.id);
        if (full == null) {
            full = new TLRPC.TL_userFull();
            full.id = self.id;
            full.user = self;
            full.settings = new TLRPC.TL_peerSettings();
            full.notify_settings = new TLRPC.TL_peerNotifySettings();
        }
        if (posts) {
            full.stories_pinned_available = true;
            full.flags |= 1 << 26;
            pinnedStories.put(self.id, buildPinnedStories(profile.me, self));
            Log.i(TAG, "Profile posts seeded: " + profile.me.posts.size());
        }
        if (wallpaper) {
            full.wallpaper = buildWallpaper(profile.saved.wallpaper, self.id);
            if (full.wallpaper != null) {
                full.flags |= 1 << 24;
                org.telegram.messenger.ChatThemeController.getInstance(ACCOUNT).saveChatWallpaper(self.id, full.wallpaper);
                Log.i(TAG, "Saved Messages wallpaper: " + full.wallpaper.getClass().getSimpleName());
            } else if (!posts) {
                return;
            }
        }
        fullUsers.put(self.id, full);
        MessagesController.getInstance(ACCOUNT).processUserInfo(self, full, false, false, 0, null, null, 0, false);
    }

    private final Map<Long, TLRPC.TL_photos_photos> userPhotos = new HashMap<>();
    private boolean anyArchived;

    /**
     * business_intro: the card an empty chat with a business shows (ChatGreetingsView: title, text, the sticker). The
     * sticker is staged as a message sticker is (PromoDemoMedia: TGS un-gzipped at its attach path, a path thumb).
     */
    private TL_account.TL_businessIntro buildBusinessIntro(org.json.JSONObject o) {
        final TL_account.TL_businessIntro intro = new TL_account.TL_businessIntro();
        intro.title = o.optString("title", "");
        intro.description = o.optString("text", o.optString("description", ""));
        final String path = o.optString("stickerPath", null);
        if (path != null) {
            try {
                final org.json.JSONObject media = new org.json.JSONObject();
                media.put("type", "sticker");
                media.put("path", path);
                media.put("emoji", o.optString("emoji", "🦆"));
                final TLRPC.MessageMedia built = PromoDemoMedia.build(profile, media, now());
                if (built != null && built.document != null) {
                    intro.sticker = built.document;
                    intro.flags |= 1;
                }
            } catch (org.json.JSONException e) {
                Log.w(TAG, "businessIntro sticker " + path, e);
            }
        }
        return intro;
    }

    /**
     * A chat's own wallpaper (userFull.wallpaper, read by ChatThemeController.getDialogWallpaper when the chat opens): the
     * app's doodle pattern (an SVG staged as an application/x-tgwallpattern document) over a 1–4 colour gradient.
     */
    private TLRPC.WallPaper buildWallpaper(org.json.JSONObject o, long userId) {
        final org.json.JSONArray colors = o.optJSONArray("colors");
        final TLRPC.TL_wallPaperSettings settings = new TLRPC.TL_wallPaperSettings();
        final int[] bits = {1, 16, 32, 64};
        for (int i = 0; colors != null && i < Math.min(4, colors.length()); i++) {
            final int c = android.graphics.Color.parseColor(colors.optString(i)) & 0xffffff;
            if (i == 0) settings.background_color = c;
            else if (i == 1) settings.second_background_color = c;
            else if (i == 2) settings.third_background_color = c;
            else settings.fourth_background_color = c;
            settings.flags |= bits[i];
        }
        settings.intensity = o.optInt("intensity", 50);
        settings.flags |= 8;
        settings.rotation = o.optInt("rotation", 0);
        final TLRPC.TL_wallPaper w = new TLRPC.TL_wallPaper();
        w.id = 0x7e30_0000_0000_0000L + userId;
        w.access_hash = accessHash(w.id);
        w.slug = "promodemo" + userId;
        w.settings = settings;
        w.flags |= 4; // settings
        final String image = o.optString("imagePath", null);
        if (image != null) {
            // saved_tags: a picture wallpaper (a JPEG, no pattern, no colours)
            try {
                final org.json.JSONObject media = new org.json.JSONObject();
                media.put("type", "file");
                media.put("path", image);
                media.put("mime", "image/jpeg");
                media.put("name", image.endsWith(".png") ? "wallpaper.png" : "wallpaper.jpg");
                if (image.endsWith(".png")) media.put("mime", "image/png");
                final TLRPC.MessageMedia built = PromoDemoMedia.build(profile, media, now());
                if (built != null && built.document != null) {
                    final TLRPC.TL_wallPaperSettings plain = new TLRPC.TL_wallPaperSettings();
                    w.settings = plain;
                    w.document = built.document;
                    w.pattern = false;
                    return w;
                }
            } catch (org.json.JSONException e) {
                Log.w(TAG, "wallpaper image " + image, e);
            }
        }
        final String pattern = o.optString("patternPath", null);
        if (pattern != null) {
            try {
                final org.json.JSONObject media = new org.json.JSONObject();
                media.put("type", "file");
                media.put("path", pattern);
                media.put("mime", "application/x-tgwallpattern");
                media.put("name", "pattern.svg");
                final TLRPC.MessageMedia built = PromoDemoMedia.build(profile, media, now());
                if (built != null && built.document != null) {
                    w.document = built.document;
                    w.pattern = true;
                }
            } catch (org.json.JSONException e) {
                Log.w(TAG, "wallpaper pattern " + pattern, e);
            }
        }
        if (w.document == null) {
            // TL_wallPaper always serializes a document: without the pattern, the gradient alone
            final TLRPC.TL_wallPaperNoFile g = new TLRPC.TL_wallPaperNoFile();
            g.id = w.id;
            g.settings = settings;
            g.flags |= 4;
            return g;
        }
        return w;
    }

    /** Files staged under a photo/video size's name: copied again into the per-type dir once it exists (see below). */
    private static final java.util.List<Object[]> lateStaged = new java.util.ArrayList<>();

    /**
     * Stages a file for a photo or video size: the cache copy now, and the per-type media dir's copy (Telegram Images /
     * Video …) as soon as {@link FileLoader#setMediaDirs} installs those dirs. The seeder runs before ImageLoader has made
     * them (getPathToAttach falls back to the cache then); a request after that looks in the type's dir, finds nothing
     * and starts a download that never ends offline (its 0-byte .temp, resumed on every later launch, is removed here).
     */
    static void stageSize(File src, TLObject attach) throws IOException {
        final FileLoader loader = FileLoader.getInstance(ACCOUNT);
        final File cached = loader.getPathToAttach(attach, true);
        removeTemp(cached);
        copy(src, cached);
        final File typed = loader.getPathToAttach(attach, false);
        if (!typed.equals(cached)) {
            removeTemp(typed);
            copy(src, typed);
        }
        synchronized (lateStaged) {
            lateStaged.add(new Object[]{src, attach});
        }
    }

    private static void removeTemp(File f) {
        final File dir = f.getParentFile();
        final String name = f.getName();
        final int dot = name.lastIndexOf('.');
        final String base = dot > 0 ? name.substring(0, dot) : name;
        final File[] list = dir != null ? dir.listFiles() : null;
        for (int i = 0; list != null && i < list.length; i++) {
            final String n = list[i].getName();
            if (n.startsWith(base) && !n.equals(name)) {
                //noinspection ResultOfMethodCallIgnored
                list[i].delete();
            }
        }
        // the download's temp file lives in the cache dir whatever the final dir is
        final File cacheDir = FileLoader.getDirectory(FileLoader.MEDIA_DIR_CACHE);
        if (cacheDir != null && !cacheDir.equals(dir)) {
            //noinspection ResultOfMethodCallIgnored
            new File(cacheDir, base + ".temp").delete();
        }
    }

    /** Called by FileLoader.setMediaDirs: every late-staged file copied to its final per-type path. */
    public static void stageInMediaDirs() {
        if (!PromoDemo.isEnabled()) {
            return;
        }
        final Object[][] items;
        synchronized (lateStaged) {
            items = lateStaged.toArray(new Object[0][]);
        }
        for (Object[] it : items) {
            try {
                final File dst = FileLoader.getInstance(ACCOUNT).getPathToAttach((TLObject) it[1], false);
                if (!dst.exists() || dst.length() != ((File) it[0]).length()) {
                    removeTemp(dst);
                    copy((File) it[0], dst);
                    Log.i(TAG, "staged in the media dir: " + dst);
                }
            } catch (Throwable e) {
                Log.w(TAG, "stageInMediaDirs " + it[0], e);
            }
        }
    }

    /** photos.getUserPhotos' answer for a user id: the current (video) photo, then "profilePhotos" (null = not seeded). */
    TLRPC.TL_photos_photos userPhotos(long userId) {
        return userPhotos.get(userId);
    }

    /**
     * animated_userpics: the contact's profile photo as the full user's profile_photo — the avatar JPEG (sizes "a" 160
     * and "c" 640, staged by placeAvatars under the user photo's id) plus a video size "u" whose file is the profile's
     * MP4, staged in the cache under the video size's location ({@code <volume>_<local>.mp4}, as FileLoader names it).
     * The same id as the user's photo: ImageLocation.getForUser(TYPE_VIDEO_BIG) and the chat list's row take it then.
     */
    private TLRPC.TL_photo buildProfilePhoto(PromoDemoProfile.Peer p, TLRPC.User user) throws IOException {
        final TLRPC.TL_photo photo = newPhoto(user.photo.photo_id);
        final File video = profile.resolve(p.avatarVideoPath);
        final TLRPC.TL_videoSize vs = new TLRPC.TL_videoSize();
        vs.type = "u";
        vs.w = vs.h = 800;
        vs.size = (int) video.length();
        vs.location = fileLocation(photo.id, 'v');
        photo.video_sizes.add(vs);
        photo.flags |= 2;
        final FileLoader loader = FileLoader.getInstance(ACCOUNT);
        stageSize(video, vs);
        // the current photo's own sizes (the profile gallery's first item loads them by the photo, not as the avatar)
        final File avatar = profile.resolve(p.avatarPath);
        for (TLRPC.PhotoSize size : photo.sizes) {
            stageSize(avatar, size);
        }
        Log.i(TAG, "video avatar of " + p.displayName() + ": " + video.getName() + " (" + vs.size + " bytes) at " + loader.getPathToAttach(vs, true));
        return photo;
    }

    private TLRPC.TL_photo newPhoto(long id) {
        final TLRPC.TL_photo photo = new TLRPC.TL_photo();
        photo.id = id;
        photo.access_hash = id * 7919L + 13L;
        photo.file_reference = new byte[0];
        photo.date = now() - 86400;
        photo.dc_id = DC_ID;
        final TLRPC.TL_photoSize small = new TLRPC.TL_photoSize();
        small.type = "a";
        small.w = small.h = 160;
        small.size = 1;
        small.location = fileLocation(id, 'a');
        final TLRPC.TL_photoSize big = new TLRPC.TL_photoSize();
        big.type = "c";
        big.w = big.h = 640;
        big.size = 1;
        big.location = fileLocation(id, 'c');
        photo.sizes.add(small);
        photo.sizes.add(big);
        return photo;
    }

    /** The photo list of the profile's gallery (its segment strip): the current photo, then each "profilePhotos" JPEG. */
    private TLRPC.TL_photos_photos buildUserPhotos(PromoDemoProfile.Peer p, TLRPC.User user, TLRPC.Photo current) throws IOException {
        final TLRPC.TL_photos_photos res = new TLRPC.TL_photos_photos();
        res.photos.add(current);
        final File cache = FileLoader.getDirectory(FileLoader.MEDIA_DIR_CACHE);
        for (String path : p.profilePhotos) {
            final TLRPC.TL_photo photo = newPhoto(nextPhotoId++);
            photo.date = current.date - 86400 * (res.photos.size());
            placeAvatar(cache, path, photo.id);
            for (TLRPC.PhotoSize size : photo.sizes) {
                stageSize(profile.resolve(path), size);
            }
            res.photos.add(photo);
        }
        res.users.add(user);
        return res;
    }

    /** The seeded full user of a user id (null = none). */
    TLRPC.TL_userFull fullUser(long userId) {
        return fullUsers.get(userId);
    }

    /** stories.getPinnedStories' answer for a user id: the contact's posts, newest first (null = none seeded). */
    TL_stories.TL_stories_stories pinnedStories(long userId) {
        return pinnedStories.get(userId);
    }

    /** messages.getSearchCounters: the contact's "sharedMediaTabs" names (null = not seeded, request swallowed). */
    List<String> sharedMediaTabs(long dialogId) {
        return sharedMediaTabs.get(dialogId);
    }

    private TL_stories.TL_stories_stories buildPinnedStories(PromoDemoProfile.Peer p, TLRPC.User user) {
        final TL_stories.TL_stories_stories res = new TL_stories.TL_stories_stories();
        final int n = p.posts.size();
        for (int i = 0; i < n; i++) {
            final PromoDemoProfile.Story s = p.posts.get(i);
            final TL_stories.TL_storyItem item = new TL_stories.TL_storyItem();
            item.id = n - i; // the first post in the profile is the newest (highest id): the grid lists newest first
            item.date = s.date;
            item.expire_date = s.date + 86400;
            item.pinned = true;
            item.isPublic = true;
            item.flags |= TLObject.FLAG_5 | TLObject.FLAG_7;
            item.caption = s.caption == null ? "" : s.caption;
            if (!TextUtils.isEmpty(item.caption)) {
                item.flags |= 1;
            }
            item.dialogId = user.id;
            if ("photo".equalsIgnoreCase(s.type)) {
                final TLRPC.TL_messageMediaPhoto media = new TLRPC.TL_messageMediaPhoto();
                media.photo = buildPostPhoto(s);
                media.flags |= 1;
                item.media = media;
            } else {
                final TLRPC.TL_messageMediaDocument media = new TLRPC.TL_messageMediaDocument();
                media.flags |= 1;
                media.video = true;
                media.document = buildStoryDocument(s, FileLoader.getDirectory(FileLoader.MEDIA_DIR_STORIES), FileLoader.getDirectory(FileLoader.MEDIA_DIR_VIDEO));
                item.media = media;
            }
            res.stories.add(item);
        }
        res.count = res.stories.size();
        res.users.add(user);
        return res;
    }

    /**
     * A photo post: a TL_photo with an "m" (320) and an "x" (800) size, the JPEG staged under the names ImageLoader
     * looks for (the cache dir for a cacheType-1 load, the image dir otherwise), so the Posts grid draws it from disk.
     */
    private TLRPC.TL_photo buildPostPhoto(PromoDemoProfile.Story s) {
        final TLRPC.TL_photo photo = new TLRPC.TL_photo();
        photo.id = nextPhotoId++;
        photo.access_hash = accessHash(photo.id);
        photo.file_reference = new byte[0];
        photo.date = s.date;
        photo.dc_id = DC_ID;
        final File src = profile.resolve(s.path);
        int w = s.width, h = s.height;
        if (src != null && src.exists()) {
            final android.graphics.BitmapFactory.Options bounds = new android.graphics.BitmapFactory.Options();
            bounds.inJustDecodeBounds = true;
            android.graphics.BitmapFactory.decodeFile(src.getAbsolutePath(), bounds);
            if (bounds.outWidth > 0 && bounds.outHeight > 0) {
                w = bounds.outWidth;
                h = bounds.outHeight;
            }
        } else {
            Log.w(TAG, "post photo missing: " + src);
        }
        for (char type : new char[]{'m', 'x'}) {
            final TLRPC.TL_photoSize size = new TLRPC.TL_photoSize();
            size.type = String.valueOf(type);
            final int box = type == 'm' ? 320 : 800;
            final float k = Math.min(1f, box / (float) Math.max(w, h));
            size.w = Math.max(1, Math.round(w * k));
            size.h = Math.max(1, Math.round(h * k));
            size.size = src != null && src.exists() ? (int) src.length() : 1;
            size.location = fileLocation(photo.id, type);
            photo.sizes.add(size);
            if (src != null && src.exists()) {
                try {
                    copy(src, FileLoader.getInstance(ACCOUNT).getPathToAttach(size, true));
                    copy(src, FileLoader.getInstance(ACCOUNT).getPathToAttach(size, false));
                } catch (IOException e) {
                    Log.e(TAG, "cannot place post photo " + src, e);
                }
            }
        }
        return photo;
    }

    private static long accessHash(long id) {
        return id * 7919L + 17L;
    }

    private void buildSelf() {
        PromoDemoProfile.Peer me = profile.me;
        self = newUser(SELF_ID, me);
        self.self = true;
        self.contact = false;
        self.status = new TLRPC.TL_userStatusOnline();
        self.status.expires = now() + 3600;
    }

    private TLRPC.User newUser(long id, PromoDemoProfile.Peer p) {
        TLRPC.TL_user u = new TLRPC.TL_user();
        u.id = id;
        u.access_hash = accessHash(id);
        u.first_name = p.firstName;
        u.last_name = TextUtils.isEmpty(p.lastName) ? null : p.lastName;
        u.username = TextUtils.isEmpty(p.username) ? null : p.username;
        u.phone = TextUtils.isEmpty(p.phone) ? null : p.phone;
        u.premium = p.premium;
        u.verified = p.verified;
        u.contact = p.contact;
        u.mutual_contact = p.contact;
        u.flags = 1 | 2; // access_hash, first_name
        PromoDemoSavedTags.peerColor(this, u, p.raw); // saved_tags: Alexander's colour + pattern in the quote
        PromoDemoPeerColors.userColors(this, u, p.raw); // peer_colors: nameColor / profileColor with their patterns
        if (p.raw != null && p.raw.optBoolean("bot", false)) {
            // business_bots: a bot ("businessBot": it can be connected to a business account)
            u.bot = true;
            u.bot_info_version = 1;
            u.bot_business = p.raw.optBoolean("businessBot", false);
        }
        if (u.last_name != null) u.flags |= 4;
        if (u.username != null) u.flags |= 8;
        if (u.phone != null) u.flags |= 16;
        if (p.isOnline) {
            TLRPC.TL_userStatusOnline st = new TLRPC.TL_userStatusOnline();
            st.expires = now() + 3600;
            u.status = st;
        } else if ("justNow".equals(p.lastSeen)) {
            TLRPC.TL_userStatusOffline st = new TLRPC.TL_userStatusOffline();
            st.expires = now() - 30;
            u.status = st;
        } else if (p.lastSeen != null && p.lastSeen.matches("\\d+[mhd]")) {
            // "8h": offline, last seen that long before the demo's now (the app prints "last seen today at …" / "yesterday at …")
            final int n = Integer.parseInt(p.lastSeen.substring(0, p.lastSeen.length() - 1));
            final char unit = p.lastSeen.charAt(p.lastSeen.length() - 1);
            TLRPC.TL_userStatusOffline st = new TLRPC.TL_userStatusOffline();
            st.expires = now() - n * (unit == 'm' ? 60 : unit == 'h' ? 3600 : 86400);
            u.status = st;
        } else if ("recentlyHidden".equals(p.lastSeen)) {
            // last_seen: "last seen recently" because the viewer hides its own (the profile's "when?" pill)
            final TLRPC.TL_userStatusRecently st = new TLRPC.TL_userStatusRecently();
            st.by_me = true;
            u.status = st;
        } else {
            u.status = new TLRPC.TL_userStatusRecently();
        }
        u.flags |= 64;
        if (!TextUtils.isEmpty(p.avatarPath)) {
            TLRPC.TL_userProfilePhoto photo = new TLRPC.TL_userProfilePhoto();
            photo.photo_id = nextPhotoId++;
            photo.dc_id = DC_ID;
            photo.photo_small = fileLocation(photo.photo_id, 'a');
            photo.photo_big = fileLocation(photo.photo_id, 'c');
            // animated_userpics: a video avatar (the full user's profile photo carries the video size)
            photo.has_video = !TextUtils.isEmpty(p.avatarVideoPath);
            u.photo = photo;
            u.flags |= 32;
        }
        return u;
    }

    private static TLRPC.TL_fileLocationToBeDeprecated fileLocation(long photoId, char type) {
        TLRPC.TL_fileLocationToBeDeprecated loc = new TLRPC.TL_fileLocationToBeDeprecated();
        loc.volume_id = -photoId;
        loc.local_id = type;
        return loc;
    }

    private void buildPeers() {
        long userId = USER_ID_BASE, chatId = CHAT_ID_BASE, channelId = CHANNEL_ID_BASE;
        for (PromoDemoProfile.Peer p : profile.peers) {
            switch (p.kind) {
                case "user":
                    users.put(p, newUser(userId++, p));
                    break;
                case "group": {
                    TLRPC.TL_chat c = new TLRPC.TL_chat();
                    c.id = chatId++;
                    c.title = p.title;
                    c.participants_count = Math.max(p.memberCount, p.members.size() + 1);
                    c.date = now() - 86400 * 30;
                    c.version = 1;
                    c.photo = chatPhoto(p);
                    // a member who may write (todo: without default rights the composer reads "The admins of this
                    // group have restricted you from writing here")
                    c.default_banned_rights = new TLRPC.TL_chatBannedRights();
                    c.flags |= 262144;
                    chats.put(p, c);
                    if (p.wallpaper != null) {
                        // no_ads: the channel's own wallpaper (a channel's full info carries it)
                        final TLRPC.WallPaper wp = buildWallpaper(p.wallpaper, -c.id);
                        if (wp != null) {
                            org.telegram.messenger.ChatThemeController.getInstance(ACCOUNT).saveChatWallpaper(-c.id, wp);
                        }
                    }
                    break;
                }
                case "channel": {
                    TLRPC.TL_channel c = new TLRPC.TL_channel();
                    c.id = channelId++;
                    c.access_hash = accessHash(c.id);
                    c.title = p.title;
                    c.username = TextUtils.isEmpty(p.username) ? null : p.username;
                    c.broadcast = true;
                    c.verified = p.verified;
                    c.participants_count = p.memberCount;
                    c.date = now() - 86400 * 30;
                    c.version = 1;
                    c.photo = chatPhoto(p);
                    c.flags = 8192 | 131072; // access_hash, participants_count
                    if (c.username != null) c.flags |= 64;
                    if (p.raw != null && p.raw.optBoolean("admin", false)) {
                        // rich_formatting: the account owns the channel (the composer instead of the Mute bar)
                        c.creator = true;
                        c.flags |= 1;
                        final TLRPC.TL_chatAdminRights rights = new TLRPC.TL_chatAdminRights();
                        rights.change_info = rights.post_messages = rights.edit_messages = rights.delete_messages = true;
                        rights.invite_users = rights.pin_messages = rights.manage_call = rights.other = true;
                        c.admin_rights = rights;
                        c.flags |= 16384;
                    }
                    chats.put(p, c);
                    break;
                }
            }
        }
    }

    private TLRPC.ChatPhoto chatPhoto(PromoDemoProfile.Peer p) {
        if (TextUtils.isEmpty(p.avatarPath)) {
            return new TLRPC.TL_chatPhotoEmpty();
        }
        TLRPC.TL_chatPhoto photo = new TLRPC.TL_chatPhoto();
        photo.photo_id = nextPhotoId++;
        photo.dc_id = DC_ID;
        photo.photo_small = fileLocation(photo.photo_id, 'a');
        photo.photo_big = fileLocation(photo.photo_id, 'c');
        return photo;
    }

    /** Copies avatar JPEGs into the image cache under the names ImageLoader expects, so no download runs. */
    private void placeAvatars() throws IOException {
        ImageLoader.getInstance();
        File cache = FileLoader.getDirectory(FileLoader.MEDIA_DIR_CACHE);
        placeAvatar(cache, profile.me.avatarPath, self.photo == null ? 0 : self.photo.photo_id);
        for (Map.Entry<PromoDemoProfile.Peer, TLRPC.User> e : users.entrySet()) {
            if (e.getValue().photo != null) {
                placeAvatar(cache, e.getKey().avatarPath, e.getValue().photo.photo_id);
            }
        }
        for (Map.Entry<PromoDemoProfile.Peer, TLRPC.Chat> e : chats.entrySet()) {
            if (e.getValue().photo instanceof TLRPC.TL_chatPhoto) {
                placeAvatar(cache, e.getKey().avatarPath, e.getValue().photo.photo_id);
            }
        }
    }

    private void placeAvatar(File cache, String relPath, long photoId) throws IOException {
        if (photoId == 0 || relPath == null) {
            return;
        }
        File src = profile.resolve(relPath);
        if (!src.exists()) {
            Log.w(TAG, "avatar missing: " + src);
            return;
        }
        copy(src, new File(cache, (-photoId) + "_97.jpg"));
        copy(src, new File(cache, (-photoId) + "_99.jpg"));
    }

    private static void copy(File src, File dst) throws IOException {
        dst.getParentFile().mkdirs();
        try (InputStream in = new FileInputStream(src); OutputStream out = new FileOutputStream(dst)) {
            byte[] buf = new byte[1 << 16];
            int r;
            while ((r = in.read(buf)) > 0) {
                out.write(buf, 0, r);
            }
        }
    }

    private void seedUserConfig() {
        UserConfig uc = UserConfig.getInstance(ACCOUNT);
        uc.setCurrentUser(self);
        uc.setDialogsLoadOffset(0, Integer.MAX_VALUE, 0, 0, 0, 0, 0);
        uc.setDialogsLoadOffset(1, Integer.MAX_VALUE, 0, 0, 0, 0, 0);
        uc.migrateOffsetId = -1;
        uc.unreadDialogsLoaded = true;
        uc.filtersLoaded = true;
        uc.syncContacts = false;
        uc.suggestContacts = false;
        uc.setPinnedDialogsLoaded(0, true);
        uc.setPinnedDialogsLoaded(1, true);
        uc.saveConfig(true);
        MessagesController.getInstance(ACCOUNT).putUser(self, false);
    }

    private void applyLanguage() {
        try {
            LocaleController lc = LocaleController.getInstance();
            if (!TextUtils.isEmpty(profile.languageFile)) {
                File f = profile.resolve(profile.languageFile);
                if (f.exists()) {
                    lc.applyLanguageFile(f, ACCOUNT);
                    return;
                }
                Log.w(TAG, "languageFile missing: " + f);
            }
            if (!TextUtils.isEmpty(profile.appLanguage)) {
                LocaleController.LocaleInfo info = lc.getLanguageFromDict(profile.appLanguage);
                if (info != null) {
                    lc.applyLanguage(info, true, true, ACCOUNT);
                } else {
                    Log.w(TAG, "appLanguage '" + profile.appLanguage + "' is not a built-in language; supply languageFile");
                }
            }
        } catch (Throwable e) {
            Log.e(TAG, "language", e);
        }
    }

    private void applyTheme() {
        try {
            Theme.ThemeInfo theme = Theme.getTheme(profile.themeBase);
            if (theme == null) {
                Log.w(TAG, "unknown theme '" + profile.themeBase + "'");
                return;
            }
            if (profile.themeAccent != 0) {
                // one of the theme's own accent presets when the colour is one (todo: Blue's purple 7F63C3 with its
                // bubble colours), else the default accent recoloured
                Theme.ThemeAccent preset = null;
                for (int i = 0; theme.themeAccents != null && i < theme.themeAccents.size(); i++) {
                    if (theme.themeAccents.get(i).accentColor == profile.themeAccent) {
                        preset = theme.themeAccents.get(i);
                        break;
                    }
                }
                if (preset != null) {
                    theme.setCurrentAccentId(preset.id);
                    Theme.saveThemeAccents(theme, true, false, false, false);
                    Log.i(TAG, "theme accent preset " + preset.id);
                } else {
                    Theme.ThemeAccent accent = theme.getAccent(true);
                    if (accent != null) {
                        accent.accentColor = profile.themeAccent;
                        Theme.saveThemeAccents(theme, true, false, false, false);
                    }
                }
            }
            Theme.selectedAutoNightType = Theme.AUTO_NIGHT_TYPE_NONE;
            Theme.applyTheme(theme, false);
            Theme.refreshThemeColors();
        } catch (Throwable e) {
            Log.e(TAG, "theme", e);
        }
    }

    // ---------------------------------------------------------------- dialogs

    private void seedDialogs() throws IOException {
        TLRPC.TL_messages_dialogs res = new TLRPC.TL_messages_dialogs();
        res.users.add(self);
        res.users.addAll(users.values());
        res.chats.addAll(chats.values());

        List<PromoDemoProfile.Peer> ordered = new ArrayList<>();
        for (String name : profile.dialogOrder) {
            PromoDemoProfile.Peer p = "Saved Messages".equals(name) ? profile.saved : profile.findPeer(name);
            if (p != null && !ordered.contains(p)) {
                ordered.add(p);
            }
        }
        if (profile.saved != null && !ordered.contains(profile.saved)) {
            ordered.add(profile.saved);
        }
        for (PromoDemoProfile.Peer p : profile.peers) {
            if (!ordered.contains(p)) {
                ordered.add(p);
            }
        }

        PromoDemoSavedTags.prepare(this, profile); // saved_tags: the tag emoji documents (ids descending along the chip order)
        PromoDemoNoAds.prepare(profile); // no_ads: the channel's sponsored message
        int pinnedNum = 1000;
        for (int index = 0; index < ordered.size(); index++) {
            PromoDemoProfile.Peer p = ordered.get(index);
            if (p.messages.isEmpty()) {
                continue; // contacts without a chat only live in the contact list / stories
            }
            TLRPC.Peer peer;
            boolean channel = false;
            if (p == profile.saved) {
                peer = peerUser(SELF_ID);
            } else if (users.containsKey(p)) {
                peer = peerUser(users.get(p).id);
            } else if (chats.get(p) instanceof TLRPC.TL_channel) {
                TLRPC.TL_peerChannel pc = new TLRPC.TL_peerChannel();
                pc.channel_id = chats.get(p).id;
                peer = pc;
                channel = true;
            } else if (chats.containsKey(p)) {
                TLRPC.TL_peerChat pc = new TLRPC.TL_peerChat();
                pc.chat_id = chats.get(p).id;
                peer = pc;
            } else {
                continue;
            }

            if (p.raw != null && p.raw.has("translateFrom")) {
                // translations: the chat is translatable from this language at start (PromoDemoTranslations)
                PromoDemoTranslations.registerDialog(org.telegram.messenger.DialogObject.getPeerDialogId(peer), p.raw.optString("translateFrom"));
            }
            int topId = 0, topDate = 0, unreadFirstId = Integer.MAX_VALUE;
            int channelMsgId = 1;
            final int[] seededIds = new int[p.messages.size()];
            for (int i = 0; i < p.messages.size(); i++) {
                PromoDemoProfile.Message m = p.messages.get(i);
                TLRPC.TL_message msg = new TLRPC.TL_message();
                msg.id = channel ? channelMsgId++ : nextMessageId++;
                seededIds[i] = msg.id;
                if (m.replyTo >= 0 && m.replyTo < i) {
                    // more_upload: a reply to an earlier message of the same chat (the quote above the text)
                    final TLRPC.TL_messageReplyHeader reply = new TLRPC.TL_messageReplyHeader();
                    reply.reply_to_msg_id = seededIds[m.replyTo];
                    reply.flags |= 16;
                    msg.reply_to = reply;
                    msg.flags |= 8;
                }
                msg.peer_id = peer;
                // same displayed minute: earlier rows in dialogOrder get the later timestamp
                msg.date = m.date - index - (p.messages.size() - 1 - i) * 2;
                msg.message = m.text == null ? "" : m.text;
                // business_bots: [🪸](tg://emoji?name=coral) links in a seeded text become custom emoji
                final java.util.ArrayList<TLRPC.MessageEntity> emojiEntities = new java.util.ArrayList<>();
                if (profile.raw != null && profile.raw.optBoolean("markdownText", false)) {
                    // translations: **bold**, _italic_, [text](url) and custom emoji links in a plain text
                    msg.message = markdownLite(msg.message, emojiEntities);
                } else if (msg.message.contains("](tg://emoji?name=")) {
                    msg.message = customEmojiText(msg.message, emojiEntities);
                }
                msg.media = new TLRPC.TL_messageMediaEmpty();
                if (m.media != null) {
                    // demo: voice (+ transcription), sticker or file, staged locally (PromoDemoMedia)
                    final TLRPC.MessageMedia media = PromoDemoMedia.build(profile, m.media, msg.date);
                    if (media != null) {
                        msg.media = media;
                        msg.attachPath = PromoDemoMedia.localPath(media);
                        PromoDemoMedia.applyTranscription(msg, m.media);
                    }
                }
                if (msg.media instanceof TLRPC.TL_messageMediaEmpty && m.media != null) {
                    final TLRPC.MessageMedia poll = PromoDemoNoAds.poll(m.media, 0x50110000L + msg.id); // no_ads
                    if (poll != null) {
                        msg.media = poll;
                    }
                }
                if (m.markdownPath != null) {
                    msg.rich_message = article(new File(profile.dir, m.markdownPath));
                    msg.message = "";
                }
                msg.flags = 512;
                if (msg.reply_to != null) {
                    msg.flags |= 8; // more_upload: the reply header (set above, before the flags were reset)
                }
                if (!emojiEntities.isEmpty()) {
                    msg.entities = emojiEntities;
                    msg.flags |= 128;
                }
                if (channel) {
                    msg.post = true;
                    if (m.views > 0) {
                        msg.views = m.views;
                        msg.flags |= 1024;
                    }
                } else if (p == profile.saved || !m.incoming) {
                    msg.out = true;
                    msg.from_id = peerUser(SELF_ID);
                    msg.flags |= 256;
                } else {
                    long fromId = users.containsKey(p) ? users.get(p).id : senderId(m.from);
                    msg.from_id = peerUser(fromId);
                    msg.flags |= 256;
                }
                msg.unread = !m.read && !msg.out;
                if (m.raw != null) {
                    if (m.raw.has("readTime")) {
                        // last_seen: when the peer read this outgoing message (the menu's "read today at …" row)
                        PromoDemoLastSeen.registerReadTime(msg.id, msg.date, m.time, m.raw.optString("readTime"));
                    }
                    // translations: the message's canned translations and its reaction counts
                    final org.json.JSONObject tr = m.raw.optJSONObject("translations");
                    if (tr != null) {
                        PromoDemoTranslations.register(org.telegram.messenger.DialogObject.getPeerDialogId(peer), msg.id, tr);
                    }
                    if (m.raw.has("groupedId")) {
                        // saved_tags: one photo of an album
                        msg.grouped_id = m.raw.optLong("groupedId");
                        msg.flags |= 131072;
                    }
                    if (p == profile.saved) {
                        // saved_tags: the message's tags, its original sender, a quote from another chat
                        PromoDemoSavedTags.apply(msg, m.raw.optJSONArray("tags"));
                        final PromoDemoProfile.Peer fwd = m.raw.has("forwardedFrom") ? profile.findPeer(m.raw.optString("forwardedFrom")) : null;
                        if (fwd != null && users.containsKey(fwd)) {
                            PromoDemoSavedTags.forwardedFrom(msg, users.get(fwd).id);
                        }
                        final org.json.JSONObject quote = m.raw.optJSONObject("replyQuote");
                        final PromoDemoProfile.Peer author = quote != null ? profile.findPeer(quote.optString("author")) : null;
                        if (author != null && users.containsKey(author)) {
                            PromoDemoSavedTags.replyQuote(msg, users.get(author).id, quote.optString("text"));
                        }
                    }
                    final org.json.JSONArray reactions = m.raw.optJSONArray("reactions");
                    if (reactions != null && reactions.length() > 0) {
                        final TLRPC.TL_messageReactions mr = new TLRPC.TL_messageReactions();
                        mr.can_see_list = false;
                        for (int r = 0; r < reactions.length(); r++) {
                            final org.json.JSONObject ro = reactions.optJSONObject(r);
                            if (ro == null) {
                                continue;
                            }
                            final TLRPC.TL_reactionCount rc = new TLRPC.TL_reactionCount();
                            rc.reaction = PromoDemoReactions.reaction(this, ro); // customEmoji name or emoji
                            rc.count = ro.optInt("count", 1);
                            mr.results.add(rc);
                        }
                        msg.reactions = mr;
                        msg.flags |= 1048576;
                    }
                }
                res.messages.add(PromoDemoNoForwards.callRow(msg, m.media));
                if (msg.id > topId) {
                    topId = msg.id;
                    topDate = msg.date;
                }
            }
            if (p.unread > 0) {
                unreadFirstId = Math.max(1, topId - p.unread + 1);
            }

            TLRPC.TL_dialog d = new TLRPC.TL_dialog();
            d.peer = peer;
            d.top_message = topId;
            d.read_outbox_max_id = topId;
            d.read_inbox_max_id = p.unread > 0 ? unreadFirstId - 1 : topId;
            d.unread_count = p.unread;
            d.last_message_date = topDate;
            d.folder_id = p.archived ? 1 : 0; // "archived": the Archived Chats folder (its row is made below)
            if (p.archived) {
                anyArchived = true;
            }
            d.flags |= 16;
            if (channel) {
                d.pts = 1;
                d.flags |= 1;
            }
            d.pinned = p.pinned;
            if (p.pinned) {
                d.pinnedNum = pinnedNum--;
            }
            TLRPC.TL_peerNotifySettings ns = new TLRPC.TL_peerNotifySettings();
            ns.flags |= 4;
            ns.mute_until = p.muted ? Integer.MAX_VALUE : 0;
            d.notify_settings = ns;
            res.dialogs.add(d);
        }
        res.count = res.dialogs.size();

        MessagesController mc = MessagesController.getInstance(ACCOUNT);
        mc.putUsers(res.users, false);
        mc.putChats(res.chats, false);
        mc.processLoadedDialogs(res, null, null, 0, 0, 100, 0, false, false, true);
        if (anyArchived) {
            // the Archived Chats row (the app makes it when the first chat is archived): after the dialogs are in
            Utilities.stageQueue.postRunnable(() -> org.telegram.messenger.AndroidUtilities.runOnUIThread(() -> {
                mc.ensureFolderDialogExists(1, null);
                mc.sortDialogs(null);
                NotificationCenter.getInstance(ACCOUNT).postNotificationName(NotificationCenter.dialogsNeedReload);
                Log.i(TAG, "archive: the folder row made, " + mc.getDialogs(1).size() + " archived chats");
            }));
        }
        // putDialogs stores only each dialog's top message and marks the history before it as a hole (what
        // messages.getDialogs gives). processLoadedDialogs works through Utilities.stageQueue, so the rest is posted
        // there too, behind it: every dialog's messages stored as the server's first history page would be, then the
        // holes below the top messages removed (the chat's first load reads "mid >= hole end"), so a chat opens with
        // its whole seeded history and never asks the absent server for more.
        final MessagesStorage storage = MessagesStorage.getInstance(ACCOUNT);
        Utilities.stageQueue.postRunnable(() -> {
            final ArrayList<Long> dids = new ArrayList<>();
            for (TLRPC.Dialog d : res.dialogs) {
                final long did = MessageObject.getPeerId(d.peer);
                dids.add(did);
                final TLRPC.TL_messages_messages page = new TLRPC.TL_messages_messages();
                for (TLRPC.Message m : res.messages) {
                    if (MessageObject.getPeerId(m.peer_id) == did) {
                        page.messages.add(m);
                    }
                }
                if (page.messages.isEmpty()) {
                    continue;
                }
                page.messages.sort((a, b) -> Integer.compare(b.id, a.id)); // newest first, as a server page
                page.users.addAll(res.users);
                page.chats.addAll(res.chats);
                storage.putMessages(page, did, 2 /* LOAD_FROM_UNREAD */, 0, false, 0, 0);
            }
            storage.getStorageQueue().postRunnable(() -> {
                try {
                    for (long did : dids) {
                        storage.getDatabase().executeFast("DELETE FROM messages_holes WHERE uid = " + did).stepThis().dispose();
                        storage.getDatabase().executeFast("DELETE FROM media_holes_v2 WHERE uid = " + did).stepThis().dispose();
                    }
                    Log.i(TAG, "history holes removed for " + dids.size() + " dialogs");
                } catch (Throwable e) {
                    Log.e(TAG, "holes", e);
                }
            });
        });
        Utilities.stageQueue.postRunnable(() -> org.telegram.messenger.AndroidUtilities.runOnUIThread(() -> {
            mc.putDialogsEndReachedAfterRegistration();
            NotificationCenter.getInstance(ACCOUNT).postNotificationName(NotificationCenter.dialogsNeedReload);
        }));
        seeded = true;
        if (PromoDemoFolderTags.hasFolders()) {
            requestFoldersAfterLocalFilters(mc, 0);
        }
    }

    /**
     * The profile's folders through the production path, in the production order: messages.getDialogFilters (answered
     * by PromoDemoFolderTags.respond) -> MessagesStorage.checkLoadedRemoteFilters, which reads the folders' peers back
     * from the database (the request goes through the stage queue, behind the dialogs stored above) - but only once the
     * database's own MessagesStorage.loadDialogFilters has run (MessagesController.dialogFiltersLoaded, set by the UI
     * part of processLoadedDialogFilters(remote = 0); production asks the server from exactly there). That local load is
     * posted to the storage queue at the end of openDatabase, i.e. behind everything the seeder queued there while the
     * database was still being created. Asked right after seeding (until 2026-11-04), the remote answer was saved first
     * and the deferred local load then re-read the saved rows and appended them to the in-memory list: every filter
     * twice in MessagesController.dialogFilters, and DialogCellTags.update (tags.add(i, ...) over the duplicates) threw
     * an IndexOutOfBoundsException at the chat list's first bind, which DialogsActivity's layout manager rethrows as
     * "Inconsistency detected" in DEBUG_PRIVATE_VERSION builds (a race with the database creation: the folder_tags
     * clip recorded fine on 2026-11-03 and crashed on every launch the next day).
     */
    private static void requestFoldersAfterLocalFilters(MessagesController mc, int attempt) {
        org.telegram.messenger.AndroidUtilities.runOnUIThread(() -> {
            if (!mc.dialogFiltersLoaded) {
                if (attempt < 600) {
                    requestFoldersAfterLocalFilters(mc, attempt + 1);
                } else {
                    Log.e(TAG, "folders: the local dialog filters never loaded, the folders are not requested");
                }
                return;
            }
            Utilities.stageQueue.postRunnable(() -> {
                Log.i(TAG, "folders: asking for the dialog filters (local filters loaded, " + attempt + " checks)");
                mc.loadRemoteFilters(true);
            });
        }, attempt == 0 ? 0 : 50);
    }

    // ---------------------------------------------------------------- articles

    /**
     * A rich message ("article") from a markdown file, made by the app's own markdown converter (MarkdownParser, as for
     * a markdown file opened in a chat). [🐶](tg://emoji?name=dog) links become the profile's customEmoji ("dog": a
     * webp in the profile folder), which the converter leaves as links.
     */
    private TL_iv.RichMessage article(File file) throws IOException {
        final byte[] bytes = new byte[(int) file.length()];
        try (InputStream in = new FileInputStream(file)) {
            int off = 0, r;
            while (off < bytes.length && (r = in.read(bytes, off, bytes.length - off)) > 0) {
                off += r;
            }
        }
        final TL_iv.RichMessage rich = new TL_iv.RichMessage();
        MarkdownParser.parse(new String(bytes, StandardCharsets.UTF_8), rich.blocks);
        final IdentityHashMap<Object, Boolean> seen = new IdentityHashMap<>();
        for (int i = 0; i < rich.blocks.size(); i++) {
            replaceEmojiLinks(rich.blocks.get(i), seen);
        }
        return rich;
    }

    private Object replaceEmojiLinks(Object o, IdentityHashMap<Object, Boolean> seen) {
        if (o == null || seen.put(o, Boolean.TRUE) != null) {
            return o;
        }
        if (o instanceof TL_iv.textUrl && ((TL_iv.textUrl) o).url != null && ((TL_iv.textUrl) o).url.startsWith("tg://emoji?")) {
            final TL_iv.textUrl link = (TL_iv.textUrl) o;
            final String alt = MarkdownParser.richTextToString(link.text);
            final TLRPC.Document doc = customEmoji(android.net.Uri.parse(link.url).getQueryParameter("name"), alt);
            if (doc != null) {
                final TL_iv.textCustomEmoji emoji = new TL_iv.textCustomEmoji();
                emoji.document_id = doc.id;
                emoji.alt = alt;
                return emoji;
            }
            return o;
        }
        if (o instanceof List) {
            @SuppressWarnings("unchecked") final List<Object> list = (List<Object>) o;
            for (int i = 0; i < list.size(); i++) {
                list.set(i, replaceEmojiLinks(list.get(i), seen));
            }
            return o;
        }
        if (o instanceof TLObject) {
            for (Field f : o.getClass().getFields()) {
                if (Modifier.isStatic(f.getModifiers()) || !(TLObject.class.isAssignableFrom(f.getType()) || List.class.isAssignableFrom(f.getType()))) {
                    continue;
                }
                try {
                    final Object value = f.get(o);
                    final Object replaced = replaceEmojiLinks(value, seen);
                    if (replaced != value && f.getType().isInstance(replaced)) {
                        f.set(o, replaced);
                    }
                } catch (IllegalAccessException ignore) {
                }
            }
        }
        return o;
    }

    private final Map<String, TLRPC.Document> customEmoji = new HashMap<>();

    /**
     * Plain message text with [🧨](tg://emoji?name=firecracker) links: each link's text kept, a TL_messageEntityCustomEmoji
     * for the profile's customEmoji[name] added to {@code out} (UTF-16 offsets); a link without a file stays its plain text.
     */
    /**
     * translations: markdown-lite in a plain text — {@code **bold**}, {@code _italic_} (at word edges),
     * {@code [text](url)} and {@code [alt](tg://emoji?name=…)} (a custom emoji) → the text and its entities (UTF-16).
     */
    String markdownLite(String src, java.util.ArrayList<TLRPC.MessageEntity> out) {
        final java.util.regex.Matcher m = java.util.regex.Pattern.compile("\\[([^\\]]+)]\\(([^)]+)\\)|\\*\\*(.+?)\\*\\*|(?<![\\p{L}\\p{N}])_(.+?)_(?![\\p{L}\\p{N}])", java.util.regex.Pattern.DOTALL).matcher(src);
        final StringBuilder sb = new StringBuilder();
        int last = 0;
        while (m.find()) {
            sb.append(src, last, m.start());
            if (m.group(1) != null) {
                final String alt = m.group(1), target = m.group(2);
                if (target.startsWith("tg://emoji?name=")) {
                    final TLRPC.Document doc = customEmoji(target.substring("tg://emoji?name=".length()), alt);
                    if (doc != null) {
                        final TLRPC.TL_messageEntityCustomEmoji e = new TLRPC.TL_messageEntityCustomEmoji();
                        e.offset = sb.length();
                        e.length = alt.length();
                        e.document_id = doc.id;
                        e.document = doc;
                        out.add(e);
                    }
                } else {
                    final TLRPC.TL_messageEntityTextUrl e = new TLRPC.TL_messageEntityTextUrl();
                    e.offset = sb.length();
                    e.length = alt.length();
                    e.url = target;
                    out.add(e);
                }
                sb.append(alt);
            } else {
                final String inner = m.group(3) != null ? m.group(3) : m.group(4);
                final TLRPC.MessageEntity e = m.group(3) != null ? new TLRPC.TL_messageEntityBold() : new TLRPC.TL_messageEntityItalic();
                e.offset = sb.length();
                // a custom emoji link inside the span keeps working
                final java.util.ArrayList<TLRPC.MessageEntity> nested = new java.util.ArrayList<>();
                final String innerText = inner.contains("](") ? markdownLite(inner, nested) : inner;
                for (TLRPC.MessageEntity n : nested) {
                    n.offset += sb.length();
                }
                e.length = innerText.length();
                out.add(e);
                out.addAll(nested);
                sb.append(innerText);
            }
            last = m.end();
        }
        sb.append(src.substring(last));
        return sb.toString();
    }

    String customEmojiText(String src, java.util.ArrayList<TLRPC.MessageEntity> out) {
        final java.util.regex.Matcher m = java.util.regex.Pattern.compile("\\[([^\\]]+)]\\(tg://emoji\\?name=([^)]+)\\)").matcher(src);
        final StringBuilder sb = new StringBuilder();
        int last = 0;
        while (m.find()) {
            sb.append(src, last, m.start());
            final String alt = m.group(1);
            final TLRPC.Document doc = customEmoji(m.group(2), alt);
            if (doc != null) {
                final TLRPC.TL_messageEntityCustomEmoji e = new TLRPC.TL_messageEntityCustomEmoji();
                e.offset = sb.length();
                e.length = alt.length();
                e.document_id = doc.id;
                e.document = doc;
                out.add(e);
            }
            sb.append(alt);
            last = m.end();
        }
        sb.append(src.substring(last));
        return sb.toString();
    }

    /** The profile's customEmoji[name] as a static custom emoji document, its file where the loader looks for it. */
    TLRPC.Document customEmoji(String name, String alt) {
        if (name == null) {
            return null;
        }
        if (name.startsWith("pack:") && !customEmoji.containsKey(name)) {
            PromoDemoEmoji.installedPacks(); // animated_emoji: "pack:<shortName>/<n>" = item n of an emoji pack
        }
        TLRPC.Document doc = customEmoji.get(name);
        if (doc != null) {
            return doc;
        }
        final org.json.JSONObject map = profile.raw != null ? profile.raw.optJSONObject("customEmoji") : null;
        final File src = map != null && map.has(name) ? new File(profile.dir, map.optString(name)) : null;
        if (src == null || !src.exists()) {
            Log.w(TAG, "custom emoji '" + name + "' has no file");
            return null;
        }
        final TLRPC.TL_document d = new TLRPC.TL_document();
        d.id = 0x7e00_0000_0000_0000L + customEmoji.size() + 1;
        d.access_hash = accessHash(d.id);
        d.dc_id = 2;
        d.date = now();
        d.mime_type = "image/webp";
        d.size = src.length();
        d.file_reference = new byte[0];
        if (src.getName().toLowerCase().endsWith(".tgs")) {
            return animatedCustomEmoji(name, alt, src, d);
        }
        final TLRPC.TL_documentAttributeCustomEmoji emoji = new TLRPC.TL_documentAttributeCustomEmoji();
        emoji.alt = alt;
        emoji.free = true;
        emoji.stickerset = new TLRPC.TL_inputStickerSetEmpty();
        d.attributes.add(emoji);
        final TLRPC.TL_documentAttributeImageSize size = new TLRPC.TL_documentAttributeImageSize();
        size.w = size.h = 512;
        d.attributes.add(size);
        // a static custom emoji is drawn from its thumbnail (AnimatedEmojiDrawable): the webp itself
        final TLRPC.TL_photoSize thumb = new TLRPC.TL_photoSize();
        thumb.type = "m";
        thumb.w = thumb.h = 512;
        thumb.size = (int) src.length();
        thumb.location = fileLocation(d.id, 'e');
        d.thumbs.add(thumb);
        try {
            copy(src, FileLoader.getInstance(ACCOUNT).getPathToAttach(d, true));
            copy(src, FileLoader.getInstance(ACCOUNT).getPathToAttach(d, false));
            copy(src, FileLoader.getInstance(ACCOUNT).getPathToAttach(thumb, true));
        } catch (IOException e) {
            Log.e(TAG, "custom emoji " + name, e);
            return null;
        }
        final ArrayList<TLRPC.Document> docs = new ArrayList<>();
        docs.add(d);
        AnimatedEmojiDrawable.getDocumentFetcher(ACCOUNT).putDocuments(docs);
        customEmoji.put(name, d);
        return d;
    }

    /**
     * animated_emoji: item {@code n} (1-based) of emoji pack {@code shortName} — an animated custom emoji document of
     * {@code set}, registered as customEmoji "pack:&lt;shortName&gt;/&lt;n&gt;" so messages can use it.
     */
    TLRPC.Document packEmoji(String shortName, int n, File src, String alt, TLRPC.InputStickerSet set) {
        final String name = "pack:" + shortName + "/" + n;
        final TLRPC.Document cached = customEmoji.get(name);
        if (cached != null) {
            return cached;
        }
        final TLRPC.TL_document d = new TLRPC.TL_document();
        d.id = 0x7e10_0000_0000_0000L + ((long) (shortName.hashCode() & 0xffff) << 16) + n;
        d.access_hash = accessHash(d.id);
        d.dc_id = 2;
        d.date = now();
        d.file_reference = new byte[0];
        final TLRPC.Document res = animatedCustomEmoji(name, alt, src, d);
        if (res != null) {
            for (TLRPC.DocumentAttribute a : res.attributes) {
                if (a instanceof TLRPC.TL_documentAttributeCustomEmoji) {
                    ((TLRPC.TL_documentAttributeCustomEmoji) a).stickerset = set;
                }
            }
        }
        return res;
    }

    /**
     * An animated custom emoji (a TGS in customEmoji): the Lottie JSON un-gzipped at the document's attach path,
     * application/x-tgsticker, a non-empty path thumb (AnimatedEmojiDrawable draws a TGS document through ImageReceiver's
     * Lottie path; the static ones above are drawn from their webp thumb).
     */
    private TLRPC.Document animatedCustomEmoji(String name, String alt, File src, TLRPC.TL_document d) {
        final byte[] json;
        try (java.io.InputStream in = new java.io.BufferedInputStream(new java.io.FileInputStream(src))) {
            in.mark(2);
            final int b0 = in.read(), b1 = in.read();
            in.reset();
            final java.io.InputStream data = b0 == 0x1f && b1 == 0x8b ? new java.util.zip.GZIPInputStream(in) : in;
            final java.io.ByteArrayOutputStream out = new java.io.ByteArrayOutputStream();
            final byte[] buf = new byte[16384];
            int n;
            while ((n = data.read(buf)) > 0) {
                out.write(buf, 0, n);
            }
            json = out.toByteArray();
        } catch (IOException e) {
            Log.e(TAG, "custom emoji " + name, e);
            return null;
        }
        d.mime_type = "application/x-tgsticker";
        d.size = json.length;
        final TLRPC.TL_documentAttributeCustomEmoji emoji = new TLRPC.TL_documentAttributeCustomEmoji();
        emoji.alt = alt;
        emoji.free = true;
        emoji.stickerset = new TLRPC.TL_inputStickerSetEmpty();
        d.attributes.add(emoji);
        final TLRPC.TL_documentAttributeImageSize size = new TLRPC.TL_documentAttributeImageSize();
        size.w = size.h = 512;
        d.attributes.add(size);
        final TLRPC.TL_documentAttributeFilename fn = new TLRPC.TL_documentAttributeFilename();
        fn.file_name = "emoji.tgs";
        d.attributes.add(fn);
        // isAnimatedStickerDocument wants a thumb; a path thumb would be drawn as the emoji's placeholder (and a tiny one
        // unbalanced SwapAnimatedEmojiDrawable's canvas in the chat header), an empty size is not drawn at all
        final TLRPC.TL_photoSizeEmpty thumb = new TLRPC.TL_photoSizeEmpty();
        thumb.type = "s";
        d.thumbs.add(thumb);
        d.flags |= 1;
        try {
            for (boolean cache : new boolean[]{true, false}) {
                final File dst = FileLoader.getInstance(ACCOUNT).getPathToAttach(d, cache);
                if (dst.getParentFile() != null) {
                    dst.getParentFile().mkdirs();
                }
                try (java.io.FileOutputStream out = new java.io.FileOutputStream(dst)) {
                    out.write(json);
                }
            }
        } catch (IOException e) {
            Log.e(TAG, "custom emoji " + name, e);
            return null;
        }
        final ArrayList<TLRPC.Document> docs = new ArrayList<>();
        docs.add(d);
        AnimatedEmojiDrawable.getDocumentFetcher(ACCOUNT).putDocuments(docs);
        customEmoji.put(name, d);
        return d;
    }

    private long senderId(String name) {
        PromoDemoProfile.Peer p = profile.findPeer(name);
        if (p != null && users.containsKey(p)) {
            return users.get(p).id;
        }
        return SELF_ID;
    }

    private static TLRPC.TL_peerUser peerUser(long id) {
        TLRPC.TL_peerUser p = new TLRPC.TL_peerUser();
        p.user_id = id;
        return p;
    }

    // ---------------------------------------------------------------- stories

    /**
     * Builds the stories list the chat-list header shows. In fast mode the video files are placed in the
     * app's stories directory under the exact name/size FileLoader expects, so playback starts instantly
     * from disk. In slow mode nothing is placed and the (stubbed) download never completes, which leaves
     * the app's real loading UI on screen: blurred stripped thumbnail, shimmer, pulsing progress line.
     */
    public TL_stories.TL_stories_allStories buildStoriesResponse() {
        TL_stories.TL_stories_allStories res = new TL_stories.TL_stories_allStories();
        res.state = "";
        res.stealth_mode = new TL_stories.TL_storiesStealthMode();
        List<PromoDemoProfile.Peer> order = new ArrayList<>();
        for (String name : profile.storyOrder) {
            PromoDemoProfile.Peer p = profile.findPeer(name);
            if (p != null && !order.contains(p) && !p.stories.isEmpty()) {
                order.add(p);
            }
        }
        for (PromoDemoProfile.Peer p : profile.peers) {
            if (!order.contains(p) && !p.stories.isEmpty() && users.containsKey(p)) {
                order.add(p);
            }
        }
        File storiesDir = FileLoader.getDirectory(FileLoader.MEDIA_DIR_STORIES);
        File videoDir = FileLoader.getDirectory(FileLoader.MEDIA_DIR_VIDEO);
        nextDocId = STORY_DOC_ID_BASE;
        nextStoryId = 1;
        for (PromoDemoProfile.Peer p : order) {
            TLRPC.User user = users.get(p);
            if (user == null) {
                continue;
            }
            TL_stories.TL_peerStories ps = new TL_stories.TL_peerStories();
            ps.peer = peerUser(user.id);
            ps.max_read_id = 0;
            for (PromoDemoProfile.Story s : p.stories) {
                TL_stories.TL_storyItem item = new TL_stories.TL_storyItem();
                item.id = nextStoryId++;
                item.date = s.date;
                item.expire_date = now() + 86400;
                item.caption = s.caption == null ? "" : s.caption;
                if (!TextUtils.isEmpty(item.caption)) {
                    item.flags |= 1;
                }
                item.dialogId = user.id;
                TLRPC.TL_messageMediaDocument media = new TLRPC.TL_messageMediaDocument();
                media.flags |= 1;
                media.video = true;
                media.document = buildStoryDocument(s, storiesDir, videoDir);
                item.media = media;
                ps.stories.add(item);
            }
            res.peer_stories.add(ps);
            res.users.add(user);
        }
        res.count = res.peer_stories.size();
        return res;
    }

    private TLRPC.TL_document buildStoryDocument(PromoDemoProfile.Story s, File storiesDir, File videoDir) {
        TLRPC.TL_document doc = new TLRPC.TL_document();
        doc.id = nextDocId++;
        doc.access_hash = accessHash(doc.id);
        doc.file_reference = new byte[0];
        doc.date = now() - 3600;
        doc.mime_type = "video/mp4";
        doc.dc_id = DC_ID;
        File src = profile.resolve(s.path);
        doc.size = src != null && src.exists() ? src.length() : 1_000_000L;
        TLRPC.TL_documentAttributeVideo video = new TLRPC.TL_documentAttributeVideo();
        video.duration = s.duration;
        video.w = s.width;
        video.h = s.height;
        video.supports_streaming = true;
        doc.attributes.add(video);
        byte[] stripped = s.strippedThumb;
        if (stripped == null && src != null) {
            File sidecar = new File(src.getAbsolutePath() + ".stripped");
            if (sidecar.exists()) {
                try (InputStream in = new FileInputStream(sidecar)) {
                    stripped = new byte[(int) sidecar.length()];
                    int off = 0, r;
                    while (off < stripped.length && (r = in.read(stripped, off, stripped.length - off)) > 0) {
                        off += r;
                    }
                } catch (IOException e) {
                    Log.e(TAG, "cannot read " + sidecar, e);
                    stripped = null;
                }
            } else {
                Log.w(TAG, "no stripped thumbnail for " + src + " (run tools/promo-demo/stories/prepare.py)");
            }
        }
        if (stripped != null && stripped.length > 3) {
            TLRPC.TL_photoStrippedSize thumb = new TLRPC.TL_photoStrippedSize();
            thumb.type = "i";
            thumb.bytes = stripped;
            doc.thumbs.add(thumb);
            doc.flags |= 1;
        }
        if (!slowNetwork && src != null && src.exists()) {
            String name = doc.dc_id + "_" + doc.id + ".mp4";
            try {
                File dst = new File(storiesDir, name);
                copy(src, dst);
                copy(src, new File(videoDir, name));
                doc.localPath = dst.getAbsolutePath();
            } catch (IOException e) {
                Log.e(TAG, "cannot place story video " + src, e);
            }
        } else if (!slowNetwork) {
            Log.w(TAG, "story video missing: " + src);
        }
        return doc;
    }

    private static int now() {
        return (int) (System.currentTimeMillis() / 1000);
    }
}
