# wj5666619 模块化架构设计

> 对象：`wj5666619_app.py`（单文件，8,087 行 / 378 KB）
> 目标形态：分层包 `wj5666619/` + 单文件 exe 发布 + 自更新
> 本文只给结构、职责、边界与决策理由，不含实现代码。
> 版本：v2（采纳"合并三层"评审意见后修订，修订处标注 `[v2]`）

---

## 1. 现状诊断

| 指标 | 数值 | 含义 |
|---|---|---|
| 总行数 | 8,087 | 单文件承载 5 个功能模块 + 发布/更新链路 |
| `MainWindow` 行数 | 2,874（L5091–L7964） | 类内 312 个 `self.xxx` 属性 |
| 顶层函数 | 60+ 个 | 全部平铺在模块级，无命名空间 |
| 上传指南页相关代码 | 约 1,040 行 | 单页规模已超过一个正常模块 |
| Selenium 自动化 | 966 行 | 与 QThread、中文 UI 文案、Qt 信号强耦合 |
| QThread 子类 | 10 个 | 各自重复实现 `_cancelled` / `cancel()` / 三个信号 |
| 散落的 `data/` 路径字面量 | 7 处 | 外置资源、配置、模板、驱动各写一遍 |
| 裸 `urllib.request` 调用 | 6 处（L2108/2735/2775/2875/4379/4422） | 各自拼 UA、timeout、错误处理 |

**真正的痛点是四类，不是"文件长"：**

1. **页面状态没有归属。** 五个页面的状态全挂在 `MainWindow` 上，靠 `self.guide_ox`、`self.quint_view`、`self.upload_kind` 这类前缀区分。
2. **界面壳知道每个页面的细节。** `dragEnterEvent` / `dropEvent` 用 `stack.currentIndex()` 分支判断；`closeEvent` 用 5 段 `getattr` 逐个清理线程。加第 6 个页面要动 3 处壳代码。
3. **算法与框架焊在一起。** `build_video_args`、`quint_filter_graph`、`make_guide_disc` 是纯函数，却住在 Qt 应用里，没有测试入口。
4. `[v2]` **同一份几何有两套实现。** 见下。

### 1.1 `[v2]` 五等分的"预览 ≠ 输出"是结构问题，不是手误

`quint_stage_image(src_img, view, size)`（L1207，Pillow）与 `quint_filter_graph(..., view, src_size)`（L1237，ffmpeg filter）做的是**同一件事**：把源素材按 view（dx / dy / zoom / angle）贴到 770×449 舞台。

前者用 Pillow 画像素，后者用 ffmpeg 表达式算偏移。`quint_filter_graph` 的 docstring 自己写着：

> `view` 默认 cover 居中裁切，与旧版逐像素一致；view 非默认时允许黑边。
> `src_size` 传源素材宽高，用来把缩放 / 偏移提前算成常量，避免 ffmpeg 表达式兼容问题。

两处注释等于承认：**一致性靠人肉对齐**。这正是 v2.x 反复踩的坑。

`quint_static_split`（L1347）暴露了真正的共享面：它先 `quint_stage_image` 再 `quint_segments()` 切段，而 `quint_filter_graph` 吃同一个 `segs`。所以共享的不是"一个 view 常量"，而是三样东西：

| 共享物 | 现状位置 | 被谁消费 |
|---|---|---|
| view 归一化（四元组 → 合法值） | `quint_normalize_view` L1193 | Pillow 舞台、ffmpeg 参数 |
| 舞台矩形（view + 源尺寸 → 目标 rect） | **不存在**，两边各算一遍 | Pillow、ffmpeg |
| 分段模型（5 段的 x/y/w/h） | `quint_segments` L1229 | 静态切分、ffmpeg split |

**结论：拆分必须保证这三样只有一份定义，且能被两边同时 import。** 这是把 `media/` 与 `domain/` 合并的**决定性理由**，比"目录好看"重得多。

---

## 2. 设计原则

1. **按职责拆，不按行数拆。** 每个目录对应一个明确的"谁会改它"。
2. **边界按"依赖什么"划分，不按语义标签划分。** `[v2]` 不设 core / infra 这种"基础 vs 设施"的层 —— 两者都只依赖标准库，调用方也不关心区别。
3. **同一变换只允许一份数学。** `[v2]` 几何常数与仿射计算集中在 `media/geometry.py`，图像与 ffmpeg 两侧都消费它，不允许各抄一份。
4. **向下单向依赖。** 箭头不许回头；纯模块不许 import Qt。
5. **对打包与更新透明。** 拆分不改变"单 exe + 外置 data/"的发布模型；入口脚本保持原名。
6. **迁移期零感知。** 保留 `wj5666619_app.py` 作为薄壳入口，打包命令、用户快捷方式、`--selftest` 全部不变。
7. **一个概念一个文件，拒绝垃圾抽屉。** `[v2]` 注意区别：`common/` 是**目录**，下辖六个有明确职责的文件；被禁止的是 `common.py` 这种**单文件**。

---

## 3. 目录结构 `[v2]`

```
wj5666619/                         ← 仓库根 == 运行时程序根（app_root）
├─ wj5666619_app.py               ← 兼容入口薄壳（PyInstaller 指向它，约 10 行）
├─ wj5666619.spec                  ← 打包脚本（hiddenimports / datas 集中在此）
├─ README.md  ARCHITECTURE.md  MIGRATION_PLAN.md  AGENTS.md
├─ build/                          ← 发版辅助：版本号同步、version.json 生成
├─ scripts/                        ← 迁移期对拍脚本（不打包）
├─ tests/
│  ├─ golden/                      ← 对拍基准：输入样本 + 期望输出指纹
│  └─ test_*.py                    ← 纯函数单测（几何、更新脚本、view 归一）
├─ data/                           ← 运行时数据（不打包，随安装目录分发）
│  ├─ bin/ffmpeg.exe               ← 程序资产：更新时允许覆盖
│  ├─ resource/                    ← 图标、标题字体、浏览器驱动
│  ├─ update.json  template/       ← 用户数据：更新时永不覆盖
│  └─ update/                      ← 新版下载暂存
└─ wj5666619/
   ├─ version.py                   ← APP_VERSION / APP_TITLE 唯一来源
   ├─ common/                      ← L0 通用能力（仅标准库）
   │  ├─ runtime.py                ← ★ PyInstaller 路径（frozen/_MEIPASS/真实 exe）
   │  ├─ paths.py                  ← app_root_dir / external / bundled / 默认输出目录
   │  ├─ proc.py                   ← 隐藏窗口子进程、可 kill、超时
   │  ├─ net.py                    ← 出网判错（10061/超时）/ 代理探测 / 三组 UA 常量
   │  ├─ json_store.py             ← data/ 下所有 JSON 的唯一读写口
   │  ├─ log.py                    ← faulthandler、_crash_log 写入
   │  ├─ format.py                 ← 体积 / 时长 / 颜色的文字格式化
   │  ├─ formats.py                ← 素材扩展名白名单
   ├─ media/                       ← L1 图像与视频（Pillow + ffmpeg，无 Qt）
   │  ├─ geometry.py               ← ★ 唯一数学源：view、舞台 rect、分段、裁切规格
   │  ├─ image/                    ← 纯 Pillow：crop / quint_stage / guide / cd / sticker / gif
   │  └─ ffmpeg/                   ← 定位 / 探测 / 抽帧 / run / 参数构造（含 quint_args）
   ├─ updater/                     ← L2 版本比较、清单 schema、bat 生成、下载
   ├─ services/                    ← L3 外部流程（Selenium / HTTP，无 Qt）
   │  ├─ workshop/                 ← 创意工坊上传：constants / driver / wait / artwork /
   │  │                              workshop_chat / guide
   │  └─ fetch/                    ← 背景素材抓取：urls / music / download
   ├─ jobs/                        ← L4 QThread 适配层（唯一知道 Qt 线程的地方）
   │  ├─ base.py                   ← Job 基类：标准信号 + 取消 + 统一文案
   │  ├─ crop_job.py  gif_job.py  quint_job.py  fetch_job.py
   │  ├─ update_jobs.py  preview_jobs.py  player.py  workshop_jobs.py
   ├─ ui/                          ← L5 界面（含 theme）
   │  ├─ theme/                    ← palettes / qss / apply
   │  ├─ state.py                  ← 页级状态 dataclass
   │  ├─ widgets/                  ← timeline / preview / sticker_editor /
   │  │                              quint_preview / guide_preview / layer_delegate
   │  ├─ pages/                    ← crop / gif / quint / fetch / upload 五个 ‹页›
   │  │                              （当前实现为 MainWindow 的 mixin，见第 14 节）
   │  └─ dialogs/                  ← settings / text_templates
   └─ app/                         ← L6 装配层
      ├─ main.py                   ← 崩溃钩子 → selftest → QApplication → 主题 → shell
      ├─ context.py                ← AppContext：跨页共享状态的 dataclass
      ├─ diagnostics.py            ← --selftest 的打包环境自检
      └─ shell.py                  ← MainWindow：导航、拖放路由、关窗 + 各 mixin 组装
```

规模预期：约 38 个文件，平均 200–350 行；最大文件（指南页）约 800 行；`shell.py` 约 300 行。

**与 v1 相比少了三层**（`core/`、`infra/`、`domain/`、`theme/` 四个目录消失，新增 `common/`、`updater/`、`media/image`、`media/ffmpeg`、`services/fetch`、`ui/theme`、`tests/`、`scripts/`），依赖图节点减少，无新增环。

---

## 4. 分层与依赖方向 `[v2]`

```
L6  app/            装配：唯一允许 import 全部
     ↓
L5  ui/   (theme/)  界面：可 import L4 及以下
     ↓
L4  jobs/           Qt 线程适配：可 import L3/L2/L1/L0
     ↓
L3  services/       Selenium / HTTP 流程：可 import L1/L0
     ↓
L2  updater/        更新逻辑：可 import L0
     ↓
L1  media/          geometry → image / ffmpeg：可 import L0
     ↓
L0  common/         仅标准库，不依赖任何内部模块
```

三条约束把这张图钉死：

1. **`media/image` 与 `media/ffmpeg` 互不 import。** 二者只允许向上依赖 `media/geometry.py`。这是治"预览 ≠ 输出"的结构保证 —— 一旦出现 `from ..ffmpeg import XXX`，说明有数学漏进了只有一边知道的函数里。
2. **`updater/` 与 `media/` 平行，互不依赖。** 更新器只关心版本、md5、文件替换。
3. **`services/` 不依赖 `media/`。** 上传流程接收的是"已经生成好的文件路径"，不在服务层做图像处理。

**为什么 `jobs/` 单独一层：** 页面直接 `new CropWorker(...)` + 手动 `connect` 三个信号 + `start()`，导致"跑任务"没有唯一入口。抽出来后页面只关心 `job.progress` / `job.done`，同时 `services/` 与 `media/` 保持零 Qt，可 headless 测试。

---

## 5. 模块职责表

### L0 `common/`

| 模块 | 职责（一句） | 包含 |
|---|---|---|
| `runtime.py` | 集中处理 PyInstaller 与源码态的运行时路径 | `packer()`、`is_packed()`、`exe_path()`、`exe_dir()`、`bundle_dir()`、`find_bundled()` |
| `paths.py` | 全项目唯一的路径解析，把"程序根"从散落判断收敛成一个函数 | `app_root()`、`external()`、`bundled()`、`data_path()`、`default_output_dir()` |
| `proc.py` | 统一"不弹黑框、可 kill、超时可中断"的子进程启动 | `NO_WINDOW`、`run_hidden()`、`popen_hidden()` |
| `net.py` | `[v3.2.2 已落地]` 出网错误的**判断与解释** + 代理状态探测，不接管请求本身 | `UA_DESKTOP/UA_CHROME/UA_MOBILE`、`is_refused()`、`is_timeout()`、`proxies()`、`registry_proxy()`、`proxy_entry()`、`proxy_summary()`、`describe()` |
| `json_store.py` | `data/` 下所有 JSON 的唯一读写入口，每个文件一对函数 | 设置、文字模板、更新配置 |
| 取消语义 | 未抽统一令牌：QThread 子类用 `requestInterruption()` / `isInterruptionRequested()`；普通 worker 自带 `self._cancelled` 布尔 + `cancel()` 方法，分散在 `jobs/` 与 `services/workshop/uploaders.py` |
| `log.py` | 崩溃捕获 | `_install_crash_handler()`、`_crash_log` 写入 |

**两处命名决策**：`proc.py` 而非 `subprocess.py` —— 同名文件会在静态分析、跳转定义、`import subprocess` 时反复误读；`json_store.py` 而非 `stores.py` —— 里面确实只有 JSON 存储，名字要说实话。

**`net.py` 为什么只收口"判错"，不收口"发请求"**（原 v2 设计想提供 `fetch_text()` / `download_to()`，实现时否掉了）：
三个站点的 UA 互不相同且**必须**不同 —— 网易云用桌面 Chrome UA 才给原图 `data-src`、QQ 音乐用 iPhone UA 才拿到未渲染的页面结构；下载通路又各自带进度、`.part` 临时文件、取消检查。统一包装要么塞进一堆分支参数（比原来更绕），要么把 UA 参数化到调用方等于没收口。所以边界定在这里：

- `net.py` 负责**结论**：是不是连接被拒、是不是超时、代理配在哪、这句话该怎么写给人看。
- 调用方负责**过程**：用什么 UA、怎么重试、写进哪个临时文件。

`describe()` 的产出直接进日志，是唯一允许调用方"翻译"网络异常的地方 —— 不要在别处再写 `if "10061" in str(e)`。

### L1 `media/`

| 模块 | 职责 | 包含 |
|---|---|---|
| `geometry.py` | `[v2]` **零依赖纯算术**：view 归一、舞台 rect、五等分分段、裁切规格 | `View`、`normalize_view()`、`stage_rect()`、`quint_segments()`、`crop_box()`、`calc_specs()`、`source_size()` |
| `image/crop.py` | steam.design 官方切图规格的静态裁切 | `crop_static()`、`calc_specs()` 消费方 |
| `image/quint.py` | 五等分的 Pillow 路径：贴舞台、静态首帧切 5 段 | `stage_image()`、`static_split()` |
| `image/guide.py` | 上传指南唱片动画：圆盘、CD 模板、帧序列、GIF 保存 | `make_disc()`、`build_frames()`、`cd_play_*`、`save_guide_gif()` |
| `image/sticker.py` | 贴图图层的帧序列与按时间合成 | `StickerLayer`、`load_frames()`、`compose()` |
| `image/gif.py` | GIF 细节：调色板量化、Steam 末字节约定、破损尾字节、元数据校验 | `save_gif()`、`write_steam_trailer()`、`read_gif_info()`、`verify_segments()` |
| `ffmpeg/locate.py` | ffmpeg 定位：外置 → 旧内嵌 → imageio → PATH | `ffmpeg_path()` |
| `ffmpeg/run.py` | 带进度、可取消的 ffmpeg 执行 | `run_ffmpeg()`、`parse_progress()` |
| `ffmpeg/probe.py` | 探测宽高/时长/是否动态、单帧 seek | `probe_media()`、`gif_duration()`、`is_dynamic()`、`extract_frame()` |
| `ffmpeg/args.py` | 裁切/转 GIF 的参数构造 | `build_video_args()`、`build_gif_args()` |
| `ffmpeg/quint_args.py` | `[v2]` 一次编码切 5 路的 filter_complex | `filter_graph()`、`build_args()` —— **只从 geometry 取常量** |

`geometry.py` 是这份设计里最该先写、最该先测的文件。它零依赖，可被 `pytest` 直接覆盖，也是"Pillow 结果 == ffmpeg 常量"这条不变量唯一能锁死的地方。

**一处跨域耦合的处理**：指南导出会用 `quint_apply_steam_suffix()`，本质是"Steam 识别 GIF 的末字节约定"，属 `image/gif.py`，不属五等分 —— 放对位置即可，不需要反向依赖。

### L2 `updater/`

| 模块 | 职责 | 包含 |
|---|---|---|
| `version.py` | 版本比较，唯一实现 | `parse_version()`、`is_newer()` |
| `manifest.py` | `[v2]` 服务端更新清单的显式 schema | `UpdateManifest`、`Asset(url, md5, target)` |
| `script.py` | bat 更新脚本生成与启动（风险最高的 60 行） | `write_script()`、`launch()` |
| `download.py` | MD5 校验工具（下载流程在 `jobs/update_jobs.py`） | `file_md5()` |

`manifest.py` 是这次拆分最值得新增的东西：现状 `download_url` / `md5` / `ffmpeg_url` / `ffmpeg_md5` / `release_page` / `changelog` 在 4 处各自 `info.get(...)`，拼错键名不报错、只静默降级。改成显式 schema 后，键名错误在解析处暴露。

### L3 `services/`

| 模块 | 职责 | 包含 |
|---|---|---|
| `workshop/constants.py` | 全部外部契约常数 | 工坊/聊天/指南 URL、扩展 ID、蒙古文空白标题、5MB 与 5 个文件上限 |
| `workshop/driver.py` | 浏览器与会话：选驱动、加载扩展（Chrome 走 CDP、Edge 走参数）、退出清理 | `open_session()`、`load_extension_cdp()` |
| `workshop/wait.py` | 可取消的轮询等待，替代固定超时 | `wait_for()`、`wait_soft()` |
| `workshop/artwork.py` | 艺术作品上传流程 | 空白标题 + 尺寸 1000×1 + 提交判定 |
| `workshop/workshop_chat.py` | 创意工坊：驱动扩展的 Chat 上传器 | 队列等待、可信点击、成功/报错面板判定 |
| `workshop/guide.py` | 指南发布：登录 → 基本信息 → 章节 → 预览 → 发布 | 各步骤 DOM 锚点 |
| `fetch/urls.py` | `[v2]` 素材链接识别与还原 | steam.design hash 路由、工坊作品页解析 |
| `fetch/music.py` | `[v2]` 网易云 / QQ 音乐封面解析 | URL → 原图地址 |
| `fetch/download.py` | `[v2]` 批量抓取编排 | 去重、限速、命名、失败重试 |

**关键改造**：现状 `UploadWorker` 同时是 QThread、是 selenium 控制器、还负责吐中文 UI 文案。拆开后 `services/` 是**同步阻塞**的纯 Python，通过注入的 `ProgressSink` 与 `CancelToken` 与外界通信；`jobs/workshop_jobs.py` 只负责套进 QThread。收益：三条流程可以在没有界面、没有 Qt 的情况下跑，也能被 `--selftest` 直接覆盖。

### L4 `jobs/`

| 模块 | 职责 |
|---|---|
| `base.py` | `Job(QThread)` 基类：`log` / `progress` / `done` / `failed` 四个标准信号、`cancel()`、`CancelledError` 统一转"已取消"、保证异常不吞 |
| `crop_job.py` / `gif_job.py` / `quint_job.py` | 三个生产任务 |
| `fetch_job.py` | 背景素材批量下载 |
| `update_jobs.py` | 版本检查、新版下载 |
| `preview_jobs.py` | 抽帧、缩略图、单帧 seek |
| `player.py` | 预览播放器（QTimer 驱动，非线程） |
| `workshop_jobs.py` | `[v2]` 把 `services/workshop` 的三条流程套进 QThread |

10 个 QThread 各自重复的 5 件事收敛到 `base.py`，每类预计减 30–50 行，且"取消后抛什么、错误怎么变中文"只有一处定义。

### L5 `ui/`

| 模块 | 职责 | 备注 |
|---|---|---|
| `theme/palettes.py` | `[v2]` `THEMES` 配色表 | 纯数据 |
| `theme/qss.py` | `[v2]` `build_global_qss()`、`_recolor_style()` 快照重着色 | 需 Qt 才能测 |
| `theme/apply.py` | `[v2]` `apply_theme(app, key)` | |
| `state.py` | 页级状态 dataclass：裁切、五等分、指南、上传、获取各一个 | 取代 312 个 `self.xxx` 的前缀约定 |
| `widgets/timeline.py` | 缩略图时间轨道：入出点、播放头、刻度 | 自绘，无业务 |
| `widgets/preview.py` | steam.design 式遮罩预览 | 只负责画与坐标换算 |
| `widgets/sticker_editor.py` | 贴图选中/八向缩放/旋转/命中 | 从 `PreviewWidget` 剥出约 230 行鼠标数学 |
| `widgets/quint_preview.py` | 五等分取景预览 | |
| `widgets/guide_preview.py` | 指南 GIF 播放预览 | |
| `widgets/layer_delegate.py` | 图层列表行委托 | |
| `pages/crop_page.py` | 背景切割页 | 约 450 行 |
| `pages/gif_page.py` | 压缩/转换页 | 约 250 行 |
| `pages/quint_page.py` | 五等分页：轨道 + 取景 + 任务 | 约 600 行 |
| `pages/fetch_page.py` | 获取背景页 | 约 180 行 |
| `pages/upload/choose.py` | 上传类型选择 | |
| `pages/upload/work_list.py` | 待上传文件列表 + 执行 | |
| `pages/upload/guide_view.py` | 指南页交互 | 约 500 行 |
| `pages/upload/guide_export.py` | 指南 GIF 生成、导出、上传 | 约 300 行 |
| `dialogs/settings.py` | 设置：主题/关于/更新三页 | 内部再分三个 QWidget |
| `dialogs/text_templates.py` | 预设文字模板管理 | |

### L6 `app/`

| 模块 | 职责 |
|---|---|
| `main.py` | 进程入口：装崩溃钩子 → `--selftest` → 建 QApplication → 中文翻译 → 建 shell → 恢复主题。**顶部不 import 任何 Qt 模块** |
| `context.py` | `[v2]` `AppContext` dataclass：跨页共享状态（输出目录、主题 key、更新检查结果、页面注册表） |
| `shell.py` | `MainWindow` 只剩：导航按钮、`QStackedWidget`、拖放路由、关窗清理 |

**`[v2]` 关于 "共享服务" 的硬约束**（防止 `shell.py` 长成新的 `main_window.py`）：

- `app/` 只允许持有 `context.py` 里的 dataclass 字段，**不得持有**任何页面控件引用、任何线程对象、任何业务逻辑。
- `AppContext` 必须是**无 UI 依赖**的纯数据（可 import 的类型仅限 `common/` 与标准库）。
- 页面一律通过**构造参数**接收 context，禁止 `from wj5666619.app.context import current` 这类全局单例，也禁止 `self.parent().context` 向上摸。
- 新增一个字段前先问："这是不是某个页面自己的状态？" 是 → 放 `ui/state.py`，不进 context。

---

## 6. 边界规则

逐条写进代码评审清单。

1. **依赖只向下。** 见第 4 节。同层允许横向依赖，但不允许 A→B→A。
2. **纯模块禁止 import PySide6。** 范围：`common/`、`media/`、`updater/`、`services/`。唯一例外：`ui/theme/`。一条 grep 就能在 CI 守住。
3. **`media/image` 与 `media/ffmpeg` 不得互相 import。** `[v2]` 共享数学只能进 `media/geometry.py`。这一条比第 2 条更细，但更能防住"预览≠输出"复发。
4. **页面之间互不引用。** 不允许 `crop_page` import `quint_page`，也不允许 `self.parent().quint_xxx`。跨页协作只走 `AppContext` 或信号。
5. **`jobs/` 不碰控件。** 只发信号、只调下层，不读 `QLineEdit`、不弹 `QMessageBox`。
6. **`services/` 不知道 Qt 线程。** 取消靠 `CancelToken`，日志靠 `ProgressSink`；不许出现 `Signal`。
7. **`ui/widgets/` 不 import `ui/pages/`。**
8. `common/runtime.py` 集中读取 PyInstaller 运行时标记、安装位置与内置资源目录。
9. **`ui/theme/` 不 import `ui/pages|widgets`。** 反过来可以。
10. **只有 `app/` 与入口薄壳可以 import 全部。**
11. **禁止 `utils.py` / `helpers.py` / `common.py` 这类单文件垃圾抽屉。** `[v2]` `common/` 目录本身不受此限，因为它的每个文件都有单一职责和明确名字；判据是"能不能用一句话说清这个文件的职责"。
12. **`geometry.py` 不许 import Pillow，也不许 import `subprocess`。** 保持零依赖才能被两侧共用、被单测覆盖。

---

## 7. 页面状态与共享上下文

### 7.1 状态归属

| 页面 | 状态内容（从现有 `self.*` 归纳） |
|---|---|
| 裁切页 | 源图/路径/是否视频/时长、贴图图层列表、选中图层、格式、是否打包 ZIP |
| 五等分页 | 源路径与尺寸、是否静态、时长、入点/出点、取景四元组、帧率 |
| 指南页 | 原图与唱片圆片、模板类型、封面/唱片各自取景、当前编辑对象、背景色与透明、CD 贴图、速度、预览帧 token |
| 上传页 | 上传类型、待传文件列表、标题前缀 |
| 获取页 | 链接列表 |

好处不只是少了变量：`guide_view_dirty`、`_guide_request_token`、`_guide_batch_ready` 这类"只有本页懂"的字段不再出现在主窗口命名空间里。

### 7.2 `AppContext` 只放四样 `[v2]`

| 字段 | 类型 | 为什么必须是共享的 |
|---|---|---|
| `output_dir` | `str` | 桌面默认输出目录，五个页面共用，现在散在 4 个 `QLineEdit` 初始化里 |
| `theme_key` | `str` | 切主题要广播到所有已建页面 |
| `update_state` | `UpdateState` | 检查结果要被多处（设置页、关于页）读 |
| `pages` | `list[PageSpec]` | 导航注册表（key / 标题 / 构造器） |

多一个字段就要问第 5 节那条："这是不是某页自己的状态？"

### 7.3 页面契约（最该先定的接口）

| 契约 | 语义 | 解决的现状问题 |
|---|---|---|
| `title` | 导航标题 | 顶部五个按钮硬编码 |
| `accepts(paths) -> bool` | 这批拖入的文件我收不收 | `dragEnterEvent` 里 4 分支的扩展名判断 |
| `accept(paths) -> bool` | 收下并处理 | `dropEvent` 里按 index 分发到四个 load 函数 |
| `shutdown()` | 取消并等待本页所有线程 | `closeEvent` 里 5 段 `getattr` 清理 |

`shutdown()` 尤其重要：关窗时若新增线程忘了登记，会残留 ffmpeg 进程；改成每页自管，遗漏概率归零。

---

## 8. 接口收敛：减少调用步骤与重复配置

| 现状 | 目标 | 收益 |
|---|---|---|
| `CropWorker(...)` 9 个位置参数 | `CropRequest` + `run_crop(req)` | 加参数不再改所有调用点 |
| `QuintWorker(...)` 10 个参数，`start` 曾覆盖 `QThread.start()` 造成"永远准备中" | `QuintRequest` + `ClipRange(start, end)` | 命名陷阱从设计上消失 |
| `UploadWorker(paths, browser, prefix, mode="art"/"workshop")` | `WorkshopRequest` + 枚举 `UploadMode` | 拼错字符串不再静默退化 |
| 更新清单 6 个键在 4 处各自 `get()` | `UpdateManifest` | 键名错误在解析处暴露 |
| 7 处 `data/` 路径字面量 | `common/paths.py` + `json_store.py` | 布局调整只改一处 |
| 6 处裸 `urlopen`，异常原样抛 / 统一吞成一句"页面打不开" | `common/net.py` 的 `describe()` | 10061 这类码被翻译成可照做的句子；代理状态有唯一读法 |
| 10 个 QThread 各写一遍信号与取消 | `Job` 基类 | 取消文案、异常兜底只有一套 |
| `[v2]` view 归一 + 舞台 rect 在 Pillow / ffmpeg 各算一遍 | `media/geometry.py` | **预览与输出由同一函数决定**，可单测 |
| 主题色通过模块级 `CURRENT_THEME` 读取 | 保留函数式访问，但**禁止** `from ...theme import CURRENT_THEME` | 导变量会冻住值；导函数永远读最新值 |

**不做的事**：不引入依赖注入容器、不做插件式页面注册、不为假想的多后端加抽象工厂。四个 context 字段 + 显式传参足够。

---

## 9. 适合独立复用的部分

判断标准：零 Qt、路径与网络由外部注入、不读 `app_root`。

| 候选 | 复用形态 | 价值 |
|---|---|---|
| **`media/geometry.py` + `image/crop.py`** | 纯 Pillow 小库 `steamcrop-core`，可 CLI / 服务端 / 网页后端 | 官方切图规格是硬知识，最值得沉淀 |
| **`image/guide.py`** | 独立"唱片 / CD GIF 生成器" | 不止 Steam 用得上，头像、社媒预览是同一套遮罩+旋转 |
| **`media` 五等分三件套** | 画布尺寸可参数化的"一次编码切多段 GIF" | 一次 ffmpeg 调 5 路 + 同步校验，可复用的工程手法 |
| `ffmpeg/run.py` + `probe.py` | "带进度、可取消、不弹窗"的调用小包 | 所有 Windows 桌面工具都会踩的坑 |
| `updater/` | 单文件 exe 自更新组件（bat 替换 + md5 + 外置资产） | 含"资产清单 schema"机制，同类工具可直接复用 |
| `ui/theme/` | PySide6 主题引擎（配色表 + 局部样式重着色） | 其他 PySide6 小工具可直接搬 |

前三个零依赖、无状态、无网络，适合做成可测试的库；后三个带平台假设（Windows bat、PySide6），做成"可拷走的目录"比 pip 包实际。

---

## 10. exe 打包与更新：结构上的注意事项

### 10.1 打包形态：**继续 onefile，不要换成 onedir**

更新器只做一件事：等主程序退出 → 备份旧 exe → 新 exe 覆盖 → 重启。它替换**单个文件**。改成 onedir（exe + `_internal/`）后更新器立刻失效——它不会同步 `_internal/`，新 exe 配旧依赖直接崩。

模块化与打包形态无关，`wj5666619/` 子包照样被打进一个 exe。**拆分期间不要顺手换 onedir。**

`[v2]` 实测数字（PySide6 6.12 / Pillow 13 / Python 3.13）：onefile + 外置 ffmpeg 的 exe 为 **67.0 MB**；
把 ffmpeg 内置进去是 167 MB，且这 100 MB 会出现在**每一次自更新**的下载里。所以"外置 ffmpeg"
不只是习惯问题，它直接决定了更新流量的量级。

`[v2]` 打包必须带 `--clean`。不加时会复用上一次的脚本缓存：本文档成文时改了入口参数分支重新打包，
产物仍是旧行为（参数进不去、直接开界面），排查了半小时。发版脚本里把它写死。

`[v3]` 安装包与 exe 的分工：`installer/wj5666619.iss` 产出 setup.exe，装到
`{localappdata}\Programs\wj5666619`（`PrivilegesRequired=lowest`）。这个目录**必须对当前用户可写** ——
自更新是"替换 exe 后重启"，装到 Program Files 会让普通用户直接更新失败，或者每次都要过一遍 UAC。
所以目录选择不是偏好问题，是更新链路的前置条件。

`[v3]` `optimize=2`（等价 `python -OO`）已开启：exe 内 69 个模块中，docstring 带「不负责 / 调用方」
设计说明的从 47 个降到 0，体积 67.0 → 66.0 MB。函数名、模块名、字符串常量仍在。

主程序固定由 PyInstaller 输出到 `dist/SteamCanvas.exe`，Inno Setup 从该路径读取并生成安装包。`scripts/build_release.py` 可单独组装便携目录，并校验外置 ffmpeg。

### 10.2 入口薄壳保持原名，"先钩子后 Qt"

`wj5666619_app.py` 保留约 10 行，只做 `from wj5666619.app.main import main`：打包命令不用改、用户快捷方式不失效、`--selftest` 入口不变。

`app/main.py` 里**必须先装崩溃钩子，再 import UI**。历史上最难的两次闪退（v2.8 的 `paintEvent` 异常刷屏、C 级崩溃）就是靠这个钩子抓到的。所以 **`main.py` 顶部不 import 任何 Qt 模块，Qt 一律在函数内延迟导入。**

### 10.3 `[v2]` `app_root` 的判定必须重写（雷已移位，仍是雷）

原规则是"如果本文件所在目录叫 `wj5666619`，就往上一级"。v1 设想放 `wj5666619/core/paths.py` 时，父目录名是 `core`，判定失效 —— 开发态把 `wj5666619/core` 当程序根，`data/`、`settings.json` 全写错位置（打包态走 `sys.frozen` 不受影响，所以**只在开发时出现**，更难发现）。

v2 放 `wj5666619/common/paths.py`，问题是同一个。正确做法：按"向上寻找标记"解析（找到同时含 `wj5666619/` 与 `wj5666619.spec` 的目录），并支持 `WJ5666619_ROOT` 环境变量覆盖。开发态启动时打印一次解析结果。

打包态由 `common/runtime.py` 判定，并通过 `sys.executable` 定位已安装的 exe。`app_root_dir()` 使用其所在目录。

### 10.4 两条资源通道必须显式分开

- **外置**（可替换、不进 exe）：`data/bin/ffmpeg.exe`、`data/resource/app.png`、标题字体、浏览器驱动、`data/template`、`data/update.json`
- **内置**（必须在 exe 内）：`qtbase_zh_CN.qm`（`runtime.find_bundled()` 统一寻址，不写死 `sys._MEIPASS`）、PySide6 平台插件、Pillow C 扩展

拆包后最常见的故障是"开发能跑、打包丢文件"：某模块用 `__file__` 相对路径找一个本该内置的资源（onefile 下 `__file__` 指向临时目录，退出即删）。对策：`paths.py` 提供语义不同的 `external(rel)` 与 `bundled(rel)`，并写进 `AGENTS.md`——"内置资源只能用 `bundled()`"。

### 10.5 版本号单一来源

`APP_TITLE = "wj5666619 v1.0"` 与 `APP_VERSION = "1.0"` 现在是两处手写，发版忘一处就会出现"标题 1.0、更新检查认为自己是 1.1"。收敛到 `wj5666619/version.py`，`build/` 与 spec 都从它读。**"发版只改一个数字"必须由结构保证。**

### 10.6 更新清单要能表达"多个外置资产"

下载器硬编码了 `ffmpeg_url` / `ffmpeg_md5`，落盘目标写死 `data/bin/ffmpeg.exe`。第三次要加外置文件（驱动包、字体包）就得改下载器和更新器两处。而更新器本身已支持任意条目的 `extra_copies` —— **执行端是通用的，只有清单端不通用**。schema 化后加文件变成纯数据改动。同时 `data/` 分成"可被更新覆盖的程序资产"与"永不覆盖的用户数据"两个子树。

### 10.7 更新器 bat 生成器要单独可测

`write_updater_script()` 是风险最高的 60 行：路径含空格/中文/`%`/`&` 的转义、60 秒超时放弃、失败回滚 `.bak`、成功后重启自删。现在靠"发版后手动试一次"验证。迁到 `updater/script.py` 后配快照测试：给定若干刁钻路径，断言脚本行序列与控制流不退化。**本次拆分里投入产出比最高的测试。**

### 10.8 `[v2]` 打包配置：hiddenimports 集中，`imageio_ffmpeg` 必须**排除**

`websocket-client`（Chrome 137+ CDP 加载扩展）是运行时动态 import，PyInstaller 静态分析找不到，必须写进 hiddenimports；`selenium.webdriver` 子模块同理。集中写在 `wj5666619.spec` 一处。

**反过来的那条更值钱：`imageio_ffmpeg` 要进 `excludes`，不是 `hiddenimports`。**
v1 文档写的"`imageio_ffmpeg` 同理"是错的。`ffmpeg_path()` 里有一句 `import imageio_ffmpeg` 兜底，PyInstaller 会顺着它把这个包自带的 ffmpeg 二进制（约 100MB）打进 exe —— 而运行时永远优先用外置 `data/bin/ffmpeg.exe`，这份内嵌副本一次都不会被执行。它唯一的后果是：exe 白胖 100MB，且"更新只换一个 exe"变成"每次更新传输 200MB 而不是 100MB"。**这正是"原本好像是内置 ffmpeg"的来源**，不是设计选择，是打包分析器的默认行为。

排除后打包态自动落到第 4 档（系统 PATH）兜底，开发态不受影响（源码目录有 `data/bin/`，仍是第 1 档）。

补充事实：selenium 延迟 import 只缩短启动时间、减少非上传场景的失败面，**不会减小 exe 体积**（PyInstaller 会跟进函数内 import）。别指望靠延迟导入瘦身。

### 10.9 可选能力：让"上传"成为可剥离模块

拆出 `services/workshop/` 后，理论上可出不含 Selenium 的轻量版：启动时探测 `import selenium` 是否可用，缺失就禁用上传页并提示。不是必须做，但**只有先拆出这个边界，才有这个选项**。

### 10.10 `--selftest` 应升级为"打包环境冒烟测试"

现状只验 selenium + 扩展。拆分后应覆盖：`paths` 解析出的根目录是否正确、`external` 与 `bundled` 各取一个是否命中、ffmpeg 是否可执行、Qt 中文翻译是否加载、浏览器能否起。这是发布前最后一道闸。

---

## 11. AI 可读性约定

1. **每个文件顶部固定三行说明**：本模块职责 / 不负责什么 / 谁调用我。第三条能直接阻止误用。
2. **`AGENTS.md` 作为代码地图**：层顺序、硬规则、"我想改 X 该去哪"对照表。
3. **`__init__.py` 显式 re-export 公共 API**，禁止 `import *`。内部实现可自由重构而不影响调用方。
4. **用 dataclass 表达边界，不用长参数列表。** 参数超过 5 个先问"这是不是一个对象"。
5. **文件名用领域名词。** `geometry.py` 好于 `do_crop.py`；`graph.py` 好于 `utils.py`。
6. **历史知识别丢**：现有顶部 62 行 docstring 记录了 v2.4–v3.1 九次关键修复的根因（AV1 逐个 seek 慢 20 倍、`self.start` 覆盖 `QThread.start`、`drawPixmap` 重载不存在、`QImage` 悬空、输出侧 `-t` 只对第一路生效……）。迁到 `docs/CHANGELOG.md`，并在对应模块注释里就近留一条。

---

## 12. 取舍与待确认

| 决策点 | 结论 | 理由 |
|---|---|---|
| onefile vs onedir | 维持 onefile | 更新器只换单文件；换形态等于重写更新链路 |
| `[v2]` core + infra | 合并为 `common/` | 8000 行规模下两层都只依赖标准库，分层不产生信息 |
| `[v2]` domain + media | 合并为 `media/` | 同一"贴舞台"变换有两套实现，必须同层才能共享 geometry |
| `[v2]` theme 独立成层 | 并入 `ui/theme/` | 纯 UI 关注点，独立成层只多一条依赖边 |
| `[v2]` 页面状态 vs 全局单例 | 构造注入 `AppContext` | 防 `shell.py` 长成新 `main_window.py` |
| Selenium 是否剥离 | 先只拆边界，不剥离 | 结构收益立刻有，产品决策可以晚 |
| 指南页是否再拆 | 拆 `guide_view` / `guide_export` 两个文件，不引入 controller | 500 行同层文件已足够 |
| 是否顺手改业务逻辑 | **不改** | 拆分只搬代码；逻辑改动单独提交，否则回归无法定位 |

---

## 13. 完成判据

- [ ] 无单文件超过 500 行（指南页放宽到 800）
- [ ] `shell.py` 不超过 400 行，且不含 `CropWorker` / `QuintWorker` / Selenium 字样
- [ ] 纯模块目录中 grep 不到 `PySide6`
- [ ] `media/image` 与 `media/ffmpeg` 之间零 import
- [ ] `geometry.py` 零第三方依赖，单测覆盖 view 归一与舞台 rect
- [ ] 页面之间零互相 import
- [ ] 所有 `data/` 路径字面量只在 `paths.py` / `json_store.py` 出现
- [ ] 版本号只在 `version.py` 出现一次
- [ ] 打包产物启动、五个页面、拖放、关窗清理、`--selftest` 全通过
- [ ] 更新流程在旧版→新版实测一次（含外置 ffmpeg 不变更/变更两种情形）

---

## 14. 当前实现状态与技术债（v3.2 实际交付）

### 14.1 已完成

| 项 | 现状 |
|---|---|
| 文件级拆分 | 70 个 Python 文件（含 16 个包的 `__init__.py`），最大单文件 669 行（`upload_page.py`） |
| 依赖单向 | `common → media → updater/services → jobs → ui → app`，无环 |
| `image` / `ffmpeg` 隔离 | 二者互不 import，共享数学只在 `media/geometry.py` |
| 纯模块零 Qt | `common/`、`media/`、`updater/` 的模块级 import 无 PySide6 |
| 崩溃钩子优先 | `app/main.py` 的 Qt 与界面 import 已延迟进 `main()` |
| 程序根判定 | `common/paths.py` 改为向上找标记 + `WJ5666619_ROOT` 覆盖 |
| 回归基线 | `scripts/compare.py`（83 项，比对 `tests/golden/baseline.json` 冻结金值）、`scripts/smoke.py`、`tests/test_geometry.py` |

### 14.2 技术债（按建议优先级）

| # | 债 | 现状 | 为什么先这样 | 下一步 |
|---|---|---|---|---|
| 1 | 五个页面是 **mixin** 而非独立 `QWidget` | `class MainWindow(ShellMixin, CropPageMixin, ..., QMainWindow)`，方法体一字未改 | 方法体共享同一个 `self`，归属错误不影响运行；先拿到"文件按页分开"的收益，再动状态归属 | 每页改成独立 `QWidget`，按 ARCHITECTURE 7.3 实现 `title / accepts / accept / shutdown` |
| 2 | 页面状态仍挂在主窗口 | 312 个 `self.xxx` 分散在 mixin 里 | 与 #1 同一件事，必须一起做 | 抽 `ui/state.py` 的五个 dataclass，逐页迁移 |
| 3 | `services/workshop/uploaders.py` 仍是 `QThread` | 964 行、含 Qt 信号 | 拆机床与 selenium 流程需重写方法体，违反"只搬不改" | 按 MIGRATION_PLAN 三步：剥离壳 → 拆工具 → 拆流程并改 `ProgressSink` |
| 4 | 10 个 worker 未抽 `Job` 基类 | 各自实现 `_cancelled` / 三个信号 | 基类会改动每个 worker 的继承与方法解析 | 先加 `jobs/base.py`，再逐个继承 |
| 5 | 更新清单仍是 dict | 6 个键在 4 处 `get()` | schema 化会改变异常抛出点 | 定义 `UpdateManifest` + `Asset`，只在解析处报错 |
| 6 | 6 处 `urllib.request` 未收口 | 各自拼 UA / 超时 | 收口会改动网络错误处理路径，需实测 | 抽 `common/net.py`，先做 alpha 版只供新代码用 |
| 7 | 原文件的冗余 import 未清理 | pyflakes 报 27 条（`import tempfile` 后又函数内 import） | 清理属"顺手重构"，会污染回归判定 | 单独一个提交，清完重跑 compare + smoke |

### 14.3 拆 mixin 时踩到的三条经验（给下一次动手的人）

1. **方法不在顶层**：按 `tree.body` 遍历只能拿到模块级符号，类方法必须单独从 `ClassDef.body` 切；否则会生成一个空的 `ShellMixin`（本项目实际发生过）。
2. **元组赋值会漏**：`QUINT_W, QUINT_H = 770, 449` 的 targets 是 `ast.Tuple`，只判断 `ast.Name` 会静默丢常量，表现为 `NameError: QUINT_W`。
3. **同名文件会骗过静态检查**：`import wj5666619.app.main` 成功不代表能跑——函数体内的 `MainWindow` 引用是运行时才解析的。`scripts/_undefined.py` 这类自研检查误报率高，直接用 `pyflakes`。
