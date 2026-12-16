package org.telegram.messenger.promodemo;

import android.app.Dialog;
import android.view.View;
import android.widget.PopupWindow;

import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.LaunchActivity;

import java.lang.ref.WeakReference;
import java.util.ArrayList;
import java.util.List;

/**
 * Demo-only registry of the app's windows other than the activity's: popup windows ({@code ActionBarPopupWindow}:
 * message menus, {@code ItemOptions}, action-bar submenus) and dialogs ({@code BottomSheet}, {@code AlertDialog})
 * register their root view when they are shown and leave when they are dismissed, so a scripted target can be
 * resolved in any window and its touch dispatched to that window's root ({@link PromoDemoTargets}). Nothing is
 * recorded unless the demo mode is on.
 */
public final class PromoDemoWindows {

    private static final class Entry {
        final WeakReference<View> view;
        final WeakReference<Object> owner;

        Entry(View view, Object owner) {
            this.view = new WeakReference<>(view);
            this.owner = new WeakReference<>(owner);
        }
    }

    private static final ArrayList<Entry> entries = new ArrayList<>();

    private PromoDemoWindows() {}

    /** @param view the window's content or decor view; @param owner the PopupWindow or Dialog that shows it. */
    public static void add(View view, Object owner) {
        if (!PromoDemo.isEnabled() || view == null) {
            return;
        }
        synchronized (entries) {
            prune();
            for (Entry e : entries) {
                if (e.view.get() == view) {
                    return;
                }
            }
            entries.add(new Entry(view, owner));
        }
    }

    public static void remove(View view) {
        if (!PromoDemo.isEnabled() || view == null) {
            return;
        }
        synchronized (entries) {
            for (int i = entries.size() - 1; i >= 0; i--) {
                final View v = entries.get(i).view.get();
                if (v == null || v == view) {
                    entries.remove(i);
                }
            }
        }
    }

    private static void prune() {
        for (int i = entries.size() - 1; i >= 0; i--) {
            if (entries.get(i).view.get() == null) {
                entries.remove(i);
            }
        }
    }

    /**
     * Root views of the windows a target may live in, topmost first: registered popups and dialogs (newest first),
     * the visible dialog of the last fragment, then the activity's decor view.
     */
    public static List<View> roots() {
        final ArrayList<View> out = new ArrayList<>();
        synchronized (entries) {
            prune();
            for (int i = entries.size() - 1; i >= 0; i--) {
                final View v = entries.get(i).view.get();
                if (v != null && v.isAttachedToWindow()) {
                    final View root = v.getRootView();
                    if (root != null && !out.contains(root)) {
                        out.add(root);
                    }
                }
            }
        }
        final BaseFragment last = LaunchActivity.getLastFragment();
        final Dialog visible = last != null ? last.getVisibleDialog() : null;
        if (visible != null && visible.isShowing() && visible.getWindow() != null) {
            final View root = visible.getWindow().getDecorView();
            if (root.isAttachedToWindow() && !out.contains(root)) {
                out.add(root);
            }
        }
        if (LaunchActivity.instance != null) {
            final View decor = LaunchActivity.instance.getWindow().getDecorView();
            if (!out.contains(decor)) {
                out.add(decor);
            }
        }
        return out;
    }

    /** Root views of popup windows only (context menus, reactions bar), topmost first. */
    public static List<View> popupRoots() {
        return rootsOf(true);
    }

    /** Root views of dialogs only (bottom sheets, alerts), topmost first. */
    public static List<View> dialogRoots() {
        return rootsOf(false);
    }

    private static List<View> rootsOf(boolean popups) {
        final ArrayList<View> out = new ArrayList<>();
        synchronized (entries) {
            prune();
            for (int i = entries.size() - 1; i >= 0; i--) {
                final Entry e = entries.get(i);
                final View v = e.view.get();
                final Object owner = e.owner.get();
                final boolean isPopup = owner instanceof PopupWindow;
                if (v != null && v.isAttachedToWindow() && isPopup == popups) {
                    final View root = v.getRootView();
                    if (root != null && !out.contains(root)) {
                        out.add(root);
                    }
                }
            }
        }
        if (!popups) {
            final BaseFragment last = LaunchActivity.getLastFragment();
            final Dialog visible = last != null ? last.getVisibleDialog() : null;
            if (visible != null && visible.isShowing() && visible.getWindow() != null) {
                final View root = visible.getWindow().getDecorView();
                if (root.isAttachedToWindow() && !out.contains(root)) {
                    out.add(root);
                }
            }
        }
        return out;
    }

    /** The newest registered window owner of a class whose view is on screen (effects: the send preview, the picker), or null. */
    public static <T> T topOwner(Class<T> type) {
        synchronized (entries) {
            prune();
            for (int i = entries.size() - 1; i >= 0; i--) {
                final Entry e = entries.get(i);
                final Object o = e.owner.get();
                final View v = e.view.get();
                if (type.isInstance(o) && v != null && v.isAttachedToWindow()) {
                    return type.cast(o);
                }
            }
        }
        return null;
    }

    /** Dismisses every registered popup and dialog at once (the warm-up's reset). Must run on the UI thread. */
    public static int dismissAll() {
        final ArrayList<Object> owners = new ArrayList<>();
        synchronized (entries) {
            for (int i = entries.size() - 1; i >= 0; i--) {
                final Object o = entries.get(i).owner.get();
                if (o != null && !owners.contains(o)) {
                    owners.add(o);
                }
            }
            entries.clear();
        }
        int n = 0;
        for (Object o : owners) {
            try {
                if (o instanceof PopupWindow) {
                    if (o instanceof org.telegram.ui.ActionBar.ActionBarPopupWindow) {
                        ((org.telegram.ui.ActionBar.ActionBarPopupWindow) o).dismiss(false);
                    } else {
                        ((PopupWindow) o).dismiss();
                    }
                    n++;
                } else if (o instanceof Dialog) {
                    if (((Dialog) o).isShowing()) {
                        ((Dialog) o).dismiss();
                        n++;
                    }
                }
            } catch (Throwable e) {
                android.util.Log.w(PromoDemo.TAG, "dismissAll: " + o.getClass().getSimpleName(), e);
            }
        }
        final BaseFragment last = LaunchActivity.getLastFragment();
        if (last != null && last.getVisibleDialog() != null && last.getVisibleDialog().isShowing()) {
            try {
                last.dismissCurrentDialog();
                n++;
            } catch (Throwable ignore) {
            }
        }
        return n;
    }
}
