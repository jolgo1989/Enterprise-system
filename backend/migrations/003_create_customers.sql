-- Stage 8: CRM customers table.
-- Only the backend (service_role) reads and writes customers.
-- RLS is enabled with no policies and privileges are revoked, so even if the
-- publishable key leaks, nobody can reach this table directly.

create table public.customers (
  id uuid primary key default gen_random_uuid(),
  full_name text not null check (char_length(full_name) between 2 and 120),
  email text check (email is null or char_length(email) <= 254),
  phone text check (phone is null or char_length(phone) <= 30),
  company text check (company is null or char_length(company) <= 120),
  notes text check (notes is null or char_length(notes) <= 1000),
  created_by uuid references auth.users (id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

-- Two customers cannot share an email (case-insensitive); empty emails are allowed.
create unique index customers_email_unique
  on public.customers (lower(email))
  where email is not null;

create index customers_full_name_idx on public.customers (lower(full_name));

create function public.set_customers_updated_at()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

create trigger customers_set_updated_at
  before update on public.customers
  for each row execute function public.set_customers_updated_at();

alter table public.customers enable row level security;

revoke all on table public.customers from anon, authenticated;
grant all on table public.customers to service_role;
