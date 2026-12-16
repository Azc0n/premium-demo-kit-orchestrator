"""Trim complete actions. Keep device animation clocks and the original touch handlers."""


def trim(script, beats, length):
    script.pop('_options', None)
    script.pop('_comment', None)
    for b in beats:
        b.pop('note', None)
        for k in list(b):
            if k.startswith('_stage'):
                del b[k]
    script.update(duration=length, frames=round(length*60), beats=beats)
    times = [b['t'] for b in beats]
    if times != sorted(times) or len(times) != len(set(times)):
        raise ValueError(f"Invalid action order in {script['feature']}")


def rephase(beats, frame, period, emoji):
    # After the captured chat starts to slide out, the replacement is still
    # hidden. Restart its sticker now, in phase with the start of the loop.
    params = dict(frame=(frame-450) % period, rate=1.0, period=period, renderServer=True)
    if emoji:
        params['message'] = 'emoji'
    beats.append(dict(t=round(frame/60,6), action='command', name='playSticker',
                      hidden=True, params=params))
    beats.sort(key=lambda b:b['t'])


def emoji(s, ios):
    # One message, two packs. Keep the keyboard change and the reset as a single unit.
    beats = []
    for b in s['beats']:
        t = b['t']
        key = b.get('name') or b.get('target')
        if t < 3.2:
            if key == 'playSticker':
                b['params'].update(frame=150, rate=1.0, period=450)
        elif key == 'emoji.tab:RoboEmoji':
            b['t'] = 3.83
        elif key == 'emoji.tile:RoboEmoji:16':
            b['t'] = 4.87
        elif t > 8.0 and key == 'composer.send':
            b['t'] = 5.62
        elif t > 8.0 and key == 'confirmSentMessages':
            b['t'] = 5.70
        elif t >= 9.0:
            b['t'] = round(t-2.5, 4)
        else:
            continue
        beats.append(b)
    if ios:
        rephase(beats, 423, 180, True)
    s['warmup'] = True
    if not ios:
        s['lead'] = 2.6
    trim(s, beats, 7.5)


def voice(s, ios):
    # Two incoming messages, audio and video. Leave both transcripts on screen.
    beats = []
    for b in s['beats']:
        key = b.get('name')
        if b['t'] < 5:
            if key == 'playSticker' and ios:
                b['params'].update(period=450)
        elif key == 'playSticker' and not ios:
            # Rephase the hidden 132-frame sticker during the reset, while it is offscreen.
            b['t'] = 6.7
            b['params']['frame'] = (111 + 30 - 48) % 132
        elif b['t'] > 9.9 and (key in ('slideReset','logGeometry') or b['action'] == 'end'):
            b['t'] = round(b['t'] - 3.5, 4)
        else:
            continue
        beats.append(b)
    if ios:
        rephase(beats, 403, 132, False)
    beats.sort(key=lambda b: b['t'])
    trim(s, beats, 7.5)


def compose(s, ios, profile):
    """One dinner invitation. Shorten the answer once and send it in context."""
    selected = []
    for b in s['beats']:
        t = b['t']
        key = b.get('name') or b.get('target')
        if t < 3:
            # The Swift resolver appends this string to scriptDirectory.
            # An absolute path silently falls back to a different confetti effect.
            if ios and key == 'effectBurst' and 'directTGS' in b['params']:
                b['params'].update(directTGS='../extra/writing-hand-effect.tgs', size=58, at=[370,516], playAt=1.285)
            if key == 'playSticker':
                # 5 full loops of the frog (144) and 4 of the smile (180).
                b['params']['rate'] = 1.0
                if ios:
                    b['params'].update(period=720,frame=114 if b['params']['message']=='sticker' else 150)
        elif key == 'sheet.button:Short':
            b['t'] = 4.28
        elif key == 'sheet.send' and t < 11:
            b['t'] = 8.16
        elif key == 'confirmSentMessages' and t < 11:
            b['t'] = 8.4
        elif key == 'clearChat':
            b['t'] = 10.85 if ios else 10.75
        elif key == 'logGeometry':
            b['t'] = 11.95
        elif b['action'] == 'end':
            b['t'] = 12.5
        else:
            continue
        selected.append(b)
    if not ios:
        profile['clock']['time'] = '9:41 PM'
        for contact in profile['contacts']:
            for m in contact.get('messages', []):
                m['time'] = '9:41 PM'
    for r in profile['aiEditor']['aiResponses']:
        if r.get('tone') == 'short' and not r.get('emojify'):
            r['text'] = 'Friday evening or Saturday at noon?'
    for k in list(s):
        if k.startswith('_'):
            del s[k]
    s.update(duration=12.0,frames=720,beats=selected)
    for b in selected:
        b.pop('note', None)
    assert all(a['t']<=b['t'] for a,b in zip(selected,selected[1:]))


def gifts(s, ios):
    """Keep one upgrade and one appearance, on the same account throughout."""
    selected = [b for b in s['beats'] if b['t'] < 9.9]
    if not ios:
        step = next(b['by'] for b in selected if b.get('target') == 'profile')
        selected.append(dict(t=10.46, action='command', name='resetStartScroll',
                             params={'by':0}, hidden=True))
        selected.append(dict(t=10.61, action='command', name='popToStart',
                             params=dict(animated=True, unscroll=step), hidden=True))
    for b in s['beats']:
        if b['t'] < 18: continue
        if b.get('name') == 'resetStartScroll':
            b['t'] = 10.53
        elif b.get('name') == 'popToStart':
            b['t'] = 10.67
        elif b.get('name') == 'logGeometry':
            b['t'] = 11.45
        elif b['action'] == 'end':
            b['t'] = 12.0 if ios else 11.5
        else:
            continue
        selected.append(b)
    trim(s, selected, 11.5)
