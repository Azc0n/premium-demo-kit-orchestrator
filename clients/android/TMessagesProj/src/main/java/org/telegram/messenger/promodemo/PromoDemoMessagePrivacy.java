package org.telegram.messenger.promodemo;

import android.util.Log;

import org.json.JSONObject;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.MessagesStorage;
import org.telegram.messenger.NotificationCenter;
import org.telegram.messenger.UserConfig;
import org.telegram.tgnet.TLObject;
import org.telegram.tgnet.TLRPC;
import org.telegram.tgnet.tl.TL_stars;

/**
 * The message_privacy clip (pipeline/clips/message_privacy), the sender's take. A contact's {@code "requiresPremium"} /
 * {@code "chargesStars"} go into its seeded user and full user (the chat's lock card: "Subscribe to Premium to message
 * Alice" / "Alice charges ⭐100 for each message", the paid composer); command {@code setRequirement {peer, premium,
 * stars}} switches it during the take; the self's {@code me.starsBalance} answers {@code payments.getStarsStatus} (the
 * Confirm Payment dialog waits for it); profile {@code "paidMessagesNoUndo"}: a paid send goes out at once (no 3-s Undo
 * window, so the script confirms it), the send made by the dialog's own Pay button shows no "Message Sent" toast (as
 * iOS and the old clip), the next one does, for a clip-time while.
 */
public final class PromoDemoMessagePrivacy {

    private static final String TAG = PromoDemo.TAG;

    private PromoDemoMessagePrivacy() {
    }

    static void applyRequirement(TLRPC.User user, TLRPC.UserFull full, boolean premium, long stars) {
        user.contact_require_premium = premium;
        user.send_paid_messages_stars = stars;
        if (premium) {
            user.flags2 |= 1024;
        } else {
            user.flags2 &= ~1024;
        }
        if (stars > 0) {
            user.flags2 |= 1 << 14;
        } else {
            user.flags2 &= ~(1 << 14);
        }
        if (full != null) {
            full.contact_require_premium = premium;
            full.send_paid_messages_stars = stars;
            if (stars > 0) {
                full.flags2 |= 1 << 14;
            } else {
                full.flags2 &= ~(1 << 14);
            }
        }
    }

    private static JSONObject config() {
        final PromoDemoProfile p = PromoDemo.getProfile();
        return PromoDemo.isEnabled() && p != null ? p.raw : null;
    }

    /** {@code paidMessagesNoUndo}. */
    public static boolean noUndo() {
        final JSONObject c = config();
        return c != null && c.optBoolean("paidMessagesNoUndo", false);
    }

    static TLObject respond(TLObject req) {
        if (req instanceof TL_stars.TL_payments_getStarsStatus) {
            final JSONObject c = config();
            final JSONObject me = c != null ? c.optJSONObject("me") : null;
            if (me == null || !me.has("starsBalance")) {
                return null;
            }
            final TL_stars.TL_payments_starsStatus status = new TL_stars.TL_payments_starsStatus();
            final TL_stars.TL_starsAmount amount = new TL_stars.TL_starsAmount();
            amount.amount = me.optLong("starsBalance");
            status.balance = amount;
            Log.i(TAG, "message_privacy: stars balance " + amount.amount);
            return status;
        }
        return null;
    }

    /** Command setRequirement {peer, premium: bool, stars: n} (from the script thread). */
    static void setRequirement(JSONObject params) {
        final long uid = PromoDemoScript.dialogId(params != null ? params.optString("peer", null) : null);
        final boolean premium = params.optBoolean("premium", false);
        final long stars = params.optLong("stars", 0);
        AndroidUtilities.runOnUIThread(() -> {
            final int account = UserConfig.selectedAccount;
            final MessagesController mc = MessagesController.getInstance(account);
            final TLRPC.User user = mc.getUser(uid);
            final TLRPC.UserFull full = mc.getUserFull(uid);
            if (user == null || full == null) {
                Log.w(TAG, "setRequirement: no seeded full user " + uid);
                return;
            }
            applyRequirement(user, full, premium, stars);
            mc.putUser(user, false);
            mc.promoDemoForgetContactRequirement(uid);
            MessagesStorage.getInstance(account).updateUserInfo(full, true);
            NotificationCenter.getInstance(account).postNotificationName(NotificationCenter.userInfoDidLoad, uid, full);
            NotificationCenter.getInstance(account).postNotificationName(NotificationCenter.updateInterfaces, MessagesController.UPDATE_MASK_STATUS);
        });
        PromoDemoScript.log(PromoDemoScript.obj("event", "setRequirement", "user", uid, "premium", premium, "stars", stars));
    }
}
