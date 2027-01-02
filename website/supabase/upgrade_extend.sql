-- ============================================================================
-- 增量升级：关注更新通知 · 站点配置（后台可改维护/封禁页）· 邮件偏好
-- 幂等：可重复执行。与 schema.sql 末尾扩展段保持一致。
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
drop policy if exists "site_config: read public" on public.site_config;
create policy "site_config: read public" on public.site_config for select using (true);
drop policy if exists "site_config: admin write" on public.site_config;
create policy "site_config: admin write" on public.site_config for all
  using (public.is_admin()) with check (public.is_admin());

grant select on public.site_config to anon, authenticated;

create or replace function public.get_site_config()
returns public.site_config
language sql security definer stable set search_path = public as $$
  select * from public.site_config where id = 1;
$$;
grant execute on function public.get_site_config() to anon, authenticated;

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

-- 5) 邮件发件记录：按 作品+收件人+渠道 去重，避免同一帖重复发通知邮件
create table if not exists public.email_outbox (
  id           uuid primary key default gen_random_uuid(),
  post_id      uuid references public.posts(id) on delete cascade,
  recipient_id uuid references public.profiles(id) on delete cascade,
  channel      text not null default 'post_new',
  sent_at      timestamptz not null default now(),
  unique(post_id, recipient_id, channel)
);
alter table public.email_outbox enable row level security;
-- 仅 service role（Edge Function）读写；不建公开策略。
grant usage on schema public to service_role;
grant select on public.profiles, public.posts to service_role;
grant insert on public.email_outbox to service_role;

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
      )
  ), '[]'::json);
end $$;
grant execute on function public.get_follower_contacts(uuid) to authenticated;

-- 7) 修复账号注销：旧版 RPC 残留对不存在的 public.messages 的删除，重建为当前表清单
create or replace function public.self_delete_account()
returns void
language plpgsql security definer set search_path = public as $$
declare v_uid uuid := auth.uid();
begin
  if v_uid is null then raise exception '未登录，请先登录'; end if;
  delete from public.comment_likes  where user_id = v_uid;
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

-- 8) 安全加固：作品归属不可变。普通用户直接 REST PATCH 自己作品时不能夹带
--    author_id 把作品挂到他人名下；管理员不受限。计数列（likes/views/...）由
--    AFTER 触发器同步，这里只守卫归属，避免干扰点赞/浏览量计数。
create or replace function public.guard_post_owner()
returns trigger
language plpgsql security definer set search_path = public as $$
begin
  if public.is_admin() then return new; end if;
  if new.author_id is distinct from old.author_id then
    raise exception '不能变更作品归属';
  end if;
  return new;
end $$;
drop trigger if exists posts_guard_owner on public.posts;
create trigger posts_guard_owner before update on public.posts
  for each row execute function public.guard_post_owner();

-- 9) email_outbox 改为「待发队列」：状态机 + 退避重试。
--    status: pending 待发 / sent 成功(终态) / failed 超过最大次数(终态)
--    attempts 已尝试次数；max_attempts 最大尝试；last_error 最近错误摘要；
--    next_attempt_at 下次可重试时间（指数退避）；created_at/updated_at 审计。
alter table public.email_outbox add column if not exists status text not null default 'pending';
alter table public.email_outbox add column if not exists recipient_email text;
alter table public.email_outbox add column if not exists attempts int not null default 0;
alter table public.email_outbox add column if not exists max_attempts int not null default 5;
alter table public.email_outbox add column if not exists last_error text;
alter table public.email_outbox add column if not exists next_attempt_at timestamptz not null default now();
alter table public.email_outbox add column if not exists created_at timestamptz not null default now();
alter table public.email_outbox add column if not exists updated_at timestamptz not null default now();

-- 历史存量记录都是“成功去重”，回填为 sent（终态），不再参与重试。
update public.email_outbox set status = 'sent' where status = 'pending';

alter table public.email_outbox drop constraint if exists email_outbox_status_check;
alter table public.email_outbox add constraint email_outbox_status_check
  check (status in ('pending','sent','failed'));

-- 中继捞待发：按状态 + 下次尝试时间排序。
create index if not exists email_outbox_due_idx
  on public.email_outbox (status, next_attempt_at);

-- service_role 需要回写队列状态（成功/失败/退避）。
grant insert, update on public.email_outbox to service_role;

-- 去重口径：仅「已成功 sent / 最终失败 failed」不再重复入队；
-- pending（仍在队列等待重试）不算已通知，也不重复入队。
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

-- ============================================================================
-- 10) 精选置顶 / 主页横幅 / 社交链接 / 分组公开分享 / 标签管理 / 趋势看板
-- ============================================================================

-- 10.1 精选置顶：posts.pinned，仅管理员可置/取消；普通用户列变更被触发器拦截
alter table public.posts add column if not exists pinned boolean not null default false;
create index if not exists posts_pinned_idx on public.posts (pinned desc, created_at desc);

create or replace function public.set_post_pin(p_post_id uuid, p_enabled boolean)
returns void
language plpgsql security definer set search_path = public as $$
begin
  if not public.is_admin() then
    raise exception '仅管理员可置顶作品';
  end if;
  update public.posts set pinned = coalesce(p_enabled, false) where id = p_post_id;
  if not found then
    raise exception '作品不存在';
  end if;
end $$;
grant execute on function public.set_post_pin(uuid, boolean) to authenticated;

-- 置顶列守卫：并入既有归属守卫，非管理员不能改 pinned（管理员放行）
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

-- 10.2 主页横幅 + 社交链接（本人可改，不进特权列守卫；links 为 [{label,url}] JSON 数组）
alter table public.profiles add column if not exists banner text;
alter table public.profiles add column if not exists links jsonb not null default '[]'::jsonb;

-- 10.3 收藏分组公开分享：is_public 放开他人只读
alter table public.favorite_groups add column if not exists is_public boolean not null default false;
drop policy if exists "favorite_groups: read own" on public.favorite_groups;
create policy "favorite_groups: read public" on public.favorite_groups for select
  using (auth.uid() = owner_id or is_public = true);

-- 10.4 标签管理（仅管理员）：合并标签 / 删除标签，批量改写 posts.tags 数组
create or replace function public.merge_tag(p_from text, p_to text)
returns void
language plpgsql security definer set search_path = public as $$
declare
  t_from text := btrim(p_from);
  t_to   text := btrim(p_to);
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

-- 10.5 全站趋势看板：近 N 天每天新增作品 / 评论 / 用户（公开读，后台概览展示）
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
