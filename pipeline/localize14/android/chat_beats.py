"""Review 17 additions to the scripts and profiles of the chat scenes, applied after localization."""

# One position per clip frame in every scripted scroll of these takes.
GRID = {'infinite_reactions', 'no_ads', 'more_upload', 'translations', 'faster_download',
        'quick_replies', 'business_bots', 'effects', 'voice_to_text', 'ai_compose'}
# Opaque plates of blurred wallpaper under times, durations and cards.
PLATES = {'effects', 'voice_to_text', 'wallpapers', 'no_ads'}
# The ad card rests on this line above the subscribe button, dp of the screen.
AD_LINE = 786.5


def beat(t, name, **params):
    return dict(t=t, action='command', name=name, params=params, hidden=True)


def reactions(pf, sc):
    """Keep the fifth message still while its reactions wrap, then return in one move."""
    beats = [b for b in sc['beats']
             if not (b['t'] == 16.7 and b.get('name') == 'resetReactions')]
    for b in beats:
        if b['action'] == 'scroll' and b['t'] == 16.0:
            b['duration'] = .95
    beats += [dict(beat(13.5, 'holdTranslationY', message=4, ms=2380), warmup=False)]
    sc['beats'] = beats


def channel(pf, sc):
    """The whole loop is the app's own list. Only the bite is drawn later."""
    for item in pf['channels']:
        if 'sponsored' in item:
            item['sponsored']['cut'] = True
    out = []
    for b in sc['beats']:
        if b['action'] == 'scroll':
            first = b['t'] < 2
            b.pop('by', None)
            b['params'] = (dict(toMessage=5, bottomOffset=AD_LINE) if first else
                           dict(toMessage=4, topOffset=float(sc['start']['scroll'].split(':')[2])))
            b['params']['easing'] = b.pop('easing')
        out.append(b)
    sc['lead'] = 1.3
    _, message, offset = sc['start']['scroll'].split(':')
    out += [beat(-1.15, 'measureTravel', message=5, bottomOffset=AD_LINE,
                 rest=dict(message=int(message), topOffset=float(offset))),
            # The next poll waits unseen under the subscribe button.
            beat(-1., 'veilBelow', message=5, alpha=0, ms=0),
            beat(3.965, 'veilBelow', message=5, alpha=1, ms=0),
            # The movie holds its poster for 126 frames. It leaves the poster
            # two frames into the clip and is back on it when the post returns.
            beat(-.9, 'seekVideo', message=9, ms=round(1000*(124/60.-.9))),
            beat(2.03, 'hideSticker', message=6, hidden=True),
            beat(3.4, 'hideSticker', message=0, hidden=False)]
    sc['beats'] = out


def upload(pf, sc):
    """The rows behind the input are not part of the resting frame."""
    pf.setdefault('visualClock', {})['attachmentSlide'] = 1
    sc['beats'] += [beat(-.95, 'veilBelow', message=3, alpha=0, ms=0),
                    beat(2.75, 'veilBelow', message=3, alpha=1, ms=0),
                    beat(6.28, 'veilBelow', message=4, alpha=0, ms=130)]


SCENES = {'infinite_reactions': reactions, 'no_ads': channel, 'more_upload': upload}


def apply(name, pf, sc):
    if name in SCENES:
        SCENES[name](pf, sc)
    if name in GRID:
        for b in sc['beats']:
            if b['action'] == 'scroll' and b.get('duration'):
                b.setdefault('params', {})['clipGrid'] = True
    if name in PLATES:
        pf['serviceGlass'] = ({'photo': 'assets/gallery/05-eiffel.jpg'} if name == 'wallpapers' else {})
    sc['beats'].sort(key=lambda b: b['t'])
