package org.telegram.messenger.promodemo;

import android.os.SystemClock;
import android.util.Log;
import android.view.View;
import android.view.ViewTreeObserver;
import android.widget.EditText;

import androidx.recyclerview.widget.RecyclerView;

import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.MessageObject;
import org.telegram.messenger.UserConfig;
import org.telegram.ui.Cells.ChatMessageCell;

/**
 * The saved_tags clip, stage 2 (pipeline/review-2026-11-09/DECISIONS.md row 51). Everything here is read from the
 * profile's {@code "savedTags"} section, so a profile without it (every other clip) keeps the product's behaviour, and
 * nothing runs outside {@link PromoDemo#isEnabled()}:
 *
 * <ul>
 *   <li>{@code "searchCaret": false} — the Saved Messages search field shows no caret. ActionBarMenuItem.toggleSearch
 *   always focuses the field (the demo only keeps the keyboard away, AndroidUtilities.showKeyboard), and a focused
 *   EditTextBoldCursor draws its blinking bold cursor; {@link #quietSearchField} hides it right after the focus.</li>
 *   <li>{@code "searchArrows": false} — the search's round up / down buttons (ChatActivitySideControlsButtonsLayout
 *   BUTTON_SEARCH_UP / _DOWN) never show. In a take they came up when the search opened because
 *   MediaDataController.searchResultMessages still held the warm-up's last tag results, and stayed (the offline
 *   messages.search never answers) until the first chip set searchingFiltered: over the newest bubble for 110 frames.</li>
 *   <li>{@code "landTopInset": 3} (dp, with {@code "landMaxShift": 75}) — when a tag filter's results replace the list,
 *   the topmost result the chip strip cuts is moved down, before the new rows' first frame is drawn, until its bubble
 *   starts that far below the strip's bottom edge (3 dp below the 38 dp strip = ~7.5 dp below the chips; its date pill
 *   then stays behind the chips). The app lays a filtered list out from its newest result at the bottom and never
 *   looks at the strip, so a tall result set ran under it (the packing list's text through the chips). The rows the
 *   old filter leaves behind are hidden views that RecyclerView does not offset, so they fade out where they were
 *   while the new rows fade in at their final place (the app's own cross-fade, unchanged). A larger shift than the cap
 *   is refused (a row that only peeks out under the strip is not worth pushing the newest results out of the window).</li>
 *   <li>{@code "applyBurst": false} — tagging a Saved Messages message from the menu plays one ✅ flying into the chip:
 *   ReactionsEffectOverlay.show no longer adds its SHORT_ANIMATION overlay (seven copies of the emoji and the generic
 *   effect — offline, without an available reaction for the emoji, R.raw.custom_emoji_reaction: the orange disc, the
 *   rings and the confetti over the bubble).</li>
 *   <li>{@code "applyFlyMs": 300} — that flight runs on the clip clock: the product advances it by 16 ms per drawn
 *   frame (ReactionsEffectOverlay.dispatchDraw), which is 5x fast in a slow-motion take (it landed in ~3 frames).</li>
 *   <li>{@code "authorOnMedia": true} — a forwarded Saved Messages photo shows its author line above the picture, as a
 *   forwarded text does ("Rwanda Awaits" over the Rwanda post, in the author's colour). ChatMessageCell draws that
 *   line above media only for a chat / channel source, never for a user's (its photo branch lacks the text branch's
 *   drawAvatar term).</li>
 * </ul>
 */
public final class PromoDemoSavedTagsStage2 {
    private static final String TAG = PromoDemo.TAG;

    private static long loggedFlyStart, loggedFlyEnd;

    private PromoDemoSavedTagsStage2() {
    }

    /** The profile's "savedTags" section, or null (no demo, no profile, another clip). */
    private static JSONObject section() {
        if (!PromoDemo.isEnabled()) {
            return null;
        }
        final PromoDemoProfile p = PromoDemo.getProfile();
        return p != null && p.raw != null ? p.raw.optJSONObject("savedTags") : null;
    }

    /** Clip seconds now (the take's or the warm-up's clock), for the log. */
    private static double clipNow() {
        final long t0 = PromoDemoScript.clipT0();
        return t0 == 0 ? -1 : Math.round((SystemClock.uptimeMillis() - t0) / PromoDemo.timeScale()) / 1000.0;
    }

    private static double dp(float px) {
        return Math.round(px / AndroidUtilities.density * 10) / 10.0;
    }

    private static boolean isSavedMessage(View cell) {
        if (!(cell instanceof ChatMessageCell)) {
            return false;
        }
        final MessageObject m = ((ChatMessageCell) cell).getMessageObject();
        return m != null && m.getDialogId() == UserConfig.getInstance(m.currentAccount).getClientUserId();
    }

    // ---------------------------------------------------------------- the search field and its buttons

    /** ChatActivity's search listener, onSearchExpand (the field has just taken the focus): no caret, no keyboard. */
    public static void quietSearchField(EditText field) {
        final JSONObject s = section();
        if (s == null || s.optBoolean("searchCaret", true) || field == null) {
            return;
        }
        field.setCursorVisible(false);
        field.setShowSoftInputOnFocus(false);
        PromoDemoScript.log(PromoDemoScript.obj("event", "savedTags search", "clip", clipNow(), "caret", false));
    }

    /** ChatActivity.updateSearchUpDownButtonVisibility: true = the up / down buttons stay hidden. */
    public static boolean hideSearchArrows() {
        final JSONObject s = section();
        return s != null && !s.optBoolean("searchArrows", true);
    }

    /** ChatActivity: give the search-tag chip strip a soft opaque white backing so messages don't bleed behind the chips. */
    public static boolean opaqueTagStrip() {
        return section() != null;
    }

    // ---------------------------------------------------------------- the author line above a saved photo

    /**
     * ChatMessageCell.setMessageContent, the media branch: true = draw the author line of this forwarded, incoming
     * Saved Messages message although it is a photo (single, not part of an album).
     */
    public static boolean authorOnSavedMedia(boolean isSavedChat, MessageObject m) {
        if (m == null || m.messageOwner == null || m.messageOwner.fwd_from == null
                || m.messageOwner.grouped_id != 0 || m.isOutOwner()) {
            return false;
        }
        // the clip opens Saved Messages itself from the chat list (chatMode DEFAULT with the self user), where the cell's
        // isSavedChat (chatMode == MODE_SAVED, a saved sub-dialog) is false: that check alone kept the line off in the
        // 05:25 take (no "Rwanda Awaits")
        if (!isSavedChat && m.getDialogId() != org.telegram.messenger.UserConfig.getInstance(m.currentAccount).getClientUserId()) {
            return false;
        }
        final JSONObject s = section();
        return s != null && s.optBoolean("authorOnMedia", false);
    }

    // ---------------------------------------------------------------- the ✅ flight

    /** ReactionsEffectOverlay.show: true = no SHORT_ANIMATION burst beside a Saved Messages tag's flight. */
    public static boolean noReactionBurst(View cell) {
        final JSONObject s = section();
        if (s == null || s.optBoolean("applyBurst", true) || !isSavedMessage(cell)) {
            return false;
        }
        PromoDemoScript.log(PromoDemoScript.obj("event", "savedTags apply", "clip", clipNow(), "burst", false));
        return true;
    }

    /**
     * ReactionsEffectOverlay, ONLY_MOVE_ANIMATION: the flight's progress from the overlay's start time over
     * "applyFlyMs" of clip time; {@code productProgress} (the product's per-frame step) for anything else.
     */
    public static float flyProgress(float productProgress, long startTimeMs, View cell) {
        final JSONObject s = section();
        final int ms = s != null ? s.optInt("applyFlyMs", 0) : 0;
        if (ms <= 0 || startTimeMs <= 0 || !isSavedMessage(cell)) {
            return productProgress;
        }
        final float p = Math.max(0f, Math.min(1f, (System.currentTimeMillis() - startTimeMs) / (ms * PromoDemo.timeScale())));
        if (loggedFlyStart != startTimeMs) {
            loggedFlyStart = startTimeMs;
            PromoDemoScript.log(PromoDemoScript.obj("event", "savedTags fly", "phase", "start", "clip", clipNow(), "ms", ms));
        }
        if (p >= 1f && loggedFlyEnd != startTimeMs) {
            loggedFlyEnd = startTimeMs;
            PromoDemoScript.log(PromoDemoScript.obj("event", "savedTags fly", "phase", "end", "clip", clipNow()));
        }
        return p;
    }

    // ---------------------------------------------------------------- the filter's landing

    /**
     * ChatActivity, chatSearchResultsAvailable with a tag filter on, before the list is updated: after the list's next
     * layout (the new results) and before that frame is drawn, the topmost result the strip cuts is moved down below
     * it (see the class comment). Waits at most four frames for the layout.
     */
    public static void landFilter(final RecyclerView list, final View strip) {
        final JSONObject s = section();
        if (s == null || !s.has("landTopInset") || list == null || strip == null) {
            return;
        }
        final float insetDp = (float) s.optDouble("landTopInset", 3);
        final float maxShiftDp = (float) s.optDouble("landMaxShift", 75);
        final ViewTreeObserver vto = list.getViewTreeObserver();
        final ViewTreeObserver.OnPreDrawListener[] listener = new ViewTreeObserver.OnPreDrawListener[1];
        final int[] waited = {0};
        listener[0] = () -> {
            if (list.isLayoutRequested() && list.isAttachedToWindow() && waited[0]++ < 3) {
                return true; // the results' layout has not run yet
            }
            if (vto.isAlive()) {
                vto.removeOnPreDrawListener(listener[0]);
            } else {
                list.getViewTreeObserver().removeOnPreDrawListener(listener[0]);
            }
            try {
                if (list.isAttachedToWindow()) {
                    land(list, strip, insetDp, maxShiftDp);
                }
            } catch (Throwable e) {
                Log.e(TAG, "savedTags: landing failed", e);
            }
            return true;
        };
        vto.addOnPreDrawListener(listener[0]);
    }

    private static void land(RecyclerView list, View strip, float insetDp, float maxShiftDp) {
        final RecyclerView.LayoutManager lm = list.getLayoutManager();
        if (lm == null || !strip.isShown() || strip.getHeight() == 0) {
            return;
        }
        final int[] a = new int[2], b = new int[2];
        list.getLocationInWindow(a);
        strip.getLocationInWindow(b);
        final int stripBottom = b[1] + strip.getHeight() - a[1]; // the strip's bottom edge in the list's coordinates
        final int target = stripBottom + AndroidUtilities.dp(insetDp);
        // the live rows only: LayoutManager children exclude the rows the old filter left fading out (hidden views)
        ChatMessageCell first = null;
        int firstTop = 0;
        for (int i = 0; i < lm.getChildCount(); i++) {
            final View c = lm.getChildAt(i);
            if (!(c instanceof ChatMessageCell)) {
                continue; // date pills: the row under them decides
            }
            final ChatMessageCell cell = (ChatMessageCell) c;
            final int top = c.getTop() + cell.getBackgroundDrawableTop();
            final int bottom = c.getTop() + cell.getBackgroundDrawableBottom();
            if (bottom <= stripBottom) {
                continue; // wholly behind the header
            }
            if (first == null || top < firstTop) {
                first = cell;
                firstTop = top;
            }
        }
        if (first == null) {
            PromoDemoScript.log(PromoDemoScript.obj("event", "savedTags land", "clip", clipNow(), "rows", 0));
            return;
        }
        final int shift = target - firstTop;
        final String text = first.getMessageObject() != null && first.getMessageObject().messageText != null
                ? first.getMessageObject().messageText.toString() : "";
        final String head = text.length() > 24 ? text.substring(0, 24) : text;
        if (shift <= 0 || shift > AndroidUtilities.dp(maxShiftDp)) {
            PromoDemoScript.log(PromoDemoScript.obj("event", "savedTags land", "clip", clipNow(), "top", head,
                    "topDp", dp(firstTop), "stripBottomDp", dp(stripBottom), "shiftDp", 0, "neededDp", dp(shift)));
            return;
        }
        list.scrollBy(0, -shift); // content down: the cut row lands whole below the strip
        PromoDemoScript.log(PromoDemoScript.obj("event", "savedTags land", "clip", clipNow(), "top", head,
                "topDp", dp(firstTop), "stripBottomDp", dp(stripBottom), "shiftDp", dp(shift)));
    }
}
