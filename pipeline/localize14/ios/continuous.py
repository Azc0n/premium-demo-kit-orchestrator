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
from motion import verify_motion
from scenario import FPS, apply_timeline, scene_path, verify_pass, verify_touches

# Backward-compatible CLI default. No timing or verification depends on it.
FEATURE = 'more_upload'


def capture_plan(root):
    path = root / 'timeline.json'
    if path.exists():
        return read(path)
    # Archives from before per-take metadata have only the prepared script.
    # Require the old client log and never treat a failed new take as legacy.
    script = read(root.parents[2] / 'prep' / root.parent.name / root.name / 'ios' / 'script.json')
    if any('when' in beat['cue'] or beat['cue'].get('sends') for beat in script['beats']):
        raise ValueError('Incomplete capture. Record the scene again.')
    return dict(scene=script['feature'], frames=round(script['duration'] * FPS), region=script['region'],
                warmup=script.get('warmup', False), checks={}, beats=script['beats'], legacy=True)


def events(root):
    """Check the client actually ran the compiled timeline, including the reset."""
    plan = capture_plan(root)
    log = (root / 'autopilot.log').read_text()

    def rows(prefix):
        return [json.loads(line[len(prefix):]) for line in log.splitlines() if line.startswith(prefix)]

    if (re.search(r'^(?:warmup )?error:', log, re.M)
            or [e['aborted'] for e in rows('done ')] != [False]
            or [e['source'] for e in rows('go ')] != ['notification']):
        raise ValueError(f'Incomplete timeline, check {root}/autopilot.log and the installed build')
    motion_path = root / 'motion.json'
    motion = read(motion_path) if motion_path.is_file() else {}
    if plan['warmup']:
        if 'warmup warm-up done\n' not in log:
            raise ValueError('Warm-up did not finish')
        warm = verify_pass(plan, rows('warmup beat '), rows('warmup message '), warmup=True,
                           bottom=rows('warmup bottom '), dust=rows('warmup dust '),
                           sheet=rows('warmup sheet '), settled=rows('warmup settled '))
        if 'motionProfile' in plan:
            verify_motion({k: v for k, v in motion.items() if k in warm}, rows('warmup beat '),
                          rows('warmup motion '), warm)
    beats, receipts = rows('beat '), rows('message ')
    bottom = rows('bottom ')
    dust = rows('dust ')
    sheet, settled = rows('sheet '), rows('settled ')
    actions = verify_pass(plan, beats, receipts, bottom=bottom, dust=dust, sheet=sheet, settled=settled)
    transitions = rows('motion ')
    verify_motion({k: v for k, v in motion.items() if k in actions}, beats, transitions, actions)
    loop_geometry_matches = None
    if 'loop' in plan['checks']:
        first, last = plan['checks']['loop']
        start = re.findall(r'^geometry ' + re.escape(first) + r': (.*)$', log, re.M)
        end = re.findall(r'^geometry ' + re.escape(last) + r': (.*)$', log, re.M)
        loop_geometry_matches = len(start) == 1 and bool(end) and all(g == start[0] for g in end)
        if not loop_geometry_matches:
            raise ValueError(f'Chat did not return to its initial geometry: {start}, {end}')
    landing = re.findall(r'^file landing: (\w+) at ', log, re.M)
    if plan['checks'].get('attachments') and landing != ['aligned'] * len(plan['checks']['attachments']):
        raise ValueError(f'Native file transition did not align with the message cell: {landing}')
    captions = [spec['selection'] for spec in plan['checks'].get('attachments', []) if 'prepareCaptionAt' in spec]
    for prefix in ('warmup ', '') if plan['warmup'] else ('',):
        if re.findall('^' + prefix + r'attachment caption handed to (.+)$', log, re.M) != captions:
            raise ValueError('The picker did not transfer the prepared caption to the expected send')
    taps = read(root / 'taps.json')['taps']
    verify_touches(actions, beats, taps)
    stalls = [{'before': float(t), 'ms': float(ms)}
              for ms, t in re.findall(r'^stall: ([\d.]+) ms before (-?[\d.]+)', log, re.M)
              if 0 <= float(t) < plan['frames'] / FPS]
    report = dict(scene=plan['scene'], frames=plan['frames'], region=plan['region'],
                beats=[{k: beat[k] for k in ('cue', 'scheduled', 'actual', 'motionDuration')
                        if k in beat} for beat in beats],
                messages=receipts, bottom=bottom, dust=dust, motion=motion, transitions=transitions,
                loop_geometry_matches=loop_geometry_matches, file_landing=landing,
                settled=settled, sheet=sheet, taps=taps, stalls=stalls)
    if 'motionProfile' in plan:
        report['motionProfile'] = plan['motionProfile']
    return report


def slots(times, count):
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


def sync_frame(frame, region):
    # Same off-crop magenta/cyan signal as finish.normalized, without
    # per-scene resampling, overlays, patch frames or a reconstructed seam.
    if frame.time < .33:
        return False
    if frame.format.name != 'yuv420p':
        raise ValueError('Expected yuv420p simulator frames')
    # The client places its 64 x 12 pt signal at x=8, 4 pt from the
    # edge opposite the crop. Chroma planes have half the resolution.
    scale = frame.width / clip.DEFAULT_SCREEN_W_PT / 2
    y = 0 if region == 'bottom' else frame.height // 2 - round(20 * scale)
    u, v = [np.frombuffer(p, dtype=np.uint8).reshape((-1, p.line_size))[
        y + round(6 * scale):y + round(14 * scale), round(16 * scale):round(64 * scale)].mean()
        for p in frame.planes[1:]]
    return (u > 172 and v > 179) or (145 < u < 165 and v < 26)


def frames(root, report):
    path = str(root / 'take.raw.mp4')
    with av.open(path) as movie:
        track = movie.streams.video[0]
        pts = sorted(float(p.pts * track.time_base) for p in movie.demux(track) if p.pts is not None)
        width = read(root / 'taps.json')['screen_width_pt']
        geo = clip.resolve_geometry(track, report['region'], width)
    x, y, w, h = geo.crop
    rings = clip.Overlay(clip.load_taps(str(root / 'taps.json'), width), clip.RING,
                         geo.px_per_pt, geo.window_y0_pt, w, h)
    with av.open(path) as movie:
        track = movie.streams.video[0]
        track.thread_count = 3
        stream = movie.decode(track)
        for zero, frame in enumerate(stream):
            if sync_frame(frame, report['region']):
                break
        else:
            raise ValueError('No sync stripe')
        mapping = slots(pts[zero:], report['frames']) + zero
        report.update(zero=zero, start=pts[zero], fps=FPS, source_frames=mapping.tolist(),
                      repeated_source_slots=(np.flatnonzero(np.diff(mapping) == 0) + 1).tolist())
        index = zero
        for n, wanted in enumerate(mapping):
            while index < wanted:
                frame = next(stream)
                index += 1
            if abs(frame.time - pts[index]) > 1e-6:
                raise ValueError('Decoder and presentation clock disagree')
            rgb = frame.to_ndarray(format='rgb24', src_colorspace='ITU709')[y:y+h, x:x+w]
            rings.apply(n, rgb)
            yield rgb


def render(root, dest):
    report = events(root)
    with av.open(str(root / 'take.raw.mp4')) as movie:
        track = movie.streams.video[0]
        width = track.width
        report['capture_codec'] = track.codec_context.name
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        output = Path(temp) / 'take.mp4'
        cmd = ['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{width}x{width * 3 // 2}',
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
            if (track.width, track.height, track.average_rate, track.frames) != (720, 1080, FPS, report['frames']):
                raise ValueError('Unexpected output clock or geometry')
        output.replace(dest)
    write(dest.with_suffix('.json'), report)
    print(dest, 'stalls', report['stalls'], 'repeated source slots', report['repeated_source_slots'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scene', default=FEATURE, help='Catalog key including any take suffix')
    parser.add_argument('--lang', default='en')
    parser.add_argument('--device', type=int, default=1)
    parser.add_argument('--motion-profile', help='Shared motion profile, for example expressive')
    parser.add_argument('--capture-codec', choices=('h264', 'hevc'), help='Raw simulator capture only. Default h264')
    parser.add_argument('--workspace', type=Path, default=I / 'timeline',
                        help='Independent directory for the raw take and localized script')
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--motion', type=Path, help='JSON overrides keyed by cue ID, applied before warm-up')
    source.add_argument('--reuse', action='store_true', help='Re-export the last continuous take')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.reuse and (args.capture_codec or args.motion_profile):
        parser.error('Codec and profile changes require a new recording')
    base = args.workspace.resolve()
    scene_path(args.scene)
    if args.scene not in read(P / 'catalog.json'):
        parser.error('unknown catalog scene')
    root = base / 'raw' / args.lang / args.scene
    if not args.reuse:
        motion = read(args.motion) if args.motion else None
        if args.motion and not isinstance(motion, dict):
            parser.error('--motion must contain a JSON object')
        record(args.lang, args.scene, args.device, timeline=base, motion=motion,
               motion_profile=args.motion_profile, capture_codec=args.capture_codec or 'h264')
    dest = args.output or R / 'outputs' / 'Timeline' / args.lang / (args.scene + '.mp4')
    render(root, dest)
