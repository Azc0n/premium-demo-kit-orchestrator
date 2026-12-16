"""Use this copy only when resolving tap targets. Keep native packs unaltered."""
import re

_TIME = re.compile(r'%(?:\d+\$)?[@ds]')


def for_targets(pack):
    """Adapt the public pack to generate_l10n's legacy plural/substring matcher."""
    labels = pack.copy()
    # Called after looking up _2 (dual) and before _any. Telegram's 'few'
    # values use the suffix _3_10, including the Slavic quantity 2.
    if 'SetTimeoutFor.Days_3_10' in pack:
        labels['SetTimeoutFor.Days_few'] = pack['SetTimeoutFor.Days_3_10']
    # In Korean and Uzbek the placeholder *precedes* the text. Matching the
    # non-empty part allows a real clock time without a hardcoded format.
    for key in ('PmReadTodayAt', 'Chat.PrivateMessageSeenTimestamp.TodayAt'):
        if key in pack:
            parts = _TIME.split(pack[key])
            labels[key] = next((v.strip() for v in parts if v.strip()), pack[key])
    return labels


# TranslateController.getLanguages() uses system locale display names and
# capitalFirst, while the public pack supplies an inflected form for the
# translation bar. These menu names were measured on the pixel-paywall AVD.
ANDROID_MENU = {
    'en': ('Arabic', 'Japanese'),
    'fa': ('عربی', 'ژاپنی'),
    'de': ('Arabisch', 'Japanisch'),
    'nl': ('Arabisch', 'Japans'),
    'es': ('Árabe', 'Japonés'),
    'ar': ('العربية', 'اليابانية'),
    'it': ('Arabo', 'Giapponese'),
    'pt-br': ('Árabe', 'Japonês'),
    'ko': ('아랍어', '일본어'),
    'ms': ('Arab', 'Jepun'),
    'ru': ('Арабский', 'Японский'),
    'fr': ('Arabe', 'Japonais'),
    'id': ('Arab', 'Jepang'),
    'uk': ('Арабська', 'Японська'),
    'uz': ('Arab', 'Yapon'),
    'pl': ('Arabski', 'Japoński'),
    'tr': ('Arapça', 'Japonca'),
    'be': ('Арабская', 'Японская'),
    'he': ('ערבית', 'יפנית'),
    'kk': ('Араб тілі', 'Жапон тілі'),
}


def menu_language(code):
    """Match the third language of the translation demo in the Android menu."""
    return ANDROID_MENU[code][int(code == 'ar')]


# Slash commands belong to the restaurant. Keep the editor, typed prefix,
# menu and tap target identical in every language. Only the replies change.
def localize_quick_replies(profile, script, code):
    commands = 'menu hours special reservation favorites allergies payment takeout feedback'.split()
    replies = profile['quickReplies']
    if len(replies) != len(commands):
        raise ValueError(('Unexpected number of shortcuts', code, len(replies)))
    aliases = {entry['shortcut']: name for entry, name in zip(replies, commands)}
    for entry, name in zip(replies, commands):
        entry['shortcut'] = name
    for beat in script['beats']:
        if beat.get('action') == 'type' and beat.get('params', {}).get('filterOnce'):
            beat['text'] = 'reservation'
        target = beat.get('target')
        if isinstance(target, str) and target.startswith(('mentions.row:/', 'quickReplies.row:/')):
            prefix, name = target.split(':/', 1)
            beat['target'] = prefix + ':/' + aliases.get(name, name)


def reaction_pack(packs, script):
    """Use the same native Robo Emoji tile in the picker and on the message."""
    old, new = 'FredThePug', 'RoboEmoji'
    names = [item['shortName'] for item in packs]
    pack = packs[names.index(new)]
    packs[names.index(old)] = pack
    # The demo exposes two rows from this pack on both platforms. Keep the
    # installed pack ID and the file order, and remove the sticker packs.
    del packs[names.index(new)]
    packs[:] = [p for p in packs if p['shortName'] != 'CutieMadeline']
    title = pack['title']
    if 'emoji' in pack:
        assert len(pack['emoji']) >= 16 and pack['emoji'][15]['emoji'] == '🤖'
        del pack['emoji'][16:]
        pack['emoji'][15]['name'] = 'selected-robot'
    for beat in script['beats']:
        params = beat.get('params', {})
        if beat.get('name') == 'pinPackEmoji':
            params['packs'] = [new if name == old else name for name in params['packs']]
        if params.get('section') == 'Fred the Pug':
            params['section'] = title
        if beat.get('target') == 'reactions.tile:Fred the Pug/16':
            beat['target'] = 'reactions.tile:' + title + '/16'
        if beat.get('target') == 'reactions.tile:fredthepug:16':
            beat['target'] = 'reactions.tile:' + new.lower() + ':16'
        for reaction in params.get('reactions', []):
            if isinstance(reaction, dict) and reaction.get('customEmoji') == 'selected-pug':
                reaction['customEmoji'] = 'selected-robot'


def complete_translations(profile, script, code, tr):
    """Cover injected chat replies and keep source and destination distinct.

    The opening channel normally uses Ukrainian source posts. For a Ukrainian
    UI, show their English source before translating into Ukrainian. Keep IDs
    and channel names untouched so corresponding taps still resolve.
    """
    def add_target(message, switch):
        values = message.get('translations')
        if not isinstance(values, dict) or 'en' not in values:
            return
        english = values['en']
        values[code] = tr[english]
        # Both clients use the same speaker but ask for different source
        # strings in this group. Match Natasha's voice in both variants.
        voice = {
            'ru': ('Всегда хотел побывать в Китае', 'Всегда хотела побывать в Китае'),
            'uk': ('Завжди хотів побувати в Китаї', 'Завжди хотіла побувати в Китаї'),
            'pl': ('Zawsze chciałem', 'Zawsze chciałam'),
        }
        if code in voice and values[code].startswith(voice[code][0]):
            values[code] = values[code].replace(*voice[code], 1)
        # The live clients normalize regional tags before requesting the
        # translated text. Retain the full locale for the recording script.
        if '-' in code:
            values[code.split('-', 1)[0]] = values[code]
        if switch and code == 'ar':
            # Android's two short versions have different English keys than
            # the original long iOS versions. Provide matching Japanese text.
            if english.startswith('I’d love to visit China'):
                values['ja'] = '中国に行きたいけれど、大都市は苦手です。のんびり過ごせる場所はありますか？'
            elif english.startswith('Yangshuo! Backpackers'):
                values['ja'] = '陽朔がおすすめです！自然を愛する旅人なら、丘や岩山の間を流れる漓江の船旅を楽しめます。[🐶](tg://emoji?name=shiba-wow)'
            elif english.startswith("I'd recommend Beijing"):
                values['ja'] = '北京がおすすめです。高層ビルが立ち並ぶ大都市ですが、胡同や公園でくつろぐこともできます。'
            elif english in tr.get('__translations_ja__', {}):
                values['ja'] = tr['__translations_ja__'][english]

    for chat in (*profile.get('channels', []), *profile.get('groups', [])):
        change_source = code == 'uk' and chat.get('translateFrom') == 'uk'
        if change_source:
            chat['translateFrom'] = 'en'
        for item in chat.get('messages', []):
            add_target(item, chat.get('translateFrom') == 'zh')
            if change_source and 'en' in item.get('translations', {}):
                item['text'] = item['translations']['en']
    for beat in script['beats']:
        add_target(beat.get('params', {}), True)


def animated_checkmark():
    """The supplied doneAnimatedSticker.tgs already lives in the checked-in pack."""
    import hashlib
    from pathlib import Path
    path = (Path(__file__).resolve().parents[2] / 'assets' / 'emoji' /
            'REACTIONS + INTERACTIVE 4' / 'INTERACTIVE' /
            '✅ Check Mark Button (@hustlenbustle)' / '1) Эмодзи ✅' / '✅.tgs')
    if hashlib.sha256(path.read_bytes()).hexdigest() != '4234e829565d50114f2a228cf69afe8d1d5f5497768933393e4794b645136b0b':
        raise ValueError('Unexpected animated checkmark')
    return path


def menu_checkmark(directory):
    """Fit the supplied three-second checkmark into the iOS selection hold.

    Its white fill comes back at frame 115, well after this menu closes.
    Shorten the dimmed pause and the reveal without modifying geometry,
    endpoints, frame rate or colours. The native client decodes the TGS.
    """
    import gzip
    import hashlib
    import json
    import os
    movie = json.loads(gzip.decompress(animated_checkmark().read_bytes()))
    assert movie['fr'] == 60 and movie['op'] == 180

    def remap(t):
        if t <= 10:
            return t
        if t <= 85:
            return 10 + (t - 10) * 19 / 75
        if t <= 115:
            return 29 + (t - 85) * 19 / 30
        return 48 + (t - 115)

    def adjust(obj):
        if isinstance(obj, list):
            for item in obj:
                adjust(item)
        if isinstance(obj, dict):
            if obj.get('a') == 1 and isinstance(obj.get('k'), list):
                for key in obj['k']:
                    if isinstance(key, dict) and 't' in key:
                        key['t'] = round(remap(key['t']), 4)
            for child in obj.values():
                adjust(child)

    adjust(movie)
    raw = json.dumps(movie, ensure_ascii=False, separators=(',', ':')).encode()
    target = directory / ('done-' + hashlib.sha256(raw).hexdigest() + '.tgs')
    if not target.exists() or gzip.decompress(target.read_bytes()) != raw:
        directory.mkdir(exist_ok=True, parents=True)
        temp = target.with_suffix('.tmp-' + str(os.getpid()))
        temp.write_bytes(gzip.compress(raw, mtime=0))
        temp.replace(target)
    return target
