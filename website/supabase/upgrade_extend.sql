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
create policy "site_config: read public" on public.site_config for select using (true);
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
