package org.telegram.messenger.promodemo;

import android.animation.ValueAnimator;
import android.view.View;
import android.view.animation.Interpolator;

import org.json.JSONObject;
import org.telegram.messenger.MessageObject;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.MessagesStorage;
import org.telegram.messenger.UserConfig;
import org.telegram.messenger.Utilities;
import org.telegram.tgnet.ConnectionsManager;
import org.telegram.tgnet.TLRPC;
import org.telegram.tgnet.tl.TL_update;
import org.telegram.ui.Cells.ChatMessageCell;
import org.telegram.ui.ChatActivity;
import org.telegram.ui.Components.ChatAttachAlert;
import org.telegram.ui.Components.CubicBezierInterpolator;
import org.telegram.ui.Components.RecyclerListView;

import java.util.ArrayList;
import java.util.Collections;

/**
 * The todo clip (pipeline/clips/todo): Checklists in a group, offline.
 *
 * <ul>
 * <li>{@link #scrollAttachBar}: the attach sheet's button row scrolled left until a button (Checklist) is in view.</li>
 * <li>{@link #remoteCompletion} (command remoteTodoCompletion {itemId, by}): another member marks a task of the chat's
 * newest checklist done — the cell runs the local tap's own animation with that member as the completer
 * ({@code ChatMessageCell.promoDemoRemoteTodoCheck}), the completion is stored, and the server's service message
 * ("Jennie marked “🎂 Cake” as done", a reply to the checklist) arrives as an updateNewMessage. Its id joins the
 * script's sent ones, so clearChat (the loop's dust) deletes it with the checklist.</li>
 * </ul>
 * The checklist's own send (messages.sendMedia) is held and confirmed by PromoDemoScript like a text send.
 */
public final class PromoDemoTodo {

    private PromoDemoTodo() {
    }

    /** On the UI thread: the scroll distance in px (0 = already in view). */
    static int scrollAttachBar(String until, int durationMs, String easing) {
        final ChatActivity chat = PromoDemoTargets.chat();
        final ChatAttachAlert alert = chat != null ? chat.chatAttachAlert : null;
        final RecyclerListView list = alert != null && alert.isShowing() ? alert.promoDemoButtonsList() : null;
        if (list == null) {
            throw new PromoDemoTargets.NotFound("scroll attachBar: no attach sheet open (" + PromoDemoTargets.screen() + ")");
        }
        final int remaining = Math.max(0, list.computeHorizontalScrollRange() - list.computeHorizontalScrollExtent() - list.computeHorizontalScrollOffset());
        int dx = remaining;
        if (until != null) {
            final View label = PromoDemoTargets.findByText(Collections.singletonList(list), until, false);
            View item = label;
            while (item != null && item.getParent() != list && item.getParent() instanceof View) {
                item = (View) item.getParent();
            }
            if (item != null && item.getParent() == list) { // laid out: just far enough to show it whole at the end
                dx = Math.min(remaining, Math.max(0, item.getRight() - (list.getWidth() - list.getPaddingRight())));
            }
        }
        final Interpolator interpolator = "easeInOut".equals(easing) ? CubicBezierInterpolator.EASE_BOTH : CubicBezierInterpolator.EASE_OUT_QUINT;
        if (dx > 0) {
            // the positions per clip frame, eased, but never less than 1 px apart until the end: an ease-out's
            // sub-pixel tail moved the row one pixel every other frame (still frames between moving ones in a take)
            final int frames = Math.max(1, (int) Math.round(Math.max(1, durationMs) / 1000.0 * 60));
            final int[] pos = new int[frames + 1];
            for (int k = 1; k <= frames; k++) {
                pos[k] = Math.min(dx, Math.max(pos[k - 1] + 1, Math.round(dx * interpolator.getInterpolation(k / (float) frames))));
            }
            pos[frames] = dx;
            final int[] done = {0};
            final ValueAnimator a = ValueAnimator.ofFloat(0f, 1f);
            a.setDuration(Math.max(1, durationMs)); // scaled by the device's animator scale with the take
            a.setInterpolator(t -> t);
            a.addUpdateListener(v -> {
                // steps half a clip frame after each slot (the animator starts on a slot): a late update still lands in time
                final int k = Math.min(frames, (int) Math.floor(v.getAnimatedFraction() * frames + 0.5));
                if (pos[k] != done[0]) {
                    list.scrollBy(pos[k] - done[0], 0);
                    done[0] = pos[k];
                }
            });
            a.start();
        }
        return dx;
    }

    /** Command remoteTodoCompletion {itemId (1-based task id), by (a seeded member's name)} — from the script thread. */
    static void remoteCompletion(JSONObject params) {
        final int taskId = params != null ? params.optInt("itemId", params.optInt("taskId", 0)) : 0;
        final String by = params != null ? params.optString("by", null) : null;
        final long memberId = by != null ? PromoDemoScript.dialogId(by) : 0;
        if (taskId <= 0 || memberId <= 0) {
            throw new PromoDemoTargets.NotFound("remoteTodoCompletion needs params.itemId and params.by (a seeded user), got " + params);
        }
        final PromoDemoSeeder seeder = PromoDemo.getSeeder();
        final int account = UserConfig.selectedAccount;
        final Object[] found = PromoDemoScript.ui(() -> {
            final ChatActivity chat = PromoDemoTargets.chat();
            if (chat == null) {
                throw new PromoDemoTargets.NotFound("remoteTodoCompletion: no chat open (" + PromoDemoTargets.screen() + ")");
            }
            MessageObject todo = null;
            for (MessageObject m : chat.messages) {
                if (m != null && MessageObject.getMedia(m.messageOwner) instanceof TLRPC.TL_messageMediaToDo) {
                    todo = m;
                    break; // newest first
                }
            }
            if (todo == null) {
                throw new PromoDemoTargets.NotFound("remoteTodoCompletion: no checklist in the chat");
            }
            final ChatMessageCell cell = PromoDemoTargets.cellOf(chat, todo);
            boolean animated = cell != null && cell.promoDemoRemoteTodoCheck(taskId, memberId);
            if (!animated) { // off screen: the completion only (the cell shows it when it is bound again)
                MessageObject.toggleTodo(account, memberId, (TLRPC.TL_messageMediaToDo) MessageObject.getMedia(todo.messageOwner), taskId, true,
                        ConnectionsManager.getInstance(account).getCurrentTime());
            }
            return new Object[]{todo, animated};
        });
        final MessageObject todo = (MessageObject) found[0];
        final long did = todo.getDialogId();
        MessagesStorage.getInstance(account).toggleTodo(did, todo.getId(), taskId, true, memberId);

        final TLRPC.TL_messageService m = new TLRPC.TL_messageService();
        m.id = seeder != null ? seeder.allocateMessageId() : (int) (System.currentTimeMillis() / 1000);
        m.peer_id = todo.messageOwner.peer_id;
        final TLRPC.TL_peerUser from = new TLRPC.TL_peerUser();
        from.user_id = memberId;
        m.from_id = from;
        m.date = ConnectionsManager.getInstance(account).getCurrentTime();
        final TLRPC.TL_messageActionTodoCompletions action = new TLRPC.TL_messageActionTodoCompletions();
        action.completed.add(taskId);
        m.action = action;
        final TLRPC.TL_messageReplyHeader reply = new TLRPC.TL_messageReplyHeader();
        reply.reply_to_msg_id = todo.getId();
        reply.flags |= 16;
        m.reply_to = reply;
        m.flags |= 256 | 8; // from_id, reply_to
        m.unread = true;
        final ArrayList<Integer> ids = new ArrayList<>();
        ids.add(m.id);
        PromoDemoScript.rememberSentIds(did, ids);

        final TLRPC.TL_updates updates = new TLRPC.TL_updates();
        updates.date = m.date;
        final TLRPC.User member = MessagesController.getInstance(account).getUser(memberId);
        if (member != null) {
            updates.users.add(member);
        }
        final TLRPC.Chat chatObj = MessagesController.getInstance(account).getChat(-did);
        if (chatObj != null) {
            updates.chats.add(chatObj);
        }
        final TL_update.TL_updateNewMessage u = new TL_update.TL_updateNewMessage();
        u.message = m;
        u.pts_count = 1;
        updates.updates.add(u);
        final MessagesStorage storage = MessagesStorage.getInstance(account);
        Utilities.stageQueue.postRunnable(() -> {
            u.pts = storage.getLastPtsValue() + 1;
            MessagesController.getInstance(account).processUpdates(updates, false);
        });
        PromoDemoScript.log(PromoDemoScript.obj("event", "todo completed", "task", taskId, "by", by, "checklist", todo.getId(),
                "service", m.id, "animated", found[1]));
    }
}
