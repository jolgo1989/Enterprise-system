-- Security audit of the public schema. Read-only: it changes nothing.
-- Run it in the Supabase SQL Editor. It returns one row per finding:
--   PROBLEMA -> something is exposed or unprotected and must be fixed
--   INFO     -> something worth reading once (policies, SECURITY DEFINER functions)
--   RESUMEN  -> the last row: how many PROBLEMA rows there are (you want 0)
--
-- The only intended exposure is: authenticated users can SELECT their own row of `profiles`
-- (row level security decides which row). Everything else goes through the backend, which
-- uses the secret key, so anon and authenticated must have NO privileges on anything else.

with findings as (

  -- 1. Every table must have row level security enabled.
  select 'PROBLEMA' as severity,
         'RLS desactivado en la tabla' as finding,
         format('%I.%I', n.nspname, c.relname) as object
    from pg_class c
    join pg_namespace n on n.oid = c.relnamespace
   where n.nspname = 'public' and c.relkind in ('r', 'p') and not c.relrowsecurity

  union all

  -- 2. anon (not signed in) must have no privilege at all on tables or views.
  select 'PROBLEMA', 'anon tiene permisos sobre la tabla o vista',
         format('%I.%I', n.nspname, c.relname)
    from pg_class c
    join pg_namespace n on n.oid = c.relnamespace
   where n.nspname = 'public' and c.relkind in ('r', 'p', 'v', 'm', 'f')
     and (has_table_privilege('anon', c.oid, 'SELECT,INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
          or has_any_column_privilege('anon', c.oid, 'SELECT,INSERT,UPDATE,REFERENCES'))

  union all

  -- 3. authenticated may only SELECT from profiles. Nothing else, nowhere else.
  select 'PROBLEMA', 'authenticated tiene permisos de más sobre la tabla o vista',
         format('%I.%I', n.nspname, c.relname)
    from pg_class c
    join pg_namespace n on n.oid = c.relnamespace
   where n.nspname = 'public' and c.relkind in ('r', 'p', 'v', 'm', 'f')
     and (
       has_table_privilege('authenticated', c.oid, 'INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')
       or has_any_column_privilege('authenticated', c.oid, 'INSERT,UPDATE,REFERENCES')
       or (c.relname <> 'profiles'
           and (has_table_privilege('authenticated', c.oid, 'SELECT')
                or has_any_column_privilege('authenticated', c.oid, 'SELECT')))
     )

  union all

  -- 4. Functions (callable as /rpc/...) must not be executable by anon or authenticated.
  --    Trigger functions cannot be called through the API, so they are not listed.
  select 'PROBLEMA', 'una función se puede ejecutar con la clave publicable (' ||
         case when has_function_privilege('anon', p.oid, 'EXECUTE') then 'anon' else 'authenticated' end || ')',
         format('%I.%I(%s)', n.nspname, p.proname, pg_get_function_identity_arguments(p.oid))
    from pg_proc p
    join pg_namespace n on n.oid = p.pronamespace
   where n.nspname = 'public'
     and p.prorettype <> 'pg_catalog.trigger'::regtype
     and not exists (select 1 from pg_depend d where d.objid = p.oid and d.deptype = 'e')
     and (has_function_privilege('anon', p.oid, 'EXECUTE')
          or has_function_privilege('authenticated', p.oid, 'EXECUTE'))

  union all

  -- 5. A SECURITY DEFINER function runs with its owner's rights: it must pin search_path.
  select 'PROBLEMA', 'función SECURITY DEFINER sin search_path fijo',
         format('%I.%I(%s)', n.nspname, p.proname, pg_get_function_identity_arguments(p.oid))
    from pg_proc p
    join pg_namespace n on n.oid = p.pronamespace
   where n.nspname = 'public' and p.prosecdef
     and not exists (select 1 from unnest(coalesce(p.proconfig, '{}')) as setting where setting like 'search_path=%')

  union all

  -- Information: every policy and every SECURITY DEFINER function, to read once.
  select 'INFO', 'política de seguridad (RLS)',
         format('%I.%I: "%s" (%s, para %s)', schemaname, tablename, policyname, cmd, array_to_string(roles, ', '))
    from pg_policies
   where schemaname = 'public'

  union all

  select 'INFO', 'función SECURITY DEFINER',
         format('%I.%I(%s)', n.nspname, p.proname, pg_get_function_identity_arguments(p.oid))
    from pg_proc p
    join pg_namespace n on n.oid = p.pronamespace
   where n.nspname = 'public' and p.prosecdef
)
select severity, finding, object
  from (
    select severity, finding, object from findings
    union all
    select 'RESUMEN',
           count(*) filter (where severity = 'PROBLEMA') || ' problema(s) encontrado(s)',
           case when count(*) filter (where severity = 'PROBLEMA') = 0 then 'TODO BIEN' else 'REVISAR LAS FILAS PROBLEMA' end
      from findings
  ) as result
 order by case severity when 'PROBLEMA' then 1 when 'INFO' then 2 else 3 end, finding, object;
