-- 002_harden_profiles_privileges.sql
-- Run once in the Supabase SQL Editor.
--
-- Supabase gives `authenticated` full privileges on new tables by default, and
-- `grant select` in 001 did not remove them. Revoke everything, then grant only
-- what each role needs. Row Level Security still limits users to their own row.

revoke all on public.profiles from anon;
revoke all on public.profiles from authenticated;
grant select on public.profiles to authenticated;
grant all on public.profiles to service_role;

-- Verification (run separately):
-- select grantee, privilege_type
-- from information_schema.role_table_grants
-- where table_schema = 'public' and table_name = 'profiles'
--   and grantee in ('anon', 'authenticated', 'service_role')
-- order by grantee, privilege_type;
--
-- Expected: anon -> nothing; authenticated -> SELECT only; service_role -> all.
