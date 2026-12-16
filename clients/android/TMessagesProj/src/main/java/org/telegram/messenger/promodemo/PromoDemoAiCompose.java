package org.telegram.messenger.promodemo;

import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;
import org.telegram.tgnet.tl.TL_aicompose;

/**
 * The ai_compose clip (pipeline/clips/ai_compose): the AI Editor offline. Profile section {@code "aiEditor"}:
 * <pre>
 * {"aiStyles": [{"title": "Biblical", "emoji": "&lt;customEmoji name&gt;", "tone": "biblical"}],
 *  "aiResponses": [{"mode": "stylize" | "fix", "tone": "biblical", "emojify": false, "latencyMs": 900, "text": "…",
 *                   "entities": [{"type": "customEmoji", "name": "moon", "offset": 43, "length": 2}],
 *                   "diff": [{"type": "replace" | "insert", "offset": 9, "length": 4, "old": "of"}]}]}
 * </pre>
 * <ul>
 * <li>{@code aicompose.getTones} → the styles as {@code aiComposeToneDefault} (the chip's icon = the seeded custom
 * emoji), so the Style row shows them as the server's would.</li>
 * <li>{@code messages.composeMessageWithAI} → the response matching the request (Fix = {@code proofread}; Style = the
 * default tone's slug and {@code emojify}) after its latency (slowed with the take). A Fix response carries the corrected
 * text both as {@code result_text} and, with its diff entities over the corrected words, as {@code diff_text}.</li>
 * </ul>
 */
public final class PromoDemoAiCompose {

    private static final String TAG = PromoDemo.TAG;

    /** The delay of the answer {@link #respond} just made, ms real (read by PromoDemo.handleRequest). */
    static long lastDelayMs;

    private PromoDemoAiCompose() {
    }

    /** The ai_compose clip's profile is loaded (its demo-only tweaks of the composer apply only then). */
    public static boolean active() {
        return PromoDemo.isEnabled() && config() != null;
    }

    private static JSONObject config() {
        final PromoDemoProfile p = PromoDemo.getProfile();
        return p != null && p.raw != null ? p.raw.optJSONObject("aiEditor") : null;
    }

    static TLObject respond(TLObject req) {
        final JSONObject c = config();
        if (c == null) {
            return null;
        }
        if (req instanceof TL_aicompose.getTones) {
            final TL_aicompose.TL_tones tones = new TL_aicompose.TL_tones();
            tones.hash = 1;
            final JSONArray styles = c.optJSONArray("aiStyles");
            final PromoDemoSeeder seeder = PromoDemo.getSeeder();
            for (int i = 0; styles != null && i < styles.length(); i++) {
                final JSONObject s = styles.optJSONObject(i);
                if (s == null) {
                    continue;
                }
                final TL_aicompose.TL_aiComposeToneDefault tone = new TL_aicompose.TL_aiComposeToneDefault();
                tone.title = s.optString("title", "");
                tone.tone = s.optString("tone", tone.title.toLowerCase());
                final TLRPC.Document emoji = seeder != null ? seeder.customEmoji(s.optString("emoji", null), s.optString("alt", "✨")) : null;
                tone.emoji_id = emoji != null ? emoji.id : 0;
                tones.tones.add(tone);
            }
            lastDelayMs = 0;
            Log.i(TAG, "aicompose.getTones: " + tones.tones.size() + " styles");
            return tones;
        }
        if (req instanceof TLRPC.TL_messages_composeMessageWithAI) {
            final TLRPC.TL_messages_composeMessageWithAI r = (TLRPC.TL_messages_composeMessageWithAI) req;
            final String mode = r.proofread ? "fix" : r.translate_to_lang != null ? "translate" : "stylize";
            String slug = null;
            if (r.tone instanceof TL_aicompose.inputAiComposeToneDefault) {
                slug = ((TL_aicompose.inputAiComposeToneDefault) r.tone).tone;
            } else if (r.tone instanceof TL_aicompose.inputAiComposeToneSlug) {
                slug = ((TL_aicompose.inputAiComposeToneSlug) r.tone).slug;
            }
            final JSONArray responses = c.optJSONArray("aiResponses");
            JSONObject match = null;
            for (int i = 0; responses != null && i < responses.length() && match == null; i++) {
                final JSONObject e = responses.optJSONObject(i);
                if (e == null || !mode.equals(e.optString("mode", "stylize"))) {
                    continue;
                }
                if ("stylize".equals(mode) && (!android.text.TextUtils.equals(slug, e.optString("tone", null)) || r.emojify != e.optBoolean("emojify", false))) {
                    continue;
                }
                match = e;
            }
            if (match == null) {
                Log.w(TAG, "composeMessageWithAI: no response for mode " + mode + " tone " + slug + " emojify " + r.emojify);
                return null;
            }
            final TLRPC.TL_composedMessageWithAI res = new TLRPC.TL_composedMessageWithAI();
            res.result_text = text(match, false);
            if ("fix".equals(mode) && match.optJSONArray("diff") != null) {
                res.diff_text = text(match, true);
                res.flags |= 1;
            }
            lastDelayMs = PromoDemo.scaledDuration(match.optLong("latencyMs", 500));
            PromoDemoAiStream.plan(match, mode, res); // stage 2 (DECISIONS 43): partial answers of a "stream" entry, posted by PromoDemoAiStream.deliver
            PromoDemoScript.log(PromoDemoScript.obj("event", "compose answered", "mode", mode, "tone", slug, "emojify", r.emojify, "latencyMs", match.optLong("latencyMs", 500)));
            return res;
        }
        return null;
    }

    /** The response's text with its custom emoji (and, for the diff, the diff marks over the corrected words). */
    private static TLRPC.TL_textWithEntities text(JSONObject e, boolean diff) {
        final TLRPC.TL_textWithEntities t = new TLRPC.TL_textWithEntities();
        t.text = e.optString("text", "");
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        final JSONArray entities = e.optJSONArray("entities");
        for (int i = 0; entities != null && i < entities.length(); i++) {
            final JSONObject en = entities.optJSONObject(i);
            if (en == null || !"customEmoji".equals(en.optString("type"))) {
                continue;
            }
            final int offset = en.optInt("offset"), length = en.optInt("length", 2);
            final String alt = offset >= 0 && offset + length <= t.text.length() ? t.text.substring(offset, offset + length) : "✨";
            final TLRPC.Document doc = seeder != null ? seeder.customEmoji(en.optString("name", null), alt) : null;
            if (doc == null) {
                continue;
            }
            final TLRPC.TL_messageEntityCustomEmoji ce = new TLRPC.TL_messageEntityCustomEmoji();
            ce.offset = offset;
            ce.length = length;
            ce.document_id = doc.id;
            ce.document = doc;
            t.entities.add(ce);
        }
        final JSONArray marks = diff ? e.optJSONArray("diff") : null;
        for (int i = 0; marks != null && i < marks.length(); i++) {
            final JSONObject m = marks.optJSONObject(i);
            if (m == null) {
                continue;
            }
            final TLRPC.MessageEntity me;
            if ("insert".equals(m.optString("type"))) {
                me = new TLRPC.TL_messageEntityDiffInsert();
            } else {
                final TLRPC.TL_messageEntityDiffReplace rep = new TLRPC.TL_messageEntityDiffReplace();
                rep.old_text = m.optString("old", "");
                me = rep;
            }
            me.offset = m.optInt("offset");
            me.length = m.optInt("length");
            t.entities.add(me);
        }
        return t;
    }
}
