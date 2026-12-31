-- Derby Manager, 31/12/2026 : la page d'équipe exportée a changé de forme, et le calendrier ne sortait pas de l'adaptateur.
-- 1. poste « 14.03 DL », emplacement « 99DL-FB » : lus « DL » et « DL (FB) » (ancienne forme toujours lue) ;
-- 2. calendrier sans clé devant la date : heure de la 2e colonne, année déduite de la capture ; score écrit du point de vue du club ;
-- 3. adapt.derbymanager_fixture_src : ajoute le calendrier quand le rapport du match (JSON) n'est pas exporté (bug : 0 ligne) ;
-- 4. un DMC / DML / DMR est un milieu, comme dans les groupes d'entraînement du jeu (il était compté défenseur).
-- Aucune donnée modifiée. Retour en arrière : rejouer 047, 052, 049, 050 et 051 ; adaptateur sans l'« union all ».
-- Test : pipelines/test_derbymanager_sql.py. Fabriqué depuis les définitions du dépôt.

create or replace view silver.dm_squad with (security_invoker = true) as
select s.team_id, s.captured_at,
       coalesce(substring(r->>0 from '([A-Z]{1,4} \([A-Z]+\)|S\d)\s*$'),
                regexp_replace(substring(r->>0 from '([A-Z]{1,4}-[A-Z]+)\s*$'), '^(.*)-(.*)$', '\1 (\2)')) as slot,
       substring(r->>1 from '(\d+)\.\s') ::int as shirt,
       trim(regexp_replace(r->>1, '^(\d+\s+)?\d+\.\s*', '')) as name,
       trim(regexp_replace(r->>2, '^[\d.]+[\s-]+', '')) as pos,
       silver.dm_n(r->>3)::int as age,
       substring(r->>4 from '^(LOW|MED|HIGH)') as intensity,
       r->>5 as tr, silver.dm_n(r->>6)::int as pt, silver.dm_n(r->>7) as condition_pct,
       silver.dm_n(r->>8)::int as form, silver.dm_n(r->>9)::int as sharpness,
       silver.dm_n(r->>10)::int as bu, silver.dm_n(r->>11)::int as pbu, nullif(r->>12, '') as traits,
       silver.dm_n(r->>13)::int as fit, silver.dm_n(r->>14)::int as exp, silver.dm_n(r->>15)::int as pot,
       nullif(r->>16, '') as skill,
       silver.dm_n(r->>17)::int as han, silver.dm_n(r->>18)::int as mar, silver.dm_n(r->>19)::int as tac,
       silver.dm_n(r->>20)::int as posi, silver.dm_n(r->>21)::int as aer, silver.dm_n(r->>22)::int as agi,
       silver.dm_n(r->>23)::int as ant, silver.dm_n(r->>24)::int as cre, silver.dm_n(r->>25)::int as pas,
       silver.dm_n(r->>26)::int as bal, silver.dm_n(r->>27)::int as fir, silver.dm_n(r->>28)::int as tec,
       silver.dm_n(r->>29)::int as acc, silver.dm_n(r->>30)::int as sho, silver.dm_n(r->>31)::int as hea,
       silver.dm_n(r->>32)::int as rea,
       substring(r->>33 from '^([A-Z]+)') as sub_policy,
       silver.dm_n(r->>34)::int as sp_sho, silver.dm_n(r->>35)::int as sp_acc, silver.dm_n(r->>36)::int as sp_pas,
       nullif(substring(r->>37 from '^(.*?)Default'), '-') as sp_pen, nullif(substring(r->>38 from '^(.*?)Default'), '-') as sp_fk,
       nullif(substring(r->>39 from '^(.*?)Default'), '-') as sp_cor,
       silver.dm_n(r->>40)::int as sp_aer, silver.dm_n(r->>41)::int as sp_hea,
       nullif(substring(r->>42 from '^(.*?)Default'), '-') as sp_def, nullif(substring(r->>43 from '^(.*?)Default'), '-') as sp_att,
       silver.dm_n(r->>45)::int as xp, nullif(substring(r->>46 from '^(.*?)Default'), '-') as captain,
       silver.dm_n(r->>47)::int as apps, silver.dm_n(r->>48)::int as st_con, silver.dm_n(r->>49)::int as st_sav,
       silver.dm_n(r->>50)::int as st_tac, silver.dm_n(r->>51)::int as st_pas, silver.dm_n(r->>52)::int as assists,
       r->>53 as shots_on_target, silver.dm_n(r->>54)::int as goals, silver.dm_n(r->>55) as rating,
       nullif(r->>56, '') as cou,
       trim(regexp_replace(r->>57, '^\d+', '')) as tier, silver.dm_n(r->>57)::int as tier_rank,
       silver.dm_n(r->>58)::int as sta, round(silver.dm_n(r->>59) * 100, 1) as satisfaction_pct,
       trim(regexp_replace(r->>60, '^\d+', '')) as role, silver.dm_n(substring(r->>61 from '\d+'))::int as contract_days,
       silver.dm_n(r->>62) as salary, silver.dm_n(r->>63) as price
from silver.dm_team_src s
cross join lateral jsonb_array_elements(s.tables) t
cross join lateral jsonb_array_elements(t->'rows') r
where t->'headers'->>0 = 'SEL' and t->'headers'->>1 = 'NAME'
  and jsonb_array_length(r) >= 64 and coalesce(r->>1, '') <> '';

create or replace view silver.dm_training with (security_invoker = true) as
with t as (
  select s.team_id, s.captured_at, tb
  from silver.dm_team_src s cross join lateral jsonb_array_elements(s.tables) tb
  where tb->'headers'->>0 ~ '^\s*Goalkeepers'
), r as (
  select team_id, captured_at, r, o,
         count(*) filter (where jsonb_array_length(r) = 1) over (partition by team_id order by o) as grp
  from t cross join lateral jsonb_array_elements(tb->'rows') with ordinality x(r, o)
), k(i, sk) as (values (8,'han'),(9,'rea'),(10,'tac'),(11,'pas'),(12,'fir'),(13,'sho'),(14,'posi'),(15,'ant'),
                        (16,'cre'),(17,'tec'),(18,'acc'),(19,'mar'),(20,'aer'),(21,'agi'),(22,'bal'),(23,'hea'))
select r.team_id, r.captured_at, g.grp_name, g.training as group_training,
       trim(regexp_replace(r.r->>0, '\s+[+-]?[\d.]+::.*$', '', 's')) as name,
       substring(r.r->>1 from '^(LOW|MED|HIGH)') as intensity, nullif(r.r->>2, '') as sat,
       silver.dm_n(r.r->>3)::int as pot, r.r->>4 as tr, silver.dm_n(r.r->>5)::int as mentor,
       trim(regexp_replace(r.r->>6, '^[\d.]+-', '')) as pos, silver.dm_n(r.r->>7)::int as age,
       (select jsonb_object_agg(k.sk, silver.dm_n(r.r->>k.i)) from k) as skills,
       (select jsonb_object_agg(k.sk, substring(r.r->>k.i from '\s([+-]\d+)$')::int) from k
         where r.r->>k.i ~ '\s[+-]\d+$') as deltas,
       substring(r.r->>24 from '^([+-]?\d+)')::int as gained, substring(r.r->>24 from '/\s*([+-]?\d+)')::int as lost,
       silver.dm_n(r.r->>25) as price_change,
       silver.dm_n(substring(r.r->>0 from '([+-]?[\d.]+)::')) as value
from r
left join silver.dm_training_groups g on g.team_id = r.team_id and g.grp = r.grp
where jsonb_array_length(r.r) = 26 and r.r->>0 <> 'NAME';

create or replace view silver.dm_market with (security_invoker = true) as
with p as (select * from silver.dm_pages where page_type in ('market', 'market_regions-tab') order by captured_at desc limit 1),
k(i, sk) as (values (12,'han'),(13,'mar'),(14,'tac'),(15,'posi'),(16,'aer'),(17,'agi'),(18,'ant'),(19,'cre'),
                    (20,'pas'),(21,'bal'),(22,'fir'),(23,'tec'),(24,'acc'),(25,'sho'),(26,'hea'),(27,'rea'))
select p.team_id as viewer_team_id, p.captured_at, r->>1 as name, r->>2 as team, nullif(r->>3, '') as decision,
       regexp_replace(r->>4, '^[\d.]+-', '') as pos, silver.dm_n(r->>5)::int as age, nullif(r->>6, '') as country,
       silver.dm_money(regexp_replace(r->>8, '^[\d.]+::', '')) as salary, r->>9 as duration,
       trim(regexp_replace(r->>10, '^\d+', '')) as tier,
       silver.dm_money(regexp_replace(r->>11, '^([\d.]+::)+', '')) as price,
       (select jsonb_object_agg(k.sk, substring(r->>k.i from '::(\d+-\d+)$')) from k) as skill_ranges,
       (select round(avg(silver.dm_n(split_part(substring(r->>k.i from '::(\d+-\d+)$'), '-', 1))), 1) from k) as avg_min,
       (select round(avg(silver.dm_n(split_part(substring(r->>k.i from '::(\d+-\d+)$'), '-', 2))), 1) from k) as avg_max
from p cross join lateral jsonb_array_elements(p.tables) tb
cross join lateral jsonb_array_elements(tb->'rows') r
where tb->'headers'->>3 = 'DECISION' and jsonb_array_length(r) >= 28;

create or replace view silver.dm_fixtures with (security_invoker = true) as
with x as (
  select s.team_id, s.captured_at, o as ord, r
  from silver.dm_team_src s
  cross join lateral jsonb_array_elements(s.tables) tb
  cross join lateral jsonb_array_elements(jsonb_build_array(tb->'headers') || (tb->'rows')) with ordinality x(r, o)
  where jsonb_array_length(tb->'headers') = 8 and tb->'headers'->>2 ~ ':' and jsonb_array_length(r) = 8
), y as (
  select x.*, regexp_replace(r->>0, '^[\d.]+', '') as date_txt, substring(r->>1 from '(\d{1,2}:\d{2})\s*$') as heure,
         substring(r->>0 from '^\d+(?:\.\d+)?')::numeric as cle,
         -- sans clé : « Jan 1 » sans année ; l'année est celle qui met la date au plus près de la capture
         case when r->>0 ~ '^[A-Z][a-z]{2} \d{1,2}$'
              then to_date((r->>0) || ' ' || extract(year from captured_at)::int, 'Mon DD YYYY') end as jour_capture
  from x
), z as (
  select y.*, case when cle is not null then date_trunc('minute', timestamp '1970-01-01' + cle * interval '1 day' + interval '30 seconds')
                   else (case when jour_capture - captured_at::date > 183 then jour_capture - interval '1 year'
                              when captured_at::date - jour_capture > 183 then jour_capture + interval '1 year'
                              else jour_capture::timestamp end)::date + coalesce(heure, '00:00')::time end as coup_envoi
  from y
)
select team_id, captured_at, ord, date_txt, coalesce(to_char(coup_envoi, 'HH24:MI'), heure) as time_txt,
       trim(regexp_replace(split_part(regexp_replace(r->>2, '\s+', ' ', 'g'), ':', 1), '\s+', ' ', 'g')) as competition,
       trim(split_part(regexp_replace(r->>2, '\s+', ' ', 'g'), ':', 2)) as round,
       silver.dm_n(r->>3)::int as attendance, r->>4 = 'H' as is_home,
       trim(regexp_replace(r->>5, '\s*\(.*\)$', '')) as opponent, substring(r->>5 from '\((.*)\)') as opp_rank,
       substring(r->>6 from '(\d+)\s*:\s*\d+\s*$')::int as gf_home_side,   -- en fait : mon score, écrit en premier
       substring(r->>6 from '(\d+)\s*$')::int as ga_away_side,               -- en fait : le score adverse
       substring(r->>6 from '^\((\d+:\d+)\)') as shootout,
       nullif(r->>7, '') as my_result, coup_envoi
from z;

create or replace view adapt.derbymanager_fixture_src with (security_invoker = true) as
select
  'derbymanager'::text                              as game,
  m.team_id::text                                   as team_id,
  m.match_id::text                                  as fixture_id,
  case m.comp when 'L' then 'ligue' when 'C' then 'coupe' when 'F' then 'amical' else 'autre' end as competition_kind,
  null::int                                         as round_no,
  null::int                                         as rounds_total,   -- 28 en Écosse, autres ligues non sourcées
  (m.played_at at time zone 'Europe/Paris')::date   as day,
  m.played_at                                       as scheduled_at,
  true                                              as played,         -- silver.dm_matches = matchs joués seulement
  m.gf                                              as my_score,
  m.ga                                              as opp_score,
  m.my_result                                       as my_result,      -- déjà W/D/L de mon point de vue
  m.opponent                                        as opponent,
  m.is_home                                         as home,
  jsonb_build_object('comp', m.comp, 'comp_name', m.comp_name, 'season', m.season, 'xgf', m.xgf, 'xga', m.xga,
                     'poss_pct', m.poss_pct, 'formation', m.formation) as extras
from silver.dm_matches m
join silver.dm_clubs c on c.team_id = m.team_id
union all
-- calendrier de la page d'équipe (joués et à venir) quand le rapport du match n'est pas exporté ; fuseau de l'heure : celui affiché
select 'derbymanager', f.team_id::text, f.team_id || '-' || to_char(f.coup_envoi, 'YYYYMMDDHH24MI'),
       case when f.competition ~* 'friendl' then 'amical' when f.competition ~* 'cup|coupe' then 'coupe' else 'ligue' end,
       null::int, null::int, f.coup_envoi::date, f.coup_envoi at time zone 'Europe/Paris', f.my_result is not null,
       f.gf_home_side, f.ga_away_side, f.my_result, f.opponent, f.is_home,
       jsonb_build_object('comp_name', f.competition, 'round', f.round, 'source', 'calendrier', 'shootout', f.shootout)
from silver.dm_fixtures f
join silver.dm_clubs c on c.team_id = f.team_id
where f.coup_envoi is not null and not exists (
  select 1 from silver.dm_matches m
  where m.team_id = f.team_id and (m.played_at at time zone 'Europe/Paris')::date = f.coup_envoi::date);

grant select on adapt.derbymanager_fixture_src to assistant_ro;

create or replace view gold.dm_effectif with (security_invoker = true) as
select s.team_id, c.club, s.slot, s.shirt, s.name, s.pos, s.age, s.tier, s.role,
       s.intensity, s.condition_pct, s.form, s.sharpness, s.fit, s.exp, s.pot, s.skill, s.tr,
       s.satisfaction_pct, s.contract_days, s.salary, s.price,
       s.apps, s.goals, s.assists, s.rating, s.bu, s.pbu,
       round((s.han + s.mar + s.tac + s.posi + s.aer + s.agi + s.ant + s.cre + s.pas + s.bal + s.fir + s.tec + s.acc + s.sho + s.hea + s.rea) / 16.0, 1) as moy16,
       s.han, s.mar, s.tac, s.posi, s.aer, s.agi, s.ant, s.cre, s.pas, s.bal, s.fir, s.tec, s.acc, s.sho, s.hea, s.rea,
       case when s.pos ~ '^GK' then 1 when s.pos ~ '^(DM|M|AM)' then 3 when s.pos ~ '^D' then 2 else 4 end as ligne
from silver.dm_squad s join silver.dm_clubs c using (team_id)
order by s.team_id, ligne, s.price desc;

create or replace view gold.dm_poste_scores with (security_invoker = true) as
with s as (select * from gold.dm_effectif)
select s.team_id, s.club, s.name, s.pos, s.age, s.tier, s.role, s.slot, s.price, s.salary, s.contract_days, s.pot,
       round((s.han + s.posi + s.agi + s.aer + s.rea) / 5.0, 1) as note_gk,
       round((s.mar + s.tac + s.posi + s.ant + s.aer) / 5.0, 1) as note_def,
       round((s.pas + s.cre + s.fir + s.tec + s.ant + s.bal) / 6.0, 1) as note_mil,
       round((s.sho + s.acc + s.fir + s.agi + s.hea + s.tec) / 6.0, 1) as note_att,
       case when s.ligne = 1 then round((s.han + s.posi + s.agi + s.aer + s.rea) / 5.0, 1)
            when s.ligne = 2 then round((s.mar + s.tac + s.posi + s.ant + s.aer) / 5.0, 1)
            when s.ligne = 3 then round((s.pas + s.cre + s.fir + s.tec + s.ant + s.bal) / 6.0, 1)
            else round((s.sho + s.acc + s.fir + s.agi + s.hea + s.tec) / 6.0, 1) end as note_poste,
       s.ligne
from s;

create or replace view gold.dm_marche_notes with (security_invoker = true) as
with m as (
  select mk.*,
    case when pos ~ '^GK' then 1 when pos ~ '^(DM|M|AM)' then 3 when pos ~ '^D' then 2 else 4 end as ligne,
    case when pos ~ '^GK' then array['han','posi','agi','aer','rea']
         when pos ~ '^D(?!M)' then array['mar','tac','posi','ant','aer']
         when pos ~ '^(DM|M|AM)' then array['pas','cre','fir','tec','ant','bal']
         else array['sho','acc','fir','agi','hea','tec'] end as cles
  from silver.dm_market mk
), n as (
  select m.*,
    (select avg((silver.dm_n(split_part(v, '-', 1)) + silver.dm_n(split_part(v, '-', 2))) / 2.0)
       from jsonb_each_text(m.skill_ranges) e(k, v) where k = any(m.cles) and v ~ '\d-\d') as note_mid,
    (select avg(silver.dm_n(split_part(v, '-', 1)))
       from jsonb_each_text(m.skill_ranges) e(k, v) where k = any(m.cles) and v ~ '\d-\d') as note_min,
    (select count(*) from jsonb_each_text(m.skill_ranges) e(k, v) where k = any(m.cles) and v ~ '\d-\d') as cles_vues
  from m
), nous as (
  select team_id, ligne, max(note_poste) as meilleur,
         (array_agg(note_poste order by note_poste desc))[least(case ligne when 1 then 1 when 2 then 5 when 3 then 4 else 1 end, count(*)::int)] as dernier_titulaire
  from gold.dm_poste_scores group by team_id, ligne
)
select c.team_id, c.club, n.name, n.team as vendeur, n.pos, n.age, n.tier, n.price, n.salary, n.decision,
       n.cles_vues, round(n.note_min, 1) as note_min, round(n.note_mid, 1) as note_milieu,
       u.meilleur as notre_meilleur, u.dernier_titulaire,
       round(n.note_mid - u.dernier_titulaire, 1) as gain_milieu, round(n.note_min - u.dernier_titulaire, 1) as gain_sur
from n cross join silver.dm_clubs c
join nous u on u.team_id = c.team_id and u.ligne = n.ligne;

create or replace view gold.dm_entrainement_plan with (security_invoker = true) as
with g as (select team_id, grp_name, training, tec_lvl, dec_lvl, mov_lvl from silver.dm_training_groups),
j as (
  select e.*, case e.ligne when 1 then 'Goalkeepers' when 2 then 'Defenders' when 3 then 'Midfielders' else 'Forwards' end as grp_name
  from gold.dm_effectif e
),
sk(code, nom, categorie, cle_gk, cle_d, cle_m, cle_f) as (values
  ('han','Handling','Tactic',true,false,false,false), ('rea','Reaction','Tactic',true,false,false,false),
  ('tac','Tackling','Tactic',false,true,true,false), ('pas','Passing','Tactic',false,false,true,false),
  ('fir','First Touch','Tactic',false,false,true,true), ('sho','Shooting','Tactic',false,false,false,true),
  ('posi','Positioning','Decisions',true,true,false,false), ('ant','Anticipation','Decisions',false,true,true,false),
  ('cre','Creativity','Decisions',false,false,true,false), ('tec','Technique','Decisions',false,false,true,true),
  ('acc','Accuracy','Decisions',false,false,false,true),
  ('mar','Marking','Movement',false,true,false,false), ('aer','Aerial','Movement',true,true,false,false),
  ('agi','Agility','Movement',true,false,false,true), ('bal','Ball Control','Movement',false,false,true,false),
  ('hea','Headers','Movement',false,false,false,true)
),
moy as (
  select j.team_id, j.grp_name, sk.code, sk.nom, sk.categorie,
         case j.grp_name when 'Goalkeepers' then sk.cle_gk when 'Defenders' then sk.cle_d when 'Midfielders' then sk.cle_m else sk.cle_f end as cle,
         round(avg((to_jsonb(j) ->> sk.code)::numeric), 1) as moyenne, count(*) as joueurs
  from j cross join sk
  group by 1, 2, 3, 4, 5, 6
)
select m.team_id, m.grp_name as groupe, g.training as actuel, g.tec_lvl, g.dec_lvl, g.mov_lvl,
       m.nom as competence, m.categorie, m.moyenne, m.joueurs,
       rank() over (partition by m.team_id, m.grp_name order by m.moyenne) = 1 as conseille
from moy m left join g on g.team_id = m.team_id and g.grp_name = m.grp_name
where m.cle;

-- 5. ordre de saisie : les milieux défensifs ont leur place.
create or replace view gold.dm_saisie_squad with (security_invoker = true) as
with q as (
  select s.team_id, s.name, s.pos, s.slot, s.sub_policy,
         substring(s.slot from '^([A-Z]{1,4}) \(') as poste,
         substring(s.slot from '\(([A-Z]+)\)') as role
  from silver.dm_squad s
),
o as (
  select q.*,
         case when q.slot ~ '^S\d' then 100 + substring(q.slot from '\d')::int
              else array_position(array['GK','DL','DLC','DC','DRC','DR','DML','DMLC','DMC','DMRC','DMR','ML','MLC','MC','MRC','MR','FL','FLC','FC','FRC','FR'], q.poste)
         end as ordre
  from q where q.slot is not null
),
v as (select * from gold.dm_verdict_joueurs),
sp as (select * from gold.dm_setpieces),
alt as (
  select distinct on (v.team_id, v.ligne) v.team_id, v.ligne, v.name, v.note_poste
  from v left join o on o.team_id = v.team_id and o.name = v.name
  where o.name is null and v.blessure is null
  order by v.team_id, v.ligne, v.note_poste desc nulls last
),
t as (
  select distinct on (team_id) team_id, defensive_line, pass_preference, pass_focus, shooting, headers
  from silver.dm_tactic order by team_id, captured_at desc
)
select c.club, o.team_id, o.ordre,
       case when o.ordre > 100 then o.slot else o.poste end as poste,
       o.role, o.name, o.pos, v.note_poste, v.condition, v.forme, v.blessure,
       case when o.ordre > 100 then substring(o.sub_policy from '^(RAT|CON|AUTO|DEV|IMP|EMR)') end as statut_entree,
       nullif(concat_ws(' ', case when sp.pen_regle is not null then 'PEN' end, case when sp.fk_regle is not null then 'FK' end,
                        case when sp.cor_regle is not null then 'COR' end, case when sp.def_regle is not null then 'DEF ' || sp.def_regle end,
                        case when sp.att_regle is not null then 'ATT ' || sp.att_regle end, case when sp.cap_regle is not null then 'CAP' end), '') as set_pieces,
       case when o.ordre < 100 and alt.note_poste > v.note_poste then alt.name end as alternative,
       case when o.ordre < 100 and alt.note_poste > v.note_poste then alt.note_poste end as note_alternative
from o
join silver.dm_clubs c using (team_id)
left join v on v.team_id = o.team_id and v.name = o.name
left join sp on sp.team_id = o.team_id and sp.name = o.name
left join alt on alt.team_id = o.team_id and alt.ligne = v.ligne
union all
select c.club, t.team_id, 0, 'Curseurs', null,
       'DL ' || t.defensive_line || ' · PP ' || t.pass_preference || ' · PF ' || t.pass_focus || ' · SH ' || t.shooting || ' · HE ' || t.headers,
       null, null, null, null, null, null, null, null, null
from t join silver.dm_clubs c using (team_id);
