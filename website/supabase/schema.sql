-- ============================================================================
-- SteamCanvas 社区 · Supabase 数据库结构 / RLS / 触发器 / 存储桶
-- 在 Supabase 控制台 → SQL Editor 中一次性执行本文件。
-- 表结构与前端归一化字段一一对应；anon key 公开可读，写权限全部由 RLS 兜底。
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. 资料表：与 auth.users 1:1，注册触发器自动建档
-- ----------------------------------------------------------------------------
create table public.profiles (
  id          uuid primary key references auth.users(id) on delete cascade,
  username    text unique not null,
  nickname    text,
  avatar      text,
  bio         text,                            -- 个人简介（≤200 字）
  status      text,                            -- 个性签名 / 说说（≤60 字）
  banner      text,                            -- 主页顶部横幅图（URL 或 Storage 路径）
  links       jsonb not null default '[]'::jsonb,  -- 社交链接 [{label,url}]
  level       smallint not null default 0,   -- 0 新人 / 1 青铜 / 2 白银 / 3 黄金 / 4 铂金创作者 / 5 板块主 / 6 管理员 / 7 网站站主（后台可手动设置）
  is_admin    boolean not null default false, -- 后台管理员标记
  banned      boolean not null default false, -- 封禁：禁止发帖 / 评论
  banned_until timestamptz,                   -- 定时封禁到期时间；null=永久封禁，到期自动解封
  created_at  timestamptz not null default now()
);

-- ----------------------------------------------------------------------------
-- 2. 作品表：作品 / 模板 / Steam 背景统一用一张表，靠 type 区分
--    type: artwork 艺术展柜 | featured 精选艺术展柜 | guide 指南展柜
--          workshop 创意工坊展柜 | background Steam背景 | custom 自定义 | template 模板包
-- ----------------------------------------------------------------------------
create table public.posts (
  id          uuid primary key default gen_random_uuid(),
  author_id   uuid not null references public.profiles(id) on delete cascade,
  type        text not null check (type in
                ('artwork','featured','guide','workshop','background','custom','template')),
  title       text not null,
  cover       text,                          -- 封面图（Storage 公共 URL 或外链）
  body        text,                          -- 简介 / Markdown 正文
  url         text,                          -- 视频 / 模板包 / 成品下载链接
  tags        text[] not null default '{}',
  images      text[] not null default '{}',  -- 图集补充图（封面 cover 单独存）
  appid       text,                           -- 关联游戏 Steam appid（可空，按游戏筛选）
  game_name   text,                           -- 关联游戏名（可空）
  downloads   int not null default 0,
  likes       int not null default 0,
  favs        int not null default 0,
  views       int not null default 0,       -- 浏览量
  status      text not null default 'public' check (status in ('public','private','draft')),
  pinned      boolean not null default false,
  created_at  timestamptz not null default now()
);

create index posts_type_idx     on public.posts (type, created_at desc);
create index posts_author_idx   on public.posts (author_id);
create index posts_tags_idx      on public.posts using gin (tags);
create index posts_appid_idx     on public.posts (appid);

-- ----------------------------------------------------------------------------
-- 3. 点赞 / 收藏 / 关注
-- ----------------------------------------------------------------------------
create table public.likes (
  post_id    uuid references public.posts(id) on delete cascade,
  user_id    uuid references public.profiles(id) on delete cascade,
  created_at timestamptz not null default now(),
  primary key (post_id, user_id)
);

create table public.favorite_groups (
  id         uuid primary key default gen_random_uuid(),
  owner_id   uuid not null references public.profiles(id) on delete cascade,
  name       text not null check (char_length(name) between 1 and 24),
  cover      text,                                      -- 分组封面图（可空）
  is_public  boolean not null default false,           -- 是否公开分享（他人只读）
  sort_order integer not null default 0,                 -- 自定义排序，越小越靠前
  created_at timestamptz not null default now()
);

create table public.favorites (
  post_id    uuid references public.posts(id) on delete cascade,
  user_id    uuid references public.profiles(id) on delete cascade,
  group_id   uuid references public.favorite_groups(id) on delete set null,
  created_at timestamptz not null default now(),
  primary key (post_id, user_id)
);

create table public.follows (
  follower_id  uuid references public.profiles(id) on delete cascade,
  following_id uuid references public.profiles(id) on delete cascade,
  created_at   timestamptz not null default now(),
  primary key (follower_id, following_id),
  check (follower_id <> following_id)
);

-- ----------------------------------------------------------------------------
-- 4. 评论（支持回复 parent_id）
-- ----------------------------------------------------------------------------
create table public.comments (
  id         uuid primary key default gen_random_uuid(),
  post_id    uuid not null references public.posts(id) on delete cascade,
  author_id  uuid not null references public.profiles(id) on delete cascade,
  body       text not null,
  parent_id  uuid references public.comments(id) on delete cascade,
  mentions   uuid[] not null default '{}',   -- 本条评论 @ 到的用户
  likes      int not null default 0,         -- 评论点赞冗余计数
  created_at timestamptz not null default now()
);

create index comments_post_idx on public.comments (post_id, created_at asc);

-- 评论点赞明细（点赞 / 取消点赞写此表，触发器同步 comments.likes）
create table public.comment_likes (
  comment_id uuid references public.comments(id) on delete cascade,
  user_id    uuid references public.profiles(id) on delete cascade,
  created_at timestamptz not null default now(),
  primary key (comment_id, user_id)
);

-- ----------------------------------------------------------------------------
-- 5. 举报表：作品或评论二选一被举报，记录举报人 / 理由 / 补充说明
-- ----------------------------------------------------------------------------
create table public.reports (
  id          uuid primary key default gen_random_uuid(),
  post_id     uuid references public.posts(id) on delete cascade,
  comment_id  uuid references public.comments(id) on delete cascade,
  reporter_id uuid not null references public.profiles(id) on delete cascade,
  reason      text not null,
  detail      text,
  resolved    boolean not null default false,   -- 后台是否已处理
  handled_at  timestamptz,
  created_at  timestamptz not null default now(),
  check (post_id is not null or comment_id is not null)
);

create index reports_post_idx    on public.reports (post_id);
create index reports_comment_idx on public.reports (comment_id);

-- ----------------------------------------------------------------------------
-- 7. 互动通知表：点赞 / 收藏 / 评论 / 关注，推给作品作者或被关注者
-- ----------------------------------------------------------------------------
create table public.notifications (
  id          uuid primary key default gen_random_uuid(),
  recipient_id uuid not null references public.profiles(id) on delete cascade,
  actor_id    uuid not null references public.profiles(id) on delete cascade,
  type        text not null check (type in ('like','fav','comment','mention','follow')),
  post_id     uuid references public.posts(id) on delete cascade,
  comment_id  uuid references public.comments(id) on delete cascade,
  body        text,                              -- 评论内容 / 通知摘要
  read        boolean not null default false,
  created_at  timestamptz not null default now()
);

create index notifications_recipient_idx on public.notifications (recipient_id, created_at desc);
create index notifications_unread_idx on public.notifications (recipient_id, read);

-- ============================================================================
-- RLS：公开可读公开作品；本人可写自己的资料 / 作品 / 互动；评论公开读、本人写
-- ============================================================================
alter table public.profiles enable row level security;
alter table public.posts    enable row level security;
alter table public.likes    enable row level security;
alter table public.favorites enable row level security;
alter table public.follows  enable row level security;
alter table public.comments enable row level security;
alter table public.comment_likes enable row level security;
alter table public.reports  enable row level security;
alter table public.notifications enable row level security;

-- 管理员判定（security definer，供下方管理员策略复用）
create or replace function public.is_admin()
returns boolean
language sql security definer stable set search_path = public as $$
  select exists(select 1 from public.profiles where id = auth.uid() and is_admin = true);
$$;

-- 访问码兑换管理员身份（口令留在后端函数内，前端仅 anon key）
create or replace function public.redeem_admin_code(p_code text)
returns boolean
language plpgsql security definer set search_path = public as $$
declare
  v_uid uuid := auth.uid();
begin
  if v_uid is null then
    return false;
  end if;
  -- 访问码：部署后按需替换为自己的口令
  if p_code is null or p_code <> 'SC-TGWV-JMWU-8CVA-YP7U' then
    return false;
  end if;
  update public.profiles
    set is_admin = true
    where id = v_uid;
  return found;
end;
$$;

grant execute on function public.redeem_admin_code(text) to authenticated;

-- 管理员管理管理员：现任管理员授予 / 收回身份；不能改自己、不能收回最后一名管理员。
create or replace function public.set_admin(p_uid uuid, p_enabled boolean)
returns boolean
language plpgsql security definer set search_path = public as $$
declare
  v_caller uuid := auth.uid();
  v_admin_count integer;
  v_affected integer;
begin
  if v_caller is null then
    raise exception '未登录';
  end if;
  if not public.is_admin() then
    raise exception '仅管理员可调整角色';
  end if;
  if p_uid is null then
    raise exception '缺少目标用户';
  end if;
  if p_uid = v_caller then
    raise exception '不能修改自己的管理员身份';
  end if;
  if not p_enabled then
    select count(*) into v_admin_count from public.profiles where is_admin = true;
    if v_admin_count <= 1 then
      raise exception '不能收回最后一名管理员';
    end if;
  end if;
  update public.profiles set is_admin = p_enabled where id = p_uid;
  get diagnostics v_affected = row_count;
  if v_affected = 0 then
    raise exception '目标用户不存在';
  end if;
  return true;
end;
$$;

grant execute on function public.set_admin(uuid, boolean) to authenticated;

-- 特权列守卫：普通用户不能通过直接 REST PATCH 自我提权（is_admin / banned /
-- banned_until / level / username / id）。仅管理员可改这些列；昵称/头像/简介/
-- 签名不受限。触发器在 update 前拦截，是 RLS 之外的后端兜底。
create or replace function public.guard_profile_privileged_cols()
returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if public.is_admin() then
    return new;
  end if;
  if new.id           is distinct from old.id
     or new.username  is distinct from old.username
     or new.level     is distinct from old.level
     or new.is_admin  is distinct from old.is_admin
     or new.banned    is distinct from old.banned
     or new.banned_until is distinct from old.banned_until then
    raise exception '无权修改身份、等级或封禁等特权字段';
  end if;
  return new;
end $$;

drop trigger if exists profiles_guard_privileged on public.profiles;
create trigger profiles_guard_privileged before update on public.profiles
  for each row execute function public.guard_profile_privileged_cols();

-- profiles：所有人可读，本人可改
create policy "profiles: read public"   on public.profiles for select using (true);
create policy "profiles: write own"     on public.profiles for update using (auth.uid() = id);
create policy "profiles: insert own"    on public.profiles for insert with check (auth.uid() = id);

-- 封禁判定：被封禁且（永久封禁或定时封禁未到期）；到期自动放行
create or replace function public.is_banned_now(p_uid uuid)
returns boolean
language sql security definer stable set search_path = public as $$
  select exists(
    select 1 from public.profiles
    where id = p_uid
      and banned = true
      and (banned_until is null or banned_until > now())
  );
$$;

-- posts：公开作品可读；本人可增改删自己的作品；管理员可跨主体读写
create policy "posts: read public" on public.posts for select
  using (status = 'public' or author_id = auth.uid());
create policy "posts: create own"   on public.posts for insert
  with check (auth.uid() = author_id and not public.is_banned_now(auth.uid()));
create policy "posts: update own"   on public.posts for update using (auth.uid() = author_id);
create policy "posts: delete own"  on public.posts for delete using (auth.uid() = author_id);

-- 管理员：读全部（含非公开）、增改删任意作品
create policy "posts: admin read all"   on public.posts for select using (public.is_admin());
create policy "posts: admin insert all" on public.posts for insert with check (public.is_admin());
create policy "posts: admin update all" on public.posts for update using (public.is_admin());
create policy "posts: admin delete all" on public.posts for delete using (public.is_admin());
-- 管理员可改任意资料（含 is_admin / banned）
create policy "profiles: admin write all" on public.profiles
  for update using (public.is_admin()) with check (public.is_admin());

-- likes / favorites：登录可插删；公开可见计数由 posts 冗余字段提供
create policy "likes: read"   on public.likes for select using (true);
create policy "likes: toggle" on public.likes for all using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

create policy "favorites: read"   on public.favorites for select using (true);
create policy "favorites: toggle" on public.favorites for all using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

create policy "follows: read"  on public.follows for select using (true);
create policy "follows: toggle" on public.follows for all using (auth.uid() = follower_id)
  with check (auth.uid() = follower_id);

-- comments：公开读；本人写/删自己的评论；管理员可删任意评论
create policy "comments: read"  on public.comments for select using (true);
create policy "comments: create" on public.comments for insert
  with check (auth.uid() = author_id and not public.is_banned_now(auth.uid()));
create policy "comments: delete own" on public.comments for delete using (auth.uid() = author_id);
create policy "comments: admin read all"   on public.comments for select using (public.is_admin());
create policy "comments: admin delete all" on public.comments for delete using (public.is_admin());

-- comment_likes：公开读；本人可插删自己的点赞
create policy "comment_likes: read"   on public.comment_likes for select using (true);
create policy "comment_likes: toggle" on public.comment_likes for all
  using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- reports：举报人可提交、可读自己提交的记录；管理员可读全部并标记处理
create policy "reports: insert own" on public.reports for insert with check (auth.uid() = reporter_id);
create policy "reports: read own"   on public.reports for select using (auth.uid() = reporter_id);
create policy "reports: admin read all"  on public.reports for select using (public.is_admin());
create policy "reports: admin handle"   on public.reports for update using (public.is_admin());

-- notifications：收件人读自己收到的；触发者写入；收件人标记已读
create policy "notifications: read own"  on public.notifications for select
  using (auth.uid() = recipient_id);
create policy "notifications: insert actor" on public.notifications for insert
  with check (auth.uid() = actor_id);
create policy "notifications: mark read" on public.notifications for update
  using (auth.uid() = recipient_id) with check (auth.uid() = recipient_id);

-- 管理员跨主体读取通知记录（后台核查用，仅读，不开放写）
create policy "notifications: admin read all" on public.notifications
  for select using (public.is_admin());

-- ----------------------------------------------------------------------------
-- 基础角色授权：anon 公开读，authenticated 写；上方 RLS 策略再限定本人
-- （新建表不会自动继承默认 GRANT，需手动授予 anon / authenticated）
-- ----------------------------------------------------------------------------
grant usage on schema public to anon, authenticated;
grant select on public.profiles, posts, likes, favorites, follows, comments, comment_likes, reports to anon, authenticated;
grant select on public.notifications to authenticated;
grant insert, update, delete on public.posts to authenticated;
grant insert, update, delete on public.likes, favorites, follows, comments, comment_likes to authenticated;
grant insert, update on public.reports to authenticated;
grant insert, update on public.notifications to authenticated;
grant insert, update on public.profiles to authenticated;

-- Edge Function（service_role）取作品/作者、写邮件去重表；RLS 仍绕过，这里补表级 GRANT
grant usage on schema public to service_role;
grant select on public.profiles, public.posts to service_role;
grant insert, update on public.email_outbox to service_role;

-- ============================================================================
-- 触发器：新用户注册自动建 profile；点赞/收藏/评论变动同步冗余计数
-- ============================================================================

-- 注册建档：从 auth.users 的 raw_user_meta_data 取 username/nickname/avatar/bio/status
create or replace function public.handle_new_user()
returns trigger language plpgsql security definer set search_path = public as $$
begin
  insert into public.profiles (id, username, nickname, avatar, bio, status)
  values (
    new.id,
    coalesce(new.raw_user_meta_data->>'username', split_part(new.email, '@', 1)),
    new.raw_user_meta_data->>'nickname',
    new.raw_user_meta_data->>'avatar',
    new.raw_user_meta_data->>'bio',
    new.raw_user_meta_data->>'status'
  )
  on conflict (id) do nothing;
  return new;
end $$;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- 点赞计数同步
create or replace function public.sync_like_count()
returns trigger language plpgsql security definer set search_path = public as $$
begin
  if tg_op = 'INSERT' then
    update public.posts set likes = likes + 1 where id = new.post_id;
  elsif tg_op = 'DELETE' then
    update public.posts set likes = greatest(likes - 1, 0) where id = old.post_id;
  end if;
  return null;
end $$;

create trigger likes_sync after insert or delete on public.likes
  for each row execute function public.sync_like_count();

-- 收藏计数同步
create or replace function public.sync_fav_count()
returns trigger language plpgsql security definer set search_path = public as $$
begin
  if tg_op = 'INSERT' then
    update public.posts set favs = favs + 1 where id = new.post_id;
  elsif tg_op = 'DELETE' then
    update public.posts set favs = greatest(favs - 1, 0) where id = old.post_id;
  end if;
  return null;
end $$;

create trigger favorites_sync after insert or delete on public.favorites
  for each row execute function public.sync_fav_count();

-- 评论点赞计数同步
create or replace function public.sync_comment_like_count()
returns trigger language plpgsql security definer set search_path = public as $$
begin
  if tg_op = 'INSERT' then
    update public.comments set likes = likes + 1 where id = new.comment_id;
  elsif tg_op = 'DELETE' then
    update public.comments set likes = greatest(likes - 1, 0) where id = old.comment_id;
  end if;
  return null;
end $$;

create trigger comment_likes_sync after insert or delete on public.comment_likes
  for each row execute function public.sync_comment_like_count();

-- ----------------------------------------------------------------------------
-- 计数原子自增 RPC（避免前端读改写并发丢更新）；anon / authenticated 均可调用
-- ----------------------------------------------------------------------------
create or replace function public.bump_post_views(p_id uuid)
returns void
language sql security definer set search_path = public as $$
  update public.posts set views = views + 1 where id = p_id;
$$;
grant execute on function public.bump_post_views(uuid) to anon, authenticated;

create or replace function public.bump_post_downloads(p_id uuid)
returns void
language sql security definer set search_path = public as $$
  update public.posts set downloads = downloads + 1 where id = p_id;
$$;
grant execute on function public.bump_post_downloads(uuid) to anon, authenticated;

-- ----------------------------------------------------------------------------
-- 服务端写限流：同一作者发帖 10s 内限一条、评论 8s 内限一条
-- ----------------------------------------------------------------------------
create or replace function public.rate_limit_post()
returns trigger language plpgsql security definer set search_path = public as $$
begin
  if exists (select 1 from public.posts
             where author_id = new.author_id
               and created_at > now() - interval '10 seconds') then
    raise exception '发布太频繁，请稍后再试';
  end if;
  return new;
end $$;

create trigger posts_rate_limit before insert on public.posts
  for each row execute function public.rate_limit_post();

create or replace function public.rate_limit_comment()
returns trigger language plpgsql security definer set search_path = public as $$
begin
  if exists (select 1 from public.comments
             where author_id = new.author_id
               and created_at > now() - interval '8 seconds') then
    raise exception '评论太快，请稍后再发';
  end if;
  return new;
end $$;

create trigger comments_rate_limit before insert on public.comments
  for each row execute function public.rate_limit_comment();

-- 每日注册限额 20：当日注册达上限后，后续注册在 auth.users 插入时回滚
create or replace function public.enforce_signup_quota()
returns trigger
language plpgsql security definer set search_path = public as $$
declare
  v_today int;
begin
  select count(*) into v_today from auth.users
   where created_at >= date_trunc('day', now());
  if v_today > 20 then
    raise exception '今日注册名额已满，请明天再试';
  end if;
  return new;
end $$;

create trigger signup_quota after insert on auth.users
  for each row execute function public.enforce_signup_quota();

-- 收藏分组：本人读写；空 group_id 归默认收藏夹
alter table public.favorite_groups enable row level security;
create policy "favorite_groups: read public" on public.favorite_groups for select using (auth.uid() = owner_id or is_public = true);
create policy "favorite_groups: create own" on public.favorite_groups for insert with check (auth.uid() = owner_id);
create policy "favorite_groups: update own" on public.favorite_groups for update using (auth.uid() = owner_id);
create policy "favorite_groups: delete own" on public.favorite_groups for delete using (auth.uid() = owner_id);
grant select, insert, update, delete on public.favorite_groups to authenticated;

-- 作品评论计数（按 post_id 聚合，供列表卡片 / 详情展示评论条数）
create or replace function public.post_comment_counts()
returns table(post_id uuid, n bigint)
language sql security definer stable set search_path = public as $$
  select post_id, count(*)::bigint from public.comments group by post_id;
$$;
grant execute on function public.post_comment_counts() to anon, authenticated;

-- 账号自助注销：本人删除自身全部公开数据并注销账号（security definer）
create or replace function public.self_delete_account()
returns void
language plpgsql security definer set search_path = public as $$
declare v_uid uuid := auth.uid();
begin
  if v_uid is null then raise exception '未登录，请先登录'; end if;
  delete from public.comment_likes  where user_id = v_uid;
  delete from public.notifications  where recipient_id = v_uid or actor_id = v_uid;
  delete from public.reports        where reporter_id = v_uid;
  delete from public.follows       where follower_id = v_uid or following_id = v_uid;
  delete from public.favorites       where user_id = v_uid;
  delete from public.likes          where user_id = v_uid;
  delete from public.comments        where author_id = v_uid;
  delete from public.posts           where author_id = v_uid;
  delete from public.favorite_groups where owner_id = v_uid;
  delete from public.profiles       where id = v_uid;
  delete from auth.users            where id = v_uid;
end $$;
grant execute on function public.self_delete_account() to authenticated;

-- 审核处置：把违规账号封三天（管理员/RPC 调用），到期自动解封
create or replace function public.ban_user_until(p_uid uuid, p_days int default 3)
returns void
language plpgsql security definer set search_path = public as $$
begin
  if not public.is_admin() then
    raise exception '无权操作';
  end if;
  update public.profiles
    set banned = true,
        banned_until = now() + make_interval(days => p_days)
    where id = p_uid;
end $$;

grant execute on function public.is_banned_now(uuid) to authenticated;
grant execute on function public.ban_user_until(uuid, int) to authenticated;

-- ----------------------------------------------------------------------------
-- 反查索引：我的点赞/收藏按 user_id、我的粉丝按 following_id、作者评论按
-- author_id、广场列表按 status+时间倒序，避免缺索引时全表扫描
-- ----------------------------------------------------------------------------
create index likes_user_idx          on public.likes (user_id);
create index favorites_user_idx      on public.favorites (user_id);
create index follows_following_idx   on public.follows (following_id);
create index comments_author_idx     on public.comments (author_id, created_at desc);
create index posts_status_created_idx on public.posts (status, created_at desc);

-- ============================================================================
-- 存储桶：post-images 公共可读，登录用户可上传；仅本人可改/删自己的文件
-- （在 Storage → Create bucket 建名为 post-images 的公共桶，再配以下策略；
--  若控制台已默认放开 authenticated 写入，可略过策略。）
-- ============================================================================
-- insert into storage.buckets (id, name, public) values ('post-images', 'post-images', true)
--   on conflict (id) do nothing;
--
-- create policy "post-images: read" on storage.objects for select
--   using (bucket_id = 'post-images');
-- create policy "post-images: upload own" on storage.objects for insert
--   with check (bucket_id = 'post-images' and auth.uid()::text = (storage.foldername(name))[1]);
-- create policy "post-images: update own" on storage.objects for update
--   using (bucket_id = 'post-images' and auth.uid()::text = (storage.foldername(name))[1]);
-- create policy "post-images: delete own" on storage.objects for delete
--   using (bucket_id = 'post-images' and auth.uid()::text = (storage.foldername(name))[1]);

-- ============================================================================
-- 功能扩展：关注更新通知 · 站点配置（后台可改维护/封禁页）· 邮件偏好
-- ============================================================================

-- 1) profiles：邮件通知偏好（本人可改，不进特权列守卫）
alter table public.profiles
  add column if not exists notify_email boolean not null default true;

-- 2) notifications：新增「作者发布新作品」通知类型
alter table public.notifications
  drop constraint if exists notifications_type_check;
alter table public.notifications
  add constraint notifications_type_check
  check (type in ('like','fav','comment','mention','follow','post_new'));

-- 3) 站点配置：单行；维护模式开关 + 维护页/封禁页文案（管理员可改）
create table if not exists public.site_config (
  id                   int primary key default 1 check (id = 1),
  maintenance_enabled  boolean not null default false,
  maintenance_title    text not null default '网站维护中',
  maintenance_desc     text not null default '站点正在进行升级维护，稍后再来看看吧。',
  ban_title            text not null default '你的账号已被封禁',
  ban_desc             text not null default '如有疑问请联系管理员。',
  updated_at           timestamptz not null default now()
);
insert into public.site_config (id) values (1) on conflict (id) do nothing;

alter table public.site_config enable row level security;
create policy "site_config: read public" on public.site_config for select using (true);
create policy "site_config: admin write" on public.site_config for all
  using (public.is_admin()) with check (public.is_admin());

grant select on public.site_config to anon, authenticated;

-- 读站点配置（公开）
create or replace function public.get_site_config()
returns public.site_config
language sql security definer stable set search_path = public as $$
  select * from public.site_config where id = 1;
$$;
grant execute on function public.get_site_config() to anon, authenticated;

-- 写站点配置（仅管理员）
create or replace function public.set_site_config(
  p_maintenance_enabled boolean,
  p_maintenance_title   text,
  p_maintenance_desc    text,
  p_ban_title           text,
  p_ban_desc            text
) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not public.is_admin() then
    raise exception '仅管理员可修改站点设置';
  end if;
  update public.site_config set
    maintenance_enabled = coalesce(p_maintenance_enabled, false),
    maintenance_title   = nullif(btrim(coalesce(p_maintenance_title, '')), ''),
    maintenance_desc    = nullif(btrim(coalesce(p_maintenance_desc, '')), ''),
    ban_title           = nullif(btrim(coalesce(p_ban_title, '')), ''),
    ban_desc            = nullif(btrim(coalesce(p_ban_desc, '')), ''),
    updated_at          = now()
  where id = 1;
end $$;
grant execute on function public.set_site_config(boolean, text, text, text, text) to authenticated;

-- 4) 发帖后给关注者写「新作品」站内通知（作者本人或管理员调用一次）
create or replace function public.notify_followers_new_post(p_post_id uuid)
returns void
language plpgsql security definer set search_path = public as $$
declare
  v_author uuid;
  v_title  text;
begin
  if p_post_id is null then raise exception '缺少作品'; end if;
  select author_id, title into v_author, v_title
  from public.posts where id = p_post_id;
  if v_author is null then raise exception '作品不存在'; end if;
  if auth.uid() <> v_author and not public.is_admin() then
    raise exception '无权为该作品通知关注者';
  end if;
  insert into public.notifications (recipient_id, actor_id, type, post_id, body)
  select f.follower_id, v_author, 'post_new', p_post_id, v_title
  from public.follows f
  where f.following_id = v_author
    and f.follower_id <> v_author
    and not public.is_banned_now(f.follower_id);
end $$;
grant execute on function public.notify_followers_new_post(uuid) to authenticated;

-- 5) 邮件待发队列：按 作品+收件人+渠道 去重；状态机 pending/sent/failed，失败按指数退避重试。
create table if not exists public.email_outbox (
  id             uuid primary key default gen_random_uuid(),
  post_id        uuid references public.posts(id) on delete cascade,
  recipient_id   uuid references public.profiles(id) on delete cascade,
  recipient_email text,
  channel        text not null default 'post_new',
  status         text not null default 'pending' check (status in ('pending','sent','failed')),
  attempts       int not null default 0,
  max_attempts   int not null default 5,
  last_error     text,
  next_attempt_at timestamptz not null default now(),
  sent_at        timestamptz,
  created_at     timestamptz not null default now(),
  updated_at     timestamptz not null default now(),
  unique(post_id, recipient_id, channel)
);
create index if not exists email_outbox_due_idx
  on public.email_outbox (status, next_attempt_at);
alter table public.email_outbox enable row level security;
-- 仅 service role（Edge Function / 中继脚本）读写；不建公开策略。

-- 6) 取某帖「尚未发过邮件、开启邮件通知、未封禁」的关注者联系人（内部 join auth.users 取邮箱）
create or replace function public.get_follower_contacts(p_post_id uuid)
returns json
language plpgsql security definer set search_path = public as $$
declare
  v_author uuid;
  v_uid    uuid := auth.uid();
begin
  select author_id into v_author from public.posts where id = p_post_id;
  if v_author is null then raise exception '作品不存在'; end if;
  if v_uid <> v_author and not public.is_admin() then
    raise exception '无权获取该作品的通知联系人';
  end if;
  return coalesce((
    select json_agg(json_build_object(
      'id', pr.id,
      'email', u.email,
      'username', pr.username,
      'nickname', pr.nickname
    ))
    from public.follows f
    join public.profiles pr on pr.id = f.follower_id
    join auth.users u on u.id = pr.id
    where f.following_id = v_author
      and f.follower_id <> v_author
      and pr.notify_email = true
      and u.email is not null and u.email <> ''
      and not public.is_banned_now(pr.id)
      and not exists (
        select 1 from public.email_outbox ob
        where ob.post_id = p_post_id and ob.recipient_id = pr.id and ob.channel = 'post_new'
          and ob.status in ('sent','failed')
      )
  ), '[]'::json);
end $$;
grant execute on function public.get_follower_contacts(uuid) to authenticated;

-- 作品归属不可变：普通用户直接 REST PATCH 不能夹带 author_id 挂到他人名下；
-- 只守卫归属，不碰计数列，避免干扰点赞/浏览量 AFTER 触发器同步。
create or replace function public.guard_post_owner()
returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if public.is_admin() then return new; end if;
  if new.author_id is distinct from old.author_id then
    raise exception '不能变更作品归属';
  end if;
  if new.pinned is distinct from old.pinned then
    raise exception '无权置顶或取消置顶作品';
  end if;
  return new;
end $$;
drop trigger if exists posts_guard_owner on public.posts;
create trigger posts_guard_owner before update on public.posts
  for each row execute function public.guard_post_owner();

-- 置顶：仅管理员 RPC 置/取消
create or replace function public.set_post_pin(p_post_id uuid, p_enabled boolean)
returns void
language plpgsql security definer set search_path = public as $$
begin
  if not public.is_admin() then
    raise exception '仅管理员可置顶作品';
  end if;
  update public.posts set pinned = coalesce(p_enabled, false) where id = p_post_id;
  if not found then raise exception '作品不存在'; end if;
end $$;
grant execute on function public.set_post_pin(uuid, boolean) to authenticated;

-- 标签管理（仅管理员）：合并 / 删除标签
create or replace function public.merge_tag(p_from text, p_to text)
returns void
language plpgsql security definer set search_path = public as $$
declare t_from text := btrim(p_from); t_to text := btrim(p_to);
begin
  if not public.is_admin() then raise exception '仅管理员可管理标签'; end if;
  if t_from = '' or t_to = '' or t_from = t_to then raise exception '标签参数无效'; end if;
  update public.posts
    set tags = array(select distinct unnest(array_replace(tags, t_from, t_to)))
    where t_from = any(tags);
end $$;
grant execute on function public.merge_tag(text, text) to authenticated;

create or replace function public.remove_tag(p_tag text)
returns void
language plpgsql security definer set search_path = public as $$
declare t_tag text := btrim(p_tag);
begin
  if not public.is_admin() then raise exception '仅管理员可管理标签'; end if;
  if t_tag = '' then raise exception '标签参数无效'; end if;
  update public.posts set tags = array_remove(tags, t_tag) where t_tag = any(t_tag);
end $$;
grant execute on function public.remove_tag(text) to authenticated;

-- 全站趋势看板：近 N 天每天新增作品 / 评论 / 用户（公开读）
create or replace function public.site_trend(p_days int default 14)
returns json
language plpgsql security definer stable set search_path = public as $$
declare v_days int := greatest(coalesce(p_days, 14), 1);
begin
  return coalesce((
    select json_agg(row_to_json(d) order by d.day) from (
      select g.day::date as day,
        (select count(*) from public.posts p where date_trunc('day', p.created_at) = g.day)::bigint as posts,
        (select count(*) from public.comments c where date_trunc('day', c.created_at) = g.day)::bigint as comments,
        (select count(*) from public.profiles u where date_trunc('day', u.created_at) = g.day)::bigint as users
      from generate_series(date_trunc('day', now() - make_interval(days => v_days - 1)),
                           date_trunc('day', now()), interval '1 day') g(day)
    ) d
  ), '[]'::json);
end $$;
grant execute on function public.site_trend(int) to anon, authenticated;
