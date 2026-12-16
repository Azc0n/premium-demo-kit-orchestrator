package org.telegram.messenger.promodemo;

import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.messenger.MessageObject;
import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;

import java.nio.charset.StandardCharsets;
import java.util.ArrayList;

/**
 * no_ads: a channel's {@code "sponsored": {title, text, buttonText, url, canReport, afterMessage}} answers
 * messages.getSponsoredMessages (the request never answers offline); the app's own ad cell, side ✕ and Premium hide
 * (ThanosEffect) do the rest. Demo-only: the ad stands after the channel's message {@code afterMessage} (0 = the oldest)
 * instead of at the newest end, and the hide shows no "You will no longer see ads" bulletin. Also the poll media.
 */
public final class PromoDemoNoAds {
    private static final String TAG = "PromoDemoNoAds";
    private static JSONObject sponsored;
    private static long channelId;

    private PromoDemoNoAds() {
    }

    public static boolean active() {
        return sponsored != null;
    }

    static void prepare(PromoDemoProfile profile) {
        sponsored = null;
        if (profile == null || profile.raw == null) {
            return;
        }
        final JSONArray channels = profile.raw.optJSONArray("channels");
        for (int i = 0; channels != null && i < channels.length(); i++) {
            final JSONObject c = channels.optJSONObject(i);
            if (c != null && c.optJSONObject("sponsored") != null) {
                sponsored = c.optJSONObject("sponsored");
                Log.i(TAG, "sponsored message for " + c.optString("title"));
                return;
            }
        }
    }

    static void setChannelId(long id) {
        channelId = id;
    }

    static TLObject respond(TLObject req) {
        if (!(req instanceof TLRPC.TL_messages_getSponsoredMessages) || sponsored == null) {
            return null;
        }
        final TLRPC.TL_messages_sponsoredMessages res = new TLRPC.TL_messages_sponsoredMessages();
        final TLRPC.TL_sponsoredMessage m = new TLRPC.TL_sponsoredMessage();
        m.random_id = "promo-demo-ad".getBytes(StandardCharsets.UTF_8);
        m.url = sponsored.optString("url", "https://t.me/telegram");
        m.title = sponsored.optString("title");
        m.message = sponsored.optString("text");
        m.button_text = sponsored.optString("buttonText", "View Channel");
        m.can_report = sponsored.optBoolean("canReport", false);
        if (m.can_report) {
            m.flags |= 4096;
        }
        m.flags |= 128;
        res.messages.add(m);
        Log.i(TAG, "messages.getSponsoredMessages: " + m.title);
        return res;
    }

    /** The demo's place of the ad in a newest-first list of the chat's messages; false when nothing moved. */
    public static boolean placeSponsored(ArrayList<MessageObject> messages) {
        if (sponsored == null || !sponsored.has("afterMessage")) {
            return false;
        }
        int ad = -1;
        int real = 0;
        for (int i = 0; i < messages.size(); i++) {
            final MessageObject o = messages.get(i);
            if (o.isSponsored()) {
                ad = i;
            } else if (o.getId() > 0) {
                real++;
            }
        }
        if (ad < 0) {
            return false;
        }
        final int after = sponsored.optInt("afterMessage");
        // newest-first: the message `after` (from the oldest) is at real index (real - 1 - after)
        int seen = 0;
        int anchor = -1;
        for (int i = 0; i < messages.size(); i++) {
            final MessageObject o = messages.get(i);
            if (o.isSponsored() || o.getId() <= 0) {
                continue;
            }
            if (seen == real - 1 - after) {
                anchor = i;
                break;
            }
            seen++;
        }
        if (anchor < 0) {
            return false;
        }
        final MessageObject adObject = messages.remove(ad);
        if (ad < anchor) {
            anchor--;
        }
        messages.add(anchor, adObject);
        Log.i(TAG, "sponsored message moved after message " + after + " (list index " + anchor + ")");
        return true;
    }

    /** {@code {"type": "poll", "question", "options": [..], "votes": [..], "chosen": 0, "anonymous": true}}. */
    static TLRPC.MessageMedia poll(JSONObject media, long id) {
        if (media == null || !"poll".equals(media.optString("type"))) {
            return null;
        }
        final TLRPC.TL_messageMediaPoll mp = new TLRPC.TL_messageMediaPoll();
        final TLRPC.TL_poll poll = new TLRPC.TL_poll();
        poll.id = id;
        poll.public_voters = !media.optBoolean("anonymous", true);
        poll.question = new TLRPC.TL_textWithEntities();
        poll.question.text = media.optString("question");
        final JSONArray options = media.optJSONArray("options");
        final JSONArray votes = media.optJSONArray("votes");
        final int chosen = media.optInt("chosen", -1);
        final TLRPC.TL_pollResults results = new TLRPC.TL_pollResults();
        int total = 0;
        for (int i = 0; options != null && i < options.length(); i++) {
            final TLRPC.TL_pollAnswer a = new TLRPC.TL_pollAnswer();
            a.text = new TLRPC.TL_textWithEntities();
            a.text.text = options.optString(i);
            a.option = new byte[]{(byte) ('0' + i)};
            poll.answers.add(a);
            final TLRPC.TL_pollAnswerVoters v = new TLRPC.TL_pollAnswerVoters();
            v.option = a.option;
            v.recent_voters = new ArrayList<>(); // serialized with the voters flag (a null list throws in putMessages)
            v.voters = votes != null ? votes.optInt(i) : 0;
            v.chosen = i == chosen;
            if (v.chosen) {
                v.flags |= 1;
            }
            v.flags |= 4;
            total += v.voters;
            results.results.add(v);
        }
        results.total_voters = total;
        results.flags |= 2 | 4;
        mp.poll = poll;
        mp.results = results;
        return mp;
    }
}
