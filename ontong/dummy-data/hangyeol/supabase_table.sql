-- Supabase에 적용한 표 (2026-12-11, 마이그레이션 create_hangyeol_transactions)
-- 데이터는 transactions.csv 488줄 (2026-07~12)을 그대로 넣음. merchant_id 는 public.merchants.id 와 연결.
create table public.hangyeol_transactions (
  tx_id text primary key,
  approved_at timestamptz not null,
  merchant_id bigint not null references public.merchants(id),
  merchant_name text not null,
  "group" text not null,
  area text not null,
  amount integer not null check (amount > 0),
  pay_method text not null check (pay_method in ('신용카드','온통대전')),
  is_good_price boolean not null,
  cashback_rate numeric not null,
  cashback_received integer not null default 0,
  cashback_missed integer not null default 0,
  stage text,      -- 1_일반카드만 / 2_온통대전_발급 / 3_잘_못_씀 / 4_챙겼슈_사용
  sub_type text    -- 업종 세부 (중식·일식·양식 등)
);
create index on public.hangyeol_transactions (merchant_id);
alter table public.hangyeol_transactions enable row level security;
create policy "hangyeol_transactions read for all" on public.hangyeol_transactions for select to anon, authenticated using (true);
