-- Stage 10: BI indicators.
-- One read-only function calculates every indicator from the real orders, products,
-- customers and stock movements, so the numbers always come from a single consistent snapshot.
-- Only completed orders count as sales; cancelled orders are reported separately.
-- Money leaves the function as text ("68001.00") so nothing is rounded as a float.

create function public.bi_overview(p_days integer, p_timezone text)
returns jsonb
language plpgsql
stable
set search_path = ''
as $$
declare
  v_today date := (now() at time zone p_timezone)::date;
  v_from date;
  v_start timestamptz;
  v_prev_start timestamptz;
  v_result jsonb;
begin
  if p_days is null or p_days < 1 or p_days > 365 then
    raise exception 'invalid period' using errcode = 'PS008';
  end if;

  -- The period is the last p_days calendar days in the business time zone, today included.
  v_from := v_today - (p_days - 1);
  v_start := v_from::timestamp at time zone p_timezone;
  v_prev_start := (v_from - p_days)::timestamp at time zone p_timezone;

  with sales as (
    select o.id, o.customer_id, o.total, o.created_at
      from public.orders o
     where o.status = 'completed'
       and o.created_at >= v_start
  ),
  previous as (
    select o.total
      from public.orders o
     where o.status = 'completed'
       and o.created_at >= v_prev_start
       and o.created_at < v_start
  ),
  days as (
    select d::date as day
      from generate_series(v_from, v_today, interval '1 day') as d
  ),
  by_day as (
    select days.day,
           count(s.id) as orders,
           coalesce(sum(s.total), 0) as revenue
      from days
      left join sales s on (s.created_at at time zone p_timezone)::date = days.day
     group by days.day
  ),
  by_product as (
    select oi.product_id,
           (array_agg(oi.sku order by s.created_at desc))[1] as sku,
           (array_agg(oi.product_name order by s.created_at desc))[1] as name,
           sum(oi.quantity)::integer as units,
           sum(oi.line_total) as revenue
      from public.order_items oi
      join sales s on s.id = oi.order_id
     group by oi.product_id
     order by units desc, revenue desc, 3
     limit 5
  ),
  by_customer as (
    select c.id as customer_id,
           c.full_name,
           count(s.id)::integer as orders,
           sum(s.total) as revenue
      from sales s
      join public.customers c on c.id = s.customer_id
     group by c.id, c.full_name
     order by revenue desc, orders desc, c.full_name
     limit 5
  ),
  low_stock as (
    select p.id, p.sku, p.name, p.stock, p.min_stock
      from public.products p
     where p.is_active and p.stock <= p.min_stock
  )
  select jsonb_build_object(
    'period', jsonb_build_object('days', p_days, 'start', v_from, 'end', v_today),
    'kpis', jsonb_build_object(
      'revenue', (select coalesce(sum(total), 0)::numeric(14, 2)::text from sales),
      'revenue_previous', (select coalesce(sum(total), 0)::numeric(14, 2)::text from previous),
      'orders', (select count(*) from sales),
      'orders_previous', (select count(*) from previous),
      'average_ticket', (select coalesce(round(avg(total), 2), 0)::numeric(14, 2)::text from sales),
      'units_sold', (
        select coalesce(sum(oi.quantity), 0)::integer
          from public.order_items oi join sales s on s.id = oi.order_id
      ),
      'units_restocked', (
        select coalesce(sum(delta), 0)::integer
          from public.stock_movements
         where reason = 'restock' and created_at >= v_start
      ),
      'cancelled_orders', (
        select count(*) from public.orders
         where status = 'cancelled' and created_at >= v_start
      ),
      'new_customers', (select count(*) from public.customers where created_at >= v_start),
      'low_stock_products', (select count(*) from low_stock),
      'inventory_value', (
        select coalesce(sum(price * stock), 0)::numeric(14, 2)::text
          from public.products where is_active
      )
    ),
    'sales_by_day', (
      select coalesce(jsonb_agg(jsonb_build_object(
        'day', day, 'orders', orders, 'revenue', revenue::numeric(14, 2)::text
      ) order by day), '[]'::jsonb)
      from by_day
    ),
    'top_products', (
      select coalesce(jsonb_agg(jsonb_build_object(
        'product_id', product_id, 'sku', sku, 'name', name,
        'units', units, 'revenue', revenue::numeric(14, 2)::text
      ) order by units desc, revenue desc, name), '[]'::jsonb)
      from by_product
    ),
    'top_customers', (
      select coalesce(jsonb_agg(jsonb_build_object(
        'customer_id', customer_id, 'full_name', full_name,
        'orders', orders, 'revenue', revenue::numeric(14, 2)::text
      ) order by revenue desc, orders desc, full_name), '[]'::jsonb)
      from by_customer
    ),
    'low_stock', (
      select coalesce(jsonb_agg(jsonb_build_object(
        'id', id, 'sku', sku, 'name', name, 'stock', stock, 'min_stock', min_stock
      ) order by stock - min_stock, name), '[]'::jsonb)
      from (select * from low_stock order by stock - min_stock, name limit 10) as shown
    )
  ) into v_result;

  return v_result;
end;
$$;

revoke all on function public.bi_overview(integer, text) from public, anon, authenticated;
grant execute on function public.bi_overview(integer, text) to service_role;
