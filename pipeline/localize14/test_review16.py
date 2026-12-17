import gzip
import json
from pathlib import Path
import tempfile
import unittest

import review_changes
from scene_spec import SCENES, DIRS, frames
from ui.targets import (animated_checkmark, complete_translations, localize_quick_replies,
                        menu_checkmark, reaction_pack)
from verification import check_revision, REVISION_REPORTS


class LocalizedCapture(unittest.TestCase):
    def test_new_year_chat_matches_the_ordered_peer(self):
        from ui.scene_strings import english_party
        party = 'NY24 Party'
        en = english_party(dict(groups=[dict(title=party)], chatListOrder=[party]))
        self.assertEqual(en['groups'][0]['title'], 'New Year 2027')
        self.assertEqual(en['chatListOrder'], ['New Year 2027'])
        path = Path(__file__).parent/'translations/groups.tsv'
        keys, *rows = [row.split('|') for row in path.read_text().splitlines()]
        index = keys.index(party)
        self.assertEqual({row[0] for row in rows}, set(DIRS)-{'en'})
        for row in rows:
            digits = ''.join(ch for ch in row[index] if ch.isdecimal())
            self.assertEqual(int(digits), 2027, row[0])

    def test_commands_are_identifiers(self):
        for lang in DIRS:
            for prefix in ('quickReplies', 'mentions'):
                rows = [dict(shortcut='alias'+str(i), reply=lang+str(i)) for i in range(9)]
                script = {'beats': [
                    dict(action='type', text='/', params={}),
                    dict(action='type', text='alias3', params={'filterOnce': True}),
                    dict(action='tap', target=prefix+'.row:/alias3'),
                    dict(action='tap', target=prefix+'.row:/alias2')]}
                localize_quick_replies({'quickReplies': rows}, script, lang)
                self.assertEqual([row['shortcut'] for row in rows],
                    'menu hours special reservation favorites allergies payment takeout feedback'.split())
                self.assertEqual([row['reply'] for row in rows], [lang+str(i) for i in range(9)])
                self.assertEqual([b.get('text') or b.get('target') for b in script['beats']],
                    ['/', 'reservation', prefix+'.row:/reservation', prefix+'.row:/special'])

    def test_both_native_pack_selectors(self):
        pack = [{'shortName':'FredThePug'}, {'shortName':'CutieMadeline', 'title':'Cutie Madeline'},
                {'shortName':'RoboEmoji', 'title':'Robo Emoji',
                'emoji':[{'emoji':'🤖'} for _ in range(32)]}]
        script = {'beats': [
            {'name':'pinPackEmoji', 'params':{'packs':['FredThePug']}},
            {'target':'reactions.tile:Fred the Pug/16', 'params':{'section':'Fred the Pug'}},
            {'target':'reactions.tile:fredthepug:16'},
            {'params':{'reactions':[{'customEmoji':'selected-pug'}]}}]}
        reaction_pack(pack, script)
        self.assertEqual([p['shortName'] for p in pack], ['RoboEmoji'])
        self.assertEqual(len(pack[0]['emoji']), 16)
        self.assertEqual(script['beats'][1]['target'], 'reactions.tile:Robo Emoji/16')
        self.assertEqual(script['beats'][2]['target'], 'reactions.tile:roboemoji:16')
        self.assertNotIn('pug', json.dumps(script).lower())
        self.assertEqual(pack[0]['emoji'][15]['name'], script['beats'][3]['params']['reactions'][0]['customEmoji'])

    def test_menu_preserves_the_original_drawings(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = json.loads(gzip.decompress(animated_checkmark().read_bytes()))
            path = menu_checkmark(Path(tmp))
            b = json.loads(gzip.decompress(path.read_bytes()))
            self.assertEqual(menu_checkmark(Path(tmp)), path)
            def drawings(obj):
                if isinstance(obj, list):
                    return list(map(drawings, obj))
                if isinstance(obj, dict):
                    return {k:drawings(v) for k,v in obj.items() if k != 't'}
                return obj
            self.assertEqual(drawings(a), drawings(b))
            def reveal(clip):
                return clip['layers'][0]['shapes'][1]['it'][1]['g']['k']['k'][-1]['t']
            self.assertEqual(reveal(a), 115)
            self.assertLessEqual(reveal(b), 48)

    def test_localized_chat_speaker(self):
        cases = [('pt-br','Olá','Olá'),
                 ('ru','Всегда хотел побывать в Китае','хотела'),
                 ('uk','Завжди хотів побувати в Китаї','хотіла'),
                 ('be','Заўсёды хацелася пабываць у Кітаі','хацелася'),
                 ('pl','Zawsze chciałem pojechać do Chin','chciałam')]
        for code, text, word in cases:
            body = {'translations':{'en':'Hello'}}
            complete_translations({}, {'beats':[{'params':body}]}, code, {'Hello':text})
            self.assertIn(word, body['translations'][code])
            if code == 'pt-br':
                self.assertEqual(body['translations']['pt'], body['translations']['pt-br'])

    def test_flight_assets_are_tied_to_the_keyboard(self):
        import hashlib
        from scene_spec import FLIGHT_ASSETS, valid_flights
        with tempfile.TemporaryDirectory() as tmp:
            assets = Path(tmp)
            layers = []
            meta = {'notes':{'registration':{'picker':'loaded-ime-2', 'flights':[[],[]], 'stickers':layers}}}
            for path in FLIGHT_ASSETS:
                source = assets/path
                source.parent.mkdir(parents=True, exist_ok=True)
                source.write_text(path)
                layers.append(dict(poses=list(range(22)),rms=5,
                                   sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
            self.assertTrue(valid_flights(meta,assets))
            source.write_bytes(b'changed')
            self.assertFalse(valid_flights(meta,assets))

    def test_jump_list_covers_review(self):
        platforms = {'ios', 'android', 'both'}
        for row in review_changes.NOTES:
            self.assertIn(row['scene'], SCENES)
            self.assertIn(row['lang'], DIRS)
            self.assertIn(row['os'], platforms)
            self.assertTrue(row['note'].strip())
            self.assertTrue(row['frames'] and all(0 < t <= frames(row['scene'], 'iOS') for t in row['frames']))

    def test_empty_regression_report_cannot_sign_release(self):
        with tempfile.TemporaryDirectory() as tmp:
            for report in REVISION_REPORTS.values():
                (Path(tmp)/report).write_text('{}')
            with self.assertRaises(ValueError):
                check_revision(Path(tmp), {}, DIRS)
