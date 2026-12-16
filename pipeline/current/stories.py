"""Retake three scenes in a prepared copy, keeping their native 60 fps timelines."""
import json
import tempfile
from pathlib import Path

REPLIES = {
    'greeting_message': 'Welcome to **Sweet Bakery**! 🍰\nWhat can we bake for you?',
    'away_message': "**Sweet Bakery** is closed 🌙\nWe'll reply at 9 AM.",
}
SCENES = (*REPLIES, 'saved_tags')


def _single(items, label):
    if len(items) != 1:
        raise ValueError(f'Expected one {label}, found {len(items)}')
    return items[0]


def _story(s, ios):
    feature = s['feature']
    beats = s['beats']
    commands = lambda n: [b for b in beats if b.get('name') == n]
    if feature in REPLIES:
        reply = _single(commands('injectMessage'), 'reply')
        reset = _single(commands('splitClearChat'), 'chat reset')
        if not (reply['t'] < reset['t'] < s['duration']) or len(commands('playGreetingSticker')) < 2:
            raise ValueError(f'Missing loop setup for {feature}')
        reply['params']['text'] = REPLIES[feature]
        if 'translation' in s:
            s['translation']['rule'] = (
                'Keep the two short lines and bold bakery name. Leave the greeting input and sticker timing unchanged.')
        return

    if feature != 'saved_tags' or not s['warmup']:
        raise ValueError('Expected the Saved Messages scene with its warm-up')
    mark = _single([b for b in beats if b.get('target', '').startswith('reactions.item:')], 'new tag')
    chip = 't05✅' if ios else '✅'
    if mark['target'] != 'reactions.item:' + chip or mark['warmup'] is not False:
        raise ValueError('Expected a check mark placed only in the actual take')
    # Put the keys chip at the left edge. The check mark is now two chips further
    # right, within the visible strip throughout both the rehearsal and the take.
    move = _single([b for b in beats if b.get('target') == 'searchTags'], 'tag strip movement')
    move['params']['toItem'] = 'searchTags.item:' + ('t03🔑' if ios else '🔑')
    move['note'] = 'Bring the check mark to the middle of the strip.'
    taps = [b for b in beats if b.get('target', '').startswith('searchTags.item:')]
    reset = _single(commands('pop'), 'pop to chat list')
    if len(taps) != 2 or not (move['t'] + move['params']['duration'] < taps[0]['t']
                              < taps[1]['t'] < reset['t'] < s['duration']):
        raise ValueError('Unexpected tag search timeline')
    for tap, note in zip(taps, ('Filter by the check mark we just added.', 'Tap again to show all saved messages.')):
        tap.update(target='searchTags.item:' + chip, note=note)
        if not ios:
            # The Android search swaps in the filtered message list, which survives
            # the rehearsal's reset. Keep the preloaded toolbar, skip filtering.
            tap['warmup'] = False
    if ios:
        transitions = commands('tagFilterCrossfade')
        if len(transitions) != 2:
            raise ValueError('Expected two native tag transitions')
        for transition, tap in zip(transitions, taps):
            if not 0.2 <= tap['t'] - transition['t'] <= 0.3:
                raise ValueError('Unexpected tag transition lead')
            # Unset the previous landing text. The newest item stays bottom-aligned
            # in the filtered result, on clearing, and in the untagged warm-up.
            transition['params']['chip'] = chip
            transition['params'].pop('land', None)
        s['_stage2'] = ['Use the newly placed check mark to filter, then clear that filter.',
                        'Keep the two spring transitions and the original pop to the list.']


def apply(root):
    """Patch only the six script files, leaving all profiles and measured touches alone."""
    root = Path(root).resolve()
    pipeline = root / 'pipeline'
    takes = pipeline / 'review5-ios' / 'takes.json'
    if (root / '.git').exists() or (takes.exists() and '@STUDIO@' in takes.read_text()):
        raise ValueError('Use a prepared project copy from tools/prepare.py')
    changes = {}
    frames = {}
    for feature in SCENES:
        for ios in (True, False):
            if ios:
                path = pipeline / 'review5-ios/clips' / feature / 'ios/script.json'
            else:
                path = pipeline / 'review5-android/clips' / feature / (
                    'script.android.json' if feature == 'saved_tags' else 'script.json')
            path.resolve().relative_to(root)
            s = json.loads(path.read_text())
            if s['feature'] != feature or s['language'] != 'en':
                raise ValueError(f'Expected English {feature} script at {path}')
            _story(s, ios)
            changes[path] = json.dumps(s, ensure_ascii=False, indent=2) + '\n'
            frames[('iOS/' if ios else 'Android/') + feature] = round(60 * s['duration'])
    for path, text in changes.items():
        if path.read_text() != text:
            with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False, encoding='utf8') as f:
                f.write(text)
            temp = Path(f.name)
            temp.chmod(0o644)
            temp.replace(path)
    return frames


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    print(apply(parser.parse_args().project))
