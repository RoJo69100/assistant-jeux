-- Quarts-temps BasketVibe recalculés depuis le play-by-play (22/12/2026, demande de l'utilisateur : « corrige, tu me fais répéter les exports »).
-- Constat (bronze.raw_pages) : dernier /period-box reçu le 16/12 à 20:54 ; dès le 18/12 à 14:52 la page de match n'appelle plus que
-- /preview, /play-by-play et /match-tactics-used. Réexporter la page ne rend donc jamais les quarts.
-- Les deux pages encore servies suffisent : le play-by-play donne chaque action (joueur, quart), l'aperçu donne le cinq de chaque quart
-- (home/away_lineup_by_quarter) ; les remplacements en cours de quart (blessure, 6 fautes) sont dans le play-by-play.
-- Contrôle : pipelines/test_quarts_play_by_play.py recalcule des matchs qui ont AUSSI le vrai period-box et compare chaque chiffre.
-- plus_minus : le vrai period-box recopiait celui du match entier dans chaque quart ; on fait pareil.
-- eval = pts + reb + ast + stl + blk − tirs ratés − lancers ratés − pertes de balle.

create or replace view silver.bv_quarts_pbp with (security_invoker = true) as
with pbp as (
  select distinct on (f.fixture_id) f.fixture_id, f.body
  from silver.bv_fixture_api f
  where f.part = 'play-by-play' and f.captured_at >= '2026-12-16'::timestamptz
  order by f.fixture_id, f.captured_at desc
), apercu as (
  select distinct on (f.fixture_id) f.fixture_id, f.body
  from silver.bv_fixture_api f
  where f.part = 'preview' and f.body->>'kind' = 'finished' and f.captured_at >= '2026-12-16'::timestamptz
  order by f.fixture_id, f.captured_at desc
), e as (
  select s.fixture_id, (x->>'period')::int as period, x->>'event_kind' as kind, x->>'message_key' as detail,
         x->'payload'->'player_ids'->>0 as p1, x->'payload'->'player_ids'->>1 as p2,
         coalesce((x->'payload'->>'is_three')::bool, false) as trois,
         split_part(x->>'clock_display', ':', 1)::numeric + split_part(x->>'clock_display', ':', 2)::numeric / 60 as reste
  from pbp s, jsonb_array_elements(s.body->'play_by_play') x
), credit as (
  -- premier joueur de l'action (« block » et « steal » : le défenseur est en premier, l'attaquant en second)
  select fixture_id, period, p1 as pid,
         case kind when 'fg2' then 2 when 'fg3' then 3 when 'ft' then (detail = 'ft_make')::int else 0 end as pts,
         (kind in ('fg2', 'fg3'))::int as fgm,
         (kind in ('fg2', 'fg3') or detail = 'miss_fg')::int as fga,
         (kind = 'fg3')::int as fg3m, (kind = 'fg3' or (detail = 'miss_fg' and trois))::int as fg3a,
         (detail = 'ft_make')::int as ftm, (kind = 'ft')::int as fta,
         (kind = 'oreb')::int as oreb, (kind = 'dreb')::int as dreb, (kind = 'assist')::int as ast,
         (detail = 'steal')::int as stl, (detail = 'block')::int as blk,
         ((kind = 'turnover' and detail <> 'steal') or detail = 'offensive_foul')::int as tov,
         (kind = 'foul')::int as pf, 0 as fd,
         case when kind = 'substitution' and p2 is not null then reste else 0 end as min
  from e where p1 is not null
  union all
  select fixture_id, period, p2, 0, 0, (detail = 'block')::int, 0, (detail = 'block' and trois)::int, 0, 0, 0, 0, 0, 0, 0,
         (detail = 'steal')::int, 0, (kind = 'foul')::int,
         case when kind = 'substitution' then -reste else 0 end
  from e where p2 is not null
  union all
  select a.fixture_id, q.n::int, j.pid, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, case when q.n <= 4 then 12 else 5 end
  from apercu a
  cross join lateral (values (a.body->'home_lineup_by_quarter'), (a.body->'away_lineup_by_quarter')) c(cinq)
  cross join lateral jsonb_array_elements(c.cinq) with ordinality q(ids, n)
  cross join lateral jsonb_array_elements_text(q.ids) j(pid)
  where q.n <= 4 + coalesce((a.body->>'overtime_periods')::int, 0)
), somme as (
  select fixture_id, period, pid, sum(pts) as pts, sum(fgm) as fgm, sum(fga) as fga, sum(fg3m) as fg3m, sum(fg3a) as fg3a,
         sum(ftm) as ftm, sum(fta) as fta, sum(oreb) as oreb, sum(dreb) as dreb, sum(ast) as ast, sum(stl) as stl,
         sum(blk) as blk, sum(tov) as tov, sum(pf) as pf, sum(fd) as fd, round(sum(min), 1) as min
  from credit group by 1, 2, 3
)
select a.fixture_id, g.period,
       (p || jsonb_build_object(
         'min', coalesce(s.min, 0), 'pts', coalesce(s.pts, 0), 'fgm', coalesce(s.fgm, 0), 'fga', coalesce(s.fga, 0),
         'fg3m', coalesce(s.fg3m, 0), 'fg3a', coalesce(s.fg3a, 0), 'ftm', coalesce(s.ftm, 0), 'fta', coalesce(s.fta, 0),
         'oreb', coalesce(s.oreb, 0), 'dreb', coalesce(s.dreb, 0), 'ast', coalesce(s.ast, 0), 'stl', coalesce(s.stl, 0),
         'blk', coalesce(s.blk, 0), 'tov', coalesce(s.tov, 0), 'pf', coalesce(s.pf, 0), 'fouls_drawn', coalesce(s.fd, 0),
         'eval', case when coalesce(s.min, 0) > 0 then
                   s.pts + s.oreb + s.dreb + s.ast + s.stl + s.blk - (s.fga - s.fgm) - (s.fta - s.ftm) - s.tov end)) as joueur
from apercu a
join pbp on pbp.fixture_id = a.fixture_id
cross join lateral generate_series(1, 4 + coalesce((a.body->>'overtime_periods')::int, 0)) g(period)
cross join lateral jsonb_array_elements(a.body->'players') p
left join somme s on s.fixture_id = a.fixture_id and s.period = g.period and s.pid = p->>'player_id';

grant select on silver.bv_quarts_pbp to assistant_ro;

-- Box score : comme 004, plus les quarts recalculés pour un match terminé sans aucun period-box.
create or replace view silver.bv_match_player_stats with (security_invoker = true) as
with src as (
  select distinct on (f.fixture_id, (case when f.part = 'preview' then 0 else (substring(f.query from 'period=(\d+)'))::int end))
         f.fixture_id, f.body,
         case when f.part = 'preview' then 0 else (substring(f.query from 'period=(\d+)'))::int end as period
  from silver.bv_fixture_api f
  where f.part = 'preview' or (f.part = 'period-box' and f.query ~ 'period=\d+')
  order by f.fixture_id, (case when f.part = 'preview' then 0 else (substring(f.query from 'period=(\d+)'))::int end), f.captured_at desc
), l as (
  select s.fixture_id, s.period, x.value as p from src s cross join lateral jsonb_array_elements(s.body->'players') x(value)
  union all
  select q.fixture_id, q.period, q.joueur from silver.bv_quarts_pbp q
  where not exists (select 1 from silver.bv_fixture_api b where b.fixture_id = q.fixture_id and b.part = 'period-box')
)
select l.fixture_id, l.period,
       (p->>'player_id')::uuid as player_id,
       ((p->>'first_name') || ' ') || (p->>'last_name') as name,
       p->>'team_side' as team_side, p->>'position' as "position", (p->>'min')::numeric as min,
       (p->>'pts')::int as pts, (p->>'fgm')::int as fgm, (p->>'fga')::int as fga,
       (p->>'fg3m')::int as fg3m, (p->>'fg3a')::int as fg3a, (p->>'ftm')::int as ftm, (p->>'fta')::int as fta,
       (p->>'oreb')::int as oreb, (p->>'dreb')::int as dreb, (p->>'oreb')::int + (p->>'dreb')::int as reb,
       (p->>'ast')::int as ast, (p->>'stl')::int as stl, (p->>'blk')::int as blk, (p->>'tov')::int as tov,
       (p->>'pf')::int as pf, (p->>'plus_minus')::int as plus_minus, (p->>'eval')::numeric as eval,
       case p->>'team_side' when 'home' then m.home_team_id when 'away' then m.away_team_id end as team_id,
       case p->>'team_side' when 'home' then m.home_team when 'away' then m.away_team end as team,
       (p->>'team_side') = m.my_side as is_mine
from l left join silver.bv_matches m on m.fixture_id = l.fixture_id;

-- Page de match « en base » = period-box (avant le 16/12) ou play-by-play (servi seulement une fois le match joué). Reste de 085 inchangé.
create or replace view gold.bv_etat_match with (security_invoker = true) as
with f as (
  select f.fixture_id, f.competition_kind, f.day, f.opponent, f.home, f.played, f.my_result,
         f.scheduled_at at time zone 'Europe/Paris' as coup_envoi_paris,
         (f.extras ->> 'verrou_at')::timestamptz at time zone 'Europe/Paris' as verrou_paris
  from core.fixture f
  where f.game = 'basketvibe'
    and f.day between (now() at time zone 'Europe/Paris')::date - 7 and (now() at time zone 'Europe/Paris')::date + 3
),
cap as (
  select substring(a.endpoint from '/([0-9a-f]{8}-[0-9a-f-]{27})/') as fixture_id,
         max(a.captured_at) filter (where a.endpoint ~ '/preview$') as apercu_at,
         max(a.captured_at) filter (where a.endpoint ~ '/(period-box|play-by-play)$') as page_at
  from silver.bv_api a
  where a.endpoint ~ '^/(fixtures|friendlies|cup-fixtures)/[0-9a-f-]{36}/(preview|period-box|play-by-play)$'
  group by 1
),
s as (
  select fixture_id, bool_or(sauvegarde_match) as sauvegarde, max(export_paris) as saisie_export_paris,
         count(*) filter (where nullif(substring(minutes from '^[0-9]+'), '')::int > 0) as joueurs_saisis
  from gold.bv_saisie_joueurs
  group by fixture_id
)
select f.fixture_id, f.competition_kind, f.day, f.opponent, f.home, f.played, f.my_result, f.coup_envoi_paris, f.verrou_paris,
       cap.apercu_at at time zone 'Europe/Paris' as apercu_paris,
       cap.page_at at time zone 'Europe/Paris' as page_paris,
       s.sauvegarde, s.saisie_export_paris, s.joueurs_saisis
from f
left join cap on cap.fixture_id = f.fixture_id
left join s on s.fixture_id = f.fixture_id;

-- « quarts » présents = period-box, ou play-by-play et aperçu « match terminé ». Reste de 077 inchangé.
create or replace view gold.bv_captures_manquantes with (security_invoker = true) as
with api as (
  select fixture_id::text as fid, bool_or(part = 'period-box') or (bool_or(part = 'play-by-play') and bool_or(part = 'preview' and body->>'kind' = 'finished')) as quarts, bool_or(part = 'play-by-play') as pbp
  from silver.bv_fixture_api group by 1
),
box as (
  select distinct right(page_url, 36) as fid
  from bronze.raw_pages
  where game = 'basketvibe' and source = 'dom' and page_url ~ '/(match|friendly|cup)/[0-9a-f-]{36}$'
)
select 'match'::text as kind, f.fixture_id::text as ref, f.opponent as libelle, f.day, f.competition_kind,
       concat_ws(', ', case when box.fid is null then 'box' end,
                       case when not coalesce(api.quarts, false) then 'quarts' end,
                       case when not coalesce(api.pbp, false) then 'play-by-play' end) as manque,
       null::numeric as age_j
from core.fixture f
left join api on api.fid = f.fixture_id::text
left join box on box.fid = f.fixture_id::text
where f.game = 'basketvibe' and f.played
  and f.day >= (now() at time zone 'Europe/Paris')::date - 14
  and (box.fid is null or not coalesce(api.quarts, false) or not coalesce(api.pbp, false))
union all
select 'club', c.club_slug, max(c.team_name), null::date, null::text, 'effectif',
       round(extract(epoch from now() - max(c.captured_at)) / 86400, 1)
from silver.bv_club_roster c
where c.est_derniere
group by c.club_slug
having max(c.captured_at) < now() - interval '7 days';

-- Ligne « Match de ligue : box » de l'état des exports : même page de match, nouvelle adresse.
update core.export_rule set path_re = '^/api/v1/fixtures/[^/]+/(period-box|play-by-play)$'
where game = 'basketvibe' and ordre = 6;
