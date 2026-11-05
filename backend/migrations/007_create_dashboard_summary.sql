-- Stage 11: numbers for the main dashboard.
-- One cheap read-only function; the backend decides which parts each role may see.
-- Money leaves as text ("68001.00"). "Today" and "the last 7 days" use the store's time zone.

create function public.dashboard_summary(p_timezone text)
returns jsonb
language plpgsql
stable
set search_path = ''
as $$
declare
  v_today date := (now() at time zone p_timezone)::date;
  v_today_start timestamptz := v_today::timestamp at time zone p_timezone;
  v_week_start timestamptz := (v_today - 6)::timestamp at time zone p_timezone;
begin
  return jsonb_build_object(
    'customers', (select count(*) from public.customers),
    'active_products', (select count(*) from public.products where is_active),
    'low_stock_products', (
      select count(*) from public.products where is_active and stock <= min_stock
    ),
    'orders_today', (
      select count(*) from public.orders
       where status = 'completed' and created_at >= v_today_start
    ),
    'revenue_today', (
      select coalesce(sum(total), 0)::numeric(14, 2)::text from public.orders
       where status = 'completed' and created_at >= v_today_start
    ),
    'revenue_week', (
      select coalesce(sum(total), 0)::numeric(14, 2)::text from public.orders
       where status = 'completed' and created_at >= v_week_start
    )
  );
end;
$$;

revoke all on function public.dashboard_summary(text) from public, anon, authenticated;
grant execute on function public.dashboard_summary(text) to service_role;
