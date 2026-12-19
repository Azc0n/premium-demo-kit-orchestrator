import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import capture_queue
import continuous as c


class CaptureQueueTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        env = patch.dict(os.environ, HOME=work.name, PREMIUM_IOS_LOCK_FD='')
        env.start()
        self.addCleanup(env.stop)

    def test_batch_selects_one_booted_project_simulator_for_all_twenty_languages(self):
        folder = self.root / 'movies'
        devices = self.root / 'dev'
        devices.mkdir()
        (devices / '1').write_text('offline')
        (devices / '2').write_text('selected')
        booted = json.dumps({'devices': {'iOS': [{'udid': 'unrelated'}, {'udid': 'selected'}]}})
        languages = 'en fa de nl es ar it pt-br ko ms ru fr id uk uz pl tr be he kk'.split()
        catalog = self.root / 'languages.json'
        c.write(catalog, dict(languages=[dict(code=lang) for lang in languages]))
        events = []

        def capture(base, dest, lang, scene, device, **options):
            events.append(('record', lang, (devices / str(device)).read_text()))
            dest.write_text(lang)
            c.write(dest.with_suffix('.json'), dict(lang=lang))
            return dict(frames=1182)

        def verify(path, count):
            events.append(('export', path.read_text(), count))

        args = ['continuous.py', '--directed', '--scene', 'effects', '--lang', 'all', '--output', str(folder)]
        with patch.object(sys, 'argv', args), patch.object(c, 'I', self.root), patch('builtins.print'), \
                patch.object(c, 'locate', return_value=catalog), patch.object(c, 'record_best', capture), \
                patch.object(c, 'verify_export', verify), patch('subprocess.check_output', return_value=booted) as listing:
            c.main()
        listing.assert_called_once()
        self.assertEqual(events, [event for lang in languages
                                 for event in [('record', lang, 'selected'), ('export', lang, 1182)]])
        self.assertEqual(len(list(folder.glob('*.mp4'))), 20)

    def test_setup_lock_survives_helper_exit_and_blocks_independent_capture(self):
        # As in render.sh, the parent descriptor remains open during the build.
        path = self.root / 'Library/Caches/premium-demo-kit/ios.lock'
        path.parent.mkdir(parents=True)
        with path.open('a') as owner:
            env = dict(os.environ, PREMIUM_IOS_LOCK_FD=str(owner.fileno()))
            slot = subprocess.check_output([sys.executable, capture_queue.__file__, '2'],
                                           env=env, pass_fds=(owner.fileno(),), text=True)
            self.assertEqual(slot.strip(), '2')
            with path.open('a') as contender, self.assertRaises(BlockingIOError):
                fcntl.flock(contender, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with patch.dict(os.environ, env), capture_queue.reserve() as child:
                self.assertTrue(os.path.samefile(child.fileno(), owner.fileno()))
        with path.open('a') as contender:
            fcntl.flock(contender, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def test_reexport_does_not_claim_a_simulator(self):
        args = ['continuous.py', '--reuse', '--workspace', str(self.root)]
        with patch.object(sys, 'argv', args), patch.object(c, 'render'), patch.object(c, 'reserve') as reserve:
            c.main()
        reserve.assert_not_called()
