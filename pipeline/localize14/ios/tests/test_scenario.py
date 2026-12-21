import copy
import json
from fractions import Fraction
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import av
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import continuous
from native import P, read
from scenario import apply_timeline, pass_beats, verify_pass, verify_touches, validate_dependencies


class ScenarioTests(unittest.TestCase):
    def setUp(self):
        self.catalog = read(P / 'catalog.json')

    def test_unstaged_catalog_compiles_without_changing_actions(self):
        for key, take in self.catalog.items():
            with self.subTest(scene=key):
                script = take['script']
                before = copy.deepcopy(script)
                plan = apply_timeline(script, take['profile'], scene=key)
                self.assertEqual(plan['frames'], round(script['duration'] * 60))
                self.assertEqual(plan['scene'], key)
                self.assertEqual(plan['region'], before['region'])
                if key in ('more_upload', 'no_ads'):
                    continue
                self.assertEqual(len(before['beats']), len(script['beats']))
                for old, new in zip(before['beats'], script['beats']):
                    old.pop('t')
                    self.assertEqual(old, {k: v for k, v in new.items() if k != 'cue'})

    def test_shared_profile_preserves_gaps_in_catalog(self):
        for key in ('gifts', 'no_ads', 'translations', 'wallpapers', 'saved_tags'):
            with self.subTest(scene=key):
                take = self.catalog[key]
                script = take['script']
                before = copy.deepcopy(script)
                plan = apply_timeline(script, take['profile'], motion_profile='expressive')
                self.assertGreater(plan['frames'], round(before['duration'] * 60))
                by_id = {b['cue']['id']: b for b in script['beats']}
                for i, original in enumerate(before['beats']):
                    if original['action'] not in ('drag', 'scroll') or original['t'] < 0:
                        continue
                    moved = by_id[f'step_{i}']
                    length = original.get('duration', original.get('params', {}).get('duration'))
                    self.assertAlmostEqual(moved['motion']['move']['duration'], 1.25 * length)
                    end = original['t'] + length + (.05 if original['action'] == 'drag' else 0)
                    for j, following in enumerate(before['beats'][i+1:], i+1):
                        if following['t'] >= end - .00001:
                            next_cue = by_id[f'step_{j}']['cue']
                            at = next_cue.get('at', next_cue.get('earliest'))
                            self.assertAlmostEqual(at - moved['cue']['at'] - length * .25,
                                                   following['t'] - original['t'], places=5)
                            break

    def test_after_waits_for_scaled_motion_while_overlap_uses_start(self):
        first = dict(id='move', at=0)
        follow = dict(id='next', after='move', delay=.05)
        plan = dict(motionProfile={'name': 'expressive'}, beats=[
            dict(action='scroll', cue=first), dict(action='tap', cue=follow)])
        rows = [dict(action='scroll', cue='move', actual=0, motionDuration=1.25),
                dict(action='tap', cue='next', actual=1.05)]
        with self.assertRaisesRegex(ValueError, 'dependency'):
            verify_pass(plan, rows, [])
        rows[1]['actual'] = 1.3
        verify_pass(plan, rows, [])
        follow['overlap'] = follow.pop('after')
        rows[1]['actual'] = .05
        verify_pass(plan, rows, [])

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
        history[0] = dict(text='From an earlier trip', outgoing=True)
        before = copy.deepcopy(history[:5])
        apply_timeline(take['script'], take['profile'])
        self.assertEqual(history, before)

    def test_native_reply_uses_the_localized_video_and_caption(self):
        take = self.catalog['more_upload']
        script, profile = take['script'], take['profile']
        history = profile['groups'][0]['messages']
        next(c for c in profile['contacts'] if c['firstName'] == history[5]['from'])['firstName'] = 'Артур'
        history[5].update({'from': 'Артур', 'text': '4 ГБ?'})
        draft = script['beats'][2]['text']
        original = [b.get('name', b['action']) for b in script['beats']]
        apply_timeline(script, profile)
        self.assertNotIn('scroll', script['start'])
        self.assertEqual(len(history), 5)
        self.assertEqual(history[-1]['media']['type'], 'video')
        self.assertEqual([b.get('name', b['action']) for b in script['beats']],
                         original[:5] + ['deliverIncomingMessage'] + [name for name in original[5:] if name != 'scroll'])
        by_id = {b['cue']['id']: b for b in script['beats']}
        self.assertEqual(by_id['reply']['params'], {'peer': script['start']['peer'], 'from': 'Артур',
                                                    'text': '4 ГБ?', 'replyToMessage': 0})
        self.assertEqual(by_id['reply']['cue']['after'], 'badge')
        self.assertEqual(by_id['attach']['cue']['when'], 'reply')
        self.assertEqual(by_id['attach']['cue']['native'], ['glassIn'])
        self.assertEqual(by_id['files']['cue']['when'], 'attach')
        self.assertEqual(by_id['files']['cue']['settled'], by_id['files']['target'])
        self.assertTrue(script['draftAsCaption'])
        self.assertTrue(by_id['size']['params']['prepareCaption'])
        self.assertEqual(by_id['draft']['text'], draft)
        self.assertEqual(by_id['restore']['text'], draft)
        self.assertEqual(by_id['rewind']['params']['message'], 1)
        self.assertEqual(by_id['rewind']['params']['loopFrom'], 'download')
        self.assertTrue(by_id['cleanup']['params']['dust'])
        self.assertGreater(script['dustSpeed'], 0)
        self.assertTrue(by_id['cleanup']['params']['includeIncoming'])

    def test_glass_requires_real_attachment_tap(self):
        open_cue = dict(id='open', at=0, native=['glassIn'])
        tap = dict(action='tap', target='composer.attach', cue=open_cue)
        validate_dependencies([tap], 2)
        for invalid in [dict(tap, target='sheet.button:File'), dict(tap, action='drag'),
                        dict(tap, cue=dict(open_cue, native=['glassIn', 'sheetIn'])),
                        dict(tap, cue=dict(open_cue, native=['sheetIn'], preloadTab='file')),
                        dict(tap, cue=dict(open_cue, preloadTab='unknown'))]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                validate_dependencies([invalid], 2)

    def test_glass_completion_and_tab_hold(self):
        button = dict(id='open', at=0, native=['glassIn'])
        tab = dict(id='tab', when='open', delay=.38, settled='sheet.button:Файл')
        plan = dict(frames=120, beats=[dict(action='tap', cue=button, target='composer.attach'),
                                      dict(action='tap', cue=tab)])
        rows = [dict(action='tap', actual=0, cue='open'), dict(action='tap', actual=1, cue='tab')]
        opening = dict(cue='open', event='opening', at=.06)
        opened = dict(cue='open', event='opened', at=.55)
        loaded = dict(cue='open', event='preloaded', at=.57)
        def verify(events, stable=.61):
            verify_pass(plan, rows, [], sheet=events, settled=[dict(id='tab', at=stable)])
        verify([opening, opened])
        for events in [[], [opening], [opened, opening], [opening, opened, opened],
                       [opening, dict(opened, cue='other')], [opening, opened, loaded],
                       [opening, dict(opened, at=.93)]]:
            with self.subTest(events=events), self.assertRaises(ValueError):
                verify(events)
        for stable in [.54, .56, .8]:
            with self.subTest(stable=stable), self.assertRaises(ValueError):
                verify([opening, opened], stable)
        button['preloadTab'] = 'file'
        validate_dependencies(plan['beats'], 2)
        verify([opening, opened, loaded])
        for tail in [[], [dict(loaded, at=.35)], [dict(loaded, at=1.1)]]:
            with self.subTest(tail=tail), self.assertRaises(ValueError):
                verify([opening, opened, *tail])

    def test_glass_dismissal_has_its_own_clock_and_does_not_delay_the_tab(self):
        scale = 4/3
        button = dict(action='tap', target='composer.attach', cue=dict(id='open', at=0, native=['glassIn']),
                      params=dict(glassDismissalScale=scale))
        validate_dependencies([button], 3)
        for value in (0, -1, True, None, 'slow', float('nan'), float('inf')):
            with self.subTest(scale=value), self.assertRaisesRegex(ValueError, 'dismissal scale'):
                validate_dependencies([dict(button, params=dict(glassDismissalScale=value))], 3)
        with self.assertRaisesRegex(ValueError, 'dismissal scale'):
            validate_dependencies([dict(button, cue=dict(id='open', at=0))], 3)

        tab = dict(action='tap', cue=dict(id='tab', when='open', settled='sheet.button:Checklist', delay=.1))
        plan = dict(frames=180, beats=[dict(button, glassDismissalScale=scale), tab],
                    motionProfile=dict(durationScale=1.25))
        rows = [dict(action='tap', actual=0, cue='open'), dict(action='tap', actual=.8, cue='tab')]
        events = [dict(cue='open', event=name, at=t, durationScale=s) for name, t, s in [
            ('opening', .05, 1.25), ('opened', .55, 1.25), ('closing', 2, scale), ('closed', 2.54, scale)]]
        for warm in (True, False):
            def verify(sheet):
                verify_pass(plan, rows, [], warmup=warm, sheet=sheet, settled=[dict(id='tab', at=.63)])
            verify(events)
            for bad in (events[:-1], events[:-2], events + events[-1:], events[:2] + events[:1],
                        events[:2] + [dict(events[2], durationScale=1.25), events[3]],
                        events[:3] + [dict(events[3], at=3.1)], events[:2] + events[:1:-1]):
                with self.assertRaisesRegex(ValueError, 'glass dismissal'):
                    verify(bad)

    def test_reject_stale_history_mapping(self):
        for index, change in [(4, {'media': {'type': 'file'}}), (5, {'replyTo': 3}),
                              (5, {'from': 'me'}), (5, {'from': 'Missing contact'}), (5, {'text': ''})]:
            take = copy.deepcopy(self.catalog['more_upload'])
            take['profile']['groups'][0]['messages'][index].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                apply_timeline(take['script'], take['profile'])

    def test_native_return_rejects_changed_catalog_and_invalid_clock(self):
        timeline = read(P / 'timelines/more_upload.json')
        for value in (0, -1, True, float('nan'), '2'):
            take = copy.deepcopy(self.catalog['more_upload'])
            with self.subTest(speed=value), patch('scenario.read', return_value=dict(timeline, dustSpeed=value)):
                with self.assertRaisesRegex(ValueError, 'dust speed'):
                    apply_timeline(take['script'], take['profile'])
        take = self.catalog['more_upload']
        next(b for b in take['script']['beats'] if b['action'] == 'scroll')['action'] = 'tap'
        with self.assertRaisesRegex(ValueError, 'Invalid omitted action'):
            apply_timeline(take['script'], take['profile'])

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

    def test_held_drag_requires_the_same_point_and_client_confirmation(self):
        take = self.catalog['wallpapers']
        plan = apply_timeline(take['script'], take['profile'], directed=True)
        out, back = [b for b in take['script']['beats'] if b['action'] == 'drag']
        out['cue'] = dict(id='dim', at=0)
        validate_dependencies([out, back], 4)
        for pair in ([out], [out, dict(back, params={})], [out, {**back, 'from': out['from']}]):
            with self.assertRaises(ValueError):
                validate_dependencies(pair, 4)
        actions = {b['cue']['id']: b for b in plan['beats']}
        rows = [dict(cue='dim', actual=1, **out['from']), dict(cue='brighten', actual=2, **back['from'])]
        taps = [dict(t=1, **out['from'], keepDown=True), dict(t=2, **back['from'], resumeDrag=True)]
        verify_touches(actions, rows, taps)
        del taps[0]['keepDown']
        with self.assertRaises(ValueError):
            verify_touches(actions, rows, taps)

    def test_touches_follow_visible_actions(self):
        actions = {'a': dict(action='tap', hidden=True), 'b': dict(action='press')}
        rows = [dict(cue='a', actual=.5), dict(cue='b', actual=1, x=42, y=12)]
        verify_touches(actions, rows, [dict(t=1, x=42, y=12)])
        with self.assertRaises(ValueError):
            verify_touches(actions, rows, [])
        with self.assertRaises(ValueError):
            verify_touches(actions, rows, [dict(t=.9, x=42, y=12)])


class ReceiptTests(unittest.TestCase):
    def test_article_preserves_the_catalog_and_sends_only_when_settled(self):
        source = read(P/'catalog.json')['rich_formatting']
        original = copy.deepcopy(source)
        plan = apply_timeline(source['script'], source['profile'], directed=True)
        actions = source['script']['beats']
        by_id = {b['cue']['id']: b for b in actions}
        original['profile']['channels'][0]['messages'][0]['time'] = '9:41:30 PM'
        self.assertEqual(source['profile'], original['profile'])
        self.assertEqual(plan['frames'], 840)
        # A missing type target in the old script meant the chat composer.
        original['script']['beats'][4].setdefault('target', 'composer.input')
        catalog_actions = [b for b in actions if b.get('name') != 'dismissOverlays']
        for key in ('action', 'name', 'text', 'target', 'touch'):
            self.assertEqual([b.get(key) for b in catalog_actions], [b.get(key) for b in original['script']['beats']])
        self.assertTrue(by_id['intro']['rollIn'])
        self.assertEqual(by_id['intro']['stagger'], .000885)
        self.assertEqual(by_id['send']['cue']['settled'], '@articleEnd')
        self.assertFalse(by_id['send']['touch'])
        self.assertEqual(by_id['publish']['cue']['after'], 'send')
        for action in (b for b in actions if b['action'] == 'tap'):
            self.assertIn('controlPressScale', action['params'])
            self.assertGreaterEqual(action['motion']['hold'], .09)
        self.assertAlmostEqual(by_id['media']['params']['headingDuration'] * 60,
                               plan['checks']['article']['headingFrames'], places=4)
        self.assertEqual(by_id['close']['cue']['settled'], '@articleClosed')
        self.assertEqual(by_id['close']['name'], 'dismissOverlays')
        self.assertEqual(by_id['finish']['cue']['after'], 'close')
        self.assertTrue(by_id['scroll']['params']['renderServer'])
        self.assertAlmostEqual(by_id['media']['params']['tableDuration'] * 60,
                               plan['checks']['article']['tableFrames'], places=4)
        for name in ('intro', 'photo', 'scroll', 'table', 'send'):
            self.assertNotIn('stage', by_id[name]['cue'])

    def test_article_heading_uses_the_authored_curve_and_short_face_change(self):
        source = read(P/'catalog.json')['rich_formatting']
        script = copy.deepcopy(source['script'])
        plan = apply_timeline(script, copy.deepcopy(source['profile']), directed=True)
        params, = (b['params'] for b in script['beats'] if b.get('name') == 'richEditorAnimate')
        self.assertEqual(plan['checks']['article']['headingFrames'], 28)
        self.assertAlmostEqual(params['headingBlend'] * 60, 3)
        self.assertEqual(params['headingCurve'], [.32, 0, .29, 1])

        for key, value in [('headingCurve', [0, 0, 1]), ('headingCurve', [1.2, 0, .4, 1]),
                           ('headingBlend', 0), ('headingBlend', .4), ('headingDuration', .6)]:
            spec = read(P/'direction/rich_formatting.json')
            media, = (c['params'] for c in spec['cues'] if c.get('match') == 'richEditorAnimate')
            media[key] = value
            with self.subTest(key=key, value=value), patch('direction.read', return_value=spec):
                with self.assertRaisesRegex(ValueError, 'article.heading|Article heading'):
                    apply_timeline(copy.deepcopy(source['script']), copy.deepcopy(source['profile']), directed=True)

    def test_article_heading_must_remain_visible_and_grow_over_multiple_frames(self):
        def sample(width):
            rgb = np.full((540, 360, 3), 250, np.uint8)
            rgb[137:150, 15:15+width] = 15
            return rgb

        article = dict(heading_start=1, heading_frames=30)
        previous = None
        for n in range(60, 101):
            previous = continuous.track_heading(sample(60 + min(30, n-60)*6), article, n, previous)
        self.assertEqual(article['heading_moving_frames'], 30)
        with self.assertRaisesRegex(ValueError, 'vanished'):
            continuous.track_heading(sample(0), article, 75, previous)
        with self.assertRaisesRegex(ValueError, 'sustained'):
            previous = None
            for n in range(60, 101):
                previous = continuous.track_heading(sample(60 if n < 65 else 240), article, n, previous)

    def test_article_requires_a_live_table_and_measured_scroll_before_send(self):
        plan = dict(warmup=True, checks=dict(article=dict(tableFrames=35, headingFrames=34)))
        times = dict(expand=1.983, format=3.033, heading=3.983, photo=4.983, scroll=5.083,
                     table=6, sights=6.61, send=11.983, publish=12.116)
        taps = ['expand', 'format', 'heading', 'photo', 'table', 'send']
        rows = ['beat ' + json.dumps(dict(cue=k, actual=t, action='tap' if k in taps else 'command',
                                         motionDuration=.133)) for k, t in times.items()]
        rows += ['control press ' + cue for cue in taps]
        rows += ['richEditor heading: 34 frames, 2 runs at 4.150']
        rows += ['bottom {"id":"post"}', 'command effectBurst at 0.817', 'command effectBurst: released',
                 'command richEditorFocus titleEnd', 'command richEditorFocus end',
                 'richEditor photo flight: from 270,540', 'richEditor photo landed',
                 'command richEditorScroll 5.083333-11.933333: offset 0 -> 2334 (measured; document end now 0), curve [], render server true',
                 'command richEditorFocus end', 'richEditor table reveal: 35 frames at 6.05',
                 'command richEditorReveal [3, 4, 5]', 'command richEditorReveal [7, 8]', 'command richEditorReveal [9]',
                 'richEditorScroll: done at 11.950, offset 2334, document end 2334',
                 'command richEditorSend', 'bottom {"id":"post"}']
        final = '\n'.join(rows)
        warm = ''.join('warmup ' + row.replace('measured;', 'endOffset;') + '\n' for row in rows)
        self.assertEqual(continuous.check_article(warm + final, plan)['table_frames'], 35)
        for old, new in [('measured;', 'endOffset;'), ('35 frames', '20 frames'),
                         ('document end 2334', 'document end 2300'), ('photo landed', 'photo failed'),
                         ('11.950', '12.02'), ('34 frames', '1 frames'), ('4.150', '4.500'),
                         ('control press photo', ''), ('12.116', '11.983'),
                         ('command richEditorSend', 'command richEditorSend: no editor')]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                continuous.check_article(warm + final.replace(old, new), plan)

    def test_quick_replies_follow_the_catalog_and_keep_one_live_drag(self):
        source = read(P/'catalog.json')['quick_replies']
        original = copy.deepcopy(source)
        plan = apply_timeline(source['script'], source['profile'], directed=True)
        actions = source['script']['beats']
        by_id = {b['cue']['id']: b for b in actions}
        self.assertEqual(source['profile'], original['profile'])
        self.assertEqual(plan['frames'], 600)
        self.assertEqual([b['target'] for b in actions if b['action'] == 'tap'],
                         ['quickReplies.row:/reservation', 'quickReplies.row:/special'])
        self.assertEqual([b['text'] for b in actions if b['action'] == 'type'], ['/', 'reservation', '/'])
        self.assertEqual([b['target'] for b in actions if b['action'] == 'drag'], ['quickReplies.list'])
        self.assertEqual(by_id['browse']['params']['by'], [0, -319])
        self.assertAlmostEqual(by_id['browse']['motion']['move']['duration'], .81)
        self.assertEqual(by_id['filter']['cue']['overlap'], 'browse')
        self.assertEqual(by_id['filter']['stagger'], .032)
        self.assertTrue(by_id['filter']['params']['filterOnce'])
        self.assertEqual(by_id['thanks']['params'], original['script']['beats'][6]['params'])
        self.assertEqual(by_id['cleanup']['name'], 'deleteSent')
        self.assertEqual(by_id['cleanup']['params'], dict(includeIncoming=True, dust=True, loadedBatch=True))
        self.assertEqual(by_id['finish']['cue']['settled'], '@dust:cleanup')
        for parent, child in [('reservation', 'thanks'), ('thanks', 'reopen'), ('special', 'cleanup')]:
            self.assertTrue(by_id[parent]['cue']['tracksMessage'])
            self.assertNotIn('stage', by_id[parent]['cue'])
            self.assertEqual(by_id[child]['cue']['when'], parent)
            self.assertTrue(by_id[child]['cue']['checkBottom'])
        original['script']['beats'][5]['target'] = 'quickReplies.row:/missing'
        with self.assertRaisesRegex(ValueError, 'Invalid shortcut'):
            apply_timeline(original['script'], original['profile'], directed=True)

    def test_quick_replies_are_stored_once_and_only_this_batch_can_be_deleted(self):
        plan = dict(frames=180, beats=[
            dict(action='tap', cue=dict(id='first', at=0, tracksMessage=True, messageCount=1)),
            dict(action='command', name='injectMessage',
                 cue=dict(id='question', when='first', tracksMessage=True, messageCount=1, checkBottom=True)),
            dict(action='tap', cue=dict(id='last', when='question', tracksMessage=True, messageCount=1)),
            dict(action='command', name='deleteSent', nativeDust=True, cue=dict(id='cleanup', when='last'))])
        validate_dependencies(plan['beats'], 3)
        beats = [dict(action=b['action'], cue=b['cue']['id'], actual=.5*i) for i, b in enumerate(plan['beats'])]
        events = [dict(cue=k, at=t, event=kind, ids=[mid]) for k, t, kind, mid in [
            ('first', .1, 'shortcut', 'a'), ('question', .6, 'received', 'b'), ('last', 1.1, 'shortcut', 'c')]]
        events.append(dict(cue='cleanup', at=1.6, event='removed', ids=['a','b','c']))
        dust = [dict(cue='cleanup', at=t, event=e, ids=['c', 'a', 'b'])
                for e, t in [('started', 1.7), ('finished', 2.4)]]

        def verify(receipts, latest='a', warmup=False):
            verify_pass(plan, beats, receipts, warmup=warmup, dust=dust,
                        bottom=[dict(cue='question', id=latest, gap=10)])
        verify(events)
        verify(events, warmup=True)
        with self.assertRaisesRegex(ValueError, 'different message'):
            verify(events, latest='old')
        for i, change in [(0, dict(event='enqueued')), (0, dict(at=.55)), (2, dict(ids=['b'])),
                          (2, dict(ids=['c','d'])), (3, dict(ids=['a','c'])), (3, dict(ids=['a','b','old']))]:
            bad = copy.deepcopy(events)
            bad[i].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                verify(bad)

    def test_emoji_keeps_the_4gb_renderer_and_validates_the_catalog_pace(self):
        catalog = read(P/'catalog.json')
        upload = catalog['more_upload']
        apply_timeline(upload['script'], upload['profile'], directed=True)
        reference = next(b for b in upload['script']['beats'] if b['cue']['id'] == 'restore')
        emoji = catalog['animated_emoji']
        plan = apply_timeline(emoji['script'], emoji['profile'], directed=True)
        drafts = {b['cue']['id']: b for b in emoji['script']['beats']}
        receipts, beats = [], []
        plan['beats'] = [b for b in plan['beats'] if 'typingTarget' in b]
        for i, item in enumerate(plan['beats']):
            key = item['cue']['id']
            draft = drafts[key]
            for param in ('target', 'rollIn', 'params'):
                self.assertEqual(draft[param], reference[param])
            self.assertEqual(draft['stagger'], item['typingStagger'])
            item['cue'] = dict(id=key, at=i)
            beats.append(dict(action='type', actual=i, cue=key))
            receipts.append(dict(cue=key, target=draft['target'], strips=12,
                                 stagger=draft['stagger'], glyph=.133, blur=False))
        self.assertEqual(len(receipts), 1)
        self.assertEqual(receipts[0]['stagger'], .023)
        for warmup in (False, True):
            verify_pass(plan, beats, [], warmup=warmup, typing=receipts)
            with self.assertRaisesRegex(ValueError, 'typing differs'):
                verify_pass(plan, beats, [], warmup=warmup,
                            typing=[dict(receipts[0], stagger=reference['stagger'])])

    def test_chat_drafts_use_file_upload_typing_in_both_passes(self):
        catalog = read(P/'catalog.json')
        settings = []
        for key in ['more_upload', 'effects']:
            take = catalog[key]
            plan = apply_timeline(take['script'], take['profile'], directed=True)
            script = {b['cue']['id']: b for b in take['script']['beats']}
            draft = script['draft']
            self.assertFalse(draft['rollIn'])
            self.assertEqual(draft['stagger'], 0)
            restore = script['restore']
            self.assertNotIn('stage', restore['cue'])
            settings.append((restore['target'], restore['rollIn'], restore['stagger'], restore['params']))
            self.assertEqual([b['cue']['id'] for b in plan['beats'] if 'typingTarget' in b], ['restore'])
        self.assertEqual(*settings)
        self.assertEqual(settings[0], ('composer.input', True, .00353, dict(
            glyph=.133, blur=False, growLines=False, hintFade=True, hintFadeLag=-1.5, caret=False)))
        plan['beats'] = [dict(action='type', cue=dict(id='restore', at=0), typingTarget='composer.input')]
        row = dict(cue='restore', action='type', actual=0)
        receipt = dict(cue='restore', target='composer.input', strips=25, stagger=.00353, glyph=.133, blur=False)
        for warmup in [False, True]:
            verify_pass(plan, [row], [], warmup=warmup, typing=[receipt])
            for wrong in [dict(glyph=.22), dict(stagger=.0045), dict(strips=0), dict(blur=True)]:
                with self.assertRaisesRegex(ValueError, 'typing differs'):
                    verify_pass(plan, [row], [], warmup=warmup, typing=[dict(receipt, **wrong)])
            for missing in [[], [receipt, receipt], [dict(receipt, target='todo.title')]]:
                with self.assertRaisesRegex(ValueError, 'client typing animation'):
                    verify_pass(plan, [row], [], warmup=warmup, typing=missing)

    def test_all_directed_input_fields_use_the_same_rendering(self):
        catalog = read(P/'catalog.json')
        targets = set()
        for key, take in catalog.items():
            if '/' in key or not any(b['action'] == 'type' for b in take['script']['beats']):
                continue
            with self.subTest(scene=key):
                plan = apply_timeline(take['script'], take['profile'], directed=True)
                style = plan['motionProfile']['typing']
                for beat, item in zip(take['script']['beats'], plan['beats']):
                    if beat['action'] != 'type' or not beat.get('text') or beat['cue'].get('at', 0) < 0:
                        self.assertNotIn('typingTarget', item)
                        continue
                    targets.add(item['typingTarget'])
                    self.assertEqual(beat['target'], item['typingTarget'])
                    self.assertTrue(beat['rollIn'])
                    self.assertNotIn('stage', beat['cue'])
                    self.assertEqual(beat['stagger'], item.get('typingStagger', style['stagger']))
                    for k, v in style['params'].items():
                        self.assertEqual(beat['params'][k], v)
                    if beat['params'].get('filterOnce'):
                        self.assertTrue(beat['params']['append'])
        self.assertTrue({'composer.input', 'chatbots.field', 'todo.title', 'todo.item[0]'} <= targets)

    def test_arrival_needs_playback_and_draft_needs_finished_dust(self):
        beats = [
            dict(action='command', name='deliver', cue=dict(id='reply', at=0, tracksEffect=True)),
            dict(action='command', name='deleteSent', params={'dust': True}, nativeDust=True,
                 cue=dict(id='clear', when='reply', settled='@effect:reply', delay=.4)),
            dict(action='type', cue=dict(id='draft', when='clear', settled='@dust:clear', delay=.05))]
        plan = dict(frames=180, beats=beats)
        validate_dependencies(beats, 3)
        rows = [dict(cue=b['cue']['id'], action=b['action'], actual=i) for i, b in enumerate(beats)]
        receipts = [dict(cue='reply', at=.04, event='received', ids=['p:1']),
                    dict(cue='clear', at=1.05, event='removed', ids=['p:1'])]
        start = dict(id='reply', at=.2, frames=180, fps=60)
        dust = [dict(cue='clear', at=t, event=name, ids=['p:1'])
                for t, name in [(1.1,'started'), (1.7,'finished')]]
        ready = [dict(id='clear', at=.3), dict(id='draft', at=1.8)]
        def verify(playback, gates=ready, warmup=False):
            verify_pass(plan, rows, receipts, dust=dust, playback=playback, settled=gates, warmup=warmup)
        verify([start])
        verify([dict(start, frames=0)], warmup=True)
        for playback in [[], [start, start], [dict(start, frames=0)], [dict(start, at=.5)]]:
            with self.assertRaises(ValueError):
                verify(playback)
        with self.assertRaisesRegex(ValueError, 'did not wait'):
            verify([start], [ready[0], dict(id='draft', at=1.6)])
        beats[1]['cue']['settled'] = '@effect:missing'
        with self.assertRaisesRegex(ValueError, 'matching effect'):
            validate_dependencies(beats, 3)

    def test_effects_direction_preserves_native_picker_and_multiline_layout(self):
        take = read(P/'catalog.json')['effects']
        plan = apply_timeline(take['script'], take['profile'], directed=True)
        beats = {b['cue']['id']: b for b in take['script']['beats']}
        self.assertAlmostEqual(beats['browse']['motion']['move']['duration'], .8 * 1.25)
        self.assertEqual(beats['keyboard']['name'], 'keyboardInCrop')
        self.assertEqual(plan['checks']['keyboardImage']['top'], take['script']['usefulHeight'])
        self.assertTrue(next(b for b in plan['beats'] if b['cue']['id'] == 'browse')['nativeScroll'])
        self.assertFalse(any(b.get('name') in ('openKeyboard', 'keyboardSlide') for b in beats.values()))
        self.assertIn('bezier', beats['browse']['motion']['move'])
        other = read(P/'catalog.json')['effects']
        other['script']['beats'][1]['text'] += '!'
        changed = apply_timeline(other['script'], other['profile'], directed=True)
        self.assertNotEqual(plan['script_sha256'], changed['script_sha256'])
        self.assertEqual(plan['checks']['loop'], ['draftStart', 'draftRestored'])
        self.assertEqual(beats['restore']['text'], beats['draft']['text'])
        self.assertFalse(beats['restore']['params']['growLines'])
        self.assertEqual(beats['restore']['cue']['settled'], '@dust:cleanup')
        self.assertTrue(beats['cleanup']['params']['includeIncoming'])
        for key in ('options', 'expand', 'send', 'restore'):
            self.assertNotIn('stage', beats[key]['cue'])
        for key in ('champagne', 'sticker', 'send'):
            self.assertEqual(beats[key]['cue']['settled'], beats[key]['target'])
        for key in ('rainbow', 'video', 'cleanup'):
            self.assertTrue(beats[key]['cue']['checkBottom'])
            self.assertTrue(beats[key]['cue']['settled'].startswith('@effect:'))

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

    def test_marks_keep_the_confirmed_checklist_above_the_composer(self):
        plan = dict(beats=self.plan['beats'][:2] + [
            dict(action='command', name='remoteTodoCompletion', cue=dict(
                id=key, when=parent, tracksMessage=True, messageCount=1, checkBottom=True))
            for key, parent in [('first', 'ack1'), ('second', 'first')]] + [
            dict(action='command', name='deleteSent', cue=dict(id='reset', when='second', checkBottom=True))])
        validate_dependencies(plan['beats'], 3)
        rows = [dict(cue=b['cue']['id'], action=b['action'], actual=i / 2)
                for i, b in enumerate(plan['beats'])]
        events = self.events[:2] + [
            dict(cue='first', at=1.04, event='received', ids=['peer:notice1']),
            dict(cue='second', at=1.54, event='received', ids=['peer:notice2']),
            dict(cue='reset', at=2.1, event='removed', ids=['peer:c1', 'peer:notice1', 'peer:notice2'])]
        bottom = [dict(cue=key, id='peer:c1', gap=gap)
                  for key, gap in [('first', 10), ('second', 34), ('reset', 58)]]
        verify_pass(plan, rows, events, bottom=bottom)
        with self.assertRaisesRegex(ValueError, 'different message'):
            verify_pass(plan, rows, events, bottom=bottom[:2] + [dict(bottom[2], id='peer:notice2')])
        plan['beats'][2]['cue']['messageCount'] = 2
        with self.assertRaisesRegex(ValueError, 'Invalid direct message'):
            validate_dependencies(plan['beats'], 3)

    def test_two_sends_one_reset(self):
        validate_dependencies(self.plan['beats'], 3)
        verify_pass(self.plan, self.rows, self.events, warmup=True)
        verify_pass(self.plan, self.rows, self.events)

    def test_native_deletion_requires_one_visible_batch_and_its_completion(self):
        self.plan['frames'] = 180
        self.plan['beats'][4]['nativeDust'] = True
        start = dict(cue='reset', at=2.27, event='started', ids=['peer:c1', 'peer:c2'])
        finish = dict(start, at=2.95, event='finished')
        verify_pass(self.plan, self.rows, self.events, dust=[start, finish])
        for batch in ([], [start], [finish, start], [start, start, finish],
                      [dict(start, ids=['peer:c2']), finish], [start, dict(finish, ids=['peer:c3'])],
                      [dict(start, at=1.99), finish], [start, dict(finish, at=3.01)]):
            with self.subTest(batch=batch), self.assertRaises(ValueError):
                verify_pass(self.plan, self.rows, self.events, dust=batch)

    def test_reply_must_land_above_input_before_next_action_and_be_removed(self):
        self.plan['beats'][:2] = [
            dict(action='command', name='deliverIncomingMessage', cue=dict(id='reply', at=0, replyFromHistory=5)),
            dict(action='tap', cue=dict(id='attach', when='reply', checkBottom=True, delay=.2))]
        self.plan['beats'][2]['cue'] = dict(id='two', after='attach', sends=True)
        self.rows[:2] = [dict(cue='reply', action='command', actual=0), dict(cue='attach', action='tap', actual=.5)]
        self.events[:2] = [dict(cue='reply', at=.25, event='received', ids=['peer:c1'])]
        validate_dependencies(self.plan['beats'], 3)
        row = dict(cue='attach', gap=13, id='peer:c1')
        verify_pass(self.plan, self.rows, self.events, bottom=[row])
        for bottom in [[], [dict(row, gap=-1)], [dict(row, id='peer:other')]]:
            with self.subTest(bottom=bottom), self.assertRaises(ValueError):
                verify_pass(self.plan, self.rows, self.events, bottom=bottom)
        self.events[-1]['ids'] = ['peer:c2']
        with self.assertRaisesRegex(ValueError, 'after cleanup'):
            verify_pass(self.plan, self.rows, self.events, bottom=[row])
        self.events[-1]['ids'].append('peer:c1')
        self.events[0]['at'] = .4
        with self.assertRaisesRegex(ValueError, 'before native completion'):
            verify_pass(self.plan, self.rows, self.events, bottom=[row])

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
