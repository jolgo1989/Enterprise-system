-- Estructura de la tabla en supabase

-- 001_create_profiles.sql
-- Run once in the Supabase SQL Editor.
--
-- Creates the `profiles` table (one row per user in auth.users), a trigger that
-- fills it automatically on sign-up, and Row Level Security so users can only
-- read their own profile. Roles are never taken from user-supplied data.

create table public.profiles (
  id uuid primary key references auth.users (id) on delete cascade,
  full_name text not null check (char_length(full_name) between 1 and 100),
  role text not null default 'pending'
    check (role in ('pending', 'seller', 'warehouse', 'manager', 'admin')),
  created_at timestamptz not null default now()
);

comment on table public.profiles is 'Application data for each authenticated user, including the role.';
comment on column public.profiles.role is 'pending = no module access until an admin assigns a role.';

-- Create the profile automatically when a user signs up.
-- SECURITY DEFINER lets the function write to public.profiles even though the
-- user is not allowed to. The role always starts as "pending".
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  insert into public.profiles (id, full_name)
  values (
    new.id,
    coalesce(nullif(left(trim(new.raw_user_meta_data ->> 'full_name'), 100), ''), 'Sin nombre')
  );
  return new;
end;
$$;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- Row Level Security: users can only read their own row.
-- There are no insert/update/delete policies on purpose, so a user cannot change
-- their own role. Role changes are made by the backend with the secret key.
alter table public.profiles enable row level security;

create policy "Users can read their own profile"
  on public.profiles
  for select
  to authenticated
  using ((select auth.uid()) = id);

-- Table privileges (checked before RLS). authenticated must stay read-only:
-- no INSERT/UPDATE/DELETE, so even a future permissive RLS policy cannot
-- expose role changes.
revoke all on public.profiles from anon, authenticated;
grant select on public.profiles to authenticated;
grant all on public.profiles to service_role;
