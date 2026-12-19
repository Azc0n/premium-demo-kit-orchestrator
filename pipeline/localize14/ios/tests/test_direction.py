import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from direction import CROSS_SCREEN, compose, verify_direction
from native import P, read
from scenario import apply_timeline, initial_history


class DirectedTests(unittest.TestCase):
    def test_animated_emoji_returns_to_the_same_keyboard_after_both_sends(self):
        source = read(P/'catalog.json')['animated_emoji']
        script = source['script']
        plan = apply_timeline(script, source['profile'], directed=True)
        beats = {b['cue']['id']: b for b in script['beats']}
        self.assertEqual(plan['checks']['loop'], [beats[k]['params']['label'] for k in ('start', 'finish')])
        self.assertEqual([k for k, b in beats.items() if b.get('name') == 'playSticker'], ['party'])
        self.assertEqual(script['frames'] % beats['party']['params']['period'], 0)
        self.assertEqual(beats['inlineReturn']['cue']['earliest'] - beats['inlineStart']['cue']['at'],
                         script['duration'])
        self.assertTrue(beats['scroll']['params']['nativeScroll'])
        self.assertEqual(script['frames'], 600)
        self.assertEqual(beats['scroll']['cue']['after'], 'smile')
        self.assertEqual(beats['shock']['cue']['settled'], beats['shock']['target'])
        self.assertEqual(beats['scroll']['motion']['move']['duration'], .8)
        self.assertEqual([b['target'] for b in beats.values() if b['action']=='tap'], [
            'composer.emoji', 'emoji.tile:Telemoji:1', 'emoji.tile:Telemoji:60', 'composer.send',
            'emoji.tab:RoboEmoji', 'emoji.tile:RoboEmoji:1', 'emoji.tile:RoboEmoji:16',
            'composer.send', 'composer.keyboard'])
        self.assertIn('keyboard', plan['checks'])
        self.assertEqual(script['usefulHeight'], plan['checks']['keyboard']['top'])
        self.assertEqual(plan['checks']['inlineEmoji'],
                         [k for k, b in beats.items() if b.get('target', '').startswith('emoji.tile:')])
        self.assertFalse(any(b.get('name') in ('keyboardInCrop', 'keyboardSlide') for b in beats.values()))
        for key in ('keyboard', 'showEmoji'):
            self.assertNotIn('stage', beats[key]['cue'])
        self.assertEqual(script['textSend']['duration'], .4)
        self.assertIn('composerPressGap', plan['checks'])
        for key, release in [('firstSend', 326), ('secondSend', 491)]:
            send = beats[key]
            self.assertEqual(round(send['motion']['hold'] * 60), 7)
            self.assertEqual(round((send['cue']['earliest'] + send['motion']['hold']) * 60), release)
        self.assertEqual(beats['pack']['cue']['overlap'], 'secondText')
        self.assertFalse(any(b.get('hidden') for b in beats.values() if b['action'] == 'tap'))
        self.assertEqual([b['cue']['id'] for b in plan['beats'] if b.get('typingTarget')],
                         ['firstText', 'secondText'])
        for key in ('firstSend', 'secondSend'):
            self.assertEqual(beats[key]['cue']['messageCount'], 1)
            self.assertNotIn('stage', beats[key]['cue'])
        self.assertEqual(beats['secondText']['cue']['when'], 'confirmFirst')
        self.assertEqual(beats['keyboard']['cue']['when'], 'confirmSecond')
        self.assertEqual(beats['cleanup']['cue']['overlap'], 'keyboard')
        self.assertEqual(beats['cleanup']['name'], 'deleteSent')
        self.assertTrue(beats['cleanup']['params']['dust'])
        self.assertEqual(beats['finish']['cue']['settled'], '@dust:cleanup')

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
                self.assertTrue(any('role' in c for c in cues))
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
        self.assertEqual(len(drags), 2)
        self.assertAlmostEqual(drags[-1]['dragDuration'], 2 / 3 * 1.25)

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
