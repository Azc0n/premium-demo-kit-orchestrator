package org.telegram.messenger.promodemo;

import android.view.View;
import android.view.ViewGroup;
import android.widget.EditText;

import androidx.recyclerview.widget.RecyclerView;

import org.telegram.ui.ChatActivity;
import org.telegram.ui.Components.ChatActivityEnterView;

/**
 * The rich_formatting clip, stage 2 (pipeline/review-2026-11-09/DECISIONS.md row 55, Android: "the lists are not
 * empty, the draft's title is visible"). Both helpers run only from script beats, so a script without these keys (every
 * other clip) keeps the product's behaviour:
 *
 * <ul>
 *   <li>{@link #composerMaxLines} — the {@code type} beat's {@code params.maxLines}: the composer's field grows to that
 *   many lines. The product's 6 (ChatActivityEnterView: {@code messageEditText.setMaxLines(6)}) held only the last 6 of
 *   the draft's 8 lines (title, 🇦🇪, a 6-line paragraph): the field scrolled to the caret at the text's end and the
 *   title stayed above its top edge from the roll-in to the expand tap.</li>
 *   <li>{@link #remainingToEnd} — the {@code scroll} beat's {@code params.toEnd}: the exact distance to the list's end
 *   once its last row is laid out (RichEditorListView.promoDemoAppend lays out every appended row). RecyclerView's
 *   computeVerticalScrollRange is LinearLayoutManager's estimate from the visible rows' average height; with the photo
 *   and the tables on screen it overshot the real document by ~30 %, so the eased 5 s scroll hit the end at full speed
 *   at 9.9 s (f594) and the editor stood still until Send (f597-f718) — and the restored list rows (short rows) would
 *   make the estimate overshoot more.</li>
 * </ul>
 */
public final class PromoDemoRichStage2 {

    private PromoDemoRichStage2() {
    }

    /** The composer's field shows up to {@code lines} lines (called on the script thread; waits for the UI thread). */
    static void composerMaxLines(int lines) {
        final Boolean set = PromoDemoScript.ui(() -> {
            final ChatActivity chat = PromoDemoTargets.chat();
            final ChatActivityEnterView enter = chat != null ? chat.getChatActivityEnterView() : null;
            final EditText field = enter != null ? enter.getEditField() : null;
            if (field == null) {
                return Boolean.FALSE;
            }
            field.setMaxLines(Math.max(1, lines));
            return Boolean.TRUE;
        });
        PromoDemoScript.log(PromoDemoScript.obj("event", "composer maxLines", "lines", lines, "set", set));
    }

    /**
     * The scroll (px) left until {@code list}'s last row ends at the list's bottom edge minus its bottom padding (where
     * LinearLayoutManager stops: OrientationHelper.getEndAfterPadding), or -1 when the last row is not laid out (the
     * caller then keeps RecyclerView's estimate). Call on the UI thread.
     */
    static int remainingToEnd(RecyclerView list) {
        final RecyclerView.LayoutManager lm = list != null ? list.getLayoutManager() : null;
        if (lm == null || lm.getItemCount() <= 0) {
            return -1;
        }
        final View last = lm.findViewByPosition(lm.getItemCount() - 1);
        if (last == null) {
            return -1;
        }
        final ViewGroup.LayoutParams lp = last.getLayoutParams();
        final int bottomMargin = lp instanceof ViewGroup.MarginLayoutParams ? ((ViewGroup.MarginLayoutParams) lp).bottomMargin : 0;
        return Math.max(0, lm.getDecoratedBottom(last) + bottomMargin - (list.getHeight() - list.getPaddingBottom()));
    }
}
