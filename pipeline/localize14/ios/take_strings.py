"""Keep text and button corrections local to their own simulator takes."""
import json
import re


# The placeholders are filled by the client. In particular a star icon is
# already included in the second argument of EmptyStatePaidMessaging.
LABELS = {
    ('fr', 'wallpapers'): {
        'Conversation.Theme.SetPhotoWallpaper': 'Choisir dans la galerie',
    },
    # In the AI source line the language name labels the current text.
    # Keep the target-language inflections elsewhere in the application.
    ('uz', 'ai_compose'): {'Translation.Language.uz': 'oʻzbekcha'},
    ('uk', 'ai_compose'): {'Translation.Language.uk': 'українська'},
    ('be', 'ai_compose'): {'Translation.Language.be': 'беларуская'},
    # The client reserves six clear spaces for the leading check at the
    # physical left of this service label. Anchor those spaces on the left,
    # then isolate the actual right-to-left sentence as a single text run.
    ('ar', 'todo'): {
        'Notification.TodoCompleted': '\u200e\u2067%1$@: تم إنجاز «%2$@»\u2069',
    },
    ('fa', 'todo'): {
        'Notification.TodoCompleted': '\u200e\u2067%1$@ «%2$@» را انجام داد\u2069',
    },
    ('he', 'todo'): {
        'Notification.TodoCompleted': '\u200e\u2067%1$@: המשימה ״%2$@״ הושלמה\u2069',
    },
    # VideoChatScreen appends this text immediately after the count.
    # Keep the separator or counter inside the language-specific label.
    ('ar', 'emoji_status'): {'VoiceChat.SubtitleParticipants_3_10': ' مشاركين'},
    ('fa', 'emoji_status'): {'VoiceChat.SubtitleParticipants_any': ' شرکت‌کننده'},
    ('id', 'emoji_status'): {'VoiceChat.SubtitleParticipants_any': ' peserta'},
    ('ms', 'emoji_status'): {'VoiceChat.SubtitleParticipants_any': ' peserta'},
    ('tr', 'emoji_status'): {'VoiceChat.SubtitleParticipants_any': ' katılımcı'},
    ('ko', 'emoji_status'): {'VoiceChat.SubtitleParticipants_any': '명 참여 중'},
    # The media counter is enlarged in this demo. The full Persian unit
    # twice in one line pushes the leading digit outside the video.
    ('fa', 'more_upload'): {'FileSize.GB': '%@ GB'},
    # Keep localized rail labels within their native tab frames.
    ('be', 'more_upload'): {'Attachment.Location': 'Месца'},
    ('ms', 'more_upload'): {'Attachment.Todo': 'Senarai'},
    ('tr', 'more_upload'): {'Attachment.Todo': 'Liste'},
    ('id', 'more_upload'): {'Attachment.Todo': 'Daftar'},
    # Keep the description clear of the native Stop control during the
    # album arrival, without moving the control or changing its label.
    ('fa', 'business_bots'): {
        'Chat.BusinessBotPanel.StatusManages': 'ربات گفتگو را مدیریت می‌کند',
    },
    ('kk', 'business_bots'): {
        'Chat.BusinessBotPanel.StatusManages': 'чатты бот басқарады',
    },
    ('uz', 'business_bots'): {
        'Chat.BusinessBotPanel.StatusManages': 'bot chatni boshqaradi',
    },
    ('uk', 'business_links'): {
        'GroupInfo.InviteLink.CopyLink': 'Копіювати',
        'GroupInfo.InviteLink.ShareLink': 'Поділитися',
    },
    ('de', 'message_privacy_legacy/B'): {
        'Chat.EmptyStateMessagingRestrictedToPremium.Text':
            'Abonniere **Premium**,\num **%@** anzuschreiben.',
    },
    ('ru', 'message_privacy_legacy/B'): {
        'Chat.EmptyStateMessagingRestrictedToPremium.Text':
            'Написать в чат «**%@**»\nможно только с **Premium**.',
    },
    ('ru', 'message_privacy/C'): {
        'Chat.EmptyStatePaidMessaging.Text':
            '**%1$@** просит **%2$@**\nза каждое сообщение.',
        'Chat.PaidMessage.Confirm.Single.Text':
            '**%1$@** просит **%2$@** за каждое сообщение. Вы точно хотите заплатить **%3$@** за отправку %4$@?',
    },
    ('uz', 'message_privacy/C'): {
        'Chat.EmptyStatePaidMessaging.Text':
            '**%1$@** har bir xabar uchun\n**%2$@** toʻlov oladi.',
    },
}


def for_take(code, key, source, folder):
    """Use a private .strings file only when this shot has a correction."""
    from scene_strings import entries
    scene = key.split('/')[0]
    labels = entries('ios', code, scene).get('labels', {})
    changes = {**labels, **LABELS.get((code, key), {})}
    if not changes:
        return source
    text = source.read_text(encoding='utf-8')
    for name, value in changes.items():
        line = f'"{name}" = {json.dumps(value, ensure_ascii=False)};'
        text, count = re.subn(r'^"' + re.escape(name) + r'" = ".*";$', lambda _: line, text, flags=re.M)
        if count == 0 and (name in labels or name == 'Translation.Language.uz'):
            text += '\n' + line + '\n'
        elif count != 1:
            raise ValueError((code, key, name, 'Expected a single UI string', count))
    path = folder / 'ui' / source.name
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding='utf-8')
    return path
