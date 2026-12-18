"""Opt-in single-pass iOS capture. The localized client owns all UI motion."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import tempfile

import av
import numpy as np

from native import I, P, R, read, record, write
import finish_clip as clip
from motion import apply_motion, verify_motion

FEATURE = 'more_upload'
FPS = 60
COUNT = 390


def apply_timeline(script, profile, motion=None):
    """Attach dependencies after localization. Leave the shared catalog untouched."""
    if (script['feature'], script['region'], script['duration'], script['maxFrameRate']) != (
            FEATURE, 'bottom', COUNT / FPS, FPS):
        raise ValueError('Unexpected more_upload timing or crop')
    cues = read(P / 'timelines' / 'more_upload.json')
    beats = script['beats']
    if len(cues) != len(beats):
        raise ValueError('Timeline and localized catalog have different lengths')
    by_id = {cue['id']: beat for cue, beat in zip(cues, beats)}
    name = by_id['size']['params']['title']
    if (by_id['attach']['target'] != 'composer.attach'
            or not by_id['files']['target'].startswith('sheet.button:')
            or by_id['send']['target'] != 'sheet.button:' + name
            or not script.get('draftAsCaption') or not by_id['draft']['text']
            or by_id['draft']['text'] != by_id['restore']['text']):
        raise ValueError('Unexpected attachment, caption or file targets')
    # The attachment belongs in Recents. Only the live tap may send it.
    group = next(group for group in profile['groups'] if group['title'] == script['start']['peer'])
    if any(message.get('from') in (None, 'me', 'self') or message.get('outgoing')
           or name in str(message) for message in group['messages']):
        raise ValueError('Unexpected outgoing message or attachment in initial chat')
    for cue, beat in zip(cues, beats):
        if cue.pop('match') != beat.get('name', beat['action']):
            raise ValueError('Unexpected action for ' + cue['id'])
        if 'settled' in cue:
            cue['settled'] = by_id[cue['settled']]['target']
        del beat['t']
        beat['cue'] = cue
    if motion is not None:
        apply_motion(by_id, motion)
    script['warmup'] = True


def events(root):
    """Check the client actually ran the full timeline, including the reset."""
    log = (root / 'autopilot.log').read_text()
    def rows(prefix):
        return [json.loads(line[len(prefix):]) for line in log.splitlines() if line.startswith(prefix)]

    beats = rows('beat ')
    cues = read(P / 'timelines' / 'more_upload.json')
    expected = [cue['id'] for cue in cues]
    if (re.search(r'^(?:warmup )?error:', log, re.M) or 'warmup warm-up done\n' not in log
            or [e.get('cue') for e in rows('warmup beat ')] != expected
            or [e.get('cue') for e in beats] != expected
            or [e['aborted'] for e in rows('done ')] != [False]
            or [e['source'] for e in rows('go ')] != ['notification']):
        raise ValueError(f'Incomplete timeline, check {root}/autopilot.log and the installed build')
    if not re.search(r'^command confirmSentMessages: \[\d+\] read=true', log, re.M):
        raise ValueError('Expected exactly one newly sent file')
    if not re.search(r'^command deleteSent: deleted at ', log, re.M):
        raise ValueError('Outgoing message was not removed')
    motion_path = root / 'motion.json'
    motion = read(motion_path) if motion_path.is_file() else {}
    transitions = rows('motion ')
    verify_motion(motion, beats, transitions)
    start = re.findall(r'^geometry t0: (.*)$', log, re.M)
    end = re.findall(r'^geometry end: (.*)$', log, re.M)
    loop_geometry_matches = len(start) == 1 and bool(end) and all(g == start[0] for g in end)
    landing = re.findall(r'^file landing: (\w+) at ', log, re.M)
    if 'flight' in motion.get('send', {}) and landing != ['aligned']:
        raise ValueError(f'Native file transition did not align with the message cell: {landing}')
    if motion and not loop_geometry_matches:
        raise ValueError(f'Chat did not return to its initial geometry: {start}, {end}')
    taps = read(root / 'taps.json')['taps']
    actual = [b for b in beats if b['action'] == 'tap']
    if len(taps) != 3 or len(actual) != 3 or any(
            (tap['t'], tap['x'], tap['y']) != (beat['actual'], beat['x'], beat['y'])
            for tap, beat in zip(taps, actual)):
        raise ValueError('Touch log and client clock disagree')
    stalls = [{'before': float(t), 'ms': float(ms)}
              for ms, t in re.findall(r'^stall: ([\d.]+) ms before (-?[\d.]+)', log, re.M)
              if 0 <= float(t) < COUNT / FPS]
    return dict(beats=[{k: beat[k] for k in ('cue', 'scheduled', 'actual', 'motionDuration')
                        if k in beat} for beat in beats],
                motion=motion, transitions=transitions,
                loop_geometry_matches=loop_geometry_matches, file_landing=landing,
                settled=rows('settled '), taps=taps, stalls=stalls)


def slots(times, count=COUNT):
    """Keep the last presented sample in each half-open 60 Hz frame interval."""
    pts = np.asarray(times)
    if len(pts) == 0 or not np.isfinite(pts).all() or np.any(np.diff(pts) < 0):
        raise ValueError('Invalid source clock')
    grid = pts[0] + np.arange(count) / FPS
    if pts[-1] < grid[-1]:
        raise ValueError('Recording ended early')
    # simctl captures partial updates between display ticks, sometimes with
    # identical timestamps. A nearest sample can still show the previous
    # scroll position. Take the final sample strictly before each midpoint.
    # The epsilon only protects exact half-tick ties from floating error.
    ends = grid + 0.5 / FPS
    return pts.searchsorted(ends - 1e-9, side='left') - 1


def sync_frame(frame):
    # Same off-crop magenta/cyan signal as finish.normalized, without
    # per-scene resampling, overlays, patch frames or a reconstructed seam.
    if frame.time < .33:
        return False
    if (frame.width, frame.height, frame.format.name) != (1206, 2622, 'yuv420p'):
        raise ValueError('Expected the 402 × 874 pt simulator at 3x')
    u, v = [np.frombuffer(p, dtype=np.uint8).reshape((-1, p.line_size))[9:21, 24:96].mean()
            for p in frame.planes[1:]]
    return (u > 172 and v > 179) or (145 < u < 165 and v < 26)


def frames(root, report):
    path = str(root / 'take.raw.mp4')
    with av.open(path) as movie:
        track = movie.streams.video[0]
        pts = sorted(float(p.pts * track.time_base) for p in movie.demux(track) if p.pts is not None)
    rings = clip.Overlay(clip.load_taps(str(root / 'taps.json'), 402), clip.RING, 3, 271, 1206, 1809)
    with av.open(path) as movie:
        track = movie.streams.video[0]
        track.thread_count = 3
        stream = movie.decode(track)
        for zero, frame in enumerate(stream):
            if sync_frame(frame):
                break
        else:
            raise ValueError('No sync stripe')
        mapping = slots(pts[zero:]) + zero
        report.update(zero=zero, start=pts[zero], frames=COUNT, fps=FPS, source_frames=mapping.tolist(),
                      repeated_source_slots=(np.flatnonzero(np.diff(mapping) == 0) + 1).tolist())
        index = zero
        for n, wanted in enumerate(mapping):
            while index < wanted:
                frame = next(stream)
                index += 1
            if abs(frame.time - pts[index]) > 1e-6:
                raise ValueError('Decoder and presentation clock disagree')
            rgb = frame.to_ndarray(format='rgb24', src_colorspace='ITU709')[-1809:]
            rings.apply(n, rgb)
            yield rgb


def render(root, dest):
    report = events(root)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        output = Path(temp) / 'take.mp4'
        cmd = ['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1206x1809',
               '-r', str(FPS), '-i', 'pipe:0', '-vf',
               'scale=720:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p',
               '-an', '-c:v', 'libx264', '-crf', '14', '-preset', 'fast', '-threads', '4',
               '-bf', '0', '-video_track_timescale', '60000', '-colorspace', 'bt709',
               '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', str(output)]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
            for image in frames(root, report):
                encoder.stdin.write(image.tobytes())
        if encoder.returncode:
            raise subprocess.CalledProcessError(encoder.returncode, cmd)
        with av.open(str(output)) as movie:
            track = movie.streams.video[0]
            if (track.width, track.height, track.average_rate, track.frames) != (720, 1080, FPS, COUNT):
                raise ValueError('Unexpected output clock or geometry')
        output.replace(dest)
    write(dest.with_suffix('.json'), report)
    print(dest, 'stalls', report['stalls'], 'repeated source slots', report['repeated_source_slots'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lang', default='en')
    parser.add_argument('--device', type=int, default=1)
    parser.add_argument('--workspace', type=Path, default=I / 'timeline',
                        help='Independent directory for the raw take and localized script')
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--motion', type=Path, help='JSON overrides keyed by cue ID, applied before warm-up')
    source.add_argument('--reuse', action='store_true', help='Re-export the last continuous take')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    base = args.workspace.resolve()
    root = base / 'raw' / args.lang / FEATURE
    if not args.reuse:
        motion = read(args.motion) if args.motion else {}
        if not isinstance(motion, dict):
            parser.error('--motion must contain a JSON object')
        record(args.lang, FEATURE, args.device, timeline=base, motion=motion)
    dest = args.output or R / 'outputs' / 'Timeline' / args.lang / (FEATURE + '.mp4')
    render(root, dest)
