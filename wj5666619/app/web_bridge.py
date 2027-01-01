"""Per-user Windows protocol, single-instance delivery and web import UI."""

import os
import tempfile
import uuid
from pathlib import Path
from PySide6.QtCore import QLockFile, QObject, QThread, Signal, QTimer, Qt
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QMessageBox, QProgressDialog, QApplication
from wj5666619.common.net import describe
from wj5666619.common.runtime import exe_path
from wj5666619.media.image.template import FREE, GUIDE, ART, FEATURE, load_bundle
from wj5666619.services.web_import import parse_link, download, unpack_workshop
from wj5666619.services.local_compress import is_transfer


def register():
    if not exe_path() or os.name != "nt":
        return
    import winreg

    with winreg.CreateKey(
        winreg.HKEY_CURRENT_USER, r"Software\Classes\wj5666619"
    ) as key:
        winreg.SetValueEx(key, "", 0, winreg.REG_SZ, "URL:wj5666619")
        winreg.SetValueEx(key, "URL Protocol", 0, winreg.REG_SZ, "")
        with winreg.CreateKey(key, r"shell\open\command") as cmd:
            winreg.SetValueEx(cmd, "", 0, winreg.REG_SZ, '"' + exe_path() + '" "%1"')


class ImportJob(QThread):
    progress = Signal(int, int)

    def __init__(self, link, folder):
        super().__init__()
        self.link = link
        self.base = Path(folder) / uuid.uuid4().hex
        self.error = None
        self.bundle = None
        self.workshop_files = None
        self.workshop_meta = None
        self.compress = None

    def run(self):
        try:
            if is_transfer(self.link):
                from wj5666619.services.local_compress import receive
                self.exchange = {}
                paths,mb = receive(self.link,self.base,self.isInterruptionRequested,self.progress.emit,self.exchange)
                if mb:
                    self.compress = paths,mb
                else:
                    self.bundle = load_bundle(paths[0])
                return
            url, kind = parse_link(self.link)
            self.path = download(
                url, kind, self.base, self.progress.emit, self.isInterruptionRequested
            )
            if kind == "wj5666619":
                self.bundle = load_bundle(self.path)
            elif kind in ("workshop", "guide", "art"):
                # 作品包校验 + 解包都放在后台线程，避免大 GIF 卡住界面。
                self.workshop_files, self.workshop_meta = unpack_workshop(
                    self.path, self.base
                )
            elif kind not in ("mp4", "webm", "gif"):
                from PIL import Image

                with Image.open(self.path) as image:
                    image.verify()
        except Exception as e:
            self.error = describe(e) or "导入失败"


class Bridge(QObject):
    def __init__(self, app):
        super().__init__(app)
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.UserAccessOption)
        self.server.setMaxPendingConnections(8)
        self.job = None
        self.pending = []
        self.win = None
        self.folder = None
        self.server.newConnection.connect(self.receive)
        app.aboutToQuit.connect(self.stop)

    def start(self, link):
        from wj5666619.common.edition import AUTHOR
        name = ("wj5666619-author-v20-" if AUTHOR else "wj5666619-v20-") + os.environ.get("USERNAME", "local")
        self.lock = QLockFile(os.path.join(tempfile.gettempdir(), "wj5666619-author-v20.lock" if AUTHOR else "wj5666619-v20.lock"))
        self.lock.setStaleLockTime(0)
        if self.lock.tryLock(0):
            if not self.server.listen(name):
                raise RuntimeError(self.server.errorString())
            self.folder = tempfile.TemporaryDirectory(
                prefix="wj5666619-", ignore_cleanup_errors=True
            )
            if link:
                self.pending.append(link)
            return True
        sock = QLocalSocket()
        sock.connectToServer(name)
        if not sock.waitForConnected(2500):
            raise RuntimeError(self.server.errorString())
        sock.write((link + "\n").encode())
        sock.flush()
        if sock.bytesToWrite():
            sock.waitForBytesWritten(2500)
        sock.disconnectFromServer()
        return False

    def receive(self):
        while self.server.hasPendingConnections():
            sock = self.server.nextPendingConnection()
            sock.setReadBufferSize(8192)

            def read(s=sock):
                if s.canReadLine():
                    self.pending.append(
                        bytes(s.readLine()).decode("utf8", "replace").strip()
                    )
                    s.disconnectFromServer()
                    self.process()

            sock.readyRead.connect(read)
            sock.disconnected.connect(sock.deleteLater)
            read()

    def process(self):
        w = self.win
        if not w or self.job or not self.pending:
            return
        if QApplication.activeModalWidget():
            QTimer.singleShot(500, self.process)
            return
        link = self.pending.pop(0)
        if w.isMinimized():
            w.showNormal()
        w.show()
        w.raise_()
        w.activateWindow()
        if not link:
            QTimer.singleShot(0, self.process)
            return
        compress = is_transfer(link)
        if compress and "mb=template" not in link:
            w.switch_mode(1)
        self.dialog = QProgressDialog("等待浏览器发送文件…" if compress else "正在连接…", "取消", 0, 0, w)
        self.dialog.setWindowTitle("SteamCanvas · 网页导入")
        self.dialog.setWindowModality(Qt.WindowModal)
        self.dialog.setAutoClose(False)
        self.dialog.setAutoReset(False)
        self.dialog.setMinimumDuration(0)
        self.job = ImportJob(link, self.folder.name)
        self.job.progress.connect(self.report)
        self.dialog.canceled.connect(self.job.requestInterruption)
        self.job.finished.connect(self.finish)
        self.dialog.show()
        self.job.start()

    def report(self, size, total):
        if self.dialog.wasCanceled():
            return
        self.dialog.setLabelText(f"正在接收 · {size/1048576:.2f} MB")
        if total:
            self.dialog.setMaximum(100)
            self.dialog.setValue(size * 100 // total)

    def finish(self):
        job = self.job
        w = self.win
        cancelled = self.dialog.wasCanceled() or job.isInterruptionRequested()
        self.dialog.hide()
        self.dialog.deleteLater()
        try:
            if cancelled:
                return
            if job.error:
                raise ValueError(job.error)
            if job.compress:
                paths,mb = job.compress
                w.switch_mode(1)
                w.load_gif_sources(paths,mb,job.exchange)
            elif job.bundle:
                d, assets = job.bundle
                kind = d.get("kind", FREE)
                if kind not in (GUIDE, ART, FEATURE):
                    raise ValueError(f"这是「{kind}」模板，该展柜模板创作暂未开放")
                w.open_studio()
                w.open_editor(kind)
                editor = w.editors[kind]
                if editor.job:
                    raise ValueError("正在导出模板，请完成后重试")
                if editor.confirm():
                    editor.reset(d, assets)
                    editor.set_use_mode(True)
            elif job.workshop_files:
                meta = job.workshop_meta or {}
                up = getattr(w, "upload_worker", None)
                if up is not None and up.isRunning():
                    raise ValueError("正在上传，请完成后重试")
                if meta.get("kind") == "guide":
                    added = w.apply_guide_import(job.workshop_files, meta)
                elif meta.get("kind") == "art":
                    added = w.apply_art_import(job.workshop_files, meta)
                else:
                    added = w.apply_workshop_import(job.workshop_files, meta)
                if not added:
                    raise ValueError("作品包内没有可上传的文件")
            else:
                if w.worker and w.worker.isRunning():
                    raise ValueError("正在导出，请完成后重试")
                if (
                    w.stickers
                    and QMessageBox.question(
                        w, "更换背景", "更换背景会清空当前贴图，继续吗？"
                    )
                    != QMessageBox.Yes
                ):
                    return
                w.switch_mode(0)
                w.load_image(str(job.path))
        except Exception as e:
            QMessageBox.warning(
                w, "网页导入失败", describe(e) + "\n请返回网页重试，或下载后手动导入。"
            )
        finally:
            self.job = None
            job.deleteLater()
            QTimer.singleShot(0, self.process)

    def stop(self):
        self.server.close()
        if self.job:
            self.job.requestInterruption()
            self.job.wait()
        if self.folder:
            self.folder.cleanup()
