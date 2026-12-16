"""Localized native labels and dialogue scoped to the scene that uses them."""
import json
import re
from pathlib import Path
from xml.sax.saxutils import escape

CATALOG = json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf-8'))


def entries(platform, code, scene):
    return CATALOG.get(scene, {}).get(platform, {}).get(code, {})


def english_party(profile):
    """Keep the original translation key and update every English list reference."""
    if isinstance(profile, list):
        return [english_party(item) for item in profile]
    if isinstance(profile, dict):
        return {k: english_party(v) for k, v in profile.items()}
    return 'New Year 2027' if profile == 'NY24 Party' else profile


def dialogue(platform, code, scene, translations):
    changes = entries(platform, code, scene)
    result = dict(translations)
    result.update(changes.get('chat', {}))
    for old, new in changes.get('places', {}).items():
        for key, text in result.items():
            if isinstance(text, str) and old in text:
                result[key] = text.replace(old, new)
    return result


def android_labels(folder, code, scene):
    changes = entries('android', code, scene)
    labels = changes.get('labels', {})
    if labels:
        source = folder / 'lang.xml'
        text = source.read_text(encoding='utf-8')
        for key, value in labels.items():
            pattern = r'(<string name="' + re.escape(key) + r'">)[^<]*(</string>)'
            text, count = re.subn(pattern, lambda match: match[1] + escape(value) + match[2], text)
            if count != 1:
                raise ValueError((code, scene, key, count))
        # Files in an Android take may be hard links to the shared language pack.
        private_copy(source, text)
    if changes.get('places'):
        source = folder / 'article.md'
        text = source.read_text(encoding='utf-8')
        for old, new in changes['places'].items():
            if old not in text and new not in text:
                raise ValueError((code, scene, old))
            text = text.replace(old, new)
        private_copy(source, text)
    return bool(labels)


def private_copy(path, text):
    tmp = path.with_suffix('.localizing')
    tmp.write_text(text, encoding='utf-8')
    tmp.replace(path)
