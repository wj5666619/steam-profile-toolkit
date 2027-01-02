# AGENTS.md — 代码地图

wj5666619：Windows 桌面工具（PySide6 + Pillow + ffmpeg），把 Steam 个人资料背景做成可上传的素材。
发布形态：**单文件 exe + 同级 `data/` 目录**，支持用户自更新。

只读这一份就能定位到该改哪里。

---

## 层顺序（箭头只能向下）

```
app → ui (theme) → jobs → services → updater / media (geometry → image | ffmpeg) → common
```

| 层 | 目录 | 允许依赖 |
|---|---|---|
| L6 装配 | `wj5666619/app/` | 全部 |
| L5 界面 | `wj5666619/ui/`（含 `ui/theme/`） | L4 及以下 |
| L4 任务 | `wj5666619/jobs/` | L3 及以下 |
| L3 服务 | `wj5666619/services/`（`workshop/`、`fetch/`） | L1、L0 |
| L2 更新 | `wj5666619/updater/` | L0 |
| L1 媒体 | `wj5666619/media/` | L0 |
| L0 通用 | `wj5666619/common/` | 无 |

`media/` 内部：`geometry.py` 在底下，`image/` 与 `ffmpeg/` 在它上面，**两者互不 import**。

---

## 八条硬规则

1. **`common/` `media/` `updater/` `services/` 里不许出现 `PySide6`。** 例外只有 `ui/theme/`。
2. **`media/image/` 与 `media/ffmpeg/` 不许互相 import。** 共享的数学只能进 `media/geometry.py`。这是"预览等于输出"的唯一保证。
3. **页面之间不许互相 import**，也不许通过 `parent()` 摸别人的控件。跨页只走 `AppContext` 或信号。
4. **`jobs/` 不碰控件**：只发信号，不读输入框、不弹对话框。
5. **路径一律走 `common/paths.py`。** 内置资源用 `bundled()`，`data/` 下资源用 `external()`。判定"是否打包"、取"真实 exe 路径"一律走 `common/runtime.py` —— 它是全项目**唯一**允许出现 `sys.frozen` / `_MEIPASS` / `sys.executable` 的文件。
6. **不许新建 `utils.py` / `helpers.py` / `common.py` 这类单文件垃圾抽屉。** `common/` 是目录，下辖多个有明确职责的模块，不受此限；判据是"能不能一句话说清这个文件的职责"。
7. **模块级可变状态只能通过函数读，不许 `from x import 变量`。** `from wj5666619.ui.theme.apply import CURRENT_THEME` 拿到的是导入那一刻的快照，`apply_theme` 的 `global` 改不到它——设置对话框每次 `showEvent` 都用旧副本重新 apply，表现为「换个主题、再点设置就跳回经典 Steam」。写 `current_theme()` 这类访问函数。同理适用于 `load_update_config()` 之类的"当前值"。
8. **更新流程必须按下载物类型分流。** 清单里有 `kind: "inno"` 或 `is_inno_setup()` 嗅到安装包，只能走 `launch_installer()` 静默安装；**绝不能**用 `launch_updater()` 把安装包改名顶替主程序 exe（1.0 就是这么死的，见 CHANGELOG v3.8）。另外，等进程退出要等**同名 exe 全部消失**再空等 2 秒：PyInstaller 单文件模式的引导进程比 Python 进程晚退，攥着 exe 句柄的是它，只查 PID 必然 copy 失败。

另外四条容易踩的：

- 主题色用 `theme.color("accent")` 函数取，**不要** `from wj5666619.ui.theme import CURRENT_THEME`（会把值冻住）。
- `app/main.py` 顶部不许 import 任何 Qt 模块 —— 崩溃钩子必须先于 PySide6 加载。
- `media/geometry.py` 不许 import Pillow、不许 import subprocess。它必须是纯算术，才能被 `image/` 和 `ffmpeg/` 同时消费、被 pytest 覆盖。
- **`ui/pages/*_page.py` 里是 `MainWindow` 的 mixin，不是独立窗口类。** 技术上讲 `self.<任何页的控件>` 都能访问（同一个实例），但新代码仍只许碰本页控件；跨页协作走 `AppContext` 或信号。方法归属错了不会导致运行错误，只影响可读性。

---

## 我要改 X，去哪个目录

| 想做的事 | 去哪 |
|---|---|
| 调裁切舞台、取景平移/缩放/旋转的**数学** | `media/geometry.py`（`View`、`normalize_view`、`stage_rect`）— **唯一数学源，改这里两边同时生效** |
| 改五等分段宽、黑缝、画布尺寸 | `media/geometry.py`（`quint_segments`、`QUINT_*`） |
| 改官方 cropBox 几何 / 四种切片参数 | `media/geometry.py`（`crop_box`、`calc_specs`） |
| 改静态裁切的实际出图 | `media/image/crop.py` |
| 改五等分贴舞台的 Pillow 实现 | `media/image/quint.py` |
| 改五等分一次编码切 5 路的 ffmpeg 参数 | `media/ffmpeg/quint_args.py` |
| 改上传指南的唱片/CD 动画 | `media/image/guide.py` |
| 改 GIF 颜色数 / 透明底 / Steam 末字节 | `media/image/gif.py` |
| 改贴图图层的合成 | `media/image/sticker.py` |
| 改 ffmpeg 定位顺序、进度解析 | `media/ffmpeg/locate.py`、`run.py` |
| 改媒体探测 / 抽帧 | `media/ffmpeg/probe.py` |
| 改裁切与转 GIF 的参数构造 | `media/ffmpeg/args.py` |
| 改主题配色 | `ui/theme/palettes.py` |
| 改全局 QSS / 局部样式重着色 | `ui/theme/qss.py`、`apply.py` |
| 改预览遮罩、坐标换算 | `ui/widgets/preview.py` |
| 改贴图拖拽/缩放/旋转手感 | `ui/widgets/sticker_editor.py` |
| 改时间轨道交互 | `ui/widgets/timeline.py` |
| 改某个页面的布局或按钮 | `ui/pages/<page>_page.py`（mixin） |
| 改页级状态字段 | 目前仍在各 mixin 的 `self.*`；规划中的落点是 `ui/state.py` |
| 改跨页共享（输出目录、主题、更新状态） | `ui/paths.py`、`ui/theme/apply.py`；`app/context.py` 待启用 |
| 改页面切换、拖放分发、关窗清理 | `app/shell.py` 的 `ShellMixin` |
| 改主窗口的继承与组装顺序 | `app/shell.py` 的 `class MainWindow(...)` 基类列表 |
| 改版本号 | `version.py`（**唯一来源**） |
| 改更新检查/下载/批处理替换 | `updater/` |
| 改服务端 `version.json` 字段 | `updater/manifest.py` |
| 改出网 UA / 超时 / 重试 / 下载 | 调用方自己改（`services/fetch/music.py`、`jobs/fetch_job.py`） |
| 改网络错误的文案、10061/超时判定、代理探测 | `common/net.py` 的 `describe()` |
| 改手动代理覆盖（偏好优先于系统/环境代理） | `common/net.py` 的 `proxies()`；偏好键 `manual_proxy` |
| 改开机自启开关 / 注册表 Run 项 | `common/autostart.py`（`is_enabled()`、`set_enabled()`） |
| 改自检跑哪些站点 | `app/diagnostics.py` 的 `NET_TARGETS` |
| 改取消语义 | 各 worker：QThread 子类用 `requestInterruption/isInterruptionRequested()`，普通 worker 用自带 `self._cancelled` + `cancel()`（`jobs/`、`services/workshop/uploaders.py`） |
| 改素材链接识别、网易云/QQ 封面解析 | `services/fetch/urls.py`、`music.py` |
| 改创意工坊上传流程 | `services/workshop/uploaders.py` 的 `_run_workshop_chat()` |
| 改艺术作品上传流程 | `services/workshop/uploaders.py` 的 `run()` 非 workshop 分支 |
| 改指南发布流程 | `services/workshop/uploaders.py` 的 `GuideUploadWorker` |
| 改浏览器/驱动加载 | `services/workshop/uploaders.py` 的 `_new_driver()` / `_find_local_driver()` |
| 改内置扩展（GIF Uploader） | `data/resource/extension/steam-gif-uploader/`，查找逻辑在 `_find_chat_extension_dir()` |
| 改设置窗口 | `ui/dialogs/settings.py` |
| 改崩溃日志、`--selftest*` | `common/log.py`、`app/diagnostics.py`、`app/main.py` |
| 改打包入口 / 排除模块 / 内置资源 | `scripts/build_nuitka.py`（Nuitka 路线）；PyInstaller spec 不在仓库 |

**打包时两条反向操作，别搞混**：`selenium.webdriver`、`websocket-client` 是动态 import，要进 `hiddenimports`；
`imageio_ffmpeg` 相反，必须进 `excludes` —— 它自带一份 100MB 的 ffmpeg，打进去会让 exe 从 67MB 变成 167MB，
而运行时永远优先用外置 `data/bin/ffmpeg.exe`，这份内嵌副本一次都不会被用到。
（同一份 ffmpeg，内置还是外置，差别就是每次自更新传输 67MB 还是 167MB。）

**一个判别口诀**：改"数字和公式"去 `geometry.py`；改"怎么画出来"去 `image/`；改"怎么编码"去 `ffmpeg/`；改"传什么都给定"去 `args.py`。

**网络异常只能经 `common/net.py` 的 `describe()` 转成文字。** 不要在业务代码里写
`if "10061" in str(e)` 这种判断 —— 同一个 `WinError 10061` 既可能是站点宕机，也可能是本机
代理端口没在监听，判定和文案必须只有一处。新增需要联网的流程时：UA 用 `UA_*` 常量，
失败时 `raise RuntimeError("…（" + describe(e) + "）") from e`（保留原始异常链，`--selftest-net` 才看得出根因）。

---

## 运行时目录（`data/`，不打包进 exe）

| 路径 | 性质 | 更新时 |
|---|---|---|
| `data/bin/ffmpeg.exe` | 程序资产（约 100MB，外置省流量） | 允许覆盖 |
| `data/resource/` | 图标、标题字体、浏览器驱动（可直接替换） | 允许覆盖 |
| `data/settings.json` | 用户数据：主题偏好、自动更新开关、默认输出目录等 | **永不覆盖** |
| `data/template/` | 用户数据：预设文字模板 | **永不覆盖** |
| `data/update.json` | 用户数据：更新源地址 | **永不覆盖** |
| `data/update/` | 新版下载暂存 | 用完即清 |

判断依据：能被程序重新生成的是资产，用户手工编辑过的是数据。加新文件时先想清楚属于哪边。

---

## 四个历史约束（拆代码前必读）

1. **`QImage` 必须 `.copy()`**：`QImage(bytes, ...)` 不拷贝数据，临时 `bytes` 被 GC 后悬空会崩在 `paintEvent`。v2.8 崩溃根因。`media/` 只产出 `bytes`，转 `QImage` 一律在 UI 侧做。
2. **视频缩略图必须一次顺序解码**，绝不能逐个 `-ss` seek：AV1/WebM 越往后越慢（实测 71 秒 vs 3.8 秒）。v2.7 根因。
3. **`QThread` 子类字段不能叫 `start` / `end`**：会覆盖 `QThread.start()`，线程根本不启动，表现为"永远卡在准备中"。v3.0 根因。边界对象统一用 `ClipRange(t_start, t_end)`。
4. **ffmpeg 输出侧的 `-t` 只对第一个 `-map` 生效**：多路输出要在 filter 层用 `trim` 截断，否则后几段帧数不一致。五等分必须靠 `quint_filter_graph` 内的 `trim` 保证。

## 打包

- 打包入口为 `wj5666619/app/main.py`（源码态 `python -m wj5666619.app.main` 直跑）。Nuitka 路线：`python scripts/build_nuitka.py`，产物 dist/nuitka/SteamCanvas.exe；PyInstaller spec 不在仓库。
- 安装包使用 installer/wj5666619.iss，从 dist/SteamCanvas.exe 取主程序。
- 本地构建：`build_release.py` 组装发布目录，便携包走 `build_portable.py`，上传 Release 用 `scripts/release_upload.ps1`。

## 安卓壳（`android/`）

- 纯 WebView 壳，加载远程站点 `https://steamcanvas.kz.ci/`；站点站内通知（含 `post_new` 新作品）随页面可见，App 内不做后台推送。
- 版本：AGP 8.7.3 / Gradle 8.9 / Kotlin 1.9.25 / compileSdk 35 / minSdk 24；无 Compose。
- 壳代码只在 `android/app/src/main/kotlin/com/steamcanvas/app/MainActivity.kt`；站点地址写死在 `START_URL`。
- 桌面端 `post_new` 通知文案在 `common/i18n.py` 的 `notif.action.post_new`，类型映射在 `services/community/client.py` 的 `_notif_action()`。
