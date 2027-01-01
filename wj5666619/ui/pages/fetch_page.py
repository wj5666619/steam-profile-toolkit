"""wj5666619/ui/pages/fetch_page.py"""

import os

from PySide6.QtCore import QUrl
from PySide6.QtCore import Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QFileDialog
from PySide6.QtWidgets import QGroupBox
from PySide6.QtWidgets import QHBoxLayout
from PySide6.QtWidgets import QLabel
from PySide6.QtWidgets import QLineEdit
from PySide6.QtWidgets import QMessageBox
from PySide6.QtWidgets import QPlainTextEdit
from PySide6.QtWidgets import QProgressBar
from PySide6.QtWidgets import QPushButton
from PySide6.QtWidgets import QTextEdit
from PySide6.QtWidgets import QVBoxLayout
from PySide6.QtWidgets import QWidget

from wj5666619.common.net import describe
from wj5666619.common import i18n
from wj5666619.jobs.fetch_job import FetchWorker
from wj5666619.ui.paths import default_output_dir, saved_output_dir, remember_output_dir, resolve_output_dir
from wj5666619.ui.widgets.page_header import make_page_header


class FetchPageMixin:
    """获取背景页。

    不负责：不解析链接，解析在 services.fetch
    """

    def _build_fetch_page(self):
        """模块四：获取 Steam 背景页 —— 粘贴 CDN 链接，下载到指定输出目录。"""
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.addWidget(make_page_header(
            i18n.t("tab.fetch"), "粘贴 CDN / 音乐链接，一键下载到指定输出目录。"))

        # 整块链接输入 + 输出目录 + 按钮收进一张卡片里：
        # 其它页都是「卡片切分」，这一页原来控件直接摊在窗口上，视觉上不统一。
        card = QGroupBox("链接")
        cl = QVBoxLayout(card)

        tip = QLabel(
            "把链接粘到下面，一行一个，点【获取】自动下载：\n"
            "  · Steam 点数背景或市场背景直链（支持网站「复制资源链接」）；\n"
            "  · steam.design 预览链接 \n"
            "  · 网易云歌曲链接 \n"
            "  · QQ 音乐歌曲链接 \n")
        tip.setStyleSheet("color:#666; font-size:10pt;")
        cl.addWidget(tip)

        # 第三方背景聚合站：应用内不内嵌网页（避免引入 WebEngine 增大体积），
        # 点按钮用系统浏览器打开，挑好后回到本页粘贴资源链接下载。
        online_libs = [
            ("Backgrounds.Gallery", "https://backgrounds.gallery/zh-cn"),
            ("Steam Design Tools", "https://steamdesigntools.com/zh-CN/backgrounds"),
            ("Showcase Maker", "https://showcasemaker.com/en/backgrounds"),
        ]
        lib_row = QHBoxLayout()
        lib_row.addWidget(QLabel("在线背景库："))
        for name, url in online_libs:
            b = QPushButton(name)
            b.setCursor(Qt.PointingHandCursor)
            b.setToolTip("在浏览器中打开第三方背景库")
            b.clicked.connect(lambda _=False, u=url: QDesktopServices.openUrl(QUrl(u)))
            lib_row.addWidget(b)
        lib_row.addStretch(1)
        cl.addLayout(lib_row)

        self.fetch_urls = QPlainTextEdit()
        self.fetch_urls.setPlaceholderText(
            "例如：\n"
            "https://steam.design/#https://steamcdn-a.akamaihd.net/steamcommunity/\n"
            "public/images/items/246760/73ad02cfe1d3cf0b0f0688e878f072a5586cca3f.jpg\n"
            "https://music.163.com/song?id=2094856064\n"
            "https://c6.y.qq.com/base/fcgi-bin/u?__=lwPm4q")
        self.fetch_urls.setMinimumHeight(110)
        cl.addWidget(self.fetch_urls, 1)

        # 输出目录
        od_row = QHBoxLayout()
        od_row.addWidget(QLabel("输出目录"))
        self.fetch_out = QLineEdit()
        self.fetch_out.setText(saved_output_dir())
        self.fetch_out.setPlaceholderText("默认：桌面/艺术作品（留空也用它）")
        od_row.addWidget(self.fetch_out, 1)
        btn_od = QPushButton("选择...")
        btn_od.clicked.connect(self.choose_fetch_outdir)
        od_row.addWidget(btn_od)
        btn_open_od = QPushButton("打开")
        btn_open_od.setToolTip("在资源管理器中打开输出目录")
        btn_open_od.clicked.connect(self.open_fetch_outdir)
        od_row.addWidget(btn_open_od)
        cl.addLayout(od_row)

        # 获取 / 取消
        btn_row = QHBoxLayout()
        self.btn_fetch_start = QPushButton("获取")
        self.btn_fetch_start.setProperty("role", "primary")
        self.btn_fetch_start.clicked.connect(self.do_fetch)
        btn_row.addWidget(self.btn_fetch_start)
        self.btn_fetch_cancel = QPushButton("取消")
        self.btn_fetch_cancel.setEnabled(False)
        self.btn_fetch_cancel.clicked.connect(self.cancel_fetch)
        btn_row.addWidget(self.btn_fetch_cancel)
        btn_row.addStretch(1)
        cl.addLayout(btn_row)

        self.fetch_progress = QProgressBar()
        self.fetch_progress.setValue(0)
        cl.addWidget(self.fetch_progress)
        self.fetch_progress_label = QLabel("")
        cl.addWidget(self.fetch_progress_label)
        lay.addWidget(card, 3)

        log_g = QGroupBox("下载日志")
        log_l = QVBoxLayout(log_g)
        self.fetch_log = QTextEdit()
        self.fetch_log.setReadOnly(True)
        log_l.addWidget(self.fetch_log)
        lay.addWidget(log_g, 2)
        return page

    def _sync_bg_color_button(self):
        """把当前背景色刷到按钮色块上。"""
        if not hasattr(self, "btn_guide_bg_color"):
            return
        r, g, b = self.guide_bg_rgb
        self.btn_guide_bg_color.setStyleSheet(
            f"QPushButton {{ background:rgb({r},{g},{b}); border:1px solid #6b8299; }}")

    # ------------------------------------------------------------ 获取背景 ----
    def fetch_log_append(self, msg):
        self.fetch_log.append(str(msg))

    def choose_fetch_outdir(self):
        d = QFileDialog.getExistingDirectory(self, "选择背景保存目录")
        if d:
            self.fetch_out.setText(d)
            remember_output_dir(d)

    def open_fetch_outdir(self):
        d = resolve_output_dir(self.fetch_out.text())
        if not d:
            QMessageBox.warning(self, "打开目录", "输出目录不存在或已失效，请重新选择。")
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(d))

    def do_fetch(self):
        """校验链接和目录后启动 FetchWorker 后台下载。"""
        raw = self.fetch_urls.toPlainText()
        urls = [ln.strip() for ln in raw.splitlines() if ln.strip()]
        if not urls:
            QMessageBox.warning(self, "提示", "请先粘贴 Steam 背景链接（一行一个）。")
            return
        out_dir = self.fetch_out.text().strip() or default_output_dir()
        self.fetch_out.setText(out_dir)
        if not os.path.isdir(out_dir):
            try:
                os.makedirs(out_dir, exist_ok=True)
            except Exception as e:
                QMessageBox.critical(self, "无法创建目录", describe(e))
                return
        old = getattr(self, "fetch_worker", None)
        if old is not None and old.isRunning():
            return
        self.fetch_log.clear()
        self.fetch_progress.setValue(0)
        self.fetch_progress_label.setText("")
        self.fetch_worker = FetchWorker(urls, out_dir)
        self.fetch_worker.log_sig.connect(self.fetch_log_append)
        self.fetch_worker.progress_sig.connect(self._on_fetch_progress)
        self.fetch_worker.done_sig.connect(self._on_fetch_done)
        self.btn_fetch_start.setEnabled(False)
        self.btn_fetch_cancel.setEnabled(True)
        self.fetch_worker.start()

    def _on_fetch_progress(self, pct, text):
        self.fetch_progress.setValue(pct)
        self.fetch_progress_label.setText(text)

    def _on_fetch_done(self, ok, fail):
        self.fetch_worker = None
        self.btn_fetch_start.setEnabled(True)
        self.btn_fetch_cancel.setEnabled(False)
        self.fetch_log_append(f"下载结束：成功 {ok} 个，失败 {fail} 个。")
        QMessageBox.information(
            self, "获取完成",
            f"成功 {ok} 个，失败 {fail} 个。\n保存在：{self.fetch_out.text().strip()}")

    def cancel_fetch(self):
        w = getattr(self, "fetch_worker", None)
        if w is not None and w.isRunning():
            w.cancel()
            self.fetch_log_append("正在取消，已下载完成的分子文件会保留...")
        self.btn_fetch_cancel.setEnabled(False)
