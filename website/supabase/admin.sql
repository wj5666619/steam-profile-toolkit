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
create policy "profiles: admin write all" on public.profiles
  for update using (public.is_admin()) with check (public.is_admin());

-- posts：管理员可读全部（含非公开）、可任意增改删
create policy "posts: admin read all"   on public.posts for select using (public.is_admin());
create policy "posts: admin insert all" on public.posts for insert with check (public.is_admin());
create policy "posts: admin update all" on public.posts for update using (public.is_admin());
create policy "posts: admin delete all" on public.posts for delete using (public.is_admin());

-- comments：管理员可读全部、可删任意评论
create policy "comments: admin read all"   on public.comments for select using (public.is_admin());
create policy "comments: admin delete all" on public.comments for delete using (public.is_admin());

-- reports：管理员可读全部举报、可标记处理
create policy "reports: admin read all"  on public.reports for select using (public.is_admin());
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
