-- 30/11 : gold.bv_exports_state en 7 à 13 s → lecture par les colonnes path / http_status (core 038) et l'index
-- (game, source, path, captured_at) ; la date de dernière capture est calculée une seule fois par écran (CTE matérialisée :
-- avant, la sous-requête était réévaluée 5 fois, une par mention de « dernier »). Même résultat, mêmes colonnes.
create or replace view gold.bv_exports_state with (security_invoker = true) as
with vu as materialized (
  select e.ordre, e.ecran, e.pour_quoi, e.max_age_h, e.optionnel_si_vide,
         greatest(
           (select max(r.captured_at) from bronze.raw_pages r
             where r.game = 'basketvibe' and r.source = 'api' and r.http_status = 200 and r.path ~ e.path_re),
           (select max(r.captured_at) from bronze.raw_pages r
             where r.game = 'basketvibe' and r.source = 'dom' and r.page_type = e.page_dom)) as dernier
  from core.export_rule e
  where e.game = 'basketvibe' and e.actif
)
select ordre, ecran, pour_quoi,
       dernier at time zone 'Europe/Paris' as dernier_paris,
       round(extract(epoch from now() - dernier) / 3600) as age_h,
       case
         when dernier is null and optionnel_si_vide then '🟩 optionnel'
         when dernier is null then '🟥 jamais'
         when max_age_h is not null and now() - dernier > make_interval(hours => max_age_h) then
           case when optionnel_si_vide then '🟩 optionnel' else '🟧 à refaire' end
         else '🟩 à jour'
       end as statut
from vu
order by ordre;
