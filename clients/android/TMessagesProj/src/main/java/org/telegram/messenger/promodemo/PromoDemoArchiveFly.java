package org.telegram.messenger.promodemo;

import android.graphics.Bitmap;
import android.graphics.BitmapShader;
import android.graphics.Canvas;
import android.graphics.ColorFilter;
import android.graphics.Paint;
import android.graphics.PixelFormat;
import android.graphics.RectF;
import android.graphics.Shader;
import android.graphics.drawable.Drawable;
import android.os.SystemClock;
import android.view.Choreographer;
import android.view.View;

import androidx.annotation.NonNull;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.DialogObject;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.UserConfig;
import org.telegram.tgnet.TLRPC;
import org.telegram.ui.Cells.DialogCell;
import org.telegram.ui.Components.RecyclerListView;
import org.telegram.ui.DialogsActivity;

import java.util.ArrayList;
import java.util.HashMap;

/**
 * advanced_chat_management (stage 2, DECISIONS 35; the Android twin of iOS OfflineDemoArchiveFly): the old clip's
 * archive — the rows lift as cards (the row's picture on a white rounded plate with a soft shadow) and fly one after
 * another up into the "Archived Chats" row on the old clip's track (each card's avatar ~22 frames up-right to ~48 dp
 * right of the archive row's avatar, shrinking to its end scale, fading over its last 5 frames); at each card's
 * takeoff its row is hidden and the chat archived ({@code addDialogToFolder} 1, the list's own animated update: the rows
 * below rise, the archive row's preview changes).
 * <p>
 * The way back ({@code back}, MY-REMARKS 07 (3): the return by reverse animations): the same cards come out of the
 * archive row (fading in at its end point, end scale) and fly down into their rows; {@code landingLead} frames before a
 * card lands its chat is unarchived (the list inserts the row under it and the rows below make room), and once the row
 * is in place under the card the card fades out over 4 frames.
 * <p>
 * Frames count on the demo clock (60 per clip second, the animator scale's slow motion included), so the clip shows
 * the same frames at any capture speed.
 */
public final class PromoDemoArchiveFly {
    // The three rows fly as their own live snapshots. Keep the list still until
    // the last card has lifted, then close all three gaps in a single spring.
    private static boolean flight;
    public static boolean folding() { return flight; }
    public static boolean detached(long id) {
        if (!flight) return false;
        for (Kept k : kept.values()) if (k.did == id) return true;
        return false;
    }
    // Native dp displacements at 2-frame intervals from the supplied storyboard.
    // X and scale lag vertical speed. The final tangent curls into the folder.
    private static final float[][] X = {
        {0,1,3,6,8,9,10,13,18,25,34,44,57,73,92,110},
        {0,1,3,6,8,9,10,13,18,25,34,44,57,73,92,110},
        {0,1,3,5,8,10,10,15,22,33,45,59,73,88,104,120}};
    private static final float[][] Y = {
        {0,1,4,9,17,29,44,60,75,87,96,97,91,83,76,73},
        {0,2,7,18,34,58,86,116,141,159,171,172,164,155,150,148},
        {0,3,12,29,54,90,132,177,216,242,255,248,242,232,226,223}};
    private static final float[][] S = {
        {1,1,.99f,.976f,.963f,.949f,.935f,.91f,.873f,.825f,.78f,.735f,.66f,.59f,.50f,.44f},
        {1,1,.99f,.976f,.963f,.949f,.935f,.914f,.882f,.835f,.79f,.735f,.66f,.59f,.50f,.44f},
        {1,1,.99f,.976f,.96f,.94f,.92f,.9f,.86f,.793f,.74f,.65f,.56f,.49f,.43f,.4f}};
    private static float curve(float[] a, double frame) {
        float sample=(float) Math.max(0,Math.min(a.length-1,frame*.5));
        int i=(int) sample;
        if (i==a.length-1) return a[i];
        float t=sample-i, x=a[i], y=a[i+1];
        float vx=(y-a[Math.max(i-1,0)])*.5f, vy=(a[Math.min(i+2,a.length-1)]-x)*.5f;
        return x+(vx+(3*(y-x)-2*vx-vy+((x-y)*2+vx+vy)*t)*t)*t;
    }


    private static final class Kept {
        Bitmap bitmap;
        float rowLeft, rowTop, rowW, rowH;
        float avatarX, avatarY;
        float endScale;
        float targetX, targetY;
        long did;
    }

    /** the cards of the last archive flight, by row name, for the way back */
    private static final HashMap<String, Kept> kept = new HashMap<>();

    private static final class Card extends Drawable {
        final Kept k;
        final int delayFrames;
        final Paint platePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        final Paint picturePaint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
        final Paint blurPaint = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
        final RectF rect = new RectF();
        float x, y, scale = 1f, alpha, liftFrac, blurFrac;
        float startX, startY;
        boolean started, unarchived, landedLogged, done;

        Card(Kept k, int delayFrames) {
            this.k = k;
            this.delayFrames = delayFrames;
            platePaint.setColor(0xffffffff);
            picturePaint.setShader(new BitmapShader(k.bitmap, Shader.TileMode.CLAMP, Shader.TileMode.CLAMP));
            // Pre-softened down/upscaled bitmap for smooth arrival blur into Archive (zero per-frame blur cost)
            int sw = Math.max(8, k.bitmap.getWidth() / 8);
            int sh = Math.max(4, k.bitmap.getHeight() / 8);
            Bitmap small = Bitmap.createScaledBitmap(k.bitmap, sw, sh, true);
            Bitmap soft = Bitmap.createScaledBitmap(small, k.bitmap.getWidth(), k.bitmap.getHeight(), true);
            if (small != soft && small != k.bitmap) small.recycle();
            blurPaint.setShader(new BitmapShader(soft, Shader.TileMode.CLAMP, Shader.TileMode.CLAMP));
        }

        void set(float x, float y, float scale, float alpha, float liftFrac, float blurFrac, View root) {
            this.x = x;
            this.y = y;
            this.scale = scale;
            this.alpha = alpha;
            this.liftFrac = Math.max(0f, Math.min(1f, liftFrac));
            this.blurFrac = Math.max(0f, Math.min(1f, blurFrac));
            final float pad = AndroidUtilities.dp(16);
            final float l = x - k.avatarX * scale - pad, t = y - k.avatarY * scale - pad;
            setBounds((int) l, (int) t, (int) Math.ceil(l + k.rowW * scale + 2 * pad), (int) Math.ceil(t + k.rowH * scale + 2 * pad));
            invalidateSelf();
        }

        @Override
        public void draw(@NonNull Canvas canvas) {
            if (alpha <= 0f) {
                return;
            }
            canvas.save();
            canvas.translate(x, y);
            canvas.scale(scale, scale);
            canvas.translate(-k.avatarX, -k.avatarY);
            final float r = AndroidUtilities.dp(flight ? 10 : 15) * liftFrac;
            rect.set(0, 0, k.rowW, k.rowH);
            platePaint.setAlpha(Math.round(255 * alpha));
            float shadowAlpha = (flight ? 0x1C : 0x2B) * alpha * liftFrac;
            float shadowRadius = AndroidUtilities.dp(11) * liftFrac;
            if (shadowRadius > 0.5f) {
                platePaint.setShadowLayer(shadowRadius, 0, AndroidUtilities.dp(3) * liftFrac, android.graphics.Color.argb(Math.round(shadowAlpha), 0, 0, 0));
            } else {
                platePaint.clearShadowLayer();
            }
            canvas.drawRoundRect(rect, r, r, platePaint);
            picturePaint.setAlpha(Math.round(255 * alpha * (1f - blurFrac * 0.72f)));
            canvas.drawRoundRect(rect, r, r, picturePaint);
            if (blurFrac > 0.02f) {
                blurPaint.setAlpha(Math.round(255 * alpha * blurFrac));
                canvas.drawRoundRect(rect, r, r, blurPaint);
            }
            canvas.restore();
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

    /** cubic-bezier(0.35, 0, 0.25, 1): the old cards' travel (slow lift, fast middle, long settle); as iOS */
    static double ease(double x) {
        final double x1 = 0.35, y1 = 0.0, x2 = 0.25, y2 = 1.0;
        double lo = 0, hi = 1;
        for (int i = 0; i < 40; i++) {
            final double t = (lo + hi) / 2;
            final double bx = 3 * (1 - t) * (1 - t) * t * x1 + 3 * (1 - t) * t * t * x2 + t * t * t;
            if (bx < x) {
                lo = t;
            } else {
                hi = t;
            }
        }
        final double t = (lo + hi) / 2;
        return 3 * (1 - t) * (1 - t) * t * y1 + 3 * (1 - t) * t * t * y2 + t * t * t;
    }

    private static DialogCell cell(RecyclerListView list, String name) {
        for (int i = 0; list != null && i < list.getChildCount(); i++) {
            final View child = list.getChildAt(i);
            if (child instanceof DialogCell && !((DialogCell) child).isFolderCell() && PromoDemoTargets.same(PromoDemoTargets.dialogTitle((DialogCell) child), name)) {
                return (DialogCell) child;
            }
        }
        return null;
    }

    private static DialogCell archiveCell(RecyclerListView list) {
        for (int i = 0; list != null && i < list.getChildCount(); i++) {
            final View child = list.getChildAt(i);
            if (child instanceof DialogCell && ((DialogCell) child).isFolderCell()) {
                return (DialogCell) child;
            }
        }
        return null;
    }

    private static float[] inRoot(View view, View root) {
        final int[] a = new int[2], b = new int[2];
        view.getLocationInWindow(a);
        root.getLocationInWindow(b);
        return new float[]{a[0] - b[0], a[1] - b[1]};
    }

    private static ArrayList<String> names(JSONObject params) {
        final ArrayList<String> out = new ArrayList<>();
        final JSONArray arr = params != null ? params.optJSONArray("rows") : null;
        for (int i = 0; arr != null && i < arr.length(); i++) {
            out.add(arr.optString(i));
        }
        return out;
    }

    private static double at(JSONArray arr, int i, double fallback) {
        return arr != null && i < arr.length() ? arr.optDouble(i, fallback) : fallback;
    }

    /** Runs on the UI thread; returns a line for the log. */
    static String start(JSONObject params, boolean back) {
        final ArrayList<String> rows = names(params);
        // In the short performance the return is a single page change. Restore the inactive
        // All Chats page while Family is still foreground so the next page lands fully populated.
        if (back && params != null && params.optBoolean("restoreBehindPage", false)) {
            final ArrayList<Long> ids = new ArrayList<>();
            for (String name : rows) {
                final Kept saved = kept.get(name);
                if (saved == null) throw new PromoDemoTargets.NotFound("No captured chat " + name);
                ids.add(saved.did);
            }
            MessagesController.getInstance(UserConfig.selectedAccount).addDialogToFolder(ids, 0, -1, null, 0);
            return "archive restored " + ids.size();
        }
        final JSONArray delays = params != null ? params.optJSONArray("delays") : null;
        final JSONArray scales = params != null ? params.optJSONArray("scales") : null;
        final int frames = params != null ? params.optInt("frames", 22) : 22;
        final int landingLead = params != null ? params.optInt("landingLead", 8) : 8;
        final DialogsActivity d = PromoDemoTargets.dialogs();
        final RecyclerListView list = d != null ? d.promoDemoListView() : null;
        if (list == null || d.getParentActivity() == null) {
            throw new PromoDemoTargets.NotFound((back ? "unarchiveFly" : "archiveFly") + ": no chat list on screen");
        }
        final View root = d.getParentActivity().getWindow().getDecorView();
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        final ArrayList<Card> cards = new ArrayList<>();
        if (!back) {
            final DialogCell archive = archiveCell(list);
            if (archive == null) {
                throw new PromoDemoTargets.NotFound("archiveFly: no Archived Chats row on screen");
            }
            final float[] a = inRoot(archive, root);
            final float targetX = a[0] + archive.avatarImage.getCenterX() + AndroidUtilities.dp(10);
            final float targetY = a[1] + archive.avatarImage.getCenterY();
            kept.clear();
            for (int i = 0; i < rows.size(); i++) {
                final String name = rows.get(i);
                final DialogCell c = cell(list, name);
                final TLRPC.InputPeer peer = seeder != null ? seeder.inputPeer(name) : null;
                if (c == null || peer == null) {
                    throw new PromoDemoTargets.NotFound("archiveFly: no row / peer '" + name + "'");
                }
                final Kept k = new Kept();
                k.bitmap = Bitmap.createBitmap(c.getWidth(), c.getHeight(), Bitmap.Config.ARGB_8888);
                final Canvas canvas = new Canvas(k.bitmap);
                canvas.drawColor(0xffffffff);
                c.draw(canvas);
                final float[] r = inRoot(c, root);
                k.rowLeft = r[0];
                k.rowTop = r[1];
                k.rowW = c.getWidth();
                k.rowH = c.getHeight();
                k.avatarX = c.avatarImage.getCenterX();
                k.avatarY = c.avatarImage.getCenterY();
                k.endScale = (float) at(scales, i, 0.65);
                k.targetX = targetX;
                k.targetY = targetY;
                k.did = DialogObject.getPeerDialogId(peer);
                kept.put(name, k);
                cards.add(new Card(k, (int) Math.round(at(delays, i, i * 0.12) * 60)));
            }
        } else {
            for (int i = 0; i < rows.size(); i++) {
                final Kept k = kept.get(rows.get(i));
                if (k == null) {
                    throw new PromoDemoTargets.NotFound("unarchiveFly: no card kept for '" + rows.get(i) + "' (no archiveFly before)");
                }
                cards.add(new Card(k, (int) Math.round(at(delays, i, i * 0.12) * 60)));
            }
        }
        for (Card c : cards) {
            c.set(c.k.rowLeft + c.k.avatarX, c.k.rowTop + c.k.avatarY, 1f, 0f, 0f, 0f, root);
            root.getOverlay().add(c);
        }
        DialogsActivity.promoDemoAnimateListUpdates = true;
        final boolean braid = !back && params != null && params.optBoolean("rowFlight", false) && cards.size()==3;
        flight = braid;
        final boolean[] sent = {false};
        final double frameMs = 1000.0 / 60.0 * PromoDemo.timeScale();
        final long[] startUptime = {-1};
        final Choreographer.FrameCallback[] tick = new Choreographer.FrameCallback[1];
        // the way back: all cards fade out together, 12 frames after the last one lands (6 frames) — by then every row is
        // in place under its card and drawn (an inserted row's avatar fades in over ~2 frames: a card faded at its own
        // landing showed it pale, take acm_and_s2_1 f251-f252)
        int lastLanding = 0;
        for (Card c : cards) {
            lastLanding = Math.max(lastLanding, c.delayFrames + frames);
        }
        final double fadeFrom = lastLanding + 12, fadeFrames = 6;
        tick[0] = frameTimeNanos -> {
            final long now = SystemClock.uptimeMillis();
            if (startUptime[0] < 0) {
                startUptime[0] = now;
            }
            // continuous clip time in frames (a rounded count can leave two captured clip frames on one step at 5x)
            final double n = (now - startUptime[0]) / frameMs;
            if (braid && !sent[0] && n >= 16.2) {
                final ArrayList<Long> group = new ArrayList<>();
                for (Card card : cards) group.add(card.k.did);
                MessagesController.getInstance(UserConfig.selectedAccount).addDialogToFolder(group, 1, -1, null, 0);
                sent[0] = true;
            }
            boolean all = true;
            for (int i = 0; i < cards.size(); i++) {
                final Card c = cards.get(i);
                if (c.done) {
                    continue;
                }
                all = false;
                final double k = n - c.delayFrames;
                if (k < 0) {
                    continue;
                }
                final Kept kk = c.k;
                final float rowX = kk.rowLeft + kk.avatarX, rowY = kk.rowTop + kk.avatarY;
                final double t = Math.min(1.0, k / frames);
                final double p = ease(t);
                final float arc = (float) (Math.sin(t * Math.PI) * AndroidUtilities.dp(20));
                final float smallScale = Math.max(0.24f, kk.endScale * 0.45f);
                if (!back) {
                    if (!c.started) {
                        c.started = true;
                        final DialogCell row = cell(PromoDemoTargets.dialogs() != null ? PromoDemoTargets.dialogs().promoDemoListView() : null, rows.get(i));
                        if (row != null) {
                            // Launch from the row's LIVE current position (after earlier rows collapsed upward),
                            // preventing backward downward teleportation and card collisions.
                            final float[] live = inRoot(row, root);
                            c.startX = live[0] + kk.avatarX;
                            c.startY = live[1] + kk.avatarY;
                            row.setAlpha(0f);
                        } else {
                            c.startX = rowX;
                            c.startY = rowY;
                        }
                        final ArrayList<Long> ids = new ArrayList<>();
                        ids.add(kk.did);
                        if (!braid) MessagesController.getInstance(UserConfig.selectedAccount).addDialogToFolder(ids, 1, -1, null, 0);
                        PromoDemoScript.log(PromoDemoScript.obj("event", "archiveFly card up", "row", rows.get(i), "frame", n, "liveY", c.startY));
                    }
                    if (braid) {
                        final double terminal = i==2 ? 27.5 : 26.5;
                        final float fade=(float) Math.max(0, Math.min(1,(terminal-k)/4.8));
                        final float blend=fade*fade*(3f-2f*fade);
                        float rise=(c.startY-kk.targetY)/(i==0?73f:(i==1?148f:223f));
                        float dx=curve(X[i],k)*AndroidUtilities.density;
                        float dy=curve(Y[i],k)*rise;
                        c.set(c.startX+dx,c.startY-dy,curve(S[i],k),blend,(float)Math.min(1,k/4.0),0f,root);
                        if (k>=terminal) c.done=true;
                        continue;
                    }
                    if (k > frames) {
                        c.set(c.x, c.y, c.scale, 0f, 1f, 1f, root);
                        c.done = true;
                        continue;
                    }
                    final float lift = (float) (Math.sin(Math.min(1.0, t * 3.0) * Math.PI) * 0.035);
                    final float scale = (float) (1 + lift + (smallScale - 1) * Math.min(1.0, p * 1.06));
                    final float alpha = k >= frames - 7 ? (float) Math.max(0.0, (frames - k) / 8.0) : 1f;
                    final float liftFrac = (float) Math.min(1.0, k / 6.0);
                    final float blurFrac = k >= frames - 9 ? (float) Math.min(1.0, (k - (frames - 9)) / 8.0) : 0f;
                    c.set((float) (c.startX + (kk.targetX - c.startX) * p) + arc, (float) (c.startY + (kk.targetY - c.startY) * p), scale, alpha, liftFrac, blurFrac, root);
                } else {
                    if (!c.unarchived && k >= frames - landingLead) {
                        c.unarchived = true;
                        final ArrayList<Long> ids = new ArrayList<>();
                        ids.add(kk.did);
                        MessagesController.getInstance(UserConfig.selectedAccount).addDialogToFolder(ids, 0, -1, null, 0);
                        PromoDemoScript.log(PromoDemoScript.obj("event", "unarchiveFly unarchived", "row", rows.get(i), "frame", n));
                    }
                    if (k < frames) {
                        final float scale = (float) (smallScale + (1 - smallScale) * Math.min(1.0, p * 1.08));
                        final float alpha = k < 6 ? (float) Math.min(1.0, (k + 1) / 6.0) : 1f;
                        final float liftFrac = k >= frames - 6 ? (float) Math.max(0.0, (frames - k) / 6.0) : 1f;
                        final float blurFrac = k < 7 ? (float) Math.max(0.0, 1.0 - k / 7.0) : 0f;
                        c.set((float) (kk.targetX + (rowX - kk.targetX) * p) + arc, (float) (kk.targetY + (rowY - kk.targetY) * p), scale, alpha, liftFrac, blurFrac, root);
                        continue;
                    }
                    if (n < fadeFrom) {
                        if (!c.landedLogged) {
                            c.landedLogged = true;
                            final DialogsActivity dd = PromoDemoTargets.dialogs();
                            final DialogCell row = cell(dd != null ? dd.promoDemoListView() : null, rows.get(i));
                            PromoDemoScript.log(PromoDemoScript.obj("event", "unarchiveFly landed", "row", rows.get(i), "frame", n, "rowFound", row != null));
                        }
                        c.set(rowX, rowY, 1f, 1f, 0f, 0f, root);
                        continue;
                    }
                    final float alpha = (float) (1.0 - (n - fadeFrom) / fadeFrames);
                    if (alpha <= 0f) {
                        c.set(rowX, rowY, 1f, 0f, 0f, 0f, root);
                        c.done = true;
                        continue;
                    }
                    c.set(rowX, rowY, 1f, alpha, 0f, 0f, root);
                }
            }
            root.invalidate();
            if (all) {
                flight = false;
                for (Card c : cards) {
                    root.getOverlay().remove(c);
                }
                final DialogsActivity dd = PromoDemoTargets.dialogs();
                final RecyclerListView l = dd != null ? dd.promoDemoListView() : null;
                for (int i = 0; l != null && i < l.getChildCount(); i++) {
                    l.getChildAt(i).setAlpha(1f);
                }
                // the list's last animated update (the last row's collapse / insertion) is over by then
                AndroidUtilities.runOnUIThread(() -> DialogsActivity.promoDemoAnimateListUpdates = false, PromoDemo.scaledDuration(500));
                PromoDemoScript.log(PromoDemoScript.obj("event", back ? "unarchiveFly done" : "archiveFly done", "frame", n));
                return;
            }
            Choreographer.getInstance().postFrameCallback(tick[0]);
        };
        Choreographer.getInstance().postFrameCallback(tick[0]);
        return (back ? "unarchiveFly " : "archiveFly ") + cards.size() + " cards, " + frames + " frames each";
    }
}
