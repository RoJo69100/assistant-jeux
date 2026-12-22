-- 22/12 : le rafraîchissement du passage a été coupé à 15 min pendant gold.bv_sell_candidates (426 s sur 872 s le matin même).
-- Cause : l'optimiseur estime 1 ligne partout ; le filtre « ligue » poussé dans gold.bv_match_player_lines rend sa lecture très
-- lente (plus de 55 s, contre 8 s si la ligue est filtrée ensuite), et la vue la lisait deux fois. Désormais chaque sous-vue est
-- calculée une seule fois (as materialized) et la ligue est filtrée après. Requête mesurée le 22/12 : 45 s.
-- Colonnes, types et règles de calcul inchangés. Conception : docs/refonte-v3/conception-sell-candidates-rapide.md.
-- Test : pipelines/controles_donnees/test_vues_lentes.py. La vue matérialisée se met à jour au prochain core.rafraichir_vues.
--
-- RETOUR EN ARRIÈRE (éditeur SQL de Supabase) : rejouer le « create or replace view » de sql/gold/089_bv_sell_minutes_sur_4.sql.

set local search_path = '';
set local lock_timeout = '5s';

create or replace view gold.bv_sell_candidates_src with (security_invoker = true) as
with outlook as materialized (select * from gold.bv_player_outlook),
potentiel as materialized (select * from gold.bv_potential_estimate),
postes as materialized (select * from gold.bv_slot_fit),
effectif as materialized (select * from gold.bv_roster_now),
pot as (
  select distinct on (player_id) player_id, potential_est, confidence from potentiel order by player_id, week desc
),
-- MINS-DEBUT
lignes_match as materialized (select * from gold.bv_match_player_lines),
mins as (
  select l.player_id, round(sum(l.min)::numeric / 4, 1) as league_min_last4
  from lignes_match l
  where l.competition = 'league' and l.fixture_id in (
    select x.fixture_id from (select distinct fixture_id, match_day from lignes_match where competition = 'league') x
    order by x.match_day desc, x.fixture_id limit 4)
  group by l.player_id
),
-- MINS-FIN
slot as (select distinct on (player_id) player_id, slot as best_slot, rank_in_slot from postes order by player_id, fit desc)
select o.player_id, o.name, o.position, o.age, o.ps, o.salary, o.salary_per_ps,
       p.potential_est, p.confidence as potential_confidence,
       o.trend_s3, o.ps_s1, o.ps_s2,
       coalesce(m.league_min_last4, 0::numeric) as league_min_last4,
       s.best_slot, s.rank_in_slot,
       r.on_transfer_list,
       case when o.age >= 31 then 'déclin chaque semaine' when o.age = 30 then 'ne progresse plus, déclin dès la saison prochaine'
            when o.age = 29 then 'dernière saison de progression' else null end as age_flag,
       (select count(*) from effectif where not coalesce(on_transfer_list, false) and injury_return_on is null) as available_players
from outlook o
left join pot p using (player_id)
left join mins m using (player_id)
left join slot s using (player_id)
left join effectif r using (player_id);
