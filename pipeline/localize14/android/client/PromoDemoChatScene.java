package org.telegram.messenger.promodemo;

import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.drawable.BitmapDrawable;
import android.graphics.drawable.Drawable;
import android.util.Log;
import android.view.View;
import android.view.animation.AnimationUtils;
import android.view.animation.Interpolator;

import androidx.recyclerview.widget.RecyclerView;

import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.ApplicationLoader;
import org.telegram.messenger.MessageObject;
import org.telegram.ui.Cells.ChatMessageCell;
import org.telegram.ui.ChatActivity;

import java.util.HashMap;
import java.util.HashSet;

/**
 * Review 17 additions for the chat scenes. Every switch is read from the profile or a beat, so a take without them
 * keeps the product's behaviour.
 */
public final class PromoDemoChatScene {
    private static final String TAG = PromoDemo.TAG;

    private PromoDemoChatScene() {
    }

    private static JSONObject raw() {
        final PromoDemoProfile p = PromoDemo.isEnabled() ? PromoDemo.getProfile() : null;
        return p != null ? p.raw : null;
    }

    private static boolean flag(String name) {
        final JSONObject raw = raw();
        return raw != null && raw.optBoolean(name, false);
    }

    // ---------------------------------------------------------------- scrolling

    /**
     * Poses of a scripted scroll on the 60 Hz clip grid. A slowed take redraws the list several times per clip frame;
     * with a free-running clock the recorder samples it anywhere inside a step, and the speed flutters. Held on the
     * grid, each clip frame has exactly one position, so nothing has to be registered afterwards.
     */
    static Interpolator onClipGrid(Interpolator curve, double start, double duration) {
        final double first = Math.round(start * 60.0), count = Math.max(1, Math.round(duration * 60.0));
        return t -> {
            final double tick = Math.floor((AnimationUtils.currentAnimationTimeMillis() - PromoDemoScript.clipT0())
                    * 60.0 / (1000.0 * PromoDemo.timeScale()) + 0.46);
            return curve.getInterpolation((float) Math.max(0.0, Math.min(1.0, (tick - first) / count)));
        };
    }

    private static final HashMap<Integer, Float> travel = new HashMap<>();

    /**
     * measureTravel {message, topOffset | bottomOffset, rest}: the distance [px] that brings a message which is not
     * laid out yet to its place. The list walks there and back between two frames, ahead of the clip. Rows can settle
     * at another height on the way, so it returns to the authored rest {message, topOffset} and measures again until
     * two walks agree.
     */
    static void measureTravel(JSONObject params) {
        final ChatActivity chat = PromoDemoTargets.chat();
        final RecyclerView list = chat != null ? chat.getChatListView() : null;
        if (list == null) {
            throw new PromoDemoTargets.NotFound("measureTravel: no chat");
        }
        final int index = params.optInt("message");
        final MessageObject target = PromoDemoTargets.message(chat, index, null, "message[" + index + "]");
        Float distance = null;
        for (int walk = 0; walk < 5; walk++) {
            rest(chat, list, params.optJSONObject("rest"));
            final float next = walk(chat, list, target, params);
            final boolean settled = rest(chat, list, params.optJSONObject("rest"));
            PromoDemoScript.log(PromoDemoScript.obj("event", "measureTravel", "message", index, "px", next, "settled", settled));
            if (settled && distance != null && Math.abs(distance - next) < 1f) {
                travel.put(target.getId(), next);
                return;
            }
            distance = next;
        }
        throw new PromoDemoTargets.NotFound("measureTravel: the rows before message[" + index + "] keep changing");
    }

    private static float walk(ChatActivity chat, RecyclerView list, MessageObject target, JSONObject params) {
        final int[] moved = {0};
        final RecyclerView.OnScrollListener meter = new RecyclerView.OnScrollListener() {
            @Override
            public void onScrolled(RecyclerView view, int dx, int dy) {
                moved[0] += dy;
            }
        };
        list.addOnScrollListener(meter);
        Float distance = null;
        for (int i = 0; i < 40 && distance == null; i++) {
            final ChatMessageCell cell = PromoDemoScript.anyCellOf(chat, target);
            if (cell != null) {
                distance = moved[0] + offTarget(cell, params);
            } else {
                list.scrollBy(0, list.getHeight() / 3);
            }
        }
        list.scrollBy(0, -moved[0]);
        list.removeOnScrollListener(meter);
        if (distance == null) {
            throw new PromoDemoTargets.NotFound("measureTravel: message[" + target.getId() + "] is not in the list");
        }
        return distance;
    }

    /** Puts the resting message back on its line. Returns whether it was already there. */
    private static boolean rest(ChatActivity chat, RecyclerView list, JSONObject place) {
        if (place == null) {
            return true;
        }
        final int index = place.optInt("message");
        final ChatMessageCell cell = PromoDemoScript.anyCellOf(chat, PromoDemoTargets.message(chat, index, null, "message[" + index + "]"));
        if (cell == null) {
            throw new PromoDemoTargets.NotFound("measureTravel: the resting message[" + index + "] is not laid out");
        }
        final int off = Math.round(offTarget(cell, place));
        list.scrollBy(0, off);
        return off == 0;
    }

    private static float offTarget(ChatMessageCell cell, JSONObject params) {
        final int[] at = new int[2];
        cell.getLocationInWindow(at);
        return params.has("bottomOffset")
                ? at[1] + cell.getBackgroundDrawableBottom() - AndroidUtilities.dpf2((float) params.optDouble("bottomOffset"))
                : at[1] + cell.getBackgroundDrawableTop() - AndroidUtilities.dpf2((float) params.optDouble("topOffset"));
    }

    /** The distance of a scroll beat with params.toMessage, measured ahead when the message was off the screen. */
    static float[] distanceTo(JSONObject params) {
        final ChatActivity chat = PromoDemoTargets.chat();
        final int index = params.optInt("toMessage");
        if (chat != null) {
            final MessageObject target = PromoDemoTargets.message(chat, index, null, "message[" + index + "]");
            final Float ahead = travel.remove(target.getId());
            if (ahead != null) {
                return new float[]{ahead};
            }
            final ChatMessageCell cell = params.has("bottomOffset") ? PromoDemoScript.anyCellOf(chat, target) : null;
            if (cell != null) {
                return new float[]{offTarget(cell, params)};
            }
        }
        return PromoDemoScript.scrollMessageTo(index, (float) params.optDouble("topOffset", 0), false);
    }

    // ---------------------------------------------------------------- messages behind the input

    private static final HashSet<Integer> veiled = new HashSet<>();
    private static float veilFrom = 1f, veilTo = 1f;
    private static long veilStart, veilMs;

    /**
     * veilBelow {message, alpha, ms}: the messages newer than message[n] fade to alpha over ms of the clip. The next
     * rows of a looped chat start behind the translucent input and would show around its edges at rest.
     */
    static void veilBelow(JSONObject params) {
        final ChatActivity chat = PromoDemoTargets.chat();
        final RecyclerView list = chat != null ? chat.getChatListView() : null;
        if (list == null) {
            throw new PromoDemoTargets.NotFound("veilBelow: no chat");
        }
        final int count = params.optInt("message");
        final float before = veilNow();
        veiled.clear();
        for (int i = 0; i < count; i++) {
            veiled.add(PromoDemoTargets.message(chat, i, null, "message[" + i + "]").getId());
        }
        veilFrom = params.has("from") ? (float) params.optDouble("from") : before;
        veilTo = (float) params.optDouble("alpha", 0);
        veilMs = PromoDemo.scaledDuration(params.optLong("ms", 0));
        veilStart = AnimationUtils.currentAnimationTimeMillis();
        list.invalidate();
        PromoDemoScript.log(PromoDemoScript.obj("event", "veilBelow", "count", count, "alpha", veilTo));
    }

    private static float veilNow() {
        if (veilMs <= 0) {
            return veilTo;
        }
        final float t = Math.max(0f, Math.min(1f, (AnimationUtils.currentAnimationTimeMillis() - veilStart) / (float) veilMs));
        return veilFrom + (veilTo - veilFrom) * t * t * (3 - 2 * t);
    }

    /** The opacity of a row of the chat list; keeps drawing while it changes. */
    public static float rowAlpha(View row) {
        if (stickerHidden(row)) {
            return 0f;
        }
        if (veiled.isEmpty() || !(row instanceof ChatMessageCell)) {
            return 1f;
        }
        final MessageObject message = ((ChatMessageCell) row).getMessageObject();
        if (message == null || !veiled.contains(message.getId())) {
            return 1f;
        }
        final float alpha = veilNow();
        if (alpha != veilTo && row.getParent() instanceof View) {
            ((View) row.getParent()).invalidate();
        }
        return alpha;
    }

    // ---------------------------------------------------------------- service plates

    /**
     * Profile "serviceGlass": the plates over the wallpaper (time, duration, transcription, service cards) are filled
     * with the blurred wallpaper of the scene at full strength, one fill for all of them. The product's plates are half
     * transparent, so the pattern shows through the digits.
     */
    public static boolean serviceGlass() {
        final JSONObject raw = raw();
        return raw != null && raw.has("serviceGlass") && !raw.isNull("serviceGlass");
    }

    private static PromoDemoProfile photoOwner;
    private static BitmapDrawable photo;

    /** The picture the service fill is sampled from: the authored wallpaper, or the photo set during the scene. */
    public static Drawable servicePaper(Drawable authored, boolean photoSet) {
        if (!serviceGlass()) {
            return null;
        }
        if (authored != null || !photoSet) {
            return authored instanceof BitmapDrawable ? authored : null;
        }
        final PromoDemoProfile profile = PromoDemo.getProfile();
        if (photoOwner == profile) {
            return photo;
        }
        final JSONObject options = raw().optJSONObject("serviceGlass");
        photoOwner = profile;
        photo = null;
        if (options == null || !options.has("photo")) {
            return null;
        }
        try {
            final BitmapFactory.Options sample = new BitmapFactory.Options();
            sample.inSampleSize = 4;
            final Bitmap source = BitmapFactory.decodeFile(profile.resolve(options.optString("photo")).getAbsolutePath(), sample);
            // The part of the photo that covers a portrait screen.
            final int width = Math.min(source.getWidth(), Math.round(source.getHeight() * AndroidUtilities.displaySize.x / (float) AndroidUtilities.displaySize.y));
            photo = new BitmapDrawable(ApplicationLoader.applicationContext.getResources(),
                    Bitmap.createBitmap(source, (source.getWidth() - width) / 2, 0, width, source.getHeight()));
        } catch (Exception e) {
            Log.e(TAG, "serviceGlass photo", e);
        }
        return photo;
    }

    // ---------------------------------------------------------------- attachments

    /** visualClock.attachmentSlide: the pages of the attachment sheet slide side by side over one still sheet. */
    public static boolean attachmentSlide() {
        return VisualClock.option("attachmentSlide", 0) > 0;
    }

    // ---------------------------------------------------------------- no_ads

    private static JSONObject sponsored() {
        final JSONObject raw = PromoDemoNoAds.active() ? raw() : null;
        final org.json.JSONArray channels = raw != null ? raw.optJSONArray("channels") : null;
        for (int i = 0; channels != null && i < channels.length(); i++) {
            final JSONObject ad = channels.optJSONObject(i).optJSONObject("sponsored");
            if (ad != null) {
                return ad;
            }
        }
        return null;
    }

    /** sponsored.cut: the closed card leaves at once, its flight into the beak is drawn by the finisher. */
    public static boolean cutSponsored() {
        final JSONObject ad = sponsored();
        return ad != null && ad.optBoolean("cut", false);
    }

    /** Both copies of the looped posts have the same height: no channel name above the one that follows the ad. */
    public static boolean plainPosts() {
        return cutSponsored();
    }

    /** seekVideo {message, ms}: an autoplaying video continues from ms, so its pose does not depend on the loading. */
    static void seekVideo(JSONObject params) {
        final ChatActivity chat = PromoDemoTargets.chat();
        final int index = params.optInt("message");
        final ChatMessageCell cell = chat != null
                ? PromoDemoScript.anyCellOf(chat, PromoDemoTargets.message(chat, index, null, "message[" + index + "]")) : null;
        final org.telegram.ui.Components.AnimatedFileDrawable video = cell != null ? cell.getPhotoImage().getAnimation() : null;
        if (video == null) {
            throw new PromoDemoTargets.NotFound("seekVideo: message[" + index + "] plays no video");
        }
        video.seekTo(params.optLong("ms"), true, true);
        PromoDemoScript.log(PromoDemoScript.obj("event", "seekVideo", "message", index, "ms", params.optLong("ms")));
    }

    private static int hiddenSticker;
    private static MessageObject cutRow;

    /** Called in place of the card's flight: its row neither fades nor flies while the list closes the gap. */
    public static void cut(MessageObject message) {
        cutRow = message;
    }

    /** The post under the removed ad follows a channel post again and drops the extra rounding above it. */
    public static int rowAfterCut(int removedIndex) {
        return cutSponsored() ? removedIndex - 1 : -1;
    }

    /** hideSticker {message, hidden}: the sticker is drawn by the finisher meanwhile. */
    static void hideSticker(JSONObject params) {
        final ChatActivity chat = PromoDemoTargets.chat();
        final int index = params.optInt("message");
        final MessageObject target = chat != null ? PromoDemoTargets.message(chat, index, null, "message[" + index + "]") : null;
        hiddenSticker = target != null && params.optBoolean("hidden", true) ? target.getId() : 0;
        if (chat != null) {
            chat.getChatListView().invalidate();
        }
    }

    private static boolean stickerHidden(View row) {
        if (hiddenSticker == 0 && cutRow == null || !(row instanceof ChatMessageCell)) {
            return false;
        }
        final MessageObject message = ((ChatMessageCell) row).getMessageObject();
        return message != null && (message.getId() == hiddenSticker && hiddenSticker != 0 || message == cutRow);
    }
}
