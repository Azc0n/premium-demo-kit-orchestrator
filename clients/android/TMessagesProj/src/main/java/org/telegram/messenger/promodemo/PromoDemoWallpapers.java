package org.telegram.messenger.promodemo;

import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;
import org.telegram.tgnet.tl.TL_account;

import java.util.ArrayList;

/**
 * The wallpapers clip (pipeline/clips/wallpapers). Profile {@code "chatThemes": [{"emoticon", "title", "accent",
 * "messageColors", "colors", "intensity", "rotation", "night": {…}}]} (the iOS profile's format, colours "rrggbb") with
 * {@code "themePattern": "<svg>"} become the chat themes the "Select theme" sheet lists (account.getChatThemes answered
 * offline; the gift themes answered empty, else the carousel waits forever); a contact's {@code "chatTheme": "<emoticon>"}
 * is its chat's theme at launch.
 */
public final class PromoDemoWallpapers {

    /** Built by the seeder (PromoDemoSeeder.seedChatThemes). */
    static final ArrayList<TLRPC.TL_theme> themes = new ArrayList<>();

    private PromoDemoWallpapers() {
    }

    /** The answer's delay (real ms) for PromoDemo.handleRequest; -1 = its default. */
    static long lastDelayMs = -1;
    private static TLRPC.TL_wallPaper uploaded;

    private static org.json.JSONObject config() {
        final PromoDemoProfile p = PromoDemo.getProfile();
        return PromoDemo.isEnabled() && p != null && p.raw != null ? p.raw.optJSONObject("wallpaperUpload") : null;
    }

    /**
     * Profile {@code "wallpaperUpload": {"partMs": 200}}: a chat wallpaper's upload answered offline — each file part
     * after partMs (clip ms; the progress digits roll), account.uploadWallPaper with a wallpaper of the photo,
     * messages.setChatWallPaper with the service message "You set a new wallpaper for … and you".
     */
    private static TLObject respondUpload(TLObject req) {
        final org.json.JSONObject cfg = config();
        if (cfg == null) {
            return null;
        }
        if (req instanceof TLRPC.TL_upload_saveFilePart || req instanceof TLRPC.TL_upload_saveBigFilePart) {
            // stage 2 (DECISIONS 56): with "progressMs" every part is answered when the scripted roll ends (driveUpload)
            final long driven = driveUpload(cfg);
            lastDelayMs = driven >= 0 ? driven : PromoDemo.scaledDuration(cfg.optLong("partMs", 200));
            return new TLRPC.TL_boolTrue();
        }
        if (req instanceof TL_account.uploadWallPaper) {
            final TL_account.uploadWallPaper up = (TL_account.uploadWallPaper) req;
            final TLRPC.TL_document doc = new TLRPC.TL_document();
            doc.id = 0x7e32_0000_0000L + (System.currentTimeMillis() % 100000);
            doc.access_hash = doc.id * 31 + 7;
            doc.file_reference = new byte[0];
            doc.date = (int) (System.currentTimeMillis() / 1000);
            doc.mime_type = up.mime_type != null ? up.mime_type : "image/jpeg";
            doc.size = 300_000;
            doc.dc_id = 2;
            final TLRPC.TL_documentAttributeFilename fn = new TLRPC.TL_documentAttributeFilename();
            fn.file_name = "wallpaper.jpg";
            doc.attributes.add(fn);
            final TLRPC.TL_wallPaper w = new TLRPC.TL_wallPaper();
            w.id = doc.id + 1;
            w.access_hash = doc.access_hash + 1;
            w.slug = "promodemo-upload-" + (doc.id % 100000);
            w.document = doc;
            w.settings = up.settings;
            if (w.settings != null) {
                w.flags |= 4;
            }
            uploaded = w;
            lastDelayMs = PromoDemo.scaledDuration(cfg.optLong("partMs", 200));
            return w;
        }
        if (req instanceof TLRPC.TL_messages_setChatWallPaper) {
            final TLRPC.TL_messages_setChatWallPaper set = (TLRPC.TL_messages_setChatWallPaper) req;
            final PromoDemoSeeder seeder = PromoDemo.getSeeder();
            if (seeder == null || !(set.peer instanceof TLRPC.TL_inputPeerUser)) {
                return null;
            }
            final long userId = ((TLRPC.TL_inputPeerUser) set.peer).user_id;
            final TLRPC.TL_messageService m = new TLRPC.TL_messageService();
            m.id = seeder.allocateMessageId();
            m.out = true;
            m.date = (int) (System.currentTimeMillis() / 1000);
            final TLRPC.TL_peerUser to = new TLRPC.TL_peerUser();
            to.user_id = userId;
            m.peer_id = to;
            final TLRPC.TL_peerUser from = new TLRPC.TL_peerUser();
            from.user_id = org.telegram.messenger.UserConfig.getInstance(org.telegram.messenger.UserConfig.selectedAccount).getClientUserId();
            m.from_id = from;
            m.flags |= 256;
            final TLRPC.TL_messageActionSetChatWallPaper action = new TLRPC.TL_messageActionSetChatWallPaper();
            action.wallpaper = uploaded;
            action.for_both = set.for_both;
            m.action = action;
            final TLRPC.TL_updates updates = new TLRPC.TL_updates();
            updates.date = m.date;
            final org.telegram.tgnet.tl.TL_update.TL_updateNewMessage u = new org.telegram.tgnet.tl.TL_update.TL_updateNewMessage();
            u.message = m;
            u.pts = org.telegram.messenger.MessagesStorage.getInstance(org.telegram.messenger.UserConfig.selectedAccount).getLastPtsValue() + 1;
            u.pts_count = 1;
            updates.updates.add(u);
            // the reset (deleteSent) and the warm-up reset delete it again
            PromoDemoScript.rememberSentIds(userId, java.util.Collections.singletonList(m.id));
            lastDelayMs = PromoDemo.scaledDuration(cfg.optLong("partMs", 200));
            return updates;
        }
        return null;
    }

    static TLObject respond(TLObject req) {
        lastDelayMs = -1;
        final TLObject upload = respondUpload(req);
        if (upload != null) {
            return upload;
        }
        if (req instanceof TL_account.getChatThemes && !themes.isEmpty()) {
            final TL_account.TL_themes res = new TL_account.TL_themes();
            res.hash = 0x7e31;
            res.themes.addAll(themes);
            return res;
        }
        if (req instanceof TL_account.Tl_getUniqueGiftChatThemes && !themes.isEmpty()) {
            final TL_account.Tl_chatThemes res = new TL_account.Tl_chatThemes();
            res.themes = new ArrayList<>();
            res.chats = new ArrayList<>();
            res.users = new ArrayList<>();
            return res;
        }
        if (req instanceof TLRPC.TL_messages_getStickerSet && ((TLRPC.TL_messages_getStickerSet) req).stickerset instanceof TLRPC.TL_inputStickerSetShortName
                && "EmojiAnimations".equals(((TLRPC.TL_inputStickerSetShortName) ((TLRPC.TL_messages_getStickerSet) req).stickerset).short_name)) {
            return effectSet();
        }
        return null;
    }

    private static TLRPC.TL_messages_stickerSet effects;

    /** Profile {@code "emojiEffects": {"❤️‍🔥": "<effect tgs>"}}: the EmojiAnimations set (a lone emoji's full-screen effect). */
    private static synchronized TLRPC.TL_messages_stickerSet effectSet() {
        if (effects != null) {
            return effects;
        }
        final PromoDemoProfile profile = PromoDemo.getProfile();
        final org.json.JSONObject map = PromoDemo.isEnabled() && profile != null && profile.raw != null ? profile.raw.optJSONObject("emojiEffects") : null;
        if (map == null) {
            return null;
        }
        final TLRPC.TL_messages_stickerSet res = new TLRPC.TL_messages_stickerSet();
        final TLRPC.TL_stickerSet set = new TLRPC.TL_stickerSet();
        set.id = 0x7e60_0000_0000_0002L;
        set.access_hash = set.id * 31L + 5L;
        set.title = "Emoji Animations";
        set.short_name = "EmojiAnimations";
        res.set = set;
        final java.util.Iterator<String> keys = map.keys();
        while (keys.hasNext()) {
            final String emoji = keys.next();
            try {
                final org.json.JSONObject media = new org.json.JSONObject();
                media.put("type", "sticker");
                media.put("path", map.optString(emoji));
                media.put("emoji", emoji);
                media.put("set", "EmojiAnimations");
                final TLRPC.MessageMedia built = PromoDemoMedia.build(profile, media, (int) (System.currentTimeMillis() / 1000));
                if (built == null || built.document == null) {
                    continue;
                }
                res.documents.add(built.document);
                final TLRPC.TL_stickerPack pack = new TLRPC.TL_stickerPack();
                pack.emoticon = emoji.replace("\uFE0F", "");
                pack.documents.add(built.document.id);
                res.packs.add(pack);
            } catch (Exception e) {
                android.util.Log.e(PromoDemo.TAG, "emoji effect " + emoji, e);
            }
        }
        set.count = res.documents.size();
        return effects = res;
    }

    /** {@code resetWallpaperChat {peer}}: the chat's own wallpaper removed again (the theme's shows). */
    static void resetChat(long dialogId) {
        resetChat(dialogId, null);
    }

    // ---------------------------------------------------------------- stage 2 (DECISIONS 56)

    /**
     * {@code resetWallpaperChat {peer, fadeMs}}: the chat's own wallpaper removed again (the theme's shows). Stage 2:
     * with {@code fadeMs} (clip ms) the chat background cross-fades back on the demo clock — the app's own 200 ms
     * cross-fade runs on real time, ~2 frames of a 5x take, so stage 1 swapped the photo for the green theme in one
     * cut (f842); the old clip dissolved the wallpaper over ~15 frames (f855-f869). The scripted upload roll ends.
     */
    static void resetChat(long dialogId, org.json.JSONObject params) {
        final double fade = params != null ? params.optDouble("fadeMs", 0) : 0;
        if (fade > 0) {
            bgFadeMs = (float) fade;
        }
        driveStart = 0;
        org.telegram.messenger.AndroidUtilities.runOnUIThread(() ->
                org.telegram.messenger.ChatThemeController.getInstance(org.telegram.messenger.UserConfig.selectedAccount).clearWallpaper(dialogId, true));
    }

    /** Uptime (real ms) the scripted upload roll started; 0 = none. Written last: readers that see it see the rest. */
    private static volatile long driveStart;
    private static volatile long driveDelayMs, driveDurationMs;
    private static volatile android.view.animation.Interpolator driveCurve;

    /**
     * Profile {@code "wallpaperUpload": {"progressMs": 700, "progressDelayMs": 0, "progressCurve": [x1, y1, x2, y2]}}:
     * the service message's "Setting new wallpaper… N%" rolls from 0 to 100 % over progressMs clip ms (after
     * progressDelayMs) on that cubic bezier ({@link #shownUploadProgress}, read by ChatActionCell). The photo's file
     * parts (2-3 of 128 KB, all requested at once — so stage 1's per-part delay moved the progress 0 → 100 % in one
     * step, under the dark flash) are all answered when the roll ends; uploadWallPaper and setChatWallPaper then follow
     * after partMs each. Without progressMs: the stage-1 behaviour.
     *
     * @return the part's answer delay in real ms, or -1 when the profile has no roll
     */
    private static long driveUpload(org.json.JSONObject cfg) {
        final long progressMs = cfg.optLong("progressMs", 0);
        if (progressMs <= 0) {
            return -1;
        }
        final long now = android.os.SystemClock.uptimeMillis();
        if (driveStart == 0) {
            driveDelayMs = PromoDemo.scaledDuration(cfg.optLong("progressDelayMs", 0));
            driveDurationMs = PromoDemo.scaledDuration(progressMs);
            final org.json.JSONArray curve = cfg.optJSONArray("progressCurve");
            driveCurve = curve != null && curve.length() == 4
                    ? new org.telegram.ui.Components.CubicBezierInterpolator(curve.optDouble(0), curve.optDouble(1), curve.optDouble(2), curve.optDouble(3))
                    : new android.view.animation.LinearInterpolator();
            driveStart = now;
            if (cfg.optBoolean("holdUntilDone", false)) {
                // stage 3 (Q23): the photo replaces the old wallpaper at 100 % with a cross-fade of fadeMs clip ms
                bgFadeMs = (float) cfg.optDouble("fadeMs", 250);
            }
            PromoDemoScript.log(PromoDemoScript.obj("event", "wallpaperUpload roll", "progressMs", progressMs, "uptime", now));
        }
        return Math.max(0, driveStart + driveDelayMs + driveDurationMs - now);
    }

    /**
     * The progress the chat wallpaper's service message shows (ChatActionCell.getUploadingInfoProgress): the scripted
     * roll while it runs (0 … 0.999 — the cell turns to "You set a new wallpaper…" only at exactly 1), then 1;
     * otherwise the real upload's.
     */
    public static float shownUploadProgress(float real) {
        final long start = driveStart;
        if (start == 0 || !PromoDemo.isEnabled()) {
            return real;
        }
        final long t = android.os.SystemClock.uptimeMillis() - start - driveDelayMs;
        if (t >= driveDurationMs) {
            return 1f;
        }
        if (t <= 0) {
            return 0f;
        }
        return Math.min(0.999f, driveCurve.getInterpolation(t / (float) driveDurationMs));
    }

    /** Clip ms of the chat background's cross-fade on the demo clock (resetWallpaperChat {fadeMs}); 0 = the app's own. */
    private static volatile float bgFadeMs;

    /**
     * SizeNotifierFrameLayout's background cross-fade length in real ms: the app's own {@code productMs} unless this
     * clip's reset armed the demo clock's (then the wallpaper dissolves over fadeMs of clip time).
     */
    /** stage 3 (Q23): profile wallpaperUpload.holdUntilDone — the preview's Apply does not set the photo at once. */
    public static boolean holdWallpaperUntilUploaded() {
        if (!PromoDemo.isEnabled() || PromoDemo.getProfile() == null || PromoDemo.getProfile().raw == null) {
            return false;
        }
        final org.json.JSONObject cfg = PromoDemo.getProfile().raw.optJSONObject("wallpaperUpload");
        return cfg != null && cfg.optBoolean("holdUntilDone", false);
    }

    public static float backgroundFadeMs(float productMs) {
        final float ms = bgFadeMs;
        return ms > 0 && PromoDemo.isEnabled() ? PromoDemo.scaledDuration((long) ms) : productMs;
    }

    /**
     * The wallpaper preview's look as a picture on top of its own content, which fades out with the preview's sheet:
     * the chat under it returns to its day colours at once while the preview still shows its night look
     * (ChatThemeBottomSheet.promoDemoCloseForApply). A copy of what the preview's window shows now (PixelCopy), else a
     * software draw of the content. On the UI thread.
     */
    public static void coverPreview(org.telegram.ui.ThemePreviewActivity preview) {
        final android.view.View content = preview != null ? preview.getFragmentView() : null;
        if (!(content instanceof android.view.ViewGroup) || content.getWidth() <= 0 || content.getHeight() <= 0) {
            return;
        }
        android.graphics.Bitmap shot = null;
        final android.view.Window window = preview.getParentLayout() != null ? preview.getParentLayout().getWindow() : null;
        if (window != null && android.os.Build.VERSION.SDK_INT >= 26) {
            final android.graphics.Bitmap full = org.telegram.messenger.AndroidUtilities.getBitmapFromWindow(window);
            if (full != null) {
                final int[] at = new int[2];
                content.getLocationInWindow(at);
                if (at[0] >= 0 && at[1] >= 0 && at[0] + content.getWidth() <= full.getWidth() && at[1] + content.getHeight() <= full.getHeight()) {
                    shot = android.graphics.Bitmap.createBitmap(full, at[0], at[1], content.getWidth(), content.getHeight());
                }
                if (shot != full) {
                    full.recycle();
                }
            }
        }
        final boolean copied = shot != null;
        if (shot == null) {
            shot = org.telegram.messenger.AndroidUtilities.snapshotView(content);
        }
        final android.widget.ImageView cover = new android.widget.ImageView(content.getContext());
        cover.setImageBitmap(shot);
        cover.setScaleType(android.widget.ImageView.ScaleType.FIT_XY);
        ((android.view.ViewGroup) content).addView(cover, new android.widget.FrameLayout.LayoutParams(
                android.view.ViewGroup.LayoutParams.MATCH_PARENT, android.view.ViewGroup.LayoutParams.MATCH_PARENT));
        PromoDemoScript.log(PromoDemoScript.obj("event", "wallpaper preview covered", "pixelCopy", copied, "w", content.getWidth(), "h", content.getHeight()));
    }

    /** Window y (px) of the open chat's message cells at the start (command wallpaperMark), by message id. */
    private static final java.util.HashMap<Integer, Integer> startTops = new java.util.HashMap<>();

    /**
     * Command {@code wallpaperMark} (t 0): the open chat's message cells' window y by message id, for the reset's
     * scroll back; also clears this class's stage-2 state of an earlier run (the warm-up). On the UI thread.
     */
    static Integer markStart() {
        bgFadeMs = 0;
        driveStart = 0;
        startTops.clear();
        final org.telegram.ui.ChatActivity chat = PromoDemoTargets.chat();
        final androidx.recyclerview.widget.RecyclerView list = chat != null ? chat.getChatListView() : null;
        if (list == null) {
            throw new PromoDemoTargets.NotFound("wallpaperMark: no chat is open");
        }
        final int[] loc = new int[2];
        for (int i = 0; i < list.getChildCount(); i++) {
            final android.view.View child = list.getChildAt(i);
            if (child instanceof org.telegram.ui.Cells.ChatMessageCell && ((org.telegram.ui.Cells.ChatMessageCell) child).getMessageObject() != null) {
                child.getLocationInWindow(loc);
                startTops.put(((org.telegram.ui.Cells.ChatMessageCell) child).getMessageObject().getId(), loc[1]);
            }
        }
        PromoDemoScript.log(PromoDemoScript.obj("event", "wallpaperMark tops", "tops", startTops.toString()));
        return startTops.size();
    }

    /**
     * Command {@code wallpaperScrollBack {duration, curve?}} (the reset, DECISIONS 56 / 4): the chat list scrolls with
     * its own smooth scroll until the marked cells stand where they stood at t 0 — the old clip's rewind (f842-f864, 22
     * frames, most of the way in the first five: the RecyclerView's quintic ease-out, the default without a curve).
     * The session's rows (the service message, the ❤️‍🔥) leave below the list's clip line (script listClipBottom);
     * deleteSent removes them unseen once the scroll has ended. The lowest marked cell that is laid out decides the
     * distance. On the UI thread.
     *
     * @return the scroll in px (negative: the content moves down)
     */
    static Integer scrollBack(org.json.JSONObject params) {
        final org.telegram.ui.ChatActivity chat = PromoDemoTargets.chat();
        final androidx.recyclerview.widget.RecyclerView list = chat != null ? chat.getChatListView() : null;
        if (list == null) {
            throw new PromoDemoTargets.NotFound("wallpaperScrollBack: no chat is open");
        }
        final int[] loc = new int[2];
        int bestStart = Integer.MIN_VALUE;
        int bestId = 0;
        Integer dy = null;
        for (int i = 0; i < list.getChildCount(); i++) {
            final android.view.View child = list.getChildAt(i);
            if (!(child instanceof org.telegram.ui.Cells.ChatMessageCell) || ((org.telegram.ui.Cells.ChatMessageCell) child).getMessageObject() == null) {
                continue;
            }
            final Integer start = startTops.get(((org.telegram.ui.Cells.ChatMessageCell) child).getMessageObject().getId());
            if (start == null || start < bestStart) {
                continue;
            }
            child.getLocationInWindow(loc);
            bestStart = start;
            bestId = ((org.telegram.ui.Cells.ChatMessageCell) child).getMessageObject().getId();
            dy = loc[1] - start;
        }
        if (dy == null) {
            throw new PromoDemoTargets.NotFound("wallpaperScrollBack: none of the " + startTops.size() + " cells marked at t 0 is laid out (wallpaperMark missing?)");
        }
        final int ms = (int) Math.round((params != null ? params.optDouble("duration", 0.367) : 0.367) * 1000);
        final org.json.JSONArray curve = params != null ? params.optJSONArray("curve") : null;
        final android.view.animation.Interpolator interpolator = curve != null && curve.length() == 4
                ? new org.telegram.ui.Components.CubicBezierInterpolator(curve.optDouble(0), curve.optDouble(1), curve.optDouble(2), curve.optDouble(3))
                : null; // RecyclerView's quintic ease-out
        if (dy != 0) {
            list.smoothScrollBy(0, dy, ms, interpolator); // clip ms: the demo's ViewFlinger scales the duration
        }
        PromoDemoScript.log(PromoDemoScript.obj("event", "wallpaperScrollBack by", "message", bestId, "startY", bestStart, "dyPx", dy, "ms", ms));
        return dy;
    }
}
