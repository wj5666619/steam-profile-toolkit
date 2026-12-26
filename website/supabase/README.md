# Supabase 社区后端开通步骤

官网前端是 GitHub Pages 纯静态页，真社区能力（注册登录、作品上传、点赞/收藏/评论）走 Supabase 免费 BaaS。
`anon key` 按设计是公开的，可写进前端；所有写权限由 `schema.sql` 里的 RLS 兜底。**`service_role` 密钥绝不能出现在前端代码里。**

## 1. 建项目

1. 打开 https://supabase.com/ ，用 GitHub 账号登录。
2. New Project：选就近区域（免费档有什么选什么），设置数据库密码，等待初始化完成（约 1–2 分钟）。

## 2. 执行数据库结构

进入项目 → SQL Editor → 新建查询，把 `schema.sql` 全文粘进去执行。新库一次执行即可，已包含后台所需的 `is_admin / banned` 字段、管理员 RLS 策略与举报处理状态。

若库是在后台功能上线前建好的，无需重跑 `schema.sql`，只需追加执行增量脚本 `admin.sql`（可重复执行，缺列补列、缺策略补策略）。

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

前端用 Supabase 内置邮箱 + 密码注册登录（可选邮箱验证码，在 Authentication → Providers → Email 里开关）。
- 注册：`email / username / nickname / password`，触发器自动把用户写入 `profiles`。
- 头像、封面、模板包等文件上传到 `post-images`，取回公共 URL 存进 `posts.cover` / `posts.body`。

## 6. 免费档与注意事项

- 免费档：项目连续不活动会暂停；数据库、存储、带宽有额度上限，小规模社区够用。
- 节点在海外，国内访问速度需自行实测；若直连不稳，可后续在 Cloudflare Workers 加一层轻量反代。
- 创作者等级（新人/青铜/白银/黄金）规则由后端按作品数/下载数计算后写入 `profiles.level`，前端只负责展示。

## 7. 管理员后台

官网内置了一个仅管理员可见的后台页（用户菜单里的「🛠️ 管理后台」，普通用户看不到入口、直接访问 `#admin` 会被拦回首页）。

提权步骤：

1. 确认 `admin.sql`（或最新 `schema.sql`）已在控制台执行，`profiles` 表存在 `is_admin`、`banned` 两列。
2. SQL Editor 执行：把自己的账号提权（把邮箱换成登录邮箱）：

   ```sql
   update public.profiles set is_admin = true
   where id = (select id from auth.users where email = '你@邮箱.com');
   ```

3. 前端重新登录，用户菜单即出现「管理后台」。后台可：查看全部作品/背景并隐藏、公开、删除；删除违规评论；查看举报并标记已处理；查看用户列表并封禁/解禁（封禁后该用户无法发帖或评论）。

> 管理员判定与跨主体读写全部由数据库 RLS 兜底；前端仍只持有公开的 `anon key`，`service_role` 密钥不进前端。除自己外的管理员账号不可被后台封禁。

