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
| P1 | ✅ 资料页槽位 mockup 预览 | 在线站 | 五等分五格示意、背景切割页通栏示意均按真机反馈整块移除（2027-01-01 晚）；精选 630×354 / 截图 638×354 画幅并入规格裁切，四格 2×2 方砖由方块工具按 245×245 出图 |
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

### 视觉设计系统收紧（第三轮，2027-01-01）
- 崩溃修复：`ui/widgets/mockup.py` 把 `Qt.NoBrush` 误传给 `setPen`，离屏渲染画实心头像圆时抛类型错误并访问违规；改为 `setPen(Qt.NoPen)`。
- 代码清查：`build_nuitka.py` 补 `APP_EXE_NAME` 局部导入（F821）；清理 12 个未用导入（F401）、5 个未用局部变量（F841）、`render_variants.py` 未用 `%` 参数（F504）；`ruff --select F` 全绿。
- 桌面端 QSS（`ui/theme/apply.py`）：全局基线 13px；次要按钮去纵向渐变改纯色平涂，字重 / 内边距 / 圆角统一；卡片压平为单层 `veil` + 弱边 + 顶高光（圆角 16→14）；分组标题 10pt/600；补按钮 focus 焦点态、导航 hover 底、输入框内边距与 focus 强调边。
- 社区站（`website/index.html`）：卡片 hover 硬编码深色渐变改 `var(--glass-2)`（修浅色主题 hover 偏暗）；H1/H2 字重 900→800；光斑不透明度 .55→.42。
- 设计令牌与后续路线固化在 `docs/UI_DESIGN_SYSTEM.md`。回归：`pytest tests -q` 504 passed / 135 subtests。

### 页面骨架 / 入口卡片 / 站点对比（第四轮，2027-01-01）
- **统一页头**：新增 `ui/widgets/page_header.py`（主标题 `#pageTitle` + 副标题 `#pageSubtitle`，结构与间距归组件、颜色走 QSS 令牌）；背景切割 / GIF / 五等分 / 获取背景 / 社区五个模块页顶补标题 + 一句说明；上传页按约定不加。作图坊 / 上传菜单的大标题 `#menuHeading`、副标题 `#menuSubtitle` 一并纳入 QSS。
- **三层拖放区**：`dropzone.py` 由单层文字改为图标 + 标题 + 说明三层容器（`#dropIcon / #dropTitle / #dropHint`），圆角虚线仍自绘；`gif_page` 调用点同步改为三层文案，去掉失效的 `setAlignment`。
- **预览空态三层**：新增 `ui/widgets/empty_state.py`（`empty_label` / `empty_html`，图标 + 标题 + 说明，颜色继承主题不写死）。主预览 `preview.py` 的占位由单行自绘文字改为矢量图标（圆角虚线框 + 山形折线）+ 标题 + 说明；40 个作图坊工具的 `self.preview` 占位由单行孤字换成三层空态；联系表 / 拼版 / 方块 / 长图 / 指南预览等清空或无图分支的 `setText` 重置同步回到三层空态（`empty_html`），避免被单行文案盖回。
- **入口卡片收紧**：`choice_menu.py` 去掉局部写死的深色底 / 边 / 字，改为对象名选择器，颜色全部走令牌；标题字重 600、说明 muted、hover 用 `hover` 底 + `edge2` 边表达抬升，描边收一档到 `edge`。
- **社区站卡片 / 标签对比**：作品卡 / 功能卡 / 关于卡标题补字重 600；浅色主题下等级徽章（level-0…7）、可见性标签 `vis-tag`、精选标签 `pt-tag`、状态 pill（public/done/private/open）、警告徽章 `tab-badge.warn` 补深色字覆盖，避免浅底浅字对比不足；`tag--imp` 补浅色字。作品流 / 模板 / 展柜 / 资料 / 博客卡片均走 `var()` 令牌，深浅两套自洽。
- 新增离屏冒烟测试 `tests/test_ui_chrome.py`：页头文案、卡片标题与说明、拖放区三层落位。回归：`pytest tests -q` 507 passed / 135 subtests；`ruff --select F` 全绿；站点三个脚本块 `node --check` 通过。

### 站点空态图标 / 列表空态判定（第五轮，2027-01-01）
- **站点作品流空态补图标层**：`.c-empty .big` 图标位此前只定义了 CSS、渲染处未放图标。新增 `emptyIcon(kind)`（image / search / error 三款 stroke 线框 SVG，`currentColor` 随主题），接入作品加载失败（error）、暂无作品（image）、筛选与个人列表空（有搜索词用 search，其余 image）三处；CSS `.big` 改 flex 居中并给 SVG 定尺寸，响应式断点同步。后台守卫 `admin-guard` 是含输入框的登录框，不属于纯空态，未加图标。
- **桌面列表空态判定**：历史记录 `history_list`、评论 `community_comments`、命令面板 `command_palette` 已有单行占位提示，保留。其余左侧文件 / 图片清单（上传 / GIF / 作图坊各工具 / 社区作品流 / 抠图图层）**不另插列表内占位项**：占位项会污染 `count()` 计数与 `UserRole` 路径遍历、误启用开始按钮，且离线无法目检观感；空态由顶部三层拖放区或右侧三层预览 + 状态行承担。贴图图层 `layer_list` 为空时整表隐藏，无需占位。
- **写死 hex 三类归类**：① 色板下拉里贴到作品上的业务色（水印 / 边框 / 描边 / 抠像 / 网格 / 头像框等）保留；② `setStyleSheet` 字符串色经 `THEME_REMAP` 随主题映射，已覆盖；③ `paintEvent/QPainter` 自绘色不被样式表重映射，属下方待目检项，本轮不批量改动以免误改业务色。
- 回归：`pytest tests -q` 508 passed / 135 subtests；`ruff --select F` 全绿；站点三个脚本块 `node --check` 通过。

### 真机目检反馈修复（2027-01-01 晚）
- 五等分页时间轨空态文案区分「无文件」与「静态素材」：`TimelineWidget.reset(duration, static_mode=False)` 新增静态标志；静态图片 / 单帧素材下轨道提示改为「静态图片 / 单帧素材，无需选择片段」，不再误显示「导入视频后…」。`TimelineWidget` 仅五等分页使用，签名向后兼容。回归 508 passed / 135 subtests，ruff F 全绿。
- 五等分页补齐「清空素材」入口：`clear_quint_source()` 停预览/抽帧/录屏线程，复位预览、时间轨、取景、信息行与片段按钮；文件按钮改横排（选择 / 录屏 / 清空），与 GIF、上传页的清空操作一致。
- 五等分页整块移除「主页槽位示意」mockup（头部头像/昵称占位 + 五格槽位）：`quint_page` 删除 `ProfileMockupWidget` 挂载组与三处 `set_image` 调用及对应 import；背景切割页 `bg_mockup`（通栏示意）随后一并移除：`crop_page` 删除挂载块、`set_image` 与 import。`ui/widgets/mockup.py` 控件类与 `geometry.mockup_layout` 纯算术保留暂无调用方。回归 508 passed / 135 subtests，ruff F 全绿。
- 站点找回密码落地后直跳主页、无法重置：`onAuthStateChange` 原先只更新 `sbUser`，未识别 `PASSWORD_RECOVERY` 恢复会话。新增 `recovery` 认证态（新密码 + 确认新密码表单，`submitRecovery()` 调 `auth.updateUser({password})`）；回调按 `PASSWORD_RECOVERY` 事件弹出，启动 `getSession` 后再按 hash `type=recovery` 兜底。三块内联脚本 `node --check` 通过。后台白名单 / 邮件模板链接属 Supabase 配置，未离线核验。

### 发版 v2.2.18（2027-01-01）
- 回归：`pytest` 508 passed / 135 subtests，`ruff --select F` 全绿；打包产物 `--selftest-env` 通过（ffmpeg 9.0.2、onnxruntime、抠图模型、Chrome 就绪）。
- Release v2.2.18：`SteamCanvas-2.2.18.exe`（63.2 MB，66,231,020 B，sha256 d28d5506…）、`SteamCanvas-2.2.18-portable.zip`（153.0 MB，160,412,761 B）、`version.json`；main commit 66ac5c0，远端校验对齐；CF Pages 已重传，线上站点含 recovery 修复。

### 站点通知中心（2027-01-01，本地待部署）
- 公告区新增 Star 引导卡片（中英双语 `notif.star.*`）：标题 + 说明 + 强调按钮链 GitHub 仓库。
- 红点核查：未登录点通知弹登录、不进列表；轮询仅登录且偏好开启时启动；打开通知自动标记已读清角标。修复登出/建档失败被登出/注销时旧 `notifRows` 残留导致铃铛角标未清：`sbEnsureProfile` 未登录分支、`sbSignOut`、`sbDeleteAccount` 统一清 `notifRows` 并 `updateNotifBadge()`。

### 公告动态卡片 + 后台提权 + 访问码更换（2027-01-01，本地待部署）
- 两张公告（反馈渠道 / Star 引导）改为参与未读的动态卡片：已读集合存 localStorage（键 `community_announce_read_v1`），未读公告数并入铃铛红点；打开通知中心或「清空红点」后置为已读；未登录、通知偏好关闭时不计公告红点。卡片未读态为强调描边 + 左侧 Accent 条 + 标题红点。
- 后台用户列表补「设为管理员 / 取消管理员」按钮；后端新增 `set_admin(p_uid uuid, p_enabled boolean)` security definer RPC：自检调用者为管理员、禁止改自己、禁止收回最后一名管理员、目标须存在。概览统计补「管理员」数；管理员身份改徽章样式。
- 后台访问码更换：旧 `steamcanvas-admin-2026` 已下线，新码见 `admin.sql` / `schema.sql` 的 `redeem_admin_code`；两脚本与 README 已同步。远程库函数已经 Management SQL 通道落地并校验：新码在位、旧码位置 0；`set_admin` 已授权 authenticated。
- 校验：三块脚本 `node --check` 通过；本地静态服务首页与 logo/hero/QQ 群图均 200。

### 反馈渠道并列 Telegram 二维码（2027-01-01，已部署）
- 保留现有 QQ 群二维码，侧边栏联系卡与通知公告反馈区并列新增 Telegram 二维码 `assets/telegram-group.png`（@wj5666619，指向 t.me/wj5666619）；TG 竖版图用 `object-fit:contain` 不裁切，复用 `.zoom-qq` 点击/双击放大。main commit `4d05ca6`，CF Pages 已传，线上两处引用与图片均 200。

### 后台封禁改自定义时长（2027-01-01，已部署）
- 用户操作列原「封禁 / 封3天」两按钮合并为单个「封禁」入口，点击弹出 `ban-mask` 选择时长：1/3/7/30 天或永久；定时复用 `ban_user_until(uid, days)`，永久走 `banned=true,banned_until=null`。被封禁用户显示「解除封禁」。移除旧 `admin-user-ban` / `admin-user-ban-3d` 分支。main commit `2fe081e`，CF Pages 已传，线上复核弹窗与按钮就位、旧按钮已移除。

### 全站视觉重设计（2027-01-01，已部署）
- 设计语言由冷青蓝紫极光改为「中性炭黑 + 青靛强调」：暗色底 `#0b0d11/#12151c/#1a1e27`，浅色 `#f4f6f8/#fff`；强调色 `--acc:#5fd9c2`、`--acc-2:#7c8cf8`；光斑降饱和降不透明度。统一圆角档位（10/13/18/22）、卡片细边 + 柔和多层阴影 + 悬停抬升；导航毛玻璃条 + 活动项 pill 指示条；按钮/筛选/标签/弹窗/后台标签页/统计卡全部对齐新令牌。
- 体验项：新增「回到顶部」按钮（滚动超 420px 出现，平滑回顶）；卡片封面悬停放大、作者与互动统计行强化；作者主页头部大头像 + 等级 + 签名 + 统计 + 关注；收藏分组胶囊保留并对齐新样式。
- 保留全部 JS 逻辑、DOM id、事件钩子与 i18n，仅重做视觉层与少量结构增强。旧品牌 RGB（`79,209,230`/`167,139,250`）与旧 hex 全量替换。main commit `55f468b`，CF Pages 已传，线上复核首页/作品卡片/详情弹窗/博客新配色生效、旧色清零。后台表格/统计卡需登录会话真机目检。


### 待可见桌面 GUI 目检（offscreen 无法判定配色观感）
下列自绘色仍保留原有中性 / 对比配色，需在真实窗口逐套主题核对对比后再决定是否主题化：
- 棋盘格透明示意（`mask_editor`、`layer_list`、`template_editor`、`preview`、`cutout_page`）；遮罩压暗半透明黑；橙 / 黄功能强调色（出点手柄、播放头、未播完段、旋转把手）；压在亮把手 / 气泡上的深色内线；`cutout_page` 工具按钮内矢量图标。
- 社区页等 HTML 富文本 `<span style='color:...'>` 内联色同样不被样式表重映射，浅色主题下需目检说明文字对比度。
- 尚未逐主题真机核对：`template_editor` 占位引导虚线、`template_timeline` 轨道块与把手配色、`layer_list` 缩略图框线 / 眼睛 / 徽章。
- 本轮新骨架：五个模块页头标题 / 副标题在深浅主题下的字阶与留白、入口卡片 hover 抬升与弱边观感、三层拖放区与 40 个工具预览空态的图标对齐与留白；文件状态行（选完显示文件名）维持单行；左侧文件 / 图片清单不插列表占位项（计数与路径遍历风险），空态由拖放区 / 预览三层承担。

### 架构债（非本轮重构）
- `services/workshop/uploaders.py` 直接以 `QThread` 子类承载上传 worker 并发射 `Signal`，与「services 层不出现 PySide6」的规则存在历史偏差；迁移到 `jobs/` 属大重构，且已真机联调，未在本轮改动。

### 真机受限、不可离线落地
见 `UPSTREAM_ALIGNMENT.md`：浏览器登录态 / 真实上传与换展柜、双源下载回滚与增量验签、smart_gif 真实画质对标、主页快照回挂闭环，均需可见桌面 + 已登录 Steam 环境实测。
