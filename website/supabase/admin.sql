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
