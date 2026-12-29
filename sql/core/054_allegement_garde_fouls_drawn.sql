-- 29/12/2026 : 051 retirait à tort fouls_drawn (lancers provoqués, comparé par pipelines/test_quarts_play_by_play.py). Le champ est
-- gardé et les copies sont complétées sur place depuis bronze : aucune ligne supprimée (la purge du bronze a pu retirer des sources).
-- RETOUR EN ARRIÈRE : rejouer core.bv_sans_fiche de sql/core/051.

set local search_path = '';
set local lock_timeout = '5s';
select pg_advisory_xact_lock(7140001);  -- pas de rafraîchissement pendant la mise à jour

-- joueurs sans les champs de fiche (identité visuelle, taille, poids, nationalité…) ; autre chose qu'une liste : inchangé
create or replace function core.bv_sans_fiche(a jsonb) returns jsonb language sql immutable set search_path to '' as $$
  select case when jsonb_typeof(a) = 'array' then coalesce((select jsonb_agg(case when jsonb_typeof(x) = 'object'
      then x - array['has_player_avatar', 'injury_return_on', 'nationality_code', 'jersey_number', 'height_cm', 'weight_kg',
                     'court_position'] else x end order by n)
    from jsonb_array_elements(a) with ordinality t(x, n)), '[]'::jsonb) else a end $$;

update silver.bv_fixture_api_t t set body = s.body
  from silver.bv_fixture_api_src s
 where s.capture_id = t.capture_id and t.part in ('preview', 'period-box') and t.body is distinct from s.body;
analyze silver.bv_fixture_api_t;
