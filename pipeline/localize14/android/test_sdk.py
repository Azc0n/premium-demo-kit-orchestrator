"""Regression tests for preparing a fresh device using different SDK installations."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import bootstrap


class AndroidSetup(unittest.TestCase):
    def test_pixel_profile_uses_most_recent_supported_device(self):
        profiles = 'id: 1 or "pixel_9_pro"\nid: 2 or "pixel_10_pro"'
        self.assertEqual(bootstrap.pixel_preset(profiles), 'pixel_10_pro')
        self.assertEqual(bootstrap.pixel_preset(profiles.splitlines()[0]), 'pixel_9_pro')
        with self.assertRaises(ValueError):
            bootstrap.pixel_preset('id: 1 or "pixel_9_pro_fold"')

    def test_captured_geometry_and_reuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            sdk = Path(tmp) / 'Android SDK'
            home = Path(tmp) / 'avd'
            jar = sdk / 'cmdline-tools/latest/lib/avdmanager-classpath.jar'
            jar.parent.mkdir(parents=True)
            jar.touch()
            tool = bootstrap.sdk_tool(sdk, 'avdmanager')
            self.assertIn(jar, tool)
            config = home / 'pixel-paywall.avd/config.ini'

            def invoke(command, **kwargs):
                if 'create' in command:
                    self.assertEqual(command[-1], 'pixel_9_pro')
                    config.parent.mkdir()
                    config.write_text('hw.lcd.width = 10\nimage.sysdir.1 = ' +
                                      bootstrap.IMAGE.replace(';', '/') + '/\n')

            with patch.dict('os.environ', ANDROID_AVD_HOME=str(home)), \
                 patch.object(bootstrap.subprocess, 'run', side_effect=invoke), \
                 patch.object(bootstrap.subprocess, 'check_output', return_value='"pixel_9_pro"') as listing:
                bootstrap.ensure_avd(sdk)
                data = config.read_text()
                for value in ('hw.lcd.width=1206', 'hw.lcd.height=2622',
                              'hw.lcd.density=480', 'hw.lcd.vsync=60'):
                    self.assertIn(value, data)
                bootstrap.ensure_avd(sdk)
                self.assertEqual(listing.call_count, 1)
                self.assertEqual(data, config.read_text())
                other = data.replace('width=1206', 'width=400')
                config.write_text(other)
                with self.assertRaises(ValueError):
                    bootstrap.ensure_avd(sdk)
                self.assertEqual(config.read_text(), other)
