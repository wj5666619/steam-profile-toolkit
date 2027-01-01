"""wj5666619/ui/pages/guide_page.py"""

import os
import re
from uuid import uuid4

from PIL import Image
from PySide6.QtCore import Qt, QTimer, Slot, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QButtonGroup
from PySide6.QtWidgets import QComboBox
from PySide6.QtWidgets import QGroupBox
from PySide6.QtWidgets import QHBoxLayout
from PySide6.QtWidgets import QLabel
from PySide6.QtWidgets import QLineEdit
from PySide6.QtWidgets import QPushButton
from PySide6.QtWidgets import QRadioButton
from PySide6.QtWidgets import QScrollArea
from PySide6.QtWidgets import QSlider
from PySide6.QtWidgets import QStackedWidget
from PySide6.QtWidgets import QTabBar
from PySide6.QtWidgets import QVBoxLayout
from PySide6.QtWidgets import QWidget
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QColorDialog
from PySide6.QtWidgets import QFileDialog
from PySide6.QtWidgets import QMessageBox

from wj5666619.common.net import describe
from wj5666619.common.paths import unique_path
from wj5666619.ui.widgets.template_editor import TemplateEditor
from wj5666619.media.image.template import GUIDE, KINDS, load_bundle
from wj5666619.ui.widgets.choice_menu import ChoiceMenu
from wj5666619.ui.widgets.checkbox import OutlinedCheckBox
from wj5666619.ui.widgets.text_tools import FontsToolWidget, ShowcaseToolWidget
from wj5666619.ui.widgets.dotart_tool import DotArtToolWidget
from wj5666619.ui.widgets.avatar_tool import AvatarToolWidget
from wj5666619.ui.widgets.frame_tool import FrameToolWidget
from wj5666619.ui.widgets.divider_tool import DividerToolWidget
from wj5666619.ui.widgets.watermark_tool import WatermarkToolWidget
from wj5666619.ui.widgets.batch_convert_tool import BatchConvertToolWidget
from wj5666619.ui.widgets.transform_tool import TransformToolWidget
from wj5666619.ui.widgets.palette_tool import PaletteToolWidget
from wj5666619.ui.widgets.round_tool import RoundToolWidget
from wj5666619.ui.widgets.blend_tool import BlendToolWidget
from wj5666619.ui.widgets.ascii_tool import AsciiToolWidget
from wj5666619.ui.widgets.duotone_tool import DuotoneToolWidget
from wj5666619.ui.widgets.bg_tool import BackgroundToolWidget
from wj5666619.ui.widgets.join_tool import JoinToolWidget
from wj5666619.ui.widgets.adjust_tool import AdjustToolWidget
from wj5666619.ui.widgets.trim_tool import TrimToolWidget
from wj5666619.ui.widgets.circle_tool import CircleToolWidget
from wj5666619.ui.widgets.preset_tool import PresetToolWidget
from wj5666619.ui.widgets.grain_tool import GrainToolWidget
from wj5666619.ui.widgets.collage_tool import CollageToolWidget
from wj5666619.ui.widgets.expand_tool import ExpandToolWidget
from wj5666619.ui.widgets.posterize_tool import PosterizeToolWidget
from wj5666619.ui.widgets.scheme_tool import SchemeToolWidget
from wj5666619.ui.widgets.icon_pack_tool import IconPackToolWidget
from wj5666619.ui.widgets.contact_sheet_tool import ContactSheetToolWidget
from wj5666619.ui.widgets.outline_tool import OutlineToolWidget
from wj5666619.ui.widgets.grid_tool import GridToolWidget
from wj5666619.ui.widgets.chroma_tool import ChromaToolWidget
from wj5666619.ui.widgets.shadow_tool import ShadowToolWidget
from wj5666619.ui.widgets.symmetry_tool import SymmetryToolWidget
from wj5666619.ui.widgets.feather_tool import FeatherToolWidget
from wj5666619.ui.widgets.pixelate_tool import PixelateToolWidget
from wj5666619.ui.widgets.sepia_tool import SepiaToolWidget
from wj5666619.ui.widgets.vignette_tool import VignetteToolWidget
from wj5666619.ui.widgets.grayscale_tool import GrayscaleToolWidget
from wj5666619.ui.widgets.video_effect_tool import VideoEffectToolWidget
from wj5666619.ui.widgets.filter_preset_tool import FilterPresetToolWidget
from wj5666619.ui.widgets.seamless_tile_tool import SeamlessTileToolWidget
from wj5666619.ui.widgets.text_style_tool import TextStyleToolWidget
from wj5666619.ui.widgets.upscale_tool import UpscaleToolWidget
from wj5666619.ui.widgets.avatar_composite_tool import AvatarCompositeToolWidget
from wj5666619.ui.widgets.squares_tool import SquaresToolWidget
from wj5666619.ui.widgets.long_workshop_tool import LongWorkshopToolWidget
from wj5666619.ui.widgets.profile_templates_tool import ProfileTemplateToolWidget
from wj5666619.jobs.guide_job import GuideFramesWorker
from wj5666619.media.image.gif import gif_size_frames_safe
from wj5666619.media.image.gif import quint_apply_steam_suffix
from wj5666619.media.image.guide import GUIDE_FAST_SIZE
from wj5666619.media.image.guide import GUIDE_GIF_SIZE
from wj5666619.media.image.guide import GUIDE_PREVIEW_FRAME_CAP
from wj5666619.media.image.guide import GUIDE_PREVIEW_SIZE
from wj5666619.media.image.guide import GUIDE_SIDE_CHOICES
from wj5666619.media.image.guide import build_guide_frames
from wj5666619.media.image.guide import guide_side
from wj5666619.media.image.guide import make_cd_play_frames
from wj5666619.media.image.guide import make_guide_disc
from wj5666619.media.image.guide import render_cd_play_still
from wj5666619.media.image.guide import render_plain_guide
from wj5666619.media.image.guide import save_guide_gif
from wj5666619.services.workshop.uploaders import GuideUploadWorker
from wj5666619.ui.paths import default_output_dir, saved_output_dir, remember_output_dir, resolve_output_dir
from wj5666619.ui.widgets.guide_preview import GuidePreview


GUIDE_SOURCE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif")


class GuidePageMixin:
    """上传指南页（唱片动画与发布）。

    不负责：不实现 selenium 点击流程
    """

    def _build_studio_page(self):
        self.studio_stack = QStackedWidget()
        self.studio_menu = ChoiceMenu("选择作图方式")
        # 多工程注册表：projects 为有序工程列表，editors 为 kind → 当前活跃编辑器的兼容映射。
        self.projects = []
        self.editors = {}

        # 模板工程标签栏（仅在栈内当前为模板编辑器时显示）；其余工具页 / 菜单页隐藏。
        self.studio_tab_bar = QWidget()
        bar_layout = QHBoxLayout(self.studio_tab_bar)
        bar_layout.setContentsMargins(0, 0, 0, 0)
        bar_layout.setSpacing(6)
        self.studio_tabs = QTabBar()
        self.studio_tabs.setTabsClosable(True)
        self.studio_tabs.setMovable(False)
        self.studio_tabs.tabBarClicked.connect(self._on_tab_clicked)
        self.studio_tabs.tabCloseRequested.connect(self._on_tab_close)
        self.studio_new_btn = QPushButton("+")
        self.studio_new_btn.setFixedWidth(28)
        self.studio_new_btn.setToolTip("新建空白模板工程")
        self.studio_new_btn.clicked.connect(self.new_project)
        bar_layout.addWidget(self.studio_tabs, 1)
        bar_layout.addWidget(self.studio_new_btn, 0)
        self.studio_tab_bar.setVisible(False)

        self.studio_container = QWidget()
        container_layout = QVBoxLayout(self.studio_container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(0)
        container_layout.addWidget(self.studio_tab_bar)
        container_layout.addWidget(self.studio_stack)

        self.studio_menu.add_choice("简单指南创作", "为指南展柜创作封面和唱片动画", self.open_guide_creator)
        # 三种展柜的模板创作融合为一个入口；展柜类型在编辑器内用下拉菜单切换
        self.studio_menu.add_choice(
            "模板创作", "自由组合图层、蒙版和动画，制作可分享的模板（指南展柜 / 精选 / 艺术展柜）",
            lambda: self.open_editor(GUIDE))
        self.studio_menu.add_choice(
            "抠图", "智能去除背景，手动修边并导出透明图片",
            lambda: self.studio_stack.setCurrentWidget(self.cutout_page))
        self.studio_menu.add_choice(
            "昵称字体", "把昵称转成花体、粗体、圆圈等装饰字体，一键复制",
            lambda: self._show_tool(self.fonts_tool))
        self.studio_menu.add_choice(
            "文字展示柜", "多行昵称/简介排成主页展示图，可调配色、对齐与描边并导出",
            lambda: self._show_tool(self.showcase_tool))
        self.studio_menu.add_choice(
            "像素点阵", "在点阵上亲手画一张像素小图，导出 PNG 贴到主页",
            lambda: self._show_tool(self.dotart_tool))
        self.studio_menu.add_choice(
            "头像裁切", "导入照片居中裁成正方形头像，可选边长并导出 PNG",
            lambda: self._show_tool(self.avatar_tool))
        self.studio_menu.add_choice(
            "边框相框", "给图片加外框、内描边和圆角，选颜色后导出 PNG",
            lambda: self._show_tool(self.frame_tool))
        self.studio_menu.add_choice(
            "分隔线", "生成装饰分隔线与符号边框，选线型和中心符号后一键复制",
            lambda: self._show_tool(self.divider_tool))
        self.studio_menu.add_choice(
            "文字水印", "在图片角落或平铺叠加文字水印，可调字号、颜色与不透明度",
            lambda: self._show_tool(self.watermark_tool))
        self.studio_menu.add_choice(
            "批量转换", "多选图片统一改长边、转 PNG/JPEG/WebP 并调质量后导出",
            lambda: self._show_tool(self.batch_convert_tool))
        self.studio_menu.add_choice(
            "图片变换", "旋转、翻转图片，或把小图平铺成方形纹理素材",
            lambda: self._show_tool(self.transform_tool))
        self.studio_menu.add_choice(
            "配色提取", "从图片提取主色生成色卡，复制 HEX 或导出配色图",
            lambda: self._show_tool(self.palette_tool))
        self.studio_menu.add_choice(
            "圆角裁切", "把图片四角裁成透明圆角，选半径后导出 PNG",
            lambda: self._show_tool(self.round_tool))
        self.studio_menu.add_choice(
            "图层混合", "两张图叠加，选正片叠底 / 滤色 / 变暗 / 变亮等模式",
            lambda: self._show_tool(self.blend_tool))
        self.studio_menu.add_choice(
            "字符画", "把图片转成 ASCII 字符画，调列数与配色后导出 PNG",
            lambda: self._show_tool(self.ascii_tool))
        self.studio_menu.add_choice(
            "双色调", "按灰度映成暗部到亮部的两色渐变，预设多组配色",
            lambda: self._show_tool(self.duotone_tool))
        self.studio_menu.add_choice(
            "背景填充", "给透明图铺纯色或垂直 / 水平 / 对角渐变底",
            lambda: self._show_tool(self.bg_tool))
        self.studio_menu.add_choice(
            "拼接", "两张图左右并排或上下排列，居中对齐并可选间距底色",
            lambda: self._show_tool(self.join_tool))
        self.studio_menu.add_choice(
            "图像调节", "滑杆调亮度 / 对比 / 饱和 / 锐度 / 色相 / 模糊，实时预览导出",
            lambda: self._show_tool(self.adjust_tool))
        self.studio_menu.add_choice(
            "自动裁边", "去除四周透明或纯色背景边距，可选背景色与容差",
            lambda: self._show_tool(self.trim_tool))
        self.studio_menu.add_choice(
            "圆形头像", "套正圆或椭圆遮罩导出透明底 PNG，可选 64 / 184 / 512 边长",
            lambda: self._show_tool(self.circle_tool))
        self.studio_menu.add_choice(
            "规格裁切", "按 Steam 主页标准画幅（头像 / 封面 / 胶囊 / 背景 / 图标）cover 居中导出",
            lambda: self._show_tool(self.preset_tool))
        self.studio_menu.add_choice(
            "胶片颗粒", "叠加亮度或彩色噪点，强度可调，模拟胶片质感后导出 PNG",
            lambda: self._show_tool(self.grain_tool))
        self.studio_menu.add_choice(
            "多图拼版", "多张图按网格 / 横排 / 竖排 / 长条排成一张拼图，间距与底色可调",
            lambda: self._show_tool(self.collage_tool))
        self.studio_menu.add_choice(
            "画布扩展", "给图片四周加统一边距，纯色或透明底，扩到所需画幅",
            lambda: self._show_tool(self.expand_tool))
        self.studio_menu.add_choice(
            "色阶处理", "色调分离量化色阶，或按阈值转成透明底黑白剪影",
            lambda: self._show_tool(self.posterize_tool))
        self.studio_menu.add_choice(
            "配色生成", "由基色生成互补 / 邻近 / 三色 / 四色 / 单色配色，复制 HEX 或导出色卡",
            lambda: self._show_tool(self.scheme_tool))
        self.studio_menu.add_choice(
            "图标打包", "一张图导出 16–256 多尺寸 PNG 并打成 ZIP，便于多端复用",
            lambda: self._show_tool(self.icon_pack_tool))
        self.studio_menu.add_choice(
            "联系表", "多张图缩略成网格并标注序号，一键导出对照总览图",
            lambda: self._show_tool(self.contact_sheet_tool))
        self.studio_menu.add_choice(
            "贴纸描边", "沿轮廓向外膨胀一圈纯色描边，卡通贴纸 / 头像轮廓效果",
            lambda: self._show_tool(self.outline_tool))
        self.studio_menu.add_choice(
            "参考网格", "在图上叠加可选间距与透明度的横竖参考线，便于对齐构图",
            lambda: self._show_tool(self.grid_tool))
        self.studio_menu.add_choice(
            "色度键去背", "按颜色容差把纯色背景转透明，容差与柔边可调",
            lambda: self._show_tool(self.chroma_tool))
        self.studio_menu.add_choice(
            "投影阴影", "给贴纸 / 头像加偏移、模糊、半透明的悬浮阴影",
            lambda: self._show_tool(self.shadow_tool))
        self.studio_menu.add_choice(
            "镜像对称", "左右 / 上下 / 四向镜像拼成对称壁纸或头像",
            lambda: self._show_tool(self.symmetry_tool))
        self.studio_menu.add_choice(
            "柔边羽化", "图片四边向内渐隐成透明，做柔边头像或卡片",
            lambda: self._show_tool(self.feather_tool))
        self.studio_menu.add_choice(
            "像素化", "缩小再放大成色块马赛克，复古 / 像素风效果",
            lambda: self._show_tool(self.pixelate_tool))
        self.studio_menu.add_choice(
            "棕褐色调", "复古棕褐滤镜，强度可调",
            lambda: self._show_tool(self.sepia_tool))
        self.studio_menu.add_choice(
            "暗角", "四周压暗、中心提亮的氛围遮罩，强度与范围可调",
            lambda: self._show_tool(self.vignette_tool))
        self.studio_menu.add_choice(
            "灰度去色", "把图片转成灰度，去色强度可调",
            lambda: self._show_tool(self.grayscale_tool))
        self.studio_menu.add_choice(
            "视频动效", "倒放 / 变速 / 淡入淡出 / 推拉缩放，导出 MP4 · WebM · GIF",
            lambda: self._show_tool(self.video_effect_tool))
        self.studio_menu.add_choice(
            "滤镜预设", "一键套用暖棕 / 赛博 / 黑白 / 粉彩等成套氛围 look",
            lambda: self._show_tool(self.filter_preset_tool))
        self.studio_menu.add_choice(
            "无缝瓷砖", "把小图处理成可循环平铺的纹理，边缘无接缝",
            lambda: self._show_tool(self.seamless_tile_tool))
        self.studio_menu.add_choice(
            "文字样式", "描边 / 阴影 / 发光 / 渐变字，多行排版导出图片",
            lambda: self._show_tool(self.text_style_tool))
        self.studio_menu.add_choice(
            "图片放大", "2× / 3× / 4× 等比放大，可选插值与锐化，导出高清 PNG",
            lambda: self._show_tool(self.upscale_tool))
        self.studio_menu.add_choice(
            "头像合成", "头像配昵称与边框，圆形 / 方形成品导出 PNG",
            lambda: self._show_tool(self.avatar_composite_tool))
        self.studio_menu.add_choice(
            "工坊方块", "多张图裁成 150 方砖，可选边框，打包 ZIP",
            lambda: self._show_tool(self.squares_tool))
        self.studio_menu.add_choice(
            "长图竖排", "竖图按 5 列 × 多行切分面板，打包 ZIP",
            lambda: self._show_tool(self.long_workshop_tool))
        self.studio_menu.add_choice(
            "文案模板", "About me 三行简介与信息框边框，填表一键复制",
            lambda: self._show_tool(self.profile_template_tool))
        self.studio_menu.add_choice(
            "作品商店", "在浏览器中浏览大家的主页成品、模板与背景",
            lambda: self.open_website("#works"))
        self.studio_stack.addWidget(self.studio_menu)
        self.guide_creator = self._build_guide_creator()
        self.studio_stack.addWidget(self.guide_creator)
        self.fonts_tool = FontsToolWidget()
        self.showcase_tool = ShowcaseToolWidget()
        self.dotart_tool = DotArtToolWidget()
        self.avatar_tool = AvatarToolWidget()
        self.frame_tool = FrameToolWidget()
        self.divider_tool = DividerToolWidget()
        self.watermark_tool = WatermarkToolWidget()
        self.batch_convert_tool = BatchConvertToolWidget()
        self.transform_tool = TransformToolWidget()
        self.palette_tool = PaletteToolWidget()
        self.round_tool = RoundToolWidget()
        self.blend_tool = BlendToolWidget()
        self.ascii_tool = AsciiToolWidget()
        self.duotone_tool = DuotoneToolWidget()
        self.bg_tool = BackgroundToolWidget()
        self.join_tool = JoinToolWidget()
        self.adjust_tool = AdjustToolWidget()
        self.trim_tool = TrimToolWidget()
        self.circle_tool = CircleToolWidget()
        self.preset_tool = PresetToolWidget()
        self.grain_tool = GrainToolWidget()
        self.collage_tool = CollageToolWidget()
        self.expand_tool = ExpandToolWidget()
        self.posterize_tool = PosterizeToolWidget()
        self.scheme_tool = SchemeToolWidget()
        self.icon_pack_tool = IconPackToolWidget()
        self.contact_sheet_tool = ContactSheetToolWidget()
        self.outline_tool = OutlineToolWidget()
        self.grid_tool = GridToolWidget()
        self.chroma_tool = ChromaToolWidget()
        self.shadow_tool = ShadowToolWidget()
        self.symmetry_tool = SymmetryToolWidget()
        self.feather_tool = FeatherToolWidget()
        self.pixelate_tool = PixelateToolWidget()
        self.sepia_tool = SepiaToolWidget()
        self.vignette_tool = VignetteToolWidget()
        self.grayscale_tool = GrayscaleToolWidget()
        self.video_effect_tool = VideoEffectToolWidget()
        self.filter_preset_tool = FilterPresetToolWidget()
        self.seamless_tile_tool = SeamlessTileToolWidget()
        self.text_style_tool = TextStyleToolWidget()
        self.upscale_tool = UpscaleToolWidget()
        self.avatar_composite_tool = AvatarCompositeToolWidget()
        self.squares_tool = SquaresToolWidget()
        self.long_workshop_tool = LongWorkshopToolWidget()
        self.profile_template_tool = ProfileTemplateToolWidget()
        self.studio_stack.addWidget(self.fonts_tool)
        self.studio_stack.addWidget(self.showcase_tool)
        self.studio_stack.addWidget(self.dotart_tool)
        self.studio_stack.addWidget(self.avatar_tool)
        self.studio_stack.addWidget(self.frame_tool)
        self.studio_stack.addWidget(self.divider_tool)
        self.studio_stack.addWidget(self.watermark_tool)
        self.studio_stack.addWidget(self.batch_convert_tool)
        self.studio_stack.addWidget(self.transform_tool)
        self.studio_stack.addWidget(self.palette_tool)
        self.studio_stack.addWidget(self.round_tool)
        self.studio_stack.addWidget(self.blend_tool)
        self.studio_stack.addWidget(self.ascii_tool)
        self.studio_stack.addWidget(self.duotone_tool)
        self.studio_stack.addWidget(self.bg_tool)
        self.studio_stack.addWidget(self.join_tool)
        self.studio_stack.addWidget(self.adjust_tool)
        self.studio_stack.addWidget(self.trim_tool)
        self.studio_stack.addWidget(self.circle_tool)
        self.studio_stack.addWidget(self.preset_tool)
        self.studio_stack.addWidget(self.grain_tool)
        self.studio_stack.addWidget(self.collage_tool)
        self.studio_stack.addWidget(self.expand_tool)
        self.studio_stack.addWidget(self.posterize_tool)
        self.studio_stack.addWidget(self.scheme_tool)
        self.studio_stack.addWidget(self.icon_pack_tool)
        self.studio_stack.addWidget(self.contact_sheet_tool)
        self.studio_stack.addWidget(self.outline_tool)
        self.studio_stack.addWidget(self.grid_tool)
        self.studio_stack.addWidget(self.chroma_tool)
        self.studio_stack.addWidget(self.shadow_tool)
        self.studio_stack.addWidget(self.symmetry_tool)
        self.studio_stack.addWidget(self.feather_tool)
        self.studio_stack.addWidget(self.pixelate_tool)
        self.studio_stack.addWidget(self.sepia_tool)
        self.studio_stack.addWidget(self.vignette_tool)
        self.studio_stack.addWidget(self.grayscale_tool)
        self.studio_stack.addWidget(self.video_effect_tool)
        self.studio_stack.addWidget(self.filter_preset_tool)
        self.studio_stack.addWidget(self.seamless_tile_tool)
        self.studio_stack.addWidget(self.text_style_tool)
        self.studio_stack.addWidget(self.upscale_tool)
        self.studio_stack.addWidget(self.avatar_composite_tool)
        self.studio_stack.addWidget(self.squares_tool)
        self.studio_stack.addWidget(self.long_workshop_tool)
        self.studio_stack.addWidget(self.profile_template_tool)
        self.studio_stack.currentChanged.connect(self._sync_studio_preview)
        self.studio_stack.currentChanged.connect(self._sync_tabs_visibility)
        return self.studio_container

    def _show_tool(self, widget):
        self.switch_mode(self.stack.indexOf(self.studio_page))
        self.studio_stack.setCurrentWidget(widget)

    def open_guide_creator(self):
        self.switch_mode(self.stack.indexOf(self.studio_page))
        self.studio_stack.setCurrentWidget(self.guide_creator)

    def all_editors(self):
        """所有模板工程编辑器（供外壳脏检查 / 关窗释放遍历）。"""
        return [p["editor"] for p in self.projects]

    def _create_project(self, kind, draft_key=None, restore_draft=False):
        editor = TemplateEditor(
            self.open_studio, self.studio_cutout, kind=kind,
            open_kind=self.open_template_kind, draft_key=draft_key,
        )
        self.projects.append({"editor": editor, "kind": kind, "draft_key": draft_key or kind})
        self.editors.setdefault(kind, editor)
        self.studio_stack.addWidget(editor)
        if restore_draft and editor.has_draft():
            if QMessageBox.question(
                self, "恢复草稿",
                "检测到上次未保存的模板草稿，是否恢复？",
                QMessageBox.Yes | QMessageBox.No,
            ) == QMessageBox.Yes:
                editor.restore_draft()
        self.refresh_tabs()
        return editor

    def open_editor(self, mode):
        editor = self.editors.get(mode)
        if editor is None:
            # 默认工程草稿键即展柜类型，兼容历史草稿路径
            editor = self._create_project(mode, draft_key=mode, restore_draft=True)
        self.studio_stack.setCurrentWidget(editor)

    def new_project(self):
        active = self.studio_stack.currentWidget()
        kind = next((p["kind"] for p in self.projects if p["editor"] is active), None)
        kind = kind or GUIDE
        draft_key = f"{kind}__{uuid4().hex[:8]}"
        editor = self._create_project(kind, draft_key=draft_key)
        self.studio_stack.setCurrentWidget(editor)

    def _project_index_of(self, editor):
        for i, p in enumerate(self.projects):
            if p["editor"] is editor:
                return i
        return -1

    def refresh_tabs(self):
        self.studio_tabs.blockSignals(True)
        while self.studio_tabs.count():
            self.studio_tabs.removeTab(0)
        same_kind = {}
        for p in self.projects:
            same_kind[p["kind"]] = same_kind.get(p["kind"], 0) + 1
        used = {}
        for p in self.projects:
            kind = p["kind"]
            used[kind] = used.get(kind, 0) + 1
            title = kind if same_kind[kind] == 1 else f"{kind} {used[kind]}"
            self.studio_tabs.addTab(title)
        self.studio_tabs.blockSignals(False)
        self._sync_tabs_visibility()

    def _sync_tabs_visibility(self):
        current = self.studio_stack.currentWidget()
        idx = self._project_index_of(current)
        if idx >= 0:
            self.studio_tab_bar.setVisible(True)
            if self.studio_tabs.count() == len(self.projects):
                self.studio_tabs.setCurrentIndex(idx)
        else:
            self.studio_tab_bar.setVisible(False)

    def _on_tab_clicked(self, index):
        if 0 <= index < len(self.projects):
            self.studio_stack.setCurrentWidget(self.projects[index]["editor"])

    def _on_tab_close(self, index):
        if 0 <= index < len(self.projects):
            self.close_project(index)

    def close_project(self, index):
        project = self.projects[index]
        editor = project["editor"]
        if editor.job:
            QMessageBox.information(self, "关闭工程", "请先等待任务结束或取消任务，再关闭该工程。")
            return
        if getattr(editor, "dirty", False):
            if QMessageBox.question(
                self, "关闭工程", "放弃未保存的修改？",
                QMessageBox.Yes | QMessageBox.No,
            ) != QMessageBox.Yes:
                return
        if editor.job:
            editor.stop()
            editor.job.wait()
        self.studio_stack.removeWidget(editor)
        self.projects.pop(index)
        remaining = [p for p in self.projects if p["kind"] == project["kind"]]
        if remaining:
            self.editors[project["kind"]] = remaining[0]["editor"]
        else:
            self.editors.pop(project["kind"], None)
        editor.deleteLater()
        if self.projects:
            next_idx = min(index, len(self.projects) - 1)
            self.studio_stack.setCurrentWidget(self.projects[next_idx]["editor"])
        else:
            self.open_studio()
        self.refresh_tabs()

    def open_template_kind(self, kind, doc, assets):
        """切到对应展柜的模板编辑器，并载入刚导入的模板。"""
        self.open_editor(kind)
        editor = self.editors.get(kind)
        if editor is not None:
            editor.reset(doc, assets)
            editor.set_use_mode(True)

    def apply_template_bundle(self, path):
        """社区下载的 .neko 模板包：切到作图坊并载入对应编辑器。

        供社区页下载完成后一键套用；返回是否成功进入载入流程。
        """
        try:
            doc, _ = load_bundle(path)
        except Exception as e:
            QMessageBox.warning(self, "模板打不开", describe(e))
            return False
        kind = doc.get("kind")
        if kind not in KINDS:
            QMessageBox.warning(self, "模板类型不支持", "该模板类型：" + str(kind))
            return False
        self.open_studio()
        self.open_editor(kind)
        editor = self.editors.get(kind)
        if editor is None:
            return False
        editor.load(path)
        return True

    def studio_cutout(self):
        page = self.cutout_page
        if page.active and not page.job:
            page.flush_key()
            return page.result()

    def _in_guide_creator(self):
        return (self.stack.currentWidget() is self.studio_page
                and self.studio_stack.currentWidget() is self.guide_creator)

    def _sync_studio_preview(self):
        if self._in_guide_creator():
            self.guide_preview.resume()
        else:
            self.guide_preview.pause()

    def _build_guide_creator(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        navigation = QHBoxLayout()
        back = QPushButton("← 返回作图坊")
        back.clicked.connect(self.open_studio)
        navigation.addWidget(back)
        navigation.addStretch()
        layout.addLayout(navigation)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        tools = QVBoxLayout(content)

        guide = QGroupBox("指南 · 预览与模板")
        columns = QHBoxLayout(guide)
        preview = QVBoxLayout()
        columns.addLayout(preview)
        lv = QVBoxLayout()
        columns.addLayout(lv, 1)
        self.guide_preview = GuidePreview()
        self.guide_preview.panRequested.connect(self.on_guide_pan)
        self.guide_preview.zoomRequested.connect(self.on_guide_wheel_zoom)
        self.guide_preview.dragFinished.connect(self.on_guide_drag_finished)
        preview.addWidget(self.guide_preview, 0, Qt.AlignCenter)

        # 取景操作提示 + 实时状态（拖动定位 / 滚轮缩放后的构图）—— 两个模板都用
        hint = QLabel("拖动定位 · 滚轮缩放 · 滑块微调")
        hint.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        preview.addWidget(hint)
        self.guide_view_label = QLabel("水平 0% · 垂直 0% · 放大 1.0×")
        self.guide_view_label.setStyleSheet("color:#c7d6e5; font-size:9pt;")
        preview.addWidget(self.guide_view_label)
        preview.addStretch()
        self.guide_common_view = [hint, self.guide_view_label]   # 两个模板都显示

        src_row = QHBoxLayout()
        self.btn_guide_pick = QPushButton("选择图片...")
        self.btn_guide_pick.clicked.connect(self.choose_guide_source)
        src_row.addWidget(self.btn_guide_pick)
        self.guide_source_label = QLabel("未选择图片")
        self.guide_source_label.setWordWrap(True)
        self.guide_source_label.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        src_row.addWidget(self.guide_source_label, 1)
        lv.addLayout(src_row)

        tpl_row = QHBoxLayout()
        tpl_row.addWidget(QLabel("模板"))
        self.guide_template = QComboBox()
        self.guide_template.addItems([
            "唱片旋转（圆形黑胶，匀速旋转）",
            "CD播放（封面静止 + 唱片旋转）",
            "无",
        ])
        self.guide_template.currentIndexChanged.connect(self.on_guide_template_changed)
        tpl_row.addWidget(self.guide_template, 1)
        lv.addLayout(tpl_row)

        # 成品边长：可选 A×A 对称正方形（默认 160，不再锁死 160）
        size_row = QHBoxLayout()
        size_row.addWidget(QLabel("成品边长"))
        self.guide_size = QComboBox()
        for side in GUIDE_SIDE_CHOICES:
            self.guide_size.addItem(f"{side}×{side}", side)
        self.guide_size.setCurrentIndex(
            GUIDE_SIDE_CHOICES.index(GUIDE_GIF_SIZE))
        self.guide_size.currentIndexChanged.connect(self._sync_guide_export_label)
        size_row.addWidget(self.guide_size, 1)
        lv.addLayout(size_row)

        # 背景色：花盘选色（默认黑）+ 透明底开关，两个模板共用
        bg_row = QHBoxLayout()
        bg_row.addWidget(QLabel("背景色"))
        self.btn_guide_bg_color = QPushButton()
        self.btn_guide_bg_color.setFixedWidth(46)
        self.btn_guide_bg_color.setToolTip("点击打开颜色花盘选择模板背景色")
        self.btn_guide_bg_color.clicked.connect(self.choose_guide_bg_color)
        self._sync_bg_color_button()
        bg_row.addWidget(self.btn_guide_bg_color)
        self.guide_bg_transparent_cb = OutlinedCheckBox("透明底")
        self.guide_bg_transparent_cb.setToolTip("背景真正透明，导出 GIF 末字节写 0x21")
        self.guide_bg_transparent_cb.stateChanged.connect(self.on_guide_bg_changed)
        bg_row.addWidget(self.guide_bg_transparent_cb)
        bg_row.addStretch()
        lv.addLayout(bg_row)

        # CD播放专用：上传唱片中心标签贴图（不传则默认用专辑封面图）
        cd_label_row = QHBoxLayout()
        self.btn_cd_label = QPushButton("上传唱片贴图...")
        self.btn_cd_label.setFixedWidth(118)
        self.btn_cd_label.clicked.connect(self.choose_cd_label)
        cd_label_row.addWidget(self.btn_cd_label)
        self.cd_label_status = QLabel("默认用专辑封面图")
        self.cd_label_status.setWordWrap(True)
        self.cd_label_status.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        cd_label_row.addWidget(self.cd_label_status, 1)
        lv.addLayout(cd_label_row)
        # CD播放专用：选择当前要调整取景的对象（封面 / 唱片）
        target_row = QHBoxLayout()
        target_label = QLabel("调整对象")
        target_row.addWidget(target_label)
        self.guide_target_group = QButtonGroup(self)
        self.guide_target_cover = QRadioButton("封面")
        self.guide_target_disc = QRadioButton("唱片")
        self.guide_target_disc.setChecked(True)
        self.guide_target_group.addButton(self.guide_target_cover, 0)
        self.guide_target_group.addButton(self.guide_target_disc, 1)
        self.guide_target_group.idClicked.connect(self.on_guide_target_changed)
        target_row.addWidget(self.guide_target_cover)
        target_row.addWidget(self.guide_target_disc)
        target_row.addStretch()
        lv.addLayout(target_row)
        self.guide_target_row_widgets = [
            self.guide_target_cover, self.guide_target_disc]

        self.guide_cd_only = [self.btn_cd_label, self.cd_label_status,
                              target_label] + self.guide_target_row_widgets  # 仅「CD播放」显示
        for w in self.guide_cd_only:
            w.hide()
        # target_row 是布局不是控件，单独记下来控制显隐
        self.guide_target_row = target_row

        hole_row = QHBoxLayout()
        self.guide_hole = OutlinedCheckBox("中心轴孔")
        self.guide_hole.setChecked(False)     # 默认关：纯圆形图片旋转
        self.guide_hole.stateChanged.connect(
            lambda *_: (self.refresh_guide_disc(), self.rebuild_guide_preview()))
        self.guide_spin_only = [self.guide_hole]   # 只有「中心轴孔」仅旋转模板显示
        hole_row.addWidget(self.guide_hole)
        # 预览旋转开关：默认不勾，唱片静止；勾上才开始转
        self.guide_spin = OutlinedCheckBox("预览旋转")
        self.guide_spin.setChecked(False)
        self.guide_spin.setToolTip("勾选后唱片才会在预览窗里旋转，导出不受影响")
        self.guide_spin.stateChanged.connect(
            lambda *_: self.guide_preview.set_auto_play(self.guide_spin.isChecked()))
        hole_row.addWidget(self.guide_spin)
        hole_row.addStretch()
        lv.addLayout(hole_row)

        speed_row = QHBoxLayout()
        speed_label = QLabel("旋转速度")
        speed_row.addWidget(speed_label)
        self.guide_speed = QSlider(Qt.Horizontal)
        self.guide_speed.setRange(20, 200)      # 2.0 ~ 20.0 秒/圈
        self.guide_speed.setValue(50)           # 默认 5 秒/圈，与参考样图一致
        self.guide_speed_label = QLabel("5.0 秒/圈")
        self.guide_speed_label.setFixedWidth(88)
        speed_row.addWidget(self.guide_speed, 1)
        speed_row.addWidget(self.guide_speed_label)
        lv.addLayout(speed_row)

        self.guide_speed_debounce = QTimer(self)
        self.guide_speed_debounce.setSingleShot(True)
        self.guide_speed_debounce.timeout.connect(self.apply_guide_speed)
        self.guide_speed.valueChanged.connect(self.on_guide_speed_changed)

        zoom_row = QHBoxLayout()
        zoom_label = QLabel("画面缩放")
        zoom_row.addWidget(zoom_label)
        self.guide_zoom_slider = QSlider(Qt.Horizontal)
        self.guide_zoom_slider.setRange(100, 400)     # 1.0× ~ 4.0×
        self.guide_zoom_slider.setValue(100)
        self.guide_zoom_slider.valueChanged.connect(self.on_guide_zoom_slider)
        self.guide_hd_debounce = QTimer(self)
        self.guide_hd_debounce.setSingleShot(True)
        self.guide_hd_debounce.timeout.connect(self._rebuild_guide_hd)
        zoom_row.addWidget(self.guide_zoom_slider, 1)
        self.guide_zoom_label = QLabel("1.0×")
        self.guide_zoom_label.setFixedWidth(42)
        zoom_row.addWidget(self.guide_zoom_label)
        lv.addLayout(zoom_row)

        self.btn_guide_reset_view = QPushButton("重置构图")
        self.btn_guide_reset_view.clicked.connect(self.reset_guide_view)
        lv.addWidget(self.btn_guide_reset_view)
        # 缩放/重置两个模板都用（CD播放下作用于当前选中的封面/唱片）
        self.guide_common_view += [zoom_label, self.guide_zoom_slider,
                                   self.guide_zoom_label, self.btn_guide_reset_view]

        self.guide_motion_controls = [self.guide_spin, speed_label, self.guide_speed,
                                      self.guide_speed_label] + self.guide_common_view

        # 导出目录：默认桌面/艺术作品，用户可改
        gdir_row = QHBoxLayout()
        gdir_row.addWidget(QLabel("导出目录"))
        self.guide_out = QLineEdit()
        self.guide_out.setText(saved_output_dir())
        self.guide_out.setPlaceholderText("默认：桌面/艺术作品（留空也用它）")
        gdir_row.addWidget(self.guide_out, 1)
        btn_gdir = QPushButton("选择...")
        btn_gdir.clicked.connect(self.choose_guide_outdir)
        gdir_row.addWidget(btn_gdir)
        btn_open_gdir = QPushButton("打开")
        btn_open_gdir.setToolTip("在资源管理器中打开导出目录")
        btn_open_gdir.clicked.connect(self.open_guide_outdir)
        gdir_row.addWidget(btn_open_gdir)
        lv.addLayout(gdir_row)

        self.btn_guide_export = QPushButton()
        self.btn_guide_export.setProperty("role", "primary")
        self.btn_guide_export.clicked.connect(self.export_guide_gif)
        self._sync_guide_export_label()
        lv.addWidget(self.btn_guide_export)
        self.guide_status = QLabel("")
        self.guide_status.setWordWrap(True)
        self.guide_status.setStyleSheet("color:#8fa8bd; font-size:9pt;")
        lv.addWidget(self.guide_status)
        btn_open_upload = QPushButton("前往上传指南")
        btn_open_upload.clicked.connect(self.open_guide_upload)
        lv.addWidget(btn_open_upload)
        lv.addStretch()
        tools.addWidget(guide)
        tools.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll)
        return page

    def open_guide_upload(self):
        self.switch_mode(4)
        self.enter_guide_page()

    def _is_cd_template(self):
        """当前是否 CD播放模板。"""
        return (hasattr(self, "guide_template")
                and self.guide_template.currentIndex() == 1)

    def _is_plain_template(self):
        return self.guide_template.currentText() == "无"

    def _guide_bg(self):
        """当前模板背景 RGBA：透明底优先，否则用选色器颜色。"""
        if self.guide_bg_transparent:
            return (0, 0, 0, 0)
        return tuple(self.guide_bg_rgb) + (255,)

    def choose_guide_bg_color(self):
        """颜色花盘：选模板背景色，透明底开着时先关掉透明底。"""
        r, g, b = self.guide_bg_rgb
        col = QColorDialog.getColor(QColor(r, g, b), self, "选择模板背景色")
        if not col.isValid():
            return
        self.guide_bg_rgb = (col.red(), col.green(), col.blue())
        self._sync_bg_color_button()
        if self.guide_bg_transparent_cb.isChecked():
            self.guide_bg_transparent_cb.blockSignals(True)
            self.guide_bg_transparent_cb.setChecked(False)
            self.guide_bg_transparent_cb.blockSignals(False)
        self.on_guide_bg_changed()

    def on_guide_bg_changed(self, *_):
        """背景色/透明底变化：透明底开棋盘格，重建缓存与预览帧。"""
        self.guide_bg_transparent = self.guide_bg_transparent_cb.isChecked()
        self.guide_preview.set_checkerboard(self.guide_bg_transparent)
        if not (self._is_cd_template() or self._is_plain_template()):
            self.refresh_guide_disc()
        self._preview_guide_fast_now()
        self.rebuild_guide_preview()
        kind = "透明底（末字节 21）" if self.guide_bg_transparent \
            else "背景 rgb" + str(self.guide_bg_rgb)
        self.guide_log_append("模板背景：" + kind)

    def on_guide_upload_alpha_changed(self, *_):
        """上传透明背景开关：只影响上传，不动预览和导出的 GIF。"""
        self.guide_upload_alpha = self.guide_upload_alpha_cb.isChecked()
        self.guide_log_append(
            "上传透明背景：" + ("开（上传末字节写 0x21）" if self.guide_upload_alpha else "关"))

    def on_guide_template_changed(self, *_):
        """切换模板：显示各自专属控件，按新模板重建预览。"""
        cd = self._is_cd_template()
        plain = self._is_plain_template()
        for w in getattr(self, "guide_spin_only", []):
            w.setHidden(cd or plain)
        for w in getattr(self, "guide_cd_only", []):
            w.setHidden(not cd)          # 唱片旋转隐藏「上传唱片贴图 / 调整对象」
        for w in self.guide_motion_controls:
            w.setHidden(plain)
        self.guide_preview.set_auto_play(not plain and self.guide_spin.isChecked())
        if hasattr(self, "guide_view_label"):
            if cd:
                self.guide_view_label.setToolTip(
                    "取景作用于下方「调整对象」选中的那张图")
        if hasattr(self, "guide_preview"):
            self.guide_preview.setText(
                "请先上传一张图片\n（CD播放：封面静止 · 唱片旋转）" if cd else
                "请先上传一张图片\n（高清预览 · 拖动定位 · 滚轮缩放）")
        if self.guide_source is not None:
            if not (cd or plain):
                self.refresh_guide_disc()
            self.rebuild_guide_preview()
        self._sync_view_ui()
        self.guide_log_append("模板切换：" + self.guide_template.currentText())

    def on_guide_target_changed(self, *_):
        """切换「调整对象」：封面/唱片各自记住自己的取景，互不干扰。"""
        self.guide_edit_target = "disc" if self.guide_target_group.checkedId() == 1 \
            else "cover"
        self._sync_view_ui()
        # 定格显示当前对象调整后的静帧，切对象时立即看到对应取景
        self._preview_guide_fast()
        self.guide_log_append(
            "调整对象：" + ("唱片" if self.guide_edit_target == "disc" else "封面"))

    def load_guide_source(self, path):
        """读取指南页原图；动图只取第 1 帧作为旋转素材。"""
        try:
            im = Image.open(path)
            animated = getattr(im, "n_frames", 1) > 1
            if animated:
                im.seek(0)
            im = im.convert("RGBA")
        except Exception as e:
            QMessageBox.critical(self, "打不开图片", f"{path}\n{e}")
            return False
        self.guide_source = im
        self.guide_source_path = path
        self.guide_source_label.setText(
            os.path.basename(path) + ("（动图取第 1 帧）" if animated else ""))
        self.guide_log_append(f"已加载原图：{os.path.basename(path)}（{im.width}×{im.height}）")
        # 换图时两套构图参数都回到默认居中 1.0×
        self.guide_ox = self.guide_oy = 0.0
        self.guide_zoom = 1.0
        self.guide_cover_view = [0.0, 0.0, 1.0]
        self.guide_disc_view = [0.0, 0.0, 1.0]
        self._sync_view_ui()
        if not (self._is_cd_template() or self._is_plain_template()):
            self.refresh_guide_disc()
        self.rebuild_guide_preview()
        return True

    def choose_guide_source(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择一张图片", "",
            "图片 (*.png *.jpg *.jpeg *.webp *.bmp *.gif);;所有文件 (*.*)")
        if path:
            self.load_guide_source(path)

    def on_guide_speed_changed(self, value):
        self.guide_speed_label.setText(f"{value / 10.0:.1f} 秒/圈")
        self.guide_speed_debounce.start(200)   # 拖动时防抖，松手后只改间隔

    def apply_guide_speed(self):
        """速度只影响播放间隔，不需要重新渲染任何帧。"""
        if self._is_plain_template():
            return
        seconds = self.guide_speed.value() / 10.0
        n = self.guide_preview.frame_count()
        if n:
            delay = max(20, int(round(seconds * 1000 / n)))
            self.guide_preview.set_delays([delay] * n)
            msg = (f"{self.guide_template.currentText()}：{n} 帧 · "
                   f"{delay} ms/帧 · {seconds:.1f} 秒/圈")
            self.guide_status.setText(msg + " · 高清预览 / 导出正方形")
            self.guide_log_append("旋转速度：" + f"{seconds:.1f} 秒/圈")

    def refresh_guide_disc(self):
        """形状层：原图按取景参数裁方 → 圆形黑胶唱片（含轴孔），缓存供预览/导出共用。"""
        if self.guide_source is None:
            self.guide_disc = None
            return
        # 缓存透明圆片；背景色在导出/播放时由 build_guide_frames 铺静止画布
        self.guide_disc = make_guide_disc(
            self.guide_source, GUIDE_PREVIEW_SIZE,
            hole=self.guide_hole.isChecked(),
            ox=self.guide_ox, oy=self.guide_oy, zoom=self.guide_zoom,
            fill_bg=False)
        self.guide_view_dirty = False
        self._update_guide_view_label()

    def _update_guide_view_label(self):
        """把当前取景构图显示成一行小字，拖动/缩放时实时更新。"""
        self._sync_view_ui()

    # -------------------------------------------------- 取景交互 --------------
    def _guide_move_limit(self, view):
        """返回当前取景对象在 x/y 方向可移动的像素余量（zoom 越大余量越大）。"""
        img = self._active_image()
        if img is None:
            return 0.0, 0.0
        w, h = img.size
        side = min(w, h) / view[2]
        return max(0.0, w - side), max(0.0, h - side)

    def on_guide_pan(self, dx, dy):
        """拖动预览：屏幕位移按预览窗比例换算到取景框偏移，夹在 [-1,1]。
        作用于当前「调整对象」（CD播放）或唱片原图（旋转模板）。
        """
        if self.guide_source is None or self._is_plain_template():
            return
        v = self._active_view()
        img = self._active_image()
        rw, rh = self._guide_move_limit(v)
        w, h = img.size
        side = min(w, h) / v[2]
        if rw > 0:
            v[0] = max(-1.0, min(1.0,
                v[0] - (dx * side / GuidePreview.VIEW) / (rw / 2.0)))
        if rh > 0:
            v[1] = max(-1.0, min(1.0,
                v[1] - (dy * side / GuidePreview.VIEW) / (rh / 2.0)))
        self._commit_view(v)
        self._preview_guide_fast()

    def on_guide_wheel_zoom(self, direction):
        """滚轮缩放：每格 1.1 倍，范围 1.0~4.0，作用于当前取景对象。"""
        if self.guide_source is None or self._is_plain_template():
            return
        v = self._active_view()
        z = max(1.0, min(4.0, v[2] * (1.1 if direction > 0 else 1 / 1.1)))
        z = round(z, 3)
        if abs(z - v[2]) < 1e-6:
            return
        v[2] = z
        self._commit_view(v)
        self._sync_view_ui()
        self._preview_guide_fast()
        self.guide_hd_debounce.start(260)   # 停手后重建高清

    def on_guide_zoom_slider(self, value):
        """缩放滑块：与滚轮同一套参数，作用于当前取景对象。"""
        v = self._active_view()
        z = value / 100.0
        if abs(z - v[2]) < 1e-6:
            return
        v[2] = z
        self._commit_view(v)
        self._sync_view_ui()
        self._preview_guide_fast()
        self.guide_hd_debounce.start(260)

    def _preview_guide_fast(self):
        """取景变化：先作废在途高清帧，再合并 16ms 内连续事件只画 1 帧。"""
        if self.guide_source is None:
            return
        self._guide_request_token += 1
        if not self._guide_fast_timer.isActive():
            self._guide_fast_timer.start(16)

    def _preview_guide_fast_now(self):
        """只渲染一张原生 320px 定格图；CD播放绝不生成整段动画。"""
        if self.guide_source is None or self._is_plain_template():
            return
        if self._is_cd_template():
            still = render_cd_play_still(
                self.guide_source, self.guide_cd_label, size=GUIDE_FAST_SIZE,
                cover_view=self.guide_cover_view,
                disc_view=self.guide_disc_view, ss=1, bg=self._guide_bg(),
                transparent=self.guide_bg_transparent)
            if still is not None:
                self.guide_preview.show_still(still)
        else:
            fast = make_guide_disc(
                self.guide_source, GUIDE_FAST_SIZE,
                hole=self.guide_hole.isChecked(),
                ox=self.guide_ox, oy=self.guide_oy, zoom=self.guide_zoom, ss=1,
                bg=self._guide_bg())
            self.guide_preview.show_still(fast)
        self.guide_view_dirty = True
        self._sync_view_ui()

    def _rebuild_guide_hd(self):
        """停手后把高清帧放进后台线程，主线程继续响应操作。"""
        self.guide_hd_debounce.stop()
        self._guide_fast_timer.stop()
        self.rebuild_guide_preview()

    def on_guide_drag_finished(self):
        """松手：先立即定格最新构图，再后台生成高清帧。"""
        if self.guide_source is None or self._is_plain_template():
            return
        self._preview_guide_fast_now()
        self._rebuild_guide_hd()

    def reset_guide_view(self):
        """重置构图：当前取景对象回到居中 1.0×（CD播放只重置选中的那张）。"""
        v = self._active_view()
        v[0] = v[1] = 0.0
        v[2] = 1.0
        self._commit_view(v)
        self._sync_view_ui()
        self._preview_guide_fast_now()
        self.rebuild_guide_preview()
        who = ""
        if self._is_cd_template():
            who = ("唱片" if self.guide_edit_target == "disc" else "封面") + " "
        self.guide_log_append(who + "构图已重置：居中 1.0×")

    def rebuild_guide_preview(self):
        """动画层：后台生成旋转帧，生成期间预览仍显示上一张静帧。"""
        self.guide_speed_label.setText(f"{self.guide_speed.value() / 10.0:.1f} 秒/圈")
        if self.guide_source is None:
            self.guide_preview.clear_image()
            self.guide_status.setText("")
            return
        self._guide_request_token += 1
        if self._is_plain_template():
            still = render_plain_guide(self.guide_source, GUIDE_PREVIEW_SIZE, self._guide_bg())
            self.guide_preview.set_frames([still], [100])
            self.guide_status.setText("静态预览 · 导出正方形")
            return
        token = self._guide_request_token
        seconds = self.guide_speed.value() / 10.0
        if self._is_cd_template():
            worker = GuideFramesWorker(
                token, "cd", self.guide_source, self.guide_cd_label, seconds,
                GUIDE_PREVIEW_SIZE, self.guide_cover_view[:], self.guide_disc_view[:],
                False, 0.0, 0.0, 1.0, GUIDE_PREVIEW_FRAME_CAP, bg=self._guide_bg())
        else:
            worker = GuideFramesWorker(
                token, "spin", self.guide_source, None, seconds,
                GUIDE_PREVIEW_SIZE, None, None, self.guide_hole.isChecked(),
                self.guide_ox, self.guide_oy, self.guide_zoom,
                GUIDE_PREVIEW_FRAME_CAP, bg=self._guide_bg())
        worker.resultReady.connect(self._on_guide_frames_ready)
        worker.finished.connect(self._cleanup_guide_worker, Qt.QueuedConnection)
        self._guide_workers.append(worker)
        self.guide_status.setText("正在生成预览帧…")
        worker.start()

    def _on_guide_frames_ready(self, token, frames, delays, disc):
        """只接受最后一次请求的结果，连续拖动时旧线程结果直接丢弃。"""
        if token != self._guide_request_token:
            return
        if not frames:
            self.guide_status.setText("")
            return
        if disc is not None:
            self.guide_disc = disc
            self.guide_view_dirty = False
        # 速度可能在后台生成期间被改过，用当前速度重算间隔，避免旧结果覆盖新拉杆
        seconds = self.guide_speed.value() / 10.0
        delay = max(20, int(round(seconds * 1000 / len(frames))))
        self.guide_preview.set_frames(frames, [delay] * len(frames))
        msg = (f"{self.guide_template.currentText()}：{len(frames)} 帧 · "
               f"{delay} ms/帧 · {seconds:.1f} 秒/圈")
        self.guide_status.setText(msg + " · 高清预览 / 导出正方形")
        self.guide_log_append(msg)

    @Slot()
    def _cleanup_guide_worker(self):
        worker = self.sender()
        if worker in self._guide_workers:
            self._guide_workers.remove(worker)
            worker.deleteLater()

    def _sync_guide_export_label(self):
        """按所选边长刷新导出按钮文案。"""
        side = guide_side(self.guide_size.currentData())
        self.btn_guide_export.setText(f"导出 {side}×{side} GIF")

    def export_guide_gif(self):
        """导出：按当前模板渲染所选 A×A 正方形，清晰度靠超采样。"""
        if self.guide_source is None:
            QMessageBox.warning(self, "还没有图片", "请先上传一张图片，再导出 GIF。")
            return
        side = guide_side(self.guide_size.currentData())
        seconds = self.guide_speed.value() / 10.0
        bg = self._guide_bg()
        if self._is_plain_template():
            frames = [render_plain_guide(self.guide_source, side, bg)]
            delays = [100]
        elif self._is_cd_template():
            frames, delays = make_cd_play_frames(
                self.guide_source, self.guide_cd_label, seconds, size=side,
                cover_view=self.guide_cover_view, disc_view=self.guide_disc_view, bg=bg,
                transparent=self.guide_bg_transparent)
        else:
            if self.guide_disc is None:
                QMessageBox.warning(self, "还没有图片", "请先上传一张图片，再导出 GIF。")
                return
            # 若正在拖动/缩放（高清圆片尚未落地），先用当前构图重建，保证所见即所得
            if self.guide_view_dirty:
                self.refresh_guide_disc()
            frames, delays = build_guide_frames(
                self.guide_disc, seconds, size=side, bg=bg)
        if not frames:
            QMessageBox.warning(self, "导出失败", "没有可导出的帧。")
            return
        out_dir = self.guide_out.text().strip() or default_output_dir()
        os.makedirs(out_dir, exist_ok=True)
        title = re.sub(r'[<>:"/\\|?*]', "", self.guide_title.text().strip())
        stem = os.path.splitext(os.path.basename(self.guide_source_path))[0] or "guide"
        base = (title or stem) + f"_{side}"
        path = unique_path(os.path.join(out_dir, base + ".gif"))
        try:
            save_guide_gif(frames, delays, path,
                           transparent=self.guide_bg_transparent,
                           steam_suffix=not self._is_plain_template())
        except Exception as e:
            QMessageBox.critical(self, "导出失败", describe(e))
            return
        self.guide_status.setText("已导出：" + path)
        from wj5666619.common import export_history
        export_history.record("GIF", base, path)
        if os.path.getsize(path) < 2 * 1024 * 1024:
            self._set_guide_upload_gif(path, (side, side), len(frames))
        tail = " · 透明底" if self.guide_bg_transparent else ""
        if self.guide_bg_transparent and not self._is_plain_template():
            tail += " / 末字节 21"
        self.guide_log_append(f"已导出 {side}×{side} GIF：{path}（{len(frames)} 帧）{tail}")
        QMessageBox.information(self, "导出完成", f"已导出 {side}×{side} GIF：\n{path}{tail}")

    def choose_guide_gif(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择处理好的 GIF", "", "GIF 文件 (*.gif)")
        if path:
            self.load_guide_upload_gif(path)

    def load_guide_upload_gif(self, path):
        # 大小限制：指南上传单文件须 小于 2 MB。
        if os.path.getsize(path) >= 2 * 1024 * 1024:
            QMessageBox.warning(
                self, "文件过大",
                "单个文件须小于 2 MB。请先用「压缩/转换 GIF」压缩文件。")
            return
        try:
            size, frames = gif_size_frames_safe(path)
        except Exception as e:
            QMessageBox.critical(self, "打不开 GIF", describe(e))
            return
        if size[0] != size[1] or not (64 <= size[0] <= 1024):
            QMessageBox.warning(
                self, "尺寸不对",
                f"指南需要正方形 A×A 的 GIF，当前是 {size[0]}×{size[1]}。\n"
                "可到【作图坊】导出正方形 GIF 后再选择。")
            return
        self._set_guide_upload_gif(path, size, frames)
        return True

    def _set_guide_upload_gif(self, path, size, frames):
        self.guide_gif_path = path
        self.guide_gif_label.setText(
            f"{os.path.basename(path)}\n{size[0]}×{size[1]} · {frames} 帧")
        self.guide_log_append(f"待上传 GIF：{path}（{frames} 帧）")

    def do_guide_upload(self):
        """上传指南：校验预设内容后启动 GuideUploadWorker。"""
        if self.guide_upload_worker is not None and self.guide_upload_worker.isRunning():
            return
        if not self.guide_gif_path or not os.path.exists(self.guide_gif_path):
            QMessageBox.warning(self, "还没选 GIF", "请先点【选择图片】，选中处理好的正方形 GIF。")
            return
        if os.path.getsize(self.guide_gif_path) >= 2 * 1024 * 1024:
            QMessageBox.warning(
                self, "文件过大",
                "单个文件须小于 2 MB。请先用「压缩/转换 GIF」压缩文件。")
            return
        title = self.guide_title.text().strip()
        if not title:
            QMessageBox.warning(self, "还没填标题", "请先在右侧填入指南标题。")
            return
        description = self.guide_desc.toPlainText()
        if not description.strip():
            QMessageBox.warning(self, "还没填描述", "请先在右侧填入「描述你的指南」。")
            return

        # 上传透明背景：复制一份临时 GIF，把末字节写成 0x21，绝不改用户原文件。
        # worker 结束（含取消/失败）后在 finally 里清理这个临时文件。
        upload_path = self.guide_gif_path
        temp_path = ""
        if self.guide_upload_alpha:
            import shutil
            import tempfile
            fd, temp_path = tempfile.mkstemp(prefix="steam_guide_alpha_", suffix=".gif")
            os.close(fd)
            shutil.copyfile(self.guide_gif_path, temp_path)
            quint_apply_steam_suffix(temp_path)
            upload_path = temp_path
            self.guide_log_append(
                "已生成临时上传副本（末字节 0x21）：" + os.path.basename(temp_path))

        self.guide_last_url = ""
        self.guide_upload_worker = GuideUploadWorker(
            self.upload_browser.currentText(), title, description,
            upload_path, temp_path=temp_path)
        self.guide_upload_worker.log_sig.connect(self.guide_log_append)
        self.guide_upload_worker.progress_sig.connect(self._on_guide_upload_progress)
        self.guide_upload_worker.url_sig.connect(self._on_guide_upload_url)
        self.guide_upload_worker.done_sig.connect(self._on_guide_upload_done)
        self.guide_upload_worker.finished.connect(self._on_guide_upload_finished)
        self.btn_guide_upload.setEnabled(False)
        self.btn_guide_cancel.setEnabled(True)
        self.guide_upload_status.setText("准备打开 Steam...")
        self.guide_log_append(
            f"开始上传指南：{title} · {os.path.basename(upload_path)}")
        self.guide_upload_worker.start()

    def cancel_guide_upload(self):
        w = self.guide_upload_worker
        if w is not None and w.isRunning():
            w.cancel()
            self.btn_guide_cancel.setEnabled(False)
            self.guide_log_append("正在取消指南上传...")

    def _on_guide_upload_progress(self, pct, msg):
        self.guide_upload_status.setText(f"{pct}% · {msg}")

    def _on_guide_upload_url(self, url):
        self.guide_last_url = url
        self.guide_log_append(f"指南链接：{url}")

    def _on_guide_upload_done(self, err):
        if err:
            if err == "已取消":
                self.guide_log_append("已取消指南上传。")
                self.guide_upload_status.setText("已取消")
            else:
                self.guide_log_append(f"指南上传失败：{err}")
                self.guide_upload_status.setText("上传失败")
                QMessageBox.warning(self, "指南上传失败", err)
        else:
            self.guide_upload_status.setText("发布完成")
            QMessageBox.information(
                self, "指南发布完成",
                "指南已成功发布到 Steam。\n\n" + (self.guide_last_url or ""))

    def _on_guide_upload_finished(self):
        self.guide_upload_worker = None
        self.btn_guide_upload.setEnabled(True)
        self.btn_guide_cancel.setEnabled(False)

    def guide_log_append(self, msg):
        self.guide_log.append(str(msg))

    def choose_guide_outdir(self):
        d = QFileDialog.getExistingDirectory(self, "选择指南 GIF 导出目录")
        if d:
            self.guide_out.setText(d)
            remember_output_dir(d)

    def open_guide_outdir(self):
        d = resolve_output_dir(self.guide_out.text())
        if not d:
            QMessageBox.warning(self, "打开目录", "输出目录不存在或已失效，请重新选择。")
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(d))

    def _active_view(self):
        """当前取景参数列表 [ox, oy, zoom]（可原地改）：旋转模板用全局那套，
        CD播放按选中的对象是封面还是唱片返回各自独立的列表。
        """
        if self._is_cd_template():
            return self.guide_disc_view if self.guide_edit_target == "disc" \
                else self.guide_cover_view
        return [self.guide_ox, self.guide_oy, self.guide_zoom]

    def _commit_view(self, view):
        """把 _active_view() 的改动写回对应存储。"""
        if self._is_cd_template():
            target = self.guide_disc_view if self.guide_edit_target == "disc" \
                else self.guide_cover_view
            target[:] = view
        else:
            self.guide_ox, self.guide_oy, self.guide_zoom = view

    def _sync_view_ui(self):
        """把当前取景参数同步到状态标签和缩放滑块。"""
        v = self._active_view()
        ox, oy, zoom = v[0], v[1], v[2]
        if hasattr(self, "guide_view_label"):
            who = ""
            if self._is_cd_template():
                who = "[" + ("唱片" if self.guide_edit_target == "disc" else "封面") + "] "
            self.guide_view_label.setText(
                who + f"水平 {self._pct(ox)} · 垂直 {self._pct(oy)} · 放大 {zoom:.1f}×")
        if hasattr(self, "guide_zoom_label"):
            self.guide_zoom_label.setText(f"{zoom:.1f}×")
        if hasattr(self, "guide_zoom_slider"):
            self.guide_zoom_slider.blockSignals(True)
            self.guide_zoom_slider.setValue(int(round(zoom * 100)))
            self.guide_zoom_slider.blockSignals(False)

    def choose_cd_label(self):
        """CD播放：上传唱片中心标签贴图；不传则默认用专辑封面图。"""
        path, _ = QFileDialog.getOpenFileName(
            self, "选择唱片中心贴图", "",
            "图片 (*.png *.jpg *.jpeg *.webp *.bmp *.gif);;所有文件 (*.*)")
        if not path:
            return
        try:
            im = Image.open(path)
            if getattr(im, "n_frames", 1) > 1:
                im.seek(0)
            im = im.convert("RGBA")
        except Exception as e:
            QMessageBox.critical(self, "打不开贴图", f"{path}\n{e}")
            return
        self.guide_cd_label = im
        self.guide_cd_label_path = path
        self.cd_label_status.setText(os.path.basename(path))
        self.guide_log_append(f"唱片贴图：{os.path.basename(path)}")
        # 换唱片图后其取景归位，并自动切到「唱片」对象方便立刻调整
        self.guide_disc_view = [0.0, 0.0, 1.0]
        self.guide_edit_target = "disc"
        self.guide_target_disc.setChecked(True)
        self._sync_view_ui()
        if self.guide_source is not None:
            self.rebuild_guide_preview()

    def _active_image(self):
        """当前取景对象对应的原图：CD播放按选中对象取封面/唱片图。"""
        if self._is_cd_template():
            if self.guide_edit_target == "disc":
                return self.guide_cd_label if self.guide_cd_label is not None \
                    else self.guide_source
            return self.guide_source
        return self.guide_source
