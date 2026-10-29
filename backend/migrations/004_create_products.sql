-- Stage 9 (part 1): ERP products and stock movements.
-- Only the backend (service_role) reads and writes these tables.

create table public.products (
  id uuid primary key default gen_random_uuid(),
  sku text not null check (sku ~ '^[A-Z0-9][A-Z0-9._-]{1,39}$'),
  name text not null check (char_length(name) between 2 and 120),
  description text check (description is null or char_length(description) <= 1000),
  price numeric(12, 2) not null check (price >= 0),
  stock integer not null default 0 check (stock >= 0),
  min_stock integer not null default 0 check (min_stock >= 0),
  is_active boolean not null default true,
  created_by uuid references auth.users (id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create unique index products_sku_unique on public.products (sku);
create index products_name_idx on public.products (lower(name));

-- Ledger of every stock change: who, how much and why. Used for audit and, later, BI.
create table public.stock_movements (
  id uuid primary key default gen_random_uuid(),
  product_id uuid not null references public.products (id),
  delta integer not null check (delta <> 0),
  reason text not null check (reason in ('restock', 'damage', 'correction', 'return', 'sale')),
  created_by uuid references auth.users (id) on delete set null,
  created_at timestamptz not null default now()
);

create index stock_movements_product_idx on public.stock_movements (product_id, created_at desc);

create function public.set_products_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

create trigger products_set_updated_at
  before update on public.products
  for each row execute function public.set_products_updated_at();

-- Changes stock and records the movement in ONE transaction.
-- The UPDATE locks the row, so two simultaneous adjustments cannot overwrite each
-- other, and the CHECK (stock >= 0) makes the whole call fail if stock would go negative.
create function public.adjust_product_stock(
  p_product_id uuid,
  p_delta integer,
  p_reason text,
  p_user_id uuid
)
returns public.products
language plpgsql
set search_path = ''
as $$
declare
  v_product public.products;
begin
  update public.products
     set stock = stock + p_delta
   where id = p_product_id
   returning * into v_product;

  if not found then
    raise exception 'product not found' using errcode = 'P0002';
  end if;

  insert into public.stock_movements (product_id, delta, reason, created_by)
  values (p_product_id, p_delta, p_reason, p_user_id);

  return v_product;
end;
$$;

alter table public.products enable row level security;
alter table public.stock_movements enable row level security;

revoke all on table public.products from anon, authenticated;
revoke all on table public.stock_movements from anon, authenticated;
grant all on table public.products to service_role;
grant all on table public.stock_movements to service_role;

revoke all on function public.adjust_product_stock(uuid, integer, text, uuid)
  from public, anon, authenticated;
grant execute on function public.adjust_product_stock(uuid, integer, text, uuid)
  to service_role;
