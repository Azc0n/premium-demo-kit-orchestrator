package org.telegram.messenger.promodemo;

import android.os.SystemClock;
import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.ApplicationLoader;
import org.telegram.messenger.FileLoadOperation;
import org.telegram.messenger.FileLoader;
import org.telegram.messenger.ImageLoader;
import org.telegram.messenger.UserConfig;
import org.telegram.messenger.Utilities;
import org.telegram.tgnet.TLRPC;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.ArrayList;
import java.util.HashMap;

/**
 * The faster_download clip (pipeline/clips/faster_download): scripted downloads offline. A message's
 * {@code media.download = {"curve": [[clip s since the tap, fraction 0..1], …]}} keeps the file's data outside the
 * loader's paths (the bubble shows its download button and the declared {@code size}); when the app starts loading the
 * document ({@code FileLoadOperation.start}, a tap on the bubble's button), the operation is driven here instead of the
 * network: its progress follows the curve on the take's clock (clip seconds × the time scale), and at the curve's end
 * the staged file is copied to the operation's final file and the operation finishes as a real one does (the cell's
 * ring completes, the subtitle returns to the size, a video keeps playing). A video starts playing inline, muted, from
 * the staged file as soon as its download starts (the stock app plays a manual download only once it is complete).
 * {@link #reset} (the warm-up's reset) deletes every finished copy so the reopened chat shows the files undownloaded.
 */
public final class PromoDemoDownloads {

    private static final String TAG = PromoDemo.TAG;

    private static final class Entry {
        final TLRPC.Document document;
        final File staged;
        final double[][] curve;
        final boolean video;
        volatile FileLoadOperation operation;
        volatile boolean running;
        /** The uptime the curve's t = 0 corresponds to (restartDownload moves it). */
        volatile long startUptime;

        Entry(TLRPC.Document document, File staged, double[][] curve, boolean video) {
            this.document = document;
            this.staged = staged;
            this.curve = curve;
            this.video = video;
        }
    }

    private static final HashMap<Long, Entry> entries = new HashMap<>();

    private PromoDemoDownloads() {
    }

    /** The seeder's media builder: stages {@code data} for document {@code d} and registers its curve. */
    static File stage(TLRPC.Document d, byte[] data, JSONObject download, String type) throws IOException {
        final File dir = new File(ApplicationLoader.getFilesDirFixed(), "promodemo-downloads");
        //noinspection ResultOfMethodCallIgnored
        dir.mkdirs();
        final File staged = new File(dir, d.id + ("video".equals(type) ? ".mp4" : ".bin"));
        try (OutputStream out = new FileOutputStream(staged)) {
            out.write(data);
        }
        final JSONArray c = download != null ? download.optJSONArray("curve") : null;
        final ArrayList<double[]> points = new ArrayList<>();
        for (int i = 0; c != null && i < c.length(); i++) {
            final JSONArray p = c.optJSONArray(i);
            if (p != null && p.length() >= 2) {
                points.add(new double[]{p.optDouble(0), p.optDouble(1)});
            }
        }
        if (points.isEmpty()) {
            points.add(new double[]{0, 0});
            points.add(new double[]{1, 1});
        }
        synchronized (entries) {
            entries.put(d.id, new Entry(d, staged, points.toArray(new double[0][]), "video".equals(type)));
        }
        // a finished copy left by an earlier launch would show the file as downloaded
        deleteFinished(d);
        return staged;
    }

    private static Entry entry(long documentId) {
        synchronized (entries) {
            return entries.get(documentId);
        }
    }

    /** ChatMessageCell: the document's scripted download is under way (a playing video shows its progress chip). */
    public static boolean isRunning(long documentId) {
        if (!PromoDemo.isEnabled()) {
            return false;
        }
        final Entry e = entry(documentId);
        return e != null && e.running;
    }

    /** FileLoadOperation.start: this operation's document has a scripted download (demo mode only). */
    public static boolean isScripted(FileLoadOperation op) {
        return PromoDemo.isEnabled() && op != null && entry(op.promoDemoDocumentId()) != null;
    }

    /** FileLoadOperation.start: drives the operation along the curve, then finishes it into {@code finalFile}. */
    public static void run(FileLoadOperation op, File finalFile) {
        final Entry e = entry(op.promoDemoDocumentId());
        if (e == null) {
            return;
        }
        e.operation = op;
        e.running = true;
        final float ts = PromoDemo.timeScale();
        e.startUptime = SystemClock.uptimeMillis();
        final double end = e.curve[e.curve.length - 1][0];
        final long total = Math.max(1, op.promoDemoTotalBytes() > 0 ? op.promoDemoTotalBytes() : e.document.size);
        PromoDemoScript.log(PromoDemoScript.obj("event", "download start", "document", e.document.id, "video", e.video, "curveEnd", end));
        if (e.video) {
            AndroidUtilities.runOnUIThread(() -> autoplay(e));
        }
        final Runnable[] tick = new Runnable[1];
        tick[0] = () -> {
            if (!e.running || e.operation != op) {
                return;
            }
            final double t = (SystemClock.uptimeMillis() - e.startUptime) / 1000.0 / ts;
            if (t >= end) {
                try {
                    copy(e.staged, finalFile);
                } catch (IOException ex) {
                    Log.e(TAG, "download: copy " + e.staged + " -> " + finalFile, ex);
                }
                e.running = false;
                op.promoDemoFinish();
                PromoDemoScript.log(PromoDemoScript.obj("event", "download done", "document", e.document.id, "file", finalFile.getName()));
                return;
            }
            op.promoDemoProgress(Math.min(total - 1, (long) (fraction(e.curve, t) * total)));
            // one step per 60 Hz clip frame of the take
            Utilities.stageQueue.postRunnable(tick[0], Math.max(1, (long) (1000.0 / 60 * ts)));
        };
        Utilities.stageQueue.postRunnable(tick[0]);
    }

    private static double fraction(double[][] curve, double t) {
        if (t <= curve[0][0]) {
            return curve[0][1];
        }
        for (int i = 1; i < curve.length; i++) {
            if (t <= curve[i][0]) {
                final double a = curve[i - 1][0], b = curve[i][0];
                final double u = b > a ? (t - a) / (b - a) : 1;
                return curve[i - 1][1] + (curve[i][1] - curve[i - 1][1]) * u;
            }
        }
        return curve[curve.length - 1][1];
    }

    /** A video's cell starts playing the staged file inline, muted (the chip keeps the scripted progress). */
    private static int playCount;

    /**
     * A copy of the staged video under a new name per run: the warm-up's AnimatedFileDrawable of the staged file stays in
     * the image cache (recycled when its cell went away) and the take's cell, given the same key, draws nothing — more_upload.
     */
    private static File playCopy(File staged) {
        final File dst = new File(staged.getParentFile(), "play" + (playCount++) + "_" + staged.getName());
        try {
            if (!dst.exists()) {
                copy(staged, dst);
            }
            return dst;
        } catch (IOException ex) {
            Log.e(TAG, "download: play copy " + dst, ex);
            return staged;
        }
    }

    private static void autoplay(Entry e) {
        final org.telegram.ui.ChatActivity chat = PromoDemoTargets.chat();
        final org.telegram.ui.Components.RecyclerListView list = chat != null ? chat.getChatListView() : null;
        boolean started = false;
        final File source = playCopy(e.staged);
        for (int i = 0; list != null && i < list.getChildCount(); i++) {
            final android.view.View child = list.getChildAt(i);
            if (child instanceof org.telegram.ui.Cells.ChatMessageCell) {
                final org.telegram.ui.Cells.ChatMessageCell cell = (org.telegram.ui.Cells.ChatMessageCell) child;
                final TLRPC.Document doc = cell.getMessageObject() != null ? cell.getMessageObject().getDocument() : null;
                if (doc != null && doc.id == e.document.id) {
                    started |= cell.promoDemoAutoplayFrom(source);
                }
            }
        }
        PromoDemoScript.log(PromoDemoScript.obj("event", "download autoplay", "document", e.document.id, "started", started));
    }

    /** The document of the chat's n-th message from the newest (PromoDemoTargets.message), or a NotFound. */
    private static TLRPC.Document documentOf(int n, String what) {
        final org.telegram.ui.ChatActivity chat = PromoDemoTargets.chat();
        if (chat == null) {
            throw new PromoDemoTargets.NotFound(what + ": no chat open");
        }
        final org.telegram.messenger.MessageObject m = PromoDemoTargets.message(chat, n, null, what + " message[" + n + "]");
        final TLRPC.Document d = m.getDocument();
        if (d == null || entry(d.id) == null) {
            throw new PromoDemoTargets.NotFound(what + ": message[" + n + "] has no scripted download");
        }
        return d;
    }

    /**
     * Command startDownload {message: n}: the message's scripted download starts without a tap (more_upload: the video
     * already downloading and playing when the clip begins — started in the lead).
     */
    static void startDownload(org.json.JSONObject params) {
        final int n = params != null ? params.optInt("message", 0) : 0;
        PromoDemoScript.ui(() -> {
            final TLRPC.Document d = documentOf(n, "startDownload");
            final org.telegram.ui.ChatActivity chat = PromoDemoTargets.chat();
            final org.telegram.messenger.MessageObject m = PromoDemoTargets.message(chat, n, null, "startDownload");
            FileLoader.getInstance(UserConfig.selectedAccount).loadFile(d, m, FileLoader.PRIORITY_HIGH, 0);
            return null;
        });
        PromoDemoScript.log(PromoDemoScript.obj("event", "startDownload", "message", n));
    }

    /**
     * Command restartDownload {message: n, at: s}: the running scripted download put back to `at` clip seconds of its
     * curve, and its video (playing inline) to the same position — more_upload's rewind, done while it is off screen.
     */
    static void restartDownload(org.json.JSONObject params) {
        final int n = params != null ? params.optInt("message", 0) : 0;
        final double at = params != null ? params.optDouble("at", 0) : 0;
        final long[] done = {0};
        PromoDemoScript.ui(() -> {
            final TLRPC.Document d = documentOf(n, "restartDownload");
            final Entry e = entry(d.id);
            e.startUptime = SystemClock.uptimeMillis() - (long) (at * 1000 * PromoDemo.timeScale());
            final org.telegram.ui.ChatActivity chat = PromoDemoTargets.chat();
            final org.telegram.ui.Components.RecyclerListView list = chat != null ? chat.getChatListView() : null;
            for (int i = 0; list != null && i < list.getChildCount(); i++) {
                final android.view.View child = list.getChildAt(i);
                if (child instanceof org.telegram.ui.Cells.ChatMessageCell) {
                    final org.telegram.ui.Cells.ChatMessageCell cell = (org.telegram.ui.Cells.ChatMessageCell) child;
                    final TLRPC.Document cd = cell.getMessageObject() != null ? cell.getMessageObject().getDocument() : null;
                    final org.telegram.ui.Components.AnimatedFileDrawable a = cd != null && cd.id == d.id ? cell.getPhotoImage().getAnimation() : null;
                    if (a != null) {
                        a.seekTo((long) (at * 1000), true, true);
                        done[0]++;
                    }
                }
            }
            return null;
        });
        PromoDemoScript.log(PromoDemoScript.obj("event", "restartDownload", "message", n, "at", at, "videosSeeked", done[0]));
    }

    /** The warm-up's reset: scripted operations stopped, finished copies deleted, progress forgotten. */
    static void reset() {
        final ArrayList<Entry> all;
        synchronized (entries) {
            all = new ArrayList<>(entries.values());
        }
        for (Entry e : all) {
            e.running = false;
            final FileLoadOperation op = e.operation;
            e.operation = null;
            if (op != null) {
                FileLoader.getInstance(UserConfig.selectedAccount).cancelLoadFile(e.document);
            }
            deleteFinished(e.document);
            ImageLoader.getInstance().removeFileProgress(FileLoader.getAttachFileName(e.document));
        }
        PromoDemoScript.log(PromoDemoScript.obj("event", "downloads reset", "documents", all.size()));
    }

    private static void deleteFinished(TLRPC.Document d) {
        final FileLoader loader = FileLoader.getInstance(UserConfig.selectedAccount);
        for (File f : new File[]{loader.getPathToAttach(d, false), loader.getPathToAttach(d, true)}) {
            if (f != null && f.exists()) {
                //noinspection ResultOfMethodCallIgnored
                f.delete();
            }
        }
    }

    private static void copy(File src, File dst) throws IOException {
        final File dir = dst.getParentFile();
        if (dir != null && !dir.exists()) {
            //noinspection ResultOfMethodCallIgnored
            dir.mkdirs();
        }
        try (InputStream in = new FileInputStream(src); OutputStream out = new FileOutputStream(dst)) {
            final byte[] buf = new byte[65536];
            int n;
            while ((n = in.read(buf)) > 0) {
                out.write(buf, 0, n);
            }
        }
    }
}
