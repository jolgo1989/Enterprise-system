-- Integration test: the whole journey customer -> stock -> order -> indicators -> cancellation.
-- It compares the dashboard and BI numbers BEFORE and AFTER each step, so it works even if your
-- database already has data. Run it in the Supabase SQL Editor. It creates temporary data and
-- ALWAYS ends with an error on purpose so that EVERYTHING is rolled back:
--   * "TEST OK: ..."     -> every step behaved as expected (nothing was saved)
--   * "TEST FAILED: ..." -> a step failed (nothing was saved either)
-- Requires at least one user in Authentication > Users.

do $test$
declare
  tz constant text := 'America/Bogota';
  v_user uuid;
  v_customer uuid;
  v_p1 uuid;
  v_p2 uuid;
  v_order uuid;
  d0 jsonb; d1 jsonb; d2 jsonb; d3 jsonb;   -- dashboard_summary snapshots
  b0 jsonb; b1 jsonb; b2 jsonb;             -- bi_overview snapshots
  v_checks integer := 0;
  v_last_day jsonb;
begin
  select id into v_user from auth.users limit 1;
  if v_user is null then
    raise exception 'TEST FAILED: create at least one user first';
  end if;

  d0 := public.dashboard_summary(tz);
  b0 := public.bi_overview(7, tz);

  -- Step 1: a new customer and two new products (stock 0, so both are "low stock").
  insert into public.customers (full_name) values ('Flow Test Customer') returning id into v_customer;
  insert into public.products (sku, name, price, stock, min_stock)
    values ('FLOW-1', 'Flow product 1', 25000.50, 0, 5) returning id into v_p1;
  insert into public.products (sku, name, price, stock, min_stock)
    values ('FLOW-2', 'Flow product 2', 18000, 0, 0) returning id into v_p2;

  d1 := public.dashboard_summary(tz);
  if (d1->>'customers')::int <> (d0->>'customers')::int + 1 then raise exception 'TEST FAILED: customers should go up by 1'; end if;
  if (d1->>'active_products')::int <> (d0->>'active_products')::int + 2 then raise exception 'TEST FAILED: active products should go up by 2'; end if;
  if (d1->>'low_stock_products')::int <> (d0->>'low_stock_products')::int + 2 then raise exception 'TEST FAILED: both new products are low stock'; end if;
  v_checks := v_checks + 3;

  -- Step 2: restock. Stock goes up through the audited function; nothing is "low" any more.
  perform public.adjust_product_stock(v_p1, 10, 'restock', v_user);
  perform public.adjust_product_stock(v_p2, 20, 'restock', v_user);

  d1 := public.dashboard_summary(tz);
  b1 := public.bi_overview(7, tz);
  if (d1->>'low_stock_products')::int <> (d0->>'low_stock_products')::int then raise exception 'TEST FAILED: restocking should clear the low stock alerts'; end if;
  if (b1->'kpis'->>'units_restocked')::int <> (b0->'kpis'->>'units_restocked')::int + 30 then raise exception 'TEST FAILED: BI should count 30 restocked units'; end if;
  v_checks := v_checks + 2;

  -- Step 3: an order of 6 + 2 units. Total = 6 * 25000.50 + 2 * 18000 = 186003.00.
  v_order := public.create_order(
    v_customer, v_user, null,
    jsonb_build_array(
      jsonb_build_object('product_id', v_p1, 'quantity', 6),
      jsonb_build_object('product_id', v_p2, 'quantity', 2)
    )
  );
  if (select stock from public.products where id = v_p1) <> 4 then raise exception 'TEST FAILED: stock of product 1 should be 4'; end if;
  if (select stock from public.products where id = v_p2) <> 18 then raise exception 'TEST FAILED: stock of product 2 should be 18'; end if;
  v_checks := v_checks + 2;

  -- Step 4: the dashboard and the BI page see the sale.
  d2 := public.dashboard_summary(tz);
  b2 := public.bi_overview(7, tz);
  if (d2->>'orders_today')::int <> (d1->>'orders_today')::int + 1 then raise exception 'TEST FAILED: dashboard should show one more order today'; end if;
  if (d2->>'revenue_today')::numeric <> (d1->>'revenue_today')::numeric + 186003.00 then raise exception 'TEST FAILED: dashboard revenue today should go up by 186003.00'; end if;
  if (d2->>'revenue_week')::numeric <> (d1->>'revenue_week')::numeric + 186003.00 then raise exception 'TEST FAILED: dashboard revenue of the week should go up by 186003.00'; end if;
  if (d2->>'low_stock_products')::int <> (d1->>'low_stock_products')::int + 1 then raise exception 'TEST FAILED: product 1 (stock 4, minimum 5) should now be low stock'; end if;
  if (b2->'kpis'->>'orders')::int <> (b1->'kpis'->>'orders')::int + 1 then raise exception 'TEST FAILED: BI should count one more order'; end if;
  if (b2->'kpis'->>'revenue')::numeric <> (b1->'kpis'->>'revenue')::numeric + 186003.00 then raise exception 'TEST FAILED: BI revenue should go up by 186003.00'; end if;
  if (b2->'kpis'->>'units_sold')::int <> (b1->'kpis'->>'units_sold')::int + 8 then raise exception 'TEST FAILED: BI should count 8 more units sold'; end if;
  v_last_day := (b2->'sales_by_day') -> (jsonb_array_length(b2->'sales_by_day') - 1);
  if (v_last_day->>'revenue')::numeric < 186003.00 then raise exception 'TEST FAILED: today in the chart should include the new sale'; end if;
  -- Dashboard and BI agree with each other about the same day.
  if (v_last_day->>'revenue')::numeric <> (d2->>'revenue_today')::numeric then raise exception 'TEST FAILED: dashboard and BI disagree about today revenue'; end if;
  v_checks := v_checks + 8;

  -- Step 5: cancelling reverses everything: stock, dashboard and BI.
  perform public.cancel_order(v_order, v_user);
  d3 := public.dashboard_summary(tz);
  b2 := public.bi_overview(7, tz);
  if (select stock from public.products where id = v_p1) <> 10 then raise exception 'TEST FAILED: stock of product 1 should be back to 10'; end if;
  if (select stock from public.products where id = v_p2) <> 20 then raise exception 'TEST FAILED: stock of product 2 should be back to 20'; end if;
  if (d3->>'orders_today')::int <> (d1->>'orders_today')::int then raise exception 'TEST FAILED: the cancelled order must leave the dashboard'; end if;
  if (d3->>'revenue_today')::numeric <> (d1->>'revenue_today')::numeric then raise exception 'TEST FAILED: the cancelled order must leave the revenue'; end if;
  if (d3->>'low_stock_products')::int <> (d1->>'low_stock_products')::int then raise exception 'TEST FAILED: low stock should be back to normal'; end if;
  if (b2->'kpis'->>'orders')::int <> (b1->'kpis'->>'orders')::int then raise exception 'TEST FAILED: the cancelled order must leave the BI orders'; end if;
  if (b2->'kpis'->>'revenue')::numeric <> (b1->'kpis'->>'revenue')::numeric then raise exception 'TEST FAILED: the cancelled order must leave the BI revenue'; end if;
  if (b2->'kpis'->>'cancelled_orders')::int <> (b1->'kpis'->>'cancelled_orders')::int + 1 then raise exception 'TEST FAILED: BI should count the cancelled order'; end if;
  v_checks := v_checks + 7;

  -- Step 6: the ledger tells the same story (restock + sale + return).
  if (select sum(delta) from public.stock_movements where product_id = v_p1) <> 10 then raise exception 'TEST FAILED: movements of product 1 should add up to the final stock'; end if;
  if (select count(*) from public.stock_movements where product_id = v_p1 and reason = 'sale') <> 1
     or (select count(*) from public.stock_movements where product_id = v_p1 and reason = 'return') <> 1 then
    raise exception 'TEST FAILED: expected one sale and one return movement';
  end if;
  v_checks := v_checks + 2;

  -- Always roll everything back.
  raise exception 'TEST OK: % checks passed (all test data was rolled back)', v_checks;
end
$test$;
