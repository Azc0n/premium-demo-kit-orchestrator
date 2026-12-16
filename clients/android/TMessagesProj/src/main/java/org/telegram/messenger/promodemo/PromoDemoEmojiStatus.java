package org.telegram.messenger.promodemo;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.NotificationCenter;
import org.telegram.messenger.UserConfig;
import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;
import org.telegram.tgnet.tl.TL_account;

/**
 * The emoji_status clip (pipeline/clips/emoji_status). Profile {@code "defaultStatusEmoji": ["<customEmoji name>", …]}
 * = the status picker's default statuses (messages.getStickerSet(EmojiDefaultStatuses) and
 * account.getDefaultEmojiStatuses answered offline; recent statuses empty). Command {@code setEmojiStatus {peer, emoji}}
 * or {@code {peers: [{peer, emoji?}]}} (no emoji = cleared; peer "me" = the account) — a contact's status changes as the
 * server's update would (the chat list row swaps it with its own animation).
 */
public final class PromoDemoEmojiStatus {

    private PromoDemoEmojiStatus() {
    }

    /** Profile {@code "loopEmojiStatus": true}: emoji statuses loop for the whole take (AnimatedEmojiDrawable). */
    public static boolean loops() {
        final PromoDemoProfile p = PromoDemo.getProfile();
        return PromoDemo.isEnabled() && p != null && p.raw != null && p.raw.optBoolean("loopEmojiStatus", false);
    }

    private static JSONArray defaults() {
        final PromoDemoProfile p = PromoDemo.getProfile();
        return PromoDemo.isEnabled() && p != null && p.raw != null ? p.raw.optJSONArray("defaultStatusEmoji") : null;
    }

    static TLObject respond(TLObject req) {
        final JSONArray names = defaults();
        if (names == null) {
            return null;
        }
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        if (seeder == null) {
            return null;
        }
        if (req instanceof TLRPC.TL_messages_getStickerSet && ((TLRPC.TL_messages_getStickerSet) req).stickerset instanceof TLRPC.TL_inputStickerSetEmojiDefaultStatuses) {
            final TLRPC.TL_messages_stickerSet res = new TLRPC.TL_messages_stickerSet();
            final TLRPC.TL_stickerSet set = new TLRPC.TL_stickerSet();
            set.id = 0x7e60_0000_0000_0005L;
            set.access_hash = set.id * 31L + 5L;
            set.title = "Default Statuses";
            set.short_name = "StatusEmojiDefault";
            set.emojis = true;
            res.set = set;
            for (int i = 0; i < names.length(); i++) {
                final TLRPC.Document d = seeder.customEmoji(names.optString(i), "⭐");
                if (d != null) {
                    res.documents.add(d);
                }
            }
            set.count = res.documents.size();
            return res;
        }
        if (req instanceof TL_account.getDefaultEmojiStatuses) {
            final TL_account.TL_emojiStatuses res = new TL_account.TL_emojiStatuses();
            res.hash = 0x5747;
            for (int i = 0; i < names.length(); i++) {
                final TLRPC.Document d = seeder.customEmoji(names.optString(i), "⭐");
                if (d != null) {
                    final TLRPC.TL_emojiStatus s = new TLRPC.TL_emojiStatus();
                    s.document_id = d.id;
                    res.statuses.add(s);
                }
            }
            return res;
        }
        if (req instanceof TL_account.getRecentEmojiStatuses) {
            final TL_account.TL_emojiStatuses res = new TL_account.TL_emojiStatuses();
            res.hash = 0x5748;
            return res;
        }
        return null;
    }

    private static void set(String peer, String emoji) {
        final int account = UserConfig.selectedAccount;
        final long uid = "me".equals(peer) ? UserConfig.getInstance(account).getClientUserId() : PromoDemoScript.dialogId(peer);
        final MessagesController mc = MessagesController.getInstance(account);
        final TLRPC.User u = mc.getUser(uid);
        if (u == null) {
            throw new PromoDemoTargets.NotFound("setEmojiStatus: no user " + peer);
        }
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        final TLRPC.Document d = emoji != null && !emoji.isEmpty() && seeder != null ? seeder.customEmoji(emoji, "⭐") : null;
        if (d != null) {
            final TLRPC.TL_emojiStatus s = new TLRPC.TL_emojiStatus();
            s.document_id = d.id;
            u.emoji_status = s;
        } else {
            u.emoji_status = new TLRPC.TL_emojiStatusEmpty();
        }
        u.flags |= 1 << 30;
        mc.putUser(u, false, true);
        if (u.self) {
            UserConfig.getInstance(account).setCurrentUser(u);
        }
    }

    static void command(JSONObject params) {
        final JSONArray peers = params != null ? params.optJSONArray("peers") : null;
        PromoDemoScript.ui(() -> {
            if (peers != null) {
                for (int i = 0; i < peers.length(); i++) {
                    final JSONObject o = peers.optJSONObject(i);
                    if (o != null) {
                        set(o.optString("peer"), o.optString("emoji", null));
                    }
                }
            } else if (params != null) {
                set(params.optString("peer"), params.optString("emoji", null));
            }
            NotificationCenter.getInstance(UserConfig.selectedAccount).postNotificationName(NotificationCenter.updateInterfaces, MessagesController.UPDATE_MASK_EMOJI_STATUS);
            return null;
        });
        PromoDemoScript.log(PromoDemoScript.obj("event", "setEmojiStatus"));
    }
}
