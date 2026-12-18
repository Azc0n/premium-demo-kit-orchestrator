"""Validate per-cue client motion before capture and check the recorded pass."""


def fields(obj, path, allowed, required=()):
    if not isinstance(obj, dict) or not obj or obj.keys() - set(allowed) or set(required) - obj.keys():
        raise ValueError(f'{path}: expected fields {", ".join(sorted(allowed))}')


def number(value, path, lo, hi):
    if type(value) not in (float, int) or not lo <= value <= hi:
        raise ValueError(f'{path}: expected a number in [{lo}, {hi}]')


def track(value, path):
    fields(value, path, ('duration', 'bezier', 'spring'), ('duration',))
    number(value['duration'], path + '.duration', 1 / 120, 30)
    if ('spring' in value) == ('bezier' in value):
        raise ValueError(f'{path}: specify exactly one of bezier or spring')
    if 'bezier' in value:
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
        'tap': ('hold',),
        'longPress': ('hold',), 'press': ('hold',), 'hold': ('hold',),
        'drag': ('move', 'settle', 'release'), 'swipe': ('move', 'settle', 'release'),
    }.get(beat.get('name', beat['action']), ())
    if beat['action'] == 'tap':
        native = beat.get('cue', {}).get('native', [])
        allowed += tuple('sheet' if part in ('sheetIn', 'sheetOut') else part
                         for part in native if part in ('sheetIn', 'sheetOut', 'bounce', 'flight'))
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
            fields(value, path, keys, keys)
            if key == 'bounce':
                number(value['distance'], path + '.distance', 0, 100)
            for axis in axes:
                track(value[axis], f'{path}.{axis}')
        elif key == 'stickers':
            if not isinstance(value, dict) or not value:
                raise ValueError(f'{path}: expected sticker emoji or *')
            for emoji, style in value.items():
                fields(style, f'{path}.{emoji}', ('phase', 'rate'), ('phase', 'rate'))
                number(style['phase'], f'{path}.{emoji}.phase', 0, 1)
                if style['phase'] == 1:
                    raise ValueError(f'{path}.{emoji}.phase: use 0 for the first frame')
                number(style['rate'], f'{path}.{emoji}.rate', 0, 3)


def apply_motion(beats, config):
    if not isinstance(config, dict):
        raise ValueError('Expected an object keyed by cue ID')
    for cue, values in config.items():
        if cue not in beats:
            raise ValueError(f'Unknown motion cue {cue}')
        validate(cue, beats[cue], values)
        beats[cue]['motion'] = values


def verify_motion(config, beats, events, actions=None):
    active = {b['cue'] for b in beats if 'motionDuration' in b}
    if active != config.keys():
        raise ValueError(f'Client motion mismatch on cues {sorted(active ^ config.keys())}')
    durations = {b['cue']: b['motionDuration'] for b in beats if b['cue'] in active}
    parts = {(e.get('id'), e['part']): e['duration'] for e in events if 'duration' in e}
    for cue, values in config.items():
        expected = None
        action = (actions or {}).get(cue, {})
        if action.get('action') == 'tap':
            expected = values.get('hold', action.get('hold', .033))
        elif action.get('action') == 'scroll':
            expected = values['move']['duration']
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
