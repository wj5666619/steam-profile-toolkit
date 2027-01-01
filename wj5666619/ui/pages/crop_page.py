"""wj5666619/ui/pages/crop_page.py"""

import os
import shutil
import zipfile

from PIL import Image
from PySide6.QtCore import QEvent
from PySide6.QtCore import QUrl
from PySide6.QtCore import Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QAbstractItemView
from PySide6.QtWidgets import QComboBox
from PySide6.QtWidgets import QFileDialog
from PySide6.QtWidgets import QGroupBox
from PySide6.QtWidgets import QHBoxLayout
from PySide6.QtWidgets import QLabel
from PySide6.QtWidgets import QLineEdit
from PySide6.QtWidgets import QListWidget
from PySide6.QtWidgets import QListWidgetItem
from PySide6.QtWidgets import QMenu
from PySide6.QtWidgets import QMessageBox
from PySide6.QtWidgets import QProgressBar
from PySide6.QtWidgets import QPushButton
from PySide6.QtWidgets import QSizePolicy
from PySide6.QtWidgets import QTextEdit
from PySide6.QtWidgets import QVBoxLayout
from PySide6.QtWidgets import QWidget

from wj5666619.common.net import describe
from wj5666619.common.paths import indexed_name
from wj5666619.common.paths import unique_batch
from wj5666619.common.paths import unique_path
from wj5666619.ui.widgets.checkbox import OutlinedCheckBox
from wj5666619.jobs.crop_job import CropWorker
from wj5666619.jobs.crop_job import slice_filename
from wj5666619.media.ffmpeg.probe import extract_frame
from wj5666619.media.ffmpeg.probe import probe_media
from wj5666619.media.geometry import calc_specs
from wj5666619.media.image.gif import is_dynamic_file
from wj5666619.media.image.sticker import make_sticker
from wj5666619.ui.paths import default_output_dir, saved_output_dir, remember_output_dir, resolve_output_dir
from wj5666619.ui.widgets.layer_delegate import LayerItemDelegate
from wj5666619.ui.widgets.mockup import ProfileMockupWidget
from wj5666619.ui.widgets.preview import PreviewWidget


class CropPageMixin:
    """背景切割页。

    不负责：sticker、时间轴以外的通用控件
    """

    def _build_crop_page(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 8, 0, 0)

        self.preview = PreviewWidget()
        self.fmt = QComboBox()
        self.fmt.addItems(["PNG", "JPG"])
        self.out_dir = QLineEdit()
        self.out_dir.setText(saved_output_dir())
        self.out_dir.setPlaceholderText("默认：桌面/艺术作品（留空也用它）")
        self.make_zip = OutlinedCheckBox("打包成 ZIP")
        self.make_zip.setChecked(True)
        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setStyleSheet(
            "QTextEdit { background:#0d1117; color:#c9d1d9; "
            "font-family:Consolas; font-size:9pt; }")

        main_row = QHBoxLayout()
        left_g = QGroupBox("切割预览")
        lv = QVBoxLayout(left_g)
        lv.setContentsMargins(6, 6, 6, 6)
        # 视图切换：默认铺满素材 / 完整遮罩（含超出背景的下沿）
        view_row = QHBoxLayout()
        view_row.addWidget(QLabel("预览视图"))
        self.btn_full_view = QPushButton("完整遮罩")
        self.btn_full_view.setCheckable(True)
        self.btn_full_view.setChecked(False)
        self.btn_full_view.setFixedWidth(100)
        self.btn_full_view.setStyleSheet(
            "QPushButton { padding:4px 0; color:#8fa8bf; border:1px solid #3d6c8c; border-radius:3px; }"
            "QPushButton:hover { background:#243549; }"
            "QPushButton:checked { background:#2a475e; color:#fff; border:1px solid #66a3d2; }")
        self.btn_full_view.clicked.connect(self._on_full_view_clicked)
        view_row.addWidget(self.btn_full_view)
        view_row.addStretch(1)
        lv.addLayout(view_row)
        lv.addStretch()
        lv.addWidget(self.preview)
        self.bg_mockup = ProfileMockupWidget("background")
        self.bg_mockup.setMinimumHeight(150)
        lv.addWidget(self.bg_mockup)
        lv.addStretch()
        main_row.addWidget(left_g, 1)

        right_g = QGroupBox("设置")
        right_g.setFixedWidth(300)
        rv = QVBoxLayout(right_g)

        self.btn_open = QPushButton("选择背景图 / 视频...")
        self.btn_open.clicked.connect(self.choose_file)
        rv.addWidget(self.btn_open)
        self.file_label = QLabel("未选择文件")
        self.file_label.setWordWrap(True)
        self.file_label.setStyleSheet("color:#666;")
        rv.addWidget(self.file_label)

        # ---- 自定义贴图图层（PS 式图层面板：拖动排序，最上面置顶）----
        sticker_g = QGroupBox("自定义贴图（拖动排序，最上面置顶）")
        sg = QVBoxLayout(sticker_g)
        sg.setContentsMargins(8, 8, 8, 8)
        sg.setSpacing(6)
        self.btn_add_sticker = QPushButton("上传贴图（可多选 GIF/图片）")
        self.btn_add_sticker.clicked.connect(self.choose_stickers)
        sg.addWidget(self.btn_add_sticker)

        # 图层框：内部拖动排序；最上面一行 = 置顶（z 序最高，遮住下面的）
        # 高度自适应：随图层数量增减，避免窗口模式下挤成一坨
        self.layer_list = QListWidget()
        self.layer_list.setDragDropMode(QAbstractItemView.InternalMove)
        self.layer_list.setDefaultDropAction(Qt.MoveAction)
        self.layer_list.setSelectionMode(QAbstractItemView.SingleSelection)
        self.layer_list.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.layer_list.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.layer_list.setStyleSheet(
            "QListWidget{font-size:9pt; border:1px solid #365264; border-radius:3px;}"
            "QListWidget::item{padding:3px 5px; border-bottom:1px solid #2a3f52;}"
            "QListWidget::item:selected{background:#2a475e; color:#fff;}"
        )
        self.layer_list.currentRowChanged.connect(self._on_sticker_row)
        self.layer_list.model().rowsMoved.connect(self._on_layer_rows_moved)
        # 行尾 ✕ 删除按钮（委托绘制，不影响拖动排序）
        self.layer_delegate = LayerItemDelegate(self.layer_list)
        self.layer_list.setItemDelegate(self.layer_delegate)
        # 关键：QListWidget 是滚动区域，鼠标事件实际投递给它的 viewport 子控件，
        # 而不是 QListWidget 本身。事件过滤器必须装在 viewport 上才收得到点击/悬停。
        self.layer_list.viewport().setMouseTracking(True)
        self.layer_list.viewport().installEventFilter(self)
        self.layer_list.installEventFilter(self)   # 键盘 Delete/Backspace 走这里
        self.layer_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.layer_list.customContextMenuRequested.connect(self._on_layer_context_menu)
        sg.addWidget(self.layer_list)
        rv.addWidget(sticker_g)

        # 预览说明已去掉；size_hint 仅作逻辑占位（load_image 里会 setText，不再显示）
        self.size_hint = QLabel("")
        self.size_hint.setVisible(False)
        self.info_g = QGroupBox("")
        self.info_g.setVisible(False)

        op_g = QGroupBox("导出选项")
        op = QVBoxLayout(op_g)
        op.addWidget(self.make_zip)
        self.fmt_label = QLabel("图片格式")
        op.addWidget(self.fmt_label)
        op.addWidget(self.fmt)
        op.addWidget(QLabel("输出目录"))
        od_row = QHBoxLayout()
        od_row.addWidget(self.out_dir)
        btn_od = QPushButton("...")
        btn_od.setMaximumWidth(32)
        btn_od.clicked.connect(self.choose_outdir)
        od_row.addWidget(btn_od)
        btn_open_od = QPushButton("打开")
        btn_open_od.setToolTip("在资源管理器中打开输出目录")
        btn_open_od.clicked.connect(self.open_outdir)
        od_row.addWidget(btn_open_od)
        op.addLayout(od_row)
        rv.addWidget(op_g)

        self.crop_progress = QProgressBar()
        self.crop_progress.setValue(0)
        rv.addWidget(self.crop_progress)
        self.progress_label = QLabel("")
        self.progress_label.setStyleSheet("color:#666; font-size:9pt;")
        rv.addWidget(self.progress_label)

        self.btn_crop = QPushButton("开始切图")
        self.btn_crop.setProperty("role", "primary")
        self.btn_crop.clicked.connect(self.do_crop)
        rv.addWidget(self.btn_crop)
        self.btn_cancel = QPushButton("取消")
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.clicked.connect(self.cancel_worker)
        rv.addWidget(self.btn_cancel)
        rv.addStretch()

        main_row.addWidget(right_g, 0)
        lay.addLayout(main_row, 1)

        log_g = QGroupBox("运行日志")
        log_l = QVBoxLayout(log_g)
        log_l.addWidget(self.log_box)
        lay.addWidget(log_g)
        return page

    def choose_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择 Steam 背景图 / 视频", "",
            "媒体文件 (*.png *.jpg *.jpeg *.webp *.bmp *.mp4 *.webm *.gif *.mkv *.mov);;"
            "所有文件 (*.*)")
        if path:
            self.load_image(path)

    # ------------------------------------------------------------ 切割页 ------
    def _on_full_view_clicked(self, checked):
        """切换完整遮罩视图：按钮按下=完整视图，弹起=默认铺满。"""
        self.preview.set_full_view(bool(checked))

    def load_image(self, path):
        # 换背景后旧贴图坐标失效，清空图层
        if self.stickers:
            self.stickers.clear()
            self.preview.selected = None
            self.preview.set_stickers([])
            self._refresh_sticker_list()
        video = is_dynamic_file(path)
        try:
            if video:
                w, h, duration = probe_media(path)
                self.duration = duration
                frame = extract_frame(path)
                self.src = frame
                self.log(f"检测到动态背景：{os.path.basename(path)}  {w}×{h}  {duration:.1f}s")
                self.log("可选输出格式：GIF / MP4 / WEBM（GIF 已启用调色板优化）")
            else:
                self.src = Image.open(path).convert("RGBA")
                w, h = self.src.size
                self.duration = 0
                self.log(f"检测到静态图片：{os.path.basename(path)}  {w}×{h}")
        except Exception as e:
            QMessageBox.critical(self, "打不开文件", describe(e))
            return

        self.is_video = video
        self.src_path = path
        self.file_label.setText(os.path.basename(path) + f"\n{w}×{h}  ·  {'动态' if video else '静态'}")

        old = self.fmt.currentText()
        self.fmt.clear()
        self.fmt.addItems(["GIF", "MP4", "WEBM"] if video else ["PNG", "JPG"])
        if old in ["GIF", "MP4", "WEBM"] and video:
            self.fmt.setCurrentText(old)
        elif old in ["PNG", "JPG"] and not video:
            self.fmt.setCurrentText(old)
        else:
            self.fmt.setCurrentText("MP4" if video else "PNG")
        self.fmt_label.setText("视频格式（4 段独立转码）" if video else "图片格式")
        self.btn_crop.setText("开始转码切割" if video else "开始切图")
        body_h = min(h - 256, 2000)
        self.size_hint.setText(
            f"{w}×{h} → 主图 506×{body_h} / 右条 100×{body_h} "
            f"/ 精选 630×{body_h} / 头像 164×164" if h > 256 else "图太低，切片可能为空")

        # 输出目录不再跟随素材所在目录，保持统一的「桌面/艺术作品」。
        self.crop_player.play(path, self.src, (w, h))
        self.bg_mockup.set_image(self.src)
        if w != 1920:
            self.log("提示：官方坐标按 1920 宽设计，非 1920 宽可能与主页对位不准。")

    def _on_preview_selected(self):
        """预览里点选了贴图 → 图层框同步高亮（双向选择反馈）。"""
        sel = self.preview.selected
        self.layer_list.blockSignals(True)
        row = (len(self.stickers) - 1 - self.stickers.index(sel)) if sel in self.stickers else -1
        self.layer_list.setCurrentRow(row)
        self.layer_list.blockSignals(False)

    def eventFilter(self, obj, event):
        """图层框：行尾 ✕ 点击删除；选中后按 Delete/Backspace 删除；悬停变手指光标。"""
        if obj is self.layer_list.viewport():
            if event.type() in (QEvent.MouseMove, QEvent.HoverMove):
                row = self._layer_row_at(event.position())
                hit = (row >= 0 and self.layer_delegate.close_hit(
                    event.position(), self.layer_list.visualRect(
                        self.layer_list.model().index(row))))
                self.layer_list.viewport().setCursor(
                    Qt.PointingHandCursor if hit else Qt.ArrowCursor)
                new_hover = row if hit else -1
                if new_hover != self.layer_delegate.hover_row:
                    self.layer_delegate.hover_row = new_hover
                    self.layer_list.viewport().update()   # 重画高亮
                return False    # 继续交给 list 处理普通悬停/选中
            elif event.type() == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
                row = self._layer_row_at(event.position())
                if row >= 0 and self.layer_delegate.close_hit(
                        event.position(), self.layer_list.visualRect(
                            self.layer_list.model().index(row))):
                    st = self.layer_list.item(row).data(Qt.UserRole)
                    if st is not None:
                        self._delete_sticker_by_layer(st)
                    return True     # 吃掉点击，避免同时触发拖动/选中
        elif obj is self.layer_list and event.type() == QEvent.KeyPress \
                and event.key() in (Qt.Key_Delete, Qt.Key_Backspace):
            self._delete_sticker()
            return True
        return super().eventFilter(obj, event)

    def choose_outdir(self):
        d = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if d:
            self.out_dir.setText(d)
            remember_output_dir(d)

    def open_outdir(self):
        d = resolve_output_dir(self.out_dir.text())
        if not d:
            QMessageBox.warning(self, "打开目录", "输出目录不存在或已失效，请重新选择。")
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(d))

    def _on_out_changed(self, val):
        self._update_seg_label()

    # -------------------------------------------------------- 贴图图层管理 ----
    def choose_stickers(self):
        if self.src is None or self.src.width <= 0:
            QMessageBox.warning(self, "先选背景", "请先选择背景图 / 视频，再上传贴图。")
            return
        paths, _ = QFileDialog.getOpenFileNames(
            self, "选择贴图（可多选）", "",
            "贴图 (*.gif *.png *.jpg *.jpeg *.webp *.bmp);;所有文件 (*.*)")
        if not paths:
            return
        ok = []
        for p in paths:
            try:
                layer = make_sticker(p, self.src.width, self.src.height)
                ok.append(layer)
            except Exception as e:
                self.log(f"贴图打开失败：{os.path.basename(p)} - {e}")
        if ok:
            self.stickers.extend(ok)
            self.preview.set_stickers(self.stickers)
            self._refresh_sticker_list()
            self.log(f"已添加 {len(ok)} 个贴图。图层框拖动排序（最上面置顶）；拖顶部圆点旋转，Shift 吸附 15°；点行尾 ✕ 或按 Delete 删除该层。")

    def _on_stickers_changed(self):
        self._refresh_sticker_list()

    def _refresh_sticker_list(self):
        """重建图层框：第一行 = 置顶 = stickers 末尾；高度随图层数自适应。"""
        self.layer_list.blockSignals(True)
        self.layer_list.clear()
        # 框里从上到下显示：置顶 → 最底，正好是 stickers 的反向
        for st in reversed(self.stickers):
            tag = "动" if st.is_animated else "图"
            rot = getattr(st, "rot", 0.0)
            ang = f" {int(round(rot))}°" if abs(rot) >= 0.5 else ""
            item = QListWidgetItem(f"{tag}·{st.name} {int(st.w)}×{int(st.h)}{ang}")
            item.setData(Qt.UserRole, st)   # 存图层对象引用，拖动后据此重建顺序
            self.layer_list.addItem(item)
        self.layer_list.blockSignals(False)
        # 自适应高度：每条约 24px，最多显示 6 行（再多出滚动条），窗口模式下不挤
        n = len(self.stickers)
        visible_n = min(n, 6)
        self.layer_list.setFixedHeight(8 + visible_n * 24 if n else 0)
        self.layer_list.setVerticalScrollBarPolicy(
            Qt.ScrollBarAsNeeded if n > 6 else Qt.ScrollBarAlwaysOff)
        self.layer_list.setVisible(n > 0)
        # 同步预览选中项
        sel = self.preview.selected
        if sel in self.stickers:
            self.layer_list.setCurrentRow(len(self.stickers) - 1 - self.stickers.index(sel))

    def _on_sticker_row(self, row):
        """框里第 row 行 → stickers 索引（反向）；选中后预览出现虚线框可拖动。"""
        idx = len(self.stickers) - 1 - row
        if 0 <= idx < len(self.stickers):
            self.preview.selected = self.stickers[idx]
            self.preview.update()

    def _on_layer_rows_moved(self, *args):
        """PS 式拖动排序：框里从上到下 = 置顶 → 最底，反向写回 stickers。"""
        if len(self.stickers) < 2:
            return
        new_order = []
        for row in range(self.layer_list.count() - 1, -1, -1):
            st = self.layer_list.item(row).data(Qt.UserRole)
            if st is not None:
                new_order.append(st)
        if len(new_order) != len(self.stickers):
            return
        self.stickers = new_order
        self.preview.set_stickers(self.stickers)
        cur = self.layer_list.currentItem()
        if cur is not None:
            self.preview.selected = cur.data(Qt.UserRole)
            self.preview.update()
        self.log(f"图层顺序已调整（最上面置顶）：{' > '.join(s.name for s in reversed(self.stickers))}")

    def _layer_row_at(self, pos):
        """QListWidget 在此 PySide6 版本无 rowAt，用 itemAt+row 替代。"""
        it = self.layer_list.itemAt(int(round(pos.x())), int(round(pos.y())))
        return self.layer_list.row(it) if it is not None else -1

    def _delete_sticker_by_layer(self, st):
        """按图层对象删除（✕ 按钮用，不依赖当前选中行）。"""
        if st not in self.stickers:
            return
        self.stickers.remove(st)
        if self.preview.selected is st:
            self.preview.selected = None
        self.preview.set_stickers(self.stickers)
        self._refresh_sticker_list()
        self.log(f"已删除贴图：{st.name}")

    def _on_layer_context_menu(self, pos):
        """右键菜单：删除选中图层 / 清空全部。"""
        row = self._layer_row_at(pos)
        if row < 0:
            return
        self.layer_list.setCurrentRow(row)
        menu = QMenu(self)
        act_reset = menu.addAction("重置旋转（回到 0°）")
        act_del = menu.addAction("删除这个贴图")
        act_clear = menu.addAction("清空所有贴图")
        act = menu.exec(self.layer_list.mapToGlobal(pos))
        if act == act_reset:
            st = self.layer_list.item(row).data(Qt.UserRole)
            if st is not None:
                st.rot = 0.0
                self.preview.selected = st
                self.preview.update()
                self._refresh_sticker_list()
        elif act == act_del:
            st = self.layer_list.item(row).data(Qt.UserRole)
            if st is not None:
                self._delete_sticker_by_layer(st)
        elif act == act_clear:
            self._clear_stickers()

    def _delete_sticker(self):
        """删除当前选中行（Delete 键调用）。"""
        row = self.layer_list.currentRow()
        if row < 0:
            return
        st = self.layer_list.item(row).data(Qt.UserRole)
        if st is not None:
            self._delete_sticker_by_layer(st)

    def _clear_stickers(self):
        if not self.stickers:
            return
        self.stickers.clear()
        self.preview.selected = None
        self.preview.set_stickers(self.stickers)
        self._refresh_sticker_list()

    def do_crop(self):
        if self.src is None:
            QMessageBox.warning(self, "还没选文件", "请先拖入或选择背景图 / 视频。")
            return
        if self.worker is not None and self.worker.isRunning():
            QMessageBox.warning(self, "正在处理", "上一批还没完成，请稍候。")
            return

        outdir = self.out_dir.text().strip() or default_output_dir()
        self.out_dir.setText(outdir)
        os.makedirs(outdir, exist_ok=True)
        specs = calc_specs(self.src.width, self.src.height)

        self.log("=" * 58)
        self.log(f"中线 n = {self.src.width // 2}，开始{'转码' if self.is_video else '切图'}"
                 f"（固定 4 种切片，格式 {self.fmt.currentText()}）...")
        self.crop_progress.setValue(0)
        self.progress_label.setText("准备中...")

        self.btn_crop.setEnabled(False)
        self.btn_cancel.setEnabled(True)
        # 勾选状态在切图开始时锁定：切图过程中用户再动复选框不影响本次结果
        zip_enabled = self.make_zip.isChecked()
        fmt = self.fmt.currentText()
        # 不覆盖旧导出：ZIP 模式下切片只进临时目录，ZIP 内部保持官方原名；
        # 非 ZIP 模式整套切片共用同一个序号后缀，避免覆盖上一次的切片。
        if zip_enabled:
            self._crop_zip_path = unique_path(
                os.path.join(outdir, "steam_slices.zip"))
            slice_suffix = ""
        else:
            self._crop_zip_path = ""
            idx, _ = unique_batch(lambda i: [
                os.path.join(outdir, slice_filename(
                    name, fmt, "" if i == 0 else f"_{i}"))
                for _, name, *_ in specs
            ])
            slice_suffix = "" if idx == 0 else f"_{idx}"
        self.log(f"ZIP 打包：{'开启' if zip_enabled else '关闭'}")
        self.worker = CropWorker(self.src_path, self.is_video,
                                 fmt, outdir, specs, self.duration,
                                 stickers=self.stickers, base_w=self.src.width,
                                 zip_only=zip_enabled, name_suffix=slice_suffix)
        self.worker.log_sig.connect(self.log)
        self.worker.progress_sig.connect(self.on_crop_progress)
        self.worker.done_sig.connect(
            lambda r, e: self.on_crop_done(r, e, outdir, zip_enabled))
        self.worker.start()

    def on_crop_progress(self, pct, text):
        self.crop_progress.setValue(pct)
        self.progress_label.setText(text)

    def on_crop_done(self, results, err, outdir, zip_enabled=True):
        self.btn_crop.setEnabled(True)
        self.btn_cancel.setEnabled(False)

        # ZIP 打包放在 err 判断之前：即使中途失败/取消，只要已经切出几块，
        # 也把已有结果打包，避免「勾了打包却找不到 ZIP」。
        zip_msg = "未勾选打包"
        zip_ok = False
        if zip_enabled:
            if results:
                zpath = self._crop_zip_path or unique_path(
                    os.path.join(outdir, "steam_slices.zip"))
                try:
                    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
                        for p in results:
                            if os.path.exists(p):
                                z.write(p, arcname=os.path.basename(p))
                    zip_ok = True
                    zip_msg = f"ZIP 已生成：{zpath}（{len(results)} 个文件）"
                    self.log("  " + zip_msg)
                except Exception as e:
                    zip_msg = f"ZIP 打包失败：{type(e).__name__}: {e}"
                    self.log("  " + zip_msg)
                    QMessageBox.warning(self, "ZIP 打包失败", zip_msg)
            else:
                zip_msg = "没有可打包的切片"
                self.log("  " + zip_msg)

        # 勾选 ZIP 时切片写在临时目录里：打包成功就清掉，输出目录只留 ZIP。
        # 若打包失败，把切片挪回输出目录，避免用户什么都没拿到。
        stage_dir = getattr(self.worker, "stage_dir", None)
        if stage_dir:
            try:
                if not zip_ok:
                    moved = [p for p in results if os.path.exists(p)]
                    names = [os.path.basename(p) for p in moved]
                    _, dests = unique_batch(lambda i: [
                        os.path.join(outdir, indexed_name(n, i)) for n in names])
                    for src_path, dst_path in zip(moved, dests):
                        os.replace(src_path, dst_path)
                    self.log("  ZIP 未成功，切片已放回输出目录："
                             + "、".join(os.path.basename(p) for p in dests))
                shutil.rmtree(stage_dir, ignore_errors=True)
            except Exception as e:
                self.log(f"  临时切片清理失败：{e}")
            self.worker.stage_dir = None

        if err:
            self.log("处理失败：" + err)
            QMessageBox.critical(self, "处理失败", err + "\n\n" + zip_msg)
            return

        self.crop_progress.setValue(100)
        self.progress_label.setText("完成")
        if not (zip_enabled and zip_ok):
            self.log("输出文件：" + "、".join(os.path.basename(p) for p in results))
        self.log("上传艺术作品时，在上传页控制台执行：")
        self.log("  $J('#image_width').val('1000');$J('#image_height').val('1');")
        self.log("完成！输出目录：" + outdir)
        done_msg = (f"已把 {len(results)} 个切片打包进 ZIP。"
                    if zip_enabled and zip_ok else f"已导出 {len(results)} 个文件。")
        if QMessageBox.question(
                self, "处理完成",
                f"{done_msg}\n\n{zip_msg}\n\n输出目录：{outdir}\n\n打开输出目录？"
        ) == QMessageBox.Yes:
            QDesktopServices.openUrl(QUrl.fromLocalFile(outdir))
