# 迁移优先级与执行计划

> **【历史文档 · v1.2 起只作记录】** 拆分已于 v1.0 完成，`_legacy.py` 已删除，
> 文中"保留 _legacy 作对拍基准"的做法已被 `tests/golden/baseline.json` 取代
> （旧实现的结果一次性录制，`scripts/compare.py` 比对冻结金值）。
> 想改代码请直接看 `wj5666619/` 与 `ARCHITECTURE.md`，本文件不再维护。

> 配套 `ARCHITECTURE.md`（v2 结构）。核心方法论：**先建对拍台 → 复制不移动 → 逐字节验证 → 最后删旧**。
> 每个阶段是一个可单独回退的提交，出问题一把退回上一阶段。
> `[v2]` 标记处为评审后修订：对拍台提前、`geometry` 独立成阶段、`services` 提到 `jobs` 之前。

---

## 为什么自下而上，而不是从界面开始拆

直觉上会想先拆那 2,874 行的 `MainWindow`。风险最高：

- 拆分前没有测试基线，界面一改，验证只能靠手点；
- `MainWindow` 依赖几乎全部下层，下层没定型就拆上层，等于把 312 个属性重分配一遍之后还要再改一遍接口；
- 底层纯函数能**逐字节对拍**，这是整个迁移中唯一能拿到确定性反馈的地方。

顺序：**common → 几何 → 媒体 → 更新 → 服务 → 任务 → 主题 → 控件 → 页面 → 壳**。

---

## 阶段 0 `[v2]`：冻结 + 建对拍台（1 天）

`[v2]` **对拍台必须在本阶段建成，不能等媒体层写完再补。** 它是整个迁移期唯一的安全网。

| 项目 | 动作 |
|---|---|
| 备份 | git tag `v3.1-pre-split`；`wj5666619_app.py` 另存副本到仓库外 |
| 基线 | 按冒烟清单跑一遍，确认"现在是好的"，截图为证 |
| 入口 | 建 10 行薄壳 `wj5666619_app.py`；旧文件改名 `_legacy.py`，**不删** |
| 骨架 | 按 ARCHITECTURE 第 3 节建目录 + `__init__.py`，**不搬任何代码** |
| 对拍台 | `tests/golden/inputs/`（样本图/短视频）+ `tests/golden/expected/*.json`（指纹）+ `scripts/compare.py` |

### 对拍台的三层比对 `[v2]`

`scripts/compare.py` 只做一件事：`import _legacy` 与 `import wj5666619.xxx`，同参数各跑一遍，比三类结果。

| 层级 | 比什么 | 判据 |
|---|---|---|
| 像素级 | `PIL.Image.tobytes()` 的 sha256 | 完全相等（同机同 Pillow 版本下稳定） |
| 参数级 | ffmpeg 参数列表的 `repr` | 字符串完全相等（不要比输出视频字节，编码器可能非确定） |
| 文件级 | GIF 文件字节 sha256 | 相等（Pillow 保存无时间戳） |

**一个已验证的前提**：`_legacy.py` 里 `QApplication` 建在 `main()` 内（L8077），模块级无 Qt 副作用，所以 `import _legacy` 不会弹窗、不需要显示环境。对拍脚本可以直接 import 旧文件——这条路径是通的，不必用 subprocess 隔离。

**样本集是这次的基础设施，要一次做全**：512×512 重复纹理、奇数高度 449、极端宽高比（21:9 与 1:8）、带 alpha 的 PNG、动态 GIF、AV1/HEVC 短视频、中文与空格路径、含 `%`/`&` 的路径（给更新脚本用）。

**样本清单（复用到后面每个阶段）**：导入静态图 → 切四片；导入视频 → 切割；GIF 压缩；五等分静态；五等分动态 + 选区；拖放各页；主题切换；关窗后任务管理器无残留 ffmpeg；`--selftest`。

**回退**：删 `wj5666619/` 与薄壳，恢复 tag。

---

## 阶段 1：`common/`（1.5 天）

**内容**：`paths.py`、`cancel.py`、`net.py`、`json_store.py`、`proc.py`、`log.py`。

`[v2]` 内部顺序有讲究，不是随便排：

| 顺序 | 模块 | 为什么这个位置 |
|---|---|---|
| 1 | `paths.py` | 全局最底层，且现状埋着雷（`basename == "neko"` 判定在拆分后必然失效，见 ARCHITECTURE 10.3）。越早修，后面所有阶段的路径行为才可信 |
| 2 | `cancel.py` | `[v2]` **必须先于任何 worker**。现状 10 个 QThread 各写一遍 `self._cancelled`；令牌语义晚于 worker 落地，worker 就会各自长出一套取消逻辑 |
| 3 | `net.py` | `[v2]` 6 处裸 `urlopen` 各自拼 UA/timeout，是"重复配置"最典型的第二处。`updater/download` 与 `services/fetch` 都等它 |
| 4 | `json_store.py` | 7 处 `data/` 字面量收敛，后续模块的前置依赖 |
| 5 | `proc.py` | 子进程封装，`ffmpeg/run` 等它 |
| 6 | `log.py` | 崩溃钩子 + `ProgressSink` 协议，`services` 的同步函数靠它对外通信 |

**验证**：
1. 开发态启动，确认 `data/`、`settings.json`、`text template.json` 落在**项目根**而不是 `wj5666619/common`；
2. 打印一次路径解析结果与预期对照；
3. `net.py` 用 `tests/golden/inputs/` 里的离线 HTML 样本测解析，不联网。

**回退**：纯新增，旧文件仍持原实现，删新文件即可。

---

## 阶段 2 `[v2]`：`media/geometry.py`（0.5 天）— 本次拆分的技术支点

**为什么单独一个阶段**：`geometry.py` 零依赖（不许 import Pillow、不许 import subprocess），却是两条产出路径唯一的共同真相。它不落地，`image/` 与 `ffmpeg/` 拆开后就必然各自长出一份舞台数学，"预览 ≠ 输出"会原地复发。

**内容**：`View` 四元组与 `normalize_view()`（对应 L1193）、`stage_rect()`（view + 源尺寸 → 目标矩形，**现状不存在，是新增的唯一正确实现**）、`quint_segments()`（L1229）、`crop_box()`（L1469）、`calc_specs()`（L1483）、`source_size()` / `is_repeating()`。

**做法**：
1. 先把 `normalize_view` / `quint_segments` / `crop_box` / `calc_specs` 从旧文件复制过来，对拍通过（纯返回值比较）；
2. **再**从 `quint_stage_image`（L1207 的 Pillow 版）与 `quint_filter_graph`（L1237 的 ffmpeg 表达式版）里把"贴舞台"的偏移/缩放公式抽出来，比对两边的中间量，写成一个 `stage_rect()`；
3. 写 `tests/test_geometry.py`：随机 200 组 (src_size, view, canvas)，断言 `stage_rect` 的输出与 Pillow 实际裁切出的 bbox 一致，且与 ffmpeg 表达式算出的常量一致。

**这是整个迁移里唯一能"证明"预览等于输出的地方。** 第 3 步的属性测试比任何人工目检都有价值。

**风险**：ffmpeg 侧为了规避表达式兼容问题，可能对偏移做了取整（`round` 或 `floor`）。抽取时必须**照抄取整时机**，不能"顺便统一成浮点"。差异记进待办，拆完单独改。

**回退**：删 `geometry.py`，两侧仍用旧实现。

---

## 阶段 3：`media/image` + `media/ffmpeg`（2.5 天）

`[v2]` 两侧可并行，但都必须**只从 `geometry.py` 取数学**，且互不 import。

**先做 `ffmpeg/`**：`locate` → `run` → `probe` → `args`。`run_ffmpeg` 的进度解析一旦拆错，三个模块同时坏，所以先拆先对拍。

**再做 `image/`**：顺序 `crop` → `quint` → `gif` → `guide` → `sticker`。

| 模块 | 对拍方式 | 特别说明 |
|---|---|---|
| `image/crop.py` | 4 张输出图的像素 sha256 | 最容易对拍 |
| `image/quint.py` | `stage_image` 逐像素；`static_split` 5 段文件字节 | 拆完立即用阶段 2 的测试交叉验证 |
| `image/gif.py` | 保存后的文件字节 | `[v2]` 收两件原本分散的事：透明 GIF 末字节 hack（现住五等分模块却被指南调用）、末字节被改坏后如何安全带读尺寸帧数 |
| `image/guide.py` | 帧序列逐帧 sha256 + GIF 字节 | 纯 Pillow，单测友好 |
| `image/sticker.py` | 合成结果逐像素 | 坐标系与 quint 舞台无关，别硬套 `stage_rect` |
| `ffmpeg/args.py` | **参数列表字符串**，不比视频字节 | 编码器可能非确定 |
| `ffmpeg/quint_args.py` | 参数列表字符串 + 与 `static_split` 的段尺寸交叉断言 | 这里最容易"抄错一份数学" |

**硬规则**：只搬代码，不改逻辑。哪怕看到 `(w * 0.5 + 0.5) // 1` 这种可疑写法，也照抄、记待办。否则回归时分不清"拆坏"还是"改坏"。

**验证**：每搬一个模块，跑 20 组参数（含边界：512×512 重复纹理、奇数高 449、极端宽高比、旋转、缩放 0.2/4.0）。

---

## 阶段 4：`updater/`（1 天）

**先做**，因为纯逻辑、可离线测，且能立刻兑现两个高价值改造：

1. `script.py` 的快照测试：路径含空格 / 中文 / `%` / `&` 各一组，断言脚本行序列与控制流（等待、备份、回滚、清理）不退化。**本次拆分投入产出比最高的测试。**
2. `manifest.py` schema 化，把 `ffmpeg_url` / `ffmpeg_md5` 泛化成资产列表。

**验证**：假一个本地 http 目录，跑完整下载 → 校验 → 外置资产落盘流程。

---

## 阶段 5 `[v2]`：`services/`（2.5 天）— 必须早于 `jobs/`

`[v2]` **这里修正 v1 的一个顺序错误**：v1 把 `jobs` 放在 `services` 之前，但 `workshop_jobs.py` 要 import `services/workshop`，顺序反了，`jobs` 写不出来。正确顺序是 **services → jobs**。

**顺序**：`fetch/` → `workshop/`。

**`fetch/` 先做**：`urls` / `music` 是纯字符串处理，离线可测（把 HTML 样本存成 fixture）；`download` 依赖 `common/net`，已就位。

**`workshop/`（约 966 行）拆三步**：
1. **剥离壳**：`UploadWorker` 原封不动搬进 `services/workshop/`，仍是 QThread、不改信号 —— 先确认"搬家本身没坏"；
2. 拆 `wait.py` / `driver.py`（纯工具，低风险）；
3. 最后拆成 `artwork.py` / `workshop_chat.py` / `guide.py`，信号改成注入的 `ProgressSink` + `CancelToken`。

分三步的好处：第 3 步出问题可以停在第 2 步 —— 结构已改善（壳分离、工具可测），功能没动。

**验证**：`--selftest` 覆盖"打包后浏览器能起 + 扩展能装"；上传流程人工各跑一次。

---

## 阶段 6：`jobs/`（1 天）

**内容**：`base.py` + `crop_job` / `gif_job` / `quint_job` / `workshop_jobs` / `fetch_job` / `update_jobs` / `preview_jobs` / `player`。

`[v2]` 到这一步 `media` 与 `services` 都已定型，`Job` 基类可以一次覆盖全部 10 个任务，不必分两批。

**收益验证**：
- 各任务类行数明显下降（重复的信号声明与取消逻辑被抽走）；
- `QuintRequest` 落地后，`start` 覆盖 `QThread.start()` 那类错误在类型层面不可能再犯。

**风险点**：进度百分比的算法在 worker 间不同（有的按段均分、有的按选区时长）。抽基类时**不要把进度计算也抽象掉** —— 进度是各任务自己的业务，基类只管"发信号"。

---

## 阶段 7 `[v2]`：`ui/theme/`（0.5 天）

`[v2]` 从独立层降为 `ui/` 子目录，但**仍排在 widgets 之前**，因为 `theme_color()` 被 3 个自绘控件引用。

**验证**：六个配色逐个点一遍，确认默认主题下外观零变化。这条最容易回归：`_orig_stylesheet` 的捕获时机依赖控件创建顺序。

---

## 阶段 8：`ui/widgets` + `ui/dialogs`（1.5 天）

机械搬运，风险集中在两个历史坑：

1. **`sticker_editor` 剥离**：约 230 行鼠标数学（八向缩放、旋转、未旋转坐标系反算）从 `PreviewWidget` 拿出时，`_place`（绘制原点与缩放）这份共享状态必须明确归属。建议留在 `preview`，编辑器通过回调读 —— 否则两边各存一份，缩放后坐标就漂。
2. **`QImage` 生命周期**：现状多处靠 `.copy()` 防 `bytes` 被 GC 后悬空（v2.8 崩溃根因）。搬到 `media/image/*` 后，只要转换发生在纯模块里（PIL → bytes），转 `QImage` 的地方必须仍在 UI 侧且带 `.copy()`。**写进 `media/image` 的"不负责什么"：它不产出 Qt 对象。**

---

## 阶段 9：`ui/pages`（3 天）— 一次一页，从最小开始

顺序：**获取页 → 压缩页 → 裁切页 → 五等分页 → 上传页（最大，含三个子页）**。

每拆一页固定五步：

1. 新建 `pages/xxx_page.py`，继承 `QWidget`，构造时自建全部控件（把 `_build_xxx_page` 整段搬过去）；
2. 该页 handler 搬进去，`self.xxx_widget` 改成本页字段；
3. 页内状态收进 `ui/state.py` 的 dataclass；
4. 实现四件契约：`title` / `accepts` / `accept` / `shutdown`；
5. 在 shell 注册，删掉 `MainWindow` 里对应的构造函数与 handler。

**每拆一页立即验证**：该页全部功能 + 拖放 + 关窗清理。不要连拆三页再一起测。

**跨页耦合的四个已知点**（拆之前想清楚，别硬搬）：

| 现象 | 本质 | 处理 |
|---|---|---|
| `_build_ui` 末尾统一设置 4 个输出目录 | 输出目录是共享默认值 | 移到 `AppContext.output_dir`，页面构造后向它取 |
| `switch_mode(index)` 里顺手 pause 指南预览 | 切页副作用 | 页面暴露 `on_hide()`，shell 切换时调用 |
| `cancel_worker()` 用 `stack.currentIndex()` 判断改哪个进度条 | 壳知道页面内部控件 | 页面暴露 `on_cancel()`，自己更新自己的文案 |
| `dropEvent` 按 index 分发到 4 个方法 | 壳知道每页收什么 | 契约 `accepts` / `accept` |

**上传页再拆一层**：三个子页（类型选择 / 文件列表 / 指南）用子 `QStackedWidget`，对外仍是同一套契约。

---

## 阶段 10：`app/` + 收尾（1 天）

- `app/context.py`：`AppContext` dataclass（四个字段，见 ARCHITECTURE 7.2），页面一律构造注入；
- `app/shell.py`：只留导航 / 拖放路由 / 关窗，**不超过 400 行**；
- 删除 `neko` 之外的旧实现（`_legacy.py` 留到本次发版之后）；
- 更新 `wj5666619.spec`：hiddenimports（selenium 子模块、websocket-client、imageio_ffmpeg）与 datas（`qtbase_zh_CN.qm`）；
- 扩展 `--selftest`：路径解析 / 双资源通道 / ffmpeg / Qt 翻译 / 浏览器与扩展；
- 把顶部 62 行历史修复记录迁到 `docs/CHANGELOG.md`；
- 实测一次完整更新：旧版 → 新版（外置 ffmpeg 不变更、变更各一次）。

---

## 阶段依赖关系 `[v2]`

```
P0  基线 + 对拍台 ★
 └→ P1  common（paths → cancel → net → json_store → proc → log）
     └→ P2  media/geometry.py ★
         └→ P3  media/image ‖ media/ffmpeg
             ├→ P4  updater
             │   └→ P5  services（fetch → workshop）
             │       └→ P6  jobs
             │           └→ P8  ui/widgets + dialogs
             └→ P7  ui/theme ─┘
                 └→ P9  ui/pages
                     └→ P10 app + 收尾
```

P3 的 `image/` 与 `ffmpeg/` 可并行；P4 与 P3 也可并行（互不依赖）。
**P6 必须晚于 P5**（`workshop_jobs` 依赖 `services/workshop`）。**P9 必须最后**，它依赖前面全部定型。

---

## 两个坚持

1. **每阶段一个提交，可回退。** 拆分期间不做"顺手重构"，发现逻辑问题记下来，拆完单独改。
2. **能对拍就对拍。** 像素比 sha256、参数比字符串、GIF 比字节 —— 只要不依赖人眼，就能守住"只搬不改"。
