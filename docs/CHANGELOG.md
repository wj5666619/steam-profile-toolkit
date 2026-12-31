# CHANGELOG

## v2.2.15

- 桌面端：修复「点阵」「配色卡」两个工具点击导出保存时，因缺少文件对话框导入而抛 NameError 闪退的问题。
- 桌面端：社区登录凭据静默续期拿到新 token 后写回本地会话，避免下次启动沿用过期 token、或重复走一次刷新。
- 清理未使用的导入与局部变量；下载完整性判断的布尔表达式补上显式括号，消除优先级歧义。
- 桌面端：后台抽帧 worker 保存 ffmpeg 进程句柄，取消时可立即终止子进程，避免卡在管道读取时残留进程。
- 桌面端：裸 exe 顶替更新在等主进程退出后，补等同名 exe 镜像全部消失再空等 2 秒，避免单文件引导进程晚退攥住句柄导致备份 / 覆盖失败。
- 上传 / 社区 / 校验等模块捕获异常后重抛时补回原始异常链（`from e`），排障可追溯根因。
- 桌面端：图像调节的色相旋转原先走 HSV 转换会丢弃原图透明通道，对带透明底的 PNG 调色相后透明区域被填成不透明；现已保留原 alpha 通道。

## v2.2.14

- 桌面端：修复作图坊裁剪 / 删除图层后，裁剪前保存的整张原图副本缓存未随图层释放，反复裁剪、删图层会持续累积占用内存的问题。

## v2.2.13

- 桌面端：作图坊工具选择菜单改为可滚动的双列卡片网格，标题与说明同卡显示；修复长菜单被视口压缩成空边框、说明文字被挤没的问题。上传与管理菜单同步采用同款卡片布局。

## v2.2.12

- 彻底移除站内私信功能：关闭导航、创作者主页与后台的私信入口，移除私信弹窗、收发与会话列表逻辑；后端同步删除私信表、相关 RLS 策略、限流触发器与未读计数函数。
- 互动通知保留点赞、收藏、评论、提及、关注类型；账号注销流程不再涉及私信数据。

## v2.2.11

- 品牌视觉：桌面端窗口 / 任务栏 / 头像、浏览器扩展图标与官网 Logo、分享图全套替换为原创六边形玻璃徽章（画布面板 + 笔刷，青→紫渐变）。
- 官网：首页能力标签墙改为无缝滚动横幅并可展开网格；更新日志收拢为单栏手风琴；修复登录后导航按钮文案未按当前语言切换的问题。

## v2.2.4

- 桌面端：作图坊新增「昵称字体」，本地生成花体、粗体、粗斜体、脚本、黑板、等宽、圆圈、上标、倒转、下划线、删除线等装饰字体，一键复制，不再依赖外部站点；中文与表情保持原样。
- 桌面端：新增「文字展示柜」，多行昵称 / 简介排成主页展示图，可调画布尺寸、字号、对齐、行距、文字色、背景色与描边，支持透明底并导出 PNG。
- 桌面端：新增「像素点阵」，在点阵上亲手绘制像素小图，支持擦除、反色、清空、前景 / 背景色与透明底，按格边长导出 PNG。
- 桌面端：颜色选择按钮按底色明度自动配对比文字与边框，浅色主题下不再出现白字糊底。
- 官网：首页能力标签补齐昵称字体、文字展示柜、像素点阵；工具徽章不再写死工具数量。

## v2.2.3

- 桌面端：下载的 .neko 模板包可一键载入作图坊，继续微调、替换素材或导出；损坏的模板包会被拒绝并提示。
- 桌面端：社区页未选中作品时，点赞 / 收藏 / 下载 / 打开按钮置灰，避免空选操作。
- 桌面端：界面说明与强调文字配色跟随所选主题，切换深色主题不再残留固定灰蓝色。
- 官网：展柜编辑器等小按钮统一为玻璃风，不再落到浏览器默认白底；放开统计 beacon 的 CSP 拦截；展柜侧栏输入框与占位文案收拢，避免被按钮截断。

## v2.2.2

- 桌面端：社区登录时若账号邮箱尚未在官网确认，给出明确提示（不再误报邮箱或密码不正确），引导先完成邮件内的确认链接。
- 官网：背景页接入第二数据源 SteamProfile（静态 / 动态背景），服务端与原源聚合去重；筛选新增「静态背景」，并补充官方点数商店、SteamProfile、Showcase Maker、Steam Card Exchange、steam.design 等外部资源入口。

## v2.2.1

- 作图坊外观特效新增「亮度」「对比度」「色调」三个滤镜：亮度、对比度按百分比调节，色调可按强度叠加自定义颜色，便于给背景压暗以便叠字、或做整体氛围调色；新特效在特效面板自动列出，可与既有发光 / 描边 / 阴影 / 模糊叠加。

## v2.2.0

- 桌面端：作图坊特效面板新增「模糊」外观特效，可对单个图层做高斯虚化，半径可调；拼版与简介排版能力落成纯函数底座（网格 / 横排 / 竖排 / 窄条多图拼版、昵称 / 状态 / 简介三行文字模板），供后续模板库与导出包复用。
- 官网：作品列表改为分页 + 「加载更多（剩余 N）」，首页新增热门标签云（点击直达对应标签筛选）；搜索框记忆最近 8 条历史，可点选回填、单条删除；作品标签字段做非数组容错，避免异常数据把列表打挂。
- 官网打磨：控件热区统一到 36px，空态与错误态文案/配色对齐，品牌 logo 预加载，筛选 / 排序 / 题材 / 标签切换时翻页状态自动归位。

## v2.1.9

- 成就展柜编辑器：粘贴第三方网页链接批量提取成就/物品图标，素材按游戏分组、两格互换，接入 Steam 游戏搜索与在线拉取代理。
- 健壮性：作品加载失败自动退避重试一次；头像/封面加载失败回退品牌图不再裂图；注册邮箱放行网易 163/126/yeah/188、QQ、Gmail。
- UI 与性能：中宽屏导航不再折行，筛选/标签按钮统一热区与按压反馈，错误与空态区分配色，评论、关注、通知等列表头像补懒加载。
- 后台：用户列表支持手动设置创作者头衔（新人 / 青铜 / 白银 / 黄金 / 铂金），头衔以档案为准、不被自动聚合覆盖。
- 官网：作品详情弹窗改为宽幅左右两栏，左侧主图完整展示，右侧为作者、简介、标签与操作。
- 修复「我的收藏 / 关注 / 作者主页」等个人视图停留在某板块时，模板、背景等类型作品被板块类型筛选裁掉的问题；后端计数原子自增、发帖/评论限流、通知与消息管理员读策略已落地生产库。
- 成就展柜拉取链路加固：网页解析对反爬拦截 / 超时 / 无法连接分别返回可读提示并对齐浏览器 UA 与语言头，上游 403 不再落到通用 502 空白报错；在线成就清单缺 Steam API Key 时明确提示降级，可改手动上传或粘贴图标直链。
- 在线成就清单已接入 Steam Web API Key（仅服务端注入，不下发前端），可按游戏一键拉取成就图标；代理错误响应不进缓存，避免旧失败结果在 CDN 残留。
- 成就展柜素材池重排：游戏搜索结果与成就图标紧邻，第三方站点链接折叠收到底部；素材支持双击直接填入空格、拖拽到格摆放，单击选中点格与互换位置保留。
- 打包修复：Inno 安装包补铺外置 gifsicle.exe（便携包本已携带），避免安装包安装后 GIF 无损二次优化因组件缺失被静默跳过；外置 ffmpeg/gifsicle 仍固定位于 `data/bin/`。
- 成就展柜编辑器重排：素材图标网格下移为全宽素材带、多列自适应铺开，左栏只保留上传/链接/网页解析/游戏搜索，右侧为展柜预览。

## v2.1.8

- 官网：作品列表加载改为骨架屏占位，卡片滚动进场过渡；按钮、输入框、筛选与下拉统一圆角、过渡与按压反馈；Supabase 前端库增加备用 CDN 回落，主源失败不再白屏。
- 桌面端：主题与官网对齐，主操作按钮青→紫渐变，卡片、药丸、输入框圆角档位统一。

## v2.1.7

- 修复登录后头像仍显示品牌兜底图：access_token 过期后用 refresh_token 静默换新再重试，不再因 401 放弃刷新；资料拉取失败时头像直链是公开资源，仍用会话已存链接重建本机头像缓存；头像解码失败时保留原始图片字节作为退路，避免一直兜底默认图。

## v2.1.6

- 修复登录后桌面端账号页 / 关于页头像不显示：头像下载后用 Pillow 解码统一转存为 PNG 缓存，并按内置品牌图兜底；修复标题栏与任务栏 logo 空白，图标随程序内置并设置应用用户模型 ID，裸 exe 也能正确显示。
- 官网新增「开源」页：展示个人 GitHub 项目（简介、语言、星标与仓库链接）；导航栏登录后在用户名旁显示头像，头像失效自动回退品牌图。
- 官网与桌面端「获取背景」页新增第三方背景库在线浏览入口，挑好后复制资源链接回到本页下载。
- 桌面端主操作按钮统一为主题强调色实心样式，与玻璃描边次要按钮拉开层级，切换主题时跟随变色。

## v2.1.5

- 社区账号登录错误提示：账号或密码不正确时明确提示「邮箱或密码不正确」，不再只显示裸 HTTP 400；其它服务端 4xx 回传后端可读原因，网络连接问题仍走统一网络异常文案。

## v2.1.4

- 社区账号登录：设置 → 账号页用官网社区账号邮箱密码登录，同步官网头像到关于页与右上角按钮；启动时静默拉取最新昵称与头像，退出登录即清除本机会话与头像缓存。
- 官网新增隐藏管理员后台：作品隐藏 / 公开 / 删除与录入、评论删除、举报处理、用户封禁 / 解禁；访问码提权后进入，非管理员不可见。
- 移除内置演示背景，背景广场仅展示社区作品；题材下拉按标签聚合。
- 桌面端体积压缩：裁剪未用的 Qt 模块与 PIL 插件，抠图模型 INT8 量化，便携包整体瘦身。

## v2.1.3

- 作品管理：工坊工具产出物可直接挂到个人工坊展柜，自动选空槽或确认覆盖。
- 浏览器上传/管理链路统一走设置代理，修复国内直连 Steam 社区超时堵塞。
- 错误文案收口：背景切割、五等分、预览抽帧、抠图、模板渲染、网页导入，以及各页面图片打开/目录创建/尺寸读取等本地任务的异常统一走 `common/net.describe()`；文件/组件缺失、连接被拒、超时、SSL 握手失败给出可读原因，其余保留原始文案，不再把底层异常直接抛给用户。
- GIF 压缩：动画链路接入 gifsicle 无损二次优化（`-O3 --careful`，不加 lossy），产出更小才替换；不可用、失败、超时或更大都回退当前产物，不破坏已编码结果。
- 崩溃日志按大小轮转：超过 256KB 只保留尾部最近 64KB，避免长期运行后无限累积。
- 配置与文字模板改为原子写（先写 `.tmp` 再替换），崩溃/断电不会留下半截 JSON；损坏文件仍静默降级，不崩在启动阶段。
- 更新器 bat 统一用 CRLF 换行（cmd 对 LF 解析 goto 标签不可靠），顶替脚本与安装包脚本口径一致。
- 上传浏览器接入持久 profile：登录态与账号凭证留在本机专用目录（Chrome / Edge 分目录），下次上传免重复扫码；收尾只清可再生缓存、不删除已保存登录态；未存凭证时才丢弃临时 profile。单实例锁避免并发任务抢占同一浏览器目录。真机联调通过：独立窗口首次登录后重开直接进入主页、免扫码，识别到本机账号与昵称；与日常浏览器隔离，不读取其登录 cookie。
- 补充 `describe()` 异常分类、gifsicle 不可用兜底、配置损坏降级与保留其它键、更新脚本标签与安装包判定的离线用例。
- 品牌收尾：主窗口标题与打包产物 exe 文件名由旧内部名改为 SteamCanvas（作者版 SteamCanvas-author.exe）；更新器等待与启动兼容新旧两个产物名，旧版本升级不会卡在启动。

## v2.1.2 修复版

- GIF / 视频转 GIF：ffmpeg 组件缺失或输入文件被移动/删除时，日志给出可照着处理的中文原因；失败/取消项进度不再误显示 100%，回退为 0%。
- 检查更新：清单源在 Release 资产缺失时回退 main 分支 raw 源；检查与下载链路统一走设置里的代理；TLS/SSL 握手失败时给出「代理或网络拦截了加密连接」的明确提示。
- 关于页与右上角头像统一复用公共加载逻辑，资源缺失时正确回退占位，不再两处口径不一致。

## v2.1.1 复刻增强版

基于上游 SteamNeko v2.1 的本地复刻与增强：

- 环境自检纳入抠图模型、onnxruntime、本机浏览器（Chrome / Edge）到位检查。
- 抠图缺模型或缺运行库时给出可照着处理的中文提示，入口按钮相应禁用，不再抛底层异常。
- 启动时自动检查更新默认关闭，可在「设置 → 检查更新」里打开；偏好持久化到 `data/settings.json`。
- 依赖拆分为运行 / 打包两份，提供一键建环境脚本与启动器，补充源码运行与打包文档。

## v2.0

- 网站上线：steamneko.top
- 增加作图坊

## v1.5 本地测试

支持图层双缩略图、图片与蒙版解除关联、模板撤销和重做、文字描边及抠图按住对比。

指南恢复经典界面，模板创作支持系统字体、双击编辑文字、图层拖动排序、高清预览与透明圆环。新增可编辑的图层蒙版，支持自由套索、形状组合、画笔修边和羽化。

> 本文件承接原 `steam_crop_app.py` 顶部的修复史。这些条目不是纪年，而是**活的架构约束**：
> 每条都对应一处被踩过的坑，改相关代码前先读一遍对应条目。

Steam 工具箱：把 Steam 个人资料背景做成可上传的素材。

| 模块 | 功能 |
|---|---|
| 背景切割 | 复刻 steam.design 的四种切片（静态 Pillow / 动态 ffmpeg） |
| 压缩/转换 GIF | 拖入 GIF 或视频，保持原始尺寸，按帧率 + 颜色数压缩 |
| 切割五等分 | 复刻 SteamVideoCut，770×449 画布切 5 段 GIF，最高画质 |
| 获取背景 | 解析素材链接，批量抓取 |
| 上传引导 | 艺术作品 / 创意工坊 / 指南，Selenium 自动化 |

全局约定：内嵌/外置 ffmpeg 统一走 `media.ffmpeg.locate`；所有子进程带 `CREATE_NO_WINDOW`；
所有耗时任务在后台线程执行，通过信号驱动界面。

---

## v4.0 — 界面重构：圆角 + 毛玻璃 + 更新后自动重启（对外 1.3）

- 全局样式改成半透明叠层的毛玻璃：卡片填充 = text 色的 3%~7% 纵向渐变，1px 10% 透明度描边，
  卡片圆角 14px / 控件 10px。**没有**用 DWM 的背景模糊：那要靠系统合成器，
  出问题就是整窗全黑，而叠层方案在任何主题、任何机器上表现一致。
- 主题表保持六个，默认回到「经典 Steam」；「樱粉猫娘」更名为「樱花粉」。
  玻璃层是按当前主题的 text 色算透明度的，所以换到任何主题都自动成立，不绑某个配色。
- 分组标题做成压在上边框的圆角药丸；卡片里再套的卡片（自定义贴图 / 导出选项 / 手动取景）
  自动退成普通小字，靠 `QGroupBox QGroupBox::title` 后代选择器区分，页面代码不用标注。
- 顶栏五个导航按钮改胶囊样式（走 `QPushButton[role="tab"]`，颜色跟主题走，不再硬编码）；
  右上角齿轮换成 app.png 裁成的圆形头像（QSS 的 border-radius 裁不到 setIcon，圆形要自己画）。
- 约 70 处 `setStyleSheet` 的局部样式不逐个手改：`theme.apply.restyle_widget` 统一把
  2~6px 圆角放大到 8~12px，以后再调整只改 `RADIUS_REMAP` 一处。
- 修正 `#fff` 的语义映射：原来映射到 `on_accent`，深色主题下变成深字配深底（上传页三个
  大按钮直接糊掉），改为映射到 `text`。
- 新增 `ui/widgets/dropzone.py`：Qt 的 dashed 边框不跟随 border-radius，圆角虚线只能自绘。
- 间距复核：新样式整体比原来高约 90px，1076×780 下右栏会被压成一条缝（下拉框只剩 15px 高、
  文字上下截断）。收紧卡片 margin/padding，并给 QTextEdit 设 `min-height:96px` 兜住日志区。
- 同版合并了「更新后不自动重启」的修复：PyInstaller onefile 靠 `_PYI_APPLICATION_HOME_DIR` /
  `_PYI_ARCHIVE_FILE` / `_PYI_PARENT_PROCESS_LEVEL` 让子进程复用已解包目录。更新器 bat 由旧进程
  Popen 拉起，cmd 继承了这些变量，新 exe 于是跳过解包、去找已被删掉的 `_MEIxxxxx\python313.dll`。
  修法：`updater/script.py` 新增 `clean_launch_env()` 剔除 `_PYI_*` / `_MEIPASS*`，两处 Popen 传
  `env=`；bat 内 `start` 前补 `set ""` 双保险。**1.2 → 1.3 这一次仍会弹一次框**，因为跑的是旧代码。

## v3.8 — 自动更新：安装包走静默安装，不再顶替 exe（对外 1.1）

1.1 发出去当天，作者自己的 1.0 点了「立即更新」，进度条走到 99%，窗口关了，然后什么都没有——
再打开还是 1.0。这不是个例，**所有 1.0 用户都会遇到**。

**一、现象背后的两个错叠在一起。**

1.0 的更新器只有一种动作：把下载物改名顶替 `SteamNeko.exe`，再 `start` 它。
但 1.1 的 `download_url` 指向的是 Inno 安装包（`SteamNeko-1.1-setup.exe`，104 MB）。
顶替成功也只是把一个安装包摆在了 exe 的位置，启动它等于弹安装向导；
用户一旦在向导里取消，桌面上就再也没有能双击的程序了。

**二、真正让它「什么都没发生」的，是文件占用。**

现场证据（C:\Users\Admin\AppData\Local\Programs\SteamNeko）：

| 文件 | 大小 | 时间 |
|---|---|---|
| `SteamNeko.exe` | 69,202,561 | Dec 9 18:32 |
| `SteamNeko.exe.bak` | 69,202,561 | Dec 9 18:32 |

两个一模一样大、时间戳相同，说明备份 `copy` 成功了、`copy NEW → OLD` 失败了，
于是走了 `:restore_backup` 分支——而那个分支**不重启程序就直接 cleanup 退出**。

失败的根源是 PyInstaller 单文件模式有两个进程：跑 Python 的子进程，和攥着 exe 文件
句柄的引导进程。bat 只 `tasklist` 查了子进程 PID，子进程一退就立刻动手 copy，
引导进程还在清理 `_MEI` 解包目录，exe 仍被独占 → `copy` 必失败。**这是必然而不是偶发。**

**三、修法：按下载物类型分流，安装包交给安装包自己装。**

- `version.json` 新增 `"kind": "inno"`；客户端同时用 `is_inno_setup()` 嗅探文件头
  的 `Inno Setup Setup Data` 标记（实测在 0.7 MB 处），清单字段缺失也能判对。
- 是安装包 → `launch_installer()`：`/VERYSILENT /SUPPRESSMSGBOXES /NORESTART
  /NOCANCEL /CLOSEAPPLICATIONS /DIR=<原目录>`，顺带把 `data/`、字体、内置扩展一次装到位
  ——这是「顶替 exe」永远做不到的。
- 不是安装包（裸 exe，给以后留的路）→ 仍走 `launch_updater()` 顶替。
- **三重等待**：①等主 PID 消失 ②等所有同名 `SteamNeko.exe` 消失（引导进程）
  ③再空等 2 秒。少了后两步必失败。
- **无论装没装成，最后都把程序开回来**。开回来是旧版至少还能用，比「窗口消失、
  桌面空空」强得多。
- 全程写日志：`%TEMP%\steamneko_updater.log`（更新器）与 `steamneko_install.log`
  （Inno 自己的），下次再出问题不用猜。
- 已下完但没装成的包会复用（校验 sha256 一致就跳过重下），不用再等 100 MB。

**四、一处改不掉的旧债，必须写在明面上。**
跑这段逻辑的是**用户机器上的 1.0 代码**，1.1 改得再好也救不了那一次更新。
1.0 用户的自动更新会失败，只能手动下载安装包。这版之后（1.1 → 1.2 起）才真正正常。
发布说明里必须写清楚，否则用户会以为程序坏了。

实测：拿 1.1 安装包跑完整条静默安装链路，`setup exit=0`、
`Installation process succeeded`、`Need to restart Windows? No`，6.2 秒装完，
随后自动拉起 1.1 并留下启动记录；exe 从 69,202,561 变为 69,204,808，
`data/resource/extension/` 到位。

---

## v3.7 — 工坊上传：扩展内置，用户不用再自己装插件（对外 1.1）

1.0 首发当天就有朋友报：点「创意工坊上传」，弹出「未找到 Steam GIF Uploader 扩展
（jeoaabmjgoolmbhimhimihpkcmdhhlaj）」，而且**浏览器窗口根本没开，也没有 Steam 登录页**。

**一、报错之所以长这样，是因为它在启动浏览器之前就死了。**
`_run_workshop_chat` 的顺序是先 `_find_chat_extension_dir()`、再 `_new_driver()`、
最后 `d.get(CHAT_WORKSHOP_URL)`。第一步找不到扩展就 `raise`，后面两行永远不执行——
所以不是「登录页没弹出来」，是浏览器压根没被拉起来。看到「没弹登录窗口」这个描述，
基本可以直接定位到这一步。

**二、根因是默认了「用户机器上装过这个扩展」。**
1.0 只查三处浏览器配置里的 `Extensions/jeoaab…/` 目录，那是 Chrome 从商店装完扩展
留下的副本。而 README 从头到尾没提过要装插件——等于默认全世界都装了这个俄罗斯人写的扩展。

**三、修法是让扩展跟着程序走。**
扩展的解压态就是 21 个文件、2.8 MB，`manifest.json` 里带 `key`，所以从任意目录
「加载已解压的扩展」得到的 ID 仍然是 `jeoaab…`，注入的 content script 行为与商店版一致。
于是把这批文件原样放进 `data/resource/extension/steam-gif-uploader/`（`data/` 本来就是
外置、随安装包分发），查找顺序改成：

1. `STEAM_GIF_EXTENSION_DIR` 环境变量（排障时能临时指向任意副本）
2. **内置副本**（正常情况下永远命中这一条）
3. 浏览器里已装的那份（旧行为，留作兜底）

`_new_driver` 里 Chrome 137+ 走 CDP `Extensions.loadUnpacked`、Edge 走 `--load-extension`
的两条加载路径一行没动，只是喂给它的目录换了。现在 `测试机没装扩展` 也能直接上传。

**四、顺带补了浏览器预检。** 以前设置里选了 Chrome 但机器上只有 Edge，Selenium 会抛
`session not created` 的英文栈，用户看不懂也猜不到。现在启动前先探 `chrome.exe` /
`msedge.exe`，没有就直接说「这台电脑上没找到 Chrome，请安装或去设置里换成 Edge」。

> 内置的扩展副本未做任何代码修改，来源与版权声明见 `licenses/README.md`。
> 若原作者对再分发有意见，删掉 `data/resource/extension/` 并在 issue 里说一声即可回退。

---

## v3.6 — 主题：底色钉死深色；换主题不再被顶回经典（对外 1.0）

两处都是 v1.0 用户实测报的：同一份程序，朋友的机器是**白底 + 深蓝按钮**的混搭，
自己的机器是全深色；并且「选了别的主题，再点一次设置又跳回经典 Steam」。

**一、经典 Steam 主题没有自己的底色。** `apply_theme` 在默认主题下走的是
`app.setStyleSheet("")` 分支——不铺全局样式表，把外观完全交还给原生控件，
这是拆分时为了「老外观零变化」做的取舍。代价是底色由**系统浅色/深色模式**决定：

| 系统 | Window | Base | 结果 |
|---|---|---|---|
| Windows 浅色 | `#f0f0f0` | `#ffffff` | 白底，配写死的 `#2a475e` 按钮、`#1b2838` 预览、`#0d1117` 日志 |
| Windows 深色 | `#1e1e1e` | `#2d2d2d` | 全深色，和写死的深色块协调 |

（两组值在 Qt 6.12 + Fusion 下实测得到，与两张报障截图逐像素一致，不是推断。）

修法是启动时显式指定配色方案，不跟随系统：
`main()` 里在 `setStyle("Fusion")` 之后、`MainWindow()` 之前调 `_force_dark_scheme(app)`
（`app.styleHints().setColorScheme(Qt.ColorScheme.Dark)`，Qt 6.5 以下无此接口时跳过）。
**顺序不能换**：晚于建窗口，已有控件不会重新取调色板。

**二、`from neko.ui.theme.apply import CURRENT_THEME` 是导入期快照。**
`apply_theme` 用 `global CURRENT_THEME` 改的是 `apply` 模块自己的变量，
`settings.py` 拿到的副本永远停在导入那一刻的 `"steam"`。于是：
- 对话框的 `showEvent` 每次打开都 `apply_theme(app, CURRENT_THEME)` → **把用户刚选的主题顶回经典**（用户看到的跳变）
- `_refresh_theme_cards` 的打勾也永远停在经典 Steam

改成新增 `current_theme()` 函数取值，`settings.py` 三处引用全部改用。
**这是本项目的硬规则**：模块级可变状态只能通过函数读，任何 `from x import 变量`
都会在跨模块改写时失效，而且不报错、只在特定操作序列下现形。

顺带给全局 QSS 补了 `QMenu` / `QMenu::item` 两条：深色底座下，右键菜单（图层列表）
在「明亮白天」主题里会残留深色原生底色。默认主题不铺 QSS，仍用原生深色菜单。

验证：关掉对话框重开，主题与打勾都保持；切回经典 Steam 时 `app.styleSheet()` 恢复为空。
回归 83/83、冒烟、几何全过，pyflakes 0 条。

---

## v3.5 — 清技术债：告警归零、旧单文件退休（对外 1.2）

这一版没有功能改动，只把拆分留下的尾巴收干净。三件事：

**一、pyflakes 25 条 → 0 条。** 全部来自 AST 机械拆分：原文件里的函数内 `import`
被提升到模块顶部，函数内又保留了一份，于是每个都报「未使用 + 重复定义」。
按"哪一份真的在用"逐条判断——12 处删模块顶部的、4 处删函数内多余的。
另外三类是真问题：
- `args.py` / `quint_page.py` 各有一处 `f"..."` 没有占位符（无意义但会让人误以为要插值）
- `shell.py` 的 `btn_cancel`、`settings.py` 的 `btn_no` 赋值后没用——按钮必须 `addButton` 才会出现，
  所以留调用、去掉赋值
- `uploaders.py` 的 `done` 变量初值 0 与循环内 `done = i` 全是死写，删掉

**二、`_legacy.py`（8,087 行）删除，回归能力换成冻结基线。**
原来的对拍靠"旧实现和新包各跑一遍比结果"，旧文件一删就没了基准。做法是趁它还在，
把它的输出一次性录成 `tests/golden/baseline.json`（14 KB），`scripts/compare.py` 改成
比对这份金值——**检查的项一项没少，只是基准从"活代码"变成"数据"**。

用例改写成 `fn(M)` 形式，`M` 是一组逻辑模块名（`M.geo` / `M.fmt` / `M.qargs`…）。
这套间接层就是为了让同一份用例能指向任意实现：录制时 `M` 全指向 `_legacy`，
现在全指向 `neko`，用例本身一个字没改。

项数从 85 变 83 不是丢了检查：`build_guide_frames` 原来的 count / delays / pixels 三条
合并成一个 dict 整体比对，比对内容完全相同。

两个细节：
- 金值里如实记录了 `hex_rgb("bad")` / `hex_rgb("")` **在旧实现里就抛异常**，
  记成 `["err", "ValueError"]`。故意如此——"抛什么错"也是行为的一部分。
- `compare.py --record` 会用当前实现重录基线。这是"把现状当正确答案"，只在确认
  行为变更是预期时用，别拿它掩盖回归。
- 图像像素金值依赖 Pillow 版本（同一 Pillow 下稳定）。换 Pillow 大版本后这几项若整体
  不一致，先比对 `docs/` 里记录的旧值，别急着 `--record`。

**三、`scripts/split.py` 归档到 `scripts/archive/`。** 它读 `_legacy.py` 才能跑，
源文件没了就是死脚本；但它记录了拆分规则与 `SKIP_WRITE` 手改保护名单，有史料价值，
所以留着并写明"跑不了，别试"。

`MIGRATION_PLAN.md` 顶部加了历史文档标记——里面的"保留 `_legacy` 作对拍基准"已作废。

**回归**：基线 83/83、冒烟全通过、几何 8 项、pyflakes 0 条、70 个模块导入 0 失败。

---

## v3.4 — 换 Nuitka 编译（反编译门槛 + 体积 + 启动）

> 历史记录。当前构建只使用 PyInstaller，构建命令见 AGENTS.md。

对外版本 1.1。目标是上一版明确留下的那句「要再往下只能换 Nuitka」：`optimize=2` 只删得掉
docstring，函数名、模块名、字符串常量仍在，字节码用工具基本能还原。

**结果对比**（同一份代码、同一台机器）：

| 项 | PyInstaller 1.0 | Nuitka 1.1 |
|---|---|---|
| exe | 66.0 MB | **41.0 MB** |
| setup 安装包 | 96.9 MB | **72.9 MB** |
| 冷启动（`--selftest-env` 计时，三次均值） | 1.86 s | **0.92 s** |
| 首次编译 | 65 秒 | 14 分钟 |
| C 编译器 | 不需要 | 自带 zig（约 50MB，自动下载） |

比直觉反了：同样 onefile，Nuitka 解包 + 导入比 PyInstaller 快一倍——省掉了 import hook 与 PYZ 查找。

**新增 `common/runtime.py`**：打包器差异的唯一收口。这是本次改动里唯一有结构意义的部分——
其余都是"接线"。对外六个函数：`packer()` / `is_packed()` / `exe_path()` / `exe_dir()` /
`bundle_dir()` / `find_bundled()`，原来散在 `paths.py`、`main.py`、`diagnostics.py`、`locate.py`、
`shell.py`、`settings.py` 六处的 `sys.frozen` / `_MEIPASS` / `sys.executable` 全部改问它。

**Nuitka 的三个坑**（靠两个探针程序实测出来的，不是查文档）：

1. **不设 `sys.frozen`** —— 只判它会把打包态当源码态，`app_root_dir()` 去"向上找项目标记"，
   在用户机上兜底返回包目录，`data/` 与配置全写错位置。
2. **`sys.executable` 指向 `%TEMP%\onefile_xxx\python.exe`** —— 照 PyInstaller 写法取
   `dirname(sys.executable)` 当程序根，配置写进临时目录、进程退出即消失（表现为"设置不保存"）。
   真实 exe 只有 `argv[0]` / `__compiled__.original_argv0`。
3. **`--windows-console-mode=disable` 会把 stdout 置空** —— `--selftest-env` 这类靠 stdout
   输出的诊断直接哑掉。必须用 `hide`（无窗口但流仍可写）。

**其它改动**：

- `scripts/build_nuitka.py`（新）：一条命令打包，输出 `dist/nuitka/`。`--nofollow-import-to`
  排除 imageio_ffmpeg（那份内置 ffmpeg 副本 100MB，运行时永远走外置）、numpy/matplotlib 等；
  `--include-package=selenium.webdriver`（CDP 客户端是运行期动态导入，静态分析抓不到）；
  `--python-flag=-OO` 等价 `optimize=2`；`--windows-file-version` 等属性与安装包对齐。
- `scripts/publish.py` 加 `--packer pyinstaller|nuitka`（默认 pyinstaller，可回退）。
- `installer/steamneko.iss`：exe 来源改为 `#define MyAppExeDir`，由发版脚本用 `/DMyAppExeDir=`
  传入——PyInstaller 产物在 `dist\`，Nuitka 在 `dist\nuitka\`。
- `scripts/split.py`：`SKIP_WRITE` 增加 `paths.py`、`locate.py`、`shell.py`、`settings.py`，
  并去掉 `finalize_paths` 调用（它只能跑一次，第二次会因片段已不存在而退出）。
- `diagnostics`：`--selftest-env` 新增 `packer:` / `bundle:` 两行，一眼能看出跑在哪种打包形态下。

**回归**：对拍 85/85、冒烟全通过、几何 8 项、pyflakes 0 undefined（26 条历史告警未动）。
**打包态实测**：静默安装 → `packer: nuitka`、`app_root` 指向安装目录、`ffmpeg external: True`、
templates OK；离屏启动 9 秒无崩溃日志；静默卸载 exit 0，桌面快捷方式与卸载注册表项均已清除，
只留 `data/`（设计如此）。

**未验证**：Qt 中文翻译（`qtbase_zh_CN.qm`）是否真的生效——需要肉眼打开颜色对话框看按钮语言；
`--selftest`（selenium 段）未跑，装驱动要真实网络环境。

---

## v3.3 — 闭源发布：安装包、更新链路、抹掉 docstring

对外版本 1.0。三件事互相咬合，必须一起做：

**分发** —— 新增 `installer/steamneko.iss`（Inno Setup 6）。装 `{localappdata}\Programs\SteamNeko`，
`PrivilegesRequired=lowest`，全程不要管理员权限。为什么不装 Program Files：那里只有管理员能写，
每次自更新都要弹一次 UAC，而本项目没有代码签名证书 —— 那个弹窗的样式和杀软警告太像，
会让一部分用户以为中招。`data/` 全外置、与 exe 同级；排除 `settings.json`（开发机配置，
照搬会把作者的主题设置发给用户）与 `update.json`（首次启动按默认地址自动生成）。

**更新** —— 清单地址从 `raw.githubusercontent.com` 换成 `releases/latest/download/version.json`。
前者国内常年不通，且表现为**静默失败**：8 秒超时后程序什么都不说，用户永远停在旧版还不知道。
清单新增 sha256 校验并优先于 md5 —— MD5 已可人为构造碰撞，不能当防篡改的证据。
`manifest._migrate()` 负责把老用户配置里的旧地址自动换掉：升级只替换 exe、不碰 `data/`，
不迁移就等于老用户永久失联。

**加固** —— `steamneko.spec` 加 `optimize=2`。实测 exe 内 69 个模块里，带「不负责 / 调用方」
设计说明的从 47 个降到 **0**；函数名与模块名仍在（Python 结构决定，无解）。
不影响运行：已确认全项目无 `__doc__` 依赖。

新增 `scripts/publish.py`：改版本号 → 打包 → 打安装包 → 算 sha256 → 生成清单 → 上传 Release。

**安装实测通过**（此前一度以为被阻塞，实为两个坑叠加）：

1. 用 `Start-Process ... -Wait` 走 `/VERYSILENT` 才拿得到真实退出码；从 Git Bash 直接调
   `./SteamNeko-1.0-setup.exe` 会立刻返回、退出码不可信（曾误报 1）。
2. 前一次安装进程尚未完全释放时立刻 `rm -rf` 安装目录再装，Inno 会静默失败（退出码 1、
   无日志、无目录）。等前一个进程结束再装即正常 —— 排查安装器问题先看有没有残留进程。

实测结果（全新用户目录）：装到 `%LOCALAPPDATA%\Programs\SteamNeko`，桌面快捷方式、
开始菜单「SteamNeko」+「卸载 SteamNeko」、`HKCU\...\Uninstall\{...}_is1` 卸载项全部生成；
装完直接跑 `SteamNeko.exe --selftest-env`：`app_root` 指向安装目录、`ffmpeg external: True`、
`ffmpeg 9.0.2`、templates OK，`settings.json` 如设计般不存在（首次启动生成）。

**注意**：`dist\SteamNeko.exe` 单独跑时 `templates: MISSING`、ffmpeg 回落到 PATH ——
这是设计如此，`data/` 只由安装包提供，所以 README 里明确只让用户下安装包。

**发布记录**：v1.0 已发布 → https://github.com/NYAGO666/SteamNeko/releases/tag/v1.0
（资产两个：`SteamNeko-1.0-setup.exe` 96.9 MB + `version.json`，后者与
`releases/latest/download/version.json` 是同一份内容）。拆分前的旧 v1.0 Release
（双 exe 方案，`SteamNeko_Setup.exe` + `SteamNeko_update_only.exe`）已连同 tag 一起删除。

---

## v3.2.2 — 网络错误说得清楚了（抓取失败不再靠猜）

**背景**：「获取背景」三条请求全失败，日志只有一行
`<urlopen error [WinError 10061] 由于目标计算机积极拒绝，无法连接。>`。
真实原因是系统代理指向 `127.0.0.1:7890` 但代理内核没跑 —— 同一个异常码在别的机器上
也可能真的是站点宕机，两种故障的处置方式完全相反。

- 新增 `neko/common/net.py`：`describe()` 把网络异常翻成可照做的句子；
  `is_refused()` / `is_timeout()` 穿透 `URLError.reason` 与 `__cause__`；
  `proxies()` 直接取 `urllib.getproxies()`（与发请求时同一套判定），
  `registry_proxy()` 单独读注册表以区分「开关已关但残值还在」。
- `services/fetch/music.py`：QQ 音乐重试 4 次后不再统一抛「页面打不开」，
  改为「页面打不开（原因）」并 `from e` 保留异常链；网易云同样包装。
- `jobs/fetch_job.py`：下载 UA 改用 `UA_DESKTOP` 常量，失败日志走 `describe()`。
- 新增 `--selftest-net`：打印代理状态 + `steam.design` / `music.163.com` / `y.qq.com`
  三站连通性与耗时，失败直接给结论。分支在 Qt 之前，起不来界面也能用。
- 三组 UA 刻意**不**统一：站点按 UA 返回不同结构，改一个字符就可能从原图变成缩略图。

**未采纳**：连接被拒时自动绕过代理重试。理由是强制走代理的内网环境会因此变成新的坑，
而当前问题本质是「日志读不懂」，不是「连接策略不对」。

**回归**：对拍 85/85、冒烟全通过、几何 8 项、pyflakes 0 undefined、54 模块 0 失败；
`split.py` 的 `SKIP_WRITE` 补入 `music.py`、`fetch_job.py`，重放前后文件 md5 全一致。

---

## v3.2 — 结构重构（本次）

把 8,087 行单文件拆为 `neko/` 包，**只搬代码，不改逻辑**。验证方式：

- 逐函数对拍 85 项全等（返回值 / ffmpeg 参数字符串 / 图像像素 sha256）
- 52 个模块导入零失败，`pyflakes` 零 undefined
- offscreen 冒烟：构造主窗口、五页切换、全部主题、两个对话框、关窗清理
- 几何性质测试 8 项

两处必要修正（修复原有缺陷，非行为变化）：

1. `app_root_dir()` 原按"本文件所在目录是否叫 neko"判断，拆分后该目录叫 `common`，
   开发态会把 `neko/common` 当程序根。改为向上寻找项目标记 + `STEAMNEKO_ROOT` 覆盖。
2. `app/main.py` 的 Qt 与界面 import 延迟到 `main()` 内，保证崩溃钩子先于 PySide6 加载。

---

## v3.2.1 — 打包与发布：把 ffmpeg 固定为外置

`ffmpeg_path()` 一直是"外置优先"，但打包分析器不会读代码意图：

- **根因**：`locate.py` 里那句 `import imageio_ffmpeg` 兜底，会被 PyInstaller 静态分析跟进去，
  把这个包自带的 `ffmpeg-win-x86_64-v9.0.2.exe`（100.5 MB）打进 exe。运行时永远走第 1 档
  （外置 `data/bin/`），这份内嵌副本一次都不会执行 —— 所以"内置 ffmpeg"不是设计选择，
  是打包器的默认行为。
  → 约束：`steamneko.spec` 的 `excludes` 必须含 `imageio_ffmpeg`、`imageio`。
  → 反向的坑：`selenium.webdriver` / `websocket-client` 是动态 import，要进 `hiddenimports`。
    同一个 spec 里两种相反操作，别搞混。
- **实测**：excludes 生效后 exe **67.0 MB**；不去掉是 167 MB，且这 100 MB 会进入
  **每一次自更新**的下载流量。
- **二次根因（打包缓存）**：`PyInstaller` 不带 `--clean` 时，改了入口脚本重新打包，
  产物仍跑旧代码 —— 症状是"新加的命令行参数不生效、直接开界面"，排查了半小时。
  → 约束：发版命令写死 `--clean`。

新增：

- `--selftest-env`：只查环境（路径解析、外置资源是否到位、ffmpeg 到底是哪一份），
  毫秒级、不联网、不起浏览器。`--selftest` 保留为"环境 + selenium"，慢、依赖网络。
  自检分支移到 Qt 之前，界面模块有问题时诊断仍能跑。
- `scripts/build_release.py`：组装 `dist/release/SteamNeko/`（exe + data），校验
  `data/bin/ffmpeg.exe` 等必需文件，并排除 `settings.json` / `update.json` 这类用户数据。
  理由：exe 缺了同级 data **不会崩，只是第一次导出媒体才失败**，属于最难排查的故障类型。
- `scripts/split.py` 增加 `SKIP_WRITE`：`app/main.py`、`app/diagnostics.py` 已手改，
  重放时跳过，避免把上面的改进回退掉（重放前后 70 个文件 md5 完全一致）。

---

## v3.1 — 背景切割预览视窗看不到图

- 根因：v2.8 修 `QImage` 悬空时，`PreviewWidget.set_image` 把 try 块误插到
  `if img is None: return` 之后 → 死代码，`pm` 从未定义 → 正常图片走到
  `self._pixmap = pm` 抛 `UnboundLocalError` → 预览空白。
- 修法：try 块移到 `return` 之前。`QuintPreviewWidget` 同类代码本就正确（try 在 else 里）。
- 验证：静态图 `_pixmap` 正常、比例 1.778、`paintEvent` 零异常；动态视频抽 60 帧循环播放正常。

## v3.0 — 点"开始切割"卡在"准备中"、取消无效

- 根因 1：`QuintWorker.__init__` 用 `self.start` 存入点，**覆盖了 `QThread.start()` 方法**，
  `self.worker.start()` 调到的是浮点数 → `TypeError`、线程从未启动 → 永远"准备中"，
  取消因 `isRunning()` 为 False 也无效。改名 `t_start` / `t_end`。
  → 约束：**QThread 子类的字段不得叫 `start` / `end`**，边界对象统一 `ClipRange(t_start, t_end)`。
- 根因 2：选区时长用输出侧 `-t`，**只对第一个 `-map` 生效**，后 4 段漏切整片，
  5 段帧数不一致（30 vs 113）、校验失败全部丢弃。改为 filter graph 内 `trim=duration` 对 5 路统一截断。
- 验证：选区 1~3 秒切出 5 段均 150×449 / 30 帧 / 2 秒，6.8 秒完成。

## v2.9 — 拖动 / 播放 / 停止非常卡

- 拖动卡：`mouseMove` 每次都发 `seekRequested` → 每个移动启动一个 AV1 seek 进程（0.3~3s），
  `stop()` 用 `subprocess.run` 不可中断，连续拖动堆积几十个解码进程 → CPU 爆满。
  改为拖拽中只更新手柄、`mouseRelease` 才 seek 一次；`SeekFrameWorker` 改 Popen 可 kill + 120ms 防抖。
- 播放卡：每次 `-ss/-t` 重新解码。改为导入时抽全片帧缓存，播放选区从缓存按时间过滤，零 ffmpeg。
- 实测：拖动 30 次触发 0 次 seek、松手 1 次；播放响应 0.5ms、停止 0.0ms。

## v2.8 — 导入视频后卡死闪退

- 根因：`TimelineWidget.paintEvent` / `PreviewWidget.paintEvent` 用了 PySide6 **不存在的**
  `drawPixmap(QRectF|QRect, QPixmap)` 重载，真实事件循环下每帧抛 `TypeError`，
  被 Qt 吞掉只打印 "Error calling Python override of paintEvent" —— 刷屏拖垮事件循环 → 卡死闪退。
  手动 `processEvents` 测试不触发（控件尺寸未定），只有真实 `app.exec()` 才复现。
- 另修：`QImage(bytes buffer)` **不拷贝数据**，临时 `bytes` 被 GC 后悬空 → 全部加 `.copy()`。
  → 约束：`media/` 只产出 `bytes`，转 `QImage` 一律在 UI 侧做且必须 `.copy()`。
- 加固：`faulthandler` 崩溃堆栈落盘到 exe 同目录 `_crash_log.txt`。

## v2.7 — AV1/WebM 缩略图卡死闪退（真正根因）

- 用户视频是 AV1 编码 WebM，**逐个 `-ss` seek 越往后越慢**（0.3s→3.3s），40 张要 71 秒、
  CPU 满载 + 内存堆积导致卡死闪退。
- 改回"一次顺序解码 + fps 滤镜均匀取帧 + 管道输出 PNG"：同一 AV1 文件 71 秒 → 3.8 秒（20 倍）。
  v2.6 曾误判"fps 会全片解码"，其实顺序解码本就只读一遍，逐个 seek 才是灾难。
  → 约束：**视频缩略图必须一次顺序解码，绝不逐个 seek**。

## v2.6 — 导入视频很卡 + 闪退

- 崩溃根因：`ThumbWorker` 在工作线程创建 `QPixmap`（Qt 禁止），改为只产出 `QImage`，主线程转 `QPixmap`。
- 加固：抽帧可随时中断、ffmpeg 调用加超时、重复导入先停旧线程。

## v2.5 — 五等分片段选择轨道

- 缩略图铺底 + 时间刻度，两端手柄可拖动或用【打入点/打出点】按钮选区。
- 点击轨道精确抽帧定位播放头；【播放选区】从入点播到出点自动停；切割只处理选区区间。

## v2.4 — 动态预览

- 背景切割 / 五等分导入 GIF、视频后，预览窗循环播放动画（后台抽帧 + QTimer 驱动）。
- 预览窗按素材比例自适应，图完整铺满无黑边；极端比例自动降级为模糊背景填充。
