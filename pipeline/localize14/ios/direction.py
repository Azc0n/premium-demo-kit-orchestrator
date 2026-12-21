"""One authored cue graph per feature, independent of the catalog timecodes."""
from copy import deepcopy
from native import P, read, write
from motion import load_profile, number, track

CROSS_SCREEN = {'last_seen': ('A', 'B'), 'message_privacy': ('S', 'C'), 'message_privacy_legacy': ('A', 'B')}


def prepare_story(prepare, lang, name, root):
    """Seed both sides in one offline account. Native navigation changes the viewpoint."""
    first, second = CROSS_SCREEN[name]
    a, strings, options = prepare(lang, name + '/' + first, root)
    b, _, extras = prepare(lang, name + '/' + second, root)
    dst = a.parent
    left, right = read(a/'script.json'), read(b/'script.json')
    owner, visitor = read(a/'profile.json'), read(b/'profile.json')

    def relocate(obj, side):
        if isinstance(obj, dict):
            return {k: relocate(v, side) for k, v in obj.items()}
        if isinstance(obj, list):
            return [relocate(v, side) for v in obj]
        if isinstance(obj, str) and obj.startswith('assets/'):
            return side + '/' + obj
        return obj

    owner = relocate(owner, first)
    visitor = relocate(visitor, second)
    lhs, rhs = left['beats'], right['beats']

    def open_screen(screen, peer=None, **params):
        beat = dict(action='open', screen=screen, params=dict(animated=True, **params))
        if peer:
            beat['peer'] = peer
        return beat

    for key in ('usefulHeight', 'stillBackground', 'menuBottom'):
        if key in right:
            left[key] = right[key]
    left['tail'] = 1.0
    if name == 'last_seen':
        peer = right['start']['peer']
        # The old crop used a fixed point. Anchor both the press and its
        # visual feedback to the live glass in the expanded profile.
        rhs[4]['target'] = 'profile.action:Message'
        left['beats'] = (lhs[:9] + [open_screen('profile', peer)] + rhs[1:7]
                         + [open_screen('settings', scroll=0)] + lhs[9:])
        # Privacy mutations are intentionally skipped by the settings warm-up.
        # Keep their dependent navigation together on the recording pass.
        for beat in left['beats'][9:17]:
            beat['warmup'] = False
    else:
        peer = right['start']['peer']
        # Only the public contact is shown on the receiving side. Preserve
        # the settings identity and avoid collisions in the peer name index.
        for key in ('arrivals', 'starsBalance', 'sendTime', 'sendTimeAdvances', 'emoji'):
            if key in visitor:
                owner[key] = visitor[key]
        owner['contacts'] = visitor['contacts'] + owner['contacts']
        left['warmup'] = True
        if name == 'message_privacy':
            # Rehearse the locked chat and price slider without spending Stars
            # or remembering the payment decision before the recorded pass.
            paid = [rhs[1], open_screen('chat', peer)] + rhs[3:14] + [open_screen('freshMessagePrivacy')]
            for beat in paid + [lhs[4]]:
                beat['warmup'] = False
            left['beats'] = (lhs[:2] + [open_screen('chat', peer, remember=True),
                              open_screen('resumeSettings')] + lhs[2:4] + paid + lhs[4:])
        else:
            # The legacy catalog used a taller intermediate crop. Rotate the
            # visible viewport around the same pivot as the paid preview.
            left.update(usefulHeight=603, stillBackground=True)
            # Keep the catalog's relative scroll. It follows the native
            # cosine track to its end without bezierPoint's 0.997 snap.
            preview = [open_screen('chat', peer), open_screen('settings', scroll=0)]
            # The catalog skips the privacy mutation during rehearsal. Keep
            # the dependent preview and final geometry in the live pass.
            for beat in preview + [lhs[7]]:
                beat['warmup'] = False
            left['beats'] = lhs[:7] + preview + lhs[7:]
    write(dst/'script.json', left)
    write(dst/'profile.json', owner)
    return dst, strings, {**options, **extras}


def compose(key, script, data):
    if key == 'more_upload':
        if not data.get('cues') or not data['checks'].get('attachments'):
            raise ValueError('Missing approved file timeline')
        return data
    path = P/'direction'/(key+'.json')
    if '/' in key or not path.is_file():
        raise ValueError(f'No whole-feature direction for {key}')
    spec = read(path)
    if spec.get('checks', {}).get('folderReorder'):
        # All remains selected. Keep the localized rows in the archive
        # until both drops have completed on the unchanged chat list.
        beats = script['beats']
        outward, back = [b for b in beats if b.get('name') == 'dragTab']
        restore, = [b for b in beats if b.get('name') == 'unarchiveFly']
        beats.remove(restore)
        beats.insert(beats.index(back) + 1, restore)
        if outward['params']['from'] != back['params']['from']:
            raise ValueError('Both drags must carry the same folder')
    if spec.get('checks', {}).get('badgeFlights'):
        from badge_flight import arm
        arm(script)
    if spec.get('checks', {}).get('article'):
        media, = (c['params'] for c in spec['cues'] if c.get('match') == 'richEditorAnimate')
        duration = media['headingDuration']
        track(dict(duration=duration, bezier=media['headingCurve']), 'article.heading')
        # The second line starts changing at 21.5% and the lead takes
        # two extra frames. Both must finish before the real text returns.
        number(media['headingBlend'], 'article.headingBlend', 1 / 60, .785 * duration - 2 / 60)
        if round(60 * duration) != spec['checks']['article']['headingFrames']:
            raise ValueError('Article heading duration does not match the frame count')
        # The editor can leave a global overlay controller registered after
        # dismissal. Finish the same cleanup used between rehearsal and capture.
        posts = [i for i, b in enumerate(script['beats']) if b.get('name') == 'richEditorSend']
        if len(posts) != 1:
            raise ValueError('Expected a single article send')
        script['beats'].insert(posts[0] + 1, dict(action='command', name='dismissOverlays', hidden=True))
    if key == 'wallpapers':
        # The old montage took the two visible themes from a separate pass.
        # The same two taps now drive the live preview and the touch rings.
        choices = [b for b in script['beats'] if b.get('name') == 'selectTheme']
        if [b['params']['emoticon'] for b in choices] != ['💜', '🎄', '🏠']:
            raise ValueError('Unexpected wallpaper preview sequence')
        for beat, x in ((choices[0], 291), (choices[2], 201)):
            beat.clear()
            beat.update(action='tap', x=x, y=469.5)
        # The gallery starts at 70% of a centred 268pt track. The old
        # relative pan started 43pt past the edge and lost 10pt to slop.
        dim, brighten = (b for b in script['beats'] if b['action'] == 'drag')
        edge = dict(x=254.6, y=442)
        turn = dict(x=126, y=442)
        dim.update({'from': edge, 'to': turn, 'hidden': False})
        brighten.update({'from': turn, 'to': edge, 'hidden': False})
    if key == 'voice_to_text':
        # Focus the real button before the first tap on the incoming voice.
        beats = script['beats']
        incoming = [i for i, b in enumerate(beats) if b.get('name') == 'deliver']
        if ([beats[i]['params']['message'] for i in incoming] != [0, 1]
                or [b.get('target') for b in beats if b['action'] in ('tap', 'longPress')]
                != ['chat.message[0].transcribe'] * 2 + ['composer.mic', 'chat.message[0].transcribe']):
            raise ValueError('Expected two arrivals, three transcriptions and a microphone hold')
        hint = incoming[0] + 1
        if beats[hint].get('name') != 'voiceTranscriptionHint':
            beats.insert(hint, dict(action='command', name='voiceTranscriptionHint', hidden=True))
    if key == 'translations':
        # The banner opens a chat containing the dragon. Drive that existing
        # sticker in place using the client's cached TGS frames in both passes.
        beats = script['beats']
        banner, = (i for i, b in enumerate(beats) if b.get('name') == 'deliverIncomingMessage')
        if beats[banner + 1]['action'] != 'tap' or beats[banner + 2]['action'] != 'scroll':
            raise ValueError('Expected the notification tap and the group history')
        beats.insert(banner + 2, dict(action='command', name='playSticker', hidden=True))
    if key == 'animated_emoji':
        beats = script['beats']
        # Keep the localized catalog's story, including the pack tab and
        # its selected tile. Only rephase the inline renderers at the seam.
        if [b.get('target') for b in beats if b['action'] in ('tap', 'scroll')] != [
                'composer.emoji', 'emoji', 'emoji.tile:Telemoji:1',
                'emoji.tab:FredThePug', 'emoji.tile:FredThePug:16', 'composer.send', 'composer.keyboard']:
            raise ValueError('Expected the catalog emoji keyboard, pack and send controls')
        for index, beat in reversed(list(enumerate(beats))):
            # Keep both animated attachments on the original baseline. The
            # longer Kazakh translation wraps the frog during its flight.
            if (script.get('language') == 'kk' and beat['action'] == 'type'
                    and beat.get('text', '').strip() == 'Ұмытып кете жаздаппын'):
                beat['text'] = 'Ұмыта жаздаппын '
            if beat.get('name') == 'playSticker':
                beats.insert(index + 1, dict(action='command', name='restartInlineEmoji', hidden=True))
    beats = script['beats']
    if len(spec['cues']) != len(beats):
        raise ValueError(f'{key}: changed action count')
    profile = load_profile('expressive')
    for cue, beat in zip(spec['cues'], beats):
        if cue.pop('nativeFilter', False):
            # Keep the catalog's localized tag. Observe the normal filter
            # transaction instead of preparing a picture of the history.
            chip = beat.get('params', {}).get('chip')
            if cue.get('match') != 'tagFilterCrossfade' or beat.get('name') != cue['match'] or not chip:
                raise ValueError(f'{key}: expected a tag filter for {cue["id"]}')
            cue['match'] = beat['name'] = 'observeTagFilter'
            beat['params'] = dict(chip=chip)
        if cue.pop('nativePanel', False):
            # Keep the localized pack and offset. A regular scroll gives the
            # scheduler the real end time, including the shared motion scale.
            params = beat.get('params', {})
            if (cue.get('match') != 'scrollReactionPanel' or beat.get('name') != 'scrollReactionPanel'
                    or not params.get('section') or 'duration' not in params):
                raise ValueError(f'{key}: expected a reaction pack scroll for {cue["id"]}')
            cue['match'] = beat['action'] = 'scroll'
            del beat['name']
            beat['target'] = 'reactionPanel'
            beat['duration'] = params.pop('duration')
            params.pop('easing', None)
            params['nativeScroll'] = True
        if cue.pop('systemKeyboard', False):
            if cue.get('match') != 'keyboardInCrop' or beat.get('name') != 'keyboardInCrop':
                raise ValueError(f'{key}: expected a cropped keyboard for {cue["id"]}')
            cue['match'] = beat['name'] = 'openKeyboard'
            # Keep the send menu in the video. The actual iOS input height
            # takes precedence over this minimum inset in the chat layout.
            script['usefulHeight'] = spec['checks']['keyboard']['menuBottom']
        if cue.pop('deleteBatch', False):
            # Keep the localized catalog intact. In a directed story the
            # acknowledgement and dust must cover exactly this pass's IDs.
            if cue.get('match') not in ('clearChat', 'slideReset') or beat.get('name') != cue['match']:
                raise ValueError(f'{key}: expected a chat cleanup for {cue["id"]}')
            if beat['name'] == 'slideReset':
                beat.pop('params', None)
            cue['match'] = beat['name'] = 'deleteSent'
            cue.setdefault('params', {}).update(includeIncoming=True, dust=True)
        if cue.pop('deleteOutgoing', False):
            if cue.get('match') != 'slideReset' or beat.get('name') != 'slideReset':
                raise ValueError(f'{key}: expected a history slide for {cue["id"]}')
            # Only the outgoing bubble belongs to this action. Let Telegram
            # close its gap without translating a snapshot of the entire chat.
            cue['match'] = beat['name'] = 'deleteSent'
            beat['params'] = dict(dust=True, includeIncoming=False)
        if cue.pop('ring', False):
            if beat['action'] != 'tap':
                raise ValueError(f'{key}: expected a tap for {cue["id"]}')
            # Ring visibility is independent of the client dispatch method.
            beat['hidden'] = False
        role = cue.pop('role', None)
        if role:
            window = cue.pop('window', .32)
            cue['stage'] = dict(role=role, peak=profile['curves'][role]['quint'], window=window)
        if cue.get('match') in ('cardPop','dragTab','switchChat','scrollReactionPanel','slideReset'):
            params = beat.setdefault('params', {})
            for prop in ('duration', 'up', 'down', 'fade'):
                if prop in params:
                    params[prop] *= profile['durationScale']
    # A directed attachment tab already drives its own native animation.
    # Retiming unrelated layers just to require a stage breaks glass dismissal.
    openings = {c['id'] for c in spec['cues'] if 'glassIn' in c.get('native', ())}
    directed_tab = any(c.get('when') in openings and c.get('match') == 'tap'
                       and 'bounce' in c.get('native', ())
                       and 'bounce' in spec.get('motion', {}).get(c['id'], {})
                       for c in spec['cues'])
    if not any('settled' in c for c in spec['cues']) or not (directed_tab or any('stage' in c for c in spec['cues'])):
        raise ValueError(f'{key}: missing an interface gate or native movement')
    image = spec.get('checks', {}).get('keyboardImage')
    if image:
        commands = [beat.get('name') for beat, cue in zip(beats, spec['cues']) if not cue.get('omit')]
        if ('keyboard' in spec['checks'] or commands.count('keyboardInCrop') != 1
                or {'openKeyboard', 'keyboardSlide'}.intersection(commands)
                or script.get('usefulHeight') != image['top']):
            raise ValueError(f'{key}: expected one keyboard image at the chat boundary')
    if 'keyboard' in spec.get('checks', {}):
        commands = [beat.get('name') for beat, cue in zip(beats, spec['cues']) if not cue.get('omit')]
        if commands.count('openKeyboard') != 1 or {'keyboardInCrop', 'keyboardSlide'}.intersection(commands):
            raise ValueError(f'{key}: the keyboard must remain live')
        keyboard = spec['checks']['keyboard']
        if 'dismiss' in keyboard:
            # UIKit's dock can differ between system keyboard layouts. Keep
            # the same exact height for the inset and both capture checks.
            tops = keyboard.pop('topByLanguage', {})
            keyboard['top'] = tops.get(script.get('language'), keyboard['top'])
            # Keep the docked inset across the one layout between the picker
            # closing and UIKit reporting the returning software keyboard.
            script['usefulHeight'] = keyboard['top']
    script['tail'] = max(.55, script.get('tail', 0))
    return {**data, 'motionProfile': 'expressive', **spec}


def verify_client_effects(plan, report, turns, flights):
    """Validate opt-in client effects against the captured events, including the final turn."""
    live = [b for b in plan['beats'] if not b.get('warmupOnly')]
    expected = [(b['cue']['id'], b['storyTurn']) for b in live if 'storyTurn' in b]
    if [(t['id'], t['direction']) for t in turns] != expected:
        raise ValueError('Missing or out-of-order Stories transitions')
    times = {b['cue']: b['actual'] for b in report['beats']}
    durations = {b['cue']: b['motionDuration'] for b in report['beats'] if 'motionDuration' in b}
    end = report['frames'] / 60
    for turn in turns:
        if turn['id'] in durations and abs(durations[turn['id']] - turn['duration']) > .00051:
            raise ValueError('Stories transition differs from scheduled motion')
        if not (times[turn['id']] <= turn['at'] and 0 < turn['duration'] <= end - turn['at'] + .002):
            raise ValueError('Incomplete Stories transition')
    # A payment alert can separate the button press from the actual send.
    # The effect must start on enqueue, never on opening the dialog.
    pending = False
    sends = []
    for beat in live:
        if beat.get('paymentStars'):
            if pending:
                raise ValueError('Overlapping payment gestures')
            pending = True
        if pending and beat['cue'].get('sends'):
            sends.append(beat['cue']['id'])
            pending = False
    if pending or [flight['id'] for flight in flights] != sends:
        raise ValueError('Missing or duplicate native payment stars')
    enqueue = {m['cue']: m['at'] for m in report['messages'] if m['event'] == 'enqueued'}
    for flight in flights:
        boundary = next((t['at'] for t in turns if t['at'] >= flight['at']), end)
        if (flight['count'] < 1 or flight['burstFrames'] < 1
                or not enqueue[flight['id']] <= flight['at'] < flight['end'] <= boundary):
            raise ValueError('Payment stars missing or outside the active chat')
    return dict(story_turns=turns, payment_stars=flights)


def verify_direction(plan, report, stages, navigation):
    """Require the installed client to acknowledge the graph it actually executed."""
    live = {b['cue']['id']: b for b in plan['beats'] if not b.get('warmupOnly')}
    expected = {i: b['cue']['stage']['role'] for i, b in live.items() if 'stage' in b['cue']}
    if len(stages) != len(expected) or {e['cue']: e['role'] for e in stages} != expected:
        raise ValueError('Missing native motion receipts. Check the installed demo build')
    for stage in stages:
        key = stage['cue']
        move = report['motion'].get(key, {}).get('move')
        # A scheduled beat alone cannot prove the native layers were retimed.
        if move and live[key].get('name') == 'dismissOverlays':
            if not stage['layers'] or abs(stage['longest'] - move['duration']) > .001:
                raise ValueError(f'Native dismissal duration mismatch for {key}')
    gates = {i for i, b in live.items() if 'settled' in b['cue']}
    if not gates or {e['id'] for e in report['settled']} != gates:
        raise ValueError('Incomplete interface readiness checks')
    opens = {i for i,b in live.items() if b['action']=='open' and i in expected}
    if {e['id'] for e in navigation} != opens:
        raise ValueError('An on-screen navigation did not finish')
    durations = [e['longest'] for e in stages if e['layers'] > 0]
    gestures = [k for k, v in report['motion'].items() if 'move' in v]
    if not durations and not gestures and not report['transitions']:
        raise ValueError('No directed motion on this recording')
    actions = [e for e in report['beats'] if live[e['cue']]['action'] != 'end' and
               live[e['cue']].get('name') != 'logGeometry']
    if any(e['actual'] >= report['frames']/60 for e in actions):
        raise ValueError('A story action fell outside the visible recording')
    for event in actions:
        beat = live[event['cue']]
        length = max(beat.get('dragDuration', 0), event.get('motionDuration', 0))
        if event['actual'] + length > report['frames']/60 + .002:
            raise ValueError(f'Gesture {event["cue"]} ended outside the visible recording')
    return dict(continuous=True, stages=stages, navigation=navigation,
                layers=sum(e['layers'] for e in stages), gestures=gestures,
                dependencies=sum('at' not in b['cue'] for b in live.values()),
                settled=len(gates))
