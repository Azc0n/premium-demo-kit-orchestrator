"""Assemble Telegram's public language exports alongside the demo text catalogs.

The repository contains all source packs. Pass --fetch to recover a missing
public export when working outside a complete checkout. Language packs are keyed by the app's
strings (not English) for native use. lookup/* is an aid for the few UI labels
which are drawn outside the native app. Where multiple keys correspond to the
same English string, prefer the explicit target in ui_targets_map.json.
"""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import hashlib
import json
import re
import shutil
from urllib.request import urlopen
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / '.local/locale14/ui'
INPUT = ROOT / 'pipeline/assets/language-packs'
CODES = list(json.loads((HERE.parent / 'bootstrap/scenes.json').read_text())['languages'])
NEW = [
    dict(code='be', name='Belarusian', nativeName='Беларуская', countries=['BY'],
         tgSlug='be', iosLocale='be_BY', iosLanguage='be', androidLocale='be',
         hour12=False, rtl=False, screenshotBlocked='Здымак забаронены'),
    dict(code='he', name='Hebrew', nativeName='עברית', countries=['IL'],
         tgSlug='he', iosLocale='he_IL', iosLanguage='he', androidLocale='he',
         hour12=False, rtl=True, screenshotBlocked='צילום המסך נחסם'),
]
IOS_ENTRY = re.compile(r'^"([^"]+)"\s*=\s*"((?:[^"\\]|\\.)*)";', re.MULTILINE)
PLACEHOLDER = re.compile(r'%(?:\d+\$)?[@ds]')


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.partial')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    tmp.replace(path)


def unpack(data, platform):
    s = data.decode('utf-8-sig')
    if platform == 'ios':
        raw = IOS_ENTRY.findall(s)
    else:
        assert '<!DOCTYPE' not in s and '<!ENTITY' not in s
        nodes = ET.fromstring(s)
        assert nodes.tag == 'resources'
        raw = [(el.attrib['name'], ''.join(el.itertext())) for el in nodes.findall('string')]
    result = {}
    for key, val in raw:
        decoded = re.sub(r"""\\([nrt'"\\])""", lambda m: {'n':'\n', 'r':'\r', 't':'\t'}.get(m[1],m[1]), val)
        if decoded:
            result[key] = decoded
    if len(result) < 9000:
        raise ValueError(f'Incomplete Telegram {platform} export, {len(result)} entries')
    return result


# iOS lacks all three channel toolbar labels in these five exports.
# Arabic and Indonesian are the corresponding Telegram Android labels.
# Both clients fall back to English in Persian, Polish and Turkish.
CHANNEL_KEYS = ('AddedToChats', 'AddToChats', 'RemoveFromChats')
CHANNEL_EN = ('Added to Chats', 'Add to Chats', 'Remove from Chats')
CHANNEL_TRANSLATIONS = {
    'ar': ('تمت إضافته إلى المحادثات', 'إضافة إلى المحادثات', 'إزالة من المحادثات'),
    'id': ('Ditambahkan ke Obrolan', 'Tambah ke Obrolan', 'Hapus dari Obrolan'),
    'fa': ('به گفتگوها اضافه شد', 'افزودن به گفتگوها', 'حذف از گفتگوها'),
    'pl': ('Dodano do czatów', 'Dodaj do czatów', 'Usuń z czatów'),
    'tr': ('Sohbetlere eklendi', 'Sohbetlere ekle', 'Sohbetlerden kaldır'),
}


def channel_labels(blob, platform, code):
    edits = []
    if code not in CHANNEL_TRANSLATIONS:
        return blob, edits
    text = blob.decode('utf-8')
    for key, en, translated in zip(CHANNEL_KEYS, CHANNEL_EN, CHANNEL_TRANSLATIONS[code]):
        actual = ('Channel.' if platform == 'ios' else 'Channel') + key
        if platform == 'ios':
            if f'"{actual}"' in text:
                continue
            text += f'\n"{actual}" = "{translated}";\n'
        else:
            marker = f'<string name="{actual}">{en}</string>'
            if marker not in text:
                continue
            text = text.replace(marker, f'<string name="{actual}">{translated}</string>')
        edits.append(actual)
    return text.encode('utf-8'), edits


# In these four official locale exports the unchecked AI style option
# still reads "Emojify". Keep it concise beside the result caption.
EMOJI_LABELS = {
    'de': 'Mit Emojis', 'es': 'Con emojis', 'id': 'Pakai emoji', 'he': 'עם אימוג׳י',
}


# These five Android exports contain the English market header verbatim.
MARKET_TITLES = {
    'ar': 'سوق الهدايا', 'be': 'Рынак падарункаў', 'fa': 'بازار هدایا',
    'pl': 'Rynek prezentów', 'tr': 'Hediye Pazarı',
}


# Contacts are stored in the nominative case. Put their names in a
# compound subject so the button and service caption need no declension.
WALLPAPER_LABELS = {
    'ru': ('Теперь вы и %s видите одинаковые обои', 'Применить для двоих'),
    'uk': ('Тепер ви й %s бачите однакові шпалери', 'Застосувати для обох'),
    'be': ('Цяпер вы і %s бачыце аднолькавы фон', 'Прымяніць для абодвух'),
}


def materialize(code, slug, platform, fetch):
    relative = Path(platform) / (code + ('.strings' if platform == 'ios' else '.xml'))
    target = OUT / relative
    source = INPUT / relative
    url = f'https://translations.telegram.org/{slug}/{platform}/export'
    if not source.exists():
        source = HERE / 'exports' / f'{code}.{platform}'
    if not source.exists():
        source = OUT / 'raw' / f'{code}.{platform}'
        if not source.exists() or source.stat().st_size == 0:
            if not fetch:
                raise FileNotFoundError(f'{source} missing. Use --fetch to retrieve the public export')
            source.parent.mkdir(parents=True, exist_ok=True)
            with urlopen(url, timeout=75) as res:
                blob = res.read()
            unpack(blob, platform)
            source.write_bytes(blob)
    data, edits = channel_labels(source.read_bytes(), platform, code)
    if platform == 'ios':
        data = data.replace(b'\\u{2060}', b'')
    # The Uzbek export hardcodes one hour even when selecting 2 or 8.
    # Reuse the noun and placeholder from its singular entry.
    if platform == 'ios' and code == 'uz' and b'1 soatga belgilash' in data:
        edits.append('SetTimeoutFor.Hours_any')
        data = data.replace(b'"SetTimeoutFor.Hours_any" = "1 soatga belgilash";',
                            b'"SetTimeoutFor.Hours_any" = "%@ soatga belgilash";')
    if code in EMOJI_LABELS:
        key = 'TextProcessing.Emojify' if platform == 'ios' else 'AIEditorEmojify'
        phrase = EMOJI_LABELS[code]
        if platform == 'ios':
            pattern = rb'"TextProcessing\.Emojify" = "[Ee]mojify";'
            value = f'"{key}" = "{phrase}";'
        else:
            pattern = rb'<string name="AIEditorEmojify">[Ee]mojify</string>'
            value = f'<string name="{key}">{phrase}</string>'
        data, n = re.subn(pattern, value.encode(), data)
        if n:
            edits.append(key)
    if platform == 'android' and code in MARKET_TITLES:
        marker = b'<string name="WalletOnchainGiftTitle">Gift Market</string>'
        if marker in data:
            data = data.replace(marker, marker.replace(b'Gift Market', MARKET_TITLES[code].encode()))
            edits.append('WalletOnchainGiftTitle')
    if platform == 'ios' and code in WALLPAPER_LABELS:
        for key, label in zip(('Notification.YouChangedWallpaperBoth', 'Wallpaper.ApplyForBoth'),
                              WALLPAPER_LABELS[code]):
            pattern = rb'"' + re.escape(key.encode()) + rb'" = "[^"]*";'
            value = f'"{key}" = "{label.replace("%s", "%@")}";'.encode()
            data, n = re.subn(pattern, value, data)
            if n:
                edits.append(key)
    if platform == 'android' and code in WALLPAPER_LABELS:
        for key, label in zip(('ActionSetWallpaperForThisChatSelfBoth', 'ApplyWallpaperForMeAndPeer'),
                              WALLPAPER_LABELS[code]):
            pattern = rb'<string name="' + key.encode() + rb'">[^<]*</string>'
            value = f'<string name="{key}">{label}</string>'.encode()
            data, n = re.subn(pattern, value, data)
            if n:
                edits.append(key)
    pack = unpack(data, platform)
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists() or target.read_bytes() != data:
        tmp = target.with_suffix('.partial')
        tmp.write_bytes(data)
        tmp.replace(target)
    return pack, dict(url=url, sha256=hashlib.sha256(data).hexdigest(), entries=len(pack),
                      localOverrides=edits)


def lookup(en, pack, platform, targets):
    choices = defaultdict(Counter)
    for key, text in en.items():
        if key in pack:
            choices[text][pack[key]] += 1
    result = {text:options.most_common(1)[0][0] for text, options in choices.items()}
    missing = {}
    for label, meta in targets.items():
        spec = meta.get(platform)
        if not spec:
            continue
        keys = [spec['key']] if 'key' in spec else spec['keys']
        val = next((pack[k] for k in keys if k in pack), None)
        if not val:
            missing[label] = keys
            continue
        if spec.get('fmt'):
            val = PLACEHOLDER.sub(spec['fmt'], val)
        if spec.get('stripPlaceholder'):
            val = next((part.strip() for part in PLACEHOLDER.split(val) if part.strip()), '')
        if val:
            result[label] = val
    return result, missing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fetch', action='store_true')
    build(fetch=parser.parse_args().fetch)


def build(fetch=False):
    meta = json.loads((INPUT/'languages.json').read_text())
    languages = {l['code']:l for l in meta['languages'] + NEW}
    write(OUT/'languages.json', dict(base='en', languages=[languages[c] for c in CODES]))
    shutil.copyfile(INPUT/'catalog.en.json', OUT/'catalog.en.json')
    data = json.loads((INPUT/'ui_targets_map.json').read_text())
    targets = data['targets']
    # The iOS export calls CLDR 'few' _3_10. Dual still wins for ar and he.
    keys = targets['Set for 2 days']['ios']['keys']
    if 'SetTimeoutFor.Days_3_10' not in keys:
        keys.insert(keys.index('SetTimeoutFor.Days_any'), 'SetTimeoutFor.Days_3_10')
    write(OUT/'ui_targets_map.json', data)
    english = {}
    report = {}
    for code in CODES:
        rel = Path('translations') / (code+'.json')
        for source in (INPUT/rel, HERE/rel):
            if source.exists():
                (OUT/rel).parent.mkdir(parents=True, exist_ok=True)
                if not (OUT/rel).exists() or source.read_bytes() != (OUT/rel).read_bytes():
                    shutil.copyfile(source, OUT/rel)
                break
        for platform in ('ios', 'android'):
            pack, record = materialize(code, languages[code]['tgSlug'], platform, fetch)
            if code == 'en':
                english[platform] = pack
            index, missing = lookup(english[platform], pack, platform, targets)
            record['missingTargetKeys'] = missing
            write(OUT/'lookup'/platform/(code+'.json'), index)
            report[f'{platform}/{code}'] = record
            print(code, platform, len(pack), len(index), len(missing))
    write(OUT/'report.json', report)

if __name__ == '__main__':
    main()
