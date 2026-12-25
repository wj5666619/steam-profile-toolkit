# Supabase 社区后端开通步骤

官网前端是 GitHub Pages 纯静态页，真社区能力（注册登录、作品上传、点赞/收藏/评论）走 Supabase 免费 BaaS。
`anon key` 按设计是公开的，可写进前端；所有写权限由 `schema.sql` 里的 RLS 兜底。**`service_role` 密钥绝不能出现在前端代码里。**

## 1. 建项目

1. 打开 https://supabase.com/ ，用 GitHub 账号登录。
2. New Project：选就近区域（免费档有什么选什么），设置数据库密码，等待初始化完成（约 1–2 分钟）。

## 2. 执行数据库结构

进入项目 → SQL Editor → 新建查询，把 `schema.sql` 全文粘进去执行。完成后应出现 `profiles / posts / likes / favorites / follows / comments` 六张表，且 RLS 已开启、注册建档触发器已挂上。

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
- 管理员（封禁/禁言/审核/数据概览）不在纯静态前端内，需要时在 Supabase 后台直接管理，或后续加站长面板。
