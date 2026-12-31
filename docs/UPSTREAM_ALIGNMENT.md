# 上游对齐记录（SteamNeko v2.2 / v2.3）

> 本地基线：`APP_VERSION=2.1.1`，与上游 main 源码 v2.1 行级 diff=0。
> 上游 v2.2 / v2.3 的 Python 源码**未提交到任何公开分支**，增量仅存在于编译安装包内的
> Python 3.13 `.pyc`。本文所有复刻要点来自安装包解包后的 `.pyc` 反汇编（结构 / 常量 / 调用名），
> 控制流需人工推断，涉及浏览器自动化与算法的部分必须在可运行 GUI + 真实 Steam 环境实测。

## 版本与发布物

- 上游仓库：`NYAGO666/SteamNeko`，default branch `main`（源码停在 v2.1）。
- release：v2.3（`SteamNeko-2.3-setup.exe` 216457016 B）、`SteamNeko-2.2-to-2.3.patch`（zip：`plan.json` + `exe.delta`）、`version.json`。
- 协议：MIT（Copyright 2026 五步猫 NYAGO666），本地 `LICENSE` 已保留上游版权声明。
- 复核（2026-12-27）：上游仍只有 `main` 一个分支（最新提交 `404830a` = v2.1），release 最新仍 v2.3，无 v2.4 / draft / prerelease；v2.3 五条更新本地已逐项对齐，本轮无新内容需同步。

## v2.2 / v2.3 功能点 → 本地落点

### v2.2
| 上游功能 | 本地落点 | 状态 |
|---|---|---|
| GIF 智能压缩：优先 5MB 目标、保留原尺寸与总时长、手动调参 | `media/image/smart_gif.py`（新增）；`jobs/gif_job.py`、`ui/pages/gif_page.py` 接入 | gifsicle 无损二次优化已接 `optimize_animation` 兜底（`optimize_gif`，产出更小才替换、失败回退，保真度单测覆盖）；离线已落地 `search_best` 网格择优（colors×lossy，帧签名/80×80 采样/帧间误差，达标优先、达标内按误差、未达标按体积，丢帧/改时长跳过，全不优回退原文件，可取消）；手写帧块差分编码、fps/scale/容差维度与真实素材画质对标仍挂起，有损档未接默认链路 |
| 背景切割按素材自动选格式（动态→GIF，纯静态→PNG） | `jobs/gif_job.py` 批次分流；`crop_page.py` 格式下拉；`cutout_page.py` 抠图导出 | 已核对对齐：`crop_page` 按 `is_dynamic_file` 重载下拉（动态 GIF/MP4/WEBM，静态 PNG/JPG）并选默认；`compress_picture` 以 `is_animated` 拦截动态图；抠图贴图固定透明 PNG。剩余仅背景切割链路人工 GUI 手感核对 |
| 作图坊艺术/精选展柜默认高度 824px，随底图调整 | `ui/widgets/template_editor.py` `blank_document` | 已落地（ART/FEATURE 默认 824，其余 944；随底图调整逻辑沿用既有 `_apply_base`） |
| 更新可选官网 / GitHub 下载源，两渠道均支持增量；增量不可用回退完整包 | `updater/manifest.py`、`jobs/update_jobs.py`、`ui/dialogs/update_source.py`（新增） | 双源字段解析、选源弹窗、主源失败回退次源候选已落地（离线单测覆盖）；真实双源下载/安装与增量事务待实测 |

### v2.3
| 上游功能 | 本地落点 | 状态 |
|---|---|---|
| 素材图层和图层内图片都可操作调整 | `ui/widgets/layer_list.py`、`ui/widgets/template_editor.py` | 静态核对：旋转矩形命中、按压拖拽、居中吸附、滚轮缩放/Shift 旋转已具备，offscreen 用例覆盖；命中余量与真实鼠标跟手度待可见桌面 GUI 实测（清单 C） |
| Steam 登录凭证缓存本机、免每次扫码，保留一次性临时扫码 | `services/workshop/profiles.py`（文件层+单测）；`uploaders._new_driver` / `_close_profile` / 单实例锁接入上传器 | 已接入并真机联调（2026-12-26）：独立窗口首次登录后重开免扫码、识别到本机账号 `76561199528671569`（🅔🅝），凭证 json 读写回；收尾清缓存不删登录态；exclusive 锁包住三个上传 run。真实作品上传/换展柜仍属 #103 管理闭环，未在本项测 |
| 截图 Steam 主页（动图 + 静态图） | `jobs/profile_capture.py`、`media/ffmpeg/profile_recording.py`、`ui/pages/upload_page.py` 接入 | 已接线并真机验证（2026-12-26）：`public_profile` 校验/补全（`id/<短名>` 或 `profiles/<17位>`，支持裸 id/前缀/社区域补全）；`ProfileCaptureJob(UploadWorker)` 复用基类 profile 锁/驱动/身份/收尾，静态图走 CDP `Page.captureScreenshot` 整页长图 PNG，录制按帧率抓帧（序号序列 `frame_%04d.png`，不用通配符）再 ffmpeg 合成 GIF（palettegen diff / paletteuse bayer bayer_scale=3 rectangle）。UI 入口在「上传与管理 → 截取主页」：可填主页链接（留空=我的主页）、选 PNG/GIF、选输出目录、进度/取消。真机出图：整页静态 PNG、视口循环 GIF 均正常 |
| 管理 Steam 作品：预览 / 批量删除 / 直接更换展柜作品 | `services/workshop/uploaders.py`；`data/resource/extension/wj5666619-manager/manager.js` | 预览 / 批量删除已由 manager 扩展落地并真机复测：艺术 284、指南 2、工坊 284 全部读到终态，归属/展示中/锁定校验齐全；标题容器选择器与翻页进度反馈已修。**换展柜作品（#103）代码闭环已落地**：落库端点 `ajaxsetshowcaseconfig` 真机确认（作品类与游戏类同端点），`showcase.py` 纯数据契约 + 单测，manager.js 读 type12 槽位占用、选空槽/覆盖确认、POST 核对 `result:1`；待可见桌面点验按钮提交与主页刷新（摘除槽位未做） |
| 优化压缩逻辑 | `media/image/smart_gif.py`、`batch_image.py` | gifsicle 无损二次优化已接入兜底链路；多档有损网格搜索与帧块编码未复刻 |

### 更新事务架构（上游 v2.2 一整套，本地现有链路较简）
| 上游模块 | 职责 | 本地现状 |
|---|---|---|
| `updater/release_spec.py` | Ed25519 验签清单（`signed`/`signature`/`format="SteamNeko-public-1"`） | 离线已落地：`validate_manifest`（version 正则/kind∈{inno,exe}/patches≤3/sha256 64hex/size 上限）+ `verify_signature`（兼容 hex/base64，Ed25519 验签，失败抛 `ManifestInvalid`「发布清单格式或数字签名无效」）；真密钥对签发/篡改/伪造/非法字段/缺签名单测覆盖。本地无私钥，只能验不能签 |
| `updater/delta.py` | 自研 zip 差分重建（非 bsdiff）：`plan.json` + `exe.delta` + `files/`，RECORD `<II`(offset,size)，字面量块上限 1MB | 离线已落地：`load_plan` 字段校验 + `rebuild`（base 拷贝 + 补丁块覆盖 + 大小/sha256 校验，不符抛错不写半成品）；小二进制样本重建/损坏块拒绝/非法 plan 单测覆盖。本地约定格式与上游 `.pyc` 反汇编格式是否兼容未确认（无私钥/生成器/上游样本）；本地 ffmpeg 增量仍走 `extra_copies` |
| `updater/transaction.py` | 更新事务编排：选补丁、备份/替换/回滚、`apply.exe --apply-update` 拉起、`ready.tmp` 启动确认（120s 超时）、静默 Inno、`status.txt` | 离线已落地纯编排：`select_patch`（按 from_sha256 匹配本地版本）、`install_kind`（复用 `script.is_inno_setup` 分流 inno/exe）、`status_path`/`ready_marker`/`READY_TIMEOUT=120`；备份/替换/回滚/拉起更新器/启动确认握手仍复用既有 `script.py`，真机安装回滚与 ready.tmp 握手待环境实测 |
| `updater/guard.py` | 进程锁（msvcrt `apply.lock`）、阻塞进程检测（tasklist CSV）、等待退出、`user32.MessageBoxW` 通知 | 离线已落地：`running_images`（tasklist CSV 解析 + 同名镜像过滤）、`is_running`、`wait_for_exit`（超时返回）、`exclusive_lock`（msvcrt 上下文）、`notify`（user32 MessageBoxW）；tasklist 解析/退出等待单测覆盖 |
| `ui/dialogs/update_source.py` | `choose_update(parent, info)`：完整包 / 增量两源，官网 / GitHub 按钮 | 已落地（双源字段/选源弹窗/回退候选，离线单测覆盖，见 v2.2 行） |

## 反汇编提取的关键常量 / 结构

- **release_spec**
  - `PUBLIC_KEY`（Ed25519 公钥 hex，32 字节）：`c83b5ea727a03d7f73fc8ee2e79f95f60de4930d961af4eb6dab6e2e9aefcb59`
  - `MAX_SIZE=838860800`，`MAX_MANIFEST=65536`；清单字段：`signed`/`signature`/`format`/`kind="inno"`/`version`（正则 `[0-9]+(?:\.[0-9]+)+`）/`notes`/`patches`（≤3 项，每项 `base`/`sha256`(`[a-f0-9]{64}`)/`size`/`from_sha256`）。
  - 依赖 `cryptography`（本地 `.venv` 已装 51.0.1，写入 `requirements.txt`）；失败文案「发布清单格式或数字签名无效」。
- **profiles.py**（浏览器持久 profile）
  - `directory(browser)`：Chrome/Edge 分目录，依赖 `common.paths.steam_browser_root`。
  - `account(browser)`：读 `steamcanvas-account.json`，正则 `[0-9]{17}` 取 steamid/昵称；缺失/无效返回 None。
  - `save(folder, identity)`：先写 `.tmp` 再 replace 并写归属标记；`trim(folder)` 清可再生缓存与残留 `DevToolsActivePort`；`exclusive(browser)` msvcrt 单实例锁；`discard/discard_unconfirmed/forget` 清凭证。
  - `configure(options, folder)`：`--user-data-dir=`、`--profile-directory=Default`、`--disk-cache-size=1048576`、`--media-cache-size=1048576`、`--disable-background-mode`、`--disable-sync`、prefs。
  - `identify(driver)`：注入 JS 读 `g_steamID` + `.actual_persona_name`，返回 `{"id": steamid, "name": 昵称}`；未登录或缺 steamid 返回 None。
- **smart_gif.py**（智能压缩）
  - 入口 `compress_gif(source, dest, limit, cancel, notify, folder)`；内部 `_frames/_plan/_encode/_sample/_error/_optimize/_search`。
  - `_optimize` 调 gifsicle：`-O3 --careful --lossy=N`，超时 60s、轮询 0.08s。
  - `_search` 网格搜索 fps/colors/scale/tolerance/loss，按帧间误差（numpy 采样）挑满足 `limit` 的最佳方案；保留画布尺寸与总时长。
  - **本地现状**：已落地 `optimize_gif(src, dst, loss=None, cancel=None, timeout=60.0, poll=0.08)` 单档 gifsicle 封装（`-O3 --careful [--lossy=N]`，60s 超时/0.08s 轮询/可取消，失败返回 False 回退）；`search_best` 网格择优（colors×lossy，`_read_frames`/`_signature`/`_sample`/`frame_error`/`timeline_error`/`candidate_plans`/`_encode_trial`/`_rank_key`，丢帧/改时长跳过、全不优回退原文件、可取消）已落地；无损二次优化已接入 `batch_image.optimize_animation` 兜底链路；手写帧块差分编码、共享调色板、fps/scale/容差维度与画质误差评估无法从字节码可靠还原，仍挂起；有损档未接默认压缩链路（单档 lossy 无法自适应画质，高 lossy 可能悄悄损画质）。
  - 依赖 numpy（本地已装 2.5.5）、Pillow、外置 gifsicle.exe。
- **profile_capture**（主页截图）
  - `public_profile(value)`：校验 `https://steamcommunity.com/(id/[a-zA-Z0-9_-]{1,100}|profiles/[0-9]{17})/?`。
  - `ProfileCaptureJob(UploadWorker)`：`__init__(browser, output, full, scale, url, saved_id, recording)`；`bounds()` 轮询等素材加载并算裁剪区；`capture()` 静态长图 PNG（CDP `Page.captureScreenshot`，超长缩放）；`record()` 按帧 CDP 截图 → `encode_frames` 合成 GIF。
  - `profile_recording.Recording(seconds=9, width=960, fps=10, optimize=True)`；`encode_frames` 走 ffmpeg `palettegen`/`paletteuse=dither=bayer:bayer_scale=3:diff_mode=rectangle`，再 `smart_gif._optimize` 优化。
- **update_source 弹窗**：标题「发现新版本 v{version} · 当前版本 v{APP_VERSION}」；变更优先 `changelog` list（`• ` 前缀），否则 `notes`；按钮「官网下载源（推荐）」「使用自定义源更新」「GitHub 下载源」「以后再说」。

## 本轮已落地（低风险、可静态核对）

- 头像统一：设置 → 关于页头像由 `wj5666619.jpg` 改为同源 `data/resource/app.png`（琉璃 logo），与右上角头像按钮、窗口图标一致；旧 jpg 仅剩 `build/logo_src/export.py` 生成脚本引用。
- 二进制资产：上游 v2.3 `data/bin/gifsicle.exe`（196096 B）+ `licenses/gifsicle-bin.txt`、`gifsicle-GPL.txt` 已对齐到本地。
- `common/paths.gifsicle_path()`：外置 `data/bin/gifsicle.exe` 优先，兜底系统 PATH（置于 L0 common，避免 media/image 跨层依赖 media/ffmpeg）。
- `common/paths.steam_browser_root()`：本机浏览器 profile 数据根目录（优先 `%LOCALAPPDATA%`，回退 `Path.home()/AppData/Local`，下分 `SteamCanvas/BrowserProfiles`）。
- `services/workshop/profiles.py`：浏览器专用 profile 与凭证持久化文件层（`account/save/identify/trim/exclusive/discard/discard_unconfirmed/forget/configure`），品牌化文件名 `steamcanvas-account.json`；临时目录单测通过（save→读回→forget 清除全链路 OK）。**尚未被 uploaders 或任何调用方 import**，浏览器接入见受限项。
- 展柜默认高度：`blank_document` 对齐上游——ART/FEATURE 824，GUIDE/FREE 944。
- `.gitignore` 排除 `.tmp_upstream/`、`SteamNeko.exe_extracted/` 临时逆向产物。

## 受限 / 风险

1. 浏览器自动化（凭证缓存、换展柜、主页截图、登录等待）必须在真实 Steam 登录环境实测，本环境无 GUI 显示、无浏览器登录会话。
2. smart_gif 搜索算法无运行对比基准，直接复刻可能输出超限 / 掉帧，需用样例 GIF 对比体积与画面。
3. 更新事务（delta 差分重建、回滚、启动确认、验签）依赖发版侧：本地无私钥（只能验不能签）、无 delta 生成器；`cryptography` 51.0.1 已装并写入 `requirements.txt`。
4. 上游 `.pyc` 反汇编只能还原结构，控制流与边界条件需逐模块对照本地既有链路（`uploaders.py`、`update_jobs.py`、`script.py`）谨慎接入。

## 剩余项逐项评估（本轮复核）

| 项 | 上游落点 | 本端可还原性 | 阻塞原因 / 接续条件 |
|---|---|---|---|
| 浏览器持久 profile 接入 | `uploaders._new_driver` / `_close_profile` / 单实例锁 | **已接入并真机联调（2026-12-26）**：`_new_driver` 用持久目录 + `configure` 套参；登录后 `identify`→`save`；收尾 `trim`/`discard_unconfirmed`；`exclusive` 锁包住 UploadWorker / GuideUploadWorker / WorkshopManagerJob 三个 run。真机验证：独立窗口登录后重开免扫码、识别账号昵称；cookie 与日常浏览器隔离。未测：真实上传作品与换展柜（#103） |
| GIF 智能压缩 | `media/image/smart_gif.py`（手写 GIF 帧块编码器 + 共享调色板 + 帧差分/容差 + gifsicle lossy 网格搜索） | 已落地 gifsicle 单档 `optimize_gif`（`_optimize` 流程：`-O3 --careful --lossy=N`，60s 超时/0.08s 轮询/取消 kill，成功判据 rc=0 且输出非空）；`_frames/_signature/_sample/_error/_plan/_rank` 与 `search_best` 网格择优（colors×lossy，80×80 采样帧间误差，达标优先、丢帧/改时长跳过、回退原文件）已落地；`_encode` 手写帧块/透明 mask/差分去重、fps/scale/容差维度无法从字节码可靠还原 | 无样例 GIF 对比体积/画面基准；多档网格需在可运行环境用真实动图验证不超限、不掉帧后再写；无损二次优化已接入 batch_image 兜底链路，有损档未接 jobs/UI 链路 |
| 双更新源 | `ui/dialogs/update_source.py` `choose_update(parent, info)`；清单 `download_url`(site) / `github_download_url`(github)；`update_jobs` 跨源回退 | 已落地：`manifest.update_sources/source_url` 解析双源、`choose_update` 选源弹窗（单源不打扰）、`UpdateDownloadWorker.fallback_url` 主源候选失败回退次源候选并去重；离线单测 `test_update_manifest.py` / `test_update_fallback.py` | 下载/安装属更新关键链路，真实双源下载、校验与回退仍需可运行环境实测；发布侧 version.json 需补 `github_download_url` 字段 |
| 增量更新事务 | `updater/delta.py` `transaction.py` `guard.py` `release_spec.py` | 离线四模块已落地：验签 `release_spec`（公钥校验/清单字段/篡改伪造拦截）、差分重建 `delta`（base+补丁块覆盖+大小/sha256 校验）、守护 `guard`（tasklist 检测/退出等待/msvcrt 锁/通知）、编排 `transaction`（补丁匹配/分流/状态路径/120s 确认超时）；离线单测覆盖。当前主链路只 import `manifest/script/download`，验签/差分/守护/事务尚未接线，`cryptography` 51.0.1 Rust 绑定在 venv 可正常导入；启用验签后需实测打包产物内是否带 Rust 绑定（PyInstaller 主 hooks 目录未命中 cryptography hook，必要时显式 `collect_submodules("cryptography")`） | 依赖发版侧：本地无 Ed25519 私钥、无 delta 差分生成器、本地约定格式与上游 `.pyc` 是否兼容未确认；真机双源下载/校验/安装回滚/ready.tmp 启动确认握手需可运行环境实测 |
| 图层内图片可调 | `template_editor.Canvas` 画布命中/拖拽（layer_list 分区本地已一致） | 静态核对（2026-12-26）：本地已具备旋转矩形命中 `_slot_at`、按压拖拽（`mousePress/Move/Release`，x/y 平移、遮罩 mx/my、锁定/自定义底图 ox/oy）、居中吸附辅助线、滚轮缩放（Shift 旋转）；既有 offscreen 测试覆盖拖拽端点、吸附、遮罩、图层替换、自定义背景取景 | 命中余量与跟手度属纯手感，需可见桌面 GUI 实测；offscreen 无法验证 |
| 切割自动选格式 | `jobs/gif_job.py` 批次分流；`crop_page.py` 格式下拉 | 已核对对齐：`crop_page` 按 `is_dynamic_file` 重载下拉（动态 GIF/MP4/WEBM，静态 PNG/JPG）；`compress_picture` 以 `is_animated` 判静态/动态，webp 静态保留格式，分流自洽 | 抠图贴图固定透明 PNG 属合理；背景切割链路待人工 GUI 核对 |

### 选源弹窗 `choose_update` 反汇编要点（供接续）
- 入参 `(parent, info)`；`info` 字段：`version`、`changelog`(list，`• ` 前缀)、`notes`、`size`(字节)、`method`、`sources`(双源标记)、`download_url`、`github_download_url`。
- 按钮：官网（默认 accept）/ GitHub（`dialog.done=2` 后 accept）/ 以后再说（reject）。
- 返回：reject→`None`；无 `sources`→原样 `info`；有 `sources`→选中来源标识（`github` / `site`）供下载 worker 取对应 URL。
- 文案：标题「发现新版本 v{version} · 当前版本 v{APP_VERSION}」；正文「官网和 GitHub 均支持本次更新。」「更新完成后会自动重启，请先保存作品。选择「以后再说」将在下次启动时再次提醒。」

### smart_gif 已提取参数（供接续，勿直接照写）
- `_sample`：缩到 80×80 RGBA int16；`_error`：误差 = `span*(mean(abs(diff)) + 0.012*mean(square(diff)))`，尺寸/loop 不符返回 None。
- 调色板颜色数：dense?160:240；候选 `(colors, rate)`：`(96,10)(48,7)(24,5)(12,3)(6,1)(3,0.01)`；scale `(1,0.8,0.7,0.6)`。
- gifsicle：`-O3 --careful --lossy=N`，超时 60s、轮询 0.08s。
- 帧率 `fps=min(20, len(ends)*100/ends[-1])`；容差 `tolerance=min(22, max(3, round(12*(length/limit-1))))`（非 alpha）。

## 实测前置准备清单（环境就绪后按序接续）

> 离线可静态核对的部分已完成（双源字段/选源/回退候选 + 单测）。下列各项必须在真实环境验证，未实测不合并、不留空壳。

### A. Steam 登录 / 上传 / profile 联调（对应挂起项 107、103）
- **前置**：本机 Steam 已装在非标准目录 `D:\myq\steam`（非 Program Files），账号 `wj5666619`（steamid `76561199528671569`，RememberPassword=1 / AutoLogin=1，客户端可自动登录）；本机 Chrome 159.0.8154.113；本地驱动同版本匹配，置于 `data/resource/drivers/`。
- **浏览器握手实测（2026-12-26 复测）**：Selenium 经 `profiles.directory/configure` 拉起持久 profile 的 Chrome，`https://steamcommunity.com/` 页面可达（标题「Steam 社区」）。干净环境下独立实例稳定存活；此前两次登录前自行退出，根因是上一轮残留脚本进程未清、两个实例抢占同一持久目录互相顶替（非驱动/版本/参数问题）。
- **真机登录联调（2026-12-26 通过）**：独立窗口首次手动登录（账号 `76561199528671569` / 🅔🅝），`steamLoginSecure` cookie 落盘；重开同一持久目录直接进入个人主页 `id/EN54188`，未要求重新扫码；`identify` 读到 17 位 steamid 与昵称，`save` 凭证 json 读写回一致。`identify` 仅在个人主页读 `g_steamID`/`g_rgProfileData`；上传编辑页读不到时容错跳过，不影响登录态留存。
- **日常 cookie 不可复用（2026-12-26 核实）**：日常 Chrome 运行中 `Default\Network\Cookies` 被强独占锁（只读/复制均 Permission denied），无法读出；且跨 profile 复用 cookie 需 DPAPI 解密重加密，链路脆弱并违背「不碰用户日常登录态」的隔离设计。持久 profile 不迁移日常 cookie，首次登录仍走弹窗手动登录。
- **驱动实测（2026-12-26）**：Selenium Manager 自动拉取 `googlechromelabs.github.io` 超时失败（exit 65，国内网络不可用）；已从 Chrome for Testing 直链 `storage.googleapis.com` 手动下载与 Chrome 159.0.8154.113 匹配的 `chromedriver.exe`，`_find_local_driver` 扫描命中；最小 Selenium 握手实测通过。驱动目录已排除出 git 与安装包（绑定本机版本，不随包分发）。
- **接线（2026-12-26 已落地）**：① `_new_driver` 用 `profiles.directory(browser)` 持久目录 + `profiles.configure(opt, folder)` 套参（扩展 CDP 分支同样用持久目录，保留 `--remote-debugging-port=0`）；② 登录成功（DOM 判据 `#files`/`#file` 不变）后 `profiles.identify` → `profiles.save` 落凭证，账号不一致仅告警不拦截；③ 收尾不删持久目录，`profiles.trim(folder)` 清缓存（含残留 `DevToolsActivePort`），未存凭证 `discard_unconfirmed`；④ `profiles.exclusive(browser)` 单实例锁包住 UploadWorker / GuideUploadWorker / WorkshopManagerJob 三个 run，跨进程防并发抢目录。`WorkshopManagerJob` 收尾补了 `_close_profile`。
- **验证顺序**：起浏览器 → 专用目录首次登录一次（扫码 / Steam Guard）→ `identify` 读到 17 位 steamid 与昵称 → `save` 落凭证；重开后免扫码、账号一致性一致。
- **上传链路**：用一个测试作品验证预览、删除、换展柜；登录识别 / 账号一致性校验通过后再把 `profiles` 正式接进 `uploaders._new_driver`。
- **管理面板真机只读探测（2026-12-26，未做勾选/删除/换展柜/上传）**：持久 profile 登录态复测有效，重开免扫码、`identify` 读到账号 `76561199528671569` / 🅔🅝 与凭证一致；`wj5666619-manager` 扩展在真实主页注入成功，标题「SteamCanvas 作品管理」，艺术/指南/工坊三 tab 齐全。艺术作品（`images/?browsefilter=myfiles`）读到 284 件、指南（`myworkshopfiles/?section=guides`）读到 2 件，均到终态文案，缩略图/详情链接链路可走。
- **工坊分类"读 0"根因（2026-12-26 真机已定位并修复）**：面板「创意工坊」tab（`publishedfilebrowsepopup/myworkshopitemsforshowcase/`）此前停在「正在核对…」看似读到 0。真机分步 fetch 对照：主页与 popup 均 200、账号匹配、选择器 `a.ugc[data-publishedfileid]` 命中 9 条、正文「Showing 1-9 of 284 entries」——选择器/登录/网络均正常。根因是串行翻页（284 条 / 每页 9 条 = 32 页，每页暂停 350ms）耗时长，短观察窗口内尚未加载完即被误判为卡住；60s 窗口内 284 条全部读出。已修：翻页暂停 350→150ms、翻页过程回写「第 p/N 页，已 n 件」进度、标题选择器从强依赖 `.workshopItemCollectionContainer` 回退到条目内 → `.workshopItem` 容器 → 旧容器路径（workshop 条目标题与缩略图是兄弟节点）。
- **遗留（未复刻）**：换展柜作品能力待复刻。真机只读深探（2026-12-26，经 socks5 代理 127.0.0.1:10808，主页/编辑页均 200）：
  - 编辑入口 `GET /id/<短名>/edit/showcases`（或 `/profiles/<17位>/edit/showcases`）；`g_rgProfileData` 带 url/steamid，`g_sessionID` 在页内。
  - 落库函数（游戏/物品/成就类已用）：`SetShowcaseConfig(eShowcase, purchaseid, iSlot, params)` → `POST g_rgProfileData.url + 'ajaxsetshowcaseconfig'`，公共字段 `customization_type/purchaseid/slot/sessionid`，`params` 按类型含 `publishedfileid/appid/item_contextid/item_assetid/title/replay_year`。
  - 选作品弹窗：`ShowcasePublishedFilePicker(elSlot, eShowcase, purchaseid, level, iSlot, 标题, strType, 副标题)`，iframe `g_rgProfileData.url + 'publishedfilebrowsepopup/' + strType + '/'`；`strType=myworkshopitemsforshowcase`（类型 12，我的工坊/艺术）/ `workshopitemsforshowcase`（类型 11，工坊）。iframe 内选中后回调全局 `window.OnPublishedFileSelected(publishedfileid)` → `PreviewShowcaseConfigWithSlotChange(eShowcase, purchaseid, level, iSlot, {publishedfileid})`。
  - **作品类回调只预览不落库**：`OnPublishedFileSelected` 未调 `SetShowcaseConfig`，只走 `ajaxpreviewshowcase`（预览片段回写 DOM）。真机映射：账号当前两个展柜块——type 17 成就展柜（14 槽，appid 781810/562220）、type 12 我的工坊展柜（15 槽 slot 0-14，appid 480，各挂 publishedfileid）；作品槽位按钮 onClick 形如 `ShowcasePublishedFilePicker(this.parentNode, 12, '0', 3, <iSlot>, '选择一个项目', 'myworkshopitemsforshowcase', '…')`。
  - **落库端点真机确认（2026-12-26）**：受控回写现有槽位抓包——作品类与游戏类同走 `ajaxsetshowcaseconfig`，body `appid / publishedfileid / customization_type / purchaseid / slot / sessionid`，成功响应 `{"result":1}`。整页 `edit/` 序列化路线未使用。
  - **浏览器端闭环已落地（已真机点验）**：`manager.js` 面板为工坊类（AppID 480）作品卡片加「上展柜」按钮；读编辑页 `#showcase_preview_12` 槽位占用，自动选首空槽（全满时提示覆盖编号），提交后核对 `result==1`。纯数据契约在 `services/workshop/showcase.py`（类型枚举/参数构造/槽位解析），离线单测 `test_showcase.py` 覆盖。真机幂等回写（2026-12-26）：从主页上下文 `g_rgProfileData.url` 直连 `ajaxsetshowcaseconfig` 提交相同字段组合，返回 `{"result":1}`、回读槽位未清空。面板按钮点击全流程真机跑通（190 件可点 → 全满覆盖确认 → 提交落库）。修复一处：`placeOnShowcase` 原先把含域名的完整 URL 传给 `request()`，而 `request()` 内部又拼 `origin`，导致 URL 重复拼接 `Failed to fetch`；已改为先取 pathname 相对路径再提交。摘除槽位（清空槽位）尚未实现。
  - **浏览器代理堵塞（2026-12-26 已解）**：此前 Selenium Chrome 未传代理参数，国内直连 Steam 社区超时（Python urllib 走代理、浏览器裸连）。已在 `common/net.browser_proxy_server()` 复用 `proxies()` 同一套判定（手动偏好→环境变量→系统代理），`uploaders._new_driver` 取到值即加 `--proxy-server=`；协议前缀（http/socks5）原样透传。离线单测 `test_browser_proxy_*` 覆盖。
- **品牌遗漏修正（2026-12-26）**：`wj5666619-manager/manager.js` 面板标题、`open.html` 弹窗标题、`manifest.json` 扩展名三处旧内部名 `wj5666619` 对外展示改为 SteamCanvas；DOM 钩子 `neko-workshop`/`#neko-logo` 与内部包名保留。

### B. smart_gif 智能压缩对标（对应挂起项 105）
- **前置**：放入 2~3 个真实导出 GIF（含透明背景、复杂动效），记录原始体积、帧数、总时长。
- **验收口径**：压缩后体积 ≤ 目标上限；帧数与总时长不变；画面无明显掉帧/色块爆炸；gifsicle `-O3 --careful --lossy=N` 二次压缩在合成 GIF 上先跑通不崩，再接真实素材对标。
- **已实测（2026-12-26）**：`optimize_gif` 在 6 个真实 GIF（122 帧/4870ms、5 段 29 帧/1940ms，约 1MB）上跑通，帧数与总时长全部不变、无掉帧；无损优化体积基本持平（0–0.7%），lossy=30 降 0.5%–29%、lossy=60 降 1.1%–36.1%，收益随画面内容差异大。**未接入默认压缩链路**：单档 lossy 无法自适应画质/体积（部分内容高 lossy 收益极小却可能掉画质），需上游 `_search` 多档网格搜索 + 帧块编码挑最优方案；有损画质是否可接受仍需肉眼/真实画面对标。
- **离线修复（2026-12-26）**：`search_best` 网格择优的失真误差此前误取自原始帧（采样误差恒定，择优退化成只按体积排序）；已改为读取优化后产物帧再算帧间误差，并补 spy 回归测试（`test_search_error_reads_optimized_frames`）。多档有损网格仍**未接入默认链路**，待真实素材对标画质后再启用。

### C. 画布图层内图片可调（对应挂起项 102）
- **前置**：可见桌面会话（Console），offscreen 无法验证命中区域与拖拽/缩放/旋转手感。
- **静态核对（2026-12-26）**：本地 `template_editor.Canvas` 已有旋转矩形命中 `_slot_at`、拖拽平移（x/y、遮罩 mx/my、锁定/自定义底图 ox/oy）、居中吸附辅助线、滚轮缩放（Shift 旋转 angle）；`test_studio.py` / `test_artwork_studio.py` 的 offscreen 用例已覆盖拖拽端点、吸附、遮罩、图层替换、自定义背景取景。
- **待 GUI 验证**：命中余量与真实鼠标跟手度、选区/预览在选中图层上不出错；与既有贴图编辑器手感一致。
- **可见冒烟（2026-12-26）**：offscreen 之外在可见桌面 `pythonw wj5666619_app.py` 启动，主窗口真实渲染（标题 v2.1.1）未崩、无启动崩溃；但该 PySide6 进程窗口 AX 不可达（GCU `listWindows`/PID 绑定均取不到可枚举窗口），无法经自动化截图、切页签或拖拽图层。画布手感只能在人工可见桌面逐点核对。

### D. 双源真实回退与打包发布（对应挂起项 106、109 实测部分）
- **前置**：第二个二进制托管渠道落点（官网/CDN 域名）；`version.json` 补 `github_download_url`（或官网 `download_url` 次源）。
- **验证**：联网下大包，主源失败能自动回退次源并通过校验；最后 PyInstaller 打包 + Inno 安装包 + Release，双端回归。
- **增量事务/验签未启用前置**：`release_spec`（Ed25519 验签）、`delta`（差分重建）、`guard`（守护）、`transaction`（事务编排）离线模块与单测已落地，但当前主链路仍是裸 exe 顶替/Inno 分流。验签接入需服务端发版清单带 `signed`/`signature` 并用私钥签名（本地只有公钥、无私钥）；差分增量需服务端 delta 生成器产出补丁，并确认自研差分格式与上游 `.pyc` 兼容。二者均待真机双源下载/回滚/`ready.tmp` 握手环境验证。

### E. 主页快照 / 一键切回（上游 v2.4，本地 C 批）实测准备

> 上游 v2.4 第四条：主页预设——一键导入当前主页预设并保存、可一键切回。本地离线已落地模型/存盘/捕获/回挂/界面，真机字段与登录态待可见桌面 + 已登录 Steam 环境验证。

#### 本地落点

| 环节 | 本地文件 | 状态 |
|---|---|---|
| 快照模型 + JSON 存盘（增/查/删/规整/构造，兼容旧版「槽位→ID」） | `services/workshop/profile_preset.py` | 离线单测覆盖；字段名待真机核对 |
| 捕获：打开 `/my/edit/showcases` 读槽位落盘，不改线上主页 | `jobs/profile_preset_job.py` | 选择器待按块核对（见下） |
| 切回：按快照逐槽 POST `ajaxsetshowcaseconfig`，`result==1` 判成功，可取消 | `jobs/profile_preset_restore.py` | 契约对齐 manager.js；回挂结果待真机验证 |
| 界面：保存快照 / 下拉切回 / 删除，保存后刷新列表，取消链路同时停两个任务 | `ui/pages/upload_page.py` | 已接线；待 GUI 点验 |
| 只读真机探针（不 POST、不改主页） | `scripts/probe_preset_snapshot.py` | 本轮新增 |

#### 契约基准（对照内置扩展 manager.js `showcaseSlots` / `placeOnShowcase`）

- 选择器：编辑页按块遍历 `select[name="profile_showcase[]"]`；块级选中值 = 展柜类型 `customization_type`，`dataset.purchaseid` = 购买 ID；预览根节点 `showcase_<idx>_previews`（空槽为 `showcase_<idx>_previews_none`），槽位在其下 `[data-slotjson]`。
- 端点：`<g_rgProfileData.url 去掉尾斜杠>/ajaxsetshowcaseconfig`；`url` 缺失时兜底 `/profiles/<g_steamID>/`。
- 表单字段：`customization_type / purchaseid / slot / sessionid / appid / publishedfileid`；`sessionid` 取 `window.g_sessionID`，身份须 `g_rgProfileData.steamid === g_steamID`。
- 成功判据：`JSON.parse(body).result === 1`；响应非 JSON / 限流 429 / 跳登录均按失败处理。
- 既有真机记录：账号当前并存 **type17 成就展柜**（14 槽，appid 781810/562220）与 **type12 我的工坊展柜**（15 槽 slot 0–14，appid 480）。类型是**块级**属性，不一定写在每条 slotjson 里。

#### 探针待真机回答的问题（先跑只读探针，再动模型/选择器）

1. slotjson 里实际有哪些字段？`customization_type / appid / purchaseid` 是否真实存在、键名是否与代码假设一致。
2. 类型是块级还是槽位级：若 slotjson 不含 `customization_type`，回挂类型必须从块级 select 取值，不能兜底成 type12。
3. 跨块槽位号是否重复：type17 与 type12 都可能从 0 编号；若重复，快照以 `{槽位号: 记录}` 为键会互相覆盖，需改成「块类型 + 槽位号」复合键。
4. 主页 `/my/` 上 `g_sessionID` / `g_rgProfileData.url` 是否可读；同步 XHR POST 同源是否被拦（manager.js 用异步 fetch，本地用同步 XHR）。

#### 实测步骤（环境就绪后按序）

1. **前置**：持久 profile 已登录（账号 `76561199528671569` / EN54188）；浏览器 + 本地驱动在位；代理经 `common.net.browser_proxy_server()` 透传；先在日常浏览器确认主页展柜当前排版（可截图留底）。
2. **只读探针**：`python scripts/probe_preset_snapshot.py`，把终端输出与 `temp/preset_probe.json` 贴回。核对上面 4 个问题；确认块级类型/购买 ID/槽位原始 JSON 与端点拼接。
3. **捕获核对**：界面点「保存主页快照」，对照探针结果核对落盘 `data/profile_presets.json` 的槽位、类型、appid、作品 ID；快照不应包含空槽/非法 JSON。
4. **备份对照下回挂**：先在主页留一份当前排版截图（探针输出即只读备份）；选一条快照点「切回这条快照」，逐槽观察进度与成功/失败槽位。
5. **回读校验**：切回后刷新编辑页/主页，确认快照槽位与线上一致；失败槽位要能在日志里列出槽位号，不静默成功。
6. **回退**：若回挂结果与预期不符，用探针读出的原槽位重新回挂（或在主页手工恢复）；快照删除不影响线上主页。

#### 风险与边界

- 切回只提交快照里记录的槽位；快照未覆盖的现有槽位不会被清空。摘除/清空槽位本功能不做。
- 成就展柜（type17）槽位若被快照，回挂必须带正确块级类型；类型未核对前不要把成就作品纳入快照。
- 连续回挂多槽注意限流 429；失败按槽位报错，不继续掩盖后续提交。
- 离线只校验参数构造与存盘；登录态、DOM 选择器、字段名、同步 XHR 与真实回挂结果均以真机为准，未实测不合并发布。

