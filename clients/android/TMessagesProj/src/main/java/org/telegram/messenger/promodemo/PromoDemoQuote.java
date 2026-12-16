package org.telegram.messenger.promodemo;

import android.animation.ValueAnimator;
import android.os.Bundle;
import android.text.Editable;
import android.text.Spanned;
import android.text.TextPaint;
import android.text.style.CharacterStyle;
import android.text.style.UpdateAppearance;
import android.util.Log;
import android.view.View;
import android.widget.EditText;

import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.MessageObject;
import org.telegram.messenger.MessagesStorage;
import org.telegram.tgnet.ConnectionsManager;
import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.Cells.ChatMessageCell;
import org.telegram.ui.ChatActivity;
import org.telegram.ui.Components.CubicBezierInterpolator;
import org.telegram.ui.LaunchActivity;

import java.text.BreakIterator;

/**
 * The "Quote replies, now in articles" clip (Tools/promo-demo/quote, docs/promo-demos-android.md), the profile's
 * "quote" section. Emma's article is a rich message the app's own MarkdownParser makes from article.md
 * ({@link PromoDemoSeeder}); the selection, Quote, the reply panel, the send and the reply header's navigation are
 * the app's own. Demo-only, and only with a "quote" section:
 *  - the chat lays out as if a keyboard filled the screen below usefulHeight (the composer sits on the crop line),
 *  - the composer is never focused (no keyboard, no caret) and the reply rolls in one character after another,
 *  - the send is confirmed locally after confirmMs (the server's answer),
 *  - the quote highlight lasts highlightMs (the app's own: 2.5 s).
 */
public final class PromoDemoQuote {

    private static final String TAG = PromoDemo.TAG;

    private static JSONObject config;

    private PromoDemoQuote() {}

    static void prepare(PromoDemoProfile profile) {
        config = profile != null && profile.raw != null ? profile.raw.optJSONObject("quote") : null;
    }

    public static boolean isActive() {
        return PromoDemo.isEnabled() && config != null;
    }

    /** The crop line in window pixels (quote.usefulHeight, or the generic script's "usefulHeight" in pt); 0 = the whole screen. */
    public static int usefulHeight() {
        return isActive() ? config.optInt("usefulHeight", 0) : PromoDemoScript.usefulHeightPx();
    }

    /**
     * A chat clip's crop line is in force (the quote config, or a script with "usefulHeight"): the chat list and the glass
     * sampling are clipped at it, as at an open keyboard's top (nothing shows through the space below the composer).
     */
    public static boolean cropActive() {
        return isActive() || PromoDemoScript.usefulHeightPx() > 0;
    }

    /**
     * Height to keep free below the composer, as an open keyboard would: the composer then sits on the crop line.
     * {@code windowHeight} is the height of the chat's window in pixels.
     */
    static int bottomReserve(int windowHeight) {
        final int useful = usefulHeight();
        return useful > 0 ? Math.max(0, windowHeight - useful + config.optInt("composerOffsetPx", 0)) : 0;
    }

    /** The phrase that is selected and quoted (quote.quote), as in the article. */
    static String quoteText() {
        return isActive() ? config.optString("quote", null) : null;
    }

    /**
     * The wallpaper does not take its next gradient position when the reply is sent (the app's own effect): the loop's
     * last frame shows the wallpaper of its first.
     */
    public static boolean stillBackground() {
        return isActive() ? config.optBoolean("stillBackground", true) : PromoDemoScript.stillBackground();
    }

    /**
     * The quick-reactions bubble next to a message selected by a long press stays hidden (quote.hideSelectionReactions):
     * offline there are no reactions, it would show only its expand button.
     */
    public static boolean hideSelectionReactions() {
        return isActive() && config.optBoolean("hideSelectionReactions", false);
    }

    /** The composer stays unfocused: Quote does not open the keyboard. */
    public static boolean noKeyboard() {
        return isActive() && config.optBoolean("noKeyboard", true);
    }

    /** How long the navigated-to quote stays highlighted (real ms before the time scale), the app's own otherwise. */
    public static long highlightMs(long app) {
        return isActive() ? config.optLong("highlightMs", app) : app;
    }

    /**
     * Where the reply header's navigation puts the top of the quoted line, in window pixels (quote.quoteLine: a fraction
     * of usefulHeight or pixels; the app: half the screen below the header, 70% with the keyboard open); -1 = the app's.
     */
    public static float quoteLineY() {
        if (!isActive() || !config.has("quoteLine")) {
            return -1;
        }
        final double v = config.optDouble("quoteLine", 0.5);
        return (float) (v <= 1 ? v * Math.max(1, usefulHeight() > 0 ? usefulHeight() : AndroidUtilities.displaySize.y) : v);
    }

    // ---------------------------------------------------------------- the server's answers

    private static int lastSentId;

    /** The sent reply's confirmation (clock to check), like the server's answer; null = no answer. */
    static TLObject respond(TLObject req) {
        if (!isActive() || !(req instanceof TLRPC.TL_messages_sendMessage)) {
            return null;
        }
        final TLRPC.TL_updateShortSentMessage res = new TLRPC.TL_updateShortSentMessage();
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        res.out = true;
        res.flags |= 2;
        res.id = lastSentId = seeder != null ? seeder.allocateMessageId() : lastSentId + 1;
        res.date = ConnectionsManager.getInstance(0).getCurrentTime();
        // the next pts, so the client takes it as is (no getDifference)
        res.pts = MessagesStorage.getInstance(0).getLastPtsValue() + 1;
        res.pts_count = 1;
        Log.i(TAG, "quote: confirming the sent message as id " + res.id);
        return res;
    }

    static long latencyMs(TLObject req) {
        return isActive() && req instanceof TLRPC.TL_messages_sendMessage ? config.optLong("confirmMs", 300) : 0;
    }

    // ---------------------------------------------------------------- the chat

    /** Opens the named chat at once (no transition); with a quote in the profile, scrolls to it as the reply header does. */
    static void openChat(String name) {
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        final long userId = seeder != null ? seeder.userId(name) : 0;
        final BaseFragment last = LaunchActivity.getLastFragment();
        if (userId == 0 || last == null) {
            Log.e(TAG, "openChat: no chat '" + name + "'");
            return;
        }
        final Bundle args = new Bundle();
        args.putLong("user_id", userId);
        final ChatActivity chat = new ChatActivity(args);
        last.presentFragment(chat, false, true);
        positionWhenLoaded(chat, 0);
    }

    private static void positionWhenLoaded(ChatActivity chat, int attempt) {
        AndroidUtilities.runOnUIThread(() -> {
            final MessageObject article = article(chat);
            if (article == null || article.richLayout == null || chat.getChatListView() == null || chat.getChatListView().getChildCount() == 0) {
                if (attempt < 100) {
                    positionWhenLoaded(chat, attempt + 1);
                } else {
                    Log.e(TAG, "quote: the article never loaded");
                }
                return;
            }
            if (attempt >= 0 && isActive()) {
                // the crop line: the space below it is kept as an open in-app keyboard would; the field never takes focus
                final View root = chat.getFragmentView() != null ? chat.getFragmentView().getRootView() : null;
                final int reserve = root != null ? bottomReserve(root.getHeight()) : 0;
                if (reserve > 0) {
                    chat.promoDemoKeyboardSpace(reserve);
                }
                if (noKeyboard() && chat.getChatActivityEnterView() != null) {
                    final EditText field = chat.getChatActivityEnterView().getEditField();
                    field.setShowSoftInputOnFocus(false);
                    field.setCursorVisible(false);
                    field.clearFocus();
                }
                // the scroll after the new layout
                AndroidUtilities.runOnUIThread(() -> scrollToQuote(chat, article), 300);
                return;
            }
            scrollToQuote(chat, article);
        }, attempt == 0 ? 300 : 100);
    }

    private static void scrollToQuote(ChatActivity chat, MessageObject article) {
        final String quote = isActive() ? config.optString("quote", "") : "";
        if (!quote.isEmpty()) {
            chat.promoDemoScrollToQuote(article.getId(), quote, -1);
        }
        Log.i(TAG, "quote: chat open" + (quote.isEmpty() ? "" : " at the quote") + " (article " + article.getId() + ")");
    }

    static ChatActivity chat() {
        final BaseFragment f = LaunchActivity.getLastFragment();
        return f instanceof ChatActivity ? (ChatActivity) f : null;
    }

    /** The newest rich message (the article) in the chat. */
    static MessageObject article(ChatActivity chat) {
        if (chat == null) {
            return null;
        }
        for (MessageObject m : chat.messages) {
            if (m.messageOwner != null && m.messageOwner.rich_message != null) {
                return m;
            }
        }
        return null;
    }

    static ChatMessageCell cellOf(ChatActivity chat, MessageObject object) {
        if (chat == null || object == null || chat.getChatListView() == null) {
            return null;
        }
        for (int i = 0; i < chat.getChatListView().getChildCount(); i++) {
            final View child = chat.getChatListView().getChildAt(i);
            if (child instanceof ChatMessageCell && ((ChatMessageCell) child).getMessageObject() != null
                    && ((ChatMessageCell) child).getMessageObject().getId() == object.getId()) {
                return (ChatMessageCell) child;
            }
        }
        return null;
    }

    /** The article's frame on screen ("geometry t0" before the take, "geometry end" after it: equal for the loop). */
    static void logGeometry(String tag) {
        final ChatActivity chat = chat();
        final ChatMessageCell cell = cellOf(chat, article(chat));
        if (cell == null) {
            Log.i(TAG, "geometry " + tag + ": article not on screen");
            return;
        }
        final int[] loc = new int[2];
        cell.getLocationInWindow(loc);
        Log.i(TAG, "geometry " + tag + ": article at " + loc[0] + "," + loc[1] + " size " + cell.getWidth() + "x" + cell.getHeight());
    }

    // ---------------------------------------------------------------- the reply rolling in

    /**
     * Appends {@code text} to the composer one character (grapheme) after another, {@code staggerMs} apart (before the
     * time scale), each rising into place while it fades in; the field is never focused. Runs on the autopilot thread.
     */
    static void type(String text, int staggerMs) {
        final ChatActivity chat = chat();
        if (text == null && isActive()) {
            text = config.optString("reply", null);
        }
        if (chat == null || chat.getChatActivityEnterView() == null || text == null) {
            Log.e(TAG, "type: no composer");
            return;
        }
        final EditText field = chat.getChatActivityEnterView().getEditField();
        final BreakIterator it = BreakIterator.getCharacterInstance();
        it.setText(text);
        final long t0 = android.os.SystemClock.uptimeMillis();
        final float ts = PromoDemo.timeScale();
        int index = 0;
        for (int start = it.first(), end = it.next(); end != BreakIterator.DONE; start = end, end = it.next(), index++) {
            final long at = t0 + (long) (index * staggerMs * ts);
            long d;
            while ((d = at - android.os.SystemClock.uptimeMillis()) > 0) {
                android.os.SystemClock.sleep(Math.min(d, 4));
            }
            final String piece = text.substring(start, end);
            AndroidUtilities.runOnUIThread(() -> rollIn(field, piece));
        }
        Log.i(TAG, "type: \"" + text + "\" typed");
    }

    private static void rollIn(EditText field, String piece) {
        final Editable editable = field.getText();
        final int start = editable.length();
        editable.append(piece);
        final RollInSpan span = new RollInSpan(AndroidUtilities.dp(config != null ? config.optInt("rollInRiseDp", 8) : 8));
        editable.setSpan(span, start, start + piece.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
        // a ValueAnimator: the device's animator scale stretches it with the take
        final ValueAnimator a = ValueAnimator.ofFloat(0, 1);
        a.setDuration(config != null ? config.optLong("rollInMs", 220) : 220);
        a.setInterpolator(CubicBezierInterpolator.EASE_OUT_QUINT);
        a.addUpdateListener(v -> {
            span.progress = (float) v.getAnimatedValue();
            field.invalidate();
        });
        a.addListener(new android.animation.AnimatorListenerAdapter() {
            @Override
            public void onAnimationEnd(android.animation.Animator animation) {
                field.getText().removeSpan(span);
                field.invalidate();
            }
        });
        a.start();
    }

    /** A character rising into place while it fades in. */
    public static final class RollInSpan extends CharacterStyle implements UpdateAppearance {
        final int rise;
        public float progress;

        RollInSpan(int rise) {
            this.rise = rise;
        }

        @Override
        public void updateDrawState(TextPaint tp) {
            tp.setAlpha((int) (tp.getAlpha() * Math.max(0, Math.min(1, progress))));
            tp.baselineShift += (int) ((1f - progress) * rise);
        }
    }
}
