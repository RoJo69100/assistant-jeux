-- 29/12/2026 (accord de l'utilisateur, « Captures seulement ») : silver.bv_fixture_api_t ne garde du corps des pages de match
-- que ce qui est lu (≈ 6,5 Mo de moins). Le brut complet reste dans bronze. Une clé de plus à lire = l'enlever de
-- core.bv_alleger, puis rejouer les deux dernières instructions (truncate, insert).
-- RETOUR EN ARRIÈRE (éditeur SQL, une transaction) : 1. select pg_advisory_xact_lock(7140001);
--   2. create or replace view silver.bv_fixture_api_src : la définition ci-dessous avec « body » à la place de
--      « core.bv_alleger(...) as body » ; 3. truncate silver.bv_fixture_api_t; insert into silver.bv_fixture_api_t
--      select * from silver.bv_fixture_api_src; 4. drop function core.bv_alleger(text, jsonb), core.bv_sans_fiche(jsonb),
--      core.bv_noms(jsonb).
-- ÉTAT : appliquée le 29/12, lectures identiques avant et après ; table 37,7 → 29,2 Mo (relevé de 13 h 56, heure de Zurich).

set local search_path = '';
set local lock_timeout = '5s';
select pg_advisory_xact_lock(7140001);  -- pas de rafraîchissement pendant la bascule

-- joueurs sans les champs de fiche (identité visuelle, taille, poids, nationalité…) ; autre chose qu'une liste : inchangé
create or replace function core.bv_sans_fiche(a jsonb) returns jsonb language sql immutable set search_path to '' as $$
  select case when jsonb_typeof(a) = 'array' then coalesce((select jsonb_agg(case when jsonb_typeof(x) = 'object'
      then x - array['has_player_avatar', 'injury_return_on', 'nationality_code', 'jersey_number', 'height_cm', 'weight_kg',
                     'court_position', 'fouls_drawn'] else x end order by n)
    from jsonb_array_elements(a) with ordinality t(x, n)), '[]'::jsonb) else a end $$;

-- joueurs réduits au nom (composition adverse probable, seule lecture de l'aperçu de la page Tactics)
create or replace function core.bv_noms(a jsonb) returns jsonb language sql immutable set search_path to '' as $$
  select case when jsonb_typeof(a) = 'array' then coalesce((select jsonb_agg(jsonb_build_object('last_name', x -> 'last_name') order by n)
    from jsonb_array_elements(a) with ordinality t(x, n)), '[]'::jsonb) else a end $$;

create or replace function core.bv_alleger(part text, b jsonb) returns jsonb language sql immutable set search_path to '' as $$
  select case
    when jsonb_typeof(b) is distinct from 'object' then b
    when part = 'preview' then
      (b - array['score_momentum', 'home_kit', 'away_kit', 'home_leaders', 'away_leaders', 'home_recent_form', 'away_recent_form'])
      || (select coalesce(jsonb_object_agg(k, core.bv_sans_fiche(b -> k)), '{}'::jsonb)
            from unnest(array['players', 'home_players', 'away_players']) k where b ? k)
    when part = 'period-box' and b ? 'players' then b || jsonb_build_object('players', core.bv_sans_fiche(b -> 'players'))
    when part = 'play-by-play' and jsonb_typeof(b -> 'play_by_play') = 'array' then
      b || jsonb_build_object('play_by_play', coalesce((select jsonb_agg(case when jsonb_typeof(x) = 'object'
          then x - 'action_group' else x end order by n)
        from jsonb_array_elements(b -> 'play_by_play') with ordinality t(x, n)), '[]'::jsonb))
    when part = 'match-tactics' and jsonb_typeof(b -> 'preview') = 'object' then
      b || jsonb_build_object('preview', (select coalesce(jsonb_object_agg(k, core.bv_noms(b -> 'preview' -> k)), '{}'::jsonb)
        from unnest(array['home_players', 'away_players']) k where b -> 'preview' ? k))
    else b end $$;

revoke all on function core.bv_alleger(text, jsonb), core.bv_sans_fiche(jsonb), core.bv_noms(jsonb) from public;
grant execute on function core.bv_alleger(text, jsonb), core.bv_sans_fiche(jsonb), core.bv_noms(jsonb) to assistant_ro;

create or replace view silver.bv_fixture_api_src with (security_invoker = true) as
select capture_id, captured_at, day, endpoint, team_id,
       core.bv_alleger("substring"(endpoint, '^/(?:fixtures|friendlies|cup-fixtures)/[0-9a-f-]{36}/(.+)$'), body) as body,
       query,
       "substring"(endpoint, '^/(?:fixtures|friendlies|cup-fixtures)/([0-9a-f-]{36})/')::uuid as fixture_id,
       "substring"(endpoint, '^/(?:fixtures|friendlies|cup-fixtures)/[0-9a-f-]{36}/(.+)$') as part,
       case when endpoint like '/friendlies/%' then 'friendly' when endpoint like '/cup-fixtures/%' then 'cup' else 'league' end
         as competition
  from silver.bv_api a
 where endpoint ~ '^/(fixtures|friendlies|cup-fixtures)/[0-9a-f-]{36}/';

truncate silver.bv_fixture_api_t;
insert into silver.bv_fixture_api_t select * from silver.bv_fixture_api_src;
analyze silver.bv_fixture_api_t;
