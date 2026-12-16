package org.telegram.messenger.promodemo;

import android.content.SharedPreferences;
import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.messenger.Emoji;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.UserConfig;
import org.telegram.tgnet.ConnectionsManager;
import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;
import org.telegram.tgnet.tl.TL_account;
import org.telegram.tgnet.tl.TL_update;

import java.util.ArrayList;

/**
 * The business_bots clip (pipeline/clips/business_bots): a business account's chatbot offline.
 *
 * Contacts: {@code "bot": true, "businessBot": true} (PromoDemoSeeder.newUser) and, on the managed customer,
 * {@code "managedByBot": "<bot name>"} (+ {@code "botPaused"}): the chat's "bot manages this chat" panel, from the
 * Notifications prefs users.getFullUser would write (dialog_botid / dialog_botflags, {@link #seedManagedChats}).
 *
 * Profile {@code "bots": {"search": ["<bot name>"], "robotSet": {"name", "path", "emoji"}}}: contacts.search finds the
 * listed bots whose username the query names (t.me/name, @name, name or a prefix of it); account.getConnectedBots is
 * empty (the Chatbots screen behaves as online: Save activates after Add); messages.getStickerSet for robotSet.name is a
 * set with one TGS document listed under every emoji of robotSet.emoji (the Chat Automation header,
 * MediaDataController.setPlaceholderImage).
 *
 * Profile {@code "arrivals": [{"peer", "incoming", "viaBusinessBot", "text", "photos": [paths]}]}: the script's
 * {@code deliver {"message": n}} command makes arrival n as the server's updateNewMessage(s) — several photos are one
 * album (one grouped_id, the text on the first), outgoing messages from a business bot carry via_business_bot_id (the
 * bubble signs "time, <bot name>"), [🧨](tg://emoji?name=x) links become custom emoji ({@link #arrival}).
 */
public final class PromoDemoBots {
    private static final String TAG = PromoDemo.TAG;

    private PromoDemoBots() {
    }

    private static JSONObject bots() {
        final PromoDemoProfile p = PromoDemo.getProfile();
        return p != null && p.raw != null ? p.raw.optJSONObject("bots") : null;
    }

    static TLObject respond(TLObject req) {
        final JSONObject b = bots();
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        if (b == null || seeder == null) {
            return null;
        }
        if (req instanceof TLRPC.TL_contacts_search) {
            String q = ((TLRPC.TL_contacts_search) req).q;
            q = q == null ? "" : q.trim().toLowerCase();
            q = q.replaceFirst("^https?://", "").replaceFirst("^(www\\.)?t\\.me/", "").replaceFirst("^@", "");
            final TLRPC.TL_contacts_found res = new TLRPC.TL_contacts_found();
            final JSONArray names = b.optJSONArray("search");
            for (int i = 0; names != null && i < names.length(); i++) {
                final TLRPC.User u = seeder.user(names.optString(i));
                if (u != null && u.username != null && !q.isEmpty() && u.username.toLowerCase().startsWith(q)) {
                    final TLRPC.TL_peerUser peer = new TLRPC.TL_peerUser();
                    peer.user_id = u.id;
                    res.results.add(peer);
                    res.users.add(u);
                }
            }
            Log.i(TAG, "contacts.search '" + q + "': " + res.users.size() + " bots");
            return res;
        }
        if (req instanceof TL_account.getConnectedBots) {
            return new TL_account.connectedBots();
        }
        if (req instanceof TLRPC.TL_messages_getStickerSet) {
            final TLRPC.InputStickerSet in = ((TLRPC.TL_messages_getStickerSet) req).stickerset;
            final JSONObject robot = b.optJSONObject("robotSet");
            if (robot != null && in instanceof TLRPC.TL_inputStickerSetShortName && robot.optString("name").equalsIgnoreCase(in.short_name)) {
                return robotSet(robot);
            }
        }
        return null;
    }

    private static TLRPC.TL_messages_stickerSet robot;

    /** The header's sticker set: one TGS (staged un-gzipped by PromoDemoMedia) listed under each of the emoji. */
    private static synchronized TLRPC.TL_messages_stickerSet robotSet(JSONObject cfg) {
        if (robot != null) {
            return robot;
        }
        final PromoDemoProfile profile = PromoDemo.getProfile();
        try {
            final JSONObject media = new JSONObject();
            media.put("type", "sticker");
            media.put("path", cfg.optString("path"));
            media.put("set", cfg.optString("name"));
            final String emoji = cfg.optString("emoji", "🤖");
            final ArrayList<Emoji.EmojiSpanRange> ranges = Emoji.parseEmojis(emoji);
            media.put("emoji", ranges.isEmpty() ? emoji : ranges.get(0).code.toString());
            final TLRPC.MessageMedia built = PromoDemoMedia.build(profile, media, ConnectionsManager.getInstance(UserConfig.selectedAccount).getCurrentTime());
            if (built == null || built.document == null) {
                Log.w(TAG, "robotSet: no sticker from " + cfg.optString("path"));
                return null;
            }
            final TLRPC.TL_messages_stickerSet res = new TLRPC.TL_messages_stickerSet();
            final TLRPC.TL_stickerSet set = new TLRPC.TL_stickerSet();
            set.id = 0x7e40_0000_0000_0001L;
            set.access_hash = set.id * 31L + 7L;
            set.title = cfg.optString("title", "Placeholders");
            set.short_name = cfg.optString("name");
            set.count = 1;
            res.set = set;
            res.documents.add(built.document);
            for (Emoji.EmojiSpanRange r : ranges) {
                final TLRPC.TL_stickerPack pack = new TLRPC.TL_stickerPack();
                pack.emoticon = r.code.toString();
                pack.documents.add(built.document.id);
                res.packs.add(pack);
            }
            Log.i(TAG, "robotSet " + set.short_name + ": document " + built.document.id + ", " + res.packs.size() + " packs");
            return robot = res;
        } catch (Exception e) {
            Log.e(TAG, "robotSet", e);
            return null;
        }
    }

    // ---------------------------------------------------------------- the managed chat

    /** Every contact with "managedByBot": the Notifications prefs the chat's bot panel reads (as getFullUser writes them). */
    static void seedManagedChats(PromoDemoSeeder seeder, PromoDemoProfile profile) {
        final SharedPreferences.Editor e = MessagesController.getNotificationsSettings(0).edit();
        int n = 0;
        for (PromoDemoProfile.Peer p : profile.peers) {
            final String botName = p.raw != null ? p.raw.optString("managedByBot", "") : "";
            if (botName.isEmpty()) {
                continue;
            }
            final TLRPC.User customer = seeder.user(p.displayName());
            final TLRPC.User bot = seeder.user(botName);
            if (customer == null || bot == null) {
                Log.w(TAG, "managedByBot: '" + p.displayName() + "' / '" + botName + "' not seeded");
                continue;
            }
            final int flags = 2 | (p.raw.optBoolean("botPaused", false) ? 1 : 0); // can_reply | paused
            e.putLong("dialog_botid" + customer.id, bot.id).remove("dialog_boturl" + customer.id).putInt("dialog_botflags" + customer.id, flags);
            n++;
        }
        e.apply();
        if (n > 0) {
            Log.i(TAG, n + " chats managed by a bot");
        }
    }

    /** The warm-up reset: the managed chats' pause state as seeded (a Stop in the warm-up writes flags 3). */
    static void restoreManagedChats() {
        final PromoDemoProfile profile = PromoDemo.getProfile();
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        if (profile != null && seeder != null) {
            seedManagedChats(seeder, profile);
        }
    }

    // ---------------------------------------------------------------- arrivals

    /**
     * Arrival {@code index} of the profile's "arrivals" as one updates batch (pts set by the caller on the stage queue):
     * one TL_message per photo (one grouped_id, the text on the first) or one text message.
     */
    static TLRPC.TL_updates arrival(int index) {
        final PromoDemoProfile profile = PromoDemo.getProfile();
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        final JSONArray list = profile != null && profile.raw != null ? profile.raw.optJSONArray("arrivals") : null;
        final JSONObject a = list != null ? list.optJSONObject(index) : null;
        if (a == null || seeder == null) {
            throw new PromoDemoTargets.NotFound("deliver: no arrival " + index + " in the profile's \"arrivals\"");
        }
        final TLRPC.User peerUser = seeder.user(a.optString("peer"));
        if (peerUser == null) {
            throw new PromoDemoTargets.NotFound("deliver: '" + a.optString("peer") + "' is not a seeded user");
        }
        final boolean incoming = a.optBoolean("incoming", true);
        final TLRPC.User bot = a.has("viaBusinessBot") ? seeder.user(a.optString("viaBusinessBot")) : null;
        final int date = ConnectionsManager.getInstance(UserConfig.selectedAccount).getCurrentTime();
        final ArrayList<TLRPC.MessageEntity> entities = new ArrayList<>();
        final String text = seeder.customEmojiText(a.optString("text", ""), entities);
        final JSONArray photos = a.optJSONArray("photos");
        final int count = photos != null && photos.length() > 0 ? photos.length() : 1;
        final long groupedId = count > 1 ? 0x7e50_0000_0000_0000L + (long) date * 16 + index : 0;
        final TLRPC.TL_updates updates = new TLRPC.TL_updates();
        updates.users.add(peerUser);
        if (bot != null) {
            updates.users.add(bot);
        }
        updates.date = date;
        for (int i = 0; i < count; i++) {
            final TLRPC.TL_message m = new TLRPC.TL_message();
            m.id = seeder.allocateMessageId();
            m.date = date;
            final TLRPC.TL_peerUser to = new TLRPC.TL_peerUser();
            to.user_id = peerUser.id;
            m.peer_id = to;
            final TLRPC.TL_peerUser from = new TLRPC.TL_peerUser();
            from.user_id = incoming ? peerUser.id : UserConfig.getInstance(UserConfig.selectedAccount).getClientUserId();
            m.from_id = from;
            m.flags |= 256;
            m.out = !incoming;
            m.unread = true;
            m.message = i == 0 ? text : "";
            if (i == 0 && !entities.isEmpty()) {
                m.entities = entities;
                m.flags |= 128;
            }
            m.media = new TLRPC.TL_messageMediaEmpty();
            final JSONObject mediaSpec = i == 0 ? a.optJSONObject("media") : null;
            if (mediaSpec != null) {
                // voice_to_text: an arrival with any profile media (voice, round …), its transcript registered for
                // messages.transcribeAudio; a voice / round arrives unplayed (the bubble's dot)
                final TLRPC.MessageMedia built = PromoDemoMedia.build(profile, mediaSpec, date);
                if (built != null) {
                    m.media = built;
                    m.attachPath = PromoDemoMedia.localPath(built);
                    final String type = mediaSpec.optString("type");
                    if ("voice".equals(type) || "round".equals(type)) {
                        m.media_unread = true;
                    }
                    if (mediaSpec.has("transcription")) {
                        PromoDemoVoice.register(m.id, mediaSpec.optString("transcription"), mediaSpec.optDouble("transcriptionDelay", 0.9));
                    }
                }
            }
            if (photos != null && i < photos.length()) {
                try {
                    final JSONObject media = new JSONObject();
                    media.put("type", "photo");
                    media.put("path", photos.optString(i));
                    final TLRPC.MessageMedia built = PromoDemoMedia.build(profile, media, date);
                    if (built != null) {
                        m.media = built;
                    }
                } catch (Exception e) {
                    Log.e(TAG, "deliver photo", e);
                }
            }
            m.flags |= 512;
            if (groupedId != 0) {
                m.grouped_id = groupedId;
                m.flags |= 131072;
            }
            if (i == 0 && a.has("effect")) {
                // effects: the arrival's message effect ("❤️", "sticker:<n>" or an id): the chat plays it when it shows
                final long effect = PromoDemoMessageEffects.effectId(a.optString("effect"));
                if (effect != 0) {
                    m.effect = effect;
                    m.flags2 |= 4;
                }
            }
            if (bot != null && !incoming) {
                m.via_business_bot_id = bot.id;
                m.flags2 |= 1;
            }
            final TL_update.TL_updateNewMessage u = new TL_update.TL_updateNewMessage();
            u.message = m;
            u.pts_count = 1;
            updates.updates.add(u);
        }
        return updates;
    }
}
