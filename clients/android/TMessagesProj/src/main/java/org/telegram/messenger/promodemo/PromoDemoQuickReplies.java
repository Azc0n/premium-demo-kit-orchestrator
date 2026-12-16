package org.telegram.messenger.promodemo;

import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.MessageObject;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.MessagesStorage;
import org.telegram.messenger.UserConfig;
import org.telegram.messenger.Utilities;
import org.telegram.tgnet.ConnectionsManager;
import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;
import org.telegram.tgnet.tl.TL_update;

import java.util.ArrayList;

/**
 * The quick_replies clip (pipeline/clips/quick_replies): Telegram Business quick replies offline.
 *
 * Profile {@code "quickReplies": [{"shortcut", "messages": [{"text", "media"}]}]}: messages.getQuickReplies answers
 * the shortcuts (id = index + 1, the first message as the row's top message, the count for "+N more");
 * messages.sendQuickReplyMessages — which the app sends with no callback, waiting for the server's updates — is
 * answered by delivering the shortcut's messages into the chat as the server's updateNewMessage batch (outgoing; the
 * ids join the script's sent ones, so the warm-up reset and the loop's reset delete them).
 * {@code "quickRepliesDemo": {"panelHeightDp", "animatedEmoji": {"👋": "<tgs>"}}}: the "/" panel's first visible
 * height (the app: 2.5 rows; the old clip 3.5) and the AnimatedEmojies set (a big animated emoji message).
 */
public final class PromoDemoQuickReplies {
    private static final String TAG = PromoDemo.TAG;

    private PromoDemoQuickReplies() {
    }

    /**
     * Stage 2 (DECISIONS 40): the "/" panel's query that may filter it while a {@code type {params.filterOnce}} beat types
     * a shortcut's name. Set by PromoDemoRollIn, checked first in MentionsAdapter.searchUsernameOrHashtag. null = the
     * app's own filtering. iOS: OfflineDemoScriptRunner.commandPanelHoldQuery.
     */
    public static volatile String commandPanelHoldQuery;

    private static JSONArray items() {
        final PromoDemoProfile p = PromoDemo.getProfile();
        return p != null && p.raw != null ? p.raw.optJSONArray("quickReplies") : null;
    }

    private static JSONObject demo() {
        final PromoDemoProfile p = PromoDemo.getProfile();
        return p != null && p.raw != null ? p.raw.optJSONObject("quickRepliesDemo") : null;
    }

    /** The mention panel's first visible height: the profile's panelHeightDp in demo mode, else {@code fallback}. */
    public static int panelPaddingPx(int fallback) {
        if (!PromoDemo.isEnabled()) {
            return fallback;
        }
        final JSONObject d = demo();
        final double dp = d != null ? d.optDouble("panelHeightDp", -1) : -1;
        return dp > 0 ? AndroidUtilities.dp((float) dp) : fallback;
    }

    static TLObject respond(TLObject req) {
        if (req instanceof TLRPC.TL_messages_getQuickReplies && items() != null) {
            return quickReplies();
        }
        if (req instanceof TLRPC.TL_messages_sendQuickReplyMessages && items() != null) {
            send((TLRPC.TL_messages_sendQuickReplyMessages) req);
            return new TLRPC.TL_updates(); // the app passes no callback: the messages arrive as updates (send)
        }
        if (req instanceof TLRPC.TL_messages_getStickerSet && ((TLRPC.TL_messages_getStickerSet) req).stickerset instanceof TLRPC.TL_inputStickerSetAnimatedEmoji) {
            return animatedEmojiSet();
        }
        return null;
    }

    private static TLRPC.TL_messages_quickReplies quickReplies() {
        final JSONArray arr = items();
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        final TLRPC.TL_messages_quickReplies res = new TLRPC.TL_messages_quickReplies();
        final long self = UserConfig.getInstance(UserConfig.selectedAccount).getClientUserId();
        final int date = ConnectionsManager.getInstance(UserConfig.selectedAccount).getCurrentTime() - 86400;
        for (int i = 0; i < arr.length(); i++) {
            final JSONObject o = arr.optJSONObject(i);
            final JSONArray messages = o != null ? o.optJSONArray("messages") : null;
            if (messages == null || messages.length() == 0) {
                continue;
            }
            final TLRPC.TL_quickReply r = new TLRPC.TL_quickReply();
            r.shortcut_id = i + 1;
            r.shortcut = o.optString("shortcut");
            r.count = messages.length();
            final TLRPC.TL_message top = message(messages.optJSONObject(0), 1_600_000 + i * 100, self, self, date, true);
            top.quick_reply_shortcut_id = r.shortcut_id;
            top.flags |= 1073741824;
            r.top_message = top.id;
            res.quick_replies.add(r);
            res.messages.add(top);
        }
        final TLRPC.User me = UserConfig.getInstance(UserConfig.selectedAccount).getCurrentUser();
        if (me != null) {
            res.users.add(me);
        }
        Log.i(TAG, "quick replies: " + res.quick_replies.size());
        return res;
    }

    /** The shortcut's messages into the chat, as the server's updates (outgoing, read when the peer counts outgoing as read). */
    private static void send(TLRPC.TL_messages_sendQuickReplyMessages req) {
        final JSONArray arr = items();
        final JSONObject o = req.shortcut_id >= 1 && req.shortcut_id <= arr.length() ? arr.optJSONObject(req.shortcut_id - 1) : null;
        final JSONArray messages = o != null ? o.optJSONArray("messages") : null;
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        if (messages == null || seeder == null) {
            Log.w(TAG, "sendQuickReplyMessages: no shortcut " + req.shortcut_id);
            return;
        }
        final long peerId = req.peer instanceof TLRPC.TL_inputPeerUser ? req.peer.user_id : 0;
        if (peerId == 0) {
            return;
        }
        final long self = UserConfig.getInstance(UserConfig.selectedAccount).getClientUserId();
        final int date = ConnectionsManager.getInstance(UserConfig.selectedAccount).getCurrentTime();
        final TLRPC.TL_updates updates = new TLRPC.TL_updates();
        updates.date = date;
        final TLRPC.User peer = MessagesController.getInstance(UserConfig.selectedAccount).getUser(peerId);
        if (peer != null) {
            updates.users.add(peer);
        }
        final ArrayList<Integer> ids = new ArrayList<>();
        for (int j = 0; j < messages.length(); j++) {
            final TLRPC.TL_message m = message(messages.optJSONObject(j), seeder.allocateMessageId(), peerId, self, date, true);
            ids.add(m.id);
            final TL_update.TL_updateNewMessage u = new TL_update.TL_updateNewMessage();
            u.message = m;
            u.pts_count = 1;
            updates.updates.add(u);
        }
        PromoDemoScript.rememberSentIds(peerId, ids);
        final MessagesStorage storage = MessagesStorage.getInstance(UserConfig.selectedAccount);
        Utilities.stageQueue.postRunnable(() -> {
            int pts = storage.getLastPtsValue();
            for (TLRPC.Update u : updates.updates) {
                ((TL_update.TL_updateNewMessage) u).pts = ++pts;
            }
            MessagesController.getInstance(UserConfig.selectedAccount).processUpdates(updates, false);
        });
        PromoDemoScript.log(PromoDemoScript.obj("event", "quick reply sent", "shortcut", o.optString("shortcut"), "ids", String.valueOf(ids)));
    }

    /** One message (text + optional media) in the chat with {@code peerId} (self = a quick reply's own message). */
    private static TLRPC.TL_message message(JSONObject o, int id, long peerId, long self, int date, boolean out) {
        final PromoDemoProfile profile = PromoDemo.getProfile();
        final TLRPC.TL_message m = new TLRPC.TL_message();
        m.id = id;
        m.date = date;
        final TLRPC.TL_peerUser to = new TLRPC.TL_peerUser();
        to.user_id = peerId;
        m.peer_id = to;
        final TLRPC.TL_peerUser from = new TLRPC.TL_peerUser();
        from.user_id = self;
        m.from_id = from;
        m.flags |= 256 | 512;
        m.out = out;
        m.unread = true;
        m.message = o != null ? o.optString("text", "") : "";
        m.media = new TLRPC.TL_messageMediaEmpty();
        final JSONObject media = o != null ? o.optJSONObject("media") : null;
        if (media != null) {
            final TLRPC.MessageMedia built = PromoDemoMedia.build(profile, media, date);
            if (built != null) {
                m.media = built;
                m.attachPath = PromoDemoMedia.localPath(built);
            }
        }
        return m;
    }

    private static TLRPC.TL_messages_stickerSet emojiSet;

    /** The AnimatedEmojies set from quickRepliesDemo.animatedEmoji (one TGS per emoji), or null. */
    private static synchronized TLRPC.TL_messages_stickerSet animatedEmojiSet() {
        if (emojiSet != null) {
            return emojiSet;
        }
        final JSONObject d = demo();
        final JSONObject map = d != null ? d.optJSONObject("animatedEmoji") : null;
        if (map == null) {
            return null;
        }
        final PromoDemoProfile profile = PromoDemo.getProfile();
        final TLRPC.TL_messages_stickerSet res = new TLRPC.TL_messages_stickerSet();
        final TLRPC.TL_stickerSet set = new TLRPC.TL_stickerSet();
        set.id = 0x7e60_0000_0000_0001L;
        set.access_hash = set.id * 31L + 5L;
        set.title = "Animated Emoji";
        set.short_name = "AnimatedEmojies";
        res.set = set;
        final java.util.Iterator<String> keys = map.keys();
        while (keys.hasNext()) {
            final String emoji = keys.next();
            try {
                final JSONObject media = new JSONObject();
                media.put("type", "sticker");
                media.put("path", map.optString(emoji));
                media.put("emoji", emoji);
                media.put("set", "AnimatedEmojies");
                final TLRPC.MessageMedia built = PromoDemoMedia.build(profile, media, ConnectionsManager.getInstance(UserConfig.selectedAccount).getCurrentTime());
                if (built == null || built.document == null) {
                    continue;
                }
                res.documents.add(built.document);
                final TLRPC.TL_stickerPack pack = new TLRPC.TL_stickerPack();
                pack.emoticon = emoji.replace("️", "");
                pack.documents.add(built.document.id);
                res.packs.add(pack);
            } catch (Exception e) {
                Log.e(TAG, "animated emoji " + emoji, e);
            }
        }
        set.count = res.documents.size();
        Log.i(TAG, "AnimatedEmojies: " + res.documents.size() + " emoji");
        return emojiSet = res;
    }
}
