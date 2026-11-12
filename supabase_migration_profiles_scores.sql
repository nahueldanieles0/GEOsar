-- Tablas básicas para GEOsar
create table if not exists profiles (
  id uuid primary key default gen_random_uuid(),
  username text unique not null,
  created_at timestamptz default now()
);

create table if not exists scores (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references profiles(id) on delete cascade,
  score integer not null,
  distance_km double precision,
  location_id text,
  created_at timestamptz default now()
);

alter table profiles enable row level security;
alter table scores enable row level security;

-- Políticas públicas simples (ajusta en producción si lo deseas)
drop policy if exists "Public read profiles" on profiles;
create policy "Public read profiles" on profiles for select using (true);

drop policy if exists "Public insert profiles" on profiles;
create policy "Public insert profiles" on profiles for insert with check (true);

drop policy if exists "Public read scores" on scores;
create policy "Public read scores" on scores for select using (true);

drop policy if exists "Public insert scores" on scores;
create policy "Public insert scores" on scores for insert with check (true);
