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
import org.telegram.tgnet.tl.TL_account;

import java.util.ArrayList;
import java.util.Calendar;
import java.util.HashMap;
import java.util.Map;

/**
 * The last_seen clip (pipeline/clips/last_seen). Profile {@code "privacy": {"lastSeen", "phoneNumber", "profilePhoto",
 * "bio": "everybody|contacts|nobody", "hideReadTime", "accountTtlDays", "blockedCount", "devices", "twoStep"}} answers
 * the Privacy and Security screen's requests offline (account.getPrivacy per key, kept when the screen sets a rule;
 * the global privacy settings with Hide Read Time; the account TTL; the blocked count; the sessions; the password);
 * a message's {@code "readTime"} answers messages.getOutboxReadDate (the menu's "read today at …" row); profile
 * {@code "lastSeenPill": true} shows the profile's "when?" pill to a Premium viewer (the product shows it only to a
 * non-Premium one; the clip's viewer is Premium for the read-time row); command {@code revealLastSeen {peer, time |
 * hidden}} sets the contact's status to "last seen at <time>" today, or back to "recently" (hidden by the viewer).
 */
public final class PromoDemoLastSeen {

    private static final String TAG = PromoDemo.TAG;

    /** The rules the screen set during this launch, by the key's class name. */
    private static final Map<String, ArrayList<TLRPC.PrivacyRule>> rules = new HashMap<>();
    private static Boolean hideReadMarks;
    private static final Map<Integer, Integer> readDates = new HashMap<>();

    private PromoDemoLastSeen() {
    }

    private static JSONObject privacy() {
        final PromoDemoProfile p = PromoDemo.getProfile();
        return PromoDemo.isEnabled() && p != null && p.raw != null ? p.raw.optJSONObject("privacy") : null;
    }

    public static boolean pillForPremium() {
        final PromoDemoProfile p = PromoDemo.getProfile();
        return PromoDemo.isEnabled() && p != null && p.raw != null && p.raw.optBoolean("lastSeenPill", false);
    }

    /** "9:30:20" read for a message sent at "9:30" (its date): the date plus the difference. */
    static void registerReadTime(int msgId, int date, String time, String readTime) {
        final int sent = secondsOfDay(time), read = secondsOfDay(readTime);
        if (read < 0) {
            return;
        }
        readDates.put(msgId, sent >= 0 ? date + (read - sent) : date);
    }

    private static int secondsOfDay(String s) {
        if (s == null) {
            return -1;
        }
        try {
            String t = s.trim().toUpperCase();
            boolean pm = t.endsWith("PM"), am = t.endsWith("AM");
            if (pm || am) {
                t = t.substring(0, t.length() - 2).trim();
            }
            final String[] parts = t.split(":");
            int h = Integer.parseInt(parts[0]);
            final int m = parts.length > 1 ? Integer.parseInt(parts[1]) : 0;
            final int sec = parts.length > 2 ? Integer.parseInt(parts[2]) : 0;
            if (pm && h < 12) {
                h += 12;
            } else if (am && h == 12) {
                h = 0;
            }
            return h * 3600 + m * 60 + sec;
        } catch (Exception e) {
            return -1;
        }
    }

    private static String valueFor(TLRPC.InputPrivacyKey key, JSONObject privacy) {
        if (key instanceof TLRPC.TL_inputPrivacyKeyStatusTimestamp) {
            return privacy.optString("lastSeen", "everybody");
        } else if (key instanceof TLRPC.TL_inputPrivacyKeyPhoneNumber) {
            return privacy.optString("phoneNumber", "nobody");
        } else if (key instanceof TLRPC.TL_inputPrivacyKeyProfilePhoto) {
            return privacy.optString("profilePhoto", "everybody");
        } else if (key instanceof TLRPC.TL_inputPrivacyKeyAbout) {
            return privacy.optString("bio", "everybody");
        } else if (key instanceof TLRPC.TL_inputPrivacyKeyAddedByPhone) {
            return "everybody";
        }
        return privacy.optString("other", "everybody");
    }

    private static ArrayList<TLRPC.PrivacyRule> rulesFor(String value) {
        final ArrayList<TLRPC.PrivacyRule> list = new ArrayList<>();
        if ("nobody".equals(value)) {
            list.add(new TLRPC.TL_privacyValueDisallowAll());
        } else if ("contacts".equals(value)) {
            list.add(new TLRPC.TL_privacyValueAllowContacts());
            list.add(new TLRPC.TL_privacyValueDisallowAll());
        } else {
            list.add(new TLRPC.TL_privacyValueAllowAll());
        }
        return list;
    }

    /** The screen's input rules as the rules the server would send back (lists of users and chats are not kept). */
    private static ArrayList<TLRPC.PrivacyRule> fromInput(ArrayList<TLRPC.InputPrivacyRule> input) {
        final ArrayList<TLRPC.PrivacyRule> list = new ArrayList<>();
        for (TLRPC.InputPrivacyRule r : input) {
            if (r instanceof TLRPC.TL_inputPrivacyValueAllowAll) {
                list.add(new TLRPC.TL_privacyValueAllowAll());
            } else if (r instanceof TLRPC.TL_inputPrivacyValueDisallowAll) {
                list.add(new TLRPC.TL_privacyValueDisallowAll());
            } else if (r instanceof TLRPC.TL_inputPrivacyValueAllowContacts) {
                list.add(new TLRPC.TL_privacyValueAllowContacts());
            } else if (r instanceof TLRPC.TL_inputPrivacyValueDisallowContacts) {
                list.add(new TLRPC.TL_privacyValueDisallowContacts());
            }
        }
        if (list.isEmpty()) {
            list.add(new TLRPC.TL_privacyValueDisallowAll());
        }
        return list;
    }

    private static TLRPC.TL_globalPrivacySettings globalSettings(JSONObject privacy) {
        final TLRPC.TL_globalPrivacySettings g = new TLRPC.TL_globalPrivacySettings();
        g.hide_read_marks = hideReadMarks != null ? hideReadMarks : privacy.optBoolean("hideReadTime", false);
        return g;
    }

    static TLObject respond(TLObject req) {
        if (req instanceof TLRPC.TL_messages_getOutboxReadDate) {
            final Integer date = readDates.get(((TLRPC.TL_messages_getOutboxReadDate) req).msg_id);
            if (date != null) {
                final TLRPC.TL_outboxReadDate res = new TLRPC.TL_outboxReadDate();
                res.date = date;
                return res;
            }
            return null;
        }
        final JSONObject privacy = privacy();
        if (privacy == null) {
            return null;
        }
        if (req instanceof TL_account.getPrivacy) {
            final TLRPC.InputPrivacyKey key = ((TL_account.getPrivacy) req).key;
            final TL_account.privacyRules res = new TL_account.privacyRules();
            final ArrayList<TLRPC.PrivacyRule> set = key != null ? rules.get(key.getClass().getSimpleName()) : null;
            res.rules = set != null ? new ArrayList<>(set) : rulesFor(valueFor(key, privacy));
            return res;
        }
        if (req instanceof TL_account.setPrivacy) {
            final TL_account.setPrivacy set = (TL_account.setPrivacy) req;
            final ArrayList<TLRPC.PrivacyRule> list = fromInput(set.rules);
            if (set.key != null) {
                rules.put(set.key.getClass().getSimpleName(), list);
            }
            final TL_account.privacyRules res = new TL_account.privacyRules();
            res.rules = new ArrayList<>(list);
            return res;
        }
        if (req instanceof TL_account.getGlobalPrivacySettings) {
            return globalSettings(privacy);
        }
        if (req instanceof TL_account.setGlobalPrivacySettings) {
            final TLRPC.GlobalPrivacySettings s = ((TL_account.setGlobalPrivacySettings) req).settings;
            if (s != null) {
                hideReadMarks = s.hide_read_marks;
            }
            return globalSettings(privacy);
        }
        if (req instanceof TL_account.getAccountTTL) {
            final TLRPC.TL_accountDaysTTL res = new TLRPC.TL_accountDaysTTL();
            res.days = privacy.optInt("accountTtlDays", 180);
            return res;
        }
        if (req instanceof TLRPC.TL_messages_getDefaultHistoryTTL) {
            final TLRPC.TL_defaultHistoryTTL res = new TLRPC.TL_defaultHistoryTTL();
            res.period = 0;
            return res;
        }
        if (req instanceof TLRPC.TL_contacts_getBlocked) {
            final TLRPC.TL_contacts_blockedSlice res = new TLRPC.TL_contacts_blockedSlice();
            res.count = privacy.optInt("blockedCount", 0);
            return res;
        }
        if (req instanceof TL_account.getPassword) {
            final TL_account.TL_password res = new TL_account.TL_password();
            res.has_password = privacy.optBoolean("twoStep", false);
            res.new_algo = new TLRPC.TL_passwordKdfAlgoUnknown();
            res.new_secure_algo = new TLRPC.TL_securePasswordKdfAlgoUnknown();
            res.secure_random = new byte[0];
            return res;
        }
        return null;
    }

    /** {@code revealLastSeen {peer, time: "9:41"}} (today at that time) or {@code {peer, hidden: true}} (recently, by me). */
    static void reveal(JSONObject params) {
        final long uid = PromoDemoScript.dialogId(params != null ? params.optString("peer", null) : null);
        final boolean hidden = params != null && params.optBoolean("hidden", false);
        final String time = params != null ? params.optString("time", "9:41") : "9:41";
        AndroidUtilities.runOnUIThread(() -> {
            final int account = UserConfig.selectedAccount;
            final MessagesController mc = MessagesController.getInstance(account);
            final TLRPC.User user = mc.getUser(uid);
            if (user == null) {
                Log.w(TAG, "revealLastSeen: no user " + uid);
                return;
            }
            if (hidden) {
                final TLRPC.TL_userStatusRecently st = new TLRPC.TL_userStatusRecently();
                st.by_me = true;
                user.status = st;
            } else {
                final int sec = Math.max(0, secondsOfDay(time));
                final Calendar c = Calendar.getInstance();
                c.set(Calendar.HOUR_OF_DAY, sec / 3600);
                c.set(Calendar.MINUTE, (sec / 60) % 60);
                c.set(Calendar.SECOND, sec % 60);
                c.set(Calendar.MILLISECOND, 0);
                final TLRPC.TL_userStatusOffline st = new TLRPC.TL_userStatusOffline();
                st.expires = (int) (c.getTimeInMillis() / 1000);
                user.status = st;
            }
            user.flags |= 64;
            mc.putUser(user, false);
            final ArrayList<TLRPC.User> users = new ArrayList<>();
            users.add(user);
            MessagesStorage.getInstance(account).putUsersAndChats(users, null, false, true);
            NotificationCenter.getInstance(account).postNotificationName(NotificationCenter.updateInterfaces, MessagesController.UPDATE_MASK_STATUS);
        });
        PromoDemoScript.log(PromoDemoScript.obj("event", "revealLastSeen", "user", uid, "hidden", hidden, "time", time));
    }
}
