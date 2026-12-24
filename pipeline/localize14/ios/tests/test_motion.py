import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import continuous as c
from motion import apply_motion, apply_typing, compiled_motion, load_profile, verify_motion


class MotionTests(unittest.TestCase):
    def setUp(self):
        scene = c.read(c.P / 'catalog.json')[c.FEATURE]
        self.script = scene['script']
        self.profile = scene['profile']
        self.motion = c.read(c.P / 'timelines' / 'more_upload.motion.json')

    def test_scroll_requires_one_matching_render_server_animation(self):
        track = {'browse': {'move': {'duration': 1.0}}}
        beats = [dict(cue='browse', actual=6.4, motionDuration=1.0)]
        actions = {'browse': dict(action='scroll', nativeScroll=True)}
        event = dict(id='browse', part='scroll', duration=1.0, at=6.4)
        verify_motion(track, beats, [event], actions)
        for events in [[], [event, event], [dict(event, duration=.85)], [dict(event, at=6.5)]]:
            with self.assertRaisesRegex(ValueError, 'native scroll'):
                verify_motion(track, beats, events, actions)

    def test_legacy_defaults(self):
        take = c.read(c.P / 'catalog.json')['no_ads']
        c.apply_timeline(take['script'], take['profile'])
        self.assertTrue(all('motion' not in beat for beat in take['script']['beats']))
        verify_motion({}, [{'cue': 'attach'}], [])

    def test_native_dismissal_uses_one_scaled_track(self):
        beats = {'close': dict(action='command', name='dismissOverlays', cue=dict(id='close'))}
        config = {'close': dict(move=dict(duration=.44, bezier=[.32, .04, .32, 1]))}
        profile = load_profile('expressive')
        with self.assertRaisesRegex(ValueError, 'motion role'):
            apply_motion(beats, config, profile)
        beats['close']['cue']['stage'] = dict(role='large')
        apply_motion(beats, config, profile)
        move = beats['close']['motion']
        self.assertAlmostEqual(move['move']['duration'], .55)
        with self.assertRaisesRegex(ValueError, 'timing mismatch'):
            verify_motion({'close': move}, [dict(cue='close', motionDuration=.25)], [], beats)

    def test_story_turn_can_be_tuned_without_retiming_other_navigation(self):
        profile = load_profile('expressive')
        beats = {key: dict(action='open', cue=dict(id=key)) for key in ('plain', 'in', 'out')}
        for key, direction in [('in', 'next'), ('out', 'previous')]:
            beats[key]['params'] = dict(storyTurn=direction)
        overrides = {'in': dict(move=dict(duration=.52)), 'out': dict(move=dict(bezier=[.4, 0, .6, 1]))}
        apply_motion(beats, overrides, profile)
        self.assertNotIn('motion', beats['plain'])
        self.assertEqual(beats['in']['motion']['move'], dict(duration=.65, bezier=profile['storyTurn']['bezier']))
        self.assertEqual(beats['out']['motion']['move'], dict(duration=.6, bezier=[.4, 0, .6, 1]))
        self.assertEqual(profile['storyTurn']['duration'], .48)
        with self.assertRaisesRegex(ValueError, 'plain'):
            apply_motion(beats, {'plain': dict(move=dict(duration=.5))}, profile)
        with self.assertRaisesRegex(ValueError, 'timing mismatch'):
            verify_motion({'in': beats['in']['motion']}, [dict(cue='in', motionDuration=.5)], [],
                          {'in': dict(action='open', storyTurn='next')})

    def test_new_fields_inherit_typing_even_with_legacy_overrides(self):
        profile = load_profile('expressive')
        beat = dict(action='type', cue=dict(id='next', after='select', stage=dict(role='text')),
                    target='future.field', text='مرحبا 👋', rollIn=False, stagger=.9,
                    params=dict(glyph=.72, blur=True, filterOnce=True, append=True))
        apply_typing(beat, profile)
        self.assertEqual(beat['target'], 'future.field')
        self.assertEqual(beat['params'], dict(profile['typing']['params'], filterOnce=True, append=True))
        self.assertEqual(beat['stagger'], profile['typing']['stagger'])
        self.assertTrue(beat['rollIn'])
        self.assertNotIn('stage', beat['cue'])
        before = copy.deepcopy(beat)
        apply_typing(beat, profile)
        self.assertEqual(beat, before)

    def test_only_the_requested_draft_changes_pace(self):
        profile = load_profile('expressive')
        beat = dict(action='type', cue=dict(id='greeting', after='select', typingStagger=.025),
                    text='Hi!', stagger=.9, params=dict(glyph=.42, blur=True))
        following = copy.deepcopy(beat)
        del following['cue']['typingStagger']
        apply_typing(beat, profile)
        apply_typing(following, profile)
        self.assertEqual(beat['stagger'], .025)
        self.assertEqual(following['stagger'], .00353)
        self.assertTrue(beat['rollIn'] and following['rollIn'])
        self.assertEqual(beat['params'], following['params'])
        for invalid in (-1, float('nan'), 'slow', True):
            with self.assertRaises(ValueError):
                apply_typing(dict(beat, cue=dict(typingStagger=invalid)), profile)

    def test_motion_by_cue_after_localization(self):
        self.script['beats'][6]['target'] = 'sheet.button:Файл'
        c.apply_timeline(self.script, self.profile, self.motion)
        beats = {b['cue']['id']: b for b in self.script['beats']}
        self.assertEqual(beats['files']['target'], 'sheet.button:Файл')
        resolved = compiled_motion(self.script['beats'])
        self.assertEqual(resolved.keys(), self.motion.keys())
        self.assertEqual(resolved['send']['sheet'], dict(duration=.316667 * 1.25, bezier=[.34, 0, .25, 1]))
        self.assertEqual(resolved['send']['flight']['x']['quint'], .34)
        self.assertEqual(resolved['send']['flight']['reveal']['quint'], .26)
        self.assertEqual(resolved['files']['bounce']['up']['quint'], .2)
        self.assertFalse(any(b['action'] == 'scroll' for b in beats.values()))
        self.assertTrue(beats['cleanup']['params']['dust'])

    def test_sheet_exit_is_shared_and_overridable(self):
        style = load_profile('expressive')
        beats = {key: dict(action='tap', cue={'native': [part]}) for key, part in
                 [('open', 'sheetIn'), ('close', 'sheetOut'), ('custom', 'sheetOut')]}
        config = {key: {'sheet': {'duration': .32}} for key in beats}
        config['custom']['sheet']['role'] = 'text'
        apply_motion(beats, config, style)
        self.assertEqual(beats['open']['motion']['sheet'], dict(duration=.4, quint=.34))
        self.assertEqual(beats['close']['motion']['sheet'], dict(duration=.4, bezier=[.34, 0, .25, 1]))
        self.assertEqual(beats['custom']['motion']['sheet'], dict(duration=.4, quint=.26))

    def test_gesture_controls(self):
        drag = {'action': 'swipe'}
        config = {'settle': .05, 'move': {'duration': .32, 'quint': .34}, 'release': .1}
        apply_motion({'drag': drag}, {'drag': config})
        self.assertEqual(drag['motion'], config)
        with self.assertRaises(ValueError):
            apply_motion({'drag': drag}, {'drag': {'hold': .25}})

    def test_invalid_motion(self):
        for config in [
            {'typo': {}}, {'start': {'hold': 1}}, {'attach': {'flight': {}}},
            {'send': {'sheet': {'duration': .2, 'quint': 0}}}, {'files': {'bounce': {'distance': 2}}},
            {'size': {'zoomIn': {'duration': .2, 'role': 'other'}}},
            {'size': {'zoomIn': {'duration': .2, 'role': 'large', 'quint': .25}}},
            {'size': {'zoomOut': {'duration': .2, 'quint': 1}}},
            {'size': {'zoomOut': {'duration': .2, 'quint': .2, 'bezier': [0, 0, 1, 1]}}},
            {'size': {'scale': True}}, {'badge': {'hold': float('nan')}},
            {'attach': {'sheet': self.motion['send']['sheet']}},
            {'attach': {'glassIn': True}},
            {'send': {'sheet': {'duration': 0, 'bezier': [0, 0, 1, 1]}}},
            {'send': {'sheet': {'duration': 1, 'bezier': [-1, 0, 0, 1]}}},
            {'send': {'sheet': {'duration': 1, 'bezier': [0, 0, 1, 1], 'spring': {}}}},
            {'send': {'sheet': {'duration': 1, 'spring': {'mass': 1, 'stiffness': 0, 'damping': 10}}}},
            {'stickers': {'stickers': {'🦆': {'phase': 1, 'rate': 1}}}},
        ]:
            with self.subTest(config=config), self.assertRaises(ValueError):
                scene = c.read(c.P / 'catalog.json')[c.FEATURE]
                c.apply_timeline(scene['script'], scene['profile'], config)

    def test_profile_scales_only_animation_tracks_once(self):
        source = copy.deepcopy(self.motion)
        plan = c.apply_timeline(self.script, self.profile, self.motion)
        self.assertEqual(plan['frames'], 438)
        self.assertEqual(self.script['nativeDurationScale'], 1.25)
        self.assertEqual(self.script['dustSpeed'], 3.6)
        self.assertEqual(source, self.motion)
        m = compiled_motion(self.script['beats'])
        for key in ('badge', 'size', 'attach', 'files'):
            self.assertEqual(m[key]['hold'], source[key]['hold'])
        for key in ('badge', 'size'):
            for part in ('zoomIn', 'zoomOut'):
                self.assertEqual(m[key][part], dict(duration=source[key][part]['duration'] * 1.25, quint=.26))
        self.assertEqual(m['stickers'], source['stickers'])
        self.assertEqual(m['send']['flight']['x']['duration'], .333333 * 1.25)
        self.assertEqual(m['files']['bounce']['up']['duration'], .316667 * 1.25)

    def test_role_override_and_explicit_curve_are_independent(self):
        with self.assertRaises(ValueError):
            load_profile('missing')
        style = load_profile('expressive')
        beats = {'a': dict(action='scroll', cue={'id': 'a'}, duration=.4),
                 'b': dict(action='drag', cue={'id': 'b'}, duration=.8),
                 'c': dict(action='swipe', cue={'id': 'c'}, duration=.3)}
        custom = {'a': {'move': {'role': 'accent', 'duration': .4}},
                  'b': {'move': {'duration': .8, 'bezier': [0, 0, 1, 1]}}}
        apply_motion(beats, custom, style)
        self.assertEqual(beats['a']['motion']['move'], dict(duration=.5, quint=.2))
        self.assertEqual(beats['b']['motion']['move'], dict(duration=1, bezier=[0, 0, 1, 1]))
        self.assertEqual(beats['c']['motion']['move'], dict(duration=.375, quint=.34))

    def test_missing_native_events(self):
        config = {'send': self.motion['send']}
        beats = [{'cue': 'send', 'motionDuration': .033}]
        parts = [{'id': 'send', 'part': 'flight', 'duration': .333333},
                 {'id': 'send', 'part': 'sheetOut', 'duration': .316667},
                 {'id': 'send', 'part': 'reveal', 'duration': .155}]
        actions = {'send': {'action': 'tap', 'cue': {'native': ['sheetOut', 'flight']}}}
        verify_motion(config, beats, parts, actions)
        with self.assertRaisesRegex(ValueError, 'timing mismatch'):
            verify_motion(config, beats, [parts[0], dict(parts[1], duration=.7), parts[2]])
        with self.assertRaisesRegex(ValueError, 'reveal'):
            verify_motion(config, beats, parts[:2], actions)
        with self.assertRaisesRegex(ValueError, 'sheetOut'):
            verify_motion(config, beats, [parts[0], parts[2]], actions)
        with self.assertRaisesRegex(ValueError, 'mismatch'):
            verify_motion(config, [{'cue': 'send'}], parts)

    def test_sticker_clocks(self):
        beats = [{'cue': 'stickers', 'motionDuration': 0}]
        config = {'stickers': self.motion['stickers']}
        clocks = [dict(part='sticker', emoji=k, **v) for k, v in config['stickers']['stickers'].items()]
        verify_motion(config, beats, clocks)
        with self.assertRaisesRegex(ValueError, 'sticker clock'):
            verify_motion(config, beats, clocks[:-1])


if __name__ == '__main__':
    unittest.main()
