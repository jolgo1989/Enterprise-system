-- Stage 9 (part 2): ERP orders.
-- An order is created or cancelled by a database function, in ONE transaction:
-- either everything happens (order, items, stock decrease, ledger entries) or nothing does.

create table public.orders (
  id uuid primary key default gen_random_uuid(),
  customer_id uuid not null references public.customers (id),
  status text not null default 'completed' check (status in ('completed', 'cancelled')),
  total numeric(12, 2) not null default 0 check (total >= 0),
  notes text check (notes is null or char_length(notes) <= 500),
  created_by uuid references auth.users (id) on delete set null,
  created_at timestamptz not null default now(),
  cancelled_by uuid references auth.users (id) on delete set null,
  cancelled_at timestamptz,
  check ((status = 'cancelled') = (cancelled_at is not null))
);

create index orders_created_at_idx on public.orders (created_at desc);
create index orders_customer_idx on public.orders (customer_id);

-- Each item keeps a COPY of the product name, SKU and price at the moment of the sale,
-- so later price changes or renames never alter the history.
create table public.order_items (
  id uuid primary key default gen_random_uuid(),
  order_id uuid not null references public.orders (id),
  product_id uuid not null references public.products (id),
  sku text not null,
  product_name text not null,
  unit_price numeric(12, 2) not null check (unit_price >= 0),
  quantity integer not null check (quantity > 0),
  line_total numeric(12, 2) not null check (line_total >= 0),
  unique (order_id, product_id)
);

create index order_items_order_idx on public.order_items (order_id);
create index order_items_product_idx on public.order_items (product_id);

-- Creates an order and takes its units out of stock.
-- Prices come from the products table, never from the caller.
-- Error codes (custom SQLSTATEs the backend translates):
--   PS001 product not found     PS002 product inactive     PS003 not enough stock
--   PS004 customer not found    PS007 invalid items
create function public.create_order(
  p_customer_id uuid,
  p_user_id uuid,
  p_notes text,
  p_items jsonb
)
returns uuid
language plpgsql
set search_path = ''
as $$
declare
  v_order_id uuid;
  v_item record;
  v_product public.products;
  v_line_total numeric(12, 2);
  v_total numeric(12, 2) := 0;
begin
  if p_items is null
     or jsonb_typeof(p_items) <> 'array'
     or jsonb_array_length(p_items) = 0 then
    raise exception 'order needs at least one item' using errcode = 'PS007';
  end if;

  perform 1 from public.customers where id = p_customer_id;
  if not found then
    raise exception 'customer not found' using errcode = 'PS004';
  end if;

  insert into public.orders (customer_id, notes, created_by)
  values (p_customer_id, p_notes, p_user_id)
  returning id into v_order_id;

  -- Products are locked in a fixed order (by id), so two orders that share products
  -- can never wait on each other forever (deadlock).
  for v_item in
    select (item ->> 'product_id')::uuid as product_id,
           (item ->> 'quantity')::integer as quantity
      from jsonb_array_elements(p_items) as item
     order by 1
  loop
    if v_item.quantity is null or v_item.quantity <= 0 then
      raise exception 'invalid quantity' using errcode = 'PS007';
    end if;

    select * into v_product
      from public.products
     where id = v_item.product_id
       for update;

    if not found then
      raise exception 'product not found' using errcode = 'PS001', detail = v_item.product_id::text;
    end if;
    if not v_product.is_active then
      raise exception 'product is not available' using errcode = 'PS002', detail = v_product.sku;
    end if;
    if v_product.stock < v_item.quantity then
      raise exception 'not enough stock' using errcode = 'PS003', detail = v_product.sku;
    end if;

    update public.products
       set stock = stock - v_item.quantity
     where id = v_product.id;

    insert into public.stock_movements (product_id, delta, reason, created_by)
    values (v_product.id, -v_item.quantity, 'sale', p_user_id);

    v_line_total := v_product.price * v_item.quantity;

    insert into public.order_items
      (order_id, product_id, sku, product_name, unit_price, quantity, line_total)
    values
      (v_order_id, v_product.id, v_product.sku, v_product.name,
       v_product.price, v_item.quantity, v_line_total);

    v_total := v_total + v_line_total;
  end loop;

  update public.orders set total = v_total where id = v_order_id;

  return v_order_id;
end;
$$;

-- Cancels an order and puts every unit back in stock.
--   PS005 order not found     PS006 order already cancelled
create function public.cancel_order(p_order_id uuid, p_user_id uuid)
returns uuid
language plpgsql
set search_path = ''
as $$
declare
  v_order public.orders;
  v_item record;
begin
  select * into v_order
    from public.orders
   where id = p_order_id
     for update;

  if not found then
    raise exception 'order not found' using errcode = 'PS005';
  end if;
  if v_order.status = 'cancelled' then
    raise exception 'order already cancelled' using errcode = 'PS006';
  end if;

  for v_item in
    select product_id, quantity
      from public.order_items
     where order_id = p_order_id
     order by product_id
  loop
    update public.products
       set stock = stock + v_item.quantity
     where id = v_item.product_id;

    insert into public.stock_movements (product_id, delta, reason, created_by)
    values (v_item.product_id, v_item.quantity, 'return', p_user_id);
  end loop;

  update public.orders
     set status = 'cancelled', cancelled_at = now(), cancelled_by = p_user_id
   where id = p_order_id;

  return p_order_id;
end;
$$;

alter table public.orders enable row level security;
alter table public.order_items enable row level security;

revoke all on table public.orders from anon, authenticated;
revoke all on table public.order_items from anon, authenticated;
grant all on table public.orders to service_role;
grant all on table public.order_items to service_role;

revoke all on function public.create_order(uuid, uuid, text, jsonb) from public, anon, authenticated;
revoke all on function public.cancel_order(uuid, uuid) from public, anon, authenticated;
grant execute on function public.create_order(uuid, uuid, text, jsonb) to service_role;
grant execute on function public.cancel_order(uuid, uuid) to service_role;
