import os
import sys
import unittest
from unittest.mock import patch

from wj5666619.app import main
from wj5666619.common import runtime
from wj5666619.updater.script import clean_launch_env


class LaunchEnvironment(unittest.TestCase):
    markers = {
        "_PYI_ARCHIVE_FILE": "SteamCanvas.exe",
        "_PYI_PARENT_PROCESS_LEVEL": "1",
        "_PYI_APPLICATION_HOME_DIR": "old-bundle",
        "_PYI_SPLASH_IPC": "0",
        "_MEIPASS": "old-bundle",
        "_MEIPASS2": "old-bundle",
    }

    def test_frozen_start_detaches_before_external_launch(self):
        with (patch.dict(os.environ, self.markers),
              patch.object(sys, "_MEIPASS", "current-bundle", create=True),
              patch.object(main, "_install_crash_handler", side_effect=SystemExit)):
            original = dict(os.environ)
            with self.assertRaises(SystemExit):
                main.main()
            self.assertEqual(runtime.bundle_dir(), "current-bundle")
            for key in self.markers:
                original.pop(key)
            self.assertEqual(dict(os.environ), original)

    def test_update_copy_does_not_mutate_parent(self):
        with patch.dict(os.environ, self.markers):
            env = clean_launch_env()
            for key, value in self.markers.items():
                self.assertNotIn(key, env)
                self.assertEqual(os.environ[key], value)
