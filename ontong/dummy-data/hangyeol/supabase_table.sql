-- Supabase 표 public.hangyeol_transactions (2026-12-11)
-- 마이그레이션: create_hangyeol_transactions → hangyeol_transactions_add_nonmerchants
-- 데이터: transactions.csv 540줄. 가맹점은 merchant_id(public.merchants.id), 비가맹점은 store_ref(N01~N04, nonmerchants.csv)
create table public.hangyeol_transactions (
  tx_id text primary key,
  approved_at timestamptz not null,
  merchant_id bigint references public.merchants(id),      -- 비가맹점이면 null
  store_ref text,                                           -- 비가맹점 키 (N01 스타벅스 대전둔산점 등)
  is_onton_merchant boolean not null default true,          -- false = 비가맹점 (캐시백 대상 아님)
  merchant_name text not null,
  "group" text not null,
  sub_type text,
  area text not null,
  amount integer not null check (amount > 0),
  pay_method text not null check (pay_method in ('신용카드','온통대전')),
  is_good_price boolean not null,
  cashback_rate numeric not null,
  cashback_received integer not null default 0,
  cashback_missed integer not null default 0,
  over_limit boolean not null default false,
  stage text,
  constraint hangyeol_tx_store_check check ((merchant_id is not null) = is_onton_merchant and (merchant_id is null) = (store_ref is not null))
);
create index on public.hangyeol_transactions (merchant_id);
alter table public.hangyeol_transactions enable row level security;
create policy "hangyeol_transactions read for all" on public.hangyeol_transactions for select to anon, authenticated using (true);
