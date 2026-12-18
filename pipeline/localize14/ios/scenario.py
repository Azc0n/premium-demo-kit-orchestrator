"""Compile a localized catalog take into continuous client cues and capture checks."""
import math
from pathlib import Path

from native import P, read
from motion import apply_motion

FPS = 60
FINGERS = {'tap', 'press', 'hold', 'longPress', 'drag', 'swipe'}


def catalog_cues(beats):
    """Preserve existing timings. Pair each confirmation with its preceding gesture."""
    cues = []
    for index, beat in enumerate(beats):
        cue = {'id': f'step_{index}', 'at': beat['t']}
        if beat.get('name') == 'confirmSentMessages':
            if not index or beats[index - 1]['action'] not in FINGERS:
                raise ValueError(f'Provide an explicit send link for step {index}')
            cues[-1]['sends'] = True
            cue = {'id': cue['id'], 'when': cues[-1]['id'], 'earliest': beat['t']}
        cues.append(cue)
    return cues


def validate_attachments(script, profile, actions, checks):
    for spec in checks.get('attachments', []):
        selected = actions[spec['selection']]
        title = actions[spec['size']]['params']['title']
        draft = actions[spec['draft']].get('text')
        if (actions[spec['attach']]['target'] != 'composer.attach'
                or not actions[spec['picker']]['target'].startswith('sheet.button:')
                or selected['target'] != 'sheet.button:' + title or not selected['cue'].get('sends')
                or not script.get('draftAsCaption') or not draft or draft != actions[spec['restore']]['text']):
            raise ValueError('Unexpected attachment, caption or file targets')
        # Prior outgoing history is valid. Only reject a future file which is
        # already in this chat. The picker may contain the same file in Recents.
        peer = script['start']['peer']
        chats = [chat for group in ('groups', 'contacts', 'channels') for chat in profile.get(group, [])
                 if isinstance(chat, dict) and (chat.get('title') or
                     (chat.get('firstName', '') + ' ' + chat.get('lastName', '')).strip()) == peer]
        if len(chats) != 1:
            raise ValueError(f'Cannot identify the initial chat {peer}')
        for message in chats[0].get('messages', []):
            if (message.get('from') in (None, 'me', 'self') or message.get('outgoing')) and title in str(message):
                raise ValueError(f'Future attachment already in initial history: {title}')


def pass_beats(beats, warmup):
    if warmup:
        return [b for b in beats if b.get('warmup', True)]
    return [b for b in beats if not b.get('warmupOnly')]


def validate_dependencies(beats, deadline):
    known, sends, confirms = {}, set(), set()
    for beat in beats:
        cue = beat['cue']
        name = cue['id']
        origins = [key for key in ('at', 'after', 'overlap', 'when') if key in cue]
        if not isinstance(name, str) or not name or name in known or len(origins) != 1:
            raise ValueError(f'Invalid timeline entry {name}')
        origin = origins[0]
        if origin != 'at' and cue[origin] not in known:
            raise ValueError(f'Unknown or forward reference in {name}')
        if origin == 'when':
            source = known[cue['when']]
            if not source['cue'].get('sends') and source.get('name') not in ('confirmSentMessages', 'deleteSent'):
                raise ValueError(f'No native completion event for {cue["when"]}')
        if cue.get('sends'):
            if beat['action'] not in FINGERS:
                raise ValueError(f'Send {name} must be a gesture')
            if type(cue.get('messageCount', 1)) is not int or cue.get('messageCount', 1) < 1:
                raise ValueError(f'Invalid message count for {name}')
            sends.add(name)
        if beat.get('name') == 'confirmSentMessages':
            trigger = cue.get('when')
            if trigger not in sends or trigger in confirms:
                raise ValueError(f'Missing or duplicate send for {name}')
            confirms.add(trigger)
        latest = cue.get('latest', deadline)
        if (cue.get('delay', 0) < 0 or latest > deadline + .002
                or max(cue.get('at', -math.inf), cue.get('earliest', -math.inf)) > latest + .002):
            raise ValueError(f'Impossible timing for {name}')
        known[name] = beat
    if sends != confirms:
        raise ValueError(f'Unconfirmed sends: {sends - confirms}')


def scene_path(key):
    path = Path(key)
    if not path.parts or path.is_absolute() or '..' in path.parts or path.as_posix() != key:
        raise ValueError('Invalid scene key')
    return P / 'timelines' / (key + '.json')


def apply_timeline(script, profile, motion=None, *, scene=None):
    """Preserve localization. Scene-specific rules live beside the scene's cues."""
    key = scene or script['feature']
    path = scene_path(key)
    if script['feature'] != key.split('/')[0]:
        raise ValueError('Scene and localized script disagree')
    if script['region'] not in ('top', 'bottom') or script.get('maxFrameRate', FPS) != FPS:
        raise ValueError('Expected a top or bottom crop at 60 fps')
    duration = script['duration']
    count = round(duration * FPS)
    if count <= 0 or script.get('frames', count) != count:
        raise ValueError('Inconsistent duration and frame count')
    script['maxFrameRate'] = FPS
    beats = script['beats']
    data = read(path) if path.is_file() else {}
    checks = data.get('checks', {})
    cues = data['cues'] if 'cues' in data else catalog_cues(beats)
    if len(cues) != len(beats):
        raise ValueError('Timeline and localized catalog have different lengths')
    by_id = {cue['id']: beat for cue, beat in zip(cues, beats)}
    for cue, beat in zip(cues, beats):
        action = beat.get('name', beat['action'])
        if cue.pop('match', action) != action:
            raise ValueError(f'Unexpected action for {cue["id"]}')
        if 'settled' in cue:
            cue['settled'] = by_id[cue['settled']]['target']
        del beat['t']
        beat['cue'] = cue
    for warmup in (False, True) if script.get('warmup') else (False,):
        validate_dependencies(pass_beats(beats, warmup), duration + script.get('tail', 0))
    validate_attachments(script, profile, by_id, checks)
    apply_motion(by_id, motion if motion is not None else {})
    # Save the actual compiled input. Re-export never re-reads edited cue files.
    fields = ('action', 'name', 'cue', 'hidden', 'warmup', 'warmupOnly', 'hold')
    manifest = []
    for beat in beats:
        row = {k: beat[k] for k in fields if k in beat}
        if beat.get('name') == 'dragTab':
            row['dragRing'] = beat.get('params', {}).get('ring', True)
        manifest.append(row)
    return dict(scene=key, frames=count, region=script['region'], warmup=script.get('warmup', False),
                checks=checks, beats=manifest)


def verify_pass(plan, beats, receipts, warmup=False):
    """Match events by cue, including overlapping actions and multiple sends."""
    actions = {b['cue']['id']: b for b in pass_beats(plan['beats'], warmup)}
    actual = {b['cue']: b['actual'] for b in beats}
    if (len(beats) != len(actions) or actual.keys() != actions.keys()
            or any(b['action'] != actions[b['cue']]['action'] for b in beats)
            or any(a['actual'] > b['actual'] for a, b in zip(beats, beats[1:]))):
        raise ValueError('Client did not run the expected actions exactly once')
    if plan.get('legacy'):
        return actions

    expected = {}
    for key, action in actions.items():
        if action['cue'].get('sends'):
            expected[key] = 'enqueued'
        if action.get('name') == 'confirmSentMessages':
            expected[key] = 'confirmed'
        if action.get('name') == 'deleteSent':
            expected[key] = 'removed'

    completed, seen, owned = {}, set(), set()
    for entry in receipts:
        key, event, ids = entry['cue'], entry['event'], entry['ids']
        if (key in completed or expected.get(key) != event or entry['at'] < actual[key]
                or not ids or len(ids) != len(set(ids))):
            raise ValueError(f'Unexpected message event for {key}')
        if event == 'enqueued' and actions[key]['cue'].get('messageCount', len(ids)) != len(ids):
            raise ValueError(f'Unexpected message count for {key}')
        if event == 'removed':
            if not set(ids) <= owned:
                raise ValueError('Removal includes messages outside the confirmed sends')
            owned.difference_update(ids)
        else:
            if not seen.isdisjoint(ids):
                raise ValueError('Message reused by a different action')
            seen.update(ids)
            if event == 'confirmed':
                source = actions[key]['cue']['when']
                if (source not in completed or len(completed[source]['ids']) != len(ids)
                        or any(local.partition(':')[0] != cloud.partition(':')[0]
                               for local, cloud in zip(completed[source]['ids'], ids))):
                    raise ValueError(f'Confirmation without matching enqueue for {key}')
                owned.update(ids)
        completed[key] = entry
    if expected.keys() != completed.keys():
        raise ValueError(f'Missing message events: {expected.keys() - completed.keys()}')
    if 'removed' in expected.values() and owned:
        raise ValueError('Sent messages still present after cleanup')
    for key, action in actions.items():
        cue = action['cue']
        if 'when' in cue and actual[key] + .003 < completed[cue['when']]['at'] + cue.get('delay', 0):
            raise ValueError(f'{key} ran before native completion')
        parent = cue.get('after', cue.get('overlap'))
        base = actual[parent] if parent else cue.get('at', -math.inf)
        if actual[key] + .003 < max(base + cue.get('delay', 0), cue.get('earliest', -math.inf)):
            raise ValueError(f'{key} ran before its declared dependency')
        if 'latest' in cue and actual[key] > cue['latest'] + .021:
            raise ValueError(f'{key} missed its deadline')
    return actions


def verify_touches(actions, beats, taps):
    fingers = []
    for beat in beats:
        spec = actions[beat['cue']]
        if spec.get('hidden'):
            continue
        if spec['action'] in FINGERS or (spec['action'] == 'back' and spec.get('hidden') is False and 'x' in beat):
            fingers.append((beat['actual'], beat['x'], beat['y']))
    actual = [(tap['t'], tap['x'], tap['y']) for tap in taps]
    for finger in fingers:
        if finger not in actual:
            raise ValueError('Touch log and client clock disagree')
        actual.remove(finger)
    # A programmatic drag has a ring but no finger beat.
    rings = [beat['actual'] for beat in beats if actions[beat['cue']].get('dragRing')]
    if sorted(rings) != sorted(t for t, _, _ in actual):
        raise ValueError('Unexpected touch count or drag timing')
