package org.telegram.messenger.promodemo;

import android.animation.AnimatorListenerAdapter;
import android.animation.ValueAnimator;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.ColorFilter;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.PathMeasure;
import android.graphics.PixelFormat;
import android.graphics.Rect;
import android.graphics.RectF;
import android.graphics.drawable.Drawable;
import android.util.Log;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.PopupWindow;

import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.MessagesStorage;
import org.telegram.messenger.NotificationCenter;
import org.telegram.messenger.UserConfig;
import org.telegram.tgnet.ConnectionsManager;
import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;
import org.telegram.tgnet.tl.TL_account;
import org.telegram.ui.ChatActivity;
import org.telegram.ui.Components.ThanosEffect;

import java.util.ArrayList;

/**
 * pm_noforwards: Disable Sharing offline. messages.toggleNoForwards is answered with the service message production
 * receives (processUpdates then sets noforwards_my_enabled and adds the pill); the message popup can be built once as if
 * sharing were on, so the clip can box its restricted rows in red and dissolve them in the app's ThanosEffect; the
 * reset takes all of it back under the finisher's scene. Also the full user keys of the clip's profile page (birthday,
 * the Gifts tab's count, the profile's music) and the seeded incoming call row.
 */
public final class PromoDemoNoForwards {
    private static final String TAG = "PromoDemoNoForwards";

    /** The next message popup keeps the rows sharing removes (the footer shows regardless). */
    public static volatile boolean popupShowsAll;
    /** The profile's "hideSendMoney": the demo-forced wallet row stays out of the profile's ⋮ menu. */
    public static boolean hideSendMoney;

    private static int serviceId;
    private static long serviceDialog;

    private PromoDemoNoForwards() {
    }

    /** The profile page's keys of a contact: "birthday" ("MM-dd"), "profileGifts", "music" {path, title, performer, duration}. */
    static void applyFull(PromoDemoProfile profile, TLRPC.TL_userFull full, JSONObject raw, int date) {
        if (profile.raw != null) {
            hideSendMoney = profile.raw.optBoolean("hideSendMoney", false);
        }
        if (raw == null) {
            return;
        }
        if (raw.has("profileColor") && (profile.raw == null || !profile.raw.optBoolean("fullPeerColors", false))) {
            profilePalette(raw.optInt("profileColor")); // (peer_colors seeds the full palette instead)
        }
        final String birthday = raw.optString("birthday", "");
        final String[] parts = birthday.split("-");
        if (parts.length == 2) {
            final TL_account.TL_birthday b = new TL_account.TL_birthday();
            b.month = Integer.parseInt(parts[0]);
            b.day = Integer.parseInt(parts[1]);
            full.birthday = b;
            full.flags2 |= 1 << 5;
        }
        final int gifts = raw.optInt("profileGifts", 0);
        if (gifts > 0) {
            full.stargifts_count = gifts;
            full.flags2 |= 1 << 8;
        }
        final JSONObject music = raw.optJSONObject("music");
        if (music != null) {
            try {
                final JSONObject file = new JSONObject().put("type", "file").put("path", music.optString("path")).put("mime", "audio/mpeg")
                        .put("name", music.optString("title", "track") + ".mp3");
                final TLRPC.MessageMedia media = PromoDemoMedia.build(profile, file, date);
                if (media instanceof TLRPC.TL_messageMediaDocument) {
                    final TLRPC.Document d = media.document;
                    final TLRPC.TL_documentAttributeAudio audio = new TLRPC.TL_documentAttributeAudio();
                    audio.title = music.optString("title");
                    audio.performer = music.optString("performer");
                    audio.duration = music.optInt("duration");
                    audio.flags |= 1 | 2 | 4;
                    d.attributes.add(audio);
                    full.saved_music = d;
                    full.flags2 |= 1 << 21;
                }
            } catch (org.json.JSONException e) {
                Log.w(TAG, "music", e);
            }
        }
    }

    /**
     * The profile header's palette (help.getPeerProfileColors never answers offline, and without it a profile colour draws
     * nothing): the one option the contact uses, in the violet of iOS's palette.
     */
    private static void profilePalette(int colorId) {
        final TLRPC.TL_help_peerColorProfileSet set = new TLRPC.TL_help_peerColorProfileSet();
        set.palette_colors.add(0x8D68E9);
        set.palette_colors.add(0x7A5ADE);
        set.bg_colors.add(0x9070EA);
        set.bg_colors.add(0x7A5ADE);
        set.story_colors.add(0x9070EA);
        set.story_colors.add(0x7A5ADE);
        final TLRPC.TL_help_peerColorOption option = new TLRPC.TL_help_peerColorOption();
        option.color_id = colorId;
        option.colors = set;
        option.flags |= 2;
        final TLRPC.TL_help_peerColors colors = new TLRPC.TL_help_peerColors();
        colors.colors.add(option);
        MessagesController.getInstance(UserConfig.selectedAccount).profilePeerColors =
                MessagesController.PeerColors.fromTL(MessagesController.PeerColors.TYPE_PROFILE, colors);
        Log.i(TAG, "profile palette: colour " + colorId);
    }

    /** A seeded {@code {"type": "call", "incoming": true, "duration": 60}} message: the call's service row. */
    static TLRPC.Message callRow(TLRPC.Message msg, JSONObject media) {
        if (media == null || !"call".equals(media.optString("type"))) {
            return msg;
        }
        final TLRPC.TL_messageActionPhoneCall call = new TLRPC.TL_messageActionPhoneCall();
        call.call_id = 0x5ca11L + msg.id;
        call.duration = media.optInt("duration", 60);
        call.flags |= TLObject.FLAG_1;
        final TLRPC.TL_messageService s = new TLRPC.TL_messageService();
        s.id = msg.id;
        s.peer_id = msg.peer_id;
        s.from_id = msg.from_id;
        s.date = msg.date;
        s.out = msg.out;
        s.unread = msg.unread;
        s.flags = msg.flags & 256;
        s.action = call;
        return s;
    }

    static TLObject respond(TLObject req) {
        if (!(req instanceof TLRPC.TL_messages_toggleNoForwards)) {
            return null;
        }
        final TLRPC.TL_messages_toggleNoForwards r = (TLRPC.TL_messages_toggleNoForwards) req;
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        final long uid = r.peer != null ? r.peer.user_id : 0;
        final int account = UserConfig.selectedAccount;
        final MessagesController mc = MessagesController.getInstance(account);
        final TLRPC.Dialog dialog = mc.getDialog(uid);
        final int now = ConnectionsManager.getInstance(account).getCurrentTime();
        final int date = Math.max(now, dialog != null ? dialog.last_message_date + 1 : now);

        final TLRPC.TL_messageActionNoForwardsToggle action = new TLRPC.TL_messageActionNoForwardsToggle();
        action.prev_value = !r.enabled;
        action.new_value = r.enabled;
        final TLRPC.TL_messageService m = new TLRPC.TL_messageService();
        m.id = seeder != null ? seeder.allocateMessageId() : 1_900_000;
        final TLRPC.TL_peerUser peer = new TLRPC.TL_peerUser();
        peer.user_id = uid;
        m.peer_id = peer;
        final TLRPC.TL_peerUser from = new TLRPC.TL_peerUser();
        from.user_id = UserConfig.getInstance(account).getClientUserId();
        m.from_id = from;
        m.flags |= 256;
        m.out = true;
        m.date = date;
        m.action = action;
        serviceId = m.id;
        serviceDialog = uid;

        final TLRPC.TL_updates updates = new TLRPC.TL_updates();
        updates.date = date;
        final org.telegram.tgnet.tl.TL_update.TL_updateNewMessage u = new org.telegram.tgnet.tl.TL_update.TL_updateNewMessage();
        u.message = m;
        u.pts = MessagesStorage.getInstance(account).getLastPtsValue() + 1;
        u.pts_count = 1;
        updates.updates.add(u);
        Log.i(TAG, "messages.toggleNoForwards(" + uid + ", " + r.enabled + "): service message " + m.id);
        return updates;
    }

    private static ArrayList<View> rows(String spec) {
        final ArrayList<View> rows = new ArrayList<>();
        for (String label : spec.split(",")) {
            final View row = PromoDemoTargets.menuRow(label.trim());
            if (row != null) {
                rows.add(row);
            }
        }
        return rows;
    }

    /** Red boxes around rows of the open popup ("@SaveToGallery,@Forward", groups split by "|"), gone after 0.94 s of clip time. */
    static void highlight(JSONObject params) {
        final String spec = params != null ? params.optString("items", "") : "";
        for (String group : spec.split("\\|")) {
            final ArrayList<View> rows = rows(group);
            if (rows.isEmpty()) {
                continue;
            }
            final ViewGroup parent = (ViewGroup) rows.get(0).getParent();
            final RectF box = new RectF(rows.get(0).getLeft(), rows.get(0).getTop(), rows.get(0).getRight(), rows.get(0).getBottom());
            for (View row : rows) {
                box.union(row.getLeft(), row.getTop(), row.getRight(), row.getBottom());
            }
            box.inset(AndroidUtilities.dp(4), AndroidUtilities.dp(1));
            final Box drawable = new Box(box);
            drawable.setBounds(0, 0, parent.getWidth(), parent.getHeight());
            parent.getOverlay().add(drawable);
            final ValueAnimator a = ValueAnimator.ofFloat(0f, 1f);
            a.setDuration(940);
            a.setInterpolator(t -> t);
            a.addUpdateListener(v -> {
                drawable.t = v.getAnimatedFraction();
                drawable.invalidateSelf();
                parent.invalidate();
            });
            a.addListener(new AnimatorListenerAdapter() {
                @Override
                public void onAnimationEnd(android.animation.Animator animation) {
                    parent.getOverlay().remove(drawable);
                }
            });
            a.start();
            Log.i(TAG, "redHighlight " + group + ": " + box);
        }
    }

    private static final class Box extends Drawable {
        private static final float[] AT = {0f, 0.09f, 0.27f, 0.87f, 0.95f, 1f};
        private static final float[] FILL = {0f, 0.42f, 0.14f, 0.14f, 0.42f, 0f};
        private final RectF rect;
        private final Path right = new Path();
        private final Path left = new Path();
        private final Path dst = new Path();
        private final PathMeasure measure = new PathMeasure();
        private final Paint stroke = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final float radius = AndroidUtilities.dp(10);
        float t;

        Box(RectF rect) {
            this.rect = new RectF(rect);
            stroke.setStyle(Paint.Style.STROKE);
            stroke.setStrokeCap(Paint.Cap.ROUND);
            stroke.setStrokeWidth(AndroidUtilities.dp(2));
            stroke.setColor(0xFFFF3B30);
            fill.setColor(0xFFFF3B30);
            side(right, rect.right, 1);
            side(left, rect.left, -1);
        }

        private void side(Path p, float edge, int sign) {
            final float inner = edge - sign * radius;
            final float mid = rect.centerX();
            p.moveTo(mid, rect.top);
            p.lineTo(inner, rect.top);
            p.quadTo(edge, rect.top, edge, rect.top + radius);
            p.lineTo(edge, rect.bottom - radius);
            p.quadTo(edge, rect.bottom, inner, rect.bottom);
            p.lineTo(mid, rect.bottom);
        }

        @Override
        public void draw(Canvas canvas) {
            float alpha = 0f;
            for (int i = 1; i < AT.length; i++) {
                if (t <= AT[i]) {
                    final float k = (t - AT[i - 1]) / (AT[i] - AT[i - 1]);
                    alpha = FILL[i - 1] + (FILL[i] - FILL[i - 1]) * k;
                    break;
                }
            }
            fill.setAlpha(Math.round(255 * alpha));
            canvas.drawRoundRect(rect, radius, radius, fill);
            final float drawn = Math.min(1f, t / 0.18f);
            final float eased = 1f - (1f - drawn) * (1f - drawn);
            stroke.setAlpha(t > 0.95f ? Math.round(255 * (1f - t) / 0.05f) : 255);
            for (Path p : new Path[]{right, left}) {
                measure.setPath(p, false);
                dst.reset();
                measure.getSegment(0, measure.getLength() * eased, dst, true);
                canvas.drawPath(dst, stroke);
            }
        }

        @Override
        public void setAlpha(int alpha) {
        }

        @Override
        public void setColorFilter(ColorFilter colorFilter) {
        }

        @Override
        public int getOpacity() {
            return PixelFormat.TRANSLUCENT;
        }
    }

    /**
     * The rows dissolve in the app's message-deletion dust on a layer of their own while the popup closes the gap with an
     * animated height (stage 2, DECISIONS 52: nothing static of the rows left over the shrinking popup).
     * <p>
     * The rows' picture goes to ThanosEffect's view path through a stand-in view that is never drawn itself, in a
     * full-screen window over the popup (the popup is a window of its own). The view path releases its grains as fast as
     * the script's "dustSweep" lets them (0.05: every grain moves from the first frame, the whole width at once). Stage 1
     * used the bitmap path, which is the photo editor's eraser (4 s, grains released left to right over ~0.9 s of clip
     * time), and took the rows out of the popup on its first frame, so their picture stood over Delete and the footer
     * (delivered f504-f590).
     * <p>
     * ThanosEffect hides its source view on its first drawn frame. From that frame each row's place is an empty spacer of
     * the row's height that shrinks to 0 over params "collapseMs" (283 = 17 frames, the old clip's f503-f520) on
     * "collapseCurve" (the old clip's fit, cubic-bezier(0.35, 0.30, 0.35, 0.95)), after "collapseDelayMs" (0); Delete and
     * the footer card ride up with the layout. The popup's container takes the collapsed height as bottom padding, so the
     * popup window keeps its size while it animates (no window relayout per frame) and shrinks once, on a still frame.
     */
    static void remove(JSONObject params) {
        if (!PromoDemo.isEnabled()) {
            return;
        }
        final JSONObject p = params != null ? params : new JSONObject();
        final String items = p.optString("items", "");
        final ChatActivity chat = PromoDemoTargets.chat();
        final ArrayList<View> rows = items.isEmpty() ? new ArrayList<>() : rows(items);
        popupShowsAll = false;
        if (chat == null || rows.isEmpty() || chat.getFragmentView() == null) {
            Log.w(TAG, "removeRestrictedItems: no rows on screen");
            return;
        }
        final long collapseMs = p.optLong("collapseMs", 283);
        final long collapseDelayMs = p.optLong("collapseDelayMs", 0);
        final org.json.JSONArray curveSpec = p.optJSONArray("collapseCurve");
        final android.view.animation.Interpolator curve = curveSpec != null && curveSpec.length() == 4
                ? new org.telegram.ui.Components.CubicBezierInterpolator(curveSpec.optDouble(0), curveSpec.optDouble(1), curveSpec.optDouble(2), curveSpec.optDouble(3))
                : new org.telegram.ui.Components.CubicBezierInterpolator(0.35, 0.30, 0.35, 0.95);
        // one picture of the rows (contiguous in 13.2.0's popup), at their place on the screen
        int left = Integer.MAX_VALUE, top = Integer.MAX_VALUE, right = Integer.MIN_VALUE, bottom = Integer.MIN_VALUE;
        final int[] at = new int[2];
        for (View row : rows) {
            row.getLocationOnScreen(at);
            left = Math.min(left, at[0]);
            top = Math.min(top, at[1]);
            right = Math.max(right, at[0] + row.getWidth());
            bottom = Math.max(bottom, at[1] + row.getHeight());
        }
        final int w = Math.max(1, right - left), h = Math.max(1, bottom - top);
        final Bitmap bitmap = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
        final Canvas canvas = new Canvas(bitmap);
        for (View row : rows) {
            row.getLocationOnScreen(at);
            canvas.save();
            canvas.translate(at[0] - left, at[1] - top);
            row.draw(canvas);
            canvas.restore();
        }
        final FrameLayout host = new FrameLayout(chat.getContext());
        // the dust's window covers the rows' band with room for the grains (they drift up and sideways), not the whole
        // screen: a full-screen translucent window made the compositor shift the WHOLE frame ~1 level for single frames
        // while the dust played (takes 07:22 f516, 07:58 f512: verify "single-frame glitches")
        final int winTop = Math.max(0, top - AndroidUtilities.dp(140));
        final int winBottom = Math.min(AndroidUtilities.displaySize.y + AndroidUtilities.statusBarHeight, bottom + AndroidUtilities.dp(80));
        final PopupWindow window = new PopupWindow(host, ViewGroup.LayoutParams.MATCH_PARENT, Math.max(1, winBottom - winTop));
        window.setTouchable(false);
        window.setClippingEnabled(false);
        window.showAtLocation(chat.getFragmentView(), Gravity.TOP | Gravity.LEFT, 0, winTop);
        final ThanosEffect[] effect = new ThanosEffect[1];
        effect[0] = new ThanosEffect(chat.getContext(), () -> {
            AndroidUtilities.removeFromParent(effect[0]);
            window.dismiss();
        });
        host.addView(effect[0]);
        final boolean[] started = new boolean[1];
        final View picture = new View(chat.getContext()) {
            @Override
            protected void onDraw(Canvas cv) {
                cv.drawBitmap(bitmap, 0, 0, null);
            }

            @Override
            public void setVisibility(int visibility) {
                super.setVisibility(visibility);
                if (visibility == View.GONE && !started[0]) {
                    // ThanosEffect's first drawn frame (or its no-GL fallback): the grains stand where the rows were
                    started[0] = true;
                    for (View row : rows) {
                        row.setAlpha(0f);
                    }
                    if (collapseDelayMs > 0) {
                        AndroidUtilities.runOnUIThread(() -> collapse(rows, collapseMs, curve), PromoDemo.scaledDuration(collapseDelayMs));
                    } else {
                        collapse(rows, collapseMs, curve);
                    }
                }
            }
        };
        picture.setVisibility(View.INVISIBLE);
        final FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(w, h, Gravity.TOP | Gravity.LEFT);
        lp.leftMargin = left;
        lp.topMargin = top - winTop;
        host.addView(picture, lp);
        picture.measure(View.MeasureSpec.makeMeasureSpec(w, View.MeasureSpec.EXACTLY), View.MeasureSpec.makeMeasureSpec(h, View.MeasureSpec.EXACTLY));
        picture.layout(left, top - winTop, left + w, top - winTop + h);
        effect[0].animate(picture, 1f, () -> effect[0].kill());
        Log.i(TAG, "removeRestrictedItems: " + rows.size() + " rows, " + w + "x" + h + " px at " + left + "," + top + ", collapse " + collapseMs + " ms");
    }

    /** Each row's place becomes an empty spacer of the row's height that shrinks to 0 (see {@link #remove}). */
    private static void collapse(ArrayList<View> rows, long durationMs, android.view.animation.Interpolator curve) {
        ViewGroup container = null; // the popup window's content: the popup and the footer card
        for (android.view.ViewParent p = rows.get(0).getParent(); p instanceof View; p = p.getParent()) {
            if (p instanceof org.telegram.ui.Components.ChatScrimPopupContainerLayout) {
                container = (ViewGroup) p;
                break;
            }
        }
        final ViewGroup box = container;
        final int padLeft = box != null ? box.getPaddingLeft() : 0;
        final int padTop = box != null ? box.getPaddingTop() : 0;
        final int padRight = box != null ? box.getPaddingRight() : 0;
        final int padBottom = box != null ? box.getPaddingBottom() : 0;
        final ArrayList<View> spacers = new ArrayList<>();
        final ArrayList<Integer> heights = new ArrayList<>();
        int total = 0;
        for (View row : rows) {
            final ViewGroup parent = row.getParent() instanceof ViewGroup ? (ViewGroup) row.getParent() : null;
            if (parent != null && row.getVisibility() != View.GONE) {
                final View spacer = new View(row.getContext());
                // the row's own width, not 0: the popup's LinearLayout (WRAP_CONTENT) takes its width from its children,
                // and once one child is not MATCH_PARENT it uses only the non-matching ones (alternativeMaxWidth) — a
                // 0-wide spacer made the list 0 px wide, and Reply / Delete vanished for the whole collapse (take
                // pn_and_dbg, 2026-11-15: after the first layout pass Reply w=0, Delete w=0; cut f504-f521)
                parent.addView(spacer, parent.indexOfChild(row), new android.widget.LinearLayout.LayoutParams(row.getWidth(), row.getHeight()));
                spacers.add(spacer);
                heights.add(row.getHeight());
                total += row.getHeight();
            }
            row.setVisibility(View.GONE);
            row.setAlpha(1f);
        }
        final int sum = total;
        final ValueAnimator a = ValueAnimator.ofFloat(0f, 1f);
        a.setDuration(Math.max(1, durationMs)); // clip ms: the take's animator duration scale slows it with the clip
        a.setInterpolator(curve);
        a.addUpdateListener(v -> {
            final float k = 1f - (float) v.getAnimatedValue();
            int kept = 0;
            for (int i = 0; i < spacers.size(); i++) {
                final int hh = Math.round(heights.get(i) * k);
                spacers.get(i).getLayoutParams().height = hh;
                spacers.get(i).requestLayout();
                kept += hh;
            }
            if (box != null) {
                box.setPadding(padLeft, padTop, padRight, padBottom + sum - kept);
            }
        });
        a.addListener(new AnimatorListenerAdapter() {
            @Override
            public void onAnimationEnd(android.animation.Animator animation) {
                for (View s : spacers) {
                    AndroidUtilities.removeFromParent(s);
                }
                if (box != null) {
                    box.setPadding(padLeft, padTop, padRight, padBottom);
                }
                Log.i(TAG, "removeRestrictedItems: popup collapsed by " + sum + " px" + (box == null ? " (no container: the window resized per frame)" : ""));
            }
        });
        a.start();
    }

    static void setMessagesHidden(boolean hidden) {
        final ChatActivity chat = PromoDemoTargets.chat();
        if (chat != null && chat.getChatListView() != null) {
            chat.getChatListView().setAlpha(hidden ? 0f : 1f);
        }
    }

    /** Sharing back on, the pill gone: the start state, under the finisher's scene. */
    static void reset() {
        popupShowsAll = false;
        final int account = UserConfig.selectedAccount;
        final MessagesController mc = MessagesController.getInstance(account);
        if (serviceId != 0) {
            final ArrayList<Integer> ids = new ArrayList<>();
            ids.add(serviceId);
            mc.deleteMessages(ids, null, null, serviceDialog, 0, false, 0, true);
            final TLRPC.UserFull full = mc.getUserFull(serviceDialog);
            if (full != null) {
                full.noforwards_my_enabled = false;
                NotificationCenter.getInstance(account).postNotificationName(NotificationCenter.userInfoDidLoad, serviceDialog, full);
            }
            Log.i(TAG, "resetNoForwards: message " + serviceId + " deleted");
            serviceId = 0;
        }
    }
}
