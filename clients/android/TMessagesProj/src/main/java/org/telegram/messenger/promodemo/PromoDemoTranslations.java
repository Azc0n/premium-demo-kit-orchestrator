package org.telegram.messenger.promodemo;

import android.util.Log;

import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.DialogObject;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.UserConfig;
import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;

import java.util.ArrayList;
import java.util.HashMap;

/**
 * The translations clip (pipeline/clips/translations), offline.
 * <ul>
 * <li>A chat's {@code "translateFrom": "uk"} makes the dialog translatable at start, off ("Translate to English"):
 * MLKit would need six checked messages, the channel has three posts.</li>
 * <li>A message's {@code "translations": {"en": "<markdown-lite>", "ar": …}} answers {@code messages.translateText} for
 * it (by dialog and id; a reply's quote is requested by the replied message's own id) after the profile's
 * {@code "translationLatencyMs"} (default 350, slow-motion scaled), entities kept; a language without a text gets
 * the original back.</li>
 * </ul>
 */
public final class PromoDemoTranslations {

    private static final String TAG = PromoDemo.TAG;
    static long lastDelayMs;
    private static final HashMap<String, JSONObject> BY_MESSAGE = new HashMap<>();
    private static final HashMap<Long, String> DIALOG_FROM = new HashMap<>();

    private PromoDemoTranslations() {
    }

    static synchronized void register(long dialogId, int messageId, JSONObject translations) {
        BY_MESSAGE.put(dialogId + ":" + messageId, translations);
    }

    static synchronized void registerDialog(long dialogId, String from) {
        DIALOG_FROM.put(dialogId, from);
    }

    /** After seeding: every registered dialog translatable from its language, off (TranslateController's state). */
    public static void applyDialogs() {
        org.telegram.ui.Components.TranslateAlert2.resetToLanguage(); // a previous run's pick
        final HashMap<Long, String> dialogs;
        synchronized (PromoDemoTranslations.class) {
            dialogs = new HashMap<>(DIALOG_FROM);
        }
        if (dialogs.isEmpty()) {
            return;
        }
        AndroidUtilities.runOnUIThread(() -> {
            final int account = UserConfig.selectedAccount;
            for (java.util.Map.Entry<Long, String> e : dialogs.entrySet()) {
                MessagesController.getInstance(account).getTranslateController().promoDemoSetTranslatable(e.getKey(), e.getValue());
            }
            Log.i(TAG, "translations: " + dialogs.size() + " dialogs translatable " + dialogs);
        }, 300); // after TranslateController's own cache load (150 ms after it is built)
    }

    /** The warm-up's reset: every registered dialog off again, its language back to the default, translations dropped. */
    public static void reset() {
        final HashMap<Long, String> dialogs;
        synchronized (PromoDemoTranslations.class) {
            dialogs = new HashMap<>(DIALOG_FROM);
        }
        AndroidUtilities.runOnUIThread(() -> {
            // a language picked in the menu is also the app-wide "translate to" (TranslateAlert2): back to the default
            org.telegram.ui.Components.TranslateAlert2.resetToLanguage();
            final int account = UserConfig.selectedAccount;
            for (java.util.Map.Entry<Long, String> e : dialogs.entrySet()) {
                MessagesController.getInstance(account).getTranslateController().promoDemoReset(e.getKey(), e.getValue());
            }
        });
    }

    /**
     * Command resetTranslation (on the UI thread): one chat untranslated, at once — the app-wide target language back to
     * the default first (a language picked in another chat's menu became it: the bar would read "Translate to Arabic").
     */
    static void resetDialog(long dialogId) {
        org.telegram.ui.Components.TranslateAlert2.resetToLanguage();
        final String from;
        synchronized (PromoDemoTranslations.class) {
            from = DIALOG_FROM.get(dialogId);
        }
        final org.telegram.messenger.TranslateController tc = MessagesController.getInstance(UserConfig.selectedAccount).getTranslateController();
        if (from != null) {
            tc.promoDemoReset(dialogId, from);
        } else {
            tc.toggleTranslatingDialog(dialogId, false);
        }
    }

    private static long latencyMs() {
        final PromoDemoProfile p = PromoDemo.getProfile();
        final long ms = p != null && p.raw != null ? p.raw.optLong("translationLatencyMs", 350) : 350;
        return PromoDemo.scaledDuration(ms);
    }

    static TLObject respond(TLObject req) {
        if (!(req instanceof TLRPC.TL_messages_translateText)) {
            return null;
        }
        final TLRPC.TL_messages_translateText t = (TLRPC.TL_messages_translateText) req;
        if (t.peer == null || t.id == null || t.id.isEmpty()) {
            return null;
        }
        final long did = DialogObject.getPeerDialogId(t.peer);
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        final TLRPC.TL_messages_translateResult res = new TLRPC.TL_messages_translateResult();
        int canned = 0;
        for (int id : t.id) {
            final JSONObject tr;
            synchronized (PromoDemoTranslations.class) {
                tr = BY_MESSAGE.get(did + ":" + id);
            }
            final TLRPC.TL_textWithEntities r = new TLRPC.TL_textWithEntities();
            final String text = tr != null ? tr.optString(t.to_lang, null) : null;
            if (text != null && seeder != null) {
                final ArrayList<TLRPC.MessageEntity> entities = new ArrayList<>();
                r.text = seeder.markdownLite(text, entities);
                r.entities = entities;
                canned++;
            } else {
                r.text = "";
            }
            res.result.add(r);
        }
        if (canned == 0) {
            return null;
        }
        lastDelayMs = latencyMs();
        Log.i(TAG, "translations: " + t.id + " -> " + t.to_lang + " (" + canned + " canned) in " + lastDelayMs + " ms");
        return res;
    }
}
