"""【已归档】把旧的单文件 steam_crop_app.py（现 _legacy.py，已删除）机械拆分为 neko/ 包。

归档原因：拆分在 1.0 之前完成，源文件 `_legacy.py` 已在开源首发版删除，**此脚本现在跑不了**。
保留它只为留存拆分规则（符号切片方式、SKIP_WRITE 手改保护名单），
想了解"当初怎么分的"看这里，想改代码请直接改 `neko/`。

原则：只搬代码，不改逻辑。符号按行序原样切片，import 由依赖自动推导。
若发现未分配或重复分配的符号，直接报错退出，不生成任何文件。
"""
import ast
import os
import sys
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "_legacy.py")

# 迁移完成后被手改过、不能再由本脚本生成的文件。
# 它们照常参与符号分配与"漏搬/重复搬"检查，只是不写盘 —— 否则重放一次就会把
# 改进回退掉（app/main.py 的 --selftest-env 分支、app/diagnostics.py 的环境自检段）。
SKIP_WRITE = {
    os.path.join("neko", "app", "main.py"),
    os.path.join("neko", "app", "diagnostics.py"),
    # 网络错误提示改造（common/net.py 已接入），重放时不能覆盖
    os.path.join("neko", "services", "fetch", "music.py"),
    os.path.join("neko", "jobs", "fetch_job.py"),
    # Nuitka 加固：打包器判定收口到 common/runtime.py，这四处都改成问它，
    # 已与 _legacy.py 的原始写法不同 —— 重放会把它改回 PyInstaller 专用写法
    # （Nuitka onefile 下 sys.executable 指向 %TEMP%，程序根会被判错）。
    os.path.join("neko", "common", "paths.py"),
    os.path.join("neko", "media", "ffmpeg", "locate.py"),
    os.path.join("neko", "app", "shell.py"),
    os.path.join("neko", "ui", "dialogs", "settings.py"),
}


def P(*parts):
    return os.path.join(ROOT, *parts)


# ---------------------------------------------------------------- 分组表
GROUPS = OrderedDict([
    ("neko/version.py", [
        "APP_VERSION", "APP_TITLE", "parse_version", "version_newer",
    ]),
    ("neko/common/paths.py", [
        "app_root_dir", "resource_path", "text_template_path", "settings_path",
        "update_config_path", "update_download_dir",
        "TEXT_TEMPLATE_REL", "UPDATE_CONFIG_REL", "UPDATE_DOWNLOAD_REL",
    ]),
    ("neko/common/proc.py", ["NW"]),
    ("neko/common/format.py", ["human_size", "fmt_time", "hex_rgb"]),
    ("neko/common/formats.py", [
        "STATIC_EXTS", "VIDEO_EXTS", "ALL_EXTS", "GIF_INPUT_EXTS", "QUINT_INPUT_EXTS",
    ]),
    ("neko/common/json_store.py", [
        "DEFAULT_TEXT_TEMPLATES", "load_text_templates", "save_text_templates",
    ]),
    ("neko/common/log.py", ["_crash_path", "_install_crash_handler"]),

    ("neko/media/geometry.py", [
        "QUINT_W", "QUINT_H", "QUINT_COUNT", "QUINT_GAP",
        "QUINT_SEG_W", "QUINT_DEFAULT_VIEW", "QUINT_MAX_BYTES", "QUINT_MAX_DURATION",
        "QUINT_ATTEMPTS", "FIXED_CFG", "SLICE_INFO",
        "quint_normalize_view", "quint_segments", "is_repeating", "source_size",
        "crop_box", "calc_specs",
    ]),
    ("neko/media/image/crop.py", ["crop_one"]),
    ("neko/media/image/quint.py", ["quint_stage_image", "quint_static_split"]),
    ("neko/media/image/gif.py", [
        "gif_size_frames_safe", "quint_apply_steam_suffix", "quint_verify",
        "gif_duration_seconds", "is_dynamic_file",
    ]),
    ("neko/media/image/sticker.py", [
        "StickerLayer", "load_sticker_frames", "make_sticker", "compose_stickers",
    ]),
    ("neko/media/image/guide.py", [
        "GUIDE_GIF_SIZE", "GUIDE_PREVIEW_SIZE", "GUIDE_FAST_SIZE",
        "GUIDE_PREVIEW_FRAME_CAP", "GUIDE_SS",
        "CD_COVER_RIGHT", "CD_DISC_CX", "CD_DISC_CY", "CD_DISC_R", "CD_DISC_DIAM",
        "make_guide_disc", "build_guide_frames", "cd_view_box", "cd_cover_fill",
        "cd_circle_mask", "_cd_play_prerender", "_cd_play_compose",
        "render_cd_play_still", "make_cd_play_frames", "save_guide_gif",
    ]),
    ("neko/media/ffmpeg/locate.py", ["ffmpeg_path"]),
    ("neko/media/ffmpeg/run.py", ["run_ffmpeg", "parse_progress"]),
    ("neko/media/ffmpeg/probe.py", ["probe_media", "extract_frame"]),
    ("neko/media/ffmpeg/args.py", ["build_video_args", "build_gif_args"]),
    ("neko/media/ffmpeg/quint_args.py", ["quint_filter_graph", "quint_build_args"]),

    ("neko/updater/manifest.py", [
        "UPDATE_URL_PLACEHOLDER", "load_update_config", "update_config_ready",
    ]),
    ("neko/updater/script.py", ["write_updater_script", "launch_updater"]),
    ("neko/updater/download.py", ["file_md5"]),

    ("neko/services/workshop/constants.py", [
        "WORKSHOP_URL", "CHAT_WORKSHOP_URL", "CHAT_UPLOADER_ID",
        "STEAM_GIF_EXTENSION_ID", "UPLOAD_EXTS",
    ]),
    ("neko/services/workshop/uploaders.py", ["UploadWorker", "GuideUploadWorker"]),
    ("neko/services/fetch/urls.py", ["normalize_bg_url"]),
    ("neko/services/fetch/music.py", ["resolve_netease_cover", "resolve_qqmusic_cover"]),

    ("neko/jobs/crop_job.py", ["CropWorker"]),
    ("neko/jobs/gif_job.py", ["GifWorker"]),
    ("neko/jobs/quint_job.py", ["QuintWorker"]),
    ("neko/jobs/fetch_job.py", ["FetchWorker"]),
    ("neko/jobs/guide_job.py", ["GuideFramesWorker"]),
    ("neko/jobs/update_jobs.py", ["UpdateCheckWorker", "UpdateDownloadWorker"]),
    ("neko/jobs/preview_jobs.py", [
        "PreviewFramesWorker", "ThumbWorker", "SeekFrameWorker",
    ]),
    ("neko/jobs/player.py", ["PreviewPlayer"]),

    ("neko/ui/paths.py", ["default_output_dir"]),
    ("neko/ui/theme/palette.py", ["THEMES", "DEFAULT_THEME", "THEME_REMAP"]),
    ("neko/ui/theme/apply.py", [
        "CURRENT_THEME", "theme_color", "build_global_qss", "_recolor_style",
        "apply_theme", "load_theme_pref", "save_theme_pref",
    ]),
    ("neko/ui/widgets/timeline.py", ["TimelineWidget"]),
    ("neko/ui/widgets/preview.py", ["PreviewWidget"]),
    ("neko/ui/widgets/quint_preview.py", ["QuintPreviewWidget"]),
    ("neko/ui/widgets/layer_delegate.py", ["LayerItemDelegate"]),
    ("neko/ui/widgets/guide_preview.py", ["GuidePreview"]),
    ("neko/ui/dialogs/settings.py", ["SettingsDialog"]),
    ("neko/ui/dialogs/text_templates.py", ["TextTemplateDialog"]),

    ("neko/app/context.py", []),
    ("neko/app/diagnostics.py", ["_selftest_selenium"]),
    ("neko/app/main.py", ["_load_qt_chinese", "main"]),
])

# MainWindow 的方法按职责拆进 6 个 mixin
SHELL = [
    "__init__", "_startup_check_update", "_on_startup_update_info", "_run_auto_update",
    "_confirm_update", "_build_ui", "open_settings", "open_fancy_fonts",
    "open_text_templates", "_pct", "switch_mode", "closeEvent", "log",
    "dragEnterEvent", "dragMoveEvent", "dropEvent", "cancel_worker",
]
CROP = [
    "_build_crop_page", "choose_file", "_on_full_view_clicked", "load_image",
    "_on_preview_selected", "eventFilter", "choose_outdir", "_on_out_changed",
    "choose_stickers", "_on_stickers_changed", "_refresh_sticker_list",
    "_on_sticker_row", "_on_layer_rows_moved", "_layer_row_at",
    "_delete_sticker_by_layer", "_on_layer_context_menu", "_delete_sticker",
    "_clear_stickers", "do_crop", "on_crop_progress", "on_crop_done",
]
QUINT = [
    "_build_quint_page", "quint_log_append", "choose_quint_file",
    "choose_quint_outdir", "reset_quint_view", "load_quint_source",
    "do_quint", "on_quint_progress", "on_quint_done",
    "_update_view_labels", "_on_view_slider", "_on_preview_view",
    "_seg_active", "_update_seg_label", "_on_in_changed", "_on_seg_play_stopped",
    "mark_in", "mark_out", "seek_preview", "_do_seek", "_on_seek_frame",
    "play_selection", "stop_selection", "_start_thumbs", "_on_thumbs",
]
GIF = [
    "_build_gif_page", "gif_log_append", "choose_gif_file", "choose_gif_outdir",
    "load_gif_source", "do_gif", "on_gif_progress", "on_gif_done",
]
FETCH = [
    "_build_fetch_page", "_sync_bg_color_button", "fetch_log_append",
    "choose_fetch_outdir", "do_fetch", "_on_fetch_progress", "_on_fetch_done",
    "cancel_fetch",
]
UPLOAD = [
    "_build_upload_page", "enter_upload_mode", "back_to_upload_choice",
    "enter_guide_page", "upload_log_append", "_refresh_upload_list",
    "add_upload_files", "choose_upload_files", "remove_upload_file",
    "clear_upload_files", "do_upload", "cancel_upload", "_on_upload_progress",
    "_on_upload_done", "_on_upload_finished",
]
GUIDE = [
    "_is_cd_template", "_guide_bg", "choose_guide_bg_color",
    "on_guide_bg_changed", "on_guide_upload_alpha_changed",
    "on_guide_template_changed", "on_guide_target_changed", "load_guide_source",
    "choose_guide_source", "on_guide_speed_changed", "apply_guide_speed",
    "refresh_guide_disc", "_update_guide_view_label", "_guide_move_limit",
    "on_guide_pan", "on_guide_wheel_zoom", "on_guide_zoom_slider",
    "_preview_guide_fast", "_preview_guide_fast_now", "_rebuild_guide_hd",
    "on_guide_drag_finished", "reset_guide_view", "rebuild_guide_preview",
    "_on_guide_frames_ready", "_cleanup_guide_worker", "export_guide_gif",
    "choose_guide_gif", "do_guide_upload", "cancel_guide_upload",
    "_on_guide_upload_progress", "_on_guide_upload_url", "_on_guide_upload_done",
    "_on_guide_upload_finished", "guide_log_append", "choose_guide_outdir",
    "_active_view", "_commit_view", "_sync_view_ui", "choose_cd_label",
    "_active_image",
]

MIXINS = OrderedDict([
    ("neko/app/shell.py", ("ShellMixin", SHELL)),
    ("neko/ui/pages/crop_page.py", ("CropPageMixin", CROP)),
    ("neko/ui/pages/quint_page.py", ("QuintPageMixin", QUINT)),
    ("neko/ui/pages/gif_page.py", ("GifPageMixin", GIF)),
    ("neko/ui/pages/fetch_page.py", ("FetchPageMixin", FETCH)),
    ("neko/ui/pages/upload_page.py", ("UploadPageMixin", UPLOAD)),
    ("neko/ui/pages/guide_page.py", ("GuidePageMixin", GUIDE)),
])

# ---------------------------------------------------------------- 模块说明
DOCS = {
    "neko/version.py": ("版本号与版本比较的唯一来源。", "不做更新下载、不弹窗。", "全部模块"),
    "neko/common/paths.py": ("全项目唯一的路径解析。", "不创建目录、不读写文件。", "全部模块"),
    "neko/common/proc.py": ("子进程启动标志。", "不负责具体命令构造。", "media.ffmpeg、services"),
    "neko/common/format.py": ("纯格式化：体积、时长、颜色。", "不涉及任何 Qt。", "界面与日志"),
    "neko/common/formats.py": ("输入文件扩展名白名单。", "不做实际探测。", "界面、jobs"),
    "neko/common/json_store.py": ("文字模板的持久化。", "不负责主题偏好（见 ui.theme）。", "ui.dialogs、app"),
    "neko/common/log.py": ("崩溃日志落盘。", "不做日志聚合或上传。", "app.main"),
    "neko/media/geometry.py": ("五等分/裁切规格与取景的唯一数学源：零第三方依赖。", "不画像素、不调 ffmpeg。", "media.image、media.ffmpeg"),
    "neko/media/image/crop.py": ("按规格静态裁切。", "不构造 ffmpeg 参数。", "jobs.crop_job"),
    "neko/media/image/quint.py": ("五等分的 Pillow 路径：贴舞台与静态切段。", "不生成 ffmpeg 滤镜。", "jobs.quint_job"),
    "neko/media/image/gif.py": ("GIF 元数据、Steam 末字节约定与产物校验。", "不做视频转码。", "media.image.guide、jobs"),
    "neko/media/image/sticker.py": ("贴图图层与按时间合成。", "不涉及舞台取景。", "jobs.crop_job、ui.widgets"),
    "neko/media/image/guide.py": ("上传指南的唱片/CD 动画与 GIF 保存。", "不负责上传。", "jobs.guide_job、ui.pages.upload_page"),
    "neko/media/ffmpeg/locate.py": ("ffmpeg 可执行文件定位。", "不执行转码。", "media.ffmpeg.run、probe"),
    "neko/media/ffmpeg/run.py": ("带进度、可取消的 ffmpeg 执行。", "不构造参数。", "jobs"),
    "neko/media/ffmpeg/probe.py": ("媒体探测与单帧抽取。", "不做批量抽帧编排。", "jobs、ui.widgets"),
    "neko/media/ffmpeg/args.py": ("裁切与转 GIF 的参数构造。", "不推导取景数学（见 geometry）。", "jobs"),
    "neko/media/ffmpeg/quint_args.py": ("一次编码切五段的 filter_complex。", "不实现取景变换（只消费 geometry）。", "jobs.quint_job"),
    "neko/updater/manifest.py": ("更新清单的读取与就绪判断。", "不执行替换。", "app.shell、ui.dialogs"),
    "neko/updater/script.py": ("bat 更新脚本生成与启动。", "不下载新版。", "app.shell"),
    "neko/updater/download.py": ("新版下载校验所需的文件摘要。", "不进行网络请求。", "jobs.update_jobs"),
    "neko/services/workshop/constants.py": ("创意工坊上传承约常数。", "不含流程逻辑。", "services.workshop.uploaders"),
    "neko/services/workshop/uploaders.py": ("Selenium 上传流程（作品/工坊/指南）。", "不感知界面；暂为 QThread，属待改造技术债。", "app.diagnostics、UI"),
    "neko/services/fetch/urls.py": ("背景素材链接归一化。", "不下载。", "ui.pages.fetch_page"),
    "neko/services/fetch/music.py": ("网易云/QQ 音乐封面解析。", "不下载。", "ui.pages.fetch_page"),
    "neko/jobs/crop_job.py": ("背景裁切任务线程。", "不含裁切算法。", "ui.pages.crop_page"),
    "neko/jobs/gif_job.py": ("GIF 压缩任务线程。", "不含编码参数构造。", "ui.pages.gif_page"),
    "neko/jobs/quint_job.py": ("五等分任务线程。", "不含取景与滤镜数学。", "ui.pages.quint_page"),
    "neko/jobs/fetch_job.py": ("素材抓取任务线程。", "不含链接解析。", "ui.pages.fetch_page"),
    "neko/jobs/guide_job.py": ("指南 GIF 预览帧生成线程。", "不保存成品。", "ui.pages.upload_page"),
    "neko/jobs/update_jobs.py": ("更新检查与下载线程。", "不执行替换。", "app.shell"),
    "neko/jobs/preview_jobs.py": ("抽帧、缩略图、单帧定位三个预览任务。", "不做播放。", "ui.widgets"),
    "neko/jobs/player.py": ("预览播放器（QTimer 驱动）。", "不是线程。", "ui.widgets.timeline"),
    "neko/ui/paths.py": ("界面用的默认输出目录。", "不做路径拼接（见 common.paths）。", "ui.pages"),
    "neko/ui/theme/palette.py": ("主题配色表与语义映射（纯数据）。", "不含应用逻辑。", "ui.theme.apply"),
    "neko/ui/theme/apply.py": ("主题应用与 QSS 生成；CURRENT_THEME 的唯一持有者。", "不定义配色数据。", "全部界面"),
    "neko/ui/widgets/timeline.py": ("缩略图时间轨道：入出点、播放头、刻度。", "不做裁剪或解码。", "ui.pages"),
    "neko/ui/widgets/preview.py": ("背景遮罩预览与坐标换算。", "不负责实际切割。", "ui.pages.crop_page"),
    "neko/ui/widgets/quint_preview.py": ("五等分取景预览。", "不生成产物。", "ui.pages.quint_page"),
    "neko/ui/widgets/layer_delegate.py": ("图层列表行委托。", "不管数据。", "ui.pages.crop_page"),
    "neko/ui/widgets/guide_preview.py": ("指南 GIF 播放预览。", "不生成帧。", "ui.pages.upload_page"),
    "neko/ui/dialogs/settings.py": ("设置对话框。", "不改业务数据。", "app.shell"),
    "neko/ui/dialogs/text_templates.py": ("预设文字模板管理。", "不碰上传。", "app.shell"),
    "neko/app/context.py": ("跨页共享状态的容器。", "不持有控件或线程。", "app.shell、ui.pages"),
    "neko/app/diagnostics.py": ("--selftest 的打包环境自检。", "不做运行时监控。", "app.main"),
    "neko/app/main.py": ("进程入口。", "不含界面与业务。", "steam_crop_app.py"),
    "neko/app/shell.py": ("主窗口壳：导航、拖放路由、关窗，以及 MainWindow 组装。", "不实现各页面的具体逻辑。", "入口"),
}

PAGE_DOC = {
    "neko/ui/pages/crop_page.py": ("CropPageMixin", "背景切割页", "sticker、时间轴以外的通用控件"),
    "neko/ui/pages/quint_page.py": ("QuintPageMixin", "五等分页", "不生成产物，产物交给 jobs"),
    "neko/ui/pages/gif_page.py": ("GifPageMixin", "压缩/转换页", "不构造 ffmpeg 参数"),
    "neko/ui/pages/fetch_page.py": ("FetchPageMixin", "获取背景页", "不解析链接，解析在 services.fetch"),
    "neko/ui/pages/upload_page.py": ("UploadPageMixin", "上传文件列表页", "不实现指南动画与 selenium 流程"),
    "neko/ui/pages/guide_page.py": ("GuidePageMixin", "上传指南页（唱片动画与发布）", "不实现 selenium 点击流程"),
}


def slice_nodes(tree, lines):
    """返回 [(names, source_text, node)]，source 含前导注释。支持 a, b = 1, 2。"""
    out = []
    prev_end = 0
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            prev_end = max(prev_end, node.end_lineno)
            continue
        names = []
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names = [node.name]
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    names.append(t.id)
                elif isinstance(t, ast.Tuple):
                    names.extend(e.id for e in t.elts if isinstance(e, ast.Name))
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names = [node.target.id]
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            prev_end = max(prev_end, node.end_lineno)
            continue

        if not names:
            prev_end = max(prev_end, node.end_lineno)
            continue

        start = node.lineno
        if getattr(node, "decorator_list", None):
            start = min(d.lineno for d in node.decorator_list)
        start = min(start, prev_end + 1)
        text = "\n".join(lines[start - 1:node.end_lineno])
        out.append((names, text, node))
        prev_end = max(prev_end, node.end_lineno)
    return out


def main():
    with open(SRC, encoding="utf-8") as f:
        src = f.read()
    lines = src.splitlines()
    tree = ast.parse(src)

    symbols = slice_nodes(tree, lines)

    # MainWindow 的方法不在顶层，单独提取（保留方法间的前导注释）
    mw = next(node for names, _, node in symbols if "MainWindow" in names)
    mw_syms = []
    prev_end = mw.lineno
    for node in mw.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            start = node.lineno
            if node.decorator_list:
                start = min(d.lineno for d in node.decorator_list)
            s = min(start, prev_end + 1)
            text = "\n".join(lines[s - 1:node.end_lineno]).strip("\n")
            mw_syms.append(([node.name], text, node))
        prev_end = max(prev_end, node.end_lineno)

    by_name = {}
    for names, text, node in symbols + mw_syms:
        for name in names:
            if name in by_name:
                sys.exit(f"!! 重复符号 {name}")
            by_name[name] = (text, node)

    # 符号 -> 模块
    owner = {}
    for mod, names in GROUPS.items():
        for n in names:
            if n in owner:
                sys.exit(f"!! {n} 同时分配给 {owner[n]} 和 {mod}")
            owner[n] = mod
    for mod, (cls, names) in MIXINS.items():
        for n in names:
            if n in owner:
                sys.exit(f"!! 方法 {n} 同时分配给 {owner[n]} 和 {mod}")
            owner[n] = mod

    # 同一行定义的多个常量必须落在同一模块，否则切片会只被搬走一次
    for names, text, node in symbols:
        mods = {owner[n] for n in names if n in owner}
        if len(mods) > 1:
            sys.exit(f"!! 同一语句的符号被分到多个模块: {names} -> {mods}")

    # 未分配的顶层符号（MainWindow 由 mixin 组装，不单独搬运）
    missing = [n for names, _, _ in symbols for n in names
               if n not in owner and n != "MainWindow"]
    if missing:
        sys.exit(f"!! 未分配: {sorted(set(missing))}")

    # MainWindow 方法是否全部覆盖
    mw_methods = [n.name for n in mw.body
                  if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    # 类体内不允许有非方法成员，否则组装时会静默丢失
    non_method = [type(n).__name__ for n in mw.body
                  if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                  and not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant))]
    if non_method:
        sys.exit(f"!! MainWindow 含非方法成员，需人工处理: {non_method}")
    assigned_mw = set()
    for mod, (cls, names) in MIXINS.items():
        assigned_mw |= set(names)
    lost = [m for m in mw_methods if m not in assigned_mw]
    if lost:
        sys.exit(f"!! MainWindow 方法未分配: {lost}")
    extra = [m for m in assigned_mw if m not in mw_methods]
    if extra:
        sys.exit(f"!! 分配了不存在的 MainWindow 方法: {extra}")

    # 原始 import: name -> 语句
    imp_provider = {}
    for node in tree.body:
        if isinstance(node, ast.Import):
            for a in node.names:
                key = a.asname or a.name.split(".")[0]
                stmt = f"import {a.name}" + (f" as {a.asname}" if a.asname else "")
                imp_provider.setdefault(key, stmt)
        elif isinstance(node, ast.ImportFrom):
            for a in node.names:
                key = a.asname or a.name
                stmt = f"from {node.module} import {a.name}" + (
                    f" as {a.asname}" if a.asname else "")
                imp_provider.setdefault(key, stmt)

    # 每个符号的依赖：按语句算一次，再分发给该语句定义的所有名字
    deps = {}
    for names, text, node in symbols + mw_syms:
        used = set()
        for sub in ast.walk(node):
            if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Load):
                used.add(sub.id)
        for name in names:
            deps[name] = used - set(names)

    project = {n: m.replace("\\", "/").replace("/", ".")[:-3] for n, m in owner.items()}

    # 生成
    written = []
    for mod, names in GROUPS.items():
        members, seen = [], set()
        for n in names:
            if n not in by_name:
                continue
            text, node = by_name[n]
            if id(node) in seen:
                continue
            seen.add(id(node))
            members.append((n, text, node))
        members.sort(key=lambda kv: kv[2].lineno)
        used = set()
        for n in names:
            used |= deps.get(n, set())
        used -= set(names)
        body = gen_imports(used, project, imp_provider)
        chunks = [t for _, t, _ in members]
        code = f'"""{mod_desc(mod)}"""\n\n{body}\n\n' + "\n\n\n".join(chunks) + "\n"
        write(P(mod), code)
        written.append(mod)

    for mod, (cls, names) in MIXINS.items():
        used = set()
        for n in names:
            used |= deps.get(n, set())
        used -= set(names)
        body = gen_imports(used, project, imp_provider)
        desc = PAGE_DOC.get(mod, (cls, "主窗口壳", ""))
        chunks = [by_name[n][0] for n in names if n in by_name]
        head = f'class {cls}:\n    """{desc[1]}。\n\n    不负责：{desc[2]}\n    """'
        code = f'"""{mod_desc(mod)}"""\n\n{body}\n\n\n{head}\n\n' + "\n\n".join(chunks) + "\n"
        write(P(mod), code)
        written.append(mod)

    # MainWindow 组装
    write(P("neko/app/shell.py"), build_shell(P("neko/app/shell.py")))
    # main.py / diagnostics.py / paths.py 已是手写维护（见 SKIP_WRITE），
    # 不再后处理 —— finalize_paths 只能跑一次，跑第二次会因片段已不存在而退出。

    # __init__.py
    for d in ["neko", "neko/common", "neko/media", "neko/media/image", "neko/media/ffmpeg",
              "neko/updater", "neko/services", "neko/services/workshop",
              "neko/services/fetch", "neko/jobs", "neko/ui", "neko/ui/theme",
              "neko/ui/widgets", "neko/ui/pages", "neko/ui/dialogs", "neko/app"]:
        write(P(d, "__init__.py"), f'"""{d.replace("/", ".")} 包。"""\n')

    # 入口薄壳
    write(P("steam_crop_app.py"),
          '"""SteamNeko 入口薄壳：保持原文件名，供 PyInstaller 与用户快捷方式使用。"""\n\n'
          "import sys\n\n"
          "from neko.app.main import main\n\n"
          'if __name__ == "__main__":\n'
          "    sys.exit(main() or 0)\n")

    print(f"生成 {len(written) + 17} 个文件")
    for w in written:
        print("  ", w)


def mod_desc(mod):
    d = DOCS.get(mod)
    if not d:
        return mod
    return f"{d[0]}\n\n不负责：{d[1]}\n调用方：{d[2]}"


def gen_imports(used, project, provider):
    std, third, proj = [], [], []
    seen = set()
    for name in sorted(used):
        if name in project:
            line = f"from {project[name]} import {name}"
            if line not in seen:
                proj.append(line)
                seen.add(line)
        elif name in provider:
            line = provider[name]
            if line in seen:
                continue
            seen.add(line)
            root = line.split()[1].split(".")[0]
            if root in ("os", "sys", "re", "json", "math", "time", "io", "shutil",
                        "subprocess", "tempfile", "hashlib", "faulthandler",
                        "traceback", "urllib", "pathlib", "zipfile", "datetime"):
                std.append(line)
            else:
                third.append(line)
    blocks = []
    if std:
        blocks.append("\n".join(sorted(std)))
    if third:
        blocks.append("\n".join(sorted(third)))
    if proj:
        blocks.append("\n".join(sorted(proj)))
    return "\n\n".join(blocks) if blocks else ""


def build_shell(path):
    """在已生成的 ShellMixin 之上追加 MainWindow 组装类。"""
    with open(path, encoding="utf-8") as f:
        existing = f.read().rstrip() + "\n"

    cls_imports = ["from PySide6.QtWidgets import QMainWindow"]
    for mod in ["neko/ui/pages/crop_page.py", "neko/ui/pages/quint_page.py",
                "neko/ui/pages/gif_page.py", "neko/ui/pages/fetch_page.py",
                "neko/ui/pages/upload_page.py", "neko/ui/pages/guide_page.py"]:
        cls, _ = MIXINS[mod]
        cls_imports.append(f"from {mod[:-3].replace('/', '.')} import {cls}")

    idx = existing.find("class ShellMixin")
    if idx < 0:
        sys.exit("!! shell.py 中未找到 ShellMixin 定义")
    head = existing[:idx].rstrip() + "\n\n" + "\n".join(cls_imports) + "\n\n\n"
    tail = existing[idx:]

    bases = ("ShellMixin, CropPageMixin, QuintPageMixin, GifPageMixin, "
             "FetchPageMixin, UploadPageMixin, GuidePageMixin, QMainWindow")
    mw = (f"class MainWindow({bases}):\n"
          '    """主窗口：方法按页面拆分到 ui/pages/*_page.py 的 mixin 中，\n'
          '    本类只把它们组合成一个可实例化的窗口。\n\n'
          '    不负责：各页面的具体逻辑（见对应 mixin）。\n'
          '    调用方：app.main\n'
          '    """\n')
    return head + tail + "\n\n" + mw


def finalize_paths(path):
    """paths.py 后处理：程序根判定改为向上找项目标记，不再依赖目录名。"""
    with open(path, encoding="utf-8") as f:
        code = f.read()

    old = ('    """程序根目录：打包后是 exe 所在目录，开发时是项目根目录（neko 包的父目录）。"""\n'
           '    if getattr(sys, "frozen", False):\n'
           '        return os.path.dirname(sys.executable)\n'
           '    # 开发态：本文件在 <项目根>/neko/core.py，往上跳一级才是项目根\n'
           '    here = os.path.dirname(os.path.abspath(__file__))\n'
           '    return os.path.dirname(here) if os.path.basename(here) == "neko" else here\n')

    new = ('    """程序根目录：打包后是 exe 所在目录，开发时是项目根目录（含 neko/ 与入口脚本）。\n'
           '\n'
           '    开发态判定不能依赖"本文件所在目录叫什么"：拆分后本文件位于 neko/common/，\n'
           '    按目录名判断会把 neko/common 当成程序根，data/ 与配置文件全写错位置，\n'
           '    而且打包态走 sys.frozen 分支不受影响，这个错误只在开发时出现，更难发现。\n'
           '    改为向上寻找项目标记，并支持 STEAMNEKO_ROOT 环境变量覆盖（便携版/测试用）。\n'
           '    """\n'
           '    if getattr(sys, "frozen", False):\n'
           '        return os.path.dirname(sys.executable)\n'
           '\n'
           '    override = os.environ.get("STEAMNEKO_ROOT")\n'
           '    if override and os.path.isdir(override):\n'
           '        return os.path.abspath(override)\n'
           '\n'
           '    here = os.path.dirname(os.path.abspath(__file__))\n'
           '    cur = here\n'
           '    for _ in range(6):\n'
           '        if os.path.isdir(os.path.join(cur, "neko")) and (\n'
           '                os.path.exists(os.path.join(cur, "steam_crop_app.py"))\n'
           '                or os.path.exists(os.path.join(cur, "steamneko.spec"))):\n'
           '            return cur\n'
           '        parent = os.path.dirname(cur)\n'
           '        if parent == cur:\n'
           '            break\n'
           '        cur = parent\n'
           '    # 兜底：旧布局（单文件与 data/ 同级）\n'
           '    return here\n')

    if old not in code:
        sys.exit("!! finalize_paths: 未匹配到 app_root_dir 片段")
    write(path, code.replace(old, new))


def write(path, code):
    rel = os.path.relpath(path, ROOT)
    if os.path.normcase(rel) in {os.path.normcase(p) for p in SKIP_WRITE}:
        print("  skip  %s（迁移后手改过，保留现状）" % rel)
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(code)


if __name__ == "__main__":
    main()
