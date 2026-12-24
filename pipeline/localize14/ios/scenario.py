"""Compile a localized catalog take into continuous client cues and capture checks."""
import hashlib
import json
import math
from pathlib import Path

from native import P, R, read
from motion import apply_typing, apply_motion, load_profile, track

FPS = 60
FINGERS = {'tap', 'press', 'hold', 'longPress', 'drag', 'swipe'}


def script_fingerprint(script, checks):
    """Keep the catalog identity of resolved stickers without changing the client script."""
    beats = []
    for beat in script['beats']:
        params = beat.get('params') or {}
        tgs = params.get('directTGS')
        if tgs and Path(tgs).is_relative_to(R):
            reference = '@root/' + Path(tgs).relative_to(R).as_posix()
            beat = dict(beat, params=dict(params, directTGS=reference))
        beats.append(beat)
    encoded = json.dumps([dict(script, beats=beats), checks], sort_keys=True, separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(encoded.encode()).hexdigest()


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


def initial_history(script, profile):
    peer = script['start']['peer']
    chats = [chat for group in ('groups', 'contacts', 'channels') for chat in profile.get(group, [])
             if isinstance(chat, dict) and (chat.get('title') or
                 (chat.get('firstName', '') + ' ' + chat.get('lastName', '')).strip()) == peer]
    if len(chats) != 1:
        raise ValueError(f'Cannot identify the initial chat {peer}')
    return chats[0].get('messages', [])


def stage_history(script, profile, cues, spec):
    """Keep the localized prefix in Postbox. Materialize selected replies at their cues."""
    history = initial_history(script, profile)
    last = spec['through']
    if (type(last) is not int or not 0 <= last < len(history) or len(history) != last + 1 + spec['tailCount']
            or history[last].get('media', {}).get('type') != spec['media']):
        raise ValueError('The localized history no longer matches the scene')
    delivered = set()
    for pos, cue in enumerate(cues):
        if 'replyFromHistory' not in cue:
            continue
        index = cue['replyFromHistory']
        if type(index) is not int or not last < index < len(history) or index in delivered:
            raise ValueError('Invalid or duplicate incoming reply')
        reply = history[index]
        if (reply.get('replyTo') != last or not reply.get('text') or reply.get('media')
                or reply.get('outgoing') or reply.get('from') in (None, '', 'me', 'self')
                or any(c.get('sends') for c in cues[:pos])):
            raise ValueError('Expected an incoming text reply to the last initial message before sending')
        # Match the first and full names registered by the native offline seeder.
        authors = [c for c in profile.get('contacts', []) if reply['from'] in
                   (c.get('firstName'), (c.get('firstName', '') + ' ' + c.get('lastName', '')).strip())]
        if len(authors) != 1:
            raise ValueError('Missing or ambiguous reply author')
        params = {'peer': script['start']['peer'], 'text': reply['text'], 'from': reply['from'],
                  'replyToMessage': len(delivered)}
        script['beats'].insert(pos, dict(action='command', name='deliverIncomingMessage', hidden=True, params=params))
        delivered.add(index)
    del history[last + 1:]
    script['start'].pop('scroll', None)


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
        if 'prepareCaptionAt' in spec:
            prepare = actions[spec['prepareCaptionAt']]
            if prepare['cue'].get('settled') != selected['target'] or selected['cue'].get('after') != spec['prepareCaptionAt']:
                raise ValueError('Prepare the caption once the file row settles and before its selection')
            prepare.setdefault('params', {})['prepareCaption'] = True
        # Prior outgoing history is valid. Only reject a future file which is
        # already in this chat. The picker may contain the same file in Recents.
        for message in initial_history(script, profile):
            if (message.get('from') in (None, 'me', 'self') or message.get('outgoing')) and title in str(message):
                raise ValueError(f'Future attachment already in initial history: {title}')


def pass_beats(beats, warmup):
    if warmup:
        return [b for b in beats if b.get('warmup', True)]
    return [b for b in beats if not b.get('warmupOnly')]


def validate_dependencies(beats, deadline):
    known, sends, confirms = {}, set(), set()
    held = None
    for beat in beats:
        cue = beat['cue']
        name = cue['id']
        origins = [key for key in ('at', 'after', 'overlap', 'when') if key in cue]
        if not isinstance(name, str) or not name or name in known or len(origins) != 1:
            raise ValueError(f'Invalid timeline entry {name}')
        origin = origins[0]
        if origin != 'at' and cue[origin] not in known:
            raise ValueError(f'Unknown or forward reference in {name}')
        native = cue.get('native', [])
        if not isinstance(native, list) or any(part not in ('glassIn', 'sheetIn', 'sheetOut', 'flight', 'bounce')
                                               for part in native):
            raise ValueError(f'Invalid native transition for {name}')
        if 'glassIn' in native and (native != ['glassIn'] or beat['action'] != 'tap'
                                    or beat.get('target') != 'composer.attach' or cue.get('sends')):
            raise ValueError(f'Glass opening requires a dedicated attachment button tap for {name}')
        params = beat.get('params', {})
        if held is not None or params.get('keepDown') or params.get('resumeDrag'):
            if (beat['action'] != 'drag' or beat.get('hidden') or not beat.get('motion', {}).get('move')
                    or not beat.get('from') or not beat.get('to') or params.get('scrollHorizontal')
                    or beat['from'] == 'settings.slider'):
                raise ValueError(f'Expected a visible sampled finger drag at {name}')
            if ((held is not None) != bool(params.get('resumeDrag')) or
                    (held and (cue.get('after') != held or beat['from'] != known[held]['to']))):
                raise ValueError(f'Invalid drag continuation at {name}')
            held = name if params.get('keepDown') else None
        if 'glassDismissalScale' in params:
            scale = params['glassDismissalScale']
            if (native != ['glassIn'] or type(scale) not in (int, float)
                    or not math.isfinite(scale) or scale <= 0):
                raise ValueError(f'Invalid glass dismissal scale for {name}')
        if 'preloadTab' in cue and ('glassIn' not in native or cue['preloadTab'] != 'file'):
            raise ValueError(f'Invalid attachment preload for {name}')
        if 'replyFromHistory' in cue and beat.get('name') != 'deliverIncomingMessage':
            raise ValueError(f'Missing staged reply for {name}')
        loop_from = beat.get('params', {}).get('loopFrom')
        if loop_from is not None and (beat.get('name') != 'restartDownload'
                                     or known.get(loop_from, {}).get('name') != 'startDownload'):
            raise ValueError(f'Unknown download to loop for {name}')
        if cue.get('tracksEffect') and not (cue.get('sends') or beat.get('name') == 'deliver'):
            raise ValueError(f'No message for effect {name}')
        if cue.get('tracksMessage'):
            single = beat.get('name') in ('injectMessage', 'remoteTodoCompletion', 'deliver')
            if (cue.get('sends') or (beat['action'] != 'tap' and not single)
                    or type(cue.get('messageCount')) is not int or cue['messageCount'] < 1
                    or (single and cue['messageCount'] != 1)):
                raise ValueError(f'Invalid direct message for {name}')
        target = cue.get('settled', '')
        if target == '@articleEnd' and (beat.get('target') != 'editor.send' or
                not any(b.get('name') == 'richEditorScroll' for b in known.values())):
            raise ValueError(f'No article scroll before the editor send for {name}')
        if target == '@articleClosed' and known.get(cue.get('after'), {}).get('name') != 'richEditorSend':
            raise ValueError(f'No editor dismissal before {name}')
        if target.startswith('@effect:'):
            tracked = known.get(target[8:], {}).get('cue', {})
            parent = known.get(cue.get('when'), {})
            if not tracked.get('tracksEffect') or target[8:] not in (cue.get('when'), parent.get('cue', {}).get('when')):
                raise ValueError(f'No matching effect source for {name}')
        if target.startswith('@dust:'):
            parent = known.get(target[6:], {})
            if (cue.get('when') != target[6:] or parent.get('name') != 'deleteSent'
                    or not parent.get('params', {}).get('dust')):
                raise ValueError(f'No matching dissolution for {name}')
        if origin == 'when':
            source = known[cue['when']]
            if (not source['cue'].get('sends') and not source['cue'].get('tracksMessage')
                    and 'replyFromHistory' not in source['cue']
                    and 'glassIn' not in source['cue'].get('native', [])
                    and not (source.get('name') == 'deliver' and source['cue'].get('tracksEffect'))
                    and source.get('name') not in ('confirmSentMessages', 'deleteSent')):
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
    if held:
        raise ValueError(f'Unreleased finger after {held}')
    if sends != confirms:
        raise ValueError(f'Unconfirmed sends: {sends - confirms}')


def scene_path(key):
    path = Path(key)
    if not path.parts or path.is_absolute() or '..' in path.parts or path.as_posix() != key:
        raise ValueError('Invalid scene key')
    return P / 'timelines' / (key + '.json')


def retime_catalog(beats, duration):
    """Stretch intervals occupied by catalog gestures, keeping idle gaps intact."""
    intervals = []
    for beat in beats:
        cue, motion = beat['cue'], beat.get('motion', {})
        if 'move' not in motion or cue.get('at', -1) < 0:
            continue
        original = beat.get('duration', beat.get('params', {}).get('duration'))
        if original is None or original <= 0:
            raise ValueError(f'No base duration for {cue["id"]}')
        settle = motion.get('settle', .05) if beat['action'] in ('drag', 'swipe') else 0
        start = cue['at'] + settle
        intervals.append((start, original, motion['move']['duration'] - original))
    if not intervals:
        return None
    intervals.sort()
    for current, following in zip(intervals, intervals[1:]):
        if current[0] + current[1] > following[0] + .002:
            raise ValueError('Overlapping catalog gestures require an explicit timeline')

    def mapped(t):
        return t + sum(extra * min(1, max(0, (t - start) / length)) for start, length, extra in intervals)

    for beat in beats:
        cue = beat['cue']
        for field in ('at', 'earliest'):
            if field in cue:
                cue[field] = mapped(cue[field])
    return math.ceil(mapped(duration) * FPS - 1e-7)


def apply_timeline(script, profile, motion=None, *, scene=None, motion_profile=None, directed=False):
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
    data = read(path) if path.is_file() else {}
    if directed:
        from direction import compose
        data = compose(key, script, data)
        if data.get('checks', {}).get('folderReorder'):
            # The seeder rounds a message's age to integer seconds. Start
            # inside each displayed minute to keep the catalog timestamps.
            for contact in profile['contacts']:
                for message in contact['messages']:
                    clock, period = message['time'].split()
                    if clock.count(':') == 1:
                        message['time'] = f'{clock}:05 {period}'
        if key == 'wallpapers':
            # Keep one spare swatch past the five visible ones. The old eight-theme
            # ribbon duplicates cells and scrolls to the second house on tap.
            themes = profile['chatThemes']
            if [x['emoticon'] for x in themes[2:4]] != ['🏠', '💜']:
                raise ValueError('Wallpaper taps require adjacent home and purple swatches')
            profile['chatThemes'] = themes[:6]
            # Integer age conversion can show 9:40 on the photo at :00.
            initial_history(script, profile)[0]['time'] = '9:41:05 PM'
        if key == 'voice_to_text':
            # The response, not the next tap, removes voicets_progress.
            # Allow the native stroke to shrink back to a dot on each button.
            delay = data['checks']['voiceProgressFrames'] / FPS
            for arrival in profile['arrivals']:
                arrival['media']['transcriptionDelay'] = delay
            profile['voiceToText']['outgoingDelay'] = delay
            profile['voiceToText']['previewRate'] = data['checks']['previewRate']
            profile['reportDemo']['reactionPack'] = 'voice-reactions'
            # Classic chat themes without explicit message fills share their
            # accent with outgoing controls. A custom fill derives a second hue.
            chat = profile['contacts'][0]
            chat['chatTheme'] = '💜'
            profile['chatThemes'] = [dict(emoticon=chat['chatTheme'], title='Purple',
                                          accent=data['checks']['chatAccent'],
                                          wallpaperPath=chat['wallpaperPath'])]
        if article := data.get('checks', {}).get('article'):
            # The seeder converts wall time to a whole-second age. At :00
            # rounding can put a post one minute before the reference.
            posts = initial_history(script, profile)
            if len(posts) != 1 or not (posts[0].get('markdownPath') or posts[0].get('markdown')):
                raise ValueError('Expected one article in the initial channel')
            posts[0]['time'] = article['postTime']
        if key == 'faster_download':
            # The return scroll lands on the repeated group of files. Keep
            # their labels in the same display minute across the seam.
            messages = initial_history(script, profile)
            if len(messages) != 13:
                raise ValueError('Unexpected download history')
            for index, message in enumerate(messages):
                message['time'] = f'9:41:{6 + 4 * index:02d} PM'
    if 'windowHeight' in data:
        # A full-height bottom sheet can otherwise place its native controls
        # beneath the 402 × 603 pt delivery window.
        if script['region'] != 'top' or data['windowHeight'] != 603:
            raise ValueError('Expected a 603 pt top window')
        script['windowHeight'] = data['windowHeight']
    name = motion_profile if motion_profile is not None else data.get('motionProfile')
    style = load_profile(name) if name is not None else None
    if style and motion is None:
        defaults = path.with_suffix('.motion.json')
        motion = read(defaults) if defaults.is_file() else {}
        if 'motion' in data:
            motion.update(data['motion'])
    if 'dustSpeed' in data:
        speed = data['dustSpeed']
        if type(speed) not in (int, float) or not math.isfinite(speed) or speed <= 0:
            raise ValueError('Expected a positive native dust speed')
        script['dustSpeed'] = speed
    checks = data.get('checks', {})
    cues = data['cues'] if 'cues' in data else catalog_cues(script['beats'])
    if 'history' in data:
        stage_history(script, profile, cues, data['history'])
    beats = script['beats']
    if len(cues) != len(beats):
        raise ValueError('Timeline and localized catalog have different lengths')
    flight = data.get('stickerFlight')
    if flight:
        # The old blink cue identifies the sticker. Keep it visible throughout.
        hidden = [i for i, beat in enumerate(beats) if beat.get('name') == 'blinkMessage']
        if len(hidden) != 1:
            raise ValueError('Expected one sticker for the card flight')
        message = beats[hidden[0]]['params']['message']
        cues[hidden[0]] = {'match': 'blinkMessage', 'omit': True}
    active = []
    for cue, beat in zip(cues, beats):
        action = beat.get('name', beat['action'])
        if cue.get('omit') is True:
            if cue != {'match': action, 'omit': True}:
                raise ValueError(f'Invalid omitted action for {action}')
            continue
        if cue.pop('match', action) != action:
            raise ValueError(f'Unexpected action for {cue["id"]}')
        active.append((cue, beat))
    beats = script['beats'] = [beat for cue, beat in active]
    by_id = {cue['id']: beat for cue, beat in active}
    for cue, beat in active:
        action = beat.get('name', beat['action'])
        if cue.get('tracksMessage') and action == 'tap':
            shortcut = beat.get('target', '').partition('quickReplies.row:/')
            rows = [r for r in profile.get('quickReplies', []) if r['shortcut'] == shortcut[2]]
            if (shortcut[0] or not shortcut[1] or len(rows) != 1
                    or len(rows[0]['messages']) != cue.get('messageCount')):
                raise ValueError(f'Invalid shortcut for {cue["id"]}')
        if ('settled' in cue and cue['settled'] not in ('@idle', '@chat', '@articleEnd', '@articleClosed')
                and not cue['settled'].startswith(('@effect:', '@dust:'))):
            cue['settled'] = by_id[cue['settled']]['target']
        if 'params' in cue:
            params = cue.pop('params')
            if action == 'scroll' and 'toMessage' in params:
                beat.pop('by', None)
                beat.get('params', {}).pop('historyTravel', None)
            if action == 'restartDownload' and 'loopFrom' in params:
                for field in ('at', 'videoAt'):
                    beat.get('params', {}).pop(field, None)
            beat.setdefault('params', {}).update(params)
        if directed and action == 'dragTab':
            # The native reorder is a command with its own lifetime. "after"
            # must start at drop, even if a different locale widens the tab.
            beat['duration'] = beat['params']['duration']
        beat.pop('t', None)
        beat['cue'] = cue
        if directed:
            apply_typing(beat, style)
    apply_motion(by_id, motion if motion is not None else {}, style)
    if style:
        scale = script['nativeDurationScale'] = style['durationScale']
        for key_name in ('textSend', 'historySend'):
            if key_name not in data:
                continue
            send = data[key_name]
            track(send, key_name)
            if 'bezier' not in send or not any(b['cue'].get('sends') for b in beats):
                raise ValueError(f'{key_name} requires a cubic Bezier and a send gesture')
            if any('stage' in b['cue'] for b in beats if b['cue'].get('sends')):
                raise ValueError(f'Native {key_name} and layer retiming conflict')
            script[key_name] = dict(send, duration=send['duration'] * scale)
            track(script[key_name], key_name)
        if 'dustSpeed' in script:
            script['dustSpeed'] /= scale
        # Hand-authored graphs use after/when and have an explicit loop boundary.
        # Catalog anchors instead share a mapping for gestures and commands.
        boundary = data.get('frames') if 'cues' in data else retime_catalog(beats, duration)
        if boundary is not None:
            if type(boundary) is not int or boundary < 1:
                raise ValueError('Invalid timeline frame count')
            count = script['frames'] = boundary
            duration = script['duration'] = count / FPS
    if flight:
        from sticker_flight import bind
        checks['stickerFlight'] = bind(flight, initial_history(script, profile), beats, message, FPS)
    for warmup in (False, True) if script.get('warmup') else (False,):
        validate_dependencies(pass_beats(beats, warmup), duration + script.get('tail', 0))
    validate_attachments(script, profile, by_id, checks)
    # Save the actual compiled input. Re-export never re-reads edited cue files.
    fields = ('action', 'name', 'cue', 'hidden', 'warmup', 'warmupOnly', 'hold')
    manifest = []
    for beat in beats:
        row = {k: beat[k] for k in fields if k in beat}
        params = beat.get('params', {})
        for flag in ('keepDown', 'resumeDrag'):
            if params.get(flag):
                row[flag] = True
        if 'glassDismissalScale' in params:
            row['glassDismissalScale'] = params['glassDismissalScale']
        if 'screenFlip' in params:
            if (beat['action'] != 'open' or params['screenFlip'] not in ('left', 'right')
                    or 'storyTurn' in params or params.get('animated') is not False):
                raise ValueError('A screen flip requires a single unanimated navigation')
            turn = data.get('screenFlip', {})
            if (turn.get('easing') != 'easeInOutQuad' or type(turn.get('frames')) is not int
                    or not 4 <= turn['frames'] <= count or turn['frames'] % 2):
                raise ValueError('Expected an even number of frames for an easeInOutQuad flip')
            row['screenFlip'] = dict(direction=params['screenFlip'], frames=turn['frames'], easing=turn['easing'])
            params['screenFlip'] = row['screenFlip']
        if 'storyTurn' in params:
            if beat['action'] != 'open' or params['storyTurn'] not in ('next', 'previous'):
                raise ValueError('Stories transitions require a direction and a destination')
            row['storyTurn'] = params['storyTurn']
        if 'reactionFlightFrames' in params:
            frames, menu = params['reactionFlightFrames'], params.get('menuFrames')
            if (beat['action'] != 'tap' or not beat.get('target', '').startswith('reactions.item:')
                    or 'stage' not in beat['cue'] or type(frames) is not int or type(menu) is not int
                    or not 1 <= menu <= frames <= 120):
                raise ValueError('Expected a directed reaction flight and menu duration in frames')
            ratio = params.get('landingScale', 1)
            if type(ratio) not in (float, int) or not .5 <= ratio <= 2:
                raise ValueError('Expected a reaction landing scale between 0.5 and 2')
            row['reactionFlightFrames'] = frames
        if params.get('paymentStars'):
            if beat['action'] != 'tap' or beat.get('target') != 'composer.send':
                raise ValueError('Payment stars need a live send button')
            row['paymentStars'] = True
        if directed and beat['action'] == 'type' and beat.get('text') and beat.get('rollIn'):
            row['typingTarget'] = beat['target']
            if beat['stagger'] != style['typing']['stagger']:
                row['typingStagger'] = beat['stagger']
        if beat.get('params', {}).get('nativeScroll'):
            if beat['action'] != 'scroll' or 'move' not in beat.get('motion', {}):
                raise ValueError('Native scrolling requires a directed scroll gesture')
            row['nativeScroll'] = True
        if beat.get('name') == 'dragTab':
            row['dragRing'] = beat.get('params', {}).get('ring', True)
            if directed:
                row['dragDuration'] = beat.get('params', {}).get('duration', .6)
        if beat.get('name') == 'remoteTodoCompletion' and beat['cue'].get('tracksMessage'):
            if type(params.get('itemId')) is not int or params['itemId'] < 1 or not params.get('by'):
                raise ValueError('Missing task or member for a checklist completion')
            row['task'] = dict(item=params['itemId'], member=params['by'])
        if directed and beat.get('name') == 'slideReset':
            row['slideDuration'] = beat.get('params', {}).get('duration', .667)
        if beat.get('name') == 'deleteSent' and beat.get('params', {}).get('dust'):
            row['nativeDust'] = True
        manifest.append(row)
    plan = dict(scene=key, frames=count, region=script['region'], warmup=script.get('warmup', False),
                checks=checks, beats=manifest)
    if style:
        plan['motionProfile'] = dict(name=name, **style)
    if directed:
        plan['directed'] = True
        # A check and a recording should compile the same localized actions,
        # targets, curves and holds. Exclude runtime measurements and paths
        # to take folders, which are different on each machine.
        plan['script_sha256'] = script_fingerprint(script, checks)
    return plan


def verify_pass(plan, beats, receipts, warmup=False, bottom=(), dust=(), sheet=(), settled=(), playback=(), typing=()):
    """Match events by cue, including overlapping actions and multiple sends."""
    actions = {b['cue']['id']: b for b in pass_beats(plan['beats'], warmup)}
    actual = {b['cue']: b['actual'] for b in beats}
    durations = {b['cue']: b.get('motionDuration', 0) for b in beats}
    if (len(beats) != len(actions) or actual.keys() != actions.keys()
            or any(b['action'] != actions[b['cue']]['action'] for b in beats)
            or any(a['actual'] > b['actual'] for a, b in zip(beats, beats[1:]))):
        raise ValueError('Client did not run the expected actions exactly once')
    if plan.get('legacy'):
        return actions

    targets = {key: action['typingTarget'] for key, action in actions.items() if 'typingTarget' in action}
    if targets:
        style = plan['motionProfile']['typing']
        if len(typing) != len(targets) or {e['cue']: e['target'] for e in typing} != targets:
            raise ValueError('Missing or duplicated client typing animation')
        for event in typing:
            if (event['strips'] < 1 or event['blur'] is not style['params']['blur']
                    or not math.isclose(event['glyph'], style['params']['glyph'])
                    or not math.isclose(event['stagger'], actions[event['cue']].get('typingStagger', style['stagger']))):
                raise ValueError(f'Client typing differs from the shared profile for {event["cue"]}')

    expected = {}
    for key, action in actions.items():
        if action['cue'].get('sends'):
            expected[key] = 'enqueued'
        if action['cue'].get('tracksMessage'):
            expected[key] = 'shortcut' if action['action'] == 'tap' else 'received'
        if 'replyFromHistory' in action['cue'] or (action.get('name') == 'deliver' and action['cue'].get('tracksEffect')):
            expected[key] = 'received'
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
        if event in ('enqueued', 'shortcut') and actions[key]['cue'].get('messageCount', len(ids)) != len(ids):
            raise ValueError(f'Unexpected message count for {key}')
        if event == 'removed':
            if not set(ids) <= owned:
                raise ValueError('Removal includes messages outside the current pass')
            owned.difference_update(ids)
        else:
            if not seen.isdisjoint(ids):
                raise ValueError('Message reused by a different action')
            seen.update(ids)
            if event == 'shortcut':
                owned.update(ids)
            if event == 'received':
                if len(ids) != 1:
                    raise ValueError(f'Expected a single incoming reply for {key}')
                owned.update(ids)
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
        raise ValueError('Pass messages still present after cleanup')
    openings = {key for key, action in actions.items() if 'glassIn' in action['cue'].get('native', [])}
    if {e['cue'] for e in sheet} != openings:
        raise ValueError('Missing or unexpected glass sheet callbacks')
    for key in openings:
        events = [e for e in sheet if e['cue'] == key]
        # A later dismissal belongs to the same picker. Keep its callbacks
        # separate so tab readiness only depends on the opening.
        scale = actions[key].get('glassDismissalScale')
        if scale is not None:
            closing = events[-2:]
            events = events[:-2]
            if (not events or [e['event'] for e in closing] != ['closing', 'closed']
                    or not events[-1]['at'] <= closing[0]['at'] < closing[1]['at'] <= plan['frames'] / FPS
                    or any(not math.isclose(e.get('durationScale', 0), scale) for e in closing)):
                raise ValueError(f'Invalid native glass dismissal for {key}')
        phases = ['opening', 'opened']
        if actions[key]['cue'].get('preloadTab'):
            phases.append('preloaded')
        if ([e['event'] for e in events] != phases or not actual[key] <= events[0]['at'] < events[1]['at']
                or not events[1]['at'] <= events[-1]['at'] <= plan['frames'] / FPS):
            raise ValueError(f'Invalid glass transition for {key}')
        if 'motionProfile' in plan and any(e.get('durationScale') != plan['motionProfile']['durationScale']
                                           for e in events):
            raise ValueError(f'Incorrect glass timing for {key}')
        completed[key] = events[1]
        for child, action in actions.items():
            cue = action['cue']
            if cue.get('when') != key or not cue.get('settled'):
                continue
            stable = [e['at'] for e in settled if e['id'] == child]
            if (len(stable) != 1 or stable[0] < events[1]['at'] + .029
                    or actual[child] + .003 < max(events[-1]['at'], stable[0] + cue.get('delay', 0))):
                raise ValueError(f'{child} did not wait for a stable target and its hold after {key}')
    batches = {key for key, action in actions.items() if action.get('nativeDust')}
    if len(dust) != 2 * len(batches) or {e['cue'] for e in dust} != batches:
        raise ValueError('Missing or unexpected native dust callbacks')
    for key in batches:
        events = [e for e in dust if e['cue'] == key]
        if ([e['event'] for e in events] != ['started', 'finished']
                or any(sorted(e['ids']) != sorted(completed[key]['ids']) for e in events)
                or not actual[key] <= events[0]['at'] < events[1]['at'] <= plan['frames'] / FPS):
            raise ValueError('Native deletion must animate the whole batch together and finish inside the clip')
    effects = {k for k, action in actions.items() if action['cue'].get('tracksEffect')}
    starts = {event['id']: event['at'] for event in playback}
    if len(playback) != len(effects) or starts.keys() != effects:
        raise ValueError('Missing or duplicate native effect start')
    for event in playback:
        if not actual[event['id']] <= event['at'] < plan['frames'] / FPS:
            raise ValueError('Effect started outside its visible cue')
        if not warmup and (event['frames'] <= 0 or event['fps'] <= 0):
            raise ValueError('Uncached effect on the recording pass')
    finished = {e['cue']: e['at'] for e in dust if e['event'] == 'finished'}
    for key, action in actions.items():
        cue = action['cue']
        gate = cue.get('settled', '')
        if gate.startswith(('@effect:', '@dust:')):
            source = starts[gate[8:]] if gate.startswith('@effect:') else finished[gate[6:]]
            checks = [e['at'] for e in settled if e['id'] == key]
            if (len(checks) != 1 or checks[0] < max(source, completed[cue['when']]['at'])
                    or actual[key] + .003 < checks[0] + cue.get('delay', 0)):
                raise ValueError(f'{key} did not wait for {gate}')
    required = {key for key, action in actions.items() if action['cue'].get('checkBottom')}
    if len(bottom) != len(required) or {row['cue'] for row in bottom} != required:
        raise ValueError('Missing or unexpected chat position checks')
    for row in bottom:
        # demoHistoryMessage(0) reports the last content bubble. A chain of
        # service notices moves it up but never replaces the checklist.
        source = actions[row['cue']]['cue'].get('when')
        while source and actions[source].get('name') == 'remoteTodoCompletion':
            source = actions[source]['cue'].get('when')
        parent = completed.get(source)
        if not math.isfinite(row['gap']) or row['gap'] < 0:
            raise ValueError('Latest message covered by the composer')
        if parent and parent['event'] in ('received', 'confirmed', 'shortcut') and row['id'] not in parent['ids']:
            raise ValueError('Expected a different message at the bottom of the chat')
    for key, action in actions.items():
        cue = action['cue']
        if 'when' in cue and actual[key] + .003 < completed[cue['when']]['at'] + cue.get('delay', 0):
            raise ValueError(f'{key} ran before native completion')
        parent = cue.get('after', cue.get('overlap'))
        base = actual[parent] if parent else cue.get('at', -math.inf)
        if 'after' in cue and 'motionProfile' in plan:
            base += durations[parent]
        if actual[key] + .003 < max(base + cue.get('delay', 0), cue.get('earliest', -math.inf)):
            raise ValueError(f'{key} ran before its declared dependency')
        if 'latest' in cue and actual[key] > cue['latest'] + .021:
            raise ValueError(f'{key} missed its deadline')
    return actions


def verify_touches(actions, beats, taps):
    fingers = []
    collection_times = []
    for beat in beats:
        spec = actions[beat['cue']]
        if spec.get('hidden'):
            continue
        if spec.get('name') == 'giftCollection':
            # The tab reports its native center via a callback after the
            # command beat. Only the tap receipt carries those coordinates.
            collection_times.append(beat['actual'])
        if spec['action'] in FINGERS or (spec['action'] == 'back' and spec.get('hidden') is False and 'x' in beat):
            fingers.append((beat['actual'], beat['x'], beat['y']))
    actual = [(tap['t'], tap['x'], tap['y']) for tap in taps]
    for finger in fingers:
        if finger not in actual:
            raise ValueError('Touch log and client clock disagree')
        actual.remove(finger)
    # A legacy client could otherwise satisfy both cue times by lifting
    # and pressing again at the turnaround.
    expected = [(b['actual'], key) for b in beats for key in ('keepDown', 'resumeDrag')
                if actions[b['cue']].get(key)]
    logged = [(tap['t'], key) for tap in taps for key in ('keepDown', 'resumeDrag') if tap.get(key)]
    if expected != logged:
        raise ValueError('Drag contact differs from the directed gesture')
    for t in collection_times:
        hits = [(t, tap['x'], tap['y']) for tap in taps if tap['t'] == t and tap.get('kind') == 'tap']
        if len(hits) != 1 or hits[0] not in actual:
            raise ValueError('Missing or ambiguous collection tap')
        actual.remove(hits[0])
    # A programmatic drag has a ring but no finger beat.
    rings = [beat['actual'] for beat in beats if actions[beat['cue']].get('dragRing')]
    if sorted(rings) != sorted(t for t, _, _ in actual):
        raise ValueError('Unexpected touch count or drag timing')
