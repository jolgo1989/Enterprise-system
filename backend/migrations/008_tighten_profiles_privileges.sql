-- Stage 12: least privilege on profiles.
-- Migration 001 gave `authenticated` the SELECT privilege but never took away the others that
-- Supabase grants by default to new tables. Row level security already blocks every write
-- (there are no insert/update/delete policies), so this was not exploitable, but a privilege
-- that is not needed should not exist. This is safe to run more than once.

revoke all on table public.profiles from anon, authenticated;
grant select on table public.profiles to authenticated;
grant all on table public.profiles to service_role;
