package org.telegram.messenger.promodemo;

import android.content.Context;
import android.content.ContextWrapper;
import android.content.SharedPreferences;

import java.io.File;

/**
 * Isolates every piece of persistent state the app writes while the promo demo runs.
 *
 * The app reaches almost all of its storage through {@code ApplicationLoader.applicationContext}
 * (SharedPreferences, files dir, cache dirs, external dirs). In demo mode that static is this
 * wrapper, so:
 *   - every SharedPreferences file gets the {@value #PREFS_PREFIX} prefix,
 *   - files/cache/external dirs live in {@value #DIR_NAME} sub-directories,
 * and the real account data of the installed app is never touched. Everything is wiped on each
 * demo launch so every recording starts from the same state.
 */
public final class PromoDemoContext extends ContextWrapper {

    public static final String PREFS_PREFIX = "promodemo_";
    public static final String DIR_NAME = "promo-demo-data";

    private final Context base;

    public PromoDemoContext(Context base) {
        super(base);
        this.base = base;
    }

    /** Deletes all demo prefs and directories (called before anything reads them). */
    public void wipe() {
        File prefsDir = new File(base.getApplicationInfo().dataDir, "shared_prefs");
        File[] prefs = prefsDir.listFiles();
        if (prefs != null) {
            for (File f : prefs) {
                if (f.getName().startsWith(PREFS_PREFIX)) {
                    f.delete();
                }
            }
        }
        deleteRecursive(new File(base.getFilesDir(), DIR_NAME));
        deleteRecursive(new File(base.getCacheDir(), DIR_NAME));
        File extCache = base.getExternalCacheDir();
        if (extCache != null) {
            deleteRecursive(new File(extCache, DIR_NAME));
        }
        File extFiles = base.getExternalFilesDir(null);
        if (extFiles != null) {
            deleteRecursive(new File(extFiles, DIR_NAME));
        }
    }

    private static void deleteRecursive(File f) {
        if (f == null || !f.exists()) {
            return;
        }
        File[] children = f.listFiles();
        if (children != null) {
            for (File c : children) {
                deleteRecursive(c);
            }
        }
        f.delete();
    }

    private static File sub(File parent, String child) {
        if (parent == null) {
            return null;
        }
        File dir = child == null ? new File(parent, DIR_NAME) : new File(new File(parent, DIR_NAME), child);
        dir.mkdirs();
        return dir;
    }

    @Override
    public Context getApplicationContext() {
        return this;
    }

    @Override
    public SharedPreferences getSharedPreferences(String name, int mode) {
        return base.getSharedPreferences(PREFS_PREFIX + name, mode);
    }

    @Override
    public boolean deleteSharedPreferences(String name) {
        return base.deleteSharedPreferences(PREFS_PREFIX + name);
    }

    @Override
    public File getFilesDir() {
        return sub(base.getFilesDir(), null);
    }

    @Override
    public File getNoBackupFilesDir() {
        return sub(base.getFilesDir(), "no_backup");
    }

    @Override
    public File getCacheDir() {
        return sub(base.getCacheDir(), null);
    }

    @Override
    public File getCodeCacheDir() {
        return sub(base.getCacheDir(), "code_cache");
    }

    @Override
    public File getExternalCacheDir() {
        return sub(base.getExternalCacheDir(), null);
    }

    @Override
    public File[] getExternalCacheDirs() {
        File dir = getExternalCacheDir();
        return dir == null ? new File[0] : new File[]{dir};
    }

    @Override
    public File getExternalFilesDir(String type) {
        return sub(base.getExternalFilesDir(null), type);
    }

    @Override
    public File[] getExternalFilesDirs(String type) {
        File dir = getExternalFilesDir(type);
        return dir == null ? new File[0] : new File[]{dir};
    }

    @Override
    public File getDir(String name, int mode) {
        return sub(base.getFilesDir(), "app_" + name);
    }

    @Override
    public File getDatabasePath(String name) {
        return new File(sub(base.getFilesDir(), "databases"), name);
    }
}
