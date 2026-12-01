-- 01/12/2026 : la fiche tactique Hockey Nation, le registre du Match Engine et l'étude des événements expiraient
-- (« statement timeout »). Cause : silver.hn_api calcule `route` par expression régulière et teste le statut HTTP dans le
-- payload ; chaque lecture filtrée par route parcourait et décompressait les 4 400 pages API Hockey Nation (2,26 s pour une
-- seule ligne de lineups). Index partiel sur l'expression exacte de la vue : 1,1 ms (EXPLAIN ANALYZE du 01/12).
-- Appliqué en base le 01/12 par le connecteur Supabase (CONCURRENTLY : pas de verrou d'écriture, hors transaction).
create index concurrently if not exists raw_pages_hn_api_route on bronze.raw_pages
  ((regexp_replace(regexp_replace(split_part(source_url, '?'::text, 1), '^https?://[^/]+/api'::text, ''::text),
                   '[0-9a-f]{8}-[0-9a-f-]{27}'::text, ':id'::text, 'g'::text)), captured_at desc)
  where game = 'hockeynation'::text and source = 'api'::text and coalesce((payload ->> 'status'::text)::integer, 200) = 200;
