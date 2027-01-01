import os
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from wj5666619.jobs.gif_job import BatchGifWorker
from wj5666619.services.local_compress import receive


class BatchCompression(unittest.TestCase):
    def test_browser_template_transfer(self):
        import json
        import secrets
        import socket
        import time
        from contextlib import closing
        from http.client import HTTPConnection
        from urllib.parse import urlencode
        from wj5666619.app.web_bridge import ImportJob
        from wj5666619.services.local_compress import is_transfer

        self.assertFalse(is_transfer("wj5666619://compress/files?mb=template"))
        data = (Path(__file__).resolve().parents[1] / "data/template/Neko_tpl/唱片旋转.neko").read_bytes()
        manifest = json.dumps([["template.neko", len(data)]]).encode()
        body = len(manifest).to_bytes(4, "big") + manifest + data
        origin = "https://github.com"
        for slash in ("", "/"):
            with self.subTest(slash=slash), tempfile.TemporaryDirectory() as folder:
                with socket.socket() as sock:
                    for _ in range(30):
                        port = 49000 + secrets.randbelow(15000)
                        try:
                            sock.bind(("127.0.0.1", port))
                            break
                        except OSError:
                            continue
                    else:
                        self.fail("no free transfer port")
                key = secrets.token_hex(32)
                query = urlencode(dict(key=key, port=port, mb="template", origin=origin))
                job = ImportJob("wj5666619://compress" + slash + "?" + query, folder)
                job.start()
                try:
                    for _ in range(50):
                        with closing(HTTPConnection("127.0.0.1", port, timeout=2)) as conn:
                            try:
                                conn.request("GET", "/ready", headers={"Origin":origin})
                            except ConnectionRefusedError:
                                if job.isFinished():
                                    self.fail(job.error)
                                time.sleep(.02)
                                continue
                            self.assertEqual(conn.getresponse().read(), key[:32].encode())
                            break
                    with closing(HTTPConnection("127.0.0.1", port, timeout=3)) as conn:
                        conn.request("POST", "/receive/"+key[32:], body, {"Origin":origin})
                        self.assertEqual(conn.getresponse().status, 200)
                    self.assertTrue(job.wait(5000))
                    self.assertIsNone(job.error)
                    self.assertIsNotNone(job.bundle)
                    self.assertIsNone(job.compress)
                finally:
                    job.requestInterruption()
                    job.wait()

    def test_web_queue_restores_manual_selection(self):
        from unittest.mock import patch
        from PySide6.QtWidgets import QApplication, QFileDialog
        from wj5666619.app.shell import MainWindow
        app = QApplication.instance() or QApplication([])
        win = MainWindow()
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder)/"web.png"
            Image.new("RGB",(32,32),"green").save(src)
            manual = [str(Path(folder)/"manual.gif")]
            win.load_gif_sources(manual)
            win.gif_out.setText(str(src.parent/"missing"))
            budget = win.gif_budget.currentIndex()
            self.assertEqual(win.colors_spin.minimum(), 3)
            cancelled = {}
            with patch.object(QFileDialog, "getExistingDirectory", return_value=""):
                win.load_gif_sources([str(src)],5,cancelled)
            self.assertEqual(cancelled["results"],[("",b"")])
            self.assertEqual(win.gif_paths,manual)
            exchange = {}
            with patch.object(QFileDialog, "getExistingDirectory", return_value=folder):
                win.load_gif_sources([str(src)],5,exchange)
            self.assertTrue(win.worker.wait(10000))
            app.processEvents()
            self.assertEqual(win.worker.limit, 5*1024**2)
            self.assertTrue(exchange["results"][0][1])
            self.assertEqual(win.gif_paths,manual)
            self.assertEqual(win.gif_budget.currentIndex(),budget)
            self.assertFalse(win.gif_busy)
        win.deleteLater()

    def test_queue(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            paths = []
            for i in range(2):
                src = base/str(i)/"sample.png"
                src.parent.mkdir()
                Image.new("RGBA",(200,121),"orange").save(src)
                paths.append(str(src))
            before = Path(paths[0]).read_bytes()
            broken = base/"bad.gif"
            broken.write_bytes(b"broken")
            paths.insert(1,str(broken))
            job = BatchGifWorker(paths,folder,24,128,False,5)
            results = []
            job.summary.connect(lambda *args:results.append(args))
            job.run()
            self.assertEqual(results,[(2,0,False)])
            for name in ("sample_compressed.png","sample_compressed_1.png"):
                with Image.open(base/name) as im:
                    self.assertEqual(im.size,(200,121))
            self.assertEqual(before,Path(paths[0]).read_bytes())
            job.cancel()
            job.run()
            self.assertEqual(results[-1],(0,0,True))
            self.assertEqual(len(list(base.glob("*.png"))),2)

    def test_guide_gif(self):
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder)/"art.gif"
            ims = [Image.new("RGB",(150,90),c) for c in ("blue","red","green")]
            ims[0].save(src,save_all=True,append_images=ims[1:],duration=[40,60,120],loop=0)
            src.write_bytes(src.read_bytes()[:-1]+b"!")
            job = BatchGifWorker([str(src)],folder,24,128,False,2)
            job.run()
            with Image.open(src.with_name("art_compressed.gif")) as im:
                self.assertEqual(im.n_frames,3)
                for i,d in enumerate((40,60,120)):
                    im.seek(i)
                    self.assertEqual(im.info["duration"],d)

    def test_optimize_animation_without_gifsicle_falls_back(self):
        from unittest.mock import patch
        from wj5666619.media.image.batch_image import optimize_animation
        with tempfile.TemporaryDirectory() as folder:
            src = Path(folder)/"in.gif"
            ims = [Image.new("RGB",(80,80),c) for c in ("blue","red","green")]
            ims[0].save(src,save_all=True,append_images=ims[1:],
                        duration=[40,60,120],loop=0)
            dest = Path(folder)/"out.gif"
            with patch("wj5666619.media.image.smart_gif.gifsicle_path",
                       return_value=os.path.join(folder,"no.exe")):
                optimize_animation(src,dest,0,lambda:False,lambda *a:None)
            self.assertTrue(dest.is_file())
            with Image.open(dest) as im:
                self.assertEqual(im.n_frames,3)
                durations = []
                for i in range(3):
                    im.seek(i)
                    durations.append(im.info["duration"])
                self.assertEqual(durations,[40,60,120])

    def test_invalid_local_link(self):
        for origin in ("http://example.org","http://localhost:4000"):
            with self.assertRaises(ValueError):
                receive("wj5666619://compress?origin="+origin+"&key="+"1"*64+"&port=56000&mb=5",
                        None,lambda:True,None)
