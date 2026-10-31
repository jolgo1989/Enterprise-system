-- Database test for create_order / cancel_order.
-- Run it in the Supabase SQL Editor. It creates temporary data, checks the rules and then
-- ALWAYS ends with an error on purpose so that EVERYTHING is rolled back:
--   * "TEST OK: ..."  -> all checks passed (nothing was saved)
--   * "TEST FAILED: ..." -> a check failed (nothing was saved either)
-- Requires at least one user in Authentication > Users.

do $test$
declare
  v_user uuid;
  v_customer uuid;
  v_p1 uuid;
  v_p2 uuid;
  v_inactive uuid;
  v_order uuid;
  v_state text;
  v_total numeric;
  v_count integer;
  v_checks integer := 0;
begin
  select id into v_user from auth.users limit 1;
  if v_user is null then
    raise exception 'TEST FAILED: create at least one user first';
  end if;

  insert into public.customers (full_name) values ('Test Customer') returning id into v_customer;
  insert into public.products (sku, name, price, stock) values ('TEST-A', 'Test A', 25000.50, 10) returning id into v_p1;
  insert into public.products (sku, name, price, stock) values ('TEST-B', 'Test B', 18000, 3) returning id into v_p2;
  insert into public.products (sku, name, price, stock, is_active) values ('TEST-C', 'Test C', 1000, 9, false) returning id into v_inactive;

  -- 1. A normal order decreases stock and totals correctly.
  v_order := public.create_order(
    v_customer, v_user, null,
    jsonb_build_array(
      jsonb_build_object('product_id', v_p1, 'quantity', 2),
      jsonb_build_object('product_id', v_p2, 'quantity', 1)
    )
  );
  if (select stock from public.products where id = v_p1) <> 8 then raise exception 'TEST FAILED: stock of A should be 8'; end if;
  if (select stock from public.products where id = v_p2) <> 2 then raise exception 'TEST FAILED: stock of B should be 2'; end if;
  select total into v_total from public.orders where id = v_order;
  if v_total <> 68001.00 then raise exception 'TEST FAILED: total should be 68001.00, got %', v_total; end if;
  v_checks := v_checks + 3;

  -- 2. The price is copied: changing the product later does not change the order.
  update public.products set price = 99999, name = 'Renamed' where id = v_p1;
  if (select unit_price from public.order_items where order_id = v_order and product_id = v_p1) <> 25000.50 then
    raise exception 'TEST FAILED: order item price must not change';
  end if;
  v_checks := v_checks + 1;

  -- 3. All or nothing: if the second item has no stock, the first one is NOT taken either.
  select count(*) into v_count from public.orders;
  begin
    perform public.create_order(
      v_customer, v_user, null,
      jsonb_build_array(
        jsonb_build_object('product_id', v_p1, 'quantity', 1),
        jsonb_build_object('product_id', v_p2, 'quantity', 5)
      )
    );
    raise exception 'TEST FAILED: the order should have been rejected';
  exception when sqlstate 'PS003' then
    null;
  end;
  if (select stock from public.products where id = v_p1) <> 8 then raise exception 'TEST FAILED: stock of A must stay 8'; end if;
  if (select stock from public.products where id = v_p2) <> 2 then raise exception 'TEST FAILED: stock of B must stay 2'; end if;
  if (select count(*) from public.orders) <> v_count then raise exception 'TEST FAILED: a rejected order left a row behind'; end if;
  v_checks := v_checks + 3;

  -- 4. Inactive and unknown products, unknown customer and empty orders are rejected.
  begin
    perform public.create_order(v_customer, v_user, null, jsonb_build_array(jsonb_build_object('product_id', v_inactive, 'quantity', 1)));
    raise exception 'TEST FAILED: inactive product accepted';
  exception when sqlstate 'PS002' then null; end;
  begin
    perform public.create_order(v_customer, v_user, null, jsonb_build_array(jsonb_build_object('product_id', gen_random_uuid(), 'quantity', 1)));
    raise exception 'TEST FAILED: unknown product accepted';
  exception when sqlstate 'PS001' then null; end;
  begin
    perform public.create_order(gen_random_uuid(), v_user, null, jsonb_build_array(jsonb_build_object('product_id', v_p1, 'quantity', 1)));
    raise exception 'TEST FAILED: unknown customer accepted';
  exception when sqlstate 'PS004' then null; end;
  begin
    perform public.create_order(v_customer, v_user, null, '[]'::jsonb);
    raise exception 'TEST FAILED: empty order accepted';
  exception when sqlstate 'PS007' then null; end;
  begin
    perform public.create_order(v_customer, v_user, null, jsonb_build_array(jsonb_build_object('product_id', v_p1, 'quantity', -3)));
    raise exception 'TEST FAILED: negative quantity accepted';
  exception when sqlstate 'PS007' then null; end;
  v_checks := v_checks + 5;

  -- 5. Cancelling gives the units back, exactly once.
  perform public.cancel_order(v_order, v_user);
  if (select stock from public.products where id = v_p1) <> 10 then raise exception 'TEST FAILED: stock of A should be back to 10'; end if;
  if (select stock from public.products where id = v_p2) <> 3 then raise exception 'TEST FAILED: stock of B should be back to 3'; end if;
  select status into v_state from public.orders where id = v_order;
  if v_state <> 'cancelled' then raise exception 'TEST FAILED: order should be cancelled'; end if;
  begin
    perform public.cancel_order(v_order, v_user);
    raise exception 'TEST FAILED: order cancelled twice';
  exception when sqlstate 'PS006' then null; end;
  if (select stock from public.products where id = v_p1) <> 10 then raise exception 'TEST FAILED: stock restored twice'; end if;
  v_checks := v_checks + 4;

  -- 6. A customer with orders cannot be deleted.
  begin
    delete from public.customers where id = v_customer;
    raise exception 'TEST FAILED: customer with orders was deleted';
  exception when foreign_key_violation then null; end;
  v_checks := v_checks + 1;

  -- Always roll everything back.
  raise exception 'TEST OK: % checks passed (all test data was rolled back)', v_checks;
end
$test$;
