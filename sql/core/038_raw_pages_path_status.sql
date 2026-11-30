-- 30/11 : les vues qui cherchent une page d'API par son chemin (regexp sur source_url) et son statut (payload->>'status')
-- relisaient le JSON entier de chaque page à chaque requête : gold.bv_exports_state prenait 7 à 13 s, et le plan du jour
-- dépassait les délais (11 à 64 requêtes sur 66 en échec le 30/11). Deux colonnes calculées une fois à l'insertion, et un index.
-- Les données brutes ne changent pas (colonnes dérivées, bronze reste immuable).
alter table bronze.raw_pages
  add column if not exists path text
    generated always as (regexp_replace(split_part(coalesce(source_url, ''), '?', 1), '^https?://[^/]+', '')) stored,
  add column if not exists http_status int
    generated always as (coalesce((payload ->> 'status')::int, 200)) stored;

create index if not exists raw_pages_game_source_path_time
  on bronze.raw_pages (game, source, path, captured_at desc);
