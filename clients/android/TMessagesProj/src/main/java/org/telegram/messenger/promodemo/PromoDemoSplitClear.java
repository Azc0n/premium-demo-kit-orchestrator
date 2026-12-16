package org.telegram.messenger.promodemo;

import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Rect;
import android.view.View;
import android.view.ViewGroup;
import android.view.animation.LinearInterpolator;
import android.widget.FrameLayout;
import android.widget.ImageView;

import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.MessageObject;
import org.telegram.ui.Cells.ChatActionCell;
import org.telegram.ui.Cells.ChatMessageCell;
import org.telegram.ui.ChatActivity;
import org.telegram.ui.Components.CubicBezierInterpolator;
import org.telegram.ui.Components.RecyclerListView;

import java.util.ArrayList;

/**
 * The away_message clip's ending (stage 2), command {@code splitClearChat} with params {@code duration} (clip seconds,
 * default 0.233): the chat's messages leave sideways — the account's own to the right, the others to the left — each by
 * the distance that takes its bubble off the screen, on cubic-bezier(0.4, 0, 0.2, 1) (measured on the old clip, frames
 * 241-254), and the chat is cleared under them ({@code clearChat}), so the empty chat's greeting card comes back while
 * they go. Each message leaves as a picture of its cell (the way {@code ThanosEffect} takes one); the real cells are
 * hidden until the pictures are gone. The date pill shrinks to 0.4 and fades in place ({@code pillDelay} 0 s,
 * {@code pillDuration} 0.067 s by default: gone before the returning card shows, so it never sits on the card's text).
 */
public final class PromoDemoSplitClear {

    private PromoDemoSplitClear() {
    }

    /** On the UI thread, right before the messages are deleted. Returns how many messages left. */
    static int start(ChatActivity chat, JSONObject params) {
        final RecyclerListView list = chat.getChatListView();
        if (list == null || !(list.getParent() instanceof ViewGroup)) {
            return 0;
        }
        final ViewGroup parent = (ViewGroup) list.getParent();
        final long duration = Math.round((params != null ? params.optDouble("duration", 0.233) : 0.233) * 1000);
        // the date pill is gone before the returning card has any strength (the card's fade starts ~3 frames after the
        // command): with the old clip's later timing (f243-f247) the pill sat on the card's text for two frames
        final long pillDelay = Math.round((params != null ? params.optDouble("pillDelay", 0) : 0) * 1000);
        final long pillDuration = Math.round((params != null ? params.optDouble("pillDuration", 0.067) : 0.067) * 1000);
        // The pictures live in the parent's ViewGroupOverlay, laid out by hand over the whole parent: a plain child of the
        // chat's content view is placed below the action bar by its onLayout, which put the first version's pictures one
        // header (~103 dp) below their cells. The overlay is drawn above every child, the greeting card included (the
        // bubbles leave over the returning card, as in the old clip); its clip is the list's own.
        final FrameLayout overlay = new FrameLayout(list.getContext());
        final float listX = list.getX(), listY = list.getY();
        final Rect clip = list.getClipBounds();
        if (clip != null) {
            // the pictures end where the list ends (the demo's crop line / listClipBottom)
            final Rect r = new Rect(clip);
            r.offset(Math.round(listX), Math.round(listY));
            overlay.setClipBounds(r);
        }
        final ArrayList<View> hidden = new ArrayList<>();
        int messages = 0;
        for (int i = 0; i < list.getChildCount(); i++) {
            final View child = list.getChildAt(i);
            if (child.getVisibility() != View.VISIBLE || child.getWidth() <= 0 || child.getHeight() <= 0) {
                continue;
            }
            if (child instanceof ChatActionCell) {
                // the date pill: shrinks and fades in place while the bubbles start to move (old clip, frames 243-247)
                final ChatActionCell action = (ChatActionCell) child;
                final Bitmap bitmap = Bitmap.createBitmap(action.getWidth(), action.getHeight(), Bitmap.Config.ARGB_8888);
                final Canvas canvas = new Canvas(bitmap);
                if (action.hasGradientService()) {
                    canvas.save();
                    canvas.translate(action.sideMenuWidth / 2.0f, action.getPaddingTop());
                    action.drawBackground(canvas, true);
                    action.drawReactions(canvas, true, null);
                    canvas.restore();
                }
                action.draw(canvas);
                action.drawOutboundsContent(canvas);
                final ImageView image = new ImageView(list.getContext());
                image.setImageBitmap(bitmap);
                final FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(action.getWidth(), action.getHeight());
                lp.leftMargin = Math.round(listX + action.getX());
                lp.topMargin = Math.round(listY + action.getY());
                overlay.addView(image, lp);
                action.setVisibility(View.INVISIBLE);
                hidden.add(action);
                image.animate().alpha(0f).scaleX(0.4f).scaleY(0.4f).setStartDelay(pillDelay).setDuration(pillDuration).setInterpolator(new LinearInterpolator()).start();
                continue;
            }
            if (!(child instanceof ChatMessageCell)) {
                continue;
            }
            final ChatMessageCell cell = (ChatMessageCell) child;
            final MessageObject message = cell.getMessageObject();
            if (message == null) {
                continue;
            }
            final Bitmap bitmap = Bitmap.createBitmap(cell.getWidth(), cell.getHeight(), Bitmap.Config.ARGB_8888);
            final Canvas canvas = new Canvas(bitmap);
            cell.drawingToBitmap = true;
            if (cell.drawBackgroundInParent()) {
                canvas.save();
                canvas.translate(0, cell.getPaddingTop());
                cell.drawBackgroundInternal(canvas, true);
                canvas.restore();
            }
            cell.draw(canvas);
            cell.drawingToBitmap = false;
            canvas.save();
            canvas.translate(0, cell.getPaddingTop());
            cell.drawOutboundsContent(canvas);
            canvas.restore();

            final ImageView image = new ImageView(list.getContext());
            image.setImageBitmap(bitmap);
            final FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(cell.getWidth(), cell.getHeight());
            lp.leftMargin = Math.round(listX + cell.getX());
            lp.topMargin = Math.round(listY + cell.getY());
            overlay.addView(image, lp);
            cell.setVisibility(View.INVISIBLE);
            hidden.add(cell);
            messages++;
            final float travel = message.isOutOwner()
                    ? parent.getWidth() - (lp.leftMargin + cell.getBackgroundDrawableLeft()) + AndroidUtilities.dp(8)
                    : -(lp.leftMargin + cell.getBackgroundDrawableRight() + AndroidUtilities.dp(8));
            image.animate().translationX(travel).setDuration(duration).setInterpolator(new CubicBezierInterpolator(0.4, 0.0, 0.2, 1.0)).start();
        }
        overlay.measure(View.MeasureSpec.makeMeasureSpec(parent.getWidth(), View.MeasureSpec.EXACTLY), View.MeasureSpec.makeMeasureSpec(parent.getHeight(), View.MeasureSpec.EXACTLY));
        overlay.layout(0, 0, parent.getWidth(), parent.getHeight());
        parent.getOverlay().add(overlay);
        PromoDemoScript.log(PromoDemoScript.obj("event", "splitClear", "messages", messages, "pictures", overlay.getChildCount(), "listY", Math.round(listY),
                "firstTop", overlay.getChildCount() > 0 ? ((FrameLayout.LayoutParams) overlay.getChildAt(0).getLayoutParams()).topMargin : -1));
        parent.postDelayed(() -> {
            parent.getOverlay().remove(overlay);
            for (View v : hidden) {
                v.setVisibility(View.VISIBLE); // recycled by now: the next message that takes the cell must show
            }
        }, PromoDemo.scaledDuration(duration + 100));
        return messages;
    }
}
