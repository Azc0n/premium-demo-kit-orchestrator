package org.telegram.messenger.promodemo;

import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.messenger.ApplicationLoader;

import java.io.File;
import java.io.RandomAccessFile;

/**
 * The more_upload clip (pipeline/clips/more_upload). Profile section {@code "moreUpload"}:
 * <ul>
 * <li>{@code recentFiles: [{name, size, ageMinutes}]} — the attach sheet's "Recent files" (File tab): created once as
 * sparse files of that length in the app's external files dir (scoped storage hides shell-pushed Downloads; the private dir is never sent), newest first by
 * {@code ageMinutes}; {@code ChatAttachAlertDocumentLayout.loadRecentFiles} lists this folder in demo mode.</li>
 * <li>{@code singleTapSends: true} — a tap on a recent file sends it at once (2022 behaviour; 13.2 selects it and
 * needs Send).</li>
 * </ul>
 */
public final class PromoDemoMoreUpload {

    private static final String TAG = PromoDemo.TAG;
    private static File recentDir;

    private PromoDemoMoreUpload() {
    }

    private static JSONObject config() {
        final PromoDemoProfile p = PromoDemo.getProfile();
        return PromoDemo.isEnabled() && p != null && p.raw != null ? p.raw.optJSONObject("moreUpload") : null;
    }

    public static boolean singleTapSends() {
        final JSONObject c = config();
        return c != null && c.optBoolean("singleTapSends", false);
    }

    /**
     * The paperclip stays in the composer while a draft is typed (moreUpload.attachInInput, default on with the section):
     * in a plain chat 13.2 moves it to the action bar's menu, outside the clip's bottom window; this takes the layout
     * scheduled chats and comments use (in the field, or the side island when the text reaches it).
     */
    public static boolean attachInInput() {
        final JSONObject c = config();
        return c != null && c.optBoolean("attachInInput", true);
    }

    /** Uploads complete at once (moreUpload.instantUploads, default on with the section). */
    public static boolean instantUploads() {
        final JSONObject c = config();
        return c != null && c.optBoolean("instantUploads", true);
    }

    /** The staged recent-files folder (null without a recentFiles list). */
    public static synchronized File recentDir() {
        final JSONObject c = config();
        final JSONArray files = c != null ? c.optJSONArray("recentFiles") : null;
        if (files == null || files.length() == 0) {
            return null;
        }
        if (recentDir != null) {
            return recentDir;
        }
        // the app's external files dir: SendMessagesHelper refuses to send anything under /data/data/<pkg>
        // (AndroidUtilities.isInternalUri), and scoped storage hides shell-pushed Downloads
        final File ext = ApplicationLoader.applicationContext.getExternalFilesDir(null);
        final File dir = new File(ext != null ? ext : ApplicationLoader.getFilesDirFixed(), "promodemo-recent");
        //noinspection ResultOfMethodCallIgnored
        dir.mkdirs();
        final long now = System.currentTimeMillis();
        for (int i = 0; i < files.length(); i++) {
            final JSONObject f = files.optJSONObject(i);
            if (f == null) {
                continue;
            }
            final File out = new File(dir, f.optString("name", "file" + i));
            try (RandomAccessFile raf = new RandomAccessFile(out, "rw")) {
                if (raf.length() != f.optLong("size", 1)) {
                    raf.setLength(f.optLong("size", 1));
                }
            } catch (Exception e) {
                Log.e(TAG, "moreUpload: recent file " + out, e);
            }
            //noinspection ResultOfMethodCallIgnored
            out.setLastModified(now - (long) (f.optDouble("ageMinutes", i * 10) * 60_000));
        }
        Log.i(TAG, "moreUpload: " + files.length() + " recent files in " + dir);
        return recentDir = dir;
    }
}
