-- 28/12 : blessés et surmenés de NOTRE équipe dans silver.hw_games.
-- 1. Le texte de 040 coupait les noms à un caractère (quantificateur non gourmand en tête de motif) ; la base avait déjà
--    reçu un motif gourmand (migration 040b_hw_games_nbsp), jamais recopié dans le dépôt.
-- 2. Ce motif gourmand ne lisait que la première ligne du bloc. Le site écrit le visiteur puis l'équipe à domicile
--    (match 1319737) : à domicile notre ligne est la seconde et la vue rendait null.
create or replace view silver.hw_games with (security_invoker = true) as
with g as (
  select p.captured_at, p.url_id as game_id,
         replace(split_part(split_part(p.text, 'HomeNewsTeamMailForumHelpSearch', 2), 'Colorful Dialog', 1), chr(160), ' ') as t,
         (select substring(r.text from '\n([^\n]+) Roster\n') from silver.hw_pages r cross join silver.hw_own o
           where r.page_type = 'roster_id' and r.url_id = o.team_id limit 1) as own_short
  from silver.hw_pages p
  where p.page_type = 'game_id'
), h as (
  select g.*, regexp_match(substring(t from '^\s*([^\n]+)'), '^(.*) (\d+) - (.*) (\d+)\s*$') as sc,
         regexp_match(t, '1st Half:\s+Offense\s+Pace ([-+]?\d+), Emphasis (\S+) - Defense\s+Man-to-Man (\d+)%, Zone (\d+)%, Pressure (\d+)%, Extend ([-+]?\d+) - Sub-Mode ([^\n]+)') as tac
  from g
)
select captured_at, game_id,
       substring(t from 'Date: ([A-Za-z]+ \d+[a-z]{2}, \d{4})') as game_date,
       substring(t from 'Game: College \[([^\]]+)\]') as game_type,
       sc[1] as visitor, sc[2]::int as visitor_pts, sc[3] as home, sc[4]::int as home_pts,
       sc[3] = own_short as is_home,
       case when own_short not in (sc[1], sc[3]) then null
            when (sc[1] = own_short) = (sc[2]::int > sc[4]::int) then 'W' else 'L' end as my_result,
       case when sc[1] = own_short then sc[2]::int - sc[4]::int else sc[4]::int - sc[2]::int end as my_margin,
       case when sc[1] = own_short then sc[3] else sc[1] end as opponent,
       substring(t from 'Player Of The Game: ([^(\n]+) \(') as player_of_game,
       tac[1]::int as my_pace, tac[2] as my_emphasis, tac[3]::int as my_man_pct, tac[4]::int as my_zone_pct,
       tac[5]::int as my_pressure_pct, tac[6]::int as my_extend, trim(tac[7]) as my_sub_mode,
       trim(substring(t from '2nd Half:\s+([^\n]+)')) as my_second_half,
       trim(substring(t from 'Injuries\s*\n(?:[^\n]*\n)?[ \t]*' || own_short || ':[ \t]*([^\n]*)')) as my_injuries,
       trim(substring(t from 'Overworked\s*\n(?:[^\n]*\n)?[ \t]*' || own_short || ':[ \t]*([^\n]*)')) as my_overworked,
       substring(t from 'Simulated:\s+([^\n]+)') as simulated_at
from h;
