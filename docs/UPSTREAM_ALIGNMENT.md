# 上游对齐记录（SteamNeko v2.2 / v2.3）

> 本地基线：`APP_VERSION=2.1.1`，与上游 main 源码 v2.1 行级 diff=0。
> 上游 v2.2 / v2.3 的 Python 源码**未提交到任何公开分支**，增量仅存在于编译安装包内的
> Python 3.13 `.pyc`。本文所有复刻要点来自安装包解包后的 `.pyc` 反汇编（结构 / 常量 / 调用名），
> 控制流需人工推断，涉及浏览器自动化与算法的部分必须在可运行 GUI + 真实 Steam 环境实测。

## 版本与发布物

- 上游仓库：`NYAGO666/SteamNeko`，default branch `main`（源码停在 v2.1）。
- release：v2.3（`SteamNeko-2.3-setup.exe` 216457016 B）、`SteamNeko-2.2-to-2.3.patch`（zip：`plan.json` + `exe.delta`）、`version.json`。
- 协议：MIT（Copyright 2026 五步猫 NYAGO666），本地 `LICENSE` 已保留上游版权声明。

## v2.2 / v2.3 功能点 → 本地落点

### v2.2
| 上游功能 | 本地落点 | 状态 |
|---|---|---|
| GIF 智能压缩：优先 5MB 目标、保留原尺寸与总时长、手动调参 | `media/image/smart_gif.py`（新增）；`jobs/gif_job.py`、`ui/pages/gif_page.py` 接入 | gifsicle 单档优化封装离线落地（`optimize_gif`，合成 GIF 保真度单测覆盖）；网格搜索/手写帧块编码待真实素材对标，链路未接入 |
| 背景切割按素材自动选格式（动态→GIF，纯静态→PNG） | `jobs/gif_job.py` 批次分流；`crop_page.py` 格式下拉；`cutout_page.py` 抠图导出 | 已核对对齐：`crop_page` 按 `is_dynamic_file` 重载下拉（动态 GIF/MP4/WEBM，静态 PNG/JPG）并选默认；`compress_picture` 以 `is_animated` 拦截动态图；抠图贴图固定透明 PNG。剩余仅背景切割链路人工 GUI 手感核对 |
| 作图坊艺术/精选展柜默认高度 824px，随底图调整 | `ui/widgets/template_editor.py` `blank_document` | 已落地（ART/FEATURE 默认 824，其余 944；随底图调整逻辑沿用既有 `_apply_base`） |
| 更新可选官网 / GitHub 下载源，两渠道均支持增量；增量不可用回退完整包 | `updater/manifest.py`、`jobs/update_jobs.py`、`ui/dialogs/update_source.py`（新增） | 双源字段解析、选源弹窗、主源失败回退次源候选已落地（离线单测覆盖）；真实双源下载/安装与增量事务待实测 |

### v2.3
| 上游功能 | 本地落点 | 状态 |
|---|---|---|
| 素材图层和图层内图片都可操作调整 | `ui/widgets/layer_list.py`、`ui/widgets/template_editor.py` | 未复刻 |
| Steam 登录凭证缓存本机、免每次扫码，保留一次性临时扫码 | `services/workshop/profiles.py`（文件层已落地+单测）；`jobs/steam_login.py`、`ui/widgets/steam_login.py`、`uploaders._new_driver` 浏览器接入待实测 | 文件层已落地，链路接入待实测 |
| 截图 Steam 主页（动图 + 静态图） | `jobs/profile_capture.py`、`ui/widgets/profile_capture.py`、`media/ffmpeg/profile_recording.py`、`upload_page.py` 接入 | 未复刻 |
| 管理 Steam 作品：预览 / 批量删除 / 直接更换展柜作品 | `services/workshop/uploaders.py` | 未复刻 |
| 优化压缩逻辑 | `media/image/smart_gif.py`、`batch_image.py` | gifsicle 二次优化封装已落地；多档网格搜索与帧块编码未复刻 |

### 更新事务架构（上游 v2.2 一整套，本地现有链路较简）
| 上游模块 | 职责 | 本地现状 |
|---|---|---|
| `updater/release_spec.py` | Ed25519 验签清单（`signed`/`signature`/`format="SteamNeko-public-1"`） | 无；本地仅 md5/sha256 完整性校验 |
| `updater/delta.py` | 自研 zip 差分重建（非 bsdiff）：`plan.json` + `exe.delta` + `files/`，RECORD `<II`(offset,size)，字面量块上限 1MB | 无；本地 ffmpeg 增量走 `extra_copies` |
| `updater/transaction.py` | 更新事务编排：选补丁、备份/替换/回滚、`apply.exe --apply-update` 拉起、`ready.tmp` 启动确认（120s 超时）、静默 Inno、`status.txt` | 无；本地 `updater/script.py` 仅写 bat 替换/安装 |
| `updater/guard.py` | 进程锁（msvcrt `apply.lock`）、阻塞进程检测（tasklist CSV）、等待退出、`user32.MessageBoxW` 通知 | 无 |
| `ui/dialogs/update_source.py` | `choose_update(parent, info)`：完整包 / 增量两源，官网 / GitHub 按钮 | 无 |

## 反汇编提取的关键常量 / 结构

- **release_spec**
  - `PUBLIC_KEY`（Ed25519 公钥 hex，32 字节）：`c83b5ea727a03d7f73fc8ee2e79f95f60de4930d961af4eb6dab6e2e9aefcb59`
  - `MAX_SIZE=838860800`，`MAX_MANIFEST=65536`；清单字段：`signed`/`signature`/`format`/`kind="inno"`/`version`（正则 `[0-9]+(?:\.[0-9]+)+`）/`notes`/`patches`（≤3 项，每项 `base`/`sha256`(`[a-f0-9]{64}`)/`size`/`from_sha256`）。
  - 依赖 `cryptography`（本地 `.venv` 当前未安装）；失败文案「发布清单格式或数字签名无效」。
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
  - **本地现状**：仅落地 `optimize_gif(src, dst, loss=None, cancel=None, timeout=60.0, poll=0.08)` 单档 gifsicle 封装（`-O3 --careful [--lossy=N]`，60s 超时/0.08s 轮询/可取消，失败返回 False 回退）；`compress_gif` 网格搜索、手写帧块差分编码与画质误差评估无法从字节码可靠还原，仍挂起；封装未接默认压缩链路（单档 lossy 无法自适应画质，高 lossy 可能悄悄损画质）。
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
3. 更新事务（delta 差分重建、回滚、启动确认、验签）依赖发版侧：本地无私钥（只能验不能签）、无 delta 生成器；`cryptography` 需补进 requirements。
4. 上游 `.pyc` 反汇编只能还原结构，控制流与边界条件需逐模块对照本地既有链路（`uploaders.py`、`update_jobs.py`、`script.py`）谨慎接入。

## 剩余项逐项评估（本轮复核）

| 项 | 上游落点 | 本端可还原性 | 阻塞原因 / 接续条件 |
|---|---|---|---|
| 浏览器持久 profile 接入 | `uploaders._new_driver` / `_start_browser` / `_close_browser`，接 `profiles.py` | 文件层已就位；浏览器启动路径与上游结构不同（本地未拆 `_start_browser`，Chrome CDP 用临时 mkdtemp） | 需真实 Steam 登录会话 + 可见 GUI 联调登录识别、页面等待、账号一致性校验；上传器是关键链路，未实测不合并 |
| GIF 智能压缩 | `media/image/smart_gif.py`（手写 GIF 帧块编码器 + 共享调色板 + 帧差分/容差 + gifsicle lossy 网格搜索） | 已落地 gifsicle 单档 `optimize_gif`（`_optimize` 流程：`-O3 --careful --lossy=N`，60s 超时/0.08s 轮询/取消 kill，成功判据 rc=0 且输出非空）；`_frames/_plan/_sample/_error` 流程可读；`_encode`（手写帧块、透明 mask、差分去重）与 `_search` 网格控制流无法从字节码可靠还原 | 无样例 GIF 对比体积/画面基准；多档网格搜索需在可运行环境用真实动图验证不超限、不掉帧后再写；当前封装尚未接入 jobs/UI 链路 |
| 双更新源 | `ui/dialogs/update_source.py` `choose_update(parent, info)`；清单 `download_url`(site) / `github_download_url`(github)；`update_jobs` 跨源回退 | 已落地：`manifest.update_sources/source_url` 解析双源、`choose_update` 选源弹窗（单源不打扰）、`UpdateDownloadWorker.fallback_url` 主源候选失败回退次源候选并去重；离线单测 `test_update_manifest.py` / `test_update_fallback.py` | 下载/安装属更新关键链路，真实双源下载、校验与回退仍需可运行环境实测；发布侧 version.json 需补 `github_download_url` 字段 |
| 增量更新事务 | `updater/delta.py` `transaction.py` `guard.py` `release_spec.py` | 仅验签侧可对齐公钥 | 依赖发版侧：本地无 Ed25519 私钥、无 delta 差分生成器；`cryptography` 未装；挂起 |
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
- **浏览器握手实测（2026-12-26 复测）**：Selenium 经 `profiles.directory/configure` 拉起持久 profile 的 Chrome，`https://steamcommunity.com/` 页面可达（标题「Steam 社区」）；`profiles.identify` 返回 **None**——持久 profile 为首次、无 steamcommunity cookie，**浏览器 web 会话未登录**（客户端登录态 ≠ 浏览器 web 会话）。当前无法在无人介入下自动完成 Steam Guard / 扫码。
- **日常 cookie 不可复用（2026-12-26 核实）**：日常 Chrome 运行中 `Default\Network\Cookies` 被强独占锁（只读/复制均 Permission denied），无法读出；且跨 profile 复用 cookie 需 DPAPI 解密重加密，链路脆弱并违背「不碰用户日常登录态」的隔离设计。持久 profile 不迁移日常 cookie，首次登录仍走弹窗手动登录。
- **驱动实测（2026-12-26）**：Selenium Manager 自动拉取 `googlechromelabs.github.io` 超时失败（exit 65，国内网络不可用）；已从 Chrome for Testing 直链 `storage.googleapis.com` 手动下载与 Chrome 159.0.8154.113 匹配的 `chromedriver.exe`，`_find_local_driver` 扫描命中；最小 Selenium 握手实测通过。驱动目录已排除出 git 与安装包（绑定本机版本，不随包分发）。
- **接线缺口（上传器关键链路，未实测不合并）**：`uploaders._new_driver` 现仍用 `tempfile.mkdtemp` 临时目录（每次重开都要重新登录 Steam Guard），收尾 `finally` 把临时目录 rmtree；尚未接 `profiles` 持久层。切换步骤：① `_new_driver` 用 `profiles.directory(browser)` 持久目录 + `profiles.configure(opt, folder)` 套参（扩展 CDP 分支同样用持久目录，保留 `--remote-debugging-port=0`）；② 登录成功（DOM 判据 `#files` 不变）后 `profiles.identify` → `profiles.save` 落凭证，并做账号一致性校验（当前仅告警，真实拦截待实测）；③ 收尾不删持久目录，改 `profiles.trim(folder)` 清缓存（已纳入残留 `DevToolsActivePort` 调试端口文件，避免下次 CDP 读到旧端口），未存凭证时 `discard_unconfirmed`；④ `profiles.exclusive(browser)` 单实例锁包住 run 段。`WorkshopManagerJob` 继承 `UploadWorker`，复用同一 `_new_driver`，一并生效。
- **验证顺序**：起浏览器 → 专用目录首次登录一次（扫码 / Steam Guard）→ `identify` 读到 17 位 steamid 与昵称 → `save` 落凭证；重开后免扫码、账号一致性一致。
- **上传链路**：用一个测试作品验证预览、删除、换展柜；登录识别 / 账号一致性校验通过后再把 `profiles` 正式接进 `uploaders._new_driver`。

### B. smart_gif 智能压缩对标（对应挂起项 105）
- **前置**：放入 2~3 个真实导出 GIF（含透明背景、复杂动效），记录原始体积、帧数、总时长。
- **验收口径**：压缩后体积 ≤ 目标上限；帧数与总时长不变；画面无明显掉帧/色块爆炸；gifsicle `-O3 --careful --lossy=N` 二次压缩在合成 GIF 上先跑通不崩，再接真实素材对标。
- **已实测（2026-12-26）**：`optimize_gif` 在 6 个真实 GIF（122 帧/4870ms、5 段 29 帧/1940ms，约 1MB）上跑通，帧数与总时长全部不变、无掉帧；无损优化体积基本持平（0–0.7%），lossy=30 降 0.5%–29%、lossy=60 降 1.1%–36.1%，收益随画面内容差异大。**未接入默认压缩链路**：单档 lossy 无法自适应画质/体积（部分内容高 lossy 收益极小却可能掉画质），需上游 `_search` 多档网格搜索 + 帧块编码挑最优方案；有损画质是否可接受仍需肉眼/真实画面对标。

### C. 画布图层内图片可调（对应挂起项 102）
- **前置**：可见桌面会话（Console），offscreen 无法验证命中区域与拖拽/缩放/旋转手感。
- **静态核对（2026-12-26）**：本地 `template_editor.Canvas` 已有旋转矩形命中 `_slot_at`、拖拽平移（x/y、遮罩 mx/my、锁定/自定义底图 ox/oy）、居中吸附辅助线、滚轮缩放（Shift 旋转 angle）；`test_studio.py` / `test_artwork_studio.py` 的 offscreen 用例已覆盖拖拽端点、吸附、遮罩、图层替换、自定义背景取景。
- **待 GUI 验证**：命中余量与真实鼠标跟手度、选区/预览在选中图层上不出错；与既有贴图编辑器手感一致。
- **可见冒烟（2026-12-26）**：offscreen 之外在可见桌面 `pythonw wj5666619_app.py` 启动，主窗口真实渲染（标题 v2.1.1）未崩、无启动崩溃；但该 PySide6 进程窗口 AX 不可达（GCU `listWindows`/PID 绑定均取不到可枚举窗口），无法经自动化截图、切页签或拖拽图层。画布手感只能在人工可见桌面逐点核对。

### D. 双源真实回退与打包发布（对应挂起项 106、109 实测部分）
- **前置**：第二个二进制托管渠道落点（官网/CDN 域名）；`version.json` 补 `github_download_url`（或官网 `download_url` 次源）。
- **验证**：联网下大包，主源失败能自动回退次源并通过校验；最后 PyInstaller 打包 + Inno 安装包 + Release，双端回归。

