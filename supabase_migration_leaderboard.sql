-- Tabla de clasificaciones: guarda el puntaje total de cada partida de 5 rondas.
create table if not exists leaderboard (
  id uuid primary key default gen_random_uuid(),
  username text not null,
  score integer not null,
  rounds integer default 5,
  created_at timestamptz default now()
);

create index if not exists idx_leaderboard_score on leaderboard (score desc);

alter table leaderboard enable row level security;

-- Lectura pública del ranking
drop policy if exists "Public read leaderboard" on leaderboard;
create policy "Public read leaderboard"
  on leaderboard for select
  using (true);

-- Inserción pública del puntaje al terminar la partida
drop policy if exists "Public insert leaderboard" on leaderboard;
create policy "Public insert leaderboard"
  on leaderboard for insert
  with check (true);

-- Opcional: si querés permitir que un mismo usuario actualice su mejor puntaje
-- en lugar de acumular filas, podés usar una función RPC o hacer la lógica
-- desde el backend. El backend ya muestra el mejor puntaje por usuario.
