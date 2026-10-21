-- Tabla para partidas 1vs1 (compartida vía game_id / QR)
create table if not exists games_1vs1 (
  game_id text primary key,           -- código corto (8 chars) para QR
  p1_name text not null,
  p1_avatar text not null,
  p1_score integer default 0,
  p2_name text not null,
  p2_avatar text not null,
  p2_score integer default 0,
  current_turn integer default 1,     -- 1 = p1, 2 = p2
  round integer default 0,
  max_rounds integer default 3,
  status text default 'playing',      -- playing, finished
  current_location_id text,           -- id de LOCATIONS actual
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- Índice para consultas rápidas
create index if not exists idx_games_1vs1_status on games_1vs1(status);

-- RLS (Row Level Security) - permitir lectura/escritura pública para simplicidad
-- En producción querrás políticas más estrictas
alter table games_1vs1 enable row level security;

-- Política: cualquiera puede leer partidas en juego
create policy "Public read playing games"
  on games_1vs1 for select
  using (status = 'playing');

-- Política: cualquiera puede crear partidas
create policy "Public insert games"
  on games_1vs1 for insert
  with check (true);

-- Política: cualquiera puede actualizar partidas en juego
create policy "Public update playing games"
  on games_1vs1 for update
  using (status = 'playing')
  with check (status in ('playing', 'finished'));

-- Verificar que la tabla scores tenga user_id referenciando profiles
-- (ya debería existir de la migración anterior)