-- Jauge après une signature : facteur observé au lieu de « ÷ 2 » (10/12/2026, consigne de l'utilisateur).
-- Observation : le 09/12, le jeu affiche 61 % → 24 % pour la signature de Malik Masson (capture de l'utilisateur), soit × 24/61
-- (0,39) ; le manuel [M§4.2] dit « environ la moitié » (61 → 30,5). Une seule mesure : à confirmer à la prochaine signature
-- (si l'écart persiste, le facteur reste ; sinon revenir à 0,5). Le reste de la vue est celui de 010_bv_academy.sql.
-- Test : pipelines/test_academie_signature.py.
create or replace view gold.bv_academy_gauge_projection with (security_invoker = true) as
with now_ as (select academy_score as s from silver.bv_academy_weekly order by week desc limit 1),
start as (select 'sans signature' as scenario, s from now_ union all select 'après une signature', round(s * 24.0 / 61.0, 1) from now_),
pos as (  -- position fractionnaire de la jauge sur chaque courbe
  select st.scenario, st.s, c.investment,
         (select c1.step + (st.s - c1.score)::numeric / nullif(c2.score - c1.score, 0)
          from gold.bv_academy_curve c1 join gold.bv_academy_curve c2 on c2.investment = c1.investment and c2.step = c1.step + 1
          where c1.investment = c.investment and st.s >= c1.score and st.s < c2.score) as p,
         (select max(step) from gold.bv_academy_curve where investment = c.investment) as last_step
  from start st cross join (select distinct investment from gold.bv_academy_curve) c
),
w as (select generate_series(1, 8) as week)
select pos.scenario, pos.investment, w.week,
       round(case when pos.p is null then (select max(score) from gold.bv_academy_curve where investment = pos.investment)  -- déjà au plafond
                  when pos.p + w.week >= pos.last_step then (select max(score) from gold.bv_academy_curve where investment = pos.investment)
                  else (select c1.score + (c2.score - c1.score) * ((pos.p + w.week) - floor(pos.p + w.week))
                        from gold.bv_academy_curve c1 join gold.bv_academy_curve c2 on c2.investment = c1.investment and c2.step = c1.step + 1
                        where c1.investment = pos.investment and c1.step = floor(pos.p + w.week)::int) end, 1) as score
from pos cross join w
union all
select st.scenario, 0, w.week, greatest(0, st.s - 5 * w.week) from start st cross join w
order by 1, 2 desc, 3;
comment on view gold.bv_academy_gauge_projection is
  'Projection de jauge sur 8 semaines. Après signature : × 24/61 (une seule mesure : 61 → 24, Malik Masson, 09/12/2026), pas ÷ 2.';
