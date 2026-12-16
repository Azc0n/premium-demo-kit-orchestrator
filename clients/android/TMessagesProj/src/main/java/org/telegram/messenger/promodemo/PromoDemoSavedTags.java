package org.telegram.messenger.promodemo;

import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Map;

/**
 * saved_tags: Saved Messages tags. A saved message's {@code "tags": ["⭐", …]} (customEmoji names, TGS) become its
 * reactions as tags ({@code reactions_as_tags}); messages.getSavedReactionTags is answered with every tag's count and
 * the profile's {@code tagTitles} ({"✈️": "Travel"}), sorted by count (ties in {@code tagOrder}, then the customEmoji
 * map's order). The tag emoji documents are registered in reverse order so their ids descend along that order: the app
 * re-sorts the list on a local tag update by count, ties by document id descending
 * (MessagesController.updateSavedReactionTags), and keeps the answered order otherwise (the picker, the chip strip).
 * Also: a saved message's {@code "forwardedFrom": "<contact>"} (the sender's avatar and name, the "go to original"
 * button) and {@code "replyQuote": {"author", "text"}} (a quote from another chat, in the author's peer colour).
 */
final class PromoDemoSavedTags {
    private static final String TAG = "PromoDemoSavedTags";

    private static final List<String> sorted = new ArrayList<>();
    private static final Map<String, Integer> counts = new HashMap<>();
    private static final Map<String, TLRPC.Document> docs = new HashMap<>();
    private static JSONObject titles;

    private PromoDemoSavedTags() {
    }

    static boolean active() {
        return !sorted.isEmpty();
    }

    /** Before the dialogs are seeded: the counts, the order, the tag emoji documents. */
    static void prepare(PromoDemoSeeder seeder, PromoDemoProfile profile) {
        sorted.clear();
        counts.clear();
        docs.clear();
        titles = null;
        final JSONObject raw = profile.raw;
        if (raw == null || !raw.has("tagTitles") || profile.saved == null) {
            return;
        }
        titles = raw.optJSONObject("tagTitles");
        final List<String> order = new ArrayList<>();
        final JSONArray tagOrder = raw.optJSONArray("tagOrder");
        for (int i = 0; tagOrder != null && i < tagOrder.length(); i++) {
            order.add(tagOrder.optString(i));
        }
        final JSONObject map = raw.optJSONObject("customEmoji");
        if (map != null) {
            for (Iterator<String> it = map.keys(); it.hasNext(); ) {
                final String k = it.next();
                if (!order.contains(k)) {
                    order.add(k);
                }
            }
        }
        for (PromoDemoProfile.Message m : profile.saved.messages) {
            final JSONArray t = m.raw != null ? m.raw.optJSONArray("tags") : null;
            for (int i = 0; t != null && i < t.length(); i++) {
                final String e = t.optString(i);
                final Integer c = counts.get(e);
                counts.put(e, c == null ? 1 : c + 1);
                if (!order.contains(e)) {
                    order.add(e);
                }
            }
        }
        sorted.addAll(counts.keySet());
        Collections.sort(sorted, (a, b) -> {
            final int ca = counts.get(a), cb = counts.get(b);
            return ca != cb ? cb - ca : order.indexOf(a) - order.indexOf(b);
        });
        for (int i = sorted.size() - 1; i >= 0; i--) {
            final String e = sorted.get(i);
            final TLRPC.Document d = seeder.customEmoji(e, e);
            if (d == null) {
                Log.w(TAG, "tag " + e + " has no customEmoji file");
            } else {
                docs.put(e, d);
            }
        }
        final StringBuilder sb = new StringBuilder();
        for (String e : sorted) {
            sb.append(e).append(' ').append(counts.get(e)).append(docs.containsKey(e) ? "" : "(no file)").append("  ");
        }
        Log.i(TAG, "saved tags: " + sb);
    }

    static TLRPC.Reaction reaction(TLRPC.Document d) {
        final TLRPC.TL_reactionCustomEmoji r = new TLRPC.TL_reactionCustomEmoji();
        r.document_id = d.id;
        return r;
    }

    /** A saved message's tags as its reactions. */
    static void apply(TLRPC.Message msg, JSONArray tags) {
        if (tags == null || tags.length() == 0 || !active()) {
            return;
        }
        final TLRPC.TL_messageReactions mr = new TLRPC.TL_messageReactions();
        mr.reactions_as_tags = true;
        for (int i = 0; i < tags.length(); i++) {
            final TLRPC.Document d = docs.get(tags.optString(i));
            if (d == null) {
                continue;
            }
            final TLRPC.TL_reactionCount rc = new TLRPC.TL_reactionCount();
            rc.reaction = reaction(d);
            rc.count = 1;
            rc.chosen = true;
            rc.chosen_order = i + 1;
            rc.flags |= 1;
            mr.results.add(rc);
        }
        if (!mr.results.isEmpty()) {
            msg.reactions = mr;
            msg.flags |= 1048576;
        }
    }

    /** The answer to messages.getSavedReactionTags (all of Saved Messages), built fresh for every request. */
    static TLObject respond(TLObject req) {
        if (!(req instanceof TLRPC.TL_messages_getSavedReactionTags) || !active()) {
            return null;
        }
        if ((((TLRPC.TL_messages_getSavedReactionTags) req).flags & 1) != 0) {
            return null; // a saved sub-chat's tags: none here
        }
        final TLRPC.TL_messages_savedReactionsTags res = new TLRPC.TL_messages_savedReactionsTags();
        for (String e : sorted) {
            final TLRPC.Document d = docs.get(e);
            if (d == null) {
                continue;
            }
            final TLRPC.TL_savedReactionTag tag = new TLRPC.TL_savedReactionTag();
            tag.reaction = reaction(d);
            tag.count = counts.get(e);
            final String title = titles != null ? titles.optString(e, "") : "";
            if (!title.isEmpty()) {
                tag.title = title;
                tag.flags |= 1;
            }
            res.tags.add(tag);
        }
        res.hash = 0x5a7ed7a95L;
        Log.i(TAG, "messages.getSavedReactionTags: " + res.tags.size() + " tags");
        return res;
    }

    /** A forwarded saved message: the original sender (avatar, name) and the "go to original" side button. */
    static void forwardedFrom(TLRPC.Message msg, long fromUserId) {
        final TLRPC.TL_messageFwdHeader fwd = new TLRPC.TL_messageFwdHeader();
        final TLRPC.TL_peerUser from = new TLRPC.TL_peerUser();
        from.user_id = fromUserId;
        fwd.from_id = from;
        fwd.flags |= 1;
        fwd.date = msg.date;
        final TLRPC.TL_peerUser saved = new TLRPC.TL_peerUser();
        saved.user_id = fromUserId;
        fwd.saved_from_peer = saved;
        fwd.saved_from_msg_id = 1;
        fwd.flags |= 16;
        msg.fwd_from = fwd;
        msg.flags |= 4;
    }

    /** A quote from another chat: the author's name in his peer colour above the quoted text. */
    static void replyQuote(TLRPC.Message msg, long authorUserId, String text) {
        final TLRPC.TL_messageReplyHeader reply = new TLRPC.TL_messageReplyHeader();
        final TLRPC.TL_messageFwdHeader from = new TLRPC.TL_messageFwdHeader();
        final TLRPC.TL_peerUser author = new TLRPC.TL_peerUser();
        author.user_id = authorUserId;
        from.from_id = author;
        from.flags |= 1;
        from.date = msg.date - 3600;
        reply.reply_from = from;
        reply.flags |= 32;
        reply.quote_text = text;
        reply.flags |= 64;
        reply.quote = true;
        reply.flags |= 512;
        msg.reply_to = reply;
        msg.flags |= 8;
    }

    /**
     * The chat's tag strip scrolled without a finger until chip {@code label} stands at its left edge, eased over
     * {@code durationMs} of clip time (a ValueAnimator: the device's animator scale is the take's time scale), one step
     * per clip frame and never less than 1 px apart until the end (as the todo clip's attach bar). On the UI thread.
     * Returns the distance [px], or Integer.MIN_VALUE when there is no strip or no such chip.
     */
    static int scrollStrip(String label, int durationMs, android.view.animation.Interpolator interpolator) {
        final org.telegram.ui.ChatActivity chat = PromoDemoTargets.chat();
        final org.telegram.ui.Components.SearchTagsList strip = chat != null ? chat.actionBarSearchTags : null;
        if (strip == null || !strip.isShown()) {
            return Integer.MIN_VALUE;
        }
        final int dx = strip.promoDemoDistanceToLeft(label);
        if (dx == Integer.MIN_VALUE || dx == 0) {
            return dx;
        }
        final androidx.recyclerview.widget.RecyclerView list = strip.listView;
        final int sign = dx > 0 ? 1 : -1, total = Math.abs(dx);
        final int frames = Math.max(1, (int) Math.round(Math.max(1, durationMs) / 1000.0 * 60));
        final int[] pos = new int[frames + 1];
        for (int k = 1; k <= frames; k++) {
            pos[k] = Math.min(total, Math.max(pos[k - 1] + 1, Math.round(total * interpolator.getInterpolation(k / (float) frames))));
        }
        pos[frames] = total;
        final int[] done = {0};
        final android.animation.ValueAnimator a = android.animation.ValueAnimator.ofFloat(0f, 1f);
        a.setDuration(Math.max(1, durationMs));
        a.setInterpolator(t -> t);
        a.addUpdateListener(v -> {
            final int k = Math.min(frames, (int) Math.floor(v.getAnimatedFraction() * frames + 0.5));
            if (pos[k] != done[0]) {
                list.scrollBy(sign * (pos[k] - done[0]), 0);
                done[0] = pos[k];
            }
        });
        a.start();
        return dx;
    }

    /** A user's peer colour ({@code profileColor} 0 red … 6 pink) and its background emoji ({@code profileBackgroundEmoji}, a customEmoji name). */
    static void peerColor(PromoDemoSeeder seeder, TLRPC.User u, JSONObject raw) {
        if (raw == null || !raw.has("profileColor")) {
            return;
        }
        final TLRPC.TL_peerColor color = new TLRPC.TL_peerColor();
        color.color = raw.optInt("profileColor");
        color.flags |= 1;
        final String bg = raw.optString("profileBackgroundEmoji", "");
        if (!bg.isEmpty()) {
            final TLRPC.Document d = seeder.customEmoji(bg, bg);
            if (d != null) {
                color.background_emoji_id = d.id;
                color.flags |= 2;
            }
        }
        u.color = color;
        u.flags2 |= 256;
        if (raw.optBoolean("profileHeaderColor", raw.has("profileBackgroundEmoji"))) {
            // pm_noforwards: the profile page's header too
            final TLRPC.TL_peerColor header = new TLRPC.TL_peerColor();
            header.color = color.color;
            header.background_emoji_id = color.background_emoji_id;
            header.flags = color.flags;
            u.profile_color = header;
            u.flags2 |= 512;
        }
    }
}
