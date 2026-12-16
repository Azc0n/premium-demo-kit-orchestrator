package org.telegram.messenger.promodemo;

import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Rect;
import android.graphics.drawable.BitmapDrawable;
import android.graphics.drawable.Drawable;
import android.os.SystemClock;
import android.view.Choreographer;
import android.view.View;
import android.view.ViewGroup;
import android.view.ViewParent;

import androidx.recyclerview.widget.RecyclerView;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.messenger.ApplicationLoader;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ActionBar.SimpleTextView;
import org.telegram.ui.Cells.DialogCell;
import org.telegram.ui.ChatActivity;
import org.telegram.ui.DialogsActivity;
import org.telegram.ui.MainTabsActivity;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.List;

/**
 * profile_badge (stage 2, DECISIONS 33): the old clip's 3D star flight between the chat list row's Premium badge and the
 * chat header's, drawn over the app's own push / pop. The frames are the app's Premium star model rendered on the host
 * for every flight frame, spin and colour included (pipeline/clips/profile_badge/tools/star_flight.py; the same frames as
 * iOS); this places them along the old clip's track mapped onto the two badges: the track's offset from its start badge
 * scaled per axis by the badges' distance, its height scaled from the source badge's size to the target's. The flight
 * starts on the first frame the transition moves (the push waits for the chat's first messages, a variable time), both
 * badges are hidden while it flies, two flight frames of crossfade at each end hand over from and to them. Positions are
 * taken without the transition's translations, i.e. where the badges come to rest.
 */
final class PromoDemoStarFlight {

    private static final class Frame {
        double x, y, h;
        Bitmap bitmap;
    }

    private final String kind;
    private final ChatActivity chat;
    private final DialogsActivity dialogs;
    private final String row;
    private final List<Frame> frames = new ArrayList<>();
    private final double startX, startY, startH, endX, endY, endH;
    private final float starFill, starCenterX, starCenterY;
    private final ViewGroup decor;
    private final BitmapDrawable drawable = new BitmapDrawable(ApplicationLoader.applicationContext.getResources(), (Bitmap) null);
    private final float timeScale = PromoDemo.timeScale();
    private float sourceX, sourceY, sourceH;
    private float watchFirst = Float.NaN;
    private long startUptime = -1;
    private long armUptime;
    private int lastFrame = -1;
    private boolean overlayAdded;
    private boolean done;

    static String start(JSONObject params) throws Exception {
        final String kind = params.optString("kind", "push");
        final String row = params.optString("row", "");
        final PromoDemoProfile profile = PromoDemo.getProfile();
        if (profile == null) {
            throw new IllegalStateException("starFlight: no profile");
        }
        final File base = profile.dir;
        final JSONObject track = new JSONObject(new String(Files.readAllBytes(new File(base, params.optString("track", "star_flight.json")).toPath()), StandardCharsets.UTF_8));
        final File dir = new File(base, params.optString("dir", "assets/star"));
        final ChatActivity chat = PromoDemoTargets.chat();
        final DialogsActivity dialogs = findDialogs(chat);
        if (dialogs == null) {
            throw new IllegalStateException("starFlight " + kind + ": no chat list in the stack");
        }
        final PromoDemoStarFlight flight = new PromoDemoStarFlight(kind, chat, dialogs, row, track, dir);
        flight.arm();
        return "starFlight " + kind + ": " + flight.frames.size() + " frames armed, source " + flight.sourceX + "," + flight.sourceY + " h " + flight.sourceH;
    }

    private static DialogsActivity findDialogs(ChatActivity chat) {
        final DialogsActivity direct = PromoDemoTargets.dialogs();
        if (direct != null) {
            return direct;
        }
        if (chat != null && chat.getParentLayout() != null) {
            final List<BaseFragment> stack = chat.getParentLayout().getFragmentStack();
            for (int i = stack.size() - 1; i >= 0; i--) {
                final BaseFragment f = stack.get(i);
                if (f instanceof DialogsActivity) {
                    return (DialogsActivity) f;
                }
                if (f instanceof MainTabsActivity) {
                    return ((MainTabsActivity) f).getDialogsActivity();
                }
            }
        }
        return null;
    }

    private PromoDemoStarFlight(String kind, ChatActivity chat, DialogsActivity dialogs, String row, JSONObject track, File dir) throws Exception {
        this.kind = kind;
        this.chat = chat;
        this.dialogs = dialogs;
        this.row = row;
        final JSONObject flight = track.getJSONObject("pop".equals(kind) ? "pop" : "push");
        final JSONObject start = flight.getJSONObject("start");
        final JSONObject end = flight.getJSONObject("end");
        startX = start.getDouble("x");
        startY = start.getDouble("y");
        startH = start.getDouble("h");
        endX = end.getDouble("x");
        endY = end.getDouble("y");
        endH = end.getDouble("h");
        starFill = (float) track.getDouble("starFill");
        final JSONArray center = track.getJSONArray("starCenter");
        starCenterX = (float) center.getDouble(0);
        starCenterY = (float) center.getDouble(1);
        final JSONArray list = flight.getJSONArray("frames");
        for (int i = 0; i < list.length(); i++) {
            final JSONObject o = list.getJSONObject(i);
            final Frame f = new Frame();
            f.x = o.getDouble("x");
            f.y = o.getDouble("y");
            f.h = o.getDouble("h");
            final File file = new File(dir, o.getString("file"));
            f.bitmap = BitmapFactory.decodeFile(file.getAbsolutePath());
            if (f.bitmap == null) {
                throw new IllegalStateException("starFlight: cannot decode " + file);
            }
            frames.add(f);
        }
        final View source = "pop".equals(kind) ? headerTextView() : rowBadge();
        if (source == null) {
            throw new IllegalStateException("starFlight " + kind + ": no source badge");
        }
        final float[] rect = "pop".equals(kind) ? headerBadge() : rowBadgeRect();
        if (rect == null) {
            throw new IllegalStateException("starFlight " + kind + ": the source badge has no bounds yet");
        }
        sourceX = rect[0];
        sourceY = rect[1];
        sourceH = rect[2];
        decor = (ViewGroup) source.getRootView();
    }

    // ---- the two badges -------------------------------------------------------------------------------------------

    private SimpleTextView headerTextView() {
        final ChatActivity c = chat != null ? chat : PromoDemoTargets.chat();
        if (c == null || c.getAvatarContainer() == null) {
            return null;
        }
        return c.getAvatarContainer().getTitleTextView();
    }

    private ChatActivity currentChat() {
        if (chat != null) {
            return chat;
        }
        return PromoDemoTargets.chat();
    }

    /** {centre x, centre y, star height} of the header's Premium star in the window, at rest. */
    private float[] headerBadge() {
        final ChatActivity c = currentChat();
        if (c == null || c.getAvatarContainer() == null) {
            return null;
        }
        final SimpleTextView title = c.getAvatarContainer().getTitleTextView();
        final Drawable d = title != null ? title.getRightDrawable() : null;
        if (d == null || title.getWindowToken() == null) {
            return null;
        }
        final Rect b = d.getBounds();
        if (b.width() <= 0) {
            return null;
        }
        final float[] at = restLocation(title);
        return new float[]{at[0] + b.exactCenterX(), at[1] + b.exactCenterY(), b.height() * 0.7f};
    }

    private DialogCell rowCell() {
        if (dialogs == null || dialogs.promoDemoListView() == null) {
            return null;
        }
        final RecyclerView list = dialogs.promoDemoListView();
        for (int i = 0; i < list.getChildCount(); i++) {
            final View child = list.getChildAt(i);
            if (child instanceof DialogCell && PromoDemoTargets.same(PromoDemoTargets.dialogTitle((DialogCell) child), row)) {
                return (DialogCell) child;
            }
        }
        return null;
    }

    private View rowBadge() {
        final DialogCell cell = rowCell();
        return cell != null ? cell.promoDemoEmojiStatusView() : null;
    }

    private float[] rowBadgeRect() {
        final View badge = rowBadge();
        if (badge == null || badge.getWidth() <= 0 || badge.getWindowToken() == null) {
            return null;
        }
        final float[] at = restLocation(badge);
        return new float[]{at[0] + badge.getWidth() / 2f, at[1] + badge.getHeight() / 2f, badge.getHeight() * 0.7f};
    }

    /** The view's top-left in the window without its ancestors' translations (a transition's offset). */
    private static float[] restLocation(View view) {
        final int[] loc = new int[2];
        view.getLocationInWindow(loc);
        float tx = 0, ty = 0;
        ViewParent p = view.getParent();
        while (p instanceof View) {
            tx += ((View) p).getTranslationX();
            ty += ((View) p).getTranslationY();
            p = p.getParent();
        }
        return new float[]{loc[0] - tx, loc[1] - ty};
    }

    /** The sum of the ancestors' translations of a view (the transition's progress). */
    private static float translation(View view) {
        float tx = 0;
        ViewParent p = view != null ? view.getParent() : null;
        while (p instanceof View) {
            tx += ((View) p).getTranslationX();
            p = p.getParent();
        }
        return tx;
    }

    private void setSourceAlpha(float a) {
        if ("pop".equals(kind)) {
            setHeaderAlpha(a);
        } else {
            final View badge = rowBadge();
            if (badge != null) {
                badge.setAlpha(a);
            }
        }
    }

    private void setTargetAlpha(float a) {
        if ("pop".equals(kind)) {
            final View badge = rowBadge();
            if (badge != null) {
                badge.setAlpha(a);
            }
        } else {
            setHeaderAlpha(a);
        }
    }

    private void setHeaderAlpha(float a) {
        final ChatActivity c = currentChat();
        if (c == null || c.getAvatarContainer() == null) {
            return;
        }
        final SimpleTextView title = c.getAvatarContainer().getTitleTextView();
        final Drawable d = title != null ? title.getRightDrawable() : null;
        if (d != null) {
            d.setAlpha(Math.round(255 * a));
            title.invalidate();
        }
    }

    // ---- the clock ------------------------------------------------------------------------------------------------

    private void arm() {
        armUptime = SystemClock.uptimeMillis();
        Choreographer.getInstance().postFrameCallback(this::tick);
    }

    private void tick(long frameTimeNanos) {
        if (done) {
            return;
        }
        final long now = SystemClock.uptimeMillis();
        if (startUptime < 0) {
            // the transition's first moving frame: the chat's container leaves 0 (pop) or leaves the screen's width (push)
            // both ways the chat's header is watched: it slides out in the pop, in in the push
            final View watched = headerTextView();
            final boolean attached = watched != null && watched.getWindowToken() != null;
            final float t = attached ? translation(watched) : 0f;
            if (attached && Float.isNaN(watchFirst)) {
                watchFirst = t;
            }
            final boolean moving = attached && !Float.isNaN(watchFirst) && Math.abs(t - watchFirst) > 2f;
            final boolean timedOut = now - armUptime > PromoDemo.scaledDuration(1500);
            if (!moving && !timedOut) {
                Choreographer.getInstance().postFrameCallback(this::tick);
                return;
            }
            startUptime = now;
            PromoDemoScript.log(PromoDemoScript.obj("event", "starFlight", "kind", kind, "frame0AfterMs", now - armUptime, "timedOut", timedOut, "from", watchFirst, "to", t));
        }
        final double frameMs = 1000.0 / 60.0 * timeScale;
        final double exact = (now - startUptime) / frameMs + ("pop".equals(kind) ? 2.1 : 0.0);
        final int count = frames.size();
        if (exact >= count - 0.5) {
            finish();
            return;
        }
        draw(exact, count);
        Choreographer.getInstance().postFrameCallback(this::tick);
    }

    private static float smoothstep(double x) {
        final float t = (float) Math.max(0.0, Math.min(1.0, x));
        return t*t*t*(10f+t*(-15f+6f*t));
    }

    private void draw(double exact, int count) {
        final float[] target = "pop".equals(kind) ? rowBadgeRect() : headerBadge();
        if (target == null) {
            return;
        }
        final int i0 = Math.max(0, Math.min(count - 1, (int) Math.floor(exact)));
        final int i1 = Math.max(0, Math.min(count - 1, i0 + 1));
        final double frac = Math.max(0.0, Math.min(1.0, exact - i0));
        final Frame f0 = frames.get(i0);
        final Frame f1 = frames.get(i1);
        final double fx = f0.x + (f1.x - f0.x) * frac;
        final double fy = f0.y + (f1.y - f0.y) * frac;
        final double fh = f0.h + (f1.h - f0.h) * frac;
        final int bmpIdx = Math.max(0, Math.min(count - 1, (int) Math.round(exact)));
        final double kx = Math.abs(endX - startX) > 1 ? (target[0] - sourceX) / (endX - startX) : 1;
        final double ky = Math.abs(endY - startY) > 1 ? (target[1] - sourceY) / (endY - startY) : 1;
        double cx = sourceX + (fx - startX) * kx;
        final double cy = sourceY + (fy - startY) * ky;
        final double w = Math.max(0, Math.min(1, (fy - startY) / (endY - startY)));
        if (Math.abs(endX - startX) <= 1) {
            cx = sourceX + (target[0] - sourceX) * w;
        }
        final double sourceScale = sourceH / startH;
        final double targetScale = target[2] / endH;
        // Let the native badge sizes meet the track at its ends without
        // magnifying the peak just because the new header star is larger.
        final double phase = exact / Math.max(1, count - 1);
        final double mid = Math.min(1.0, Math.min(phase * 4.0, (1.0 - phase) * 3.5));
        final double correction = "pop".equals(kind) ? .258 : .153;
        final double height = fh * (sourceScale + (targetScale - sourceScale) * w)
            * (1.0 - correction * smoothstep(mid));
        final double side = height / starFill;
        final int left = (int) Math.round(cx - starCenterX * side);
        final int top = (int) Math.round(cy - starCenterY * side);
        drawable.setBitmap(frames.get(bmpIdx).bitmap);
        drawable.setFilterBitmap(true);
        drawable.setBounds(left, top, left + (int) Math.round(side), top + (int) Math.round(side));
        // Match velocity and acceleration at both endpoints when switching to the native icon.
        final float fadeIn = smoothstep((exact + 0.5) / 8.0);
        final float fadeOut = smoothstep((count - 0.5 - exact) / 10.0);
        drawable.setAlpha(Math.round(255 * Math.min(fadeIn, fadeOut)));
        if (!overlayAdded) {
            decor.getOverlay().add(drawable);
            overlayAdded = true;
        }
        setSourceAlpha(1f - fadeIn);
        setTargetAlpha(1f - fadeOut);
        decor.invalidate();
    }

    private void finish() {
        done = true;
        if (overlayAdded) {
            decor.getOverlay().remove(drawable);
        }
        setSourceAlpha(1f);
        setTargetAlpha(1f);
        decor.invalidate();
        PromoDemoScript.log(PromoDemoScript.obj("event", "starFlight done", "kind", kind, "frames", frames.size()));
    }
}
