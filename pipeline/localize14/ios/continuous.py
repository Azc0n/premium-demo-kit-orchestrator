"""Opt-in single-pass iOS capture. The localized client owns all UI motion."""
import argparse
import csv
import json
from itertools import chain
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import av
import cv2 as cv
import numpy as np

from native import I, P, R, calibrated, locate, record, read, write
import finish_clip as clip
import judder
from capture_queue import active_device, reserve
from capture_art import artwork, RENDERERS, screen_flips
from capture_clock import CaptureMiss, select_frames, slots, sync_phase
from loop_check import inspect_loop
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
    if any('when' in beat['cue'] or beat['cue'].get('sends') or 'stickerFlight' in beat.get('params', {})
           for beat in script['beats']):
        raise ValueError('Incomplete capture. Record the scene again.')
    return dict(scene=script['feature'], frames=round(script['duration'] * FPS), region=script['region'],
                warmup=script.get('warmup', False), checks={}, beats=script['beats'], legacy=True)


def log_rows(log, prefix):
    # The inline-media loader logs "message grid: ... frames ready" during
    # warm-up. Keep rejecting malformed receipts in both passes.
    return [json.loads(line[len(prefix):]) for line in log.splitlines()
            if line.startswith(prefix) and not line.startswith(('message grid:', 'warmup message grid:'))]


def list_scroll_intervals(log):
    """Only live ListView movements have a duration. Ignore inset adjustments and rehearsals."""
    events = re.findall(r'^command itemListScroll: (?:by \S+|from \S+ to \S+) over ([\d.]+) s'
                        r'(?: bezier \[[^\n]*\])? at ([\d.]+)$', log, re.M)
    return [(float(start), float(duration)) for duration, start in events]


def chat_sticker_window(log, beats):
    """Use actual render-server playback while the pushed chat is visible."""
    enter, = [b['actual'] for b in beats if b.get('name') == 'playSticker']
    leave, = [b['actual'] for b in beats if b.get('name') == 'pop']
    attached = re.findall(r'^playSticker renderServer: attached at ([\d.]+)$', log, re.M)
    if not attached or not enter - .002 <= float(attached[0]) < leave:
        raise CaptureMiss('The preloaded chat sticker did not start before leaving the group')
    return [float(attached[0]), leave]


def check_folder_reorder(log, plan, taps):
    """Verify both real reorder operations and the two sampled contacts."""
    expected = ['archiveFly: prepared 3 cards in ', 'archiveFly: 3 rows, one transaction, ',
                'tabs drop saved true', 'tabs drop saved true', 'archiveList: 3 rows in one strip, ',
                'archiveList: restored 3 rows in one transaction', 'archiveList: aligned true']
    markers = '|'.join(map(re.escape, dict.fromkeys(expected + ['page slide to ', 'archiveFly: restored ', 'unarchiveFly: '])))
    for prefix in ('warmup ', '') if plan['warmup'] else ('',):
        if re.findall('^' + prefix + '(' + markers + ')', log, re.M) != expected:
            raise CaptureMiss(f'Expected two reorders on the same page before the archive return during {prefix or "recording"}')
        rise = re.findall('^' + prefix + r'archiveFly: 3 rows, one transaction, rise ([\d.]+) pt', log, re.M)
        travel = re.findall('^' + prefix + r'archiveList: 3 rows in one strip, travel (\d+) pt', log, re.M)
        if len(rise) != 1 or len(travel) != 1 or abs(float(rise[0]) - int(travel[0])) > 1:
            raise CaptureMiss('The list did not return by the original distance')
        orders = [ids.split(',') for ids in re.findall('^' + prefix + r'tabs drop: ids (.+)$', log, re.M)]
        # HorizontalTabsComponent represents All by Int32.min.
        if (len(orders) != 2 or len(orders[1]) < 2 or orders[1][0] != str(-2**31)
                or orders[0] != orders[1][:2][::-1] + orders[1][2:]):
            raise CaptureMiss(f'The All folder did not swap and return: {orders}')

    durations = [b['dragDuration'] for b in plan['beats'] if b.get('dragRing')]
    if len(taps) != 2 or len(durations) != 2:
        raise ValueError('Expected an outward and a return folder gesture')
    lifts = []
    for tap, duration, direction in zip(taps, durations, (1, -1)):
        path = tap.get('path', [])
        if (tap.get('kind') != 'drag' or abs(tap.get('duration', -1) - duration) > .00051
                or len(path) != round(duration * FPS) + 1 or (path[-1][0] - path[0][0]) * direction <= 0):
            raise ValueError('The folder gesture does not match the client animation')
        lifts.append(round(path[0][1] - min(y for x, y in path), 1))
    if min(lifts) <= 0 or abs(taps[0]['x'] - taps[1]['to'][0]) > 1:
        raise CaptureMiss('The All tab did not lift or return to its original position')
    return dict(archived=3, restored=3, orders=orders, lift_pt=lifts)


def check_voice_chat(log, beats, messages, frames):
    """All three taps use the same selector. Check the actual message under each one."""
    ids = [m['ids'][0].rsplit(':', 1)[-1] for m in messages if m['event'] in ('received', 'confirmed')]
    taps = [b for b in beats if b['action'] == 'tap']
    if len(ids) != 3 or [b.get('kind') for b in taps] != ['transcribe button id=' + i for i in ids]:
        raise ValueError('Transcription did not target the voice, video and confirmed reply in order')
    reactions = re.findall(r'^command addReaction 👍 from .+ on (\d+): stored ', log, re.M)
    if reactions != [ids[-1]]:
        raise ValueError('The thumbs-up must land on the outgoing voice')
    hints = re.findall(r'^voiceTranscriptionHint live button from \(([\d.]+), ([\d.]+)\) for ([\d.]+) s$', log, re.M)
    start, = [b['actual'] for b in beats if b.get('name') == 'voiceTranscriptionHint']
    presses = re.findall(r'^pressControl: transcribe button id=(\d+)$', log, re.M)
    if len(hints) != 1 or presses != ids:
        raise CaptureMiss('Missing live button emphasis or press feedback')
    x, y, duration = map(float, hints[0])
    if (round(duration * FPS) != 45 or max(abs(x - taps[0]['x']), abs(y - taps[0]['y'])) > 1
            or start + duration > taps[0]['actual']):
        raise CaptureMiss('The live hint must settle on the first transcription button before the tap')
    # A full TGS loop must already be running when the visible pass starts.
    tables = re.findall(r'^playSticker renderServer: (\d+) frames, a table of (\d+) clip frames,', log, re.M)
    attached = re.findall(r'^playSticker renderServer: attached at (-?[\d.]+)$', log, re.M)
    if (len(tables) != 1 or int(tables[0][1]) != frames or int(tables[0][0]) <= 0 or frames % int(tables[0][0])
            or not attached or float(attached[0]) > 0):
        raise CaptureMiss('Expected preloaded whole sticker loops before the opening frame')
    return dict(transcribed=ids, pressed=presses, hint=[start, start + duration], sticker_frames=int(tables[0][0]))


def check_wallpaper_chat(log, beats, receipts):
    """Require the confirmed wallpaper before the reply in the recorded pass."""
    def rows(label):
        match = re.search(r'^geometry ' + label + r': (.+)$', log, re.M)
        if not match:
            raise CaptureMiss(f'Missing wallpaper layout at {label}')
        return {key: int(y) for key, y in re.findall(r'msg(\d+)=-?\d+,(-?\d+),', match[1])}

    times = {b['cue']: b['actual'] for b in beats}
    initial = rows('t0')
    before, after = rows('card'), rows('heart')
    replies = [e['ids'][0].split(':')[-1] for e in receipts if e['event'] == 'received' and e['cue'] == 'reply']
    effects = re.findall(r'^command playEmojiEffect .*: prerendered at [\d.]+, message (\d+),', log, re.M)
    if len(replies) != 1 or effects != replies:
        raise CaptureMiss('The preloaded fire effect must follow the incoming heart')
    if not initial:
        raise CaptureMiss('Missing initial sticker in wallpaper chat')
    sticker = max(initial, key=initial.get)
    service = set(before) - set(initial)
    if len(service) != 1 or replies[0] in before:
        raise CaptureMiss('Expected just the wallpaper confirmation before the reply')
    card, = service
    if not (sticker in before and before[sticker] < before[card]
            and {sticker, card, replies[0]} <= after.keys()
            and after[sticker] < after[card] < after[replies[0]]
            and after[card] < before[card]):
        raise CaptureMiss('Wallpaper confirmation, sticker and heart out of order')
    return dict(photo_frame=round(times['paris'] * FPS) - 6, card=card, reply=replies[0],
                card_y=[before[card], after[card]])


def check_checklist(log, plan):
    """Match the localized task order, client writes and native service IDs."""
    tasks = [(b['cue']['id'], b['task']) for b in plan['beats'] if 'task' in b]
    expected = [(t['item'], t['member']) for _, t in tasks]
    fields = ['todo.title'] + [f'todo.item[{i}]' for i in range(len(tasks))]
    for prefix in ('warmup ', '') if plan['warmup'] else ('',):
        beats = log_rows(log, prefix + 'beat ')
        typed = [b for b in beats if b['action'] == 'type']
        if ([b['target'] for b in typed] != fields or any(not b.get('text') for b in typed)
                or any(b.get('name') == 'freezeHistory' for b in beats)):
            raise ValueError('Expected a live checklist with a title and all tasks in order')
        # Rehearsal populates the emoji cache. Every attachment must be drawn
        # on insertion during capture, before the first glyph is animated.
        if not prefix and any(b.get('emoji') != 1 or b.get('emojiDrawn') != 1 for b in typed[1:]):
            raise CaptureMiss('Checklist emoji missing at the start of typing')
        writes = re.findall('^' + prefix + r'command remoteTodoCompletion: task (\d+) by (.+?) -> service (\d+) ', log, re.M)
        if [(int(n), name) for n, name, _ in writes] != expected:
            raise ValueError('Wrong checklist completion order or member')
        messages = log_rows(log, prefix + 'message ')
        services = [e for e in messages if e['event'] == 'received']
        if [(e['cue'], e['ids'][0].split(':')[-1]) for e in services] != [
                (key, write[2]) for (key, _), write in zip(tasks, writes)]:
            raise ValueError('Checklist service message does not match the stored completion')
        removed = [e['ids'] for e in messages if e['event'] == 'removed']
        if len(removed) != 1 or len(removed[0]) != len(tasks) + 1:
            raise ValueError('Expected one deletion for the checklist and its service messages')
    return dict(emoji_drawn=sum(b['emojiDrawn'] for b in typed[1:]), removed=len(removed[0]),
                completions=[dict(**task, cue=cue, at=e['at']) for (cue, task), e in zip(tasks, services)])


def check_saved_tags(log, plan):
    """Verify one strip movement and both real list swaps in each pass."""
    spec = plan['checks']['savedTags']
    if not plan['warmup']:
        raise ValueError('Saved tags needs a rehearsal without tagging')
    chip = spec['chip']
    graph = {b['cue']['id']: b for b in plan.get('beats', [])}
    flight = graph.get('apply', {}).get('reactionFlightFrames')
    native = graph.get('prepareOn', {}).get('name') == 'observeTagFilter'
    if flight:
        stage, = [r for r in log_rows(log, 'stage ') if r['cue'] == 'apply']
        required = {'reactionFlight', 'reactionGlyph', 'reactionBarTravel', 'position.y'}
        if (not required.issubset(stage['properties'])
                or abs(stage['longest'] * FPS - flight) > .01):
            raise ValueError('The live reaction did not fly with its directed dismissal')
    for warmup in (True, False):
        prefix = 'warmup ' if warmup else ''
        rows = log_rows(log, prefix + 'beat ')
        cues = {b['cue']: b for b in rows}
        picks = [b['target'] for b in rows if b.get('target', '').startswith('reactions.item:')]
        if picks != ([] if warmup else ['reactions.item:' + chip]):
            raise ValueError('Unexpected saved tag or a tag applied during warm-up')
        strip, = [b for b in rows if b['action'] == 'scroll']
        if (strip.get('toItem') != spec['scrollTo'] or abs(strip['to'] - strip['from']) <= .5
                or strip['actual'] + strip['duration'] > cues['prepareOn']['actual'] + .002):
            raise ValueError('Tag strip did not settle before the first filter')
        prepared = re.findall('^' + prefix + r'command tagFilterCrossfade at [\d.]+: .*?, chip '
                              + re.escape(chip) + r' at x (-?\d+),', log, re.M)
        if flight:
            if len(re.findall('^' + prefix + r'tagFilterPlaceholder$', log, re.M)) != 2:
                raise ValueError('Expected two search label transitions')
        if native:
            if prepared or 'tagFilterReveal at ' in log:
                raise ValueError('A custom overlay was armed for a native tag filter')
            prepared = re.findall('^' + prefix + 'observeTagFilter chip ' + re.escape(chip)
                                  + r' at x (-?\d+)$', log, re.M)
            changes = re.findall('^' + prefix + r'nativeTagFilter (on|off) at ([\d.]+) rows (\d+)$', log, re.M)
            if [r[0] for r in changes] != ['on', 'off']:
                raise ValueError('Expected two native tag filter transactions')
            stages = {r['cue']: r for r in log_rows(log, prefix + 'stage ')}
            swaps = []
            for (state, start, count), anchor in zip(changes, prepared):
                stage = stages['filter' + state.title()]
                if not int(count) or not any(k.startswith('list.') for k in stage['properties']):
                    raise ValueError('Missing live tag filter rows or animations')
                swaps.append((float(start), round(stage['longest'] * FPS), anchor))
        elif flight:
            # Previously recorded timelines carry reveal receipts.
            reveals = re.findall('^' + prefix + r'tagFilterReveal at ([\d.]+) (on|off) over (\d+) frames, '
                                 r'hold (\d+) about \(([\d.]+), [\d.]+\) pinned (true|false)$', log, re.M)
            if [r[1] for r in reveals] != ['on', 'off']:
                raise ValueError('Expected the saved tag reveal and its reverse')
            swaps = []
            for start, state, frames, hold, anchor, pinned in reveals:
                wanted = graph['prepare' + state.title()].get('tagReveal')
                if (wanted != dict(frames=int(frames), reverse=state == 'off', hold=int(hold))
                        or not warmup and pinned != 'true'):
                    raise ValueError('Saved filter timing or fixed message changed')
                swaps.append((float(start) + int(hold) / FPS, frames, anchor))
        else:
            # Previously recorded timelines use the original zoom transition.
            swaps = re.findall('^' + prefix + r'tagFilterCrossfade at ([\d.]+) .*?grows from .*? over (\d+) frames, '
                               r'.*? about \(([\d.]+),', log, re.M)
        if len(prepared) != 2 or len(swaps) != 2:
            raise ValueError('Missing anchored saved tag filter transition')
        results = []
        for suffix, x, (start, frames, anchor) in zip(('On', 'Off'), prepared, swaps):
            tap = cues['filter' + suffix]
            boundary = cues['prepareOff' if suffix == 'On' else 'return']['actual']
            if (tap['target'] != 'searchTags.item:' + chip or abs(tap['x'] - float(x)) > 1
                    or abs(float(anchor) - tap['x']) > 1
                    or tap['actual'] - cues['prepare' + suffix]['actual'] < .20
                    or not tap['actual'] <= float(start) < float(start) + int(frames) / FPS < boundary):
                raise ValueError('Saved tag filter transition out of sync with its chip')
            results.append(dict(selected=suffix == 'On', tap=tap['actual'], start=float(start),
                                anchor_x=float(anchor), frames=int(frames)))
    report = dict(chip=chip, scroll_pt=strip['to'] - strip['from'], filters=results)
    if flight:
        report['flight_frames'] = flight
        if native:
            report['transition'] = 'ListView.AnimateFullTransition'
        else:
            report['pinned_last_message'] = True
    return report


def check_article(log, plan):
    """Verify what appeared in the editor, including the measured scroll destination."""
    spec = plan['checks']['article']
    if not plan['warmup']:
        raise ValueError('Rehearse the editor to measure its document')
    details = {}
    for prefix in ('warmup ', ''):
        def find(pattern):
            return re.findall('^' + prefix + pattern, log, re.M)

        def one(pattern):
            matches = find(pattern)
            if len(matches) != 1:
                raise ValueError(f'Expected one {prefix}{pattern} in the article')
            return matches[0]

        one(r'(?:command effectBurst at |effectBurst: direct TGS )')
        one(r'command effectBurst: released')
        one(r'richEditor photo flight: from ')
        one(r'richEditor photo landed')
        frames, reveal = one(r'richEditor table reveal: (\d+) frames at ([\d.]+)')
        one(r'command richEditorSend$')
        if find(r'command richEditorFocus (\w+)') != ['titleEnd', 'end', 'end']:
            raise ValueError('Missing title or insertion point in article')
        if len(find(r'command richEditorReveal \[')) != 3:
            raise ValueError('Missing paragraphs in article')
        start, stop, source = one(r'command richEditorScroll ([\d.]+)-([\d.]+): .+ \((\w+); .*render server true$')
        done, offset, end = one(r'richEditorScroll: done at ([\d.]+), offset (-?\d+), document end (-?\d+)')
        rows = log_rows(log, prefix + 'beat ')
        beats = {b['cue']: b['actual'] for b in rows}
        send_hold = 0
        if 'headingFrames' in spec:
            holds = {b['cue']: b.get('motionDuration', 0) for b in rows if b['action'] == 'tap'}
            pressed = find(r'control press (\w+)$')
            if (pressed != ['expand', 'format', 'heading', 'photo', 'table', 'send']
                    or pressed != list(holds) or min(holds.values()) < .09):
                raise ValueError('Missing or too short article control press')
            send_hold = holds['send']
            count, runs, when = one(r'richEditor heading: (\d+) frames, (\d+) runs at ([\d.]+)$')
            if (int(count) != spec['headingFrames'] or int(runs) < 1
                    or float(when) < beats['heading'] + holds['heading'] - .01
                    or float(when) + int(count) / FPS > beats['photo']):
                raise ValueError('Missing or mistimed article heading transition')
            details = dict(heading_start=float(when), heading_frames=int(count),
                           heading_runs=int(runs), control_holds=holds)
        bottom = log_rows(log, prefix + 'bottom ')
        if len(bottom) != 2 or bottom[0]['id'] != bottom[1]['id']:
            raise ValueError('Did not return to the original channel post')
        if int(frames) != spec['tableFrames'] or not beats['table'] <= float(reveal) < beats['sights']:
            raise ValueError('Missing native table animation on toolbar tap')
        if (abs(float(start) - beats['scroll']) > .08 or abs(float(stop) - float(done)) > .08
                or float(done) > beats['send'] or abs(beats['publish'] - beats['send'] - send_hold) > (.04 if send_hold else .003)):
            raise ValueError('Editor scroll and Send are out of sync')
        if not prefix and (source != 'measured' or abs(int(offset) - int(end)) > 1):
            raise ValueError('Recording missed the measured end of the article')
    return dict(scroll_start=float(start), scroll_end=float(done), offset_pt=int(offset),
                table_start=float(reveal), table_frames=int(frames), returned_to_post=True, **details)


def check_keyboard_image(log, plan):
    image = plan['checks'].get('keyboardImage')
    if not image:
        return
    for prefix in ('warmup ', '') if plan['warmup'] else ('',):
        frames = re.findall(r'^' + prefix + r'keyboardInCrop: \(([^)]+)\)', log, re.M)
        if len(frames) != 1 or re.search(r'^' + prefix + r'command (openKeyboard|keyboardSlide)', log, re.M):
            raise ValueError('Missing or conflicting keyboard image')
        x, y, width, height = map(float, frames[0].split(','))
        if (x, y, width) != (0, image['top'], image['width']) or not y < width * 1.5 <= y + height:
            raise ValueError('Keyboard image does not fill the bottom of the crop')


def blocked_screenshot(log, plan):
    """The chat reset must be fully covered by the live, redacted preview."""
    for prefix in ('warmup ', '') if plan['warmup'] else ('',):
        events = log_rows(log, prefix + 'blockedScreenshot ')
        if [e['state'] for e in events] != ['redacted', 'restored']:
            raise ValueError('Missing blocked screenshot transition')
        menu = re.findall('^' + prefix + r'removeRestrictedItems: (.+)$', log, re.M)
        if (len(menu) != 2 or not menu[0].startswith('4 rows to the dust ') or
                'menu id set' not in menu[0] or menu[1] != 'collapsed+footer in place'):
            raise ValueError('Expected four restricted actions to dissolve in place')
        beats = {b['cue']: b['actual'] for b in log_rows(log, prefix + 'beat ')}
        waves = re.findall('^' + prefix + r'sharingNotice wave\+glint ([0-9.]+) s at ([0-9.]+)$', log, re.M)
        if len(waves) != 1:
            raise ValueError('Missing sharing notice emphasis')
        duration, at = map(float, waves[0])
        if not (beats['confirm'] < at and .5 <= duration <= 2 and at + duration <= beats['menu'] + .25):
            raise CaptureMiss('Sharing notice emphasis overlaps the context menu')
        start, end = (e['at'] for e in events)
        reveal = beats['showMessages']
        if not (beats['hideMessages'] < start <= beats['resetNoForwards'] < reveal
                and start + .5 <= reveal < end <= plan['frames'] / FPS):
            raise CaptureMiss('Chat reset or screenshot animation outside its window')
    return dict(redacted=start, reveal=reveal, restored=end, checked_frames=0,
                notice_wave=dict(at=at, duration=duration))


def check_redacted_frame(rgb, card, frame):
    # For this pink wallpaper the photos, dinosaur and service message all
    # introduce strong edges or green pixels in the centre of the empty chat.
    if not card['redacted'] <= frame / FPS < card['reveal']:
        return
    h, w = rgb.shape[:2]
    body = rgb[round(h*.38):round(h*.84):3, round(w*.20):round(w*.80):3].astype(np.int16)
    edges = np.abs(np.diff(body[:, :, 1], axis=1)) > 40
    title = rgb[round(h*.10):round(h*.20):2, w//12:-w//12:2]
    if ((body[:, :, 1] > body[:, :, 0] + 8).mean() > .001 or edges.mean() > .006
            or not .005 < (title.min(axis=2) > 180).mean() < .35
            or np.median(title[:, :, 1]) > 120):
        raise ValueError(f'Obscured title or exposed chat in screenshot at frame {frame}')
    card['checked_frames'] += 1


def check_previews(log, plan):
    """Associate real preview starts with the taps that requested them."""
    names = plan['checks'].get('effectPreviews', [])
    for prefix in ('warmup ', '') if plan['warmup'] else ('',):
        events = log_rows(log, prefix + 'previewEffect ')
        if not names:
            return []
        taps = {b['cue']: b['actual'] for b in log_rows(log, prefix + 'beat ') if b.get('action') == 'tap'}
        if len(events) != len(names):
            raise ValueError('Missing or duplicate effect preview')
        for key, event in zip(names, events):
            if key not in taps or not -.001 <= event['at'] - taps[key] <= .4:
                raise ValueError(f'Late or unexpected preview for {key}')
            if not prefix and (event['frames'] <= 0 or event['fps'] != FPS):
                raise ValueError(f'Uncached or low-rate preview for {key}')
            event['id'] = key
    return events


def check_emoji_landings(log, plan):
    """Bind each handoff to the tap that inserted its live attachment."""
    expected = plan['checks'].get('inlineEmoji')
    if not expected:
        return []
    for prefix in ('warmup ', '') if plan['warmup'] else ('',):
        landings = log_rows(log, prefix + 'emojiLanding ')
        taps = {b['cue']: b['actual'] for b in log_rows(log, prefix + 'beat ') if b['action'] == 'tap'}
        if len(landings) != len(expected):
            raise ValueError('Missing or duplicated inline emoji landing')
        for key, event in zip(expected, landings):
            if (key not in taps or not 0 < event['at'] - taps[key] <= .5
                    or not 0 <= event['errorPt'] <= 1):
                raise CaptureMiss(f'Inline emoji missed its attachment at {key}')
            event['cue'] = key
    return landings


def check_history_slides(log, plan, beats):
    """The chat model may already be reset while its old snapshot is moving."""
    durations = {b['cue']['id']: b['slideDuration'] for b in plan['beats'] if 'slideDuration' in b}
    slides = [b for b in beats if b['cue'] in durations]
    if not slides:
        return []
    delays = re.findall(r'^command slideReset: .*?the slide starts ([0-9]+(?:\.[0-9]+)?) ms after the command',
                        log, re.M)
    if len(delays) != len(slides):
        raise CaptureMiss('Missing or duplicated history slide start')
    results = []
    for beat, delay in zip(slides, delays):
        cue = beat['cue']
        # OfflineDemoScriptRunner removes the outgoing snapshot 20 ms after
        # the animation. The receipt already includes the asynchronous delete.
        end = beat['actual'] + float(delay) / 1000 + durations[cue] + .02
        if end > plan['frames'] / FPS + .001:
            raise CaptureMiss(f'History slide {cue} did not finish inside the recording')
        results.append(dict(cue=cue, delay_ms=float(delay), end=round(end, 3)))
    return results


def check_keyboard_return(plan, beats, notices):
    """Keep cleanup scheduled after the return out of UIKit's animation."""
    keyboard = plan['checks']['keyboard']
    actual = {b['cue']: b['actual'] for b in beats}
    back = actual[keyboard['return']]
    ends = [e['at'] + e['duration'] for e in notices
            if 0 <= e['at'] - back < .5 and e['top'] == keyboard['top'] and e['duration'] > 0]
    if not ends:
        raise ValueError('Missing iOS keyboard return. Check the simulator software keyboard.')
    for action in plan['beats']:
        cue = action['cue']
        if (action.get('nativeDust') and cue.get('after') == keyboard['return']
                and cue['id'] in actual and actual[cue['id']] < max(ends)):
            raise CaptureMiss('Message deletion started during the keyboard return')
    return max(ends)


def events(root):
    """Check the client actually ran the compiled timeline, including the reset."""
    plan = capture_plan(root)
    log = (root / 'autopilot.log').read_text()

    def rows(prefix):
        return log_rows(log, prefix)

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
                           sheet=rows('warmup sheet '), settled=rows('warmup settled '),
                           playback=rows('warmup playback '), typing=rows('warmup typing '))
        if 'motionProfile' in plan:
            verify_motion({k: v for k, v in motion.items() if k in warm}, rows('warmup beat '),
                          rows('warmup motion '), warm)
    beats, receipts = rows('beat '), rows('message ')
    bottom = rows('bottom ')
    dust = rows('dust ')
    sheet, settled = rows('sheet '), rows('settled ')
    playback = rows('playback ')
    typing = rows('typing ')
    actions = verify_pass(plan, beats, receipts, bottom=bottom, dust=dust, sheet=sheet,
                          settled=settled, playback=playback, typing=typing)
    transitions = rows('motion ')
    verify_motion({k: v for k, v in motion.items() if k in actions}, beats, transitions, actions)
    loop_geometry_matches = None
    keyboard = plan['checks'].get('keyboard')
    check_keyboard_image(log, plan)
    previews = check_previews(log, plan)
    if keyboard:
        for prefix in (['warmup ', ''] if plan['warmup'] else ['']):
            start = re.escape(plan['checks']['loop'][0])
            positions = re.findall(r'^' + prefix + r'geometry ' + start + r': .*composer=(\d+)', log, re.M)
            if (len(positions) != 1 or int(positions[0]) > keyboard['maxComposerY']
                    or not re.search(r'^' + prefix + r'command openKeyboard at ', log, re.M)
                    or re.search(r'^' + prefix + r'(keyboardInCrop:|command keyboardSlide)', log, re.M)):
                raise ValueError('Live keyboard missing or composer outside the crop. Check the simulator software keyboard.')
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
                beats=[{k: beat[k] for k in ('cue', 'action', 'scheduled', 'actual', 'motionDuration', 'rollIn', 'glyph', 'stagger')
                        if k in beat} for beat in beats],
                messages=receipts, bottom=bottom, dust=dust, motion=motion, transitions=transitions,
                loop_geometry_matches=loop_geometry_matches, file_landing=landing,
                settled=settled, sheet=sheet, taps=taps, stalls=stalls, playback=playback, previews=previews,
                system_keyboard=bool(keyboard), keyboard_image=plan['checks'].get('keyboardImage'), typing=typing)
    if 'motionProfile' in plan:
        report['motionProfile'] = plan['motionProfile']
    if plan.get('directed'):
        if plan['checks'].get('directCapture'):
            report['direct_capture'] = True
        # A controller can need preparation before its first visible update.
        # Only the ring moves. Keep the actual touch time for the capture clock.
        for beat in beats:
            delay = actions[beat['cue']]['cue'].get('ringDelayFrames')
            if delay is None:
                continue
            if actions[beat['cue']].get('dragRing'):
                matches = [i for i, t in enumerate(taps) if t.get('kind') == 'drag' and t.get('path')
                           and t['t'] == beat['actual']]
            else:
                matches = [i for i, t in enumerate(taps) if beat['action'] == 'tap' and t.get('kind') == 'tap'
                           and (t['t'], t['x'], t['y']) == (beat['actual'], beat.get('x'), beat.get('y'))]
            if len(matches) != 1 or type(delay) is not int or delay < 0:
                raise ValueError(f'Invalid tap ring delay for {beat["cue"]}')
            report.setdefault('ring_delays', {})[str(matches[0])] = delay
        # A picker press starts a native burst. Its message and particles
        # can reach the recorder in different commits of one display tick.
        started = None
        for beat in beats:
            if (str(beat.get('target', '')).startswith('reactions.tile:')
                    or beat.get('name') == 'addReaction'):
                started = beat['actual']
            elif beat.get('name') == 'fadeReactionEffects' and started is not None:
                report.setdefault('reaction_windows', []).append([started, beat['actual']])
                started = None
        # The group sticker and the menu can commit separately within one
        # display interval. Only sample frames from this continuous capture.
        if plan['scene'] == 'translations' and any(b.get('name') == 'playSticker' for b in beats):
            report['sticker_windows'] = [chat_sticker_window(log, beats)]
        if plan['checks'].get('folderReorder'):
            report['folder_reorder'] = check_folder_reorder(log, plan, taps)
            report['motion_windows'] = [[0, plan['frames'] / FPS]]
        if plan['checks'].get('wallpaperGallery'):
            report['wallpaper'] = check_wallpaper_chat(log, beats, receipts)
            # Sample complete frames across the modal transitions and the
            # upload. The sticker and sheet commit on independent clocks.
            times = {b['cue']: b['actual'] for b in beats}
            report['motion_windows'] = [[0, plan['frames'] / FPS]]
            report['sticker_windows'] = [[0, times['profile']], [times['wallpaper'], times['photos']],
                                         [times['upload'], plan['frames'] / FPS]]
        if plan['scene'] == 'voice_to_text':
            report['voice_chat'] = check_voice_chat(log, beats, receipts, plan['frames'])
            report['sticker_windows'] = [[0, plan['frames'] / FPS]]
    slides = check_history_slides(log, plan, beats)
    if slides:
        report['history_slides'] = slides
    report['artwork'] = artwork(actions, beats)
    if 'wallpaper' in report and report['artwork']:
        raise ValueError('Wallpaper transitions must be recorded in the client')
    if report['artwork'] and report['artwork']['name'] == 'folderTags':
        geometry, = rows('folderTagsGeometry ')
        report['folder_tags'] = geometry['folderTags']
    if 'stickerFlight' in plan['checks']:
        from sticker_flight import verify
        report['sticker_flight'] = verify(plan['checks']['stickerFlight'], log, plan['warmup'], actions, beats, FPS)
    if any('task' in b for b in plan['beats']):
        checklist = report['checklist'] = check_checklist(log, plan)
        # A new row and its emoji can commit separately within a display
        # tick. Use the same whole-frame selection as the article reflow
        # while the native rows move, anchored to the actual insertions.
        for b in beats:
            if b['action'] == 'type' and b['target'].startswith('todo.item['):
                report['transitions'].append(dict(id=b['cue'], part='reflow', at=b['actual'], duration=.4))
        for task in checklist['completions']:
            report['transitions'].append(dict(id=task['cue'], part='reflow', at=task['at'], duration=.4))
    if 'savedTags' in plan['checks']:
        report['saved_tags'] = check_saved_tags(log, plan)
    if 'article' in plan['checks']:
        article = report['article'] = check_article(log, plan)
        if 'heading_frames' in article:
            report['transitions'].append(dict(id='heading', part='reflow', at=article['heading_start'],
                                               duration=article['heading_frames'] / FPS))
            # Opening the editor, showing its menu and closing the editor
            # each start on release. Bound sampling to the next 400 ms.
            report['editor_windows'] = []
            for beat in beats:
                if beat['cue'] in ('expand', 'format', 'send'):
                    release = beat['actual'] + article['control_holds'][beat['cue']]
                    report['editor_windows'].append([release, release + .4])
        # Feed the editor's actual server animation into the same clock as
        # native list scrolls. A command has no synthetic drag duration.
        report['transitions'].append(dict(id='scroll', part='scroll', at=article['scroll_start'],
                                           duration=article['scroll_end'] - article['scroll_start']))
    if 'loopRegions' in plan['checks']:
        report['loop_regions'] = plan['checks']['loopRegions']
    if 'lightKeyboardRegion' in plan['checks']:
        report['light_keyboard_region'] = plan['checks']['lightKeyboardRegion']
    if 'composerPressGap' in plan['checks']:
        report['composer_presses'] = [
            dict(cue=b['cue'], frame=round(b['actual'] * FPS),
                 gap=plan['checks']['composerPressGap'], samples=[])
            for b in beats if actions[b['cue']]['cue'].get('sends') and b.get('target') == 'composer.send']
        if not report['composer_presses']:
            raise ValueError('Composer press check requires a send tap')
        for press in report['composer_presses']:
            if press['frame'] < 2 or press['frame'] + FPS // 2 >= plan['frames']:
                raise CaptureMiss('Incomplete composer press window')
    if keyboard and 'dismiss' in keyboard:
        cue = keyboard['dismiss']
        tap, = [b['actual'] for b in beats if b['cue'] == cue]
        back, = [b['actual'] for b in beats if b['cue'] == keyboard['return']]
        notices = rows('systemKeyboard ')
        top = keyboard['top']
        if not (any(e['at'] < 0 and e['top'] == top for e in notices)
                and any(0 <= e['at'] - tap < .5 and e['top'] > top and e['duration'] > 0 for e in notices)):
            raise ValueError('Missing iOS keyboard transitions. Check the simulator software keyboard.')
        report['keyboard_motion'] = dict(cue=cue, frame=round(tap * FPS), row=keyboard['keyRow'],
                                         return_end=check_keyboard_return(plan, beats, notices),
                                         notifications=notices, samples=[])
        if 'pickerRow' in keyboard:
            report['keyboard_motion'].update(
                picker_in=dict(frame=round(tap * FPS), row=keyboard['pickerRow'], samples=[]),
                picker_out=dict(frame=round(back * FPS), row=keyboard['pickerRow'], samples=[]),
                keys_in=dict(frame=round(back * FPS), row=keyboard['keyRow'], samples=[]))
            if round(back * FPS) + FPS // 2 >= plan['frames']:
                raise CaptureMiss('Keyboard return ends outside the capture')
        if 'composerIcon' in keyboard:
            report['composer_return'] = dict(frame=round(back * FPS), icon=keyboard['composerIcon'], samples=[])
    if 'inlineEmoji' in plan['checks']:
        report['emoji_landings'] = check_emoji_landings(log, plan)
    if plan.get('directed'):
        from direction import verify_client_effects, verify_direction
        report['list_scrolls'] = list_scroll_intervals(log)
        report['direction'] = verify_direction(plan, report, rows('stage '), rows('navigation '))
        report['direction'].update(verify_client_effects(plan, report, rows('storyTurn '), rows('paymentStars ')))
        if plan['checks'].get('blockedScreenshot'):
            report['blocked_screenshot'] = blocked_screenshot(log, plan)
        if plan['checks'].get('badgeFlights'):
            from badge_flight import verify
            report['badge_flights'] = verify(log, plan)
            report['screen_width_pt'] = read(root/'taps.json')['screen_width_pt']
        if 'script_sha256' in plan:
            report['direction']['script_sha256'] = plan['script_sha256']
    return report


def sync_frame(frame, region):
    return sync_phase(frame, region, clip.DEFAULT_SCREEN_W_PT) is not None


def geometry(track, region, screen_width):
    if not np.isfinite(screen_width) or screen_width <= 0 or region not in ('top', 'bottom'):
        raise ValueError('Invalid screen geometry')
    geo = clip.resolve_geometry(track, region, screen_width)
    # Reject recordings where the off-crop sync stripe could touch the export.
    if track.height - geo.crop[3] < 16 * geo.px_per_pt:
        raise ValueError('Sync stripe overlaps exported window')
    return geo


def touches(root, report, geo, size, enabled):
    width, height = size
    scale = geo.px_per_pt * width / geo.crop[2]
    taps = clip.load_taps(str(root / 'taps.json'), geo.crop[2] / geo.px_per_pt)
    markers = []
    for tap in taps:
        contact = tap.frame
        tap.frame += report.get('ring_delays', {}).get(str(tap.index), 0)
        if not np.isfinite([tap.x_pt, tap.y_pt]).all():
            raise ValueError('Invalid touch coordinates')
        schedule = clip.tap_schedule(tap, clip.RING, scale, geo.window_y0_pt, width, height)
        visible = [n for n in schedule if 0 <= n < report['frames']]
        if not visible:
            raise ValueError(f'Touch #{tap.index} outside exported window or duration')
        markers.append(dict(frame=contact, kind=tap.kind, first=min(visible), last=max(visible),
                            x=round(tap.x_pt * scale * 720 / width, 3),
                            y=round((tap.y_pt - geo.window_y0_pt) * scale * 720 / width, 3)))
        if tap.path_pt and 'wallpaper' in report:
            report['wallpaper']['scrub'] = dict(first=tap.frame, last=tap.frame + len(tap.path_pt) - 1)
        if contact != tap.frame:
            markers[-1]['ring_frame'] = tap.frame
    report.update(rings_enabled=enabled, contacts=markers)
    if enabled:
        return clip.Overlay(taps, clip.RING, scale, geo.window_y0_pt, width, height)


def follow_dimmer(rgb, states, scrub, frame):
    """Keep the contact on the presented fill edge, including late display commits."""
    if len(states) != 1:
        raise CaptureMiss(f'Expected one held finger on the dimmer at frame {frame}')
    x, y, *ring = states[0]
    scale = rgb.shape[1] / 720
    # The middle of the track has a sharp light-to-dark step. Search
    # locally about the touch path, excluding the two sun icons.
    left = round(x - 38 * scale)
    band = rgb[round(y-11*scale):round(y+11*scale), left:round(x+38*scale)]
    row = band.mean(axis=(0, 2))
    gradient = row[:-2] - row[2:]
    peak = int(gradient.argmax())
    edge = left + peak + 1
    delta = abs(x - edge) / scale
    if gradient[peak] < 24 or delta > 34:
        raise CaptureMiss(f'Dimmer left the finger path at frame {frame}')
    states[0] = (edge, y, *ring)
    scrub['max_adjustment_px'] = max(scrub.get('max_adjustment_px', 0), round(delta, 2))
    scrub['tracked_frames'] = scrub.get('tracked_frames', 0) + 1


def check_light_keyboard(rgb, report, frame):
    """Catch bare wallpaper between two light keyboards before drawing taps."""
    x, y, w, h = report['light_keyboard_region']
    if min(x, y) < 0 or min(w, h) <= 0 or x + w > 720 or y + h > 1080:
        raise ValueError('Invalid keyboard check region')
    scale = rgb.shape[1] / 720
    sample = rgb[round(y*scale):round((y+h)*scale):4, round(x*scale):round((x+w)*scale):4]
    # Both key legends and emoji details have dark pixels, unlike the pastel
    # wallpaper. This is opt-in for shots with that contrast throughout.
    ink = float(np.mean(sample.mean(axis=2) < 112))
    if ink < .001:
        raise CaptureMiss(f'Light keyboard or picker missing at frame {frame}')
    report['min_keyboard_ink_pct'] = min(report.get('min_keyboard_ink_pct', 100.), round(100 * ink, 3))


def measure_panel(images, check, name, entering, min_travel=0):
    """Track the panel's own key row from its docked end of the switch."""
    x, y, w, h = check['row']
    if min(x, y) < 0 or min(w, h) < 4 or x + w > 720 or y + h > 1080:
        raise ValueError('Invalid keyboard tracking rectangle')
    columns = slice(x//2, (x+w)//2)
    template = images[-1 if entering else 0][y//2:(y+h)//2, columns]
    if template.std() < 5:
        raise CaptureMiss(f'{name} has no visible keys')
    samples = check['samples']
    for i, image in enumerate(images):
        window = image[y//2:, columns]
        _, score, _, (_, dy) = cv.minMaxLoc(cv.matchTemplate(window, template, cv.TM_CCOEFF_NORMED))
        if score >= .65:
            samples.append(dict(frame=check['frame']+i, dy=2*dy, score=round(score, 3)))
    # Read from the dock towards the bottom for either direction. A fixed
    # panel or just the change in keyboard height (~61 px) is insufficient.
    travel = 0
    steps = 0
    reversed_at = None
    for sample in (reversed(samples) if entering else samples):
        offset = sample['dy']
        # A second UIKit layout can snap the moving panel back to the
        # composer. Allow spring overshoot and a single unreliable match.
        if travel - offset > h / 2:
            if reversed_at is not None and abs(sample['frame'] - reversed_at) == 1:
                raise CaptureMiss(f"{name} reversed direction at frame {sample['frame']}")
            reversed_at = sample['frame']
        else:
            reversed_at = None
        if offset >= travel + 6:
            travel = offset
            steps += 1
    if steps < 2 or travel < max(h, min_travel):
        raise CaptureMiss(f"{name} did not slide {'up' if entering else 'down'}")


def track_keyboard(rgb, check, frame, images):
    """Use one short pre-ring sample window per switch, including the return."""
    outgoing, incoming = check, check.get('picker_in')
    if 'picker_out' in check and frame >= check['picker_out']['frame']:
        outgoing, incoming = check['picker_out'], check['keys_in']
    dt = frame - outgoing['frame']
    if dt < 0 or dt > FPS // 2:
        return images
    if dt == 0:
        images = []
    images.append(cv.cvtColor(cv.resize(rgb, (360, 540), interpolation=cv.INTER_AREA), cv.COLOR_RGB2GRAY))
    if dt == FPS // 2:
        returning = outgoing is not check
        measure_panel(images, outgoing, 'Emoji picker' if returning else 'Keyboard', False, 80 if incoming else 0)
        if incoming:
            measure_panel(images, incoming, 'Keyboard' if returning else 'Emoji picker', True, 80)
        return None
    return images


def track_composer_press(rgb, check, frame):
    """Track native glass joining the paperclip, before the tap markers.

    The field's right edge moves as the send button disappears, but the
    narrow wallpaper gap at its other end should close and reopen once.
    """
    dt = frame - check['frame']
    if dt < -2 or dt > FPS // 2:
        return
    x, y, w, h = check['gap']
    if min(x, y) < 0 or min(w, h) < 2 or x+w > 720 or y+h > 1080:
        raise ValueError('Invalid composer press gap')
    height, width = rgb.shape[:2]
    gap = rgb[round(y*height/1080):round((y+h)*height/1080),
              round(x*width/720):round((x+w)*width/720)]
    samples = check['samples']
    samples.append(float(np.median(cv.cvtColor(gap, cv.COLOR_RGB2GRAY))))
    if dt != FPS // 2:
        return
    delta = np.asarray(samples[2:]) - np.mean(samples[:2])
    # Use the dominant direction of contrast. A thin dark rim can cross the
    # same gap as the glass recedes and should not count as another press.
    if -delta.min() > delta.max():
        delta = -delta
    peak = delta.max()
    pressed = np.flatnonzero(delta >= .6 * peak)
    if peak < 16 or len(pressed) < 2:
        raise CaptureMiss(f"Missing glass press on {check['cue']}")
    start, end = int(pressed[0]), int(pressed[-1])
    if np.min(delta[start:end+1]) < .25 * peak:
        raise CaptureMiss(f"Double glass press on {check['cue']}")
    if abs(delta[-1]) > .25 * peak:
        raise CaptureMiss(f"Glass did not release on {check['cue']}")
    check.update(start=check['frame']+start, end=check['frame']+end)


def track_composer_return(rgb, check, frame, template):
    """A missing inset for even one layout sends the input bar below its dock."""
    if frame != 0 and frame < check['frame']:
        return template
    x, y, w, h = check['icon']
    if min(x, y) < 0 or min(w, h) < 4 or x+w > 720 or y+h > 1080:
        raise ValueError('Invalid composer icon rectangle')
    small = cv.resize(rgb, (360, 540), interpolation=cv.INTER_AREA)
    window = cv.cvtColor(small[:, x//2:(x+w)//2], cv.COLOR_RGB2GRAY)
    if frame == 0:
        return window[y//2:(y+h)//2].copy()
    _, score, _, (_, top) = cv.minMaxLoc(cv.matchTemplate(window, template, cv.TM_CCOEFF_NORMED))
    if score > .8:
        check['samples'].append(dict(frame=frame, y=2*top))
        if 2*top > y + 12:
            raise CaptureMiss(f'Composer slid below the keyboard dock at frame {frame}')
    return template


def track_heading(rgb, article, frame, previous):
    """Check the ink on the first line independently of gesture and CA receipts."""
    first = round(article['heading_start'] * FPS)
    # The receipt is timed at touch release. Allow UIKit to commit its layout.
    last = first + article['heading_frames'] + 10
    if not first <= frame <= last:
        return None
    h, w = rgb.shape[:2]
    # The top editor line never leaves this band during reflow. Exclude
    # the blue selection wash, the caret and the paragraph beneath it.
    band = rgb[255*h//1080:325*h//1080, 20*w//720:700*w//720]
    gray = cv.cvtColor(cv.resize(band, (340, 35), interpolation=cv.INTER_AREA), cv.COLOR_RGB2GRAY)
    ink = cv.subtract(170, gray)
    if np.count_nonzero(ink > 30) < 60:
        raise ValueError(f'Article heading vanished at frame {frame}')
    if previous is None:
        article['heading_moving_frames'] = 0
    elif np.count_nonzero(cv.absdiff(previous, ink) > 18) >= 70:
        article['heading_moving_frames'] += 1
    if frame == last and article['heading_moving_frames'] < article['heading_frames'] // 3:
        raise ValueError('Article heading changed without a sustained transition')
    return ink


def check_story_turn(rgb, turn, frame):
    """The background may show in the corners, never across the centre of both pages."""
    h, w = rgb.shape[:2]
    middle = rgb[h//3:2*h//3:max(1, h//90), ::max(1, w//120)]
    black = float((middle.max(axis=2) < 12).mean())
    turn['max_black_fraction'] = round(max(black, turn.get('max_black_fraction', 0)), 4)
    if black > .50:
        raise ValueError(f"Obscured Stories transition {turn['id']} at frame {frame}")


def frames(root, report, *, rings=True, temp=None, under_rings=None):
    path = str(root / 'take.raw.mp4')
    width = read(root / 'taps.json')['screen_width_pt']
    with av.open(path) as movie:
        track = movie.streams.video[0]
        pts = sorted(p.pts for p in movie.demux(track) if p.pts is not None)
        geo = geometry(track, report['region'], width)
    x, y, w, h = geo.crop
    report['crop'] = list(geo.crop)
    effect = report.get('artwork')
    draw = None
    flip = effect and effect['name'] == 'screenFlip'
    if effect and not flip:
        w_out, h_out, draw = RENDERERS[effect['name']]
    else:
        w_out, h_out = w, h
    report['working_size'] = [w_out, h_out]
    # Direct capture keeps the original UI and source clock. Gesture
    # markers are independent of both and follow the usual --no-rings flag.
    if report.get('direct_capture') and effect:
        raise ValueError('Direct capture cannot contain export artwork')
    overlay = touches(root, report, geo, (w_out, h_out), rings)
    with av.open(path) as movie:
        track = movie.streams.video[0]
        track.thread_count = 3
        decoded = select_frames(movie.decode(track), pts, track.time_base, width, report)
        images = (f.to_ndarray(format='rgb24', src_colorspace='ITU709')[y:y+h, x:x+w] for f in decoded)
        if flip:
            images = screen_flips(images, report)
        if draw:
            images = draw(images, report, temp)
        key_frames = icon_template = heading = None
        turns = {frame: turn for turn in report.get('direction', {}).get('story_turns', [])
                 for frame in range(round(turn['at'] * FPS), round((turn['at'] + turn['duration']) * FPS) + 1)}
        for n, rgb in enumerate(images):
            if 'heading_frames' in report.get('article', {}):
                heading = track_heading(rgb, report['article'], n, heading)
            if 'wallpaper' in report and n == report['wallpaper']['photo_frame']:
                from wallpaper_gallery import tower_score
                score = tower_score(rgb)
                if score < .8:
                    raise CaptureMiss(f'Expected the Eiffel Tower in the centre of Recents, got {score:.2f}')
                report['wallpaper']['photo_score'] = round(score, 4)
            if n in turns:
                check_story_turn(rgb, turns[n], n)
            if 'blocked_screenshot' in report:
                check_redacted_frame(rgb, report['blocked_screenshot'], n)
            if 'light_keyboard_region' in report:
                check_light_keyboard(rgb, report, n)
            if 'keyboard_motion' in report:
                key_frames = track_keyboard(rgb, report['keyboard_motion'], n, key_frames)
            if 'composer_return' in report:
                icon_template = track_composer_return(rgb, report['composer_return'], n, icon_template)
            for press in report.get('composer_presses', ()):
                track_composer_press(rgb, press, n)
            if overlay:
                scrub = report.get('wallpaper', {}).get('scrub')
                if scrub and scrub['first'] <= n <= scrub['last']:
                    follow_dimmer(rgb, overlay.states.get(n, []), scrub, n)
                # The single-screen camera can return a read-only PIL view.
                if n in overlay.states and not rgb.flags.writeable:
                    rgb = rgb.copy()
                if under_rings is not None:
                    under_rings.save(n, rgb, overlay.states.get(n, ()))
                overlay.apply(n, rgb)
            yield rgb


def verify_export(path, count):
    with av.open(str(path)) as movie:
        track = movie.streams.video[0]
        if (len(movie.streams) != 1 or track.codec_context.name != 'h264'
                or (track.width, track.height, track.average_rate, track.frames) != (720, 1080, FPS, count)):
            raise ValueError('Unexpected output codec, clock or geometry')
        seen = 0
        for packet in movie.demux(track):
            if not packet.size:
                continue
            if (packet.pts is None or packet.pts * track.time_base * FPS != seen
                    or packet.duration * track.time_base * FPS != 1):
                raise ValueError(f'Irregular output timestamp at frame {seen}')
            seen += 1
        if seen != count:
            raise ValueError('Incomplete output')


def _encode(root, dest, *, rings, loop_preview, extended_scrolls=(), tight_scroll_search=False):
    report = events(root)
    if extended_scrolls:
        report['extended_scrolls'] = extended_scrolls
        report['tight_scroll_search'] = tight_scroll_search
    with av.open(str(root / 'take.raw.mp4')) as movie:
        report['capture_codec'] = movie.streams.video[0].codec_context.name
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        output = Path(temp) / 'take.mp4'
        clean = judder.UnderRings()
        images = frames(root, report, rings=rings, temp=temp, under_rings=clean)
        first = next(images)
        height, width = first.shape[:2]
        cmd = ['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{width}x{height}',
               '-r', str(FPS), '-i', 'pipe:0', '-vf',
               'scale=720:1080:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p',
               '-an', '-c:v', 'libx264', '-crf', '14', '-preset', 'fast', '-threads', '4',
               '-bf', '0', '-video_track_timescale', '60000', '-colorspace', 'bt709',
               '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', str(output)]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
            for image in chain((first,), images):
                encoder.stdin.write(image.tobytes())
        if encoder.returncode:
            raise subprocess.CalledProcessError(encoder.returncode, cmd)
        verify_export(output, report['frames'])
        report['judder'] = judder.inspect(output, report, clean)
        if loop_preview or report['loop_geometry_matches'] is not None or 'loop_regions' in report or 'direction' in report:
            report['loop_visual'] = inspect_loop(output, report['frames'], report.get('loop_regions'))
            print('Loop regions to inspect:', report['loop_visual']['inspect'])
        if loop_preview:
            # Repeat only the review copy. Preserve the encoded pictures, including
            # the last frame of each pass, so a discontinuity stays visible.
            preview = Path(temp) / 'preview.mp4'
            subprocess.run(['ffmpeg', '-v', 'error', '-stream_loop', '2', '-i', str(output),
                            '-c', 'copy', '-movflags', '+faststart', str(preview)], check=True)
            verify_export(preview, 3 * report['frames'])
            preview.replace(dest.with_suffix('.loop.mp4'))
        metadata = output.with_suffix('.json')
        write(metadata, report)
        output.replace(dest)
        metadata.replace(dest.with_suffix('.json'))
    print(dest, 'stalls', report['stalls'], 'repeated source slots', len(report['repeated_source_slots']),
          'capture gaps over 25 ms', len(report['clock']['capture_gaps']),
          'judder', report['judder']['status'], report['judder']['flagged'])
    return report


def skipped_scrolls(report):
    """Find native scrolls with a skipped picture or a repeated sample."""
    if not report.get('direction', {}).get('continuous'):
        return []
    frames = report['source_frames']
    missed = [e['frame'] for e in report['judder']['events']
              if e['retry'] and e['kind'] in ('jump', 'freeze_jump') and 0 < e['frame'] < len(frames)
              and frames[e['frame']] > frames[e['frame'] - 1] + 1]
    missed.extend(report.get('repeated_source_slots', ()))
    # The panel reports a native transition. A chat scroll reports its
    # actual start and duration on the beat itself.
    intervals = {(e['at'], e['duration']) for e in report.get('transitions', ()) if e.get('part') == 'scroll'}
    intervals.update((start, duration) for start, duration in report.get('list_scrolls', ()))
    intervals.update((e['actual'], e['motionDuration']) for e in report.get('beats', ())
                     if e.get('action') == 'scroll' and e.get('motionDuration'))
    return [[a * FPS, (a + d) * FPS] for a, d in sorted(intervals)
            if any(a <= n / FPS < a + d for n in missed)]


def better_scroll_sample(report, other, windows):
    def repeats(r):
        return sum(any(a <= n < b for a, b in windows) for n in r.get('repeated_source_slots', ()))

    old, new = take_rank(report), take_rank(other)
    old_repeats, new_repeats = repeats(report), repeats(other)
    if new[3] > old[3] or new_repeats > old_repeats:
        return False
    return new[0] < old[0] or (new <= old and new_repeats < old_repeats)


def render(root, dest, *, rings=True, loop_preview=False):
    """Try longer lookahead on the same take before requesting a retake."""
    report = _encode(root, dest, rings=rings, loop_preview=loop_preview)
    windows = skipped_scrolls(report)
    if not windows:
        return report
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        trial = Path(temp) / 'candidate.mp4'
        # A wider range can introduce a jump at the end of a fast scroll.
        # If it fails, keep the longer lookahead but restore the time bound.
        for tight in (False, True):
            try:
                other = _encode(root, trial, rings=rings, loop_preview=loop_preview,
                                extended_scrolls=windows, tight_scroll_search=tight)
            except (ValueError, subprocess.SubprocessError, OSError) as exc:
                print('Keeping the verified export after scroll retry failed:', exc)
                break
            if better_scroll_sample(report, other, windows):
                for suffix in ('.mp4', '.json', '.loop.mp4') if loop_preview else ('.mp4', '.json'):
                    trial.with_suffix(suffix).replace(dest.with_suffix(suffix))
                return other
    return report


def take_rank(report):
    motion = report['judder']
    # Particle effects can freeze without enough trackable corners for flow.
    # Count missing ticks once when both observations describe the same jump.
    held = sum(h['held_frames'] for h in motion.get('effect_holds', [])
               if not any(e['retry'] and e['first'] <= h['frame'] + h['held_frames']
                          and e['last'] >= h['frame'] for e in motion['events']))
    held += sum(h['held_frames'] for h in motion.get('capture_holds', []))
    # A longer authored handoff has its own end time. Prefer matching
    # progress throughout the movement and a simultaneous landing.
    arrival = report.get('checklist', {}).get('arrival', {}).get('comparison', {})
    drift = abs(arrival.get('paperclip_minus_card_frames', 0))
    if 'phase_gaps_frames' in arrival:
        drift += max(0, max(map(abs, arrival['phase_gaps_frames'])) - 1)
    else:
        ticks = arrival.get('delta_frames', {})
        drift += abs(ticks.get('paperclip', 0)) + abs(ticks.get('settled', 0))
    # A repeated display sample need not be visible on a still press.
    # Prefer a complete sampling of the checklist without flagging a false jump.
    # A repeat can be invisible to optical flow while a notification fades
    # and the pushed chat begins animating. Use the actual on-screen interval.
    scrub = report.get('wallpaper', {}).get('scrub')
    repeats = sum('phase_gaps_frames' in arrival or
                  (scrub is not None and scrub['first'] <= frame <= scrub['last']) or
                  any(start <= frame / FPS < stop for start, stop in report.get('sticker_windows', ()))
                  for frame in report.get('repeated_source_slots', ()))
    return (motion['flagged'] + held, motion['excess_px'], len(motion['events']),
            len(report.get('loop_visual', {}).get('inspect', [])), drift, repeats)


def publish_take(take, base, dest, report, loop_preview):
    # Keep the original raw + prep layout for --reuse and existing tools.
    # Never point writable paths at archived takes, even for the winner.
    for folder in ('prep', 'raw'):
        for src in (take / folder).rglob('*'):
            if src.is_dir() and not src.is_symlink():
                continue
            target = base / src.relative_to(take)
            target.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=target.parent) as temp:
                copy = Path(temp) / src.name
                shutil.copy2(src, copy, follow_symlinks=False)
                copy.replace(target)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        for suffix in ('.mp4', '.loop.mp4') if loop_preview else ('.mp4',):
            output = Path(temp) / ('take' + suffix)
            shutil.copyfile(take / output.name, output)
            output.replace(dest if suffix == '.mp4' else dest.with_suffix(suffix))
        metadata = Path(temp) / 'take.json'
        write(metadata, report)
        metadata.replace(dest.with_suffix('.json'))


def record_best(base, dest, lang, scene, device, *, retakes=3, rings=True, loop_preview=False, **options):
    """Keep complete passes. Neither calibration nor a missed frame nests another retry loop."""
    scene_path(scene)
    if retakes not in range(4) or not re.fullmatch(r'[\w-]+', lang):
        raise ValueError('Invalid retake count or language')
    parent = base / 'takes' / lang / scene
    parent.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(dir=parent, prefix='run-'))
    selection = dict(run=str(run), retakes=retakes, attempts=[])
    manifest = run / 'selection.json'
    best = None
    for number in range(1, retakes + 2):
        take = run / f'{number:02d}'
        take.mkdir()
        entry = dict(number=number, status='recording')
        selection['attempts'].append(entry)
        write(manifest, selection)
        print('Recording', number, 'of', retakes+1, take, flush=True)
        try:
            root = record(lang, scene, device, timeline=take, **options)
            if not calibrated(lang, scene, root):
                entry.update(status='calibration')
                write(manifest, selection)
                continue
            report = render(root, take / 'take.mp4', rings=rings, loop_preview=loop_preview)
            if lang == 'en' and 'folder_reorder' in report and rings:
                from folder_reorder import inspect_export
                try:
                    report['folder_reorder']['visual'] = inspect_export(take / 'take.mp4', report)
                except ValueError as exc:
                    raise CaptureMiss(f'Folder reorder: {exc}') from exc
                write(take / 'take.json', report)
            if lang == 'en' and scene == 'todo' and options.get('directed'):
                # Smooth flow alone cannot detect two animations ending
                # on different ticks. Use the same whole-take retry budget.
                from checklist_arrival import inspect_export
                try:
                    report['checklist']['arrival'] = inspect_export(take / 'take.mp4')
                except ValueError as exc:
                    raise CaptureMiss(f'Checklist arrival: {exc}') from exc
                write(take / 'take.json', report)
        except (ValueError, subprocess.SubprocessError, OSError) as exc:
            entry.update(status='failed', error=str(exc))
            write(manifest, selection)
            # A cold warm-up can miss its deadline. Keep the same graph and
            # require a complete pass, even when a previous take succeeded.
            log = take / 'raw' / lang / scene / 'autopilot.log'
            late = (isinstance(exc, subprocess.CalledProcessError) and log.is_file()
                    and 'error: timeline: missedDeadline(' in log.read_text())
            if (isinstance(exc, CaptureMiss) or late) and number <= retakes:
                print('Retrying incomplete capture:', exc, flush=True)
                continue
            if best is None:
                raise
            print('Retake failed, keeping the best completed pass:', exc)
            break
        rank = take_rank(report)
        motion = report['judder']
        entry.update(status=motion['status'], flagged=motion['flagged'], excess_px=motion['excess_px'],
                     effect_holds=len(motion.get('effect_holds', [])),
                     capture_holds=len(motion.get('capture_holds', [])),
                     review=len(motion['events'])-motion['flagged'], loop_regions=rank[3],
                     stalls=len(report['stalls']), gaps=len(report['clock']['capture_gaps']),
                     repeats=len(report['repeated_source_slots']))
        if 'arrival' in report.get('checklist', {}):
            entry['arrival'] = report['checklist']['arrival']['comparison']
        if best is None or rank < take_rank(best):
            best, winner = report, take
            selection.update(winner=number, needs_review=motion['status'] != 'clear' or any(rank[3:]))
        write(manifest, selection)
        # A small jump in the quote or sticker can be the only moving
        # detail in the chat. Give a review event there the same retry budget.
        check_chat = any(start <= event['frame'] / FPS < stop
                         for start, stop in report.get('sticker_windows', ())
                         for event in motion['events'])
        if not motion['retry'] and not any(rank[4:]) and not check_chat:
            break
    if best is None:
        raise ValueError(f'No calibrated recording in {run}')
    best['selection'] = selection
    publish_take(winner, base, dest, best, loop_preview)
    print(dest, 'selected take', selection['winner'], 'needs review', selection['needs_review'])
    return best


def record_languages(base, folder, scene, device, languages, **options):
    """Deliver one flat set of movies. Keep per-language receipts next to it."""
    folder.mkdir(parents=True, exist_ok=True)
    receipts = folder.with_name(folder.name + '.reports')
    receipts.mkdir(exist_ok=True)
    failures = []
    for i, lang in enumerate(languages, 1):
        print(f'[{i}/{len(languages)}] {scene} {lang}', flush=True)
        name = f'{scene}-{lang}'
        try:
            with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
                output = Path(tmp) / (name + '.mp4')
                report = record_best(base, output, lang, scene, device, directed=True, **options)
                verify_export(output, report['frames'])
                output.with_suffix('.json').replace(receipts / (name + '.json'))
                output.replace(folder / output.name)
        except (ValueError, subprocess.SubprocessError, OSError) as exc:
            print(f'Capture failed for {lang}: {exc}', flush=True)
            failures.append(lang)
    if failures:
        raise RuntimeError('Recording failed for ' + ', '.join(failures))


def record_set(base, folder, lang, device, **options):
    """Run each feature once through the same whole-take recorder as a single scene."""
    features = sorted({key.split('/')[0] for key in read(P / 'catalog.json')})
    folder.mkdir(parents=True, exist_ok=True)
    failures = []
    with (folder / 'recordings.csv').open('w', encoding='utf-8', newline='') as f:
        rows = csv.writer(f)
        rows.writerow(['scene', 'frames', 'attempts', 'winner', 'judder', 'review', 'error'])
        for i, key in enumerate(features, 1):
            print(f'[{i}/{len(features)}] {key}', flush=True)
            try:
                report = record_best(base, folder / (key + '.mp4'), lang, key, device, directed=True, **options)
            except (ValueError, subprocess.SubprocessError, OSError) as exc:
                failures.append(key)
                rows.writerow([key, '', '', '', '', '', str(exc)])
            else:
                choice = report['selection']
                rows.writerow([key, report['frames'], len(choice['attempts']), choice['winner'],
                               report['judder']['flagged'], choice['needs_review'], ''])
            f.flush()
    if failures:
        raise RuntimeError('Recording failed for ' + ', '.join(failures))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scene', default=FEATURE, help='Catalog key, directed feature name or all for the directed set')
    parser.add_argument('--lang', default='en', help='Language code or all for one directed feature')
    parser.add_argument('--device', type=int, help='One simulator slot for the full run (default: booted project slot or 1)')
    parser.add_argument('--retakes', type=int, choices=range(4),
                        help='Maximum additional full passes for visible judder or calibration (default 3)')
    parser.add_argument('--motion-profile', help='Shared motion profile, for example expressive')
    parser.add_argument('--directed', action='store_true', help='Require an authored whole-feature timeline and client motion receipts')
    parser.add_argument('--capture-codec', choices=('h264', 'hevc'), help='Raw simulator capture only. Default h264')
    parser.add_argument('--workspace', type=Path, default=I / 'timeline',
                        help='Independent directory for the raw take and localized script')
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--motion', type=Path, help='JSON overrides keyed by cue ID, applied before warm-up')
    source.add_argument('--reuse', action='store_true', help='Re-export the last continuous take')
    parser.add_argument('--no-rings', action='store_true', help='Keep scene artwork, omit touch indicators')
    parser.add_argument('--loop-preview', action='store_true', help='Check the seam and save a separate .loop.mp4 with three cycles')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.reuse and (args.directed or args.capture_codec or args.motion_profile or args.retakes is not None):
        parser.error('Codec, profile and retake options require a new recording')
    if args.device is not None and args.device < 1:
        parser.error('Use a positive simulator slot number')
    if args.reuse:
        return run(args, parser)
    with reserve():
        if args.device is None:
            args.device = active_device(I)
        print('Recording on simulator slot', args.device, flush=True)
        return run(args, parser)


def run(args, parser):
    base = args.workspace.resolve()
    if args.scene == 'all':
        if not args.directed or args.lang != 'en' or args.motion or args.motion_profile:
            parser.error('Use --scene all --directed --lang en with the shared motion profile')
        folder = args.output or R / 'outputs' / 'Timeline' / args.lang
        record_set(base, folder, args.lang, args.device, capture_codec=args.capture_codec or 'h264',
                   retakes=3 if args.retakes is None else args.retakes,
                   rings=not args.no_rings, loop_preview=args.loop_preview)
        return
    scene_path(args.scene)
    from direction import CROSS_SCREEN
    if args.scene not in read(P / 'catalog.json') and not ((args.directed or args.reuse) and args.scene in CROSS_SCREEN):
        parser.error('unknown catalog scene')
    if args.lang == 'all':
        if not args.directed or args.reuse or args.motion or args.loop_preview or '/' in args.scene:
            parser.error('Use --lang all with one --directed feature, no reuse, overrides or loop copies')
        folder = args.output or R / 'outputs' / 'Localized-iOS' / args.scene
        record_languages(base, folder, args.scene, args.device,
                         [r['code'] for r in read(locate('languages.json'))['languages']],
                         motion_profile=args.motion_profile, capture_codec=args.capture_codec or 'h264',
                         retakes=3 if args.retakes is None else args.retakes, rings=not args.no_rings)
        return
    dest = args.output or R / 'outputs' / 'Timeline' / args.lang / (args.scene + '.mp4')
    if args.reuse:
        render(base / 'raw' / args.lang / args.scene, dest, rings=not args.no_rings, loop_preview=args.loop_preview)
    else:
        motion = read(args.motion) if args.motion else None
        if args.motion and not isinstance(motion, dict):
            parser.error('--motion must contain a JSON object')
        record_best(base, dest, args.lang, args.scene, args.device, motion=motion,
                    motion_profile=args.motion_profile, capture_codec=args.capture_codec or 'h264', directed=args.directed,
                    retakes=3 if args.retakes is None else args.retakes,
                    rings=not args.no_rings, loop_preview=args.loop_preview)


if __name__ == '__main__':
    main()
