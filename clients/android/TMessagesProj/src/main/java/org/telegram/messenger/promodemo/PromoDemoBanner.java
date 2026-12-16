package org.telegram.messenger.promodemo;

import android.graphics.Color;
import android.graphics.Outline;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.text.TextUtils;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.ViewOutlineProvider;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.UserConfig;
import org.telegram.tgnet.TLRPC;
import org.telegram.ui.ChatActivity;
import org.telegram.ui.Components.AvatarDrawable;
import org.telegram.ui.Components.BackupImageView;
import org.telegram.ui.Components.CubicBezierInterpolator;
import org.telegram.ui.Components.LayoutHelper;
import org.telegram.ui.LaunchActivity;

/**
 * translations: a demo-only in-app notification card (Android has no in-app banner; a system heads-up would cover
 * the status bar): the chat's avatar, its title, "Sender: text" and "now", slid in under the status bar over the
 * screen; a tap (target {@code notification.banner}) opens the chat and the card leaves. Command
 * {@code deliverIncomingMessage {peer, from, text, banner}} (PromoDemoScript) shows it.
 */
public final class PromoDemoBanner {

    private static FrameLayout card;

    private PromoDemoBanner() {
    }

    /** The card on screen, or null. */
    public static View view() {
        return card != null && card.getParent() != null ? card : null;
    }

    /** On the UI thread. */
    static void show(long dialogId, String title, String text) {
        hide(false);
        if (LaunchActivity.instance == null) {
            return;
        }
        final ViewGroup decor = (ViewGroup) LaunchActivity.instance.getWindow().getDecorView();
        final android.content.Context ctx = decor.getContext();
        final FrameLayout c = new FrameLayout(ctx);
        final GradientDrawable bg = new GradientDrawable();
        bg.setColor(Color.WHITE);
        bg.setCornerRadius(AndroidUtilities.dp(18));
        c.setBackground(bg);
        c.setElevation(AndroidUtilities.dp(8));
        c.setOutlineProvider(new ViewOutlineProvider() {
            @Override
            public void getOutline(View view, Outline outline) {
                outline.setRoundRect(0, 0, view.getWidth(), view.getHeight(), AndroidUtilities.dp(18));
            }
        });
        final BackupImageView avatar = new BackupImageView(ctx);
        avatar.setRoundRadius(AndroidUtilities.dp(21));
        final AvatarDrawable placeholder = new AvatarDrawable();
        final TLRPC.Chat chat = MessagesController.getInstance(UserConfig.selectedAccount).getChat(-dialogId);
        final TLRPC.User user = dialogId > 0 ? MessagesController.getInstance(UserConfig.selectedAccount).getUser(dialogId) : null;
        if (chat != null) {
            placeholder.setInfo(UserConfig.selectedAccount, chat);
            avatar.setForUserOrChat(chat, placeholder);
        } else if (user != null) {
            placeholder.setInfo(UserConfig.selectedAccount, user);
            avatar.setForUserOrChat(user, placeholder);
        }
        c.addView(avatar, LayoutHelper.createFrame(42, 42, Gravity.LEFT | Gravity.CENTER_VERTICAL, 12, 10, 0, 10));
        final LinearLayout texts = new LinearLayout(ctx);
        texts.setOrientation(LinearLayout.VERTICAL);
        final TextView titleView = new TextView(ctx);
        titleView.setText(title);
        titleView.setTextColor(0xff000000);
        titleView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 15);
        titleView.setTypeface(AndroidUtilities.bold());
        titleView.setSingleLine(true);
        titleView.setEllipsize(TextUtils.TruncateAt.END);
        texts.addView(titleView, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT, 0, 0, 44, 0));
        final TextView body = new TextView(ctx);
        body.setText(text);
        body.setTextColor(0xff000000);
        body.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 14);
        body.setMaxLines(2);
        body.setEllipsize(TextUtils.TruncateAt.END);
        texts.addView(body, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT, 0, 2, 0, 0));
        c.addView(texts, LayoutHelper.createFrame(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT, Gravity.LEFT | Gravity.CENTER_VERTICAL, 66, 10, 14, 10));
        final TextView now = new TextView(ctx);
        now.setText("now");
        now.setTextColor(0xff8e8e93);
        now.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 13);
        c.addView(now, LayoutHelper.createFrame(LayoutHelper.WRAP_CONTENT, LayoutHelper.WRAP_CONTENT, Gravity.RIGHT | Gravity.TOP, 0, 11, 14, 0));
        c.setOnClickListener(v -> {
            hide(true);
            final Bundle args = new Bundle();
            if (dialogId < 0) {
                args.putLong("chat_id", -dialogId);
            } else {
                args.putLong("user_id", dialogId);
            }
            LaunchActivity.instance.presentFragment(new ChatActivity(args));
        });
        final FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT, Gravity.TOP);
        lp.leftMargin = lp.rightMargin = AndroidUtilities.dp(8);
        lp.topMargin = AndroidUtilities.statusBarHeight + AndroidUtilities.dp(6);
        decor.addView(c, lp);
        card = c;
        // Keep the entire card below the system clock as it enters and leaves.
        c.setTranslationY(-AndroidUtilities.dp(5));
        c.setScaleX(0.93f);
        c.setScaleY(0.93f);
        c.setAlpha(0f);
        c.animate().translationY(0).scaleX(1f).scaleY(1f).alpha(1f).setDuration(220).setInterpolator(CubicBezierInterpolator.EASE_OUT_QUINT).start();
    }

    /** On the UI thread: the card away (slid up, or at once). */
    static void hide(boolean animated) {
        final FrameLayout c = card;
        card = null;
        if (c == null || c.getParent() == null) {
            return;
        }
        if (animated) {
            // stage 2 (DECISIONS 49): a plain duration — the take's animator_duration_scale already slows animators; the
            // scaledDuration on top made the slide-out 5x slower (the card stayed over the push ~55 frames after the tap)
            c.animate().translationY(-AndroidUtilities.dp(5)).scaleX(0.92f).scaleY(0.92f).alpha(0f).setDuration(150)
                    .setInterpolator(CubicBezierInterpolator.EASE_IN).withEndAction(() -> {
                        if (c.getParent() != null) {
                            ((ViewGroup) c.getParent()).removeView(c);
                        }
                    }).start();
        } else {
            ((ViewGroup) c.getParent()).removeView(c);
        }
    }
}
