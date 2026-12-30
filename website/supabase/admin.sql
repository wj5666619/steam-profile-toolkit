-- ============================================================================
-- SteamCanvas 后台 · 增量迁移（在 Supabase 控制台 → SQL Editor 执行）
-- 前置：schema.sql 已执行。本文件可重复执行（add column if not exists / drop policy if exists）。
-- 作用：给 profiles 加管理员标记与封禁标记；reports 加处理状态；
--       配置管理员跨主体读写的 RLS；封禁用户禁止发帖/评论。
-- 完成后：在 profiles 表把需要提权的账号 is_admin 置为 true 即可。
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. 扩展列
-- ----------------------------------------------------------------------------
alter table public.profiles
  add column if not exists is_admin boolean not null default false,
  add column if not exists banned   boolean not null default false;

alter table public.reports
  add column if not exists resolved   boolean not null default false,
  add column if not exists handled_at timestamptz;

-- ----------------------------------------------------------------------------
-- 2. 管理员判定函数（security definer，避免策略里重复子查询）
-- ----------------------------------------------------------------------------
create or replace function public.is_admin()
returns boolean
language sql security definer stable set search_path = public as $$
  select exists(
    select 1 from public.profiles
    where id = auth.uid() and is_admin = true
  );
$$;

-- ----------------------------------------------------------------------------
-- 3. 管理员 RLS：跨主体读写（与既有“本人”策略叠加，RLS 策略之间为 OR）
-- ----------------------------------------------------------------------------
-- profiles：管理员可改任意资料（含 is_admin / banned）
drop policy if exists "profiles: admin write all" on public.profiles;
create policy "profiles: admin write all" on public.profiles
  for update using (public.is_admin()) with check (public.is_admin());

-- posts：管理员可读全部（含非公开）、可任意增改删
drop policy if exists "posts: admin read all"   on public.posts;
create policy "posts: admin read all"   on public.posts for select using (public.is_admin());
drop policy if exists "posts: admin insert all" on public.posts;
create policy "posts: admin insert all" on public.posts for insert with check (public.is_admin());
drop policy if exists "posts: admin update all" on public.posts;
create policy "posts: admin update all" on public.posts for update using (public.is_admin());
drop policy if exists "posts: admin delete all" on public.posts;
create policy "posts: admin delete all" on public.posts for delete using (public.is_admin());

-- comments：管理员可读全部、可删任意评论
drop policy if exists "comments: admin read all"   on public.comments;
create policy "comments: admin read all"   on public.comments for select using (public.is_admin());
drop policy if exists "comments: admin delete all" on public.comments;
create policy "comments: admin delete all" on public.comments for delete using (public.is_admin());

-- reports：管理员可读全部举报、可标记处理
drop policy if exists "reports: admin read all"  on public.reports;
create policy "reports: admin read all"  on public.reports for select using (public.is_admin());
drop policy if exists "reports: admin handle"     on public.reports;
create policy "reports: admin handle"     on public.reports for update using (public.is_admin());

-- ----------------------------------------------------------------------------
-- 4. 封禁拦截：被封禁用户（非管理员）禁止发帖 / 评论
--    重建既有本人 insert 策略，附加 banned 判断。
-- ----------------------------------------------------------------------------
drop policy if exists "posts: create own" on public.posts;
create policy "posts: create own" on public.posts for insert
  with check (
    auth.uid() = author_id
    and not exists (select 1 from public.profiles where id = auth.uid() and banned)
  );

drop policy if exists "comments: create" on public.comments;
create policy "comments: create" on public.comments for insert
  with check (
    auth.uid() = author_id
    and not exists (select 1 from public.profiles where id = auth.uid() and banned)
  );

-- ----------------------------------------------------------------------------
-- 5. 授权：authenticated 需能更新举报记录（后台标记处理）
-- ----------------------------------------------------------------------------
grant update on public.reports to authenticated;

-- ----------------------------------------------------------------------------
-- 6. 访问码兑换管理员身份（前端仅持有 anon key，口令只留在后端函数内）
--    登录后在后台守卫页输入访问码，校验通过即把当前账号置为管理员；
--    口令改这里的字符串即可，前端代码里不出现。
-- ----------------------------------------------------------------------------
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
  if p_code is null or p_code <> 'steamcanvas-admin-2026' then
    return false;
  end if;
  update public.profiles
    set is_admin = true
    where id = v_uid;
  return found;
end;
$$;

grant execute on function public.redeem_admin_code(text) to authenticated;

-- ----------------------------------------------------------------------------
-- 7. 管理员跨主体读取通知 / 私信记录（后台核查用，仅读，不开放写）
--    前端后台"通知 / 消息"类别依赖这两条策略；未执行前后端会按本人策略过滤。
-- ----------------------------------------------------------------------------
drop policy if exists "notifications: admin read all" on public.notifications;
create policy "notifications: admin read all" on public.notifications
  for select using (public.is_admin());

drop policy if exists "messages: admin read all" on public.messages;
create policy "messages: admin read all" on public.messages
  for select using (public.is_admin());

grant select on public.notifications, public.messages to authenticated;

-- ----------------------------------------------------------------------------
-- 8. 作品图集字段 + 计数原子自增 RPC + 服务端写限流
--    （前端先按读改写兜底；RPC / 触发器执行后可消除并发丢计数与刷帖）
-- ----------------------------------------------------------------------------
alter table public.posts
  add column if not exists images text[] not null default '{}';

-- 浏览量原子 +1（security definer，避免前端读改写并发丢更新）
create or replace function public.bump_post_views(p_id uuid)
returns void
language sql security definer set search_path = public as $$
  update public.posts set views = views + 1 where id = p_id;
$$;
grant execute on function public.bump_post_views(uuid) to anon, authenticated;

-- 下载计数原子 +1
create or replace function public.bump_post_downloads(p_id uuid)
returns void
language sql security definer set search_path = public as $$
  update public.posts set downloads = downloads + 1 where id = p_id;
$$;
grant execute on function public.bump_post_downloads(uuid) to anon, authenticated;

-- 发帖限流：同一作者 10 秒内仅允许一条新作品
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

drop trigger if exists posts_rate_limit on public.posts;
create trigger posts_rate_limit before insert on public.posts
  for each row execute function public.rate_limit_post();

-- 评论限流：同一作者 8 秒内仅允许一条新评论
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

drop trigger if exists comments_rate_limit on public.comments;
create trigger comments_rate_limit before insert on public.comments
  for each row execute function public.rate_limit_comment();

-- 存储桶收紧复核：post-images 仅允许写本人目录（folder 第一级 = 用户 id），
-- 读保持公共；策略在 Storage → Policies 配置，与 schema.sql 末尾注释一致。

-- ----------------------------------------------------------------------------
-- 9. 每日注册限额（20）+ 定时封禁（违规封三天，到期自动解封）
-- ----------------------------------------------------------------------------
-- 定时封禁到期时间：null 表示永久封禁（沿用 banned 布尔）；有值则到期自动视为解封
alter table public.profiles
  add column if not exists banned_until timestamptz;

-- 封禁判定：被封禁且（永久封禁或未到期）；到期自动放行，无需手动解封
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

-- 发帖 / 评论拦截策略：改用定时封禁判定（永久封禁或三天内未到期）
drop policy if exists "posts: create own" on public.posts;
create policy "posts: create own" on public.posts for insert
  with check (
    auth.uid() = author_id
    and not public.is_banned_now(auth.uid())
  );

drop policy if exists "comments: create" on public.comments;
create policy "comments: create" on public.comments for insert
  with check (
    auth.uid() = author_id
    and not public.is_banned_now(auth.uid())
  );

-- 每日注册限额：当日注册账号达到 20 个后，后续注册在 auth.users 插入时回滚
create or replace function public.enforce_signup_quota()
returns trigger
language plpgsql security definer set search_path = public as $$
declare
  v_today int;
begin
  select count(*) into v_today
    from auth.users
   where created_at >= date_trunc('day', now());
  if v_today > 20 then
    raise exception '今日注册名额已满，请明天再试';
  end if;
  return new;
end $$;

drop trigger if exists signup_quota on auth.users;
create trigger signup_quota after insert on auth.users
  for each row execute function public.enforce_signup_quota();

-- 审核处置用 RPC（security definer，供服务端审核链路把违规账号封三天；管理员仍可手动解禁）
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
-- 10. 特权列守卫：普通用户不能通过直接 REST PATCH 自我提权（is_admin / banned /
--     banned_until / level / username / id）。仅管理员可改这些列；资料昵称/头像/简介/
--     签名不受限。触发器在 update 前拦截，RLS 之外的后端兜底。
-- ----------------------------------------------------------------------------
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

-- ----------------------------------------------------------------------------
-- 11. 作品评论计数（按 post_id 聚合，供列表卡片 / 详情展示评论条数）
-- ----------------------------------------------------------------------------
create or replace function public.post_comment_counts()
returns table(post_id uuid, n bigint)
language sql security definer stable set search_path = public as $$
  select post_id, count(*)::bigint from public.comments group by post_id;
$$;
grant execute on function public.post_comment_counts() to anon, authenticated;

-- ----------------------------------------------------------------------------
-- 12. 收藏分组：分组表 + favorites.group_id（空 group_id 归默认收藏夹）
-- ----------------------------------------------------------------------------
create table if not exists public.favorite_groups (
  id         uuid primary key default gen_random_uuid(),
  owner_id   uuid not null references public.profiles(id) on delete cascade,
  name       text not null check (char_length(name) between 1 and 24),
  created_at timestamptz not null default now()
);

alter table public.favorites
  add column if not exists group_id uuid references public.favorite_groups(id) on delete set null;

alter table public.favorite_groups enable row level security;

drop policy if exists "favorite_groups: read own"   on public.favorite_groups;
create policy "favorite_groups: read own"   on public.favorite_groups for select using (auth.uid() = owner_id);
drop policy if exists "favorite_groups: create own" on public.favorite_groups;
create policy "favorite_groups: create own" on public.favorite_groups for insert with check (auth.uid() = owner_id);
drop policy if exists "favorite_groups: update own" on public.favorite_groups;
create policy "favorite_groups: update own" on public.favorite_groups for update using (auth.uid() = owner_id);
drop policy if exists "favorite_groups: delete own"  on public.favorite_groups;
create policy "favorite_groups: delete own" on public.favorite_groups for delete using (auth.uid() = owner_id);

grant select, insert, update, delete on public.favorite_groups to authenticated;

-- ----------------------------------------------------------------------------
-- 13. 私信通知类型 / 账号自助注销 / 私信未读计数
-- ----------------------------------------------------------------------------
-- 13.1 notifications 类型补充 msg（站内私信通知）
alter table public.notifications drop constraint if exists notifications_type_check;
alter table public.notifications add constraint notifications_type_check
  check (type in ('like','fav','comment','mention','follow','msg'));

-- 13.2 账号自助注销：本人删除自身全部公开数据并注销账号（security definer；
--      函数 owner 拥有跨 schema 权限，前端 anon/authenticated 无需 service_role）
create or replace function public.self_delete_account()
returns void
language plpgsql security definer set search_path = public as $$
declare v_uid uuid := auth.uid();
begin
  if v_uid is null then
    raise exception '未登录，请先登录';
  end if;
  delete from public.messages      where sender_id = v_uid or recipient_id = v_uid;
  delete from public.notifications where recipient_id = v_uid or actor_id = v_uid;
  delete from public.reports       where reporter_id = v_uid;
  delete from public.follows       where follower_id = v_uid or following_id = v_uid;
  delete from public.favorites     where user_id = v_uid;
  delete from public.likes         where user_id = v_uid;
  delete from public.comments       where author_id = v_uid;
  delete from public.posts          where author_id = v_uid;
  delete from public.favorite_groups where owner_id = v_uid;
  delete from public.profiles      where id = v_uid;
  delete from auth.users            where id = v_uid;
end $$;
grant execute on function public.self_delete_account() to authenticated;

-- 13.3 私信未读条数（并入通知铃铛红点）
create or replace function public.chat_unread_count()
returns bigint
language sql security definer stable set search_path = public as $$
  select count(*)::bigint from public.messages
  where recipient_id = auth.uid() and read = false;
$$;
grant execute on function public.chat_unread_count() to authenticated;

-- ----------------------------------------------------------------------------
-- 14. 第三批增量：作品关联游戏 / 评论点赞 / 私信已读回执 / 分组封面 / 私信限流
-- ----------------------------------------------------------------------------

-- 14.1 作品关联游戏（背景 / 展柜挂 Steam appid 与游戏名，便于按游戏筛选）
alter table public.posts
  add column if not exists appid     text,
  add column if not exists game_name text;
create index if not exists posts_appid_idx on public.posts (appid);

-- 14.2 评论点赞（独立点赞表，计数冗余到 comments.likes）
create table if not exists public.comment_likes (
  comment_id uuid references public.comments(id) on delete cascade,
  user_id    uuid references public.profiles(id) on delete cascade,
  created_at timestamptz not null default now(),
  primary key (comment_id, user_id)
);
alter table public.comments add column if not exists likes int not null default 0;

alter table public.comment_likes enable row level security;
drop policy if exists "comment_likes: read" on public.comment_likes;
create policy "comment_likes: read" on public.comment_likes for select using (true);
drop policy if exists "comment_likes: toggle" on public.comment_likes;
create policy "comment_likes: toggle" on public.comment_likes for all
  using (auth.uid() = user_id) with check (auth.uid() = user_id);

grant select on public.comment_likes to anon, authenticated;
grant insert, delete on public.comment_likes to authenticated;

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

drop trigger if exists comment_likes_sync on public.comment_likes;
create trigger comment_likes_sync after insert or delete on public.comment_likes
  for each row execute function public.sync_comment_like_count();

-- 14.3 私信已读回执时间戳（read 布尔已有；撤回 recalled 已有）
alter table public.messages add column if not exists read_at timestamptz;

-- 14.4 收藏分组封面
alter table public.favorite_groups add column if not exists cover text;

-- 14.5 私信限流：同一发送方 10 秒内仅一条
create or replace function public.rate_limit_message()
returns trigger language plpgsql security definer set search_path = public as $$
begin
  if exists (select 1 from public.messages
             where sender_id = new.sender_id
               and created_at > now() - interval '10 seconds') then
    raise exception '私信发送太快，请稍后再试';
  end if;
  return new;
end $$;

drop trigger if exists messages_rate_limit on public.messages;
create trigger messages_rate_limit before insert on public.messages
  for each row execute function public.rate_limit_message();

-- 14.6 账号自助注销补清评论点赞记录
create or replace function public.self_delete_account()
returns void
language plpgsql security definer set search_path = public as $$
declare v_uid uuid := auth.uid();
begin
  if v_uid is null then raise exception '未登录，请先登录'; end if;
  delete from public.comment_likes  where user_id = v_uid;
  delete from public.messages       where sender_id = v_uid or recipient_id = v_uid;
  delete from public.notifications  where recipient_id = v_uid or actor_id = v_uid;
  delete from public.reports        where reporter_id = v_uid;
  delete from public.follows        where follower_id = v_uid or following_id = v_uid;
  delete from public.favorites       where user_id = v_uid;
  delete from public.likes          where user_id = v_uid;
  delete from public.comments        where author_id = v_uid;
  delete from public.posts           where author_id = v_uid;
  delete from public.favorite_groups where owner_id = v_uid;
  delete from public.profiles       where id = v_uid;
  delete from auth.users            where id = v_uid;
end $$;
grant execute on function public.self_delete_account() to authenticated;

-- ----------------------------------------------------------------------------
-- 15. 用户侧反查索引（按本人 / 被关注 / 作者维度查列表时命中，避免全表扫描）
--     既有主键前导列为 post_id / follower_id / post_id，下列查询缺对应索引：
--       · 我的点赞 / 我的收藏：按 user_id 反查
--       · 我的粉丝：按 following_id 反查
--       · 某作者的评论：按 author_id 反查
--       · 公开广场列表：按 status 过滤再按时间倒序
--       · 私信未读 / 按收件人聚合：按 recipient_id + read 过滤
--     全部 if not exists，可重复执行。
-- ----------------------------------------------------------------------------
create index if not exists likes_user_idx       on public.likes (user_id);
create index if not exists favorites_user_idx   on public.favorites (user_id);
create index if not exists follows_following_idx on public.follows (following_id);
create index if not exists comments_author_idx  on public.comments (author_id, created_at desc);
create index if not exists posts_status_created_idx on public.posts (status, created_at desc);
create index if not exists messages_recipient_read_idx on public.messages (recipient_id, read, created_at desc);


