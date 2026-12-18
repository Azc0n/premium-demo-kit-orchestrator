"""Attach a localized card to a live sticker on the client's 60 Hz clock."""
import gzip
import json
import math
from pathlib import Path
import re


def samples(poses):
    """Monotone Hermite interpolation keeps holds flat and sizes nonnegative."""
    if (len(poses) < 2 or any(len(row) != 8 or type(row[0]) is not int or
            not all(type(v) in (float, int) and math.isfinite(v) for v in row) or
            not (0 <= row[1] <= 1 and 0 <= row[2] <= 1 and min(row[5:7]) >= 0)
            for row in poses) or poses[0][:3] != [0, 0, 0] or poses[-1][5:7] != [0, 0]):
        raise ValueError('Invalid sticker flight poses')
    durations = [b[0] - a[0] for a, b in zip(poses, poses[1:])]
    if min(durations) <= 0 or poses[-1][0] > 600:
        raise ValueError('Invalid sticker flight clock')
    columns = []
    for values in list(zip(*poses))[1:]:
        slopes = [(b - a) / dt for a, b, dt in zip(values, values[1:], durations)]
        tangents = [0] + [2 * a * b / (a + b) if a * b > 0 else 0 for a, b in zip(slopes, slopes[1:])] + [0]
        result = []
        for i, dt in enumerate(durations):
            for j in range(dt):
                t = j / dt
                v = values[i] + (values[i + 1] - values[i]) * t * t * (3 - 2 * t)
                v += dt * t * (1 - t) * ((1 - t) * tangents[i] - t * tangents[i + 1])
                result.append(round(v, 6))
        columns.append(result)
    # The final, zero-size key removes the view instead of applying a singular transform.
    return [list(row) for row in zip(*columns)]


def bind(spec, history, beats, message, fps):
    def command(name):
        hits = [b for b in beats if b.get('name') == name]
        if len(hits) != 1 or 'at' not in hits[0]['cue']:
            raise ValueError(f'Expected one timed {name}')
        return hits[0]

    play = command('playSticker')
    dismiss = command('openNoAdsDemo')
    tap = [b for b in beats if b.get('target') == 'chat.adClose']
    if (len(tap) != 1 or tap[0]['cue']['at'] != dismiss['cue']['at'] or
            play['params'].get('message') != 'allStickers' or play['params'].get('rate', 1) != 1 or
            play.get('motion', {}).get('stickers') or dismiss['params'].get('card') is not False):
        raise ValueError('Sticker flight requires a synchronized tap and an unmodified sticker clock')
    stickers = [m['media'] for m in history if m.get('media', {}).get('type') == 'sticker']
    if not stickers or len({s['path'] for s in stickers}) != 1:
        raise ValueError('Expected a single repeated channel sticker')
    asset = Path(__file__).resolve().parents[3] / spec['asset']
    with gzip.open(asset) as f:
        sticker = json.load(f)
    period = sticker['op'] - sticker['ip']
    track = samples(spec['poses'])
    phase, release = spec['phaseAtTap'], spec['releaseFrame']
    if (sticker['fr'] != fps or type(phase) is not int or phase < 0 or phase + len(track) > period or
            type(release) is not int or not 0 < release < len(track) or track[release][1] != 0):
        raise ValueError('Sticker flight does not fit the sticker clock')
    for media in stickers:
        media['path'] = str(asset)
    # The runner starts on the first display tick within 2 ms of a cue.
    def tick(beat):
        return math.ceil((beat['cue']['at'] - .002) * fps)
    play['params']['frame'] = (phase - tick(dismiss) + tick(play)) % period
    dismiss['warmup'] = True
    dismiss['params'].update(stickerFlight=track, message=message, releaseFrame=release)
    return dict(releaseFrame=release, frames=len(track), phaseAtTap=phase, period=period,
                asset=asset.name, startFrame=play['params']['frame'])


def verify(spec, log, warmup, actions, beats, fps):
    """Reject missing client support, early list collapse and phase drift."""
    events = re.findall(r'^sticker flight: (.+)$', log, re.M)
    if (len(events) != 3 or not events[0].startswith('lifted ') or
            events[1:] != [f"released {spec['releaseFrame']}", f"finished {spec['frames']}"] or
            log.count('warmup sticker flight: prepared\n') != int(warmup) or
            re.findall(r'^command playSticker allStickers: frame (\d+) ', log, re.M) != [str(spec['startFrame'])]):
        raise ValueError(f'Incomplete native sticker flight: {events}')
    def frames(name):
        return [round(beat['actual'] * fps) for beat in beats if actions[beat['cue']].get('name') == name]
    start, tap = frames('playSticker'), frames('openNoAdsDemo')
    if (len(start) != 1 or len(tap) != 1 or frames('blinkMessage') or
            (spec['startFrame'] + tap[0] - start[0]) % spec['period'] != spec['phaseAtTap']):
        raise ValueError('Native sticker and sponsored card are out of phase')
    return dict(spec, first=tap[0], last=tap[0] + spec['frames'] - 1)
