-- Team Soccer : mêmes colonnes et mêmes lignes, chaque vue silver (JSON brut) lue une seule fois (CTE « materialized »).
-- 29/12 : après les exports du matin, gold.ts_upcoming, ts_academie_verdict et ts_stade_choix dépassaient les 20 s du
-- lecteur (le plan sortait « lecture incomplète ») ; les vues étaient recalculées à chaque ligne des jointures.

-- silver.ts_matches (définition de 051) : mes clubs et les noms calculés une fois, plus à chaque match.
create or replace view silver.ts_matches as
with rows as (
  select a.captured_at,
         x.value || jsonb_strip_nulls(jsonb_build_object(
           'series_id', case when not x.value ? 'series_id' then a.q_series_id else null::integer end,
           'cup_id',    case when not x.value ? 'cup_id'    then a.q_cup_id    else null::integer end)) as x
  from silver.ts_api a, lateral jsonb_array_elements(a.body) x(value)
  where a.endpoint = 'matches' and x.value ? 'match_id_int'
), kv as (
  select distinct on (((rows.x ->> 'match_id_int')::bigint), e.key)
         (rows.x ->> 'match_id_int')::bigint as match_id, e.key, e.value, rows.captured_at
  from rows, lateral jsonb_each(rows.x) e(key, value)
  where e.value <> 'null'::jsonb
  order by ((rows.x ->> 'match_id_int')::bigint), e.key, rows.captured_at desc
), m as (
  -- last_seen pris dans kv : un 2e passage sur rows le matérialisait et faisait expirer gold.ts_daily_alerts.
  select kv.match_id, jsonb_object_agg(kv.key, kv.value) as j, max(kv.captured_at) as last_seen
  from kv group by kv.match_id
), tn as materialized (select team_id, name from silver.ts_teams),
mt as materialized (select team_id from silver.ts_my_teams)
select m.match_id,
       (m.j ->> 'match_date')::timestamptz as match_date,
       ((m.j ->> 'match_date')::timestamptz at time zone 'Europe/Paris') as match_date_paris,
       m.j ->> 'status' as status,
       (m.j ->> 'home_team_id')::integer as home_team_id,
       (m.j ->> 'away_team_id')::integer as away_team_id,
       ht.name as home_team,
       at.name as away_team,
       (m.j ->> 'home_score')::integer as home_score,
       (m.j ->> 'away_score')::integer as away_score,
       (m.j ->> 'home_penalties')::integer as home_penalties,
       (m.j ->> 'away_penalties')::integer as away_penalties,
       (m.j ->> 'series_id')::integer as series_id,
       (m.j ->> 'cup_id')::integer as cup_id,
       (m.j ->> 'cup_round')::integer as cup_round,
       case when (m.j ->> 'is_friendly')::boolean then 'amical'
            when (m.j ->> 'is_promotion')::boolean then 'barrage'
            when m.j ? 'cup_id' then 'coupe'
            when m.j ? 'series_id' then 'ligue'
            when m.j ? 'custom_tournament_id' or m.j ? 'room_challenge_id' then 'autre'
            else 'inconnu' end as competition,
       mine.team_id as my_team_id,
       case when mine.team_id = (m.j ->> 'home_team_id')::integer then 'domicile'
            when mine.team_id is not null then 'extérieur' end as venue,
       coalesce((m.j ->> 'is_admin_match')::boolean, false) as is_admin,
       m.last_seen
from m
left join tn ht on ht.team_id = (m.j ->> 'home_team_id')::integer
left join tn at on at.team_id = (m.j ->> 'away_team_id')::integer
left join mt mine on mine.team_id = (m.j ->> 'home_team_id')::integer
                                  or mine.team_id = (m.j ->> 'away_team_id')::integer
where not (coalesce((m.j ->> 'is_admin_match')::boolean, false)
           and m.j ->> 'status' = 'scheduled'
           and m.last_seen < now() - interval '48 hours');

create or replace view silver.ts_standings with (security_invoker = true) as
with mine as materialized (select team_id, series_id from silver.ts_my_teams),
mm as materialized (select series_id, competition, status, home_team_id, away_team_id, home_score, away_score from silver.ts_matches),
tmn as materialized (select team_id, name from silver.ts_teams),
g as (
  select mt.team_id as my_team_id, m.series_id, m.home_team_id as team_id, m.home_score as gf, m.away_score as ga
  from mm m join mine mt on mt.series_id = m.series_id
  where m.competition = 'ligue' and m.status in ('finished', 'played') and m.home_score is not null
  union all
  select mt.team_id, m.series_id, m.away_team_id, m.away_score, m.home_score
  from mm m join mine mt on mt.series_id = m.series_id
  where m.competition = 'ligue' and m.status in ('finished', 'played') and m.away_score is not null
), t as (
  select my_team_id, series_id, team_id, count(*) as played,
         count(*) filter (where gf > ga) as wins, count(*) filter (where gf = ga) as draws, count(*) filter (where gf < ga) as losses,
         sum(gf) as goals_for, sum(ga) as goals_against, sum(gf - ga) as goal_difference,
         sum(case when gf > ga then 3 when gf = ga then 1 else 0 end) as points
  from g group by my_team_id, series_id, team_id
)
select t.*, tm.name as team, rank() over (partition by t.my_team_id order by t.points desc, t.goal_difference desc, t.goals_for desc) as position,
       t.team_id = t.my_team_id as is_mine
from t left join tmn tm on tm.team_id = t.team_id;

create or replace view gold.ts_upcoming with (security_invoker = true) as
with mt as materialized (select team_id, name, team_rating from silver.ts_my_teams),
m as materialized (select * from silver.ts_matches where status = 'scheduled' and match_date > now() and my_team_id is not null),
tm as materialized (select team_id, team_rating, is_bot from silver.ts_teams),
sd as materialized (select my_team_id, team_id, position, points from silver.ts_standings),
ml as materialized (select team_id, match_id, formation from silver.ts_match_lineups)
select m.my_team_id as team_id, mt.name as team, m.match_id, m.match_date_paris, m.competition, m.venue,
       case when m.venue = 'domicile' then m.away_team_id else m.home_team_id end as opponent_id,
       case when m.venue = 'domicile' then m.away_team else m.home_team end as opponent,
       o.team_rating as opponent_rating, mt.team_rating as my_rating, o.is_bot as opponent_is_bot,
       sd.position as opponent_position, sd.points as opponent_points,
       ml.match_id is not null as lineup_saved, ml.formation as saved_formation,
       m.match_date_paris - interval '2 hours' as lineup_deadline_paris
from m
join mt on mt.team_id = m.my_team_id
left join tm o on o.team_id = case when m.venue = 'domicile' then m.away_team_id else m.home_team_id end
left join sd on sd.my_team_id = m.my_team_id and sd.team_id = o.team_id
left join ml on ml.team_id = m.my_team_id and ml.match_id = m.match_id;

create or replace view gold.ts_finance_status with (security_invoker = true) as
with f as materialized (select distinct on (team_id) * from silver.ts_finances order by team_id, day desc, captured_at desc),
mt as materialized (select team_id, name, division from silver.ts_my_teams),
st as materialized (
  select s.team_id, s.capacity,
         s.seats_standing * 7.5 + s.seats_basic * 15 + s.seats_covered * 27.5 + s.seats_vip * 75 as full_gate
  from silver.ts_stadiums s
),
rk as materialized (select my_team_id as team_id, position from silver.ts_standings where is_mine),
w as materialized (select team_id, sum(wage) as wage_bill from silver.ts_players group by team_id),
c as materialized (select team_id, mondays_left, home_league_left from gold.ts_season_calendar)
select f.team_id, mt.name as team, f.day as as_of, f.balance, f.last_weekly_process,
       f.weekly_income, f.weekly_expenses, f.weekly_income - f.weekly_expenses as week_net,
       w.wage_bill, f.wages_expenses, f.stadium_maintenance,
       round(st.full_gate * 0.06) as maintenance_expected,
       f.stadium_maintenance - round(st.full_gate * 0.06) as maintenance_gap,
       st.full_gate, coalesce(rk.position, 4) as rank_used, mt.division,
       greatest(0, (array[100, 90, 85, 80, 75, 70, 65, 60])[coalesce(rk.position, 4)] - 10 * (mt.division - 1)) / 100.0 as attendance_rate,
       c.mondays_left, c.home_league_left,
       round(st.full_gate * greatest(0, (array[100, 90, 85, 80, 75, 70, 65, 60])[coalesce(rk.position, 4)] - 10 * (mt.division - 1)) / 100.0) as gate_per_home_match,
       f.balance
         - c.mondays_left * (w.wage_bill + round(st.full_gate * 0.06))
         + c.home_league_left * round(st.full_gate * greatest(0, (array[100, 90, 85, 80, 75, 70, 65, 60])[coalesce(rk.position, 4)] - 10 * (mt.division - 1)) / 100.0)
         as projected_season_end,
       f.balance < 0 as alert_negative
from f
join mt on mt.team_id = f.team_id
left join st on st.team_id = f.team_id
left join rk on rk.team_id = f.team_id
left join w on w.team_id = f.team_id
left join c on c.team_id = f.team_id;

create or replace view gold.ts_stadium_payback with (security_invoker = true) as
with s as materialized (select * from silver.ts_stadiums),
mt as materialized (select team_id, name from silver.ts_my_teams),
fs as materialized (select team_id, attendance_rate, home_league_left from gold.ts_finance_status)
select s.team_id, mt.name as team, x.seat_type, x.seats, x.max_seats, x.max_seats - x.seats as room_left,
       x.price, x.revenue, fs.attendance_rate,
       round(x.price / nullif(x.revenue * fs.attendance_rate * 0.94, 0), 1) as home_matches_to_repay,
       fs.home_league_left,
       round(x.price / nullif(x.revenue * fs.attendance_rate * 0.94, 0), 1) <= fs.home_league_left as repaid_this_season
from s
join mt on mt.team_id = s.team_id
left join fs on fs.team_id = s.team_id
cross join lateral (values
  ('debout', s.seats_standing, 50000, 80, 7.5),
  ('basique', s.seats_basic, 20000, 150, 15),
  ('couverte', s.seats_covered, 9500, 300, 27.5),
  ('VIP', s.seats_vip, 500, 1500, 75)
) x(seat_type, seats, max_seats, price, revenue);

create or replace view gold.ts_stade_choix with (security_invoker = true) as
with p as materialized (select * from gold.ts_stadium_payback),
c as materialized (select team_id, capacite_invest from gold.ts_capacite_invest),
jour as materialized (select team_id, max(day) as day from silver.ts_stadiums group by team_id)
select p.team_id, p.team, p.seat_type, p.seats, p.room_left, p.price,
       round(p.revenue * p.attendance_rate * 0.94, 2) as net_per_seat_per_home_match,
       p.home_matches_to_repay,
       greatest(0, least(p.room_left, floor(greatest(c.capacite_invest, 0) / p.price)))::int as seats_affordable,
       greatest(0, least(p.room_left, floor(greatest(c.capacite_invest, 0) / p.price))) * p.price as cost_affordable,
       rank() over (partition by p.team_id order by p.home_matches_to_repay nulls last) as rank_payback,
       p.home_league_left, c.capacite_invest,
       j.day as stadium_as_of
from p
left join c on c.team_id = p.team_id
left join jour j on j.team_id = p.team_id
where p.room_left > 0;

create or replace view gold.ts_academie_verdict with (security_invoker = true) as
with mt as materialized (select team_id, name from silver.ts_my_teams),
yp as materialized (select * from silver.ts_youth_players),
ya as materialized (select team_id, daily_reveal_date, daily_reveal_count from silver.ts_youth_academies),
last as (select team_id, max(day) as day from yp group by team_id),
eb as materialized (select * from gold.ts_effectif_bilan),
sold as materialized (select tl.name, t.team_id from silver.ts_transfer_listings tl join mt t on t.name = tl.seller),
y as (
  select y.*, case y.position when 'GK' then 'GB' when 'DEF' then 'DEF' when 'MID' then 'MIL' else 'ATT' end as zone,
         case y.position when 'GK' then 'goalkeeper' when 'DEF' then 'defense' when 'MID' then 'dribbling' else 'finishing' end as key_col,
         case y.position
           when 'GK' then array['goalkeeper', 'ball_control', 'passing', 'stamina', 'pace']
           when 'DEF' then array['defense', 'ball_control', 'heading', 'passing', 'pace', 'dribbling']
           when 'MID' then array['dribbling', 'ball_control', 'passing', 'defense', 'stamina', 'crosses']
           else array['finishing', 'ball_control', 'heading', 'dribbling', 'pace'] end as order_cols
  from yp y join last l on l.team_id = y.team_id and l.day = y.day
  where not coalesce(y.is_high_performance, false)
    -- déjà monté en équipe première ou vendu : la page académie le garde parfois (Min-ji Mori le 2026-10-27)
    and not exists (select 1 from eb where eb.team_id = y.team_id and eb.name = y.name)
    and not exists (select 1 from sold s where s.team_id = y.team_id and s.name = y.name)
),
v as (
  select y.*, case when y.revealed_skills ? y.key_col then (to_jsonb(y) ->> y.key_col)::numeric end as key_skill,
         (select k from unnest(y.order_cols || array['goalkeeper', 'defense', 'ball_control', 'passing', 'crosses', 'dribbling',
                                                      'heading', 'finishing', 'stamina', 'pace']) with ordinality u(k, i)
          where not y.revealed_skills ? k order by i limit 1) as next_reveal
  from y
),
weak as (select team_id, zone, min(key_skill) as weakest_starter_key, (array_agg(name order by key_skill))[1] as weakest_starter
         from eb where statut = 'titulaire' group by team_id, zone),
sq as (select team_id, max(squad_size) as squad_size from eb group by team_id)
select v.team_id, mt.name as team, v.youth_id, v.name, v.age, v.position, v.talent, v.revealed_count, v.key_col, v.key_skill,
       w.weakest_starter, w.weakest_starter_key, sq.squad_size,
       case when v.revealed_count >= 10 and v.key_skill >= w.weakest_starter_key then 'MONTER'
            when v.revealed_count >= 10 then 'VENDRE'
            when v.key_skill is null then 'RÉVÉLER ' || v.key_col
            when v.key_skill < w.weakest_starter_key then 'VENDRE'
            else 'RÉVÉLER ' || v.next_reveal end as verdict,
       case when v.revealed_count >= 10 and v.key_skill >= w.weakest_starter_key and sq.squad_size >= 24 then 'effectif plein (24) : vendre d''abord un surplus'
            end as blocage,
       case when a.daily_reveal_date = (now() at time zone 'Atlantic/Canary')::date then greatest(0, 1 - a.daily_reveal_count) else 1 end
         as team_reveals_left_today,
       v.day as as_of
from v join mt on mt.team_id = v.team_id
left join weak w on w.team_id = v.team_id and w.zone = v.zone
left join sq on sq.team_id = v.team_id
left join ya a on a.team_id = v.team_id;
