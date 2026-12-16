package org.telegram.messenger.promodemo;

import android.util.Log;

import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.MessageObject;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.UserConfig;
import org.telegram.messenger.Utilities;
import org.telegram.tgnet.ConnectionsManager;
import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;

import java.util.HashMap;

/**
 * The voice_to_text clip (pipeline/clips/voice_to_text): transcription, activity and a reaction offline.
 *
 * <ul>
 * <li>messages.transcribeAudio is answered with the message's transcript after its own delay (clip seconds): a delivered
 * voice / round message registers {@code media.transcription} + {@code media.transcriptionDelay}
 * ({@link #register}); any other message (the recorded outgoing voice) takes profile
 * {@code "voiceToText": {"outgoingTranscription", "outgoingDelay"}}.</li>
 * <li>command {@code setActivity {peer, action: recordAudio | none}}: the contact's "recording a voice message..." in the
 * chat header (updateUserTyping, re-sent every 3 s real while on: the app expires an activity after a few seconds of
 * real time, and a slow-motion take lasts five times longer).</li>
 * <li>messages.getAvailableReactions: profile {@code "voiceToText": {"reaction": {"emoji", "static", "appear", "select",
 * "activate", "effect", "center"}}} (the designers' files); command {@code addReaction {emoji, from}} puts the contact's
 * unread reaction on the chat's newest outgoing message (updateMessageReactions): the app plays its effect.</li>
 * </ul>
 */
public final class PromoDemoVoice {
    private static final String TAG = PromoDemo.TAG;

    private PromoDemoVoice() {
    }

    private static final HashMap<Integer, Object[]> transcripts = new HashMap<>();
    /** The delay of the answer {@link #respond} just made, ms real (read by PromoDemo.handleRequest). */
    static long lastDelayMs;

    private static JSONObject config() {
        final PromoDemoProfile p = PromoDemo.getProfile();
        return p != null && p.raw != null ? p.raw.optJSONObject("voiceToText") : null;
    }

    /** A delivered voice / round message's transcript and its answer delay in clip seconds. */
    static void register(int messageId, String text, double delayS) {
        synchronized (transcripts) {
            transcripts.put(messageId, new Object[]{text, delayS});
        }
    }

    static TLObject respond(TLObject req) {
        if (req instanceof TLRPC.TL_messages_transcribeAudio) {
            final int id = ((TLRPC.TL_messages_transcribeAudio) req).msg_id;
            Object[] e;
            synchronized (transcripts) {
                e = transcripts.get(id);
            }
            final JSONObject c = config();
            if (e == null && c != null && c.has("outgoingTranscription")) {
                e = new Object[]{c.optString("outgoingTranscription"), c.optDouble("outgoingDelay", 1.0)};
            }
            if (e == null) {
                return null;
            }
            final TLRPC.TL_messages_transcribedAudio r = new TLRPC.TL_messages_transcribedAudio();
            r.transcription_id = 0x7e31_0000_0000_0000L + id;
            r.text = (String) e[0];
            r.pending = false;
            lastDelayMs = PromoDemo.scaledDuration((long) ((Double) e[1] * 1000));
            PromoDemoScript.log(PromoDemoScript.obj("event", "transcribe answered", "msg", id, "delayS", e[1]));
            return r;
        }
        if ((req instanceof TLRPC.TL_upload_saveFilePart || req instanceof TLRPC.TL_upload_saveBigFilePart) && config() != null) {
            // the recorded voice's upload: every part accepted, so the app goes on to messages.sendMedia (held and
            // confirmed by the script like a text send)
            lastDelayMs = 0;
            return new TLRPC.TL_boolTrue();
        }
        if (req instanceof TLRPC.TL_messages_getAvailableReactions) {
            final TLRPC.TL_messages_availableReactions r = availableReactions();
            if (r != null) {
                lastDelayMs = 0;
                return r;
            }
        }
        return null;
    }

    /** The recorded outgoing voice's duration (profile voiceToText.recordedDuration, s), 0 = the real one. */
    public static double recordedDurationS() {
        final JSONObject c = PromoDemo.isEnabled() ? config() : null;
        return c != null ? c.optDouble("recordedDuration", 0) : 0;
    }

    /** A full waveform for the recorded voice (the builder's own pattern). */
    public static byte[] recordedWaveform() {
        return PromoDemoMedia.waveform(7);
    }

    private static TLRPC.TL_messages_availableReactions reactions;

    private static synchronized TLRPC.TL_messages_availableReactions availableReactions() {
        if (reactions != null) {
            return reactions;
        }
        final JSONObject c = config();
        final JSONObject rc = c != null ? c.optJSONObject("reaction") : null;
        if (rc == null) {
            return profileReactions();
        }
        final TLRPC.TL_availableReaction a = new TLRPC.TL_availableReaction();
        a.reaction = rc.optString("emoji", "👍");
        a.title = rc.optString("title", "Thumbs Up");
        a.static_icon = doc(rc, "static", a.reaction);
        a.appear_animation = doc(rc, "appear", a.reaction);
        a.select_animation = doc(rc, "select", a.reaction);
        a.activate_animation = doc(rc, "activate", a.reaction);
        a.effect_animation = doc(rc, "effect", a.reaction);
        a.center_icon = doc(rc, "center", a.reaction);
        a.around_animation = doc(rc, "around", a.reaction);
        if (a.center_icon != null || a.around_animation != null) {
            a.flags |= 2;
        }
        if (a.static_icon == null || a.appear_animation == null || a.select_animation == null || a.activate_animation == null || a.effect_animation == null) {
            Log.w(TAG, "voiceToText.reaction: a file is missing");
            return null;
        }
        final TLRPC.TL_messages_availableReactions res = new TLRPC.TL_messages_availableReactions();
        res.hash = 0x7e32;
        res.reactions.add(a);
        Log.i(TAG, "available reactions: " + a.reaction);
        return reactions = res;
    }

    /**
     * translations: profile {@code "availableReactions": [{"emoji", "title", "path"}]} — one animation (TGS) per reaction
     * for every slot (static, appear, select, activate, effect, centre), so a seeded message's reaction pills have icons.
     */
    private static TLRPC.TL_messages_availableReactions profileReactions() {
        final PromoDemoProfile p = PromoDemo.getProfile();
        final org.json.JSONArray list = p != null && p.raw != null ? p.raw.optJSONArray("availableReactions") : null;
        if (list == null || list.length() == 0) {
            return null;
        }
        final TLRPC.TL_messages_availableReactions res = new TLRPC.TL_messages_availableReactions();
        res.hash = 0x7e33;
        for (int i = 0; i < list.length(); i++) {
            final JSONObject o = list.optJSONObject(i);
            if (o == null || !o.has("path")) {
                continue;
            }
            final JSONObject rc = new JSONObject();
            try {
                for (String key : new String[]{"static", "appear", "select", "activate", "effect", "center"}) {
                    rc.put(key, o.optString(key, o.optString("path")));
                }
            } catch (Exception ignore) {
            }
            final TLRPC.TL_availableReaction a = new TLRPC.TL_availableReaction();
            a.reaction = o.optString("emoji", "👍");
            a.title = o.optString("title", a.reaction);
            a.static_icon = doc(rc, "static", a.reaction);
            a.appear_animation = doc(rc, "appear", a.reaction);
            a.select_animation = doc(rc, "select", a.reaction);
            a.activate_animation = doc(rc, "activate", a.reaction);
            a.effect_animation = doc(rc, "effect", a.reaction);
            a.center_icon = doc(rc, "center", a.reaction);
            if (a.center_icon != null) {
                a.flags |= 2;
            }
            if (a.static_icon != null && a.appear_animation != null && a.select_animation != null && a.activate_animation != null && a.effect_animation != null) {
                res.reactions.add(a);
            }
        }
        if (res.reactions.isEmpty()) {
            return null;
        }
        Log.i(TAG, "available reactions (profile): " + res.reactions.size());
        return reactions = res;
    }

    private static TLRPC.Document doc(JSONObject rc, String key, String emoji) {
        final String path = rc.optString(key, null);
        if (path == null) {
            return null;
        }
        try {
            final JSONObject media = new JSONObject();
            media.put("type", "sticker");
            media.put("path", path);
            media.put("emoji", emoji);
            final TLRPC.MessageMedia m = PromoDemoMedia.build(PromoDemo.getProfile(), media, ConnectionsManager.getInstance(UserConfig.selectedAccount).getCurrentTime());
            if (m == null || m.document == null) {
                return null;
            }
            // no path thumb: the reaction button draws the static icon's vector thumb as its placeholder, and the
            // builder's tiny stand-in path unbalanced the canvas (a crash: "Underflow in restore"); an empty size draws nothing
            m.document.thumbs.clear();
            final TLRPC.TL_photoSizeEmpty empty = new TLRPC.TL_photoSizeEmpty();
            empty.type = "s";
            m.document.thumbs.add(empty);
            return m.document;
        } catch (Exception e) {
            Log.e(TAG, "reaction " + key, e);
            return null;
        }
    }

    private static Runnable activityRepeat;

    /** Command setActivity {peer, action: recordAudio | none} (from the script thread). */
    static void setActivity(JSONObject params) {
        final String peer = params != null ? params.optString("peer", null) : null;
        final long uid = peer != null ? PromoDemoScript.dialogId(peer) : 0;
        if (uid <= 0) {
            throw new PromoDemoTargets.NotFound("setActivity needs params.peer (a seeded user)");
        }
        final boolean on = "recordAudio".equals(params.optString("action", "none"));
        AndroidUtilities.runOnUIThread(() -> {
            if (activityRepeat != null) {
                AndroidUtilities.cancelRunOnUIThread(activityRepeat);
                activityRepeat = null;
            }
            final Runnable send = new Runnable() {
                @Override
                public void run() {
                    final org.telegram.tgnet.tl.TL_update.TL_updateUserTyping u = new org.telegram.tgnet.tl.TL_update.TL_updateUserTyping();
                    u.user_id = uid;
                    u.action = on ? new TLRPC.TL_sendMessageRecordAudioAction() : new TLRPC.TL_sendMessageCancelAction();
                    final TLRPC.TL_updateShort s = new TLRPC.TL_updateShort();
                    s.update = u;
                    s.date = ConnectionsManager.getInstance(UserConfig.selectedAccount).getCurrentTime();
                    Utilities.stageQueue.postRunnable(() -> MessagesController.getInstance(UserConfig.selectedAccount).processUpdates(s, false));
                    if (on && activityRepeat == this) {
                        AndroidUtilities.runOnUIThread(this, 3000);
                    }
                }
            };
            if (on) {
                activityRepeat = send;
            }
            send.run();
        });
        PromoDemoScript.log(PromoDemoScript.obj("event", "activity", "peer", peer, "on", on));
    }

    /** Command addReaction {emoji, from}: the contact's unread reaction on the chat's newest outgoing message. */
    static void addReaction(JSONObject params) {
        final String from = params != null ? params.optString("from", null) : null;
        final long uid = from != null ? PromoDemoScript.dialogId(from) : 0;
        if (uid <= 0) {
            throw new PromoDemoTargets.NotFound("addReaction needs params.from (a seeded user)");
        }
        final String emoji = params.optString("emoji", "👍");
        final MessageObject target = PromoDemoScript.ui(() -> {
            final org.telegram.ui.ChatActivity chat = PromoDemoTargets.chat();
            if (chat == null) {
                throw new PromoDemoTargets.NotFound("addReaction: no chat open");
            }
            for (MessageObject m : chat.messages) {
                if (m != null && m.isOut() && m.getId() > 0 && !(m.messageOwner instanceof TLRPC.TL_messageService)) {
                    return m;
                }
            }
            throw new PromoDemoTargets.NotFound("addReaction: no outgoing message");
        });
        final TLRPC.TL_reactionEmoji reaction = new TLRPC.TL_reactionEmoji();
        reaction.emoticon = emoji;
        final TLRPC.TL_messageReactions mr = new TLRPC.TL_messageReactions();
        final TLRPC.TL_reactionCount count = new TLRPC.TL_reactionCount();
        count.reaction = reaction;
        count.count = 1;
        mr.results.add(count);
        final TLRPC.TL_messagePeerReaction recent = new TLRPC.TL_messagePeerReaction();
        final TLRPC.TL_peerUser peer = new TLRPC.TL_peerUser();
        peer.user_id = uid;
        recent.peer_id = peer;
        recent.reaction = reaction;
        recent.unread = params.optBoolean("unread", true); // unread: the app plays the reaction effect
        recent.date = ConnectionsManager.getInstance(UserConfig.selectedAccount).getCurrentTime();
        if (params.optBoolean("avatars", true)) { // the chip's mini avatar of the reactor (recent_reactions)
            mr.recent_reactions.add(recent);
            mr.flags |= 2;
        }
        mr.can_see_list = true;
        mr.flags |= 4;
        final org.telegram.tgnet.tl.TL_update.TL_updateMessageReactions u = new org.telegram.tgnet.tl.TL_update.TL_updateMessageReactions();
        u.peer = target.messageOwner.peer_id;
        u.msg_id = target.getId();
        u.reactions = mr;
        final TLRPC.TL_updates updates = new TLRPC.TL_updates();
        updates.updates.add(u);
        updates.date = recent.date;
        final TLRPC.User user = MessagesController.getInstance(UserConfig.selectedAccount).getUser(uid);
        if (user != null) {
            updates.users.add(user);
        }
        Utilities.stageQueue.postRunnable(() -> MessagesController.getInstance(UserConfig.selectedAccount).processUpdates(updates, false));
        // the app plays an unread reaction's effect only while the chat's unread-reactions counter is positive (the
        // server's count, never raised by a local update): the effect started here, as the chat would ("long" = the
        // full-screen effect_animation, "short" = the around animation), params.effectDelay clip s after the chip
        final String effect = params.optString("effect", "long");
        if (!"none".equals(effect)) {
            final long delay = PromoDemo.scaledDuration((long) (params.optDouble("effectDelay", 0.15) * 1000));
            AndroidUtilities.runOnUIThread(() -> {
                final org.telegram.ui.ChatActivity chat = PromoDemoTargets.chat();
                final org.telegram.ui.Cells.ChatMessageCell cell = chat != null ? PromoDemoTargets.cellOf(chat, target) : null;
                if (cell == null) {
                    PromoDemoScript.log(PromoDemoScript.obj("event", "reaction effect", "error", "the message is not on screen"));
                    return;
                }
                org.telegram.ui.Components.Reactions.ReactionsEffectOverlay.show(chat, null, cell, null, 0, 0,
                        org.telegram.ui.Components.Reactions.ReactionsLayoutInBubble.VisibleReaction.fromEmojicon(emoji), UserConfig.selectedAccount,
                        "short".equals(effect) ? org.telegram.ui.Components.Reactions.ReactionsEffectOverlay.SHORT_ANIMATION : org.telegram.ui.Components.Reactions.ReactionsEffectOverlay.LONG_ANIMATION);
                org.telegram.ui.Components.Reactions.ReactionsEffectOverlay.startAnimation();
                cell.markReactionsAsRead();
                PromoDemoScript.log(PromoDemoScript.obj("event", "reaction effect", "type", effect));
            }, delay);
        }
        PromoDemoScript.log(PromoDemoScript.obj("event", "reaction", "msg", target.getId(), "emoji", emoji, "from", from));
    }
}
