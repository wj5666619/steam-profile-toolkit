# 同类项目调研与 UI 对照（Steam 主页美化工具）

> 调研时间：2026-12-31。范围：在线切割站、GitHub 开源桌面/脚本工具、浏览器扩展。
> 目的：提炼竞品优点与痛点，对照 SteamCanvas 现有能力，明确本轮 UI 一致性加固与后续可借鉴路线。

## 一、竞品清单

### 在线切割 / 设计站
| 项目 | 链接 | 核心做法 |
|---|---|---|
| Steam.Design（SAPIC） | https://steam.design/ | 背景链接入库，自动切 Artwork / Screenshot / Avatar / Workshop 各槽位；登录 Steam 同步库存 |
| Showcase Maker | https://showcasemaker.com/ | 三种展柜格式（Workshop 5×153 / Featured 630 / Split 506+100），≤5MB、自动 HEX21，成品 ZIP 按上传顺序命名，图层/模板/滤镜/文字/AI 动画，资料页 mockup 预览 |
| SteamProfile.io | https://steamprofile.io/ | Builder 分层 Background / Character / Animation / Text / Frame / Effects；7 万+ 背景库、605 套现成设计、作者与下载数；分步上传指南 |

### GitHub 开源桌面 / 脚本 / 扩展
| 项目 | 语言/形态 | 优点 | 局限 |
|---|---|---|---|
| Steam-Grunge（Huzzama） | PySide6 桌面 | 图层画布（拖拽/缩放/旋转/混合）、VHS/颗粒/调色、SteamGridDB 搜图、正确文件名导出、直写 Steam grid、备份/恢复 ZIP、项目存读、多标签、快捷键体系、字体导入、暗色终端风 | 面向库封面（grid），非个人主页展柜；生态小众 |
| SteamGifCropper（bbfox0703） | 桌面 | GIF 五等分、766 宽适配、gifsicle 后处理、尾位元 0x3B/0x21 切换、多片并排合并、共用调色板、FPS 差异告警 | 只做 GIF 切割/合并 |
| SteamProfileWorkshop（tyxkk2） | Python CLI | mp4/GIF 五格、产出可复查 manifest.json、离线不登录不读 Cookie | 无可视化 |
| SSImageTool（Dontplay0112） | CLI | 缩放补满、五等分、二进制改位；支持命令行批量 | 无界面、反馈弱 |
| SteamProfileCropper（leo1553） | 批处理脚本 | 裁剪位/尺寸可配置 | 无界面、新手门槛高 |
| SteamProfileTools（FuShengSense） | Tkinter 桌面 | 各类美化代码一键复制、常用站点直达导航 | 界面老旧、功能零散、无图片处理 |
| steam-design-tools（mtmzorro） | Chrome 扩展 | 市场/库存背景在主页实时预览、展柜替换本地图预览、提示当前尺寸 | 依赖浏览器与 Steam 页面 |

## 二、竞品共性优点（可借鉴方向）

1. **资料页 mockup 实时预览**：切割前直接看到成品在 Steam 主页槽位里的样子（在线站标配）。
2. **格式与尺寸明示**：每种展柜标注成品像素、用途与限制（5MB / 尺寸），并自动处理 HEX21、压缩到限内。
3. **成品打包**：多片按上传顺序命名的 ZIP，导出即可按序上传。
4. **图层与模板工程**：图层栈、可复用模板、文字/特效样式，项目可存读、自动保存、标记未保存。
5. **素材来源聚合**：背景库、现成作品、作者、下载数、风格检索，配合分步上传指南。
6. **低门槛反馈**：选中片段、导出结果、错误原因都有明确可见提示。

## 三、竞品共性缺点（本项目应避开）

- 在线工具：免费额度受限、导出常需 token/付费、需联网、素材要上传到第三方（隐私）。
- 脚本 / CLI：无可视化、错误反馈弱、新手门槛高。
- 老 GUI 工具：界面陈旧、功能零散、缺乏端到端流程。
- 多数只覆盖切割或单环节，不做从素材到上传发布的闭环。

## 四、SteamCanvas 对照现状

### 已具备（相对竞品的优势）
- **端到端闭环**：背景切割、五等分展柜、GIF 压缩/转换、抠图、贴图图层、模板编辑器、指南唱片、作品/工坊/指南上传、主页截图、作品管理扩展、社区作品画廊。
- **离线本地处理**：图片/动图在本机加工，不上传第三方；社区只分享成品。
- **完整界面体系**：7 套主题（含浅色）、毛玻璃卡片层级、顶部导航胶囊、Ctrl+K 命令面板、Ctrl+1…7 模块切换、Esc 取消、全局拖放路由。
- **素材与教学**：内置昵称字体生成器、文案模板、指南页；社区站含作品流、详情、评论、点赞收藏、关注、通知与后台。

### 后续可借鉴（按成本 / 价值排序，尚未落地）
| 优先级 | 项 | 参照 | 说明 |
|---|---|---|---|
| P1 | ✅ 资料页槽位 mockup 预览 | 在线站 | 五等分页五格示意、背景切割页通栏示意已落地；精选 630×354 / 截图 638×354 画幅并入规格裁切，四格 2×2 方砖由方块工具按 245×245 出图 |
| P2 | ✅ 多片导出 ZIP（按序命名） | Showcase Maker | 已核验：方块/长图按 `prefix_01` 序号编号，五等分按 part 顺序，背景切片保留官方原名 |
| P2 | ✅ 工程存/读 + 自动保存 + 未保存标记 | Steam-Grunge | `.neko` 模板存读与草稿恢复原有；本轮补 30s 定时自动落草稿 + 窗口标题未保存 `*` 标记 |
| P3 | ✅ 多标签多工程 | Steam-Grunge | 作图坊支持并行多个模板工程：标签栏新建 / 切换 / 关闭，同类型工程自动加序号；草稿按工程 `draft_key` 隔离，关闭脏工程有确认，外壳脏检查与关窗释放遍历全部工程 |
| P3 | ✅ 快捷键可自定义改绑 | Steam-Grunge | 快捷键集中在设置页：组合键录制、占用冲突检测、单项/全部恢复默认，覆盖写本地配置并即时生效；映射表见 `common.shortcuts` |
| P3 | 内置素材直达 | SteamProfile.io | 获取背景页已聚合 3 个第三方背景库入口；未内嵌网页以控制体积 |

## 五、本轮落地的 UI 一致性加固

### 桌面端（PySide6）
- 主题体系补语义化错误红 `danger`：深色主题 `#ff6b6b`、浅色主题 `#dc2626`；全局 QSS 新增 `QLabel[danger="true"]` 规则，错误文字随主题切换，不再写死红色。
- `THEME_REMAP` 补入 12 个仍散落的中性旧色（边框 / 输入底 / 面板 / 次要文字），切到浅色或彩色主题时不再残留深色块。
- 设置对话框登录错误标签改用 `danger` 属性，脱离硬编码 `#e06c6c`。
- 五等分页新增「主页槽位示意」缩略预览：按资料页五格展柜真实比例画出顶部头像 / 昵称条与槽位卡片，素材 cover 贴入；背景切割页新增「主页背景」通栏示意，素材铺满整幅、顶部条叠加；布局统一走 `media/geometry.mockup_layout`，预览与输出规格一致。控件 `ui/widgets/mockup.py`。
- 快捷键集中在设置页并支持自定义改绑：`common.shortcuts` 维护默认表与本地覆盖；设置页录制组合键、占用冲突检测、单项/全部恢复默认；主窗口 `reload_shortcuts()` 即时重建全局快捷键并刷新已存在编辑器 / 抠图页。
- 作图坊编辑器定时自动保存：空闲且有未保存改动时每 30 秒落草稿；主窗口按任一编辑器 dirty 状态在标题显示 `*` 未保存标记。
- 规格裁切补精选 630×354、截图 638×354 画幅，尺寸引用几何层 `SHOWCASE_PRESETS`。

### 网站（CF Pages 静态站）
- `:root` 补语义化 `--danger`（深色 `#f87171`、浅色 `#dc2626`）；10 处错误红统一改为引用变量，浅色主题下对比一致。
- 状态分类色（等级 / 标签 / 徽章 / 禁言）保留硬编码，按分类维持跨主题区分度。

### 验证
- 桌面端：`pytest tests -q` 499 passed / 135 subtests；7 套主题 QSS 均可正常生成、占位符全部替换。
- 网站：3 个内联脚本块语法检查通过。

## 六、2027-01-01 全量清查记录

### 基线复核
- 全量 `pytest tests -q`：502 passed / 135 subtests；`ruff --select F` 未用导入 / 未定义名干净。
- 分层规则复核：`jobs/` 零控件直接调用；`common/ media/ updater/` 未引入 PySide6（`services/workshop/uploaders.py` 的 QThread/Signal 为既有架构，见下方架构债）。
- 历史崩溃约束复核：56 处 `QImage(` 多行构造均已 `.copy()`；无裸 `except:`、无 `== None`、无可变默认参数；三处 B023 闭包均为同次迭代内同步调用，非真隐患。
- i18n 中英键一一对应；命令面板覆盖全部 7 大模块 + 常用工具；无遗留 TODO/FIXME/未实现桩。

### 本轮已落地（离线可验证）
- **联网标识（UA）刷新**：`common/net.py` 的桌面 Chrome 标识由陈旧的 `Chrome/120` 对齐到当前稳定通道 `Chrome/159.0.0.0`，平台骨架（Windows NT 10.0 / AppleWebKit / Safari）不动；`services/web_import.py` 两处写死的裸版本标识（`wj5666619/2.0`、`/1.5`）统一改用 `UA_CHROME`。社区 API 客户端保留 `SteamCanvas/<版本>` 的应用标识（符合 REST 习惯），未改动。
- **主题色重映射扩充**：特效面板行卡片、各编辑器手写的碎片化蓝操作按钮（主底 / hover / 深底面板 / 浅青字 / 强调边 / 标题与提示字）共 20+ 个写死色补入 `THEME_REMAP`，统一归到 `panel / button_active / button_hover / accent / accent_light / border` 语义，切浅色或彩色主题时不再残留深色块；新增映射目标键在 7 套主题中均非空。
- **全局控件样式补齐**：`apply.py` 全局 QSS 补 `QRadioButton` 指示器（圆环 + 选中强调色，与 outlined 复选框同一风格）；补 `QTabBar::tab` 圆角胶囊标签（选中态与顶栏导航一致），消除原生控件与玻璃风的不一致。
- **主题自检测试**：`tests/test_theme_qss.py` 覆盖——7 套主题 QSS 均可生成且无未替换占位符、重映射目标键在每套主题均存在、样例样式重映射后碎片色被替换；防止后续改动回退主题体系。

### 自绘控件配色接入（2027-01-01 第二轮）
- 按 `dropzone.py` 范式，把下列控件 `paintEvent/QPainter` 里的大块底色、主要文字、状态与选区框线改读 `theme_color(...)`：
  背景/面板底：`background_crop`、`crop_editor`、`mask_editor`、`template_editor`、`timeline`、`template_timeline`、`layer_list`；
  文字/状态：`timeline`（刻度/空态提示）、`template_timeline`（表头/行标签/槽位提示）、`layer_list`（选中/槽位/状态/禁用红）、`quint_preview`（槽位编号）；
  强调框线/把手：`preview`、`region_picker`、`effect_panel`、`layer_delegate`、`timeline`（选区/入点）。
- 新增自检：自绘语义键每套主题齐备；源码中 `theme_color` 兜底色均为合法 `#hex` 或命名色。

### 待可见桌面 GUI 目检（offscreen 无法判定配色观感）
下列自绘色仍保留原有中性 / 对比配色，需在真实窗口逐套主题核对对比后再决定是否主题化：
- 棋盘格透明示意（`mask_editor`、`layer_list`、`template_editor`、`preview`、`cutout_page`）；遮罩压暗半透明黑；橙 / 黄功能强调色（出点手柄、播放头、未播完段、旋转把手）；压在亮把手 / 气泡上的深色内线；`cutout_page` 工具按钮内矢量图标。
- 社区页等 HTML 富文本 `<span style='color:...'>` 内联色同样不被样式表重映射，浅色主题下需目检说明文字对比度。
- 尚未逐主题真机核对：`template_editor` 占位引导虚线、`template_timeline` 轨道块与把手配色、`layer_list` 缩略图框线 / 眼睛 / 徽章。

### 架构债（非本轮重构）
- `services/workshop/uploaders.py` 直接以 `QThread` 子类承载上传 worker 并发射 `Signal`，与「services 层不出现 PySide6」的规则存在历史偏差；迁移到 `jobs/` 属大重构，且已真机联调，未在本轮改动。

### 真机受限、不可离线落地
见 `UPSTREAM_ALIGNMENT.md`：浏览器登录态 / 真实上传与换展柜、双源下载回滚与增量验签、smart_gif 真实画质对标、主页快照回挂闭环，均需可见桌面 + 已登录 Steam 环境实测。
