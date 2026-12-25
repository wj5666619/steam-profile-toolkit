import hashlib
import io
import ssl
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from wj5666619.jobs.fetch_job import FetchWorker
from wj5666619.services.web_import import NoRedirect, download, open_background


class BackgroundDownloadTests(unittest.TestCase):
    content = b"test image"
    path = "/community_assets/images/items/323490/" + hashlib.sha1(content).hexdigest() + ".jpg"
    url = "https://shared.akamai.steamstatic.com" + path
    alternate = "https://shared.st.dl.eccdnx.com" + path

    def response(self, data):
        stream = io.BytesIO(data)
        stream.headers = {"Content-Length": str(len(data))}
        return stream

    @patch("wj5666619.services.web_import.build_opener")
    def test_both_entries_retry_with_same_path(self, build):
        failed = URLError(ssl.SSLCertVerificationError("Missing Authority Key Identifier"))
        client = build.return_value
        client.open.side_effect = [failed, self.response(self.content),
                                   failed, self.response(self.content)]
        with tempfile.TemporaryDirectory() as directory:
            FetchWorker([self.url], directory).run()
            saved = Path(directory) / "323490.jpg"
            crop = download(self.url, "jpg", Path(directory) / "crop",
                            lambda *_: None, lambda: False)
            self.assertEqual(saved.read_bytes(), self.content)
            self.assertEqual(crop.read_bytes(), self.content)
        self.assertEqual([c.args[0].full_url for c in client.open.call_args_list],
                         [self.url, self.alternate] * 2)
        for call in build.call_args_list:
            self.assertEqual(len(call.args), 1)
            self.assertIsInstance(call.args[0], NoRedirect)

    @patch("wj5666619.services.web_import.build_opener")
    def test_redirect_is_not_followed_and_bad_file_is_not_saved(self, build):
        client = build.return_value
        client.open.side_effect = [
            HTTPError(self.url, 301, "redirect", {"Location": "http://example.org/"}, None),
            self.response(b"wrong content"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            FetchWorker([self.url], directory).run()
            self.assertEqual(list(Path(directory).iterdir()), [])
        self.assertEqual(client.open.call_args.args[0].full_url, self.alternate)

    @patch("wj5666619.services.web_import.build_opener")
    def test_reject_unknown_host_and_stop_on_second_failure(self, build):
        with self.assertRaises(ValueError), open_background("https://example.org"+self.path, "test", 5):
            pass
        build.assert_not_called()
        client = build.return_value
        client.open.side_effect = URLError(ssl.SSLCertVerificationError())
        with self.assertRaises(URLError), open_background(self.url, "test", 5):
            pass
        self.assertEqual(client.open.call_count, 2)
