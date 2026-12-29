-- Gold BasketVibe, 29/12 : le solde projeté divisait les billets du dernier export Finances (27/12, saison 3 : 0) par les matchs à
-- domicile finis depuis (28/12 : 1). Billet à 0 pour toute la saison : +2 603 361 le 28/12 au matin, -216 643 le soir, avec le même
-- export, et « solde négatif = aucune enchère » bloquait tous les achats. Maintenant : seuls les matchs finis AVANT l'export comptent ;
-- aucun, la moyenne mesurée ; les matchs finis après l'export restent à encaisser. Mêmes colonnes que 067.
-- Le plan n'attend pas cette migration : aujourdhui.SOLDE_PROJETE fait le même calcul. Test : pipelines/test_solde_projete_sql.py.

create or replace view gold.bv_finance_projection with (security_invoker = true) as
with me as (select team_id from silver.bv_my_team),
cur as (
  select f.season_id from silver.bv_fixtures f where f.is_mine order by f.match_day desc limit 1
),
fx as (
  select count(*) filter (where f.status = 'finished' and f.home_team_id = me.team_id) as home_played,
         count(*) filter (where f.status <> 'finished' and f.home_team_id = me.team_id) as home_left,
         max(f.match_day)                                                             as season_end
  from silver.bv_fixtures f, me, cur
  where f.is_mine and f.season_id = cur.season_id
),
vu as (  -- page Finances la plus récente : un match à domicile fini après elle n'est ni dans ses billets ni dans son solde
  select max(r.captured_at) as quand from bronze.raw_pages r, me
  where r.game = 'basketvibe' and r.source = 'api' and r.path = '/api/v1/teams/' || me.team_id || '/finance'
),
compte as (
  select count(*) as n from silver.bv_fixtures f, me, cur, vu
  where f.is_mine and f.season_id = cur.season_id and f.home_team_id = me.team_id and f.status = 'finished'
    and (f.match_day + time '22:00') at time zone 'Europe/Paris' <= vu.quand
),
fin as (
  select w.* from silver.bv_finance_weekly w, me
  where w.team_id = me.team_id::text
  order by w.day desc limit 1
),
season as (
  select s.* from silver.bv_finance_seasons s, me
  where s.team_id = me.team_id::text and s.is_current
),
tk as (
  select case when compte.n > 0 and season.league_tickets > 0 then round(season.league_tickets / compte.n) else h.ticket_home end as ticket,
         fx.home_left + fx.home_played - case when compte.n > 0 and season.league_tickets > 0 then compte.n else 0 end as a_venir,
         case when compte.n > 0 and season.league_tickets > 0 then 'saison en cours'
              else 'moyenne mesurée (aucun match à domicile dans le dernier export Finances)' end as source
  from season, fx, compte, gold.bv_finance_health h
),
sponsor as (
  select s.weekly_base, s.remaining_guaranteed from silver.bv_sponsor_weekly s, me
  where s.team_id = me.team_id::text
  order by s.week desc limit 1
),
last_paid as (
  select max(game_day) filter (where kind = 'salary_weekly')             as salary_day,
         max(game_day) filter (where kind = 'academy_weekly_investment') as academy_day
  from silver.bv_finance_transactions
),
paydays as (  -- dimanches de paie restants (salaires, personnel, sponsor)
  select count(*) as n
  from fx, last_paid, generate_series(greatest(current_date, coalesce(last_paid.salary_day, current_date - 1) + 1), fx.season_end, interval '1 day') d
  where extract(isodow from d) = 7
),
academy_days as (  -- prélèvements d'académie restants (même jour de semaine que le dernier)
  select count(*) as n
  from fx, last_paid, generate_series(greatest(current_date, coalesce(last_paid.academy_day, current_date - 1) + 1), fx.season_end, interval '1 day') d
  where extract(isodow from d) = coalesce(extract(isodow from last_paid.academy_day), 4)
)
select fin.day                                                     as as_of,
       fin.balance                                                 as balance_now,
       season.season_balance                                       as season_result_so_far,
       fx.home_played, fx.home_left, fx.season_end,
       paydays.n                                                   as paydays_left,
       tk.ticket                                                   as ticket_per_home_game,
       tk.ticket * tk.a_venir                                      as tickets_left,
       least(coalesce(sponsor.weekly_base, 0) * paydays.n, coalesce(sponsor.remaining_guaranteed, 0)) as sponsor_left,
       (fin.weekly_salaries + fin.weekly_personnel + fin.weekly_academy) as weekly_costs,
       (fin.weekly_salaries + fin.weekly_personnel) * paydays.n + fin.weekly_academy * academy_days.n as costs_left,
       round(fin.balance
             + tk.ticket * tk.a_venir
             + least(coalesce(sponsor.weekly_base, 0) * paydays.n, coalesce(sponsor.remaining_guaranteed, 0))
             - (fin.weekly_salaries + fin.weekly_personnel) * paydays.n
             - fin.weekly_academy * academy_days.n) as balance_end_projected,
       academy_days.n                                              as academy_days_left,
       tk.source                                                   as ticket_source
from fin, season, fx, tk, paydays, academy_days
left join sponsor on true;
