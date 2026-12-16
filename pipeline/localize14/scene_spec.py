"""Shared capture and export parameters, including the English reference."""
from pathlib import Path
import hashlib,json

HERE=Path(__file__).resolve().parent
CATALOG=HERE/'bootstrap/scenes.json'
DATA=json.loads(CATALOG.read_text())
SCENE={s['id']:s for s in DATA['shows']}
GEOMETRY=DATA['geometry']
DIRS=DATA['languages']
BOTTOM={k for k,v in SCENE.items() if v['crop']=='Bottom'}
ART={k for k,v in SCENE.items() if v['finisher']=='art'}
POLISH={k for k,v in SCENE.items() if v['finisher']=='polish'}
# The iOS duck caption is registered to the list from the first frame.
CHANNEL_REGISTRATION={'iOS':'native-channel-glass-7','Android':'registered-list-5-clock'}
SCENES={k:s['tracks'] for k,s in SCENE.items()}
def frames(name,platform):
    return SCENES[name][platform]['new']['frames']

TOTAL_FRAMES = sum(frames(n, p) for n in SCENES for p in SCENES[n]) * len(DIRS)

def android_scale(name,code):
    s=SCENE[name]
    return s['android_scale_by_language'].get(code,s['android_scale'])
# Only invalidate edits for the device that received the new finish.
# The capture, the paired take and other scenes keep their provenance.
FINISH_REVISION={
    ('Android','infinite_reactions'):'registered-picker-portraits-1',
    ('iOS','no_ads'):'live-glass-1',
    ('Android','effects'):'stationary-preview-1',
    ('Android','gifts'):'native-width-tabs-1',
    ('iOS','gifts'):'loaded-collection-icons-1',
    ('iOS','wallpapers'):'full-profile-1',
    ('iOS','emoji_status'):'smooth-status-entry-1',
    ('Android','peer_colors'):'profile-contrast-static-2',
    ('iOS','peer_colors'):'profile-handle-2',
}

def recipe(name,platform):
    s=SCENE[name]
    data={'scene':name,'platform':platform,'revision':s['revision'],'geometry':GEOMETRY,
          'crop':s['crop'],'finisher':s['finisher'],'frames':frames(name,platform)}
    if (platform,name) in FINISH_REVISION:
        data["finish"]=FINISH_REVISION[platform,name]
    return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()

if len(SCENE)!=32 or any(frames(n,'iOS')!=frames(n,'Android') for n in SCENE):
    raise ValueError('Expected paired takes for all 32 features')

if (len(DIRS)!=20 or len(set(DIRS.values()))!=20 or next(iter(DIRS))!='en'
        or any(s['crop'] not in {'Top','Bottom'} or s['finisher'] not in {'native','art','polish'}
               or set(s['android_scale_by_language'])-DIRS.keys() for s in SCENE.values())
        or any(t['new']['fps']!='60/1' for pair in SCENES.values() for t in pair.values())):
    raise ValueError('Invalid locale, viewport, renderer or timebase in the scene catalog')


FLIGHT_ASSETS = ('telemoji/01_😀.tgs', 'packs6/FredThePug/16_🎉.tgs')


def valid_flights(meta, assets):
    """Both shots must match the actual sticker bytes used by the AVD."""
    notes = meta.get('notes')
    registration = notes.get('registration', {}) if isinstance(notes, dict) else {}
    stickers = registration.get('stickers', [])
    return (registration.get('picker') == 'loaded-ime-2' and len(stickers) == 2
            and len(registration.get('flights', [])) == 2
            and all(len(x.get('poses', [])) == 22 and x.get('rms', 99) <= 32
                    and (assets/path).is_file()
                    and x.get('sha256') == hashlib.sha256((assets/path).read_bytes()).hexdigest()
                    for x,path in zip(stickers, FLIGHT_ASSETS)))


def current_effects(meta, platform):
    # Review 15 used raster enlargement and a fixed keyboard trajectory.
    marker={'Android':'Original TGS at the recorded optical size.',
            'iOS':'Native full-resolution hands sampled from the original VFR time map.'}
    notes=str(meta.get('notes'))
    return (marker[platform] in notes and
            (platform!='Android' or 'Draft anchored below both picker states. Same-day messages, progressive status glass and round video controls.' in notes
             and 'Fully populated palette with the iOS scroll curve and native TGS registration.' in notes))


def current_link_date(meta, platform):
    return (platform != 'Android' or 'Localized date glass with paired wallpaper tint.'
            in str(meta.get('notes', '')))
