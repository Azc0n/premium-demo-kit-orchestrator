package org.telegram.messenger.promodemo;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.os.Build;
import android.util.Log;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.Utilities;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.DialogsActivity;
import org.telegram.ui.LaunchActivity;
import org.telegram.ui.Stories.StoryViewer;

/**
 * Scriptable in-app actions for the recording script, delivered as broadcasts:
 * <pre>adb shell am broadcast -a org.telegram.messenger.PROMO_DEMO -e cmd reset</pre>
 * Commands: {@code reset} (close any story viewer and put the chat list back into its launch state),
 * {@code closeStory}, {@code ping} (logs the current state; the record script waits for it).
 * Gestures themselves are plain {@code adb shell input} swipes, see tools/promo-demo/stories/record.py.
 */
public final class PromoDemoActions extends BroadcastReceiver {

    private static PromoDemoActions instance;

    public static void register(Context context) {
        if (instance != null) {
            return;
        }
        instance = new PromoDemoActions();
        IntentFilter filter = new IntentFilter(PromoDemo.ACTION_COMMAND);
        if (Build.VERSION.SDK_INT >= 33) {
            context.registerReceiver(instance, filter, Context.RECEIVER_EXPORTED);
        } else {
            context.registerReceiver(instance, filter);
        }
    }

    @Override
    public void onReceive(Context context, Intent intent) {
        String cmd = intent.getStringExtra("cmd");
        Log.i(PromoDemo.TAG, "command: " + cmd);
        if (cmd == null) {
            return;
        }
        AndroidUtilities.runOnUIThread(() -> {
            try {
                switch (cmd) {
                    case "reset":
                        closeStory();
                        DialogsActivity dialogs = dialogsActivity();
                        if (dialogs != null) {
                            dialogs.promoDemoResetToLaunchState(intent.getIntExtra("variant", 1));
                        }
                        break;
                    case "closeStory":
                        closeStory();
                        break;
                    case "scenario":
                        PromoDemoAutopilot.start(intent.getStringExtra("name"));
                        break;
                    case "dbdump": { // debugging: -e did <dialog id>: the dialog's stored messages and holes
                        final long did = Long.parseLong(intent.getStringExtra("did"));
                        final org.telegram.messenger.MessagesStorage st = org.telegram.messenger.MessagesStorage.getInstance(org.telegram.messenger.UserConfig.selectedAccount);
                        st.getStorageQueue().postRunnable(() -> {
                            try {
                                final StringBuilder sb = new StringBuilder();
                                org.telegram.SQLite.SQLiteCursor c = st.getDatabase().queryFinalized("SELECT mid, date, out FROM messages_v2 WHERE uid = " + did + " ORDER BY mid");
                                while (c.next()) {
                                    sb.append(" mid=").append(c.intValue(0)).append("/").append(c.intValue(1)).append("/").append(c.intValue(2));
                                }
                                c.dispose();
                                sb.append(" | holes:");
                                c = st.getDatabase().queryFinalized("SELECT start, end FROM messages_holes WHERE uid = " + did);
                                while (c.next()) {
                                    sb.append(" ").append(c.intValue(0)).append("-").append(c.intValue(1));
                                }
                                c.dispose();
                                sb.append(" | dialog:");
                                c = st.getDatabase().queryFinalized("SELECT last_mid, unread_count, inbox_max, outbox_max FROM dialogs WHERE did = " + did);
                                while (c.next()) {
                                    sb.append(" last_mid=").append(c.intValue(0)).append(" unread=").append(c.intValue(1)).append(" inbox_max=").append(c.intValue(2)).append(" outbox_max=").append(c.intValue(3));
                                }
                                c.dispose();
                                Log.i(PromoDemo.TAG, "dbdump " + did + ":" + sb);
                            } catch (Throwable e) {
                                Log.e(PromoDemo.TAG, "dbdump", e);
                            }
                        });
                        break;
                    }
                    case "script": // the generic clip script: -e stage prepare|go|all|warmup|reset [-e path <abs script.json>]
                        PromoDemoScript.start(intent.getStringExtra("stage"), intent.getStringExtra("path"));
                        break;
                    case "swipe": // debugging: -e from "0.86,0.49" -e to "0.16,0.49" --ei durationMs 260 -e easing emphasized --ei holdMs 0
                        PromoDemoAutopilot.swipeCommand(intent.getStringExtra("from"), intent.getStringExtra("to"),
                                intent.getIntExtra("durationMs", 300), intent.getStringExtra("easing"), intent.getIntExtra("holdMs", 0));
                        break;
                    case "tap": // debugging: -e at "0.8,0.5" --ei durationMs 50
                        PromoDemoAutopilot.tapCommand(intent.getStringExtra("at"), intent.getIntExtra("durationMs", 50));
                        break;
                    case "prepare": {
                        DialogsActivity d = dialogsActivity();
                        boolean ok = d != null && d.promoDemoPrepare();
                        Log.i(PromoDemo.TAG, ok ? "prepare ok" : "prepare not ready");
                        break;
                    }
                    case "settingsTab":
                        PromoDemoAutopilot.selectSettingsTab();
                        Log.i(PromoDemo.TAG, "settings tab selected");
                        break;
                    case "openChat": // -e name Emma: the chat, at once (no transition), at the profile's quote when it has one
                        PromoDemoQuote.openChat(intent.getStringExtra("name"));
                        break;
                    case "geometry": // -e name t0 | end: the article's frame on screen, logged
                        PromoDemoQuote.logGeometry(intent.getStringExtra("name"));
                        break;
                    case "point": { // debugging: -e name quote.start | quote.end | toolbar.quote | composer.send | reply.header
                        final String name = intent.getStringExtra("name");
                        final BaseFragment last = LaunchActivity.getLastFragment(), visible = LaunchActivity.getLastFragmentIncludeMainTabs();
                        Log.i(PromoDemo.TAG, "point: last fragment " + (last == null ? "null" : last.getClass().getName()) + ", visible "
                            + (visible == null ? "null" : visible.getClass().getName()) + ", back button "
                            + (visible == null || visible.getActionBar() == null || visible.getActionBar().getBackButton() == null ? "none"
                                : "laidOut=" + visible.getActionBar().getBackButton().isLaidOut() + " shown=" + visible.getActionBar().getBackButton().isShown()));
                        Utilities.globalQueue.postRunnable(() -> {
                            final PromoDemoAutopilot.Point p = PromoDemoAutopilot.resolve(name);
                            Log.i(PromoDemo.TAG, "point " + name + " = " + (p == null ? "null" : (int) p.x + "," + (int) p.y + (p.root != null ? " (own window)" : "")));
                        });
                        break;
                    }
                    case "ping":
                        Log.i(PromoDemo.TAG, "pong dialogs=" + (dialogsActivity() != null) + " story=" + (storyViewer() != null));
                        break;
                }
            } catch (Throwable e) {
                Log.e(PromoDemo.TAG, "command failed: " + cmd, e);
            }
        });
    }

    private static StoryViewer storyViewer() {
        BaseFragment f = LaunchActivity.getLastFragmentIncludeMainTabs();
        if (f == null) {
            return null;
        }
        StoryViewer v = f.getLastStoryViewer();
        return v != null && v.isShown() ? v : null;
    }

    private static void closeStory() {
        StoryViewer v = storyViewer();
        if (v != null) {
            v.close(false);
        }
    }

    private static DialogsActivity dialogsActivity() {
        BaseFragment f = LaunchActivity.getLastFragmentIncludeMainTabs();
        return f instanceof DialogsActivity ? (DialogsActivity) f : null;
    }
}
