package org.telegram.messenger.promodemo;

import android.animation.ValueAnimator;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.util.Log;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.ImageView;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.ImageReceiver;
import org.telegram.messenger.MessageObject;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.NotificationCenter;
import org.telegram.messenger.UserConfig;
import org.telegram.messenger.Utilities;
import org.telegram.tgnet.TLRPC;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.Cells.ChatMessageCell;
import org.telegram.ui.ChatActivity;
import org.telegram.ui.Components.CubicBezierInterpolator;
import org.telegram.ui.ProfileActivity;

import java.util.ArrayList;

/**
 * The peer_colors clip (pipeline/clips/peer_colors). Profile {@code "fullPeerColors": true} seeds the 21 name colours and
 * the 16 profile colours (the iOS take's authored palette; help.getPeerColors never answers offline); a contact's
 * {@code nameColor} / {@code backgroundEmoji} / {@code profileColor} / {@code profileBackgroundEmoji} (customEmoji names)
 * become user.color / user.profile_color. The colour studio (the old clip's mock-up, built from the app's own pieces):
 * {@code studioIn {peer, message, cardBottom, profileCardBottom, zoom, zoomCenterY, namePatterns, profilePatterns}} blurs
 * the chat, zooms the contact's message with its avatar and pops a card of name-colour swatches in; a swatch recolours
 * the contact on touch-down (name, quote, link preview, pattern) and the zoomed copy cross-fades; the avatar opens the
 * profile with a frosted card of profile colours (a child of the profile's view: it slides with the push).
 * {@code studioOut}, {@code resetPeerColors {peer, nameColor, backgroundEmoji | profileColor, profileBackgroundEmoji}}.
 * Targets {@code studio.name:rXcY}, {@code studio.profile:rXcY} (1-based), {@code studio.avatar}.
 */
public final class PromoDemoPeerColors {

    private static final String TAG = PromoDemo.TAG;

    /** Name colours 0–20 (1–3 colours). */
    private static final int[][] NAME = {
            {0xcc5049}, {0xd67722}, {0x955cdb}, {0x40a920}, {0x309eba}, {0x368ad1}, {0xc7508b},
            {0xe15052, 0xf9ae63}, {0xe0802b, 0xfac534}, {0xa05ff3, 0xf48fff}, {0x27a910, 0xa7dc57}, {0x27acce, 0x82e8d6}, {0x3391d4, 0x7dd3f0}, {0xdd4371, 0xffbe9f},
            {0x247bed, 0xf04856, 0xffffff}, {0xd67722, 0x1ea011, 0xffffff}, {0x179e42, 0xe84a3f, 0xffffff}, {0x2894af, 0x6fc456, 0xffffff}, {0x0c9ab3, 0xffad95, 0xffe6b5}, {0x7757d6, 0xf79610, 0xffde8e}, {0x1585cf, 0xf2ab1d, 0xffffff}
    };
    /** Profile colours 0–15: accent, gradient top, gradient bottom. */
    private static final int[][] PROFILE = {
            {0xba5650, 0xe8706f, 0xba5650}, {0xc27c3e, 0xf0a35a, 0xc27c3e}, {0x956ac8, 0xa37bf5, 0x7d5ce0}, {0x49a355, 0x5cc47d, 0x3aa85c},
            {0x3e97ad, 0x56c3dc, 0x2ea6c4}, {0x5a8fbb, 0x6c9edd, 0x5c6ec9}, {0xb85378, 0xe97fb6, 0xd95a9a}, {0x7f8b95, 0x9aa5ae, 0x7f8b95},
            {0xc9565d, 0xd97c57, 0xc9565d}, {0xcf7244, 0xe0a85a, 0xcf7244}, {0x9662d4, 0xc27ad8, 0x8a5fd0}, {0x3d9755, 0x89a650, 0x3d9755},
            {0x3d95ba, 0x50ad98, 0x3d95ba}, {0x538bc2, 0x4da8bd, 0x538bc2}, {0xb04f74, 0xd1666d, 0xb04f74}, {0x637482, 0x7b8a97, 0x637482}
    };
    private static final int[][] NAME_GRID = {{0, 1, 2, 3, 4, 5, 6}, {7, 8, 9, 10, 11, 12, 13}, {14, 15, 16, 17, 18, 19, 20}};
    private static final int[][] PROFILE_GRID = {{5, 3, 1, 0, 2, 4, 6, 7}, {13, 11, 9, 8, 10, 12, 14, 15}};

    private PromoDemoPeerColors() {
    }

    private static int account() {
        return UserConfig.selectedAccount;
    }

    // ---- seeding

    /** The full palette (profile "fullPeerColors": true), set on MessagesController as help.getPeerColors would. */
    static void seedPalette(PromoDemoProfile profile) {
        if (profile == null || profile.raw == null || !profile.raw.optBoolean("fullPeerColors", false)) {
            return;
        }
        final TLRPC.TL_help_peerColors names = new TLRPC.TL_help_peerColors();
        for (int id = 0; id < NAME.length; id++) {
            final TLRPC.TL_help_peerColorSet set = new TLRPC.TL_help_peerColorSet();
            for (int c : NAME[id]) {
                set.colors.add(c);
            }
            final TLRPC.TL_help_peerColorOption o = new TLRPC.TL_help_peerColorOption();
            o.color_id = id;
            o.colors = set;
            o.dark_colors = set;
            o.flags |= 2 | 4;
            names.colors.add(o);
        }
        final TLRPC.TL_help_peerColors profiles = new TLRPC.TL_help_peerColors();
        for (int id = 0; id < PROFILE.length; id++) {
            final TLRPC.TL_help_peerColorProfileSet set = new TLRPC.TL_help_peerColorProfileSet();
            set.palette_colors.add(PROFILE[id][0]);
            set.palette_colors.add(PROFILE[id][0]);
            set.bg_colors.add(PROFILE[id][1]);
            set.bg_colors.add(PROFILE[id][2]);
            set.story_colors.add(PROFILE[id][1]);
            set.story_colors.add(PROFILE[id][2]);
            final TLRPC.TL_help_peerColorOption o = new TLRPC.TL_help_peerColorOption();
            o.color_id = id;
            o.colors = set;
            o.dark_colors = set;
            o.flags |= 2 | 4;
            profiles.colors.add(o);
        }
        final MessagesController mc = MessagesController.getInstance(account());
        mc.peerColors = MessagesController.PeerColors.fromTL(MessagesController.PeerColors.TYPE_NAME, names);
        mc.profilePeerColors = MessagesController.PeerColors.fromTL(MessagesController.PeerColors.TYPE_PROFILE, profiles);
        Log.i(TAG, "peer colours: " + NAME.length + " name + " + PROFILE.length + " profile colours");
    }

    private static TLRPC.TL_peerColor color(PromoDemoSeeder seeder, int id, String pattern) {
        final TLRPC.TL_peerColor c = new TLRPC.TL_peerColor();
        c.color = id;
        c.flags |= 1;
        if (pattern != null && !pattern.isEmpty() && seeder != null) {
            final TLRPC.Document d = seeder.customEmoji(pattern, "⭐");
            if (d != null) {
                c.background_emoji_id = d.id;
                c.flags |= 2;
            }
        }
        return c;
    }

    /** A contact's {@code nameColor} (+ backgroundEmoji) and {@code profileColor} (+ profileBackgroundEmoji), with nameColor set. */
    static void userColors(PromoDemoSeeder seeder, TLRPC.User u, JSONObject raw) {
        if (raw == null || !raw.has("nameColor")) {
            return;
        }
        u.color = color(seeder, raw.optInt("nameColor"), raw.optString("backgroundEmoji", null));
        u.flags2 |= 256;
        if (raw.has("profileColor")) {
            u.profile_color = color(seeder, raw.optInt("profileColor"), raw.optString("profileBackgroundEmoji", null));
            u.flags2 |= 512;
        }
    }

    // ---- the studio

    private static FrameLayout container;
    private static FrameLayout zoomView;
    private static ImageView bubbleView;
    private static final RectF avatarRect = new RectF();
    private static Card nameCard, profileCard;
    private static long userId;
    private static String messagePrefix;
    private static final ArrayList<String> namePatterns = new ArrayList<>(), profilePatterns = new ArrayList<>();
    private static int namePick, profilePick;
    private static float profileCardBottom;

    /** Real ms for a delay (postDelayed runs on the real clock; animators are slowed by animator_duration_scale). */
    private static long scaled(long ms) {
        return PromoDemo.scaledDuration(ms);
    }

    private static ChatMessageCell cell() {
        final ChatActivity chat = PromoDemoTargets.chat();
        if (chat == null || messagePrefix == null) {
            return null;
        }
        final MessageObject m = PromoDemoTargets.message(chat, 0, messagePrefix, "chat.message:" + messagePrefix);
        return PromoDemoTargets.cellOf(chat, m);
    }

    /** The snapshot's rect (root coordinates): the cell and its avatar (whose coordinates are the list's). */
    private static final RectF snapRect = new RectF();
    private static final int[] listOffset = new int[2];

    private static void measure(ChatMessageCell cell, View root) {
        final int[] rootLoc = new int[2], cellLoc = new int[2], listLoc = new int[2];
        root.getLocationOnScreen(rootLoc);
        cell.getLocationOnScreen(cellLoc);
        ((View) cell.getParent()).getLocationOnScreen(listLoc);
        snapRect.set(cellLoc[0] - rootLoc[0], cellLoc[1] - rootLoc[1], cellLoc[0] - rootLoc[0] + cell.getWidth(), cellLoc[1] - rootLoc[1] + cell.getHeight());
        listOffset[0] = listLoc[0] - rootLoc[0];
        listOffset[1] = listLoc[1] - rootLoc[1];
        final ImageReceiver av = cell.getAvatarImage();
        avatarRect.setEmpty();
        if (av != null && av.getVisible()) {
            final RectF a = new RectF(listOffset[0] + av.getImageX(), listOffset[1] + av.getImageY(), listOffset[0] + av.getImageX2(), listOffset[1] + av.getImageY2());
            snapRect.union(a);
            avatarRect.set(a);
        }
        // the avatar in the snapshot's coordinates
        if (!avatarRect.isEmpty()) {
            avatarRect.offset(-snapRect.left, -snapRect.top);
        }
    }

    /** The cell drawn into a bitmap with its avatar (the list draws group avatars apart), over snapRect. */
    private static Bitmap snapshot(ChatMessageCell cell, View root) {
        final int[] rootLoc = new int[2], cellLoc = new int[2];
        root.getLocationOnScreen(rootLoc);
        cell.getLocationOnScreen(cellLoc);
        final Bitmap b = Bitmap.createBitmap(Math.max(1, (int) snapRect.width()), Math.max(1, (int) snapRect.height()), Bitmap.Config.ARGB_8888);
        final Canvas c = new Canvas(b);
        c.save();
        c.translate(cellLoc[0] - rootLoc[0] - snapRect.left, cellLoc[1] - rootLoc[1] - snapRect.top);
        cell.draw(c);
        // stage 2 (DECISIONS 58): the inline custom emoji (the 🦊 after "Sample tags below") are drawn by the list in a
        // separate pass, not by the cell's draw — the zoomed copy lost them
        cell.drawAnimatedEmojis(c, 1f);
        c.restore();
        final ImageReceiver av = cell.getAvatarImage();
        if (av != null && av.getVisible()) {
            c.save();
            c.translate(listOffset[0] - snapRect.left, listOffset[1] - snapRect.top);
            av.draw(c);
            c.restore();
        }
        return b;
    }

    private static void studioIn(JSONObject params) {
        final ChatActivity chat = PromoDemoTargets.chat();
        if (chat == null || !(chat.getFragmentView() instanceof ViewGroup)) {
            throw new PromoDemoTargets.NotFound("studioIn: no chat open");
        }
        userId = PromoDemoScript.dialogId(params.optString("peer", ""));
        messagePrefix = params.optString("message", "");
        list(params.optJSONArray("namePatterns"), namePatterns);
        list(params.optJSONArray("profilePatterns"), profilePatterns);
        namePick = profilePick = 0;
        profileCardBottom = (float) params.optDouble("profileCardBottom", params.optDouble("cardBottom", 589));
        final ChatMessageCell cell = cell();
        if (cell == null) {
            throw new PromoDemoTargets.NotFound("studioIn: the message '" + messagePrefix + "' is not on screen");
        }
        final ViewGroup root = (ViewGroup) chat.getFragmentView();
        final int[] rootLoc = new int[2];
        root.getLocationOnScreen(rootLoc);

        // the blurred chat
        final int k = 6;
        final Bitmap small = Bitmap.createBitmap(Math.max(1, root.getWidth() / k), Math.max(1, root.getHeight() / k), Bitmap.Config.ARGB_8888);
        final Canvas sc = new Canvas(small);
        sc.scale(1f / k, 1f / k);
        root.draw(sc);
        Utilities.stackBlurBitmap(small, 12);
        measure(cell, root);
        final Bitmap bubble = snapshot(cell, root);

        container = new FrameLayout(root.getContext()) {
            @Override
            public boolean onTouchEvent(MotionEvent e) {
                if (e.getAction() == MotionEvent.ACTION_DOWN && zoomView != null) {
                    final RectF r = zoomedAvatar();
                    if (r != null && r.contains(e.getX(), e.getY())) {
                        openProfile();
                    }
                }
                return true; // nothing reaches the chat under the studio
            }
        };
        final ImageView blur = new ImageView(root.getContext());
        blur.setScaleType(ImageView.ScaleType.FIT_XY);
        blur.setImageBitmap(small);
        blur.setAlpha(0f);
        container.addView(blur, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        final View tint = new View(root.getContext());
        tint.setBackgroundColor(0x2EFFFFFF);
        tint.setAlpha(0f);
        container.addView(tint, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        // the message with its avatar, zoomed about the bubble + avatar's centre to (width / 2, zoomCenterY)
        final int[] cellLoc = new int[2];
        cell.getLocationOnScreen(cellLoc);
        zoomView = new FrameLayout(root.getContext());
        bubbleView = new ImageView(root.getContext());
        bubbleView.setImageBitmap(bubble);
        zoomView.addView(bubbleView, new FrameLayout.LayoutParams((int) snapRect.width(), (int) snapRect.height()));
        final FrameLayout.LayoutParams zlp = new FrameLayout.LayoutParams((int) snapRect.width(), (int) snapRect.height());
        zlp.leftMargin = (int) snapRect.left;
        zlp.topMargin = (int) snapRect.top;
        container.addView(zoomView, zlp);
        final float cx = cellLoc[0] - rootLoc[0] - snapRect.left, cy = cellLoc[1] - rootLoc[1] - snapRect.top;
        final RectF focus = new RectF(cx + cell.getBackgroundDrawableLeft(), cy + cell.getBackgroundDrawableTop(), cx + cell.getBackgroundDrawableRight(), cy + cell.getBackgroundDrawableBottom());
        if (!avatarRect.isEmpty()) {
            focus.union(avatarRect);
        }
        final float zoom = (float) params.optDouble("zoom", 1.12);
        zoomView.setPivotX(focus.centerX());
        zoomView.setPivotY(focus.centerY());
        final float dx = root.getWidth() / 2f - (zlp.leftMargin + focus.centerX());
        final float dy = AndroidUtilities.dp((float) params.optDouble("zoomCenterY", 230)) - rootLoc[1] - (zlp.topMargin + focus.centerY());

        nameCard = new Card(root.getContext(), NAME_GRID, false);
        nameCard.select(user() != null && user().color != null ? user().color.color : -1, false);
        final FrameLayout.LayoutParams clp = new FrameLayout.LayoutParams(nameCard.widthPx(), nameCard.heightPx());
        clp.leftMargin = (root.getWidth() - nameCard.widthPx()) / 2;
        clp.topMargin = AndroidUtilities.dp((float) params.optDouble("cardBottom", 589)) - rootLoc[1] - nameCard.heightPx();
        container.addView(nameCard, clp);
        root.addView(container, new ViewGroup.LayoutParams(root.getWidth(), root.getHeight()));
        // the chat's content view lays its children out below its own bars: the container is pinned to the root's origin
        container.addOnLayoutChangeListener((v, l, t, r, b, ol, ot, or, ob) -> {
            v.setTranslationX(-l);
            v.setTranslationY(-t);
        });

        blur.animate().alpha(1f).setDuration(430).setInterpolator(CubicBezierInterpolator.EASE_BOTH).start();
        tint.animate().alpha(1f).setDuration(430).setInterpolator(CubicBezierInterpolator.EASE_BOTH).start();
        zoomView.animate().translationX(dx).translationY(dy).scaleX(zoom).scaleY(zoom).setDuration(430).setInterpolator(CubicBezierInterpolator.EASE_BOTH).start();
        nameCard.setScaleX(0.2f);
        nameCard.setScaleY(0.2f);
        nameCard.setAlpha(0f);
        nameCard.animate().scaleX(1f).scaleY(1f).alpha(1f).setStartDelay(80).setDuration(300)
                .setInterpolator(new android.view.animation.OvershootInterpolator(1.6f)).start();
        PromoDemoScript.log(PromoDemoScript.obj("event", "studioIn", "cell", cellLoc[0] + "," + cellLoc[1] + " " + cell.getWidth() + "x" + cell.getHeight(),
                "root", rootLoc[0] + "," + rootLoc[1] + " " + root.getWidth() + "x" + root.getHeight(), "list", listOffset[0] + "," + listOffset[1],
                "snap", snapRect.toShortString(), "avatar", avatarRect.toShortString(), "focus", focus.toShortString(), "card", clp.leftMargin + "," + clp.topMargin));
    }

    /** The avatar's rect in the container (after the zoom's transform), or null. */
    private static RectF zoomedAvatar() {
        if (zoomView == null || avatarRect.isEmpty()) {
            return null;
        }
        final float[] pts = {avatarRect.left, avatarRect.top, avatarRect.right, avatarRect.bottom};
        zoomView.getMatrix().mapPoints(pts);
        final float ox = zoomView.getLeft(), oy = zoomView.getTop();
        return new RectF(pts[0] + ox, pts[1] + oy, pts[2] + ox, pts[3] + oy);
    }

    private static void list(JSONArray a, ArrayList<String> out) {
        out.clear();
        for (int i = 0; a != null && i < a.length(); i++) {
            out.add(a.optString(i));
        }
    }

    private static TLRPC.User user() {
        return userId > 0 ? MessagesController.getInstance(account()).getUser(userId) : null;
    }

    private static void apply(Integer nameColor, String pattern, Integer profileColor, String profilePattern) {
        final TLRPC.User u = user();
        if (u == null) {
            return;
        }
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        if (nameColor != null) {
            u.color = color(seeder, nameColor, pattern);
            u.flags2 |= 256;
        }
        if (profileColor != null) {
            u.profile_color = color(seeder, profileColor, profilePattern);
            u.flags2 |= 512;
        }
        MessagesController.getInstance(account()).putUser(u, false, true);
        if (nameColor != null) {
            final ChatActivity chat = PromoDemoTargets.chat();
            if (chat != null) {
                for (MessageObject m : chat.messages) {
                    if (m != null && m.getFromChatId() == userId) {
                        m.forceUpdate = true;
                    }
                }
            }
        }
        NotificationCenter.getInstance(account()).postNotificationName(NotificationCenter.updateInterfaces, MessagesController.UPDATE_MASK_NAME);
    }

    private static void pickName(int id) {
        if (nameCard != null) {
            nameCard.select(id, true);
        }
        final String pattern = namePatterns.isEmpty() ? null : namePatterns.get(namePick % namePatterns.size());
        namePick++;
        apply(id, pattern, null, null);
        PromoDemoScript.log(PromoDemoScript.obj("event", "studio name colour", "id", id, "pattern", pattern));
        AndroidUtilities.runOnUIThread(PromoDemoPeerColors::refreshBubble, scaled(120));
    }

    /** The zoomed copy cross-fades to the re-rendered message. */
    private static void refreshBubble() {
        final ChatMessageCell cell = cell();
        if (cell == null || zoomView == null || bubbleView == null) {
            return;
        }
        final ChatActivity chat = PromoDemoTargets.chat();
        if (chat == null || chat.getFragmentView() == null) {
            return;
        }
        final ImageView old = bubbleView;
        final ImageView next = new ImageView(zoomView.getContext());
        next.setImageBitmap(snapshot(cell, chat.getFragmentView()));
        next.setAlpha(0f);
        zoomView.addView(next, new FrameLayout.LayoutParams((int) snapRect.width(), (int) snapRect.height()));
        bubbleView = next;
        next.animate().alpha(1f).setDuration(150).withEndAction(() -> {
            if (old.getParent() != null) {
                ((ViewGroup) old.getParent()).removeView(old);
            }
        }).start();
    }

    /** True while the studio pushes the profile (ProfileActivity.needDelayOpenAnimation: no open delay). */
    public static boolean openingProfile;

    private static void openProfile() {
        final ChatActivity chat = PromoDemoTargets.chat();
        if (chat == null || userId == 0) {
            return;
        }
        final long t0 = android.os.SystemClock.uptimeMillis();
        final ProfileActivity profile = ProfileActivity.of(userId);
        final long t1 = android.os.SystemClock.uptimeMillis();
        openingProfile = true;
        try {
            chat.presentFragment(profile);
        } finally {
            openingProfile = false;
        }
        final long t2 = android.os.SystemClock.uptimeMillis();
        PromoDemoScript.log(PromoDemoScript.obj("event", "studio openProfile", "ofMs", t1 - t0, "presentMs", t2 - t1));
        profile.getFragmentView().getViewTreeObserver().addOnPreDrawListener(new android.view.ViewTreeObserver.OnPreDrawListener() {
            @Override
            public boolean onPreDraw() {
                profile.getFragmentView().getViewTreeObserver().removeOnPreDrawListener(this);
                PromoDemoScript.log(PromoDemoScript.obj("event", "studio profile first draw", "afterMs", android.os.SystemClock.uptimeMillis() - t0));
                return true;
            }
        });
        AndroidUtilities.runOnUIThread(() -> showProfileCard(profile), 1);
    }

    private static void showProfileCard(BaseFragment profile) {
        final View v = profile.getFragmentView();
        if (!(v instanceof ViewGroup)) {
            PromoDemoScript.log(PromoDemoScript.obj("event", "studio profile card", "error", "the profile has no view"));
            return;
        }
        final ViewGroup root = (ViewGroup) v;
        profileCard = new Card(root.getContext(), PROFILE_GRID, true);
        final TLRPC.User u = user();
        profileCard.select(u != null && u.profile_color != null ? u.profile_color.color : -1, false);
        final int width = root.getWidth() > 0 ? root.getWidth() : AndroidUtilities.displaySize.x;
        final FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(profileCard.widthPx(), profileCard.heightPx());
        lp.leftMargin = (width - profileCard.widthPx()) / 2;
        lp.topMargin = AndroidUtilities.dp(profileCardBottom) - profileCard.heightPx();
        lp.gravity = android.view.Gravity.TOP | android.view.Gravity.LEFT;
        root.addView(profileCard, lp);
        profileCard.setScaleX(0.2f);
        profileCard.setScaleY(0.2f);
        profileCard.setAlpha(0f);
        profileCard.animate().scaleX(1f).scaleY(1f).alpha(1f).setStartDelay(200).setDuration(250)
                .setInterpolator(new android.view.animation.OvershootInterpolator(1.3f)).start();
    }

    private static void pickProfile(int id) {
        ViewGroup root = null;
        ImageView fadeOverlay = null;
        if (profileCard != null && profileCard.getParent() instanceof ViewGroup) {
            root = (ViewGroup) profileCard.getParent();
            final int w = root.getWidth(), h = Math.min(root.getHeight(), AndroidUtilities.dp(603));
            if (w > 0 && h > 0) {
                try {
                    final int prevVis = profileCard.getVisibility();
                    profileCard.setVisibility(View.INVISIBLE);
                    final Bitmap bmp = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
                    final Canvas c = new Canvas(bmp);
                    root.draw(c);
                    profileCard.setVisibility(prevVis);
                    fadeOverlay = new ImageView(root.getContext());
                    fadeOverlay.setImageBitmap(bmp);
                    fadeOverlay.setScaleType(ImageView.ScaleType.FIT_XY);
                    final int idx = root.indexOfChild(profileCard);
                    root.addView(fadeOverlay, Math.max(0, idx), new FrameLayout.LayoutParams(w, h));
                } catch (Throwable ignore) {
                    profileCard.setVisibility(View.VISIBLE);
                    fadeOverlay = null;
                }
            }
            profileCard.select(id, true);
        }
        final String pattern = profilePatterns.isEmpty() ? null : profilePatterns.get(profilePick % profilePatterns.size());
        profilePick++;
        apply(null, null, id, pattern);
        if (fadeOverlay != null) {
            final ImageView ov = fadeOverlay;
            ov.animate().alpha(0f).setDuration(200).setInterpolator(CubicBezierInterpolator.EASE_OUT_QUINT)
                    .withEndAction(() -> {
                        if (ov.getParent() instanceof ViewGroup) {
                            ((ViewGroup) ov.getParent()).removeView(ov);
                        }
                    }).start();
        }
        PromoDemoScript.log(PromoDemoScript.obj("event", "studio profile colour", "id", id, "pattern", pattern));
    }

    private static void studioOut() {
        if (container != null && container.getParent() != null) {
            ((ViewGroup) container.getParent()).removeView(container);
        }
        container = null;
        zoomView = null;
        bubbleView = null;
        nameCard = null;
        // the profile card stays: it leaves with the profile's pop
    }

    static void command(String name, JSONObject params) {
        switch (name) {
            case "studioIn":
                PromoDemoScript.ui(() -> {
                    studioIn(params != null ? params : new JSONObject());
                    return null;
                });
                break;
            case "studioOut":
                PromoDemoScript.ui(() -> {
                    studioOut();
                    return null;
                });
                break;
            case "resetPeerColors": {
                final JSONObject p = params != null ? params : new JSONObject();
                PromoDemoScript.ui(() -> {
                    if (userId == 0) {
                        userId = PromoDemoScript.dialogId(p.optString("peer", ""));
                    }
                    apply(p.has("nameColor") ? p.optInt("nameColor") : null, p.optString("backgroundEmoji", null),
                            p.has("profileColor") ? p.optInt("profileColor") : null, p.optString("profileBackgroundEmoji", null));
                    return null;
                });
                PromoDemoScript.log(PromoDemoScript.obj("event", "resetPeerColors"));
                break;
            }
        }
    }

    /** studio.name:rXcY, studio.profile:rXcY, studio.avatar — a point in the window. */
    static PromoDemoAutopilot.Point target(String element, String label, String target) {
        if ("avatar".equals(element)) {
            final RectF r = zoomedAvatar();
            if (r == null || container == null) {
                throw new PromoDemoTargets.NotFound(target + ": no studio avatar");
            }
            final int[] loc = new int[2];
            container.getLocationInWindow(loc);
            return new PromoDemoAutopilot.Point(loc[0] + r.centerX(), loc[1] + r.centerY(), container.getRootView());
        }
        final Card card = "name".equals(element) ? nameCard : "profile".equals(element) ? profileCard : null;
        if (card == null || card.getParent() == null || label == null || !label.startsWith("r") || !label.contains("c")) {
            throw new PromoDemoTargets.NotFound(target + ": no studio card / swatch");
        }
        final int row = Integer.parseInt(label.substring(1, label.indexOf('c'))) - 1;
        final int col = Integer.parseInt(label.substring(label.indexOf('c') + 1)) - 1;
        final RectF r = card.swatch(row, col);
        if (r == null) {
            throw new PromoDemoTargets.NotFound(target + ": no swatch " + label);
        }
        // the card's resting place (its layout margins: the root sits at the window's origin), not where a push or the
        // pop-in animation shows it while the target resolves ahead of the beat
        final FrameLayout.LayoutParams lp = (FrameLayout.LayoutParams) card.getLayoutParams();
        return new PromoDemoAutopilot.Point(lp.leftMargin + r.centerX(), lp.topMargin + r.centerY(), card.getRootView());
    }

    /** A card of swatches (the app's PeerColorGrid look: split circles, the 3rd colour as a rotated square, a ring when selected). */
    private static final class Card extends View {
        private final int[][] grid;
        private final boolean profile;
        private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG), ring = new Paint(Paint.ANTI_ALIAS_FLAG), bg = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path clip = new Path(), half = new Path();
        private final float width, icon, side = 12, top = 14, rowSpacing = 10, spacing;
        private int selected = -1, previous = -1;
        private float t = 1f;

        Card(android.content.Context context, int[][] grid, boolean profile) {
            super(context);
            this.grid = grid;
            this.profile = profile;
            final int perRow = grid[0].length;
            width = 370;
            icon = perRow >= 8 ? 36 : 40;
            spacing = (float) Math.floor((width - side * 2 - icon * perRow) / (perRow - 1));
            ring.setStyle(Paint.Style.STROKE);
            ring.setStrokeWidth(AndroidUtilities.dp(2));
            bg.setColor(profile ? 0xD8FFFFFF : 0xFFFFFFFF);
            if (!profile) {
                setElevation(AndroidUtilities.dp(4));
            }
            setOutlineProvider(new android.view.ViewOutlineProvider() {
                @Override
                public void getOutline(View view, android.graphics.Outline outline) {
                    outline.setRoundRect(0, 0, view.getWidth(), view.getHeight(), AndroidUtilities.dp(14));
                }
            });
        }

        int widthPx() {
            return AndroidUtilities.dp(width);
        }

        int heightPx() {
            return AndroidUtilities.dp(top * 2 + icon * grid.length + rowSpacing * (grid.length - 1));
        }

        RectF swatch(int row, int col) {
            if (row < 0 || row >= grid.length || col < 0 || col >= grid[row].length) {
                return null;
            }
            final float x = AndroidUtilities.dp(side + col * (icon + spacing)), y = AndroidUtilities.dp(top + row * (icon + rowSpacing));
            return new RectF(x, y, x + AndroidUtilities.dp(icon), y + AndroidUtilities.dp(icon));
        }

        void select(int id, boolean animated) {
            previous = selected;
            selected = id;
            if (!animated) {
                t = 1f;
                invalidate();
                return;
            }
            final ValueAnimator a = ValueAnimator.ofFloat(0f, 1f);
            a.setDuration(200);
            a.setInterpolator(CubicBezierInterpolator.EASE_OUT);
            a.addUpdateListener(an -> {
                t = (float) an.getAnimatedValue();
                invalidate();
            });
            a.start();
        }

        @Override
        public boolean onTouchEvent(MotionEvent e) {
            if (e.getAction() == MotionEvent.ACTION_DOWN) {
                for (int r = 0; r < grid.length; r++) {
                    for (int c = 0; c < grid[r].length; c++) {
                        final RectF s = swatch(r, c);
                        s.inset(-AndroidUtilities.dp(4), -AndroidUtilities.dp(4));
                        if (s.contains(e.getX(), e.getY())) {
                            if (profile) {
                                pickProfile(grid[r][c]);
                            } else {
                                pickName(grid[r][c]);
                            }
                            return true;
                        }
                    }
                }
            }
            return true;
        }

        @Override
        protected void onDraw(Canvas canvas) {
            final float rr = AndroidUtilities.dp(14);
            canvas.drawRoundRect(0, 0, getWidth(), getHeight(), rr, rr, bg);
            for (int r = 0; r < grid.length; r++) {
                for (int c = 0; c < grid[r].length; c++) {
                    final int id = grid[r][c];
                    final RectF s = swatch(r, c);
                    final float sel = id == selected ? t : id == previous ? 1f - t : 0f;
                    final int c1, c2, c3;
                    final boolean has2, has3;
                    if (profile) {
                        c1 = 0xFF000000 | PROFILE[id][1];
                        c2 = 0xFF000000 | PROFILE[id][2];
                        has2 = id >= 8;
                        c3 = 0;
                        has3 = false;
                    } else {
                        c1 = 0xFF000000 | NAME[id][0];
                        c2 = NAME[id].length > 1 ? 0xFF000000 | NAME[id][1] : c1;
                        c3 = NAME[id].length > 2 ? 0xFF000000 | NAME[id][2] : c1;
                        has2 = NAME[id].length > 1;
                        has3 = NAME[id].length > 2;
                    }
                    final float scale = 1f - 0.25f * sel;
                    canvas.save();
                    canvas.scale(scale, scale, s.centerX(), s.centerY());
                    canvas.save();
                    clip.rewind();
                    clip.addCircle(s.centerX(), s.centerY(), s.width() / 2f, Path.Direction.CW);
                    canvas.clipPath(clip);
                    fill.setColor(c1);
                    canvas.drawRect(s, fill);
                    if (has2) {
                        half.rewind();
                        half.moveTo(s.right, s.top);
                        half.lineTo(s.right, s.bottom);
                        half.lineTo(s.left, s.bottom);
                        half.close();
                        fill.setColor(c2);
                        canvas.drawPath(half, fill);
                    }
                    canvas.restore();
                    if (has3) {
                        final float q = s.width() * .315f;
                        canvas.save();
                        canvas.rotate(45f, s.centerX(), s.centerY());
                        fill.setColor(c3);
                        canvas.drawRoundRect(s.centerX() - q / 2f, s.centerY() - q / 2f, s.centerX() + q / 2f, s.centerY() + q / 2f, AndroidUtilities.dp(2.33f), AndroidUtilities.dp(2.33f), fill);
                        canvas.restore();
                    }
                    canvas.restore();
                    if (sel > 0) {
                        ring.setColor(c1);
                        ring.setAlpha((int) (255 * sel));
                        canvas.drawCircle(s.centerX(), s.centerY(), s.width() / 2f - AndroidUtilities.dp(1), ring);
                    }
                }
            }
        }
    }
}
