import copy
import gzip
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from direction import CROSS_SCREEN, compose, prepare_story, verify_client_effects, verify_direction
from native import P, R, prepare_translation_history, read, stage_voice_reaction, write
from scenario import apply_timeline, initial_history, script_fingerprint


class DirectedTests(unittest.TestCase):
    def test_resolved_sticker_path_is_portable_and_client_keeps_absolute_path(self):
        script = read(P/'catalog.json')['rich_formatting']['script']
        expected = script_fingerprint(script, {})
        params, = [b['params'] for b in script['beats'] if 'directTGS' in b.get('params', {})]
        path = str(R / params['directTGS'].removeprefix('@root/'))
        params['directTGS'] = path
        self.assertEqual(script_fingerprint(script, {}), expected)
        self.assertEqual(params['directTGS'], path)
        params['directTGS'] = str(Path(path).with_name('other.tgs'))
        self.assertNotEqual(script_fingerprint(script, {}), expected)

    def test_wallpapers_uses_two_live_swatches_and_one_round_trip_on_the_slider(self):
        take = read(P/'catalog.json')['wallpapers']
        script, profile = take['script'], take['profile']
        plan = apply_timeline(script, profile, directed=True)
        self.assertTrue(plan['checks']['wallpaperGallery'])
        beats = script['beats']
        taps = [b for b in beats if b['action'] == 'tap']
        self.assertEqual([b['cue']['id'] for b in taps], [
            'profile', 'more', 'wallpaper', 'purple', 'home', 'photos', 'paris', 'night', 'apply'])
        self.assertFalse(any(b.get('hidden') for b in taps))
        self.assertEqual([t['emoticon'] for t in profile['chatThemes'][2:4]], ['🏠', '💜'])
        self.assertEqual([(b['x'], b['y']) for b in taps[3:5]], [(291, 469.5), (201, 469.5)])
        self.assertEqual(taps[7]['cue']['stage']['role'], 'large')
        self.assertLess(taps[7]['cue']['stage']['window'], .15)  # Leave the delayed intensity ramp alone.
        self.assertFalse(any(b.get('name') == 'selectTheme' for b in beats))
        for beat in beats:
            if beat['action'] in ('scroll', 'swipe'):
                self.assertLess(beat['cue']['at'], 0)
        dim, brighten = [b for b in beats if b['action'] == 'drag']
        self.assertAlmostEqual(dim['from']['x'], 67 + 268 * .70)
        self.assertEqual(dim['from']['y'], 442)
        self.assertTrue(dim['params']['keepDown'])
        self.assertTrue(brighten['params']['resumeDrag'])
        flags = [b for b in plan['beats'] if b['action'] == 'drag']
        self.assertTrue(flags[0]['keepDown'] and flags[1]['resumeDrag'])
        self.assertLess(dim['to']['x'], dim['from']['x'])
        self.assertEqual((dim['from'], dim['to']), (brighten['to'], brighten['from']))
        for beat in (dim, brighten):
            self.assertFalse(beat.get('hidden'))
            self.assertGreater(beat['motion']['move']['duration'], 0)

    def test_wallpapers_waits_for_the_heart_and_loops_the_sticker(self):
        take = read(P/'catalog.json')['wallpapers']
        script, profile = take['script'], take['profile']
        plan = apply_timeline(script, profile, directed=True)
        steps = {b['cue']['id']: b for b in script['beats']}
        reply, fire = steps['reply'], steps['fire']
        self.assertEqual((reply['name'], fire['name']), ('deliver', 'playEmojiEffect'))
        self.assertTrue(reply['cue']['tracksMessage'])
        self.assertEqual(fire['cue']['when'], 'reply')
        self.assertEqual(fire['params']['emoji'], profile['arrivals'][reply['params']['message']]['text'])
        self.assertEqual(steps['reset']['name'], 'resetWallpaperChat')
        self.assertEqual(plan['checks']['loop'], [steps[k]['params']['label'] for k in ('start', 'finish')])
        sticker = steps['sticker']['params']
        self.assertTrue(sticker['renderServer'])
        self.assertEqual(sticker['period'], plan['frames'])
        cycles = sticker['period'] * sticker['rate'] / 180
        self.assertGreaterEqual(cycles, 1)
        self.assertAlmostEqual(cycles, round(cycles))

    def test_voice_story_tracks_two_real_arrivals_and_one_mic_send(self):
        take = read(P/'catalog.json')['voice_to_text']
        script, profile = take['script'], take['profile']
        self.assertEqual([m['media']['type'] for m in profile['arrivals']], ['voice', 'round'])
        self.assertEqual([m['media']['type'] for m in profile['contacts'][0]['messages']], ['photo', 'sticker'])
        plan = apply_timeline(script, profile, directed=True)
        steps = {b['cue']['id']: b for b in script['beats']}
        sticker = steps['singer']['params']
        self.assertEqual((sticker['period'], sticker['rate'], sticker['renderServer']), (plan['frames'], 1, True))
        self.assertEqual((sticker['frame'] - 60 * steps['singer']['cue']['at']) % 180, 0)
        self.assertEqual(sticker['period'] % 180, 0)
        for index, (source, target) in enumerate([('voice', 'hint'), ('video', 'videoText')]):
            self.assertEqual(steps[source]['params']['message'], index)
            self.assertTrue(steps[source]['cue']['tracksMessage'])
            self.assertNotIn('tracksEffect', steps[source]['cue'])
            self.assertEqual(steps[target]['cue']['when'], source)
            self.assertEqual(steps[target]['cue']['settled'], 'chat.message[0].transcribe')
        self.assertEqual(steps['hint']['name'], 'voiceTranscriptionHint')
        self.assertEqual(steps['hint']['params'], {'liveButton': True, 'duration': .75})
        self.assertTrue(plan['checks']['directCapture'])
        self.assertEqual(profile['voiceToText']['previewRate'], .4)
        theme, = profile['chatThemes']
        self.assertEqual(profile['contacts'][0]['chatTheme'], theme['emoticon'])
        self.assertEqual(theme['accent'], '8758C5')
        self.assertEqual(theme['wallpaperPath'], profile['contacts'][0]['wallpaperPath'])
        self.assertNotIn('messageColors', theme)
        self.assertTrue(profile['arrivals'][1]['media']['path'].endswith('/lane-video.mp4'))
        for key in ('voiceText', 'videoText', 'replyText'):
            self.assertTrue(steps[key]['params']['pressControl'])
        self.assertEqual(plan['checks']['loop'], [steps[k]['params']['label'] for k in ('start', 'finish')])
        self.assertNotIn('start', plan['checks']['loop'])
        self.assertGreater(steps['voiceText']['cue']['delay'], steps['hint']['params']['duration'])
        self.assertEqual(steps['record']['target'], 'composer.mic')
        self.assertEqual(steps['confirm']['params'], {'newest': True, 'read': True})
        self.assertEqual(steps['replyText']['cue']['when'], 'confirm')
        self.assertEqual(steps['thumb']['params']['emoji'], '👍')
        self.assertFalse(steps['thumb']['params']['big'])
        self.assertEqual(profile['reportDemo']['reactionPack'], 'voice-reactions')
        duration = plan['checks']['voiceProgressFrames'] / 60
        self.assertGreaterEqual(duration, 118 / 60)
        self.assertEqual([msg['media']['transcriptionDelay'] for msg in profile['arrivals']],
                         [duration, duration])
        self.assertEqual(profile['voiceToText']['outgoingDelay'], duration)
        self.assertGreater(steps['record']['cue']['delay'], duration)
        self.assertGreater(steps['thumb']['cue']['delay'], duration)
        self.assertGreaterEqual(steps['fade']['cue']['delay'], 61 / 60)
        self.assertEqual(steps['cleanup']['params'], dict(dust=True, loadedBatch=True, includeIncoming=True))
        self.assertEqual(steps['finish']['cue']['settled'], '@dust:cleanup')
        self.assertFalse(any(b.get('name') == 'slideReset' for b in script['beats']))

    def test_voice_reaction_uses_one_animated_center(self):
        with tempfile.TemporaryDirectory() as work:
            stage_voice_reaction(Path(work))
            root = Path(work)/'voice-reactions'/'👍'
            self.assertFalse(list(root.glob('*.webp')))
            with gzip.open(root/'Reaction MINI.tgs') as src:
                press = json.load(src)
            self.assertEqual(press['fr'], 60)
            original = P.parents[1]/'clips/voice_to_text/assets/thumbsup-activate.tgs'
            self.assertEqual((root/'Reaction MINI.tgs').read_bytes(), original.read_bytes())
            with gzip.open(root/'SUPER.tgs') as src:
                around = json.load(src)
            self.assertEqual(around['layers'], [])
            self.assertEqual(around['op'], press['op'])

    def test_translations_keeps_the_two_chats_and_real_language_menu(self):
        take = read(P/'catalog.json')['translations']
        script = take['script']
        original = copy.deepcopy(script['beats'])
        for beat in script['beats']:
            beat['t'] = 0  # Old timestamps must not decide which scroll to remove.
        prepare_translation_history(script, 'en')
        plan = apply_timeline(script, take['profile'], directed=True)
        self.assertTrue(plan['warmup'])
        self.assertEqual(plan['checks']['loop'], ['t0', 'end'])
        steps = {b['cue']['id']: b for b in script['beats']}
        self.assertEqual(steps['banner']['params'], original[5]['params'])
        self.assertEqual(steps['dragon']['params'], dict(frame=0, renderServer=True))
        self.assertEqual(steps['dragon']['cue']['overlap'], 'nextChat')
        self.assertNotIn('stage', steps['language']['cue'])
        self.assertNotIn('delay', steps['replies']['cue'])
        self.assertEqual(steps['resetTranslation']['params']['peer'], script['start']['peer'])
        self.assertEqual(steps['pop']['params']['repin'], dict(toMessage=2, topOffset=150))
        taps = [b for b in script['beats'] if b['action'] == 'tap']
        self.assertEqual([b.get('target') for b in taps], [
            'chat.translateBar', None, 'chat.translateBar', 'chat.translateMenu',
            'contextMenu.item:Choose Another Language', 'contextMenu.item:Arabic'])
        self.assertEqual((taps[1]['x'], taps[1]['y']), (201, 95))
        for b in taps:
            self.assertFalse(b.get('hidden'))
            if b.get('target'):
                self.assertEqual(b['cue']['settled'], b['target'])
        scrolls = [b for b in script['beats'] if b['action'] == 'scroll']
        self.assertEqual([b.get('by') for b in scrolls], [980, -923, None])
        self.assertEqual(scrolls[-1]['params']['topOffset'], 303)
        self.assertEqual([round(b['motion']['move']['duration'] * 60) for b in scrolls], [100, 60, 27])
        self.assertEqual(steps['banner']['cue']['overlap'], 'returnPost')
        self.assertLess(steps['banner']['cue']['delay'], steps['returnPost']['motion']['move']['duration'])
        self.assertEqual(steps['pop']['cue']['after'], 'resetTranslation')

    def test_todo_keeps_the_catalog_story_and_waits_for_each_mark(self):
        take = read(P/'catalog.json')['todo']
        script = take['script']
        catalog_speed = script['dustSpeed']
        original = [(b.get('target'), b.get('text')) for b in script['beats'] if b.get('target')]
        plan = apply_timeline(script, take['profile'], directed=True)
        self.assertEqual(original, [(b.get('target'), b.get('text')) for b in script['beats'] if b.get('target')])
        self.assertEqual(plan['frames'], 696)
        self.assertTrue(plan['warmup'])
        self.assertTrue(script['dustServiceMessages'])
        steps = {b['cue']['id']: b for b in script['beats']}
        self.assertEqual(steps['attach']['cue']['native'], ['glassIn'])
        self.assertEqual(steps['checklist']['cue']['when'], 'attach')
        self.assertIn('bounce', steps['checklist']['motion'])
        self.assertAlmostEqual(steps['attach']['params']['glassDismissalScale'], 1.0)
        prepared = next(b for b in plan['beats'] if b['cue']['id'] == 'attach')
        self.assertAlmostEqual(prepared['glassDismissalScale'], 1.0)
        self.assertNotIn('stage', steps['send']['cue'])
        self.assertEqual(steps['send']['motion'], {'hold': .05})
        self.assertEqual(steps['send']['target'], 'todo.done')
        self.assertNotIn('textSend', script)
        self.assertAlmostEqual(script['historySend']['duration'] * 60, 24.0, places=3)
        self.assertEqual(script['historySend']['bezier'][-1], 1.0)
        self.assertEqual(steps['confirm']['cue']['when'], 'send')
        self.assertEqual([b['typingStagger'] for b in plan['beats'] if b['action'] == 'type'],
                         [.031] + [.018] * 5)
        tasks = [b for b in plan['beats'] if 'task' in b]
        self.assertEqual([b['task']['member'] for b in tasks], ['Alice', 'Martin Lee', 'Patrick Brown', 'Alice', 'Emily'])
        self.assertEqual([b['task']['item'] for b in tasks], [1, 2, 3, 4, 5])
        self.assertEqual([b['cue']['earliest'] for b in tasks], [5.5, 6, 6.5, 7, 7.5])
        self.assertEqual([b['cue']['when'] for b in tasks], ['confirm', 'done1', 'done2', 'done3', 'done4'])
        self.assertTrue(all(b['cue']['messageCount'] == 1 for b in tasks))
        self.assertFalse(any(b.get('name') in ('clearChat', 'freezeHistory') for b in script['beats']))
        # Match the catalog sweep itself. Moving the removal later with the
        # old speed would leave the card disappearing in only eight frames.
        self.assertAlmostEqual(script['dustSpeed'], catalog_speed)
        self.assertEqual(round(steps['cleanup']['cue']['earliest'] * 60), 517)
        self.assertGreater(script['duration'] - steps['cleanup']['cue']['earliest'], 4 / catalog_speed + .1)
        # Rephase the 150-frame sticker while it is completely out of view.
        first, back = steps['party'], steps['returnParty']
        self.assertLess(steps['done5']['cue']['earliest'], back['cue']['at'])
        self.assertLess(back['cue']['at'], steps['cleanup']['cue']['earliest'])
        start_phase = first['params']['frame'] - round(60 * first['cue']['at'])
        end_phase = back['params']['frame'] + plan['frames'] - round(60 * back['cue']['at'])
        self.assertEqual(start_phase % 150, end_phase % 150)
        self.assertEqual(steps['cleanup']['cue']['when'], 'done5')
        self.assertEqual(steps['cleanup']['name'], 'deleteSent')
        self.assertEqual(steps['cleanup']['params'], dict(dust=True, loadedBatch=True, includeIncoming=True))
        self.assertEqual(steps['finish']['cue']['settled'], '@dust:cleanup')

    def test_attachment_without_retiming_still_needs_a_connected_native_track(self):
        take = read(P/'catalog.json')['todo']
        for field in ('opening', 'track', 'dependency'):
            spec = read(P/'direction/todo.json')
            steps = {c['id']: c for c in spec['cues'] if 'id' in c}
            if field == 'opening':
                del steps['attach']['native']
            elif field == 'track':
                del spec['motion']['checklist']['bounce']
            else:
                steps['checklist']['when'] = 'start'
            with self.subTest(field=field), patch('direction.read', return_value=spec):
                with self.assertRaisesRegex(ValueError, 'missing an interface gate or native movement'):
                    compose('todo', copy.deepcopy(take['script']), {})

    def test_saved_tags_keeps_the_catalog_toggle_and_one_native_scroll(self):
        take = read(P/'catalog.json')['saved_tags']
        script = take['script']
        original = [b.get('target') for b in script['beats']]
        plan = apply_timeline(script, take['profile'], directed=True)
        self.assertEqual(original, [b.get('target') for b in script['beats']])
        self.assertEqual(plan['frames'], 601)
        self.assertEqual(plan['checks']['loop'], ['t0', 'end'])
        self.assertTrue(plan['warmup'])
        steps = {b['cue']['id']: b for b in script['beats']}
        self.assertFalse(steps['apply']['warmup'])
        self.assertTrue(steps['rehearse']['warmupOnly'])
        self.assertEqual(steps['menu']['target'], 'chat.message[0]')
        self.assertEqual(steps['apply']['target'], 'reactions.item:t05✅')
        graph = {b['cue']['id']: b for b in plan['beats']}
        self.assertEqual(graph['apply']['reactionFlightFrames'], 30)
        self.assertEqual(steps['apply']['params']['menuFrames'], 23)
        self.assertEqual(steps['apply']['params']['landingScale'], 1.4)
        self.assertEqual([b['cue']['id'] for b in plan['beats'] if b.get('nativeScroll')], ['browse'])
        self.assertAlmostEqual(steps['browse']['motion']['move']['duration'] * 60, 61, places=4)
        self.assertEqual(steps['browse']['params']['toItem'], 'searchTags.item:t03🔑')
        for state in ('On', 'Off'):
            tap = steps['filter' + state]
            self.assertEqual(tap['cue']['stage']['role'], 'large')
            prepare = steps['prepare' + state]
            self.assertEqual(prepare['name'], 'observeTagFilter')
            self.assertEqual(prepare['params'], dict(chip='t05✅'))
            self.assertEqual(tap['target'], 'searchTags.item:t05✅')
            self.assertEqual(tap['cue']['after'], 'prepare' + state)
            self.assertGreaterEqual(tap['cue']['delay'], .20)

    def test_private_sharing_hides_the_chat_until_the_reset_is_over(self):
        take = read(P/'catalog.json')['pm_noforwards']
        script = take['script']
        original = [b.get('target') for b in script['beats'] if b.get('target')]
        plan = apply_timeline(script, take['profile'], directed=True)
        self.assertEqual(original, [b.get('target') for b in script['beats'] if b.get('target')])
        self.assertTrue(plan['warmup'] and plan['checks']['blockedScreenshot'])
        self.assertEqual(plan['checks']['loop'], ['start', 'end'])
        cues = {b['cue']['id']: b for b in script['beats']}
        self.assertEqual(cues['playSticker']['params']['period'], plan['frames'])
        self.assertAlmostEqual(plan['frames'] * cues['playSticker']['params']['rate'], 800)
        self.assertEqual(cues['menu']['target'], 'chat.message[3]')
        self.assertEqual(cues['armMenu']['params']['noticeWave'], 1.0)
        # Native geometry, row motion and the footer must use the same clock.
        for key in ('profile', 'removeRestrictedItems'):
            self.assertNotIn('stage', cues[key]['cue'])
        self.assertEqual(cues['redHighlight']['params']['items'],
                         cues['removeRestrictedItems']['params']['items'])
        # Slow down the dismissal itself without delaying its start or the flash.
        close = cues['dismissOverlays']['cue']
        self.assertEqual(close['after'], 'removeRestrictedItems')
        self.assertAlmostEqual(close['delay'] * 60, 98, places=4)
        self.assertEqual(close['stage']['role'], 'large')
        self.assertEqual(cues['hideMessages']['cue']['after'], 'dismissOverlays')
        self.assertAlmostEqual(cues['hideMessages']['cue']['delay'] * 60, 9)
        self.assertAlmostEqual(cues['dismissOverlays']['motion']['move']['duration'] * 60, 33)
        self.assertEqual(plan['frames'], 828)
        # The preroll still lands on the first frame of the dinosaur's loop.
        sticker = cues['playSticker']['params']
        self.assertEqual((sticker['frame'] + round(30 * sticker['rate'])) % 160, 0)
        self.assertEqual(cues['resetNoForwards']['cue']['after'], 'hideMessages')
        self.assertEqual(cues['showMessages']['cue']['after'], 'resetNoForwards')
        # The protection change relayouts the chat and can restore history
        # opacity. Trigger it one tick before the return, after the hold.
        self.assertAlmostEqual(cues['showMessages']['cue']['delay'] * 60, 1, places=4)
        for cue, frames in [('hideMessages', 39), ('showMessages', 30)]:
            self.assertAlmostEqual(cues[cue]['motion']['move']['duration'] * 60, frames)
            self.assertNotIn('stage', cues[cue]['cue'])

    def test_legacy_privacy_turns_the_whole_display_with_no_payment(self):
        catalog = read(P/'catalog.json')

        def prepare(lang, key, root):
            folder = root/key
            folder.mkdir(parents=True)
            for name in ('script', 'profile'):
                write(folder/(name + '.json'), catalog[key][name])
            return folder, {}, {}

        with tempfile.TemporaryDirectory() as root:
            path, _, _ = prepare_story(prepare, 'en', 'message_privacy_legacy', Path(root))
            script = read(path/'script.json')
            plan = apply_timeline(script, read(path/'profile.json'), directed=True)

        self.assertTrue(plan['warmup'])
        self.assertEqual(script['usefulHeight'], 603)
        self.assertEqual(plan['checks']['loop'], ['t0', 'end'])
        visible = {b['cue']['id']: b for b in script['beats']}
        self.assertAlmostEqual(visible['scroll']['motion']['move']['duration'], 1.3)
        self.assertEqual(visible['itemListScroll4']['params']['by'], 635)
        self.assertNotIn('offset', visible['itemListScroll4']['params'])
        self.assertNotIn('bezier', visible['itemListScroll4']['params'])
        self.assertAlmostEqual(visible['itemListScroll4']['params']['duration'], 88/60, places=5)
        self.assertEqual(visible['visitor']['screen'], 'chat')
        self.assertEqual(visible['return']['screen'], 'settings')
        self.assertFalse(any(b.get('paymentStars') or b.get('storyTurn') for b in plan['beats']))
        flips = [b for b in plan['beats'] if b.get('screenFlip')]
        self.assertEqual([b['screenFlip']['direction'] for b in flips], ['left', 'right'])
        for beat in flips:
            self.assertFalse(beat['warmup'])
            self.assertFalse(visible[beat['cue']['id']]['params']['animated'])
            self.assertEqual(beat['screenFlip']['frames'], 48)
            self.assertEqual(beat['screenFlip']['easing'], 'easeInOutQuad')

    def test_paid_messages_warmup_and_live_effects(self):
        catalog = read(P/'catalog.json')

        def prepare(lang, key, root):
            folder = root/key
            folder.mkdir(parents=True)
            for name in ('script', 'profile'):
                write(folder/(name + '.json'), catalog[key][name])
            return folder, {}, {}

        with tempfile.TemporaryDirectory() as root:
            path, _, _ = prepare_story(prepare, 'en', 'message_privacy', Path(root))
            script = read(path/'script.json')
            plan = apply_timeline(script, read(path/'profile.json'), directed=True)

        self.assertTrue(plan['warmup'])
        self.assertEqual([b['cue']['id'] for b in plan['beats'] if b.get('warmup', True)],
                         ['logGeometry0', 'premium', 'preview', 'settings', 'charge', 'price', 'end'])
        self.assertEqual([b['text'] for b in script['beats'] if b['action'] == 'type'],
                         [b['text'] for b in catalog['message_privacy/C']['script']['beats'] if b['action'] == 'type'])
        self.assertEqual([b['params']['message'] for b in script['beats'] if b.get('name') == 'deliver'], [0, 1, 2])
        self.assertEqual([b['cue']['id'] for b in plan['beats'] if b.get('paymentStars')], ['send', 'sendAgain'])
        story_moves = {b['cue']['id']: b['motion']['move'] for b in script['beats']
                       if b.get('params', {}).get('storyTurn')}
        self.assertEqual(set(story_moves), {'preview', 'settings', 'visitor', 'return'})
        for move in story_moves.values():
            self.assertAlmostEqual(move['duration'] * 60, 36)
            self.assertEqual(move['bezier'], [.34, 0, .29, 1])
        turns = [dict(id=cue, direction=direction, at=at, duration=.6)
                 for cue, direction, at in [('preview', 'next', 1), ('settings', 'previous', 3),
                                             ('visitor', 'next', 6.5), ('return', 'previous', 16.2)]]
        flights = [dict(id=cue, at=at, end=at+2.15, count=5, burstFrames=90)
                   for cue, at in [('pay', 11.3), ('sendAgain', 13.9)]]
        report = dict(frames=plan['frames'], beats=[dict(cue=t['id'], actual=t['at']-.1, motionDuration=.6)
                                                  for t in turns],
                      messages=[dict(cue=f['id'], at=f['at'], event='enqueued') for f in flights])
        verify_client_effects(plan, report, turns, flights)
        with self.assertRaisesRegex(ValueError, 'Stories'):
            verify_client_effects(plan, report, turns[:-1], flights)
        with self.assertRaisesRegex(ValueError, 'scheduled motion'):
            verify_client_effects(plan, report, [dict(turns[0], duration=.5), *turns[1:]], flights)
        for invalid in [flights[1:], [dict(flights[0], at=9.8), flights[1]],
                        [flights[0], dict(flights[1], end=16.5)]]:
            with self.assertRaisesRegex(ValueError, 'payment stars|Payment stars'):
                verify_client_effects(plan, report, turns, invalid)

    def test_last_seen_waits_for_scroll_and_presses_live_profile_controls(self):
        catalog = read(P/'catalog.json')

        def prepare(lang, key, root):
            folder = root/key
            folder.mkdir(parents=True)
            script = catalog[key]['script']
            if key == 'last_seen/B':
                # The original split-screen crop targets a fixed point.
                script['beats'][4]['target'] = [51, 475]
            write(folder/'script.json', script)
            write(folder/'profile.json', catalog[key]['profile'])
            return folder, {}, {}

        with tempfile.TemporaryDirectory() as root:
            path, _, _ = prepare_story(prepare, 'en', 'last_seen', Path(root))
            script = read(path/'script.json')
            apply_timeline(script, read(path/'profile.json'), directed=True)

        beats = {b['cue']['id']: b for b in script['beats']}
        for tap in ('lastSeen', 'readTime'):
            cue = beats[tap]['cue']
            scroll = beats[cue['after']]
            self.assertEqual(scroll['name'], 'itemListScroll')
            self.assertEqual(len(scroll['params']['bezier']), 4)
            self.assertGreater(cue['delay'], scroll['params']['duration'])
        for cue, target, touch in [('reveal', 'profile.subtitleBadge', False),
                                   ('messages', 'profile.action:Message', True)]:
            tap = beats[cue]
            self.assertEqual(tap['target'], target)
            self.assertEqual(tap.get('touch', True), touch)
            self.assertGreater(tap['params']['glassPressScale'], 1)
            self.assertGreater(tap['motion']['hold'], 0)
        self.assertEqual(beats['readReceipt']['target'], catalog['last_seen/B']['script']['beats'][5]['target'])

    def test_reaction_snapshot_uses_the_literal_localized_prefix(self):
        from generate_l10n import localize_target
        translation = {"Guys, OMG\nHave you heard?": "Jongens, OMG\nHebben jullie het gehoord?"}
        target = localize_target("chat.message:Guys, OMG", "ios", "nl", {}, {}, translation, {},
                                 "infinite_reactions")
        self.assertEqual(target, "chat.message:Jongens, OMG\nHebben")

    def test_reactions_scroll_directly_to_each_live_pack_before_selecting(self):
        from targets import reaction_pack
        source = read(P/'catalog.json')['infinite_reactions']
        script = source['script']
        reaction_pack([{'shortName': 'FredThePug'}, {'shortName': 'RoboEmoji', 'title': 'Robo Emoji'}], script)
        story = copy.deepcopy(script['beats'])
        plan = apply_timeline(script, source['profile'], directed=True)
        live = script['beats']
        def choices(items):
            return [(b['action'], b.get('target'), b.get('hold')) for b in items
                    if b['action'] in ('tap', 'press')]
        self.assertEqual(choices(live), choices(story))
        self.assertEqual([b['params'] for b in live if b.get('name') == 'addReactions'],
                         [b['params'] for b in story if b.get('name') == 'addReactions'])
        self.assertFalse(any(b.get('name') == 'scrollReactionPanel' for b in live))
        self.assertEqual([b['cue']['id'] for b in plan['beats'] if b.get('nativeScroll')],
                         ['browseDuck', 'browseRobot'])
        beats = {b['cue']['id']: b for b in live}
        for cue, target, pack, offset, tile, duration in [
                ('browseDuck', 'choose', 'Duck Emoji', 14, 'duckemoji:duck-sweat', 1.8),
                ('browseRobot', 'react', 'Robo Emoji', -60, 'roboemoji:16', 1.65)]:
            move, select = beats[cue], beats[target]
            self.assertEqual((move['action'], move['target']), ('scroll', 'reactionPanel'))
            self.assertNotIn('by', move)
            self.assertEqual(move['params'], dict(section=pack, offset=offset, nativeScroll=True))
            self.assertAlmostEqual(move['motion']['move']['duration'], duration)
            self.assertEqual(select['cue']['after'], cue)
            self.assertEqual(select['cue']['settled'], 'reactions.tile:' + tile)
        self.assertEqual(beats['browseDuck']['cue']['after'], 'expand')
        self.assertEqual(beats['browseRobot']['cue']['after'], 'pull')
        # The layout correction follows native row growth, independently of
        # the two expressive chat movements and the picker gestures.
        self.assertNotIn('motion', beats['fitRow'])
        self.assertEqual(len(beats['fitRow']['params']['historyTravel']),
                         1 + round(beats['fitRow']['duration'] * 60))
        for cue in ('toFestival', 'return'):
            self.assertIn('move', beats[cue]['motion'])
        self.assertTrue(plan['warmup'])
        self.assertEqual(plan['checks']['loop'], ['t0', 'end'])
        self.assertEqual(plan['frames'] % 180, 0)
        self.assertEqual(beats['stickers']['params']['rate'], 1)
        self.assertEqual(beats['inlineReturn']['cue']['earliest'] - beats['inlineStart']['cue']['at'],
                         script['duration'])

    def test_native_panel_requires_a_named_pack(self):
        source = read(P/'catalog.json')['infinite_reactions']
        script = source['script']
        for beat in script['beats']:
            if beat.get('params', {}).get('section') == 'Duck Emoji':
                del beat['params']['section']
        with self.assertRaisesRegex(ValueError, 'reaction pack scroll'):
            apply_timeline(script, source['profile'], directed=True)

    def test_emoji_preserves_the_localized_catalog_story_and_deletes_only_the_send(self):
        source = read(P/'catalog.json')['animated_emoji']
        original = source['script']['beats']
        def interactions(items):
            return [(b['action'], b.get('target'), b.get('hidden')) for b in items
                    if b['action'] in ('tap', 'scroll', 'type')]

        languages = read(P.parent/'bootstrap/scenes.json')['languages']
        for code in languages:
            with self.subTest(code=code):
                script = copy.deepcopy(source['script'])
                script['language'] = code
                draft = f'Localized draft {code} '
                visible, = [b for b in script['beats'] if b['action'] == 'type' and not b.get('hidden')]
                visible['text'] = draft
                plan = apply_timeline(script, copy.deepcopy(source['profile']), directed=True)
                self.assertEqual(interactions(script['beats']), interactions(original))
                commands = [b.get('name') for b in script['beats']]
                self.assertNotIn('keyboardSlide', commands)
                self.assertNotIn('slideReset', commands)
                self.assertNotIn('clearChat', commands)
                self.assertEqual(commands.count('playSticker'), 1)
                self.assertEqual(commands.count('deleteSent'), 1)
                self.assertEqual(plan['frames'], 540)
                self.assertEqual(script['duration'], 9)
                beats = {b['cue']['id']: b for b in script['beats']}
                self.assertEqual(beats['firstText']['text'], draft)
                self.assertEqual([b['cue']['id'] for b in plan['beats'] if b.get('typingTarget')], ['firstText'])
                self.assertEqual([k for k, b in beats.items() if b['cue'].get('sends')], ['send'])
                self.assertEqual(beats['send']['cue']['messageCount'], 1)
                self.assertEqual(beats['confirm']['cue']['when'], 'send')
                self.assertEqual(beats['keyboard']['cue']['when'], 'confirm')
                self.assertTrue(beats['keyboard']['hidden'])
                self.assertEqual(plan['checks']['inlineEmoji'], ['smile', 'frog'])
                self.assertEqual(beats['pack']['target'], 'emoji.tab:FredThePug')
                self.assertEqual(beats['frog']['target'], 'emoji.tile:FredThePug:16')
                self.assertEqual(beats['scroll']['by'], 58)
                self.assertTrue(beats['scroll']['params']['nativeScroll'])
                self.assertAlmostEqual(beats['scroll']['motion']['move']['duration'], .194)
                self.assertEqual(script['usefulHeight'], plan['checks']['keyboard']['top'])
                self.assertEqual(script['usefulHeight'], 568 if code == 'kk' else 573)
                self.assertNotIn('topByLanguage', plan['checks']['keyboard'])
                self.assertEqual(script['textSend']['duration'], .4)
                self.assertIn('composerPressGap', plan['checks'])
                self.assertEqual(round(beats['send']['motion']['hold'] * 60), 7)
                release = beats['send']['cue']['earliest'] + beats['send']['motion']['hold']
                self.assertEqual(round(release * 60), 339)
                for key in ('keyboard', 'showEmoji', 'send'):
                    self.assertNotIn('stage', beats[key]['cue'])
                self.assertEqual(sum(b['action'] == 'tap' and not b.get('hidden') for b in beats.values()), 5)
                self.assertEqual(beats['cleanup']['name'], 'deleteSent')
                self.assertEqual(beats['cleanup']['params'], dict(dust=True, includeIncoming=False))
                self.assertEqual(beats['cleanup']['cue']['after'], 'keyboard')
                self.assertGreaterEqual(beats['cleanup']['cue']['delay'], .6)
                self.assertEqual(script['dustSpeed'], 4.5 / script['nativeDurationScale'])
                self.assertGreaterEqual(script['duration'] - beats['cleanup']['cue']['earliest'], 1.5)
                self.assertEqual(beats['finish']['cue']['settled'], '@dust:cleanup')
                self.assertEqual([b['cue']['id'] for b in plan['beats'] if b.get('nativeDust')], ['cleanup'])
                self.assertEqual(plan['checks']['loop'], [beats[k]['params']['label'] for k in ('start', 'finish')])
                self.assertEqual(beats['inlineReturn']['cue']['earliest'] - beats['inlineStart']['cue']['at'],
                                 script['duration'])
                party = beats['party']['params']
                self.assertEqual(party['rate'], 1)
                self.assertEqual(script['frames'] % party['period'], 0)
                self.assertEqual(party['period'] * party['rate'], 180)
                lead = -beats['party']['cue']['at'] * 60
                self.assertEqual((party['frame'] + round(lead * party['rate'])) % 180, 0)

    def test_kazakh_draft_keeps_room_for_two_inline_emoji(self):
        source = read(P/'catalog.json')['animated_emoji']
        script = source['script']
        script['language'] = 'kk'
        draft, = [b for b in script['beats'] if b['action'] == 'type' and not b.get('hidden')]
        draft['text'] = 'Ұмытып кете жаздаппын '
        apply_timeline(script, source['profile'], directed=True)
        self.assertEqual(draft['text'], 'Ұмыта жаздаппын ')

    def test_emoji_rejects_pack_substitution_before_capture(self):
        source = read(P/'catalog.json')['animated_emoji']
        tab, = [b for b in source['script']['beats'] if b.get('target', '').startswith('emoji.tab:')]
        tab['target'] = 'emoji.tab:RoboEmoji'
        with self.assertRaisesRegex(ValueError, 'catalog emoji'):
            apply_timeline(source['script'], source['profile'], directed=True)

    def test_feature_coverage(self):
        names = {name.split('/')[0] for name in read(P/'catalog.json')}
        authored = {path.stem for path in (P/'direction').glob('*.json')}
        self.assertEqual(authored | {'more_upload'}, names)
        self.assertEqual(len(names), 32)
        for key in authored:
            with self.subTest(key=key):
                cues = read(P/'direction'/(key+'.json'))['cues']
                self.assertTrue(any('after' in c for c in cues))
                self.assertTrue(any('settled' in c for c in cues))
                self.assertTrue(any('role' in c for c in cues)
                                or {'glassIn', 'bounce'} <= {v for c in cues for v in c.get('native', [])})
                if key in CROSS_SCREEN:
                    self.assertGreaterEqual(sum(c['match']=='open' for c in cues), 2)
        with self.assertRaises(ValueError):
            compose('last_seen/B', {}, {})

    def test_original_action_timecodes_do_not_drive_the_client(self):
        example = read(P/'catalog.json')['business_hours']
        original = copy.deepcopy(example['script'])
        expected = apply_timeline(original, example['profile'], directed=True)
        changed = example['script']
        for item in changed['beats']:
            item['t'] = 9999
        actual = apply_timeline(changed, example['profile'], directed=True)
        self.assertEqual(actual, expected)
        self.assertTrue(all('t' not in b for b in changed['beats']))
        self.assertEqual(changed['nativeDurationScale'], 1.25)
        self.assertEqual(changed['beats'][1]['cue']['stage']['peak'], .2)

    def test_return_scroll_keeps_the_same_minute_on_both_file_groups(self):
        source = read(P/'catalog.json')['faster_download']
        script, profile = source['script'], source['profile']
        apply_timeline(script, profile, directed=True)
        times = [entry['time'] for entry in initial_history(script, profile)]
        self.assertEqual(times, sorted(set(times)))
        self.assertEqual({time[:4] for time in times}, {'9:41'})

    def test_authored_indicators_use_the_client_targets_and_drag_durations(self):
        catalog = read(P/'catalog.json')
        colors = catalog['peer_colors']
        apply_timeline(colors['script'], colors['profile'], directed=True)
        taps = [b for b in colors['script']['beats'] if b['action'] == 'tap' and not b.get('hidden')]
        self.assertEqual(len(taps), 8)
        self.assertFalse(taps[0]['touch'])
        self.assertTrue(all(b['target'].startswith('studio.') for b in taps[1:]))
        archive = catalog['advanced_chat_management']
        plan = apply_timeline(archive['script'], archive['profile'], directed=True)
        drags = [b for b in plan['beats'] if b.get('dragRing')]
        self.assertEqual(plan['frames'], 345)
        self.assertTrue(plan['checks']['folderReorder'])
        self.assertEqual([round(b['cue']['earliest'] * 60) for b in drags], [99, 218])
        self.assertEqual([round(b['dragDuration'] * 60) for b in drags], [50, 50])
        self.assertEqual([b['cue']['ringDelayFrames'] for b in drags], [1, 1])
        self.assertEqual([c['messages'][0]['time'] for c in archive['profile']['contacts'][:2]],
                         ['7:45:05 PM', '7:30:05 PM'])
        movements = [b for b in archive['script']['beats'] if b.get('name') in ('dragTab', 'unarchiveFly')]
        self.assertEqual([b['name'] for b in movements], ['dragTab', 'dragTab', 'unarchiveFly'])
        self.assertEqual(movements[-1]['cue']['after'], 'restoreAll')
        self.assertFalse(movements[-1]['params']['offscreen'])
        self.assertTrue(movements[-1]['params']['asList'])
        self.assertNotIn('delays', movements[-1]['params'])
        for b in movements:
            if b.get('name') == 'dragTab':
                self.assertEqual(b['duration'], b['params']['duration'])
                self.assertEqual(b['params']['select'], 'none')

    def test_dismissal_checks_the_real_layers_without_changing_other_cues(self):
        plan = dict(beats=[dict(action='command', name='dismissOverlays',
                                cue=dict(id='close', at=0, stage=dict(role='large'))),
                           dict(action='tap', cue=dict(id='next', after='close', settled='@chat'))])
        report = dict(frames=90, transitions=[], motion={'close': dict(move=dict(duration=.55))},
                      settled=[dict(id='next', at=.63)],
                      beats=[dict(cue='close', actual=0), dict(cue='next', actual=.8)])
        stage = dict(cue='close', role='large', layers=8, longest=.55)
        verify_direction(plan, report, [stage], [])
        for bad in [dict(stage, longest=.25), dict(stage, layers=0)]:
            with self.assertRaisesRegex(ValueError, 'dismissal duration'):
                verify_direction(plan, report, [bad], [])
        verify_direction(plan, dict(report, motion={}), [dict(stage, longest=.25)], [])

    def test_receipts_required_for_publication(self):
        plan = dict(beats=[dict(action='open', cue=dict(id='chat', at=0, stage=dict(role='large'))),
                           dict(action='tap', cue=dict(id='send', after='chat', settled='@chat'))])
        report = dict(frames=90, transitions=[], motion={}, settled=[dict(id='send', at=.52)],
                      beats=[dict(cue='chat', actual=0), dict(cue='send', actual=.8)])
        stages = [dict(cue='chat', role='large', layers=3, longest=.43)]
        navigation = [dict(id='chat', at=.4)]
        self.assertEqual(verify_direction(plan, report, stages, navigation)['layers'], 3)
        for bad in [[], stages * 2, [dict(stages[0], layers=0)], [dict(stages[0], role='text')]]:
            with self.assertRaises(ValueError):
                verify_direction(plan, report, bad, navigation)
        with self.assertRaises(ValueError):
            verify_direction(plan, report, stages, [])
        with self.assertRaises(ValueError):
            verify_direction(plan, dict(report, settled=[]), stages, navigation)
        with self.assertRaisesRegex(ValueError, 'Gesture send'):
            verify_direction(plan, dict(report, beats=report['beats'][:1] + [
                dict(cue='send', actual=.8, motionDuration=.9)]), stages, navigation)
        report['beats'][-1]['actual'] = 1.5
        with self.assertRaises(ValueError):
            verify_direction(plan, report, stages, navigation)
