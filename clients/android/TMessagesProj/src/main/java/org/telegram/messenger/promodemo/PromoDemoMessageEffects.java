package org.telegram.messenger.promodemo;

import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.messenger.FileLoader;
import org.telegram.messenger.UserConfig;
import org.telegram.tgnet.ConnectionsManager;
import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.zip.GZIPInputStream;

/**
 * The effects clip (pipeline/clips/effects): message effects offline. Profile section
 * {@code "messageEffects": {"manifest": "assets/effects.json"}}, the manifest (shared with iOS):
 * <pre>
 * {"emoji":    [{"id": 2120220673, "emoticon": "👍", "icon": "assets/emoji/01/icon.tgs", "effect": "assets/emoji/01/effect.tgs"}],
 *  "stickers": [{"id": 2120286209, "emoticon": "👿", "sticker": "assets/stickers/01/sticker.tgs",
 *                "effect": "assets/stickers/01/effect.tgs", "premium": true}]}
 * </pre>
 * <ul>
 * <li>{@code messages.getAvailableEffects} → every effect in the manifest's order: an emoji effect = its icon as
 * {@code effect_sticker_id} (the bar's and the grid's cell) + the full-screen TGS as {@code effect_animation_id}; a
 * sticker effect = the sticker document as {@code effect_sticker_id} with its effect as the premium sticker's video
 * size "f" (no {@code effect_animation_id}: that is what puts it under "Message Effects"). Every file is staged
 * un-gzipped where the loaders look: a document as PromoDemoMedia stages a sticker, the video size "f" under its
 * location's name ({@code -<document id>_1102.tgs}) in the cache and images dirs. An unresolved file would keep an
 * effect "loading" forever (the preview's Send spins, EmojiAnimationsOverlay.isIdle() stays false).</li>
 * <li>{@link #effectId}: an arrival's {@code "effect"} ("❤️" = the first emoji effect with that emoticon,
 * "sticker:7" = the 8th sticker effect, or a numeric id).</li>
 * </ul>
 * The indicator beside a message's time draws the emoticon (no static icon document).
 */
public final class PromoDemoMessageEffects {

    private static final String TAG = PromoDemo.TAG;

    private PromoDemoMessageEffects() {
    }

    private static TLRPC.TL_messages_availableEffects effects;
    private static JSONObject manifest;

    /** The effects clip's profile is loaded (its demo-only tweaks apply only then). */
    public static boolean active() {
        return PromoDemo.isEnabled() && config() != null;
    }

    private static JSONObject config() {
        final PromoDemoProfile p = PromoDemo.getProfile();
        return p != null && p.raw != null ? p.raw.optJSONObject("messageEffects") : null;
    }

    static TLObject respond(TLObject req) {
        if (req instanceof TLRPC.TL_messages_getAvailableEffects) {
            return available();
        }
        return null;
    }

    private static synchronized JSONObject manifest() {
        if (manifest != null) {
            return manifest;
        }
        final JSONObject c = config();
        final PromoDemoProfile p = PromoDemo.getProfile();
        if (c == null || p == null) {
            return null;
        }
        try {
            final File f = p.resolve(c.optString("manifest", "assets/effects.json"));
            manifest = new JSONObject(new String(readAll(new FileInputStream(f)), "UTF-8"));
        } catch (Exception e) {
            Log.e(TAG, "messageEffects: manifest", e);
        }
        return manifest;
    }

    /** The answer to messages.getAvailableEffects (built and staged once). */
    static synchronized TLRPC.TL_messages_availableEffects available() {
        if (effects != null) {
            return effects;
        }
        final JSONObject m = manifest();
        if (m == null) {
            return null;
        }
        final long t0 = android.os.SystemClock.uptimeMillis();
        final TLRPC.TL_messages_availableEffects res = new TLRPC.TL_messages_availableEffects();
        res.hash = 0x7e60;
        final JSONArray emoji = m.optJSONArray("emoji");
        for (int i = 0; emoji != null && i < emoji.length(); i++) {
            final JSONObject e = emoji.optJSONObject(i);
            final TLRPC.Document icon = e != null ? sticker(e.optString("icon"), e.optString("emoticon")) : null;
            final TLRPC.Document full = e != null ? sticker(e.optString("effect"), e.optString("emoticon")) : null;
            if (icon == null || full == null) {
                Log.w(TAG, "messageEffects: emoji effect " + i + " has a missing file");
                continue;
            }
            final TLRPC.TL_availableEffect a = new TLRPC.TL_availableEffect();
            a.id = e.optLong("id");
            a.emoticon = e.optString("emoticon");
            a.premium_required = e.optBoolean("premium", false);
            a.effect_sticker_id = icon.id;
            a.effect_animation_id = full.id;
            a.flags |= 2;
            res.effects.add(a);
            res.documents.add(icon);
            res.documents.add(full);
        }
        final JSONArray stickers = m.optJSONArray("stickers");
        for (int i = 0; stickers != null && i < stickers.length(); i++) {
            final JSONObject e = stickers.optJSONObject(i);
            final TLRPC.Document doc = e != null ? sticker(e.optString("sticker"), e.optString("emoticon")) : null;
            if (doc == null || !premiumAnimation(doc, e.optString("effect"))) {
                Log.w(TAG, "messageEffects: sticker effect " + i + " has a missing file");
                continue;
            }
            final TLRPC.TL_availableEffect a = new TLRPC.TL_availableEffect();
            a.id = e.optLong("id");
            a.emoticon = e.optString("emoticon");
            a.premium_required = e.optBoolean("premium", true);
            a.effect_sticker_id = doc.id;
            res.effects.add(a);
            res.documents.add(doc);
        }
        Log.i(TAG, "messageEffects: " + res.effects.size() + " effects, " + res.documents.size() + " documents staged in "
                + (android.os.SystemClock.uptimeMillis() - t0) + " ms");
        PromoDemoScript.log(PromoDemoScript.obj("event", "available effects", "effects", res.effects.size()));
        return effects = res;
    }

    /** A staged TGS document (PromoDemoMedia's sticker; no path thumb: the bar's cells drew it unbalanced, see PromoDemoVoice). */
    private static TLRPC.Document sticker(String path, String emoji) {
        if (path == null || path.isEmpty()) {
            return null;
        }
        try {
            final JSONObject media = new JSONObject();
            media.put("type", "sticker");
            media.put("path", path);
            media.put("emoji", emoji);
            media.put("set", "PromoDemoEffects");
            final TLRPC.MessageMedia mm = PromoDemoMedia.build(PromoDemo.getProfile(), media, ConnectionsManager.getInstance(UserConfig.selectedAccount).getCurrentTime());
            if (mm == null || mm.document == null) {
                return null;
            }
            mm.document.thumbs.clear();
            final TLRPC.TL_photoSizeEmpty empty = new TLRPC.TL_photoSizeEmpty();
            empty.type = "s";
            mm.document.thumbs.add(empty);
            return mm.document;
        } catch (Exception ex) {
            Log.e(TAG, "messageEffects: " + path, ex);
            return null;
        }
    }

    /**
     * The sticker's full-screen effect as its video size "f" (MessageObject.getPremiumStickerAnimation), the file named
     * as the image loader asks for it: the location VideoSize.TLdeserialize gives a document's size
     * ({@code volume -document id}, {@code local 1000 + 'f'}) + ".tgs", in the cache and images dirs.
     */
    private static boolean premiumAnimation(TLRPC.Document doc, String path) {
        final PromoDemoProfile p = PromoDemo.getProfile();
        final File src = path != null && !path.isEmpty() && p != null ? p.resolve(path) : null;
        if (src == null || !src.exists()) {
            return false;
        }
        try {
            final byte[] data = readMaybeGzip(src);
            final TLRPC.TL_videoSize vs = new TLRPC.TL_videoSize();
            vs.type = "f";
            vs.w = vs.h = 512;
            vs.size = data.length;
            final TLRPC.TL_fileLocationToBeDeprecated loc = new TLRPC.TL_fileLocationToBeDeprecated();
            loc.volume_id = -doc.id;
            loc.local_id = 1000 + 'f';
            vs.location = loc;
            doc.video_thumbs.add(vs);
            doc.flags |= 2;
            final String name = loc.volume_id + "_" + loc.local_id + ".tgs";
            for (int type : new int[]{FileLoader.MEDIA_DIR_CACHE, FileLoader.MEDIA_DIR_IMAGE}) {
                final File dir = FileLoader.getDirectory(type);
                if (dir != null) {
                    write(data, new File(dir, name));
                }
            }
            return true;
        } catch (IOException e) {
            Log.e(TAG, "messageEffects: " + path, e);
            return false;
        }
    }

    /** An arrival's effect: "❤️" (the first emoji effect with it), "sticker:&lt;n&gt;" (0-based) or a numeric id; 0 = none. */
    private static final java.util.ArrayList<org.telegram.ui.Components.AnimatedEmojiDrawable> pinnedIcons = new java.util.ArrayList<>();
    private static final org.telegram.ui.Components.AnimatedEmojiSpan.InvalidateHolder pinHolder = () -> { };

    /**
     * effects (stage 2, DECISIONS 46): script command pinEffectIcons — every effect's panel icon (the drawable the
     * effects window's grid takes from AnimatedEmojiDrawable's global cache: effect_sticker_id at CACHE_TYPE_ALERT_PREVIEW,
     * LARGE_50 for sticker effects) held attached from the lead, so it is decoded before the panel opens. Unheld, each
     * new window re-decoded ~56 animated icons one after another and the expanded panel stayed empty ~27 frames.
     * UI thread. Returns the number of icons held.
     */
    static int pinIcons() {
        final TLRPC.TL_messages_availableEffects effects = available();
        if (effects == null) {
            return 0;
        }
        int n = 0;
        for (TLRPC.TL_availableEffect e : effects.effects) {
            final boolean sticker = e.effect_animation_id == 0;
            final org.telegram.ui.Components.AnimatedEmojiDrawable d = org.telegram.ui.Components.AnimatedEmojiDrawable.make(UserConfig.selectedAccount,
                    sticker ? org.telegram.ui.Components.AnimatedEmojiDrawable.CACHE_TYPE_ALERT_PREVIEW_LARGE_50 : org.telegram.ui.Components.AnimatedEmojiDrawable.CACHE_TYPE_ALERT_PREVIEW,
                    e.effect_sticker_id);
            d.addView(pinHolder);
            if (!pinnedIcons.contains(d)) {
                pinnedIcons.add(d);
            }
            n++;
        }
        return n;
    }

    static long effectId(String spec) {
        if (spec == null || spec.isEmpty()) {
            return 0;
        }
        final JSONObject m = manifest();
        if (m == null) {
            return 0;
        }
        if (spec.startsWith("sticker:")) {
            final JSONArray s = m.optJSONArray("stickers");
            final JSONObject e = s != null ? s.optJSONObject(Integer.parseInt(spec.substring(8).trim())) : null;
            return e != null ? e.optLong("id") : 0;
        }
        if (spec.matches("\\d+")) {
            return Long.parseLong(spec);
        }
        final JSONArray emoji = m.optJSONArray("emoji");
        for (int i = 0; emoji != null && i < emoji.length(); i++) {
            final JSONObject e = emoji.optJSONObject(i);
            if (e != null && same(spec, e.optString("emoticon"))) {
                return e.optLong("id");
            }
        }
        Log.w(TAG, "messageEffects: no effect '" + spec + "'");
        return 0;
    }

    /**
     * Command playMessageEffect {message: "lastOutgoing" | "lastIncoming"}: the newest such message with an effect plays
     * it now, as the chat does when the message shows. The chat's own start for a message sent from the send preview
     * runs while the message has no server id yet (it is held until confirmSentMessages) and is not tried again.
     */
    static void play(JSONObject params) {
        final String which = params != null ? params.optString("message", "lastOutgoing") : "lastOutgoing";
        // wallpapers (stage 3, Q24): "lastIncomingEmoji" = the newest incoming lone animated emoji (❤️‍🔥): its full-screen
        // interaction effect, which 13.2 does not start when the bubble becomes visible during its own insert animation
        final boolean emoji = "lastIncomingEmoji".equals(which);
        final boolean incoming = emoji || "lastIncoming".equals(which);
        final long start = android.os.SystemClock.uptimeMillis();
        Object[] result = null;
        // the sent bubble's cell is laid out but transparent while the send preview's copy flies into it: taken as it
        // is (the effect is placed by the cell's position); retried while the list has not laid it out yet
        for (int attempt = 0; attempt < 40 && result == null; attempt++) {
            if (attempt > 0) {
                android.os.SystemClock.sleep(25);
            }
            result = PromoDemoScript.ui(() -> {
                final org.telegram.ui.ChatActivity chat = PromoDemoTargets.chat();
                if (chat == null || chat.emojiAnimationsOverlay == null) {
                    throw new PromoDemoTargets.NotFound("playMessageEffect: no chat open");
                }
                org.telegram.messenger.MessageObject target = null;
                for (org.telegram.messenger.MessageObject m : chat.messages) {
                    if (m != null && (emoji ? m.isAnimatedEmoji() : m.getEffect() != null) && m.isOut() != incoming) {
                        target = m;
                        break;
                    }
                }
                if (target == null) {
                    throw new PromoDemoTargets.NotFound("playMessageEffect: no " + (incoming ? "incoming" : "outgoing") + (emoji ? " lone animated emoji" : " message with an effect"));
                }
                final androidx.recyclerview.widget.RecyclerView list = chat.getChatListView();
                for (int i = 0; list != null && i < list.getChildCount(); i++) {
                    final android.view.View child = list.getChildAt(i);
                    if (child instanceof org.telegram.ui.Cells.ChatMessageCell && ((org.telegram.ui.Cells.ChatMessageCell) child).getMessageObject() != null
                            && ((org.telegram.ui.Cells.ChatMessageCell) child).getMessageObject().getId() == target.getId()) {
                        final org.telegram.ui.Cells.ChatMessageCell cell = (org.telegram.ui.Cells.ChatMessageCell) child;
                        cell.getMessageObject().messageOwner.premiumEffectWasPlayed = false;
                        final boolean shown = chat.emojiAnimationsOverlay.onTapItem(cell, chat, false);
                        return new Object[]{target.getId(), shown, cell.getAlpha()};
                    }
                }
                return null;
            });
        }
        if (result == null) {
            throw new PromoDemoTargets.NotFound("playMessageEffect: the message's cell is not in the list");
        }
        PromoDemoScript.log(PromoDemoScript.obj("event", "message effect", "msg", result[0], "shown", result[1], "cellAlpha", result[2], "waitMs", android.os.SystemClock.uptimeMillis() - start));
    }

    /** Emoji equal up to the variation selector (U+FE0F). */
    static boolean same(String a, String b) {
        return a != null && b != null && a.replace("️", "").equals(b.replace("️", ""));
    }

    private static byte[] readMaybeGzip(File f) throws IOException {
        final byte[] raw = readAll(new FileInputStream(f));
        if (raw.length > 2 && (raw[0] & 0xff) == 0x1f && (raw[1] & 0xff) == 0x8b) {
            return readAll(new GZIPInputStream(new java.io.ByteArrayInputStream(raw)));
        }
        return raw;
    }

    private static byte[] readAll(InputStream in) throws IOException {
        try {
            final ByteArrayOutputStream out = new ByteArrayOutputStream();
            final byte[] buf = new byte[65536];
            int n;
            while ((n = in.read(buf)) > 0) {
                out.write(buf, 0, n);
            }
            return out.toByteArray();
        } finally {
            in.close();
        }
    }

    private static void write(byte[] data, File dst) throws IOException {
        final File dir = dst.getParentFile();
        if (dir != null && !dir.exists()) {
            //noinspection ResultOfMethodCallIgnored
            dir.mkdirs();
        }
        try (FileOutputStream out = new FileOutputStream(dst)) {
            out.write(data);
        }
    }
}
