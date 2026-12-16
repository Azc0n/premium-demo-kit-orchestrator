"""Produce offline captions for the graphics drawn after simulator capture.

Run packs.py, bundles.py and extra.py first. post/<code>.json defaults to iOS
labels. post/{ios,android}/<code>.json uses that client's strings. Build from
real keys, with explicit plural choices for the four fixed status options.
"""
import json
import re

from packs import OUT, CODES, unpack, write
from targets import ANDROID_MENU

# A generic caption for use outside the app. The live menu only lists intervals.
DURATION = {
    'en': 'Select duration', 'fa': 'انتخاب مدت‌زمان', 'de': 'Dauer auswählen',
    'nl': 'Duur kiezen', 'es': 'Elegir duración', 'ar': 'تحديد المدة',
    'it': 'Scegli la durata', 'pt-br': 'Escolher duração', 'ko': '기간 선택',
    'ms': 'Pilih tempoh', 'ru': 'Выберите срок', 'fr': 'Choisir la durée',
    'id': 'Pilih durasi', 'uk': 'Виберіть термін', 'uz': 'Muddatni tanlang',
    'pl': 'Wybierz czas', 'tr': 'Süre seç', 'be': 'Выберыце тэрмін',
    'he': 'בחירת משך הזמן', 'kk': 'Мерзімді таңдаңыз',
}

# MKDistanceFormatter(locale: iosLocale, units: .metric) measured on the
# business_location demo's 3300 metre route. Preserve narrow no-break spaces.
KM = {
    'en': '3.3 km', 'fa': '۳٫۳ کیلومتر', 'de': '3,3 km', 'nl': '3,3 km',
    'es': '3,3 km', 'ar': '٣٫٣ كم', 'it': '3,3 km', 'pt-br': '3,3 km',
    'ko': '3.3km', 'ms': '3.3 km', 'ru': '3,3 км', 'fr': '3,3 km',
    'id': '3,3 km', 'uk': '3,3 км', 'uz': '3,3 km', 'pl': '3,3 km',
    'tr': '3,3 km', 'be': '3,3 км', 'he': '3.3 ק״מ', 'kk': '3,3 км',
}
KEYS = {
    'You disabled sharing in this chat': ('Notification.CopyProtection.EnabledYou', 'DisableSharingActionYou'),
    'Title': ('CreateTodo.TitlePlaceholder', 'TodoTitlePlaceholder'),
    'Task': ('CreateTodo.TaskPlaceholder', 'TodoTaskPlaceholder'),
    'Add a Task': ('CreateTodo.AddTitle', 'TodoNewTask'),
    'New Checklist': ('CreateTodo.Title', 'TodoTitle'),
    'Hide Read Time': ('Settings.Privacy.ReadTime', 'HideReadTime'),
    'Other': ('EmojiStatusSetup.TimerOther', 'SetEmojiStatusUntilOther'),
    'Set Status': ('PeerInfo.SetEmojiStatus', 'SetEmojiStatusUntilButton'),
    'Set Until': ('EmojiStatusSetup.SetUntil', 'SetEmojiStatusUntilTitle'),
    'Archive': ('ChatList.ArchiveAction', 'Archive'),
    'Archived Chats': ('ChatList.ArchivedChatsTitle', 'ArchivedChats'),
    'All Chats': ('ChatList.Tabs.AllChats', 'FilterAllChats'),
    'All': ('ChatList.Tabs.All', 'FilterAllChatsShort'),
    'Mute': ('Conversation.Mute', 'ChannelMuteNoCaps'),
    'Search Chats': ('ChatListFilter.AddChatsSearchPlaceholder', 'SearchChats'),
    'Search messages or tags': ('Chat.SearchTagsPlaceholder', 'SavedTagSearchHint'),
    'Add to Chats': ('Channel.AddToChats', 'ChannelAddToChats'),
    'Remove from Chats': ('Channel.RemoveFromChats', 'ChannelRemoveFromChats'),
    'Added to Chats': ('Channel.AddedToChats', 'ChannelAddedToChats'),
    'View Channel': ('GroupRemoved.ViewChannelInfo', 'ViewChannel'),
    'New Message': ('Compose.NewMessage', 'NewMessageTitle'),
    'online': ('Presence.online', 'Online'),
    'last seen recently': ('LastSeen.Lately', 'Lately'),
    'Send': ('MediaPicker.Send', 'Send'),
    'Add a caption...': ('MediaPicker.AddCaption', 'AddCaption'),
    'Done': ('Common.Done', 'Done'),
    'Create': ('Common.Create', 'Create'),
    'Select': ('Common.Select', 'Select'),
    'Cancel': ('Common.Cancel', 'Cancel'),
    'Choose from Gallery': ('Media.ChooseFromGallery', 'ChooseFromGallery2'),
    'Apply': ('TextProcessing.ActionApply', 'AIEditorApply'),
    'Upgrade': ('Gift.View.Upgrade', 'Gift2UpgradeButtonGift'),
}
TIMES = [
    ('Set for 1 hour', '1Hour', 'Hours', 1),
    ('Set for 2 hours', '2Hours', 'Hours', 2),
    ('Set for 8 hours', '8Hours', 'Hours', 8),
    ('Set for 2 days', '2Days', 'Days', 2),
]
PLACE = re.compile(r'%(?:\d+\$)?[@ds]')


def load(path):
    return json.loads(path.read_text())


def interval(pack, code, noun, n):
    if n == 1:
        suffix = '1'
    elif n == 2 and code in ('ar', 'he'):
        suffix = '2'
    elif code in ('be', 'pl', 'ru', 'uk'):
        suffix = '3_10' if n == 2 else 'many'
    elif code == 'ar':
        suffix = '3_10'
    else:
        suffix = 'any'
    prefix = 'SetTimeoutFor.' + noun + '_'
    pattern = pack.get(prefix + suffix) or pack[prefix + 'any']
    return PLACE.sub('٨' if code == 'ar' and n == 8 else str(n), pattern).strip()


def number(token, code):
    if code == 'ar':
        return token.translate(str.maketrans('0123456789.', '٠١٢٣٤٥٦٧٨٩٫'))
    if code == 'fa':
        return token.translate(str.maketrans('0123456789.', '۰۱۲۳۴۵۶۷۸۹٫'))
    return token.replace('.', ',') if ',' in KM[code] else token


def labels(lang, platform, packs, targets):
    code = lang['code']
    lookup = load(OUT/'lookup'/platform/(code+'.json'))
    result = {label: lookup[label] for label in targets}
    ios, android = packs
    idx = int(platform == 'android')
    for label, keys in KEYS.items():
        result[label] = packs[idx].get(keys[idx]) or packs[1-idx][keys[1-idx]]
    for label, suffix, noun, n in TIMES:
        result[label] = android['SetEmojiStatusUntil'+suffix] if idx else interval(ios, code, noun, n)
    assert len(set(result[k] for k, *_ in TIMES)) == 4, code
    result['Other…'] = result['Other']
    result['Select duration'] = DURATION[code]
    # At the Android camera-icon width, the full Dutch compound overflows
    # the native text raster by the final letter.
    result['Screenshot Blocked'] = ('Screenshot geblokkeerd' if idx and code == 'nl'
                                    else lang['screenshotBlocked'])
    result['3.3 kilometres'] = result['3.3 km'] = KM[code]
    result['3.3 kilometres away'] = PLACE.sub(KM[code], ios['Map.DistanceAway'])
    read = android['PmReadTodayAt'] if idx else ios['Chat.PrivateMessageSeenTimestamp.TodayAt']
    result['read today at 9:30'] = PLACE.sub(number('9:30', code), read)
    if idx:
        result['Arabic'], result['Japanese'] = ANDROID_MENU[code]
    # AndroidUtilities.formatFileSize uses literal suffixes. On iOS both the
    # abbreviated units and their order come from FileSize.MB and FileSize.GB.
    for unit, sizes in [('MB', ('7.6', '347.1')), ('GB', ('3.2', '3.20', '3.9', '3.90', '4', '4.0', '4.00'))]:
        fmt = '%s '+unit if idx else ios['FileSize.'+unit]
        result[unit] = PLACE.sub('', fmt).strip()
        for size in sizes:
            result[size+' '+unit] = PLACE.sub(number(size, code), fmt).strip()
    for label, value in result.items():
        if not value.strip() or PLACE.search(value):
            raise ValueError((code, platform, label, value))
    return result


def main():
    targets = load(OUT/'ui_targets_map.json')['targets']
    langs = {lang['code']:lang for lang in load(OUT/'languages.json')['languages']}
    for code in CODES:
        data = [unpack((OUT/platform/(code+ext)).read_bytes(), platform)
                for platform, ext in [('ios','.strings'), ('android','.xml')]]
        for platform in ('ios', 'android'):
            translated = labels(langs[code], platform, data, targets)
            write(OUT/'post'/platform/(code+'.json'), translated)
            if platform == 'ios':
                write(OUT/'post'/(code+'.json'), translated)
    print(f'{len(CODES)} locales × 2 clients, {len(translated)} captions each')


if __name__ == '__main__':
    main()
