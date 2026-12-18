import copy
from fractions import Fraction
from pathlib import Path
import sys
import unittest

import av
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import continuous
from native import P, read
from scenario import apply_timeline, pass_beats, verify_pass, verify_touches, validate_dependencies


class ScenarioTests(unittest.TestCase):
    def setUp(self):
        self.catalog = read(P / 'catalog.json')

    def test_entire_catalog_compiles_without_changing_actions(self):
        for key, take in self.catalog.items():
            with self.subTest(scene=key):
                script = take['script']
                before = copy.deepcopy(script)
                plan = apply_timeline(script, take['profile'], scene=key)
                self.assertEqual(plan['frames'], round(script['duration'] * 60))
                self.assertEqual(plan['scene'], key)
                self.assertEqual(plan['region'], before['region'])
                self.assertEqual(len(before['beats']), len(script['beats']))
                for old, new in zip(before['beats'], script['beats']):
                    old.pop('t')
                    self.assertEqual(old, {k: v for k, v in new.items() if k != 'cue'})

    def test_no_upload_controls(self):
        take = self.catalog['advanced_chat_management']
        plan = apply_timeline(take['script'], take['profile'])
        self.assertEqual((plan['frames'], plan['region']), (285, 'top'))
        self.assertFalse(any(b['cue'].get('sends') for b in plan['beats']))
        rows = [dict(cue=b['cue']['id'], action=b['action'], actual=b['cue']['at'])
                for b in sorted(plan['beats'], key=lambda b: b['cue']['at'])]
        actions = verify_pass(plan, rows, [])
        rings = [dict(t=row['actual'], x=0, y=0) for row in rows if actions[row['cue']].get('dragRing')]
        verify_touches(actions, rows, rings)
        self.assertEqual(verify_pass({'beats': []}, [], []), {})

    def test_warmup_and_capture_use_different_actions(self):
        take = self.catalog['no_ads']
        plan = apply_timeline(take['script'], take['profile'])
        self.assertNotEqual(pass_beats(plan['beats'], True), pass_beats(plan['beats'], False))

    def test_old_outgoing_history_is_preserved(self):
        take = self.catalog['more_upload']
        history = take['profile']['groups'][0]['messages']
        history.append(dict(text='From an earlier trip', outgoing=True))
        before = copy.deepcopy(history)
        apply_timeline(take['script'], take['profile'])
        self.assertEqual(history, before)

    def test_motion_binding_does_not_depend_on_cue_names(self):
        from motion import apply_motion, verify_motion
        cue = 'openPicker'
        actions = {cue: dict(action='tap', cue={'id': cue, 'native': ['sheetIn']})}
        config = {cue: {'sheet': {'duration': .28, 'bezier': [.16, .01, .5, 1]}}}
        apply_motion(actions, config)
        events = [dict(id=cue, part='sheetIn', duration=.28)]
        verify_motion(config, [dict(cue=cue, motionDuration=.033)], events, actions)

    def test_catalog_multiple_sends_are_paired_individually(self):
        take = self.catalog['ai_compose']
        plan = apply_timeline(take['script'], take['profile'])
        senders = [b['cue']['id'] for b in plan['beats'] if b['cue'].get('sends')]
        sources = [b['cue']['when'] for b in plan['beats'] if b.get('name') == 'confirmSentMessages']
        self.assertEqual(len(senders), 2)
        self.assertEqual(sources, senders)

    def test_upper_and_lower_sync_markers(self):
        for region, row in [('top', 1293), ('bottom', 9)]:
            frame = av.VideoFrame(1206, 2622, 'yuv420p')
            frame.time_base = Fraction(1, 60)
            frame.pts = 30
            for plane in frame.planes[1:]:
                data = np.frombuffer(plane, np.uint8).reshape((-1, plane.line_size))
                data.fill(128)
                data[row:row+12, 24:96] = 217
            self.assertTrue(continuous.sync_frame(frame, region))
            other = 'bottom' if region == 'top' else 'top'
            self.assertFalse(continuous.sync_frame(frame, other))

    def test_touches_follow_visible_actions(self):
        actions = {'a': dict(action='tap', hidden=True), 'b': dict(action='press')}
        rows = [dict(cue='a', actual=.5), dict(cue='b', actual=1, x=42, y=12)]
        verify_touches(actions, rows, [dict(t=1, x=42, y=12)])
        with self.assertRaises(ValueError):
            verify_touches(actions, rows, [])
        with self.assertRaises(ValueError):
            verify_touches(actions, rows, [dict(t=.9, x=42, y=12)])


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.plan = {'beats': [
            dict(action='tap', cue=dict(id='one', at=0, sends=True)),
            dict(action='command', name='confirmSentMessages', cue=dict(id='ack1', when='one')),
            dict(action='tap', cue=dict(id='two', when='ack1', sends=True)),
            dict(action='command', name='confirmSentMessages', cue=dict(id='ack2', when='two')),
            dict(action='command', name='deleteSent', cue=dict(id='reset', when='ack2')),
            dict(action='end', cue=dict(id='done', when='reset')),
        ]}
        self.rows = [dict(cue=b['cue']['id'], action=b['action'], actual=i / 2)
                     for i, b in enumerate(self.plan['beats'])]
        self.events = [
            dict(cue='one', at=.25, event='enqueued', ids=['peer:l1']),
            dict(cue='ack1', at=.75, event='confirmed', ids=['peer:c1']),
            dict(cue='two', at=1.25, event='enqueued', ids=['peer:l2']),
            dict(cue='ack2', at=1.75, event='confirmed', ids=['peer:c2']),
            dict(cue='reset', at=2.25, event='removed', ids=['peer:c2', 'peer:c1']),
        ]

    def test_two_sends_one_reset(self):
        validate_dependencies(self.plan['beats'], 3)
        verify_pass(self.plan, self.rows, self.events, warmup=True)
        verify_pass(self.plan, self.rows, self.events)

    def test_wrong_order_missing_or_foreign_receipt(self):
        for n, change in [(0, {'at': -.1}), (1, {'at': 1.1}), (1, {'ids': []}), (2, {'ids': ['peer:l1']}),
                          (3, {'ids': ['peer:c1']}), (4, {'ids': ['other']}), (4, {'ids': ['peer:c2']}),
                          (4, {'at': 2.6})]:
            with self.subTest(event=n, change=change), self.assertRaises(ValueError):
                events = copy.deepcopy(self.events)
                events[n].update(change)
                verify_pass(self.plan, self.rows, events)
        with self.assertRaisesRegex(ValueError, 'Missing message events'):
            verify_pass(self.plan, self.rows, self.events[:-1])

    def test_wrong_chat_and_extra_attachment(self):
        self.events[1]['ids'] = ['anotherPeer:c1']
        with self.assertRaisesRegex(ValueError, 'matching enqueue'):
            verify_pass(self.plan, self.rows, self.events)
        self.plan['beats'][0]['cue']['messageCount'] = 1
        self.events[0]['ids'].append('peer:extra')
        with self.assertRaisesRegex(ValueError, 'count'):
            verify_pass(self.plan, self.rows, self.events)

    def test_duplicate_confirm_and_illegal_dependency(self):
        self.plan['beats'][3]['cue']['when'] = 'one'
        with self.assertRaises(ValueError):
            validate_dependencies(self.plan['beats'], 3)
        self.plan['beats'][3]['cue']['when'] = 'unknown'
        with self.assertRaises(ValueError):
            validate_dependencies(self.plan['beats'], 3)


if __name__ == '__main__':
    unittest.main()
