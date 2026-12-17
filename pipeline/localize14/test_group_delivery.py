import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import group_delivery as delivery


class Batches(unittest.TestCase):
    def test_full_set_and_verification(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(delivery, 'SCENES', ['no_ads']):
            root = Path(tmp).resolve()
            dest = root / 'packs'
            playlist = {'edition':delivery.EDITION, 'complete':True, 'counts':{}, 'clips':{}}
            for code, language in delivery.DIRS.items():
                playlist['counts'][code] = 2
                for platform, folder in delivery.PLATFORMS.items():
                    name = f'premium/{language}/{folder}/no_ads.mp4'
                    clip = root / name
                    clip.parent.mkdir(parents=True)
                    clip.write_bytes(name.encode())
                    playlist['clips'][f'{code}/{platform}/no_ads'] = {
                        'file': name, 'sha256': delivery.digest(clip)}
            source = json.dumps(playlist).encode()
            (root/'clips.json').write_bytes(source)
            (root/'verification.json').write_text(json.dumps({
                'playlistSHA256': hashlib.sha256(source).hexdigest()}))
            summary = delivery.distribute(root, dest)
            self.assertEqual(len(summary['groups']), 5)
            self.assertEqual(delivery.distribute(root, dest, True), summary)
            self.assertTrue((dest/'pt-br-ko-ms-ru/portuguese-brazil/android/no_ads.mp4').is_file())
            with self.assertRaises(FileExistsError):
                delivery.distribute(root, dest)
            copy = dest/'ar-be-nl-en/english/iOS/no_ads.mp4'
            copy.write_bytes(b'changed')
            self.assertNotEqual(copy.read_bytes(), (root/'premium/english/iOS/no_ads.mp4').read_bytes())
            with self.assertRaises(ValueError):
                delivery.distribute(root, dest, True)
            (root/'clips.json').write_bytes(source + b' ')
            with self.assertRaises(ValueError):
                delivery.distribute(root, root/'bad')
            self.assertFalse((root/'bad').exists())
