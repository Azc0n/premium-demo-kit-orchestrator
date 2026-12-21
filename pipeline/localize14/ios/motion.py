"""Validate per-cue client motion before capture and check the recorded pass."""
from copy import deepcopy
import json
from pathlib import Path


def fields(obj, path, allowed, required=()):
    if not isinstance(obj, dict) or not obj or obj.keys() - set(allowed) or set(required) - obj.keys():
        raise ValueError(f'{path}: expected fields {", ".join(sorted(allowed))}')


def number(value, path, lo, hi):
    if type(value) not in (float, int) or not lo <= value <= hi:
        raise ValueError(f'{path}: expected a number in [{lo}, {hi}]')


def track(value, path):
    fields(value, path, ('duration', 'bezier', 'spring', 'quint'), ('duration',))
    number(value['duration'], path + '.duration', 1 / 120, 30)
    if len(value.keys() & {'spring', 'bezier', 'quint'}) != 1:
        raise ValueError(f'{path}: specify exactly one of bezier, spring or quint')
    if 'quint' in value:
        number(value['quint'], path + '.quint', 0, 1)
        if not 0 < value['quint'] < 1:
            raise ValueError(f'{path}: quint peak must lie strictly inside the duration')
    elif 'bezier' in value:
        points = value['bezier']
        if not isinstance(points, list) or len(points) != 4:
            raise ValueError(f'{path}.bezier: expected [x1, y1, x2, y2]')
        for i, v in enumerate(points):
            number(v, f'{path}.bezier[{i}]', *([0, 1] if i % 2 == 0 else [-4, 4]))
    else:
        spring = value['spring']
        ranges = {'mass': (.01, 100), 'stiffness': (.01, 10000), 'damping': (0, 1000), 'velocity': (-100, 100)}
        fields(spring, path + '.spring', ranges, ('mass', 'stiffness', 'damping'))
        for key, v in spring.items():
            number(v, f'{path}.spring.{key}', *ranges[key])


def validate(cue, beat, config):
    allowed = {
        'pillZoom': ('zoomIn', 'zoomOut', 'scale', 'hold'),
        'sizePulse': ('zoomIn', 'zoomOut', 'scale', 'hold'),
        'playSticker': ('stickers',),
        'scroll': ('move',),
        'dismissOverlays': ('move',), 'hideMessages': ('move',), 'showMessages': ('move',),
        'tap': ('hold',),
        'longPress': ('hold',), 'press': ('hold',), 'hold': ('hold',),
        'drag': ('move', 'settle', 'release'), 'swipe': ('move', 'settle', 'release'),
    }.get(beat.get('name', beat['action']), ())
    if beat['action'] == 'open' and beat.get('params', {}).get('storyTurn'):
        allowed = ('move',)
    if beat['action'] == 'tap':
        native = beat.get('cue', {}).get('native', [])
        allowed += tuple('sheet' if part in ('sheetIn', 'sheetOut') else part
                         for part in native if part in ('sheetIn', 'sheetOut', 'bounce', 'flight'))
    if beat.get('name') == 'dismissOverlays' and 'move' in config and 'stage' not in beat.get('cue', {}):
        raise ValueError(f'Native dismissal needs a motion role for {cue}')
    fields(config, cue, allowed)
    for key, value in config.items():
        path = f'{cue}.{key}'
        if key in ('zoomIn', 'zoomOut', 'sheet', 'move'):
            track(value, path)
            if key == 'move':
                number(value['duration'], path + '.duration', 1 / 60, 30)
        elif key in ('scale', 'hold', 'release', 'settle'):
            if key == 'scale':
                number(value, path, 1, 4)
            else:
                number(value, path, 0 if beat['action'] != 'tap' else 1 / 60, 30)
        elif key in ('flight', 'bounce'):
            axes = ('x', 'y') if key == 'flight' else ('down', 'up')
            keys = axes if key == 'flight' else (*axes, 'distance')
            extra = 'reveal' if key == 'flight' else 'rebound'
            fields(value, path, (*keys, extra), keys)
            if key == 'bounce':
                number(value['distance'], path + '.distance', 0, 100)
                number(value.get('rebound', 0), path + '.rebound', 0, 1)
            for axis in axes:
                track(value[axis], f'{path}.{axis}')
            if key == 'flight' and 'reveal' in value:
                track(value['reveal'], path + '.reveal')
                if value['reveal']['duration'] > max(value[axis]['duration'] for axis in axes):
                    raise ValueError(f'{path}: caption reveal exceeds flight')
        elif key == 'stickers':
            if not isinstance(value, dict) or not value:
                raise ValueError(f'{path}: expected sticker emoji or *')
            for emoji, style in value.items():
                fields(style, f'{path}.{emoji}', ('phase', 'rate'), ('phase', 'rate'))
                number(style['phase'], f'{path}.{emoji}.phase', 0, 1)
                if style['phase'] == 1:
                    raise ValueError(f'{path}.{emoji}.phase: use 0 for the first frame')
                number(style['rate'], f'{path}.{emoji}.rate', 0, 3)


def load_profile(name):
    profiles = json.loads(Path(__file__).with_name('motion_profiles.json').read_text())
    if not isinstance(name, str) or name not in profiles:
        raise ValueError(f'Unknown motion profile {name}')
    profile = profiles[name]
    number(profile['durationScale'], name + '.durationScale', .25, 4)
    if 'storyTurn' in profile:
        track(profile['storyTurn'], name + '.storyTurn')
    typing = profile['typing']
    number(typing['stagger'], name + '.typing.stagger', 0, 1)
    number(typing['params']['glyph'], name + '.typing.glyph', 1 / 120, 2)
    for role, curve in profile['curves'].items():
        track(dict(duration=1, **curve), role)
    return profile


def resolved_motion(beats, config, profile):
    """Resolve each role once, leaving the authored base times intact."""
    result = deepcopy(config)
    for cue, beat in beats.items():
        params = beat.get('params', {})
        values = result.get(cue, {})
        if not isinstance(values, dict):
            raise ValueError(f'Invalid motion for {cue}')
        if beat['action'] == 'open' and params.get('storyTurn') and 'storyTurn' in profile:
            # A duration-only override keeps the Stories curve. A custom
            # curve or role can likewise inherit the default turn length.
            turn = profile['storyTurn']
            move = values.setdefault('move', {})
            if isinstance(move, dict):
                move.setdefault('duration', turn['duration'])
                if move.keys() == {'duration'}:
                    values['move'] = {**turn, **move}
        # A hidden chat offset can follow the growth of a reaction row.
        # Its sampled layout already defines the trajectory and duration.
        layout = (beat['action'] == 'scroll' and beat.get('target') == 'chat'
                  and beat.get('hidden') and params.get('historyTravel'))
        if not layout and beat['action'] in ('scroll', 'drag', 'swipe') and beat['cue'].get('at', 0) >= 0:
            duration = beat.get('duration', params.get('duration'))
            if duration is not None:
                values.setdefault('move', dict(duration=duration))
        if beat.get('name') in ('pillZoom', 'sizePulse'):
            for key, param in [('zoomIn', 'in'), ('zoomOut', 'out')]:
                if param in params:
                    values.setdefault(key, dict(duration=params[param]))
        if not values and cue not in result:
            continue
        result[cue] = values

        def resolve(spec, part):
            if not isinstance(spec, dict):
                raise ValueError(f'Invalid track for {cue}.{part}')
            number(spec.get('duration'), f'{cue}.{part}.duration', 1 / 120, 30)
            spec['duration'] *= profile['durationScale']
            if 'role' in spec or not spec.keys() & {'quint', 'bezier', 'spring'}:
                default = profile['roles'][part]
                if part == 'sheet' and 'sheetOut' in beat.get('cue', {}).get('native', ()):
                    default = profile['roles'].get('sheetOut', default)
                role = spec.pop('role', default)
                if not isinstance(role, str) or role not in profile['curves'] or len(spec) != 1:
                    raise ValueError(f'Invalid or conflicting motion role for {cue}.{part}')
                spec.update(profile['curves'][role])

        for key in values.keys() & {'zoomIn', 'zoomOut', 'sheet', 'move'}:
            resolve(values[key], key)
        for key, axes in [('bounce', ('down', 'up')), ('flight', ('x', 'y', 'reveal'))]:
            if key in values:
                if not isinstance(values[key], dict):
                    raise ValueError(f'Invalid {key} for {cue}')
                for axis in axes:
                    if axis in values[key]:
                        resolve(values[key][axis], 'reveal' if axis == 'reveal' else key)
    return result


def apply_typing(beat, profile):
    """Resolve every visible insertion after localization and cue overrides."""
    override = beat['cue'].pop('typingStagger', None)
    if override is not None:
        if beat['action'] != 'type' or not beat.get('text') or beat['cue'].get('at', 0) < 0:
            raise ValueError('typingStagger requires a visible text insertion')
        number(override, 'typingStagger', 0, 1)
    if beat['action'] != 'type' or not beat.get('text'):
        return
    if beat['cue'].get('at', 0) < 0 and beat.get('rollIn') is False:
        # A preset is already present on frame zero. No delayed characters.
        beat['stagger'] = 0
        return
    typing = profile['typing']
    beat.setdefault('target', 'composer.input')
    beat.update(rollIn=True, stagger=typing['stagger'] if override is None else override)
    beat.setdefault('params', {}).update(typing['params'])
    # Retiming UIKit independently of its glyph strips displaced the first line.
    beat['cue'].pop('stage', None)


def apply_motion(beats, config, profile=None):
    if not isinstance(config, dict):
        raise ValueError('Expected an object keyed by cue ID')
    if profile is not None:
        config = resolved_motion(beats, config, profile)
    for cue, values in config.items():
        if cue not in beats:
            raise ValueError(f'Unknown motion cue {cue}')
        validate(cue, beats[cue], values)
        beats[cue]['motion'] = values


def compiled_motion(beats):
    return {b['cue']['id']: b['motion'] for b in beats if 'motion' in b}


def verify_motion(config, beats, events, actions=None):
    active = {b['cue'] for b in beats if 'motionDuration' in b}
    for beat in beats:
        action = (actions or {}).get(beat['cue'], {})
        if action.get('name') == 'dragTab':
            # A scripted tab reports its own sampled path rather than a
            # generic motion track. Older catalog passes omit the duration.
            if 'dragDuration' in action and abs(beat.get('motionDuration', -1) - action['dragDuration']) > .00051:
                raise ValueError(f"Folder reorder duration mismatch for {beat['cue']}")
            active.discard(beat['cue'])
    if active != config.keys():
        raise ValueError(f'Client motion mismatch on cues {sorted(active ^ config.keys())}')
    durations = {b['cue']: b['motionDuration'] for b in beats if b['cue'] in active}
    parts = {(e.get('id'), e['part']): e['duration'] for e in events if 'duration' in e}
    for cue, values in config.items():
        expected = None
        action = (actions or {}).get(cue, {})
        if action.get('action') == 'tap':
            expected = values.get('hold', action.get('hold', .033))
        elif action.get('storyTurn') or action.get('name') in ('dismissOverlays', 'hideMessages', 'showMessages'):
            expected = values['move']['duration']
        elif action.get('action') == 'scroll':
            expected = values['move']['duration']
            if action.get('nativeScroll'):
                scrolls = [e for e in events if e.get('id') == cue and e.get('part') == 'scroll']
                start = next(b['actual'] for b in beats if b['cue'] == cue)
                if (len(scrolls) != 1 or abs(scrolls[0]['duration'] - expected) > .00051
                        or abs(scrolls[0]['at'] - start) > .001):
                    raise ValueError(f'Missing or inconsistent native scroll for {cue}')
        elif action.get('action') in ('drag', 'swipe') and 'move' in values:
            expected = values['move']['duration'] + values.get('settle', .05) + values.get('release', .05)
        elif {'zoomIn', 'zoomOut', 'hold'} <= values.keys():
            expected = values['zoomIn']['duration'] + values['hold'] + values['zoomOut']['duration']
        if expected is not None and abs(durations[cue] - expected) > .00051:
            raise ValueError(f'Client timing mismatch for {cue}')
        for key in values.keys() & {'sheet', 'flight', 'bounce'}:
            part = key
            if key == 'sheet':
                declared = action.get('cue', {}).get('native', ())
                part = next((p for p in declared if p in ('sheetIn', 'sheetOut')), None)
                if part is None:
                    part = next((p for i, p in parts if i == cue and p in ('sheetIn', 'sheetOut')), 'sheet')
            if (cue, part) not in parts:
                raise ValueError(f'Client did not start {cue}.{part}')
            spec = values[key]
            if key == 'flight':
                expected = max(spec['x']['duration'], spec['y']['duration'])
                if 'reveal' in spec and abs(parts.get((cue, 'reveal'), -1) - spec['reveal']['duration']) > .00051:
                    raise ValueError(f'Client timing mismatch for {cue}.reveal')
            elif key == 'bounce':
                expected = spec['down']['duration'] + spec['up']['duration']
            else:
                expected = spec['duration']
            if abs(parts[cue, part] - expected) > .00051:
                raise ValueError(f'Client timing mismatch for {cue}.{part}')
        for emoji, style in values.get('stickers', {}).items():
            if not any(e['part'] == 'sticker' and emoji in ('*', e['emoji'])
                       and e['rate'] == style['rate'] and e['phase'] == style['phase'] for e in events):
                raise ValueError(f'No sticker clock for {emoji}')
