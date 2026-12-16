// NEW FILE -> tmessages-beta-private/TMessagesProj/src/main/java/org/telegram/messenger/promodemo/PromoDemoVideoChat.java
package org.telegram.messenger.promodemo;

import android.graphics.Bitmap;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.PixelCopy;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.TextView;

import androidx.annotation.Nullable;

import org.json.JSONArray;
import org.json.JSONObject;
import org.telegram.messenger.AccountInstance;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.ChatObject;
import org.telegram.messenger.LocaleController;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.NotificationCenter;
import org.telegram.messenger.R;
import org.telegram.messenger.UserConfig;
import org.telegram.messenger.utils.Choreographer60FpsContent;
import org.telegram.messenger.voip.VoIPService;
import org.telegram.tgnet.ConnectionsManager;
import org.telegram.tgnet.TLRPC;
import org.telegram.tgnet.tl.TL_phone;
import org.telegram.ui.Cells.GroupCallUserCell;
import org.telegram.ui.ChatActivity;
import org.telegram.ui.Components.FragmentContextView;
import org.telegram.ui.GroupCallActivity;
import org.telegram.ui.LaunchActivity;

import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/**
 * emoji_status, DECISIONS 60 (Android): the old clip's video chat scene, offline. The real {@link VoIPService} runs (the
 * call screen reads it in ~90 places), but for the staged call it never builds a tgcalls instance, never shows a
 * notification and never touches the audio device; the call is established at once and the screen opened directly.
 * <ul>
 * <li>Command {@code videoChatSetup {group, participants: [{peer, about?, speaking?}]}}: the group (a seeded basic group
 * with a full chat, i.e. a profile "onlineCount") gets a {@code ChatObject.Call} with these participants (sorted in this
 * order: ChatObject.Call.sortParticipants orders by active_date, newest first), put into MessagesController
 * ({@code putGroupCall}: chatFull.call set, groupCallUpdated posted). The chat's FragmentContextView then shows
 * "Video Chat · N participants · Join". Schedule it before the chat opens.</li>
 * <li>Join (a real tap on {@code chat.callPanel}): FragmentContextView → VoIPHelper.startCall → VoIPHelper.doInitiateCall,
 * whose demo branch joins as the account with no JoinCallAlert (phone.getGroupCallJoinAs is never answered offline) →
 * VoIPService.onStartCommand → startGroupCall's demo branch → {@link #onEstablished}: the account added as the last
 * participant (muted, may unmute: "Unmute"), the speaker's voice levels ticking, {@code GroupCallActivity.create}.</li>
 * <li>Command {@code statusBurst {peer, where: "call"}} (PromoDemoEmojiStatusStage2): the app's status-set effect on a
 * participant row ({@link #callRow}).</li>
 * <li>Command {@code statusReturn {step: "cover", source: "call", ...}} then {@code {step: "slide"}}
 * (PromoDemoEmojiStatusStage2): the ending — a picture of the call screen laid over the activity ({@link #coverWithCall}),
 * the call left under it ({@link #endUnderCover}: the sheet hidden, hangUp, dismissed without animation), the statuses
 * reset and the start tab selected under the picture, then the picture slides off to the right (the old clip's end).</li>
 * </ul>
 * Nothing here is reachable unless {@link PromoDemo#isEnabled()} and a call was staged.
 */
public final class PromoDemoVideoChat {

    private static final long CALL_ID_BASE = 0x5EEDCA1100000000L;
    private static final int SOURCE_BASE = 0x5EED0;

    /** The staged group (TL_chat id); 0 = no demo call. */
    private static volatile long stagedChatId;
    private static int selfActiveDate;
    private static int speakerSource;
    private static Choreographer60FpsContent.FrameCallback ticker;
    private static boolean holdingStatusBar;

    private PromoDemoVideoChat() {
    }

    // ---------------------------------------------------------------- hooks in the app (UI thread)

    /** VoIPHelper / VoIPService: the staged demo call of this group. */
    public static boolean isDemoCall(long chatId) {
        return PromoDemo.isEnabled() && chatId != 0 && chatId == stagedChatId;
    }

    public static boolean isDemoCall(@Nullable ChatObject.Call call) {
        return call != null && isDemoCall(call.chatId);
    }

    /** VoIPService.onCreate: no foreground notification (its icon would enter the status bar mid-clip). */
    public static boolean suppressForeground() {
        return PromoDemo.isEnabled() && stagedChatId != 0;
    }

    /** GroupCallActivity: the sheet opens at full height (the expanded look of the old clip: back arrow, title, rows at the top). */
    public static boolean fullHeight() {
        return PromoDemo.isEnabled() && stagedChatId != 0;
    }

    /** VoIPHelper's demo branch: the account joins as itself. */
    public static TLRPC.InputPeer selfInputPeer(AccountInstance account) {
        return account.getMessagesController().getInputPeer(account.getUserConfig().getClientUserId());
    }

    /**
     * VoIPService.startGroupCall's demo branch, right after STATE_ESTABLISHED: the account joins as the last participant,
     * the speaker starts talking and the call screen opens (as LaunchActivity's "voip_chat" intent would, without the
     * activity's pause/resume round trip).
     */
    public static void onEstablished(VoIPService service) {
        final ChatObject.Call call = service.groupCall;
        if (call == null) {
            return;
        }
        final int account = service.getAccount();
        final long selfId = service.getSelfId();
        if (call.participants.get(selfId) == null) {
            final TLRPC.TL_groupCallParticipant self = new TLRPC.TL_groupCallParticipant();
            self.peer = new TLRPC.TL_peerUser();
            self.peer.user_id = selfId;
            self.self = true;
            self.muted = true;
            self.can_self_unmute = true;
            self.volume = 10000;
            self.date = ConnectionsManager.getInstance(account).getCurrentTime();
            self.active_date = selfActiveDate;
            call.participants.put(selfId, self);
            call.sortedParticipants.add(self);
            call.call.participants_count++;
            call.sortParticipants();
        }
        startTicker(call);
        final LaunchActivity activity = LaunchActivity.instance;
        if (activity != null) {
            GroupCallActivity.create(activity, AccountInstance.getInstance(account), null, null, false, null);
            if (GroupCallActivity.groupCallInstance != null) {
                GroupCallActivity.groupCallUiVisible = true;
            }
        }
        PromoDemoScript.log(PromoDemoScript.obj("event", "videoChatEstablished", "participants", call.sortedParticipants.size(),
                "screen", GroupCallActivity.groupCallInstance != null));
    }

    // ---------------------------------------------------------------- script side

    /** Script commands (script thread). */
    static void command(String name, JSONObject params) {
        final JSONObject p = params != null ? params : new JSONObject();
        if ("videoChatSetup".equals(name)) {
            setup(p);
        } else {
            throw new PromoDemoTargets.NotFound("PromoDemoVideoChat: unknown command '" + name + "'");
        }
    }

    private static void setup(JSONObject p) {
        final String group = p.optString("group", null);
        final long did = PromoDemoScript.dialogId(group);
        if (did >= 0) {
            throw new PromoDemoTargets.NotFound("videoChatSetup: '" + group + "' is not a group");
        }
        final long chatId = -did;
        final JSONArray list = p.optJSONArray("participants");
        if (list == null || list.length() == 0) {
            throw new PromoDemoTargets.NotFound("videoChatSetup needs params.participants");
        }
        final int n = list.length();
        final long[] uids = new long[n];
        final String[] abouts = new String[n];
        final boolean[] speaking = new boolean[n];
        for (int i = 0; i < n; i++) {
            final JSONObject o = list.optJSONObject(i);
            if (o == null) {
                throw new PromoDemoTargets.NotFound("videoChatSetup: participant " + i + " is not an object");
            }
            uids[i] = PromoDemoScript.dialogId(o.optString("peer", null));
            abouts[i] = o.has("about") ? o.optString("about") : null;
            speaking[i] = o.optBoolean("speaking", false);
        }
        final String staged = PromoDemoScript.ui(() -> {
            final int account = UserConfig.selectedAccount;
            final MessagesController mc = MessagesController.getInstance(account);
            if (mc.getChatFull(chatId) == null) {
                throw new PromoDemoTargets.NotFound("videoChatSetup: '" + group + "' has no full chat (give the group an \"onlineCount\" in the profile)");
            }
            final int now = ConnectionsManager.getInstance(account).getCurrentTime();
            final TL_phone.groupCall res = new TL_phone.groupCall();
            final TLRPC.TL_groupCall gc = new TLRPC.TL_groupCall();
            gc.id = CALL_ID_BASE + chatId;
            gc.access_hash = CALL_ID_BASE ^ chatId;
            gc.participants_count = n;
            gc.version = 1;
            gc.can_start_video = true;
            gc.unmuted_video_limit = 30;
            res.call = gc;
            res.participants_next_offset = "";
            speakerSource = 0;
            final StringBuilder names = new StringBuilder();
            for (int i = 0; i < n; i++) {
                final TLRPC.TL_groupCallParticipant x = new TLRPC.TL_groupCallParticipant();
                x.peer = new TLRPC.TL_peerUser();
                x.peer.user_id = uids[i];
                x.date = now - 900 + i;
                x.active_date = now - 300 - i; // the listed order (sortParticipants: newest active_date first)
                x.source = SOURCE_BASE + i;
                x.volume = 10000;
                x.can_self_unmute = true;
                x.muted = !speaking[i];
                x.about = abouts[i];
                if (speaking[i] && speakerSource == 0) {
                    speakerSource = x.source;
                }
                res.participants.add(x);
                names.append(i > 0 ? ", " : "").append(uids[i]).append(speaking[i] ? " (speaking)" : "");
            }
            selfActiveDate = now - 300 - n; // the account joins last
            final ChatObject.Call call = new ChatObject.Call();
            call.setCall(AccountInstance.getInstance(account), chatId, res); // its loadMembers request is swallowed offline
            stagedChatId = chatId;
            mc.putGroupCall(chatId, call); // chatFull.call = this call; groupCallUpdated (an open chat re-checks its bar)
            return names.toString();
        });
        PromoDemoScript.log(PromoDemoScript.obj("event", "videoChatSetup", "group", group, "chatId", chatId, "participants", staged));
    }

    /** PromoDemoTargets {@code chat.callPanel}: the Join pill of the chat's video chat bar (UI thread), or null. */
    @Nullable
    static View joinButton(ChatActivity chat) {
        final View root = chat.getFragmentView();
        return root != null ? findJoin(root, LocaleController.getString(R.string.VoipChatJoin), false) : null;
    }

    @Nullable
    private static View findJoin(View v, String join, boolean insideBar) {
        final boolean bar = insideBar || v instanceof FragmentContextView;
        if (bar && v instanceof TextView && v.isShown() && join.contentEquals(((TextView) v).getText())) {
            return v;
        }
        if (v instanceof ViewGroup) {
            final ViewGroup g = (ViewGroup) v;
            for (int i = 0; i < g.getChildCount(); i++) {
                final View found = findJoin(g.getChildAt(i), join, bar);
                if (found != null) {
                    return found;
                }
            }
        }
        return null;
    }

    /** PromoDemoEmojiStatusStage2 {@code statusBurst where "call"}: the participant's row in the open call screen (UI thread). */
    @Nullable
    static View callRow(long uid) {
        final GroupCallActivity sheet = GroupCallActivity.groupCallInstance;
        final Window w = sheet != null ? sheet.getWindow() : null;
        return w != null ? findCell(w.getDecorView(), uid) : null;
    }

    @Nullable
    private static View findCell(View v, long uid) {
        if (v instanceof GroupCallUserCell && ((GroupCallUserCell) v).getPeerId() == uid && v.isAttachedToWindow() && v.isShown()) {
            return v;
        }
        if (v instanceof ViewGroup) {
            final ViewGroup g = (ViewGroup) v;
            for (int i = 0; i < g.getChildCount(); i++) {
                final View found = findCell(g.getChildAt(i), uid);
                if (found != null) {
                    return found;
                }
            }
        }
        return null;
    }

    /**
     * statusReturn {source: "call"} (script thread): an exact picture of the call screen's window (PixelCopy) laid over
     * the activity window, as PromoDemoScript.coverWindow does for the activity itself. Null when no call screen is open.
     */
    @Nullable
    static View coverWithCall() {
        final CountDownLatch shot = new CountDownLatch(1);
        final Bitmap[] bitmap = new Bitmap[1];
        final int[] result = {-1};
        final int[] size = new int[4];
        final Boolean requested = PromoDemoScript.ui(() -> {
            final GroupCallActivity sheet = GroupCallActivity.groupCallInstance;
            final Window w = sheet != null ? sheet.getWindow() : null;
            if (w == null || LaunchActivity.instance == null) {
                return false;
            }
            final View decor = w.getDecorView();
            final View activityDecor = LaunchActivity.instance.getWindow().getDecorView();
            size[0] = decor.getWidth();
            size[1] = decor.getHeight();
            size[2] = activityDecor.getWidth();
            size[3] = activityDecor.getHeight();
            bitmap[0] = Bitmap.createBitmap(decor.getWidth(), decor.getHeight(), Bitmap.Config.ARGB_8888);
            PixelCopy.request(w, bitmap[0], r -> {
                result[0] = r;
                shot.countDown();
            }, new Handler(Looper.getMainLooper()));
            return true;
        });
        if (!Boolean.TRUE.equals(requested)) {
            return null;
        }
        try {
            shot.await(3, TimeUnit.SECONDS);
        } catch (InterruptedException ignore) {
        }
        if (result[0] != PixelCopy.SUCCESS) {
            return null;
        }
        // the two windows should be the same size (both edge to edge); FIT_XY would stretch a difference — check the log
        PromoDemoScript.log(PromoDemoScript.obj("event", "videoChatCover", "callWindow", size[0] + "x" + size[1], "activityWindow", size[2] + "x" + size[3]));
        return PromoDemoScript.ui(() -> {
            final ViewGroup decor = (ViewGroup) LaunchActivity.instance.getWindow().getDecorView();
            final ImageView cover = new ImageView(LaunchActivity.instance);
            cover.setImageBitmap(bitmap[0]);
            cover.setScaleType(ImageView.ScaleType.FIT_XY);
            decor.addView(cover, new FrameLayout.LayoutParams(size[0], size[1]));
            return cover;
        });
    }

    /**
     * statusReturn {source: "call"} (script thread), after the cover: the call screen made transparent (its picture now
     * shows from the activity window), the call left as the screen's Leave does (hangUp first: no in-call bar, no PiP,
     * FragmentContextView sees isHangingUp), the screen dismissed without its slide. The activity's status bar keeps the
     * call's light icons while the dark picture covers it ({@link #holdLightStatusBar}).
     */
    static void endUnderCover() {
        SystemClock.sleep(Math.max(17, PromoDemo.scaledDuration(17))); // the cover drawn once in the activity window
        PromoDemoScript.ui(() -> {
            stopTicker();
            holdLightStatusBar(true);
            final GroupCallActivity sheet = GroupCallActivity.groupCallInstance;
            if (sheet != null && sheet.getWindow() != null) {
                sheet.getWindow().getDecorView().setAlpha(0f);
            }
            final VoIPService service = VoIPService.getSharedInstance();
            if (service != null && isDemoCall(service.groupCall)) {
                service.hangUp(0);
            }
            if (sheet != null) {
                sheet.skipDismissAnimation();
                sheet.dismiss();
            }
            return null;
        });
        PromoDemoScript.log(PromoDemoScript.obj("event", "videoChatEnded", "under", "cover"));
    }

    /** UI thread. true: the activity's status bar icons light (the dark call picture over it); false: the screen's own again. */
    static void holdLightStatusBar(boolean hold) {
        final LaunchActivity a = LaunchActivity.instance;
        if (a == null) {
            return;
        }
        if (hold) {
            holdingStatusBar = true;
            AndroidUtilities.setLightStatusBar(a.getWindow(), false);
        } else if (holdingStatusBar) {
            holdingStatusBar = false;
            a.checkSystemBarColors(true, true, false);
        }
    }

    static boolean isHoldingStatusBar() {
        return holdingStatusBar;
    }

    /** PromoDemoScript.resetToStart (script thread): a call the warm-up left open is left, its screen and ticker gone. */
    static void reset() {
        PromoDemoScript.ui(() -> {
            stopTicker();
            final VoIPService service = VoIPService.getSharedInstance();
            if (service != null && isDemoCall(service.groupCall)) {
                service.hangUp(0);
            }
            final GroupCallActivity sheet = GroupCallActivity.groupCallInstance;
            if (sheet != null) {
                sheet.skipDismissAnimation();
                sheet.dismiss();
            }
            holdLightStatusBar(false);
            return null;
        });
    }

    // ---------------------------------------------------------------- the speaker

    /**
     * The staged speaker "talks": every 6th display frame (~100 ms of wall time — ChatObject.Call drops a speaker after
     * 500 ms of SystemClock.uptimeMillis without a level, which a 5x take does not slow down) a voice level goes through
     * the same three paths the native callback feeds (VoIPService.createGroupInstance's audio levels lambda), the level
     * itself a smooth function of the clip clock, so it moves at natural speed in the sped-up take.
     */
    private static void startTicker(ChatObject.Call call) {
        stopTicker();
        if (speakerSource == 0) {
            return;
        }
        final int source = speakerSource;
        final int[] frames = {0};
        final double frameMs = 1000.0 / 60 * PromoDemo.timeScale();
        final Choreographer60FpsContent.FrameCallback cb = frameTimeNanos -> {
            final VoIPService service = VoIPService.getSharedInstance();
            if (service == null || service.groupCall != call) {
                stopTicker();
                return;
            }
            if (frames[0]++ % 6 != 0) {
                return;
            }
            final double clip = (frameTimeNanos / 1_000_000.0 - PromoDemoScript.clipT0()) / frameMs / 60.0;
            final float level = (float) (0.35 + 0.3 * Math.abs(Math.sin(clip * 5.3) * Math.sin(clip * 1.9 + 1.0)));
            final int[] uids = {source};
            final float[] levels = {level};
            final boolean[] voice = {true};
            call.processVoiceLevelsUpdate(uids, levels, voice);
            NotificationCenter.getGlobalInstance().postNotificationName(NotificationCenter.webRtcSpeakerAmplitudeEvent, level);
            if (VoIPService.audioLevelsCallback != null) {
                VoIPService.audioLevelsCallback.run(uids, levels, voice);
            }
        };
        ticker = cb;
        Choreographer60FpsContent.getInstance().addFrameCallback(cb, 60);
    }

    private static void stopTicker() {
        final Choreographer60FpsContent.FrameCallback t = ticker;
        ticker = null;
        if (t != null) {
            // not from inside the content clock's own dispatch loop (PromoDemoEmojiStatusStage2.Burst.finish does the same)
            AndroidUtilities.runOnUIThread(() -> Choreographer60FpsContent.getInstance().removeFrameCallback(t));
        }
    }
}
