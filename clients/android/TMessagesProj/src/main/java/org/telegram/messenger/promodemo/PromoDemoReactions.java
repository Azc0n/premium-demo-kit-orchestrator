package org.telegram.messenger.promodemo;

import android.util.LongSparseArray;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.messenger.MessageObject;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.UserConfig;
import org.telegram.messenger.Utilities;
import org.telegram.tgnet.ConnectionsManager;
import org.telegram.tgnet.SerializedData;
import org.telegram.tgnet.TLRPC;

/**
 * The infinite_reactions clip (pipeline/clips/infinite_reactions). A seeded message's {@code "reactions": [{"customEmoji":
 * "<name>" | "emoji": "👍", "count": n}]} (custom emoji from the profile's customEmoji map). Commands:
 * {@code addReactions {message: "<text prefix>", reactions: [{customEmoji|emoji|mine: true, count (added), reactor}]}} — other
 * users' reactions arriving (an existing pill counts up, a new one is appended; a reactor's mini avatar via
 * recent_reactions), and {@code resetReactions {messages: ["<prefix>", …]}} — the first call remembers the messages'
 * reactions, every later call restores them (the loop's reset). Profile {@code "hideEmojiPackButton": true} hides the
 * "contains emoji from N packs" button above the message menu.
 */
public final class PromoDemoReactions {

    private static final LongSparseArray<byte[]> snapshots = new LongSparseArray<>();

    private PromoDemoReactions() {
    }

    public static boolean hidePackButton() {
        final PromoDemoProfile p = PromoDemo.getProfile();
        return PromoDemo.isEnabled() && p != null && p.raw != null && p.raw.optBoolean("hideEmojiPackButton", false);
    }

    /** A profile reaction ({@code customEmoji} name or {@code emoji}). */
    static TLRPC.Reaction reaction(PromoDemoSeeder seeder, JSONObject ro) {
        final String name = ro.optString("customEmoji", "");
        if (!name.isEmpty() && seeder != null) {
            final TLRPC.Document d = seeder.customEmoji(name, ro.optString("alt", "⭐"));
            if (d != null) {
                final TLRPC.TL_reactionCustomEmoji r = new TLRPC.TL_reactionCustomEmoji();
                r.document_id = d.id;
                return r;
            }
        }
        final TLRPC.TL_reactionEmoji re = new TLRPC.TL_reactionEmoji();
        re.emoticon = ro.optString("emoji", "👍");
        return re;
    }

    /** A target's reaction name: a profile customEmoji name → its document id (the key reactionKey gives), else as is. */
    static String key(String name) {
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        if (seeder == null || name == null) {
            return name;
        }
        final PromoDemoProfile p = PromoDemo.getProfile();
        final JSONObject map = p != null && p.raw != null ? p.raw.optJSONObject("customEmoji") : null;
        if (map == null || !map.has(name.trim())) {
            return name;
        }
        final TLRPC.Document d = seeder.customEmoji(name.trim(), "⭐");
        return d != null ? String.valueOf(d.id) : name;
    }

    private static boolean same(TLRPC.Reaction a, TLRPC.Reaction b) {
        return PromoDemoTargets.reactionKey(a).equals(PromoDemoTargets.reactionKey(b));
    }

    private static TLRPC.TL_messageReactions copy(TLRPC.MessageReactions src) {
        final TLRPC.TL_messageReactions mr = new TLRPC.TL_messageReactions();
        if (src != null) {
            mr.can_see_list = src.can_see_list;
            mr.reactions_as_tags = src.reactions_as_tags;
            for (TLRPC.ReactionCount c : src.results) {
                final TLRPC.TL_reactionCount n = new TLRPC.TL_reactionCount();
                n.reaction = c.reaction;
                n.count = c.count;
                n.chosen = c.chosen;
                n.chosen_order = c.chosen_order;
                n.flags = c.flags;
                mr.results.add(n);
            }
            mr.recent_reactions.addAll(src.recent_reactions);
            mr.top_reactors.addAll(src.top_reactors);
        }
        return mr;
    }

    private static MessageObject find(String prefix) {
        return PromoDemoScript.ui(() -> {
            final org.telegram.ui.ChatActivity chat = PromoDemoTargets.chat();
            if (chat == null) {
                throw new PromoDemoTargets.NotFound("reactions: no chat open");
            }
            return PromoDemoTargets.message(chat, 0, prefix, "chat.message:" + prefix);
        });
    }

    private static void push(MessageObject m, TLRPC.TL_messageReactions mr, TLRPC.User reactor) {
        final org.telegram.tgnet.tl.TL_update.TL_updateMessageReactions u = new org.telegram.tgnet.tl.TL_update.TL_updateMessageReactions();
        u.peer = m.messageOwner.peer_id;
        u.msg_id = m.getId();
        u.reactions = mr;
        final TLRPC.TL_updates updates = new TLRPC.TL_updates();
        updates.updates.add(u);
        updates.date = ConnectionsManager.getInstance(UserConfig.selectedAccount).getCurrentTime();
        if (reactor != null) {
            updates.users.add(reactor);
        }
        Utilities.stageQueue.postRunnable(() -> MessagesController.getInstance(UserConfig.selectedAccount).processUpdates(updates, false));
    }

    static void add(JSONObject params) {
        final String prefix = params != null ? params.optString("message", null) : null;
        final JSONArray list = params != null ? params.optJSONArray("reactions") : null;
        if (prefix == null || list == null) {
            throw new PromoDemoTargets.NotFound("addReactions needs params.message and params.reactions");
        }
        final MessageObject m = find(prefix);
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        final TLRPC.TL_messageReactions mr = copy(m.messageOwner.reactions);
        TLRPC.User user = null;
        for (int i = 0; i < list.length(); i++) {
            final JSONObject ro = list.optJSONObject(i);
            if (ro == null) {
                continue;
            }
            TLRPC.ReactionCount found = null;
            if (ro.optBoolean("mine", false)) {
                // others joining the reaction the user just picked (its pill counts up, still selected)
                for (TLRPC.ReactionCount c : mr.results) {
                    if (c.chosen && (found == null || c.chosen_order > found.chosen_order)) {
                        found = c;
                    }
                }
                if (found == null) {
                    throw new PromoDemoTargets.NotFound("addReactions: the message has no reaction of the user's");
                }
            }
            final TLRPC.Reaction r = found != null ? found.reaction : reaction(seeder, ro);
            for (TLRPC.ReactionCount c : mr.results) {
                if (found == null && same(c.reaction, r)) {
                    found = c;
                }
            }
            if (found == null) {
                found = new TLRPC.TL_reactionCount();
                found.reaction = r;
                mr.results.add(found);
            }
            found.count += Math.max(1, ro.optInt("count", 1));
            final String reactor = ro.optString("reactor", "");
            if (!reactor.isEmpty()) {
                final long uid = PromoDemoScript.dialogId(reactor);
                final TLRPC.TL_messagePeerReaction recent = new TLRPC.TL_messagePeerReaction();
                final TLRPC.TL_peerUser peer = new TLRPC.TL_peerUser();
                peer.user_id = uid;
                recent.peer_id = peer;
                recent.reaction = r;
                recent.date = ConnectionsManager.getInstance(UserConfig.selectedAccount).getCurrentTime();
                mr.recent_reactions.add(0, recent);
                mr.flags |= 2;
                user = MessagesController.getInstance(UserConfig.selectedAccount).getUser(uid);
            }
        }
        mr.can_see_list = true;
        push(m, mr, user);
        PromoDemoScript.log(PromoDemoScript.obj("event", "addReactions", "msg", m.getId(), "count", list.length()));
    }

    static void reset(JSONObject params) {
        final JSONArray list = params != null ? params.optJSONArray("messages") : null;
        if (list == null) {
            throw new PromoDemoTargets.NotFound("resetReactions needs params.messages");
        }
        int restored = 0;
        for (int i = 0; i < list.length(); i++) {
            final MessageObject m = find(list.optString(i));
            final long key = m.getId();
            if (snapshots.indexOfKey(key) < 0) {
                final TLRPC.MessageReactions r = m.messageOwner.reactions;
                byte[] bytes = null;
                if (r != null) {
                    final SerializedData data = new SerializedData(r.getObjectSize());
                    r.serializeToStream(data);
                    bytes = data.toByteArray();
                }
                snapshots.put(key, bytes);
                continue;
            }
            final byte[] bytes = snapshots.get(key);
            TLRPC.TL_messageReactions r = null;
            if (bytes != null) {
                final SerializedData data = new SerializedData(bytes);
                r = TLRPC.MessageReactions.TLdeserialize(data, data.readInt32(false), false);
            }
            push(m, r != null ? r : new TLRPC.TL_messageReactions(), null);
            restored++;
        }
        PromoDemoScript.log(PromoDemoScript.obj("event", "resetReactions", "restored", restored));
    }
}
