# Supabase 社区后端开通步骤

官网前端是 GitHub Pages 纯静态页，真社区能力（注册登录、作品上传、点赞/收藏/评论）走 Supabase 免费 BaaS。
`anon key` 按设计是公开的，可写进前端；所有写权限由 `schema.sql` 里的 RLS 兜底。**`service_role` 密钥绝不能出现在前端代码里。**

## 1. 建项目

1. 打开 https://supabase.com/ ，用 GitHub 账号登录。
2. New Project：选就近区域（免费档有什么选什么），设置数据库密码，等待初始化完成（约 1–2 分钟）。

## 2. 执行数据库结构

进入项目 → SQL Editor → 新建查询，把 `schema.sql` 全文粘进去执行。新库一次执行即可，已包含后台所需的 `is_admin / banned` 字段、管理员 RLS 策略与举报处理状态。

若库是在后台功能上线前建好的，无需重跑 `schema.sql`，只需追加执行增量脚本 `admin.sql`（可重复执行，缺列补列、缺策略补策略）。增量包含：每日注册上限 20、定时封禁 `banned_until`（到期自动解封）、`ban_user_until` 封三天 RPC、封禁拦截按到期判定。

## 3. 建存储桶

Storage → Create bucket：
- 名称 `post-images`，勾选 **Public bucket**（封面图公开可读）。
- 桶策略按 `schema.sql` 末尾注释放开：登录用户可上传、仅本人可改删自己的文件；若控制台默认已允许 authenticated 写入，可略过。

## 4. 填前端配置

Project Settings → API，复制两项到官网前端配置占位：

| Supabase 控制台 | 填到前端 |
|---|---|
| Project URL | `SUPABASE_URL` |
| Project API keys → `anon public` | `SUPABASE_ANON_KEY` |

留空时官网自动回退到 GitHub Issues 作品墙，站点开箱即可访问，不报错。

## 5. 认证方式

前端用 Supabase 内置邮箱 + 密码注册登录。
- 注册：`email / username / nickname / password`，触发器自动把用户写入 `profiles`。
- 头像、封面、模板包等文件上传到 `post-images`，取回公共 URL 存进 `posts.cover` / `posts.body`。

### 邮箱确认（路径 A：Supabase 内置确认链接）

当前项目 `mailer_autoconfirm=true`（自动确认）：注册后不发确认邮件、账号直接通过。前端已做兼容：一旦后台开启确认，注册未确认会进入「确认邮件已发送」面板，支持重发确认邮件；确认链接回跳由 supabase-js 自动换会话。

要在后台开启邮箱确认（需 Supabase 管理权限，anon key 无权改）：

1. Authentication → Providers → Email → 关闭 **Autoconfirm**（即打开 Confirm email）。
2. Authentication → URL Configuration → Site URL / Redirect URLs 填 `https://steamcanvas.kz.ci`，确保确认链接回到本站。
3. 发件通道：Supabase 内置 SMTP 仅发给组织团队成员、限 2 封/小时，公开注册用户收不到；面向公开社区需配置**自定义 SMTP** 或 Send Email Hook，才能给任意邮箱发确认邮件。

## 6. 免费档与注意事项

- 免费档：项目连续不活动会暂停；数据库、存储、带宽有额度上限，小规模社区够用。
- 节点在海外，国内访问速度需自行实测；若直连不稳，可后续在 Cloudflare Workers 加一层轻量反代。
- 创作者等级（新人/青铜/白银/黄金）规则由后端按作品数/下载数计算后写入 `profiles.level`，前端只负责展示。

## 7. 管理员后台

官网后台通过「访问码」兑换管理员身份：登录后在用户菜单点「🛠️ 管理后台」，输入访问码即把当前账号置为管理员并进入后台。口令只留在后端 SQL 函数内，前端代码里不出现。

进入步骤：

1. 确认 `admin.sql`（或最新 `schema.sql`）已在控制台执行，`profiles` 表存在 `is_admin`、`banned` 两列，且 `redeem_admin_code` 函数已创建。
2. 先用邮箱注册 / 登录本站。
3. 用户菜单 →「管理后台」，在守卫页输入访问码，校验通过即进入后台。后台可：查看全部作品/背景并隐藏、公开、删除；删除违规评论；查看举报并标记已处理；查看用户列表并封禁/解禁（封禁后该用户无法发帖或评论）。

访问码维护：

- 默认访问码写在 `admin.sql` 的 `redeem_admin_code` 函数内（`steamcanvas-admin-2026`），按需替换该字符串，再在控制台重跑函数定义即可。
- 兑换等价于把当前账号 `profiles.is_admin` 置为 `true`；如需收回管理员身份，在 SQL Editor 把该账号 `is_admin` 改回 `false`。

> 管理员判定与跨主体读写全部由数据库 RLS 兜底；前端仍只持有公开的 `anon key`，`service_role` 密钥不进前端。除自己外的管理员账号不可被后台封禁。

## 8. 内容审核与风控

- **注册限额**：触发器 `signup_quota` 限制当日新注册账号不超过 20 个，超额在 `auth.users` 插入时回滚。
- **定时封禁**：`profiles.banned_until` 记录封禁到期时间；为空表示永久封禁，到期后 `is_banned_now()` 自动视为解封，无需手动操作。后台「封3天」调用 `ban_user_until(uid, 3)` RPC。
- **AI 内容审核**：作品标题/正文/标签、评论、个人资料在入库前先经 `/api/moderate`（Cloudflare Pages Function）调方舟豆包大模型判定。需在 Pages 项目环境变量配置：

  | 环境变量 | 说明 |
  |---|---|
  | `ARK_API_KEY` | 方舟 API Key |
  | `ARK_MODEL` | 接入点 ID 或模型名 |

  未配置或审核服务抖动时，前端降级为仅本地敏感词预审，不阻断正常发布；违规内容在提交前拦截，不入库。
- 本地敏感词表在前端 `BANNED_WORDS`，作为 AI 审核之外的第一道拦截。

