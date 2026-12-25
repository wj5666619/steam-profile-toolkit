import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from wj5666619.jobs.fetch_job import FetchWorker


class MarketFetchTests(unittest.TestCase):
    url = "https://community.akamai.steamstatic.com/economy/image/" + "A_" * 150

    def test_retry_and_duplicates(self):
        def receive(url, kind, path, report, cancelled):
            if "akamai" in url:
                raise OSError("offline")
            target = path.with_suffix(".jpg")
            Image.new("RGB", (32, 16)).save(target, format="PNG")
            return target

        with tempfile.TemporaryDirectory() as folder, patch(
            "wj5666619.jobs.fetch_job.download", side_effect=receive
        ) as download:
            worker = FetchWorker([self.url, self.url + "?x=1"], folder)
            worker.run()
            self.assertEqual(download.call_count, 4)
            self.assertIn("community.fastly.", download.call_args.args[0])
            files = sorted(Path(folder).iterdir())
            self.assertEqual(len(files), 2)
            self.assertEqual(files[0].suffix, ".png")
            self.assertEqual(files[1].stem, files[0].stem + "_1")

    def test_invalid_image_and_unrelated_urls(self):
        def receive(url, kind, path, report, cancelled):
            path.write_bytes(b"not an image")
            return path

        with tempfile.TemporaryDirectory() as folder, patch(
            "wj5666619.jobs.fetch_job.download", side_effect=receive
        ) as download:
            worker = FetchWorker([self.url, "https://example.org/background"], folder)
            worker.run()
            self.assertEqual(download.call_count, 2)
            self.assertEqual(list(Path(folder).iterdir()), [])
