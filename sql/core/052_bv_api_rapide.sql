-- 29/12/2026 (utilisateur, « Corriger la lenteur ») : le plan du jour tombait sur le délai de 8 s de sql_ro.
-- 1. silver.bv_api filtrait sur payload->>'status' : le JSON entier de chaque page d'API (10 500) était relu à chaque
--    requête. La colonne http_status (sql/core/038) porte la même valeur sans relecture (10 554 = 10 554 le 29/12).
-- 2. silver.bv_club_roster : « body ? 'team_id' » passait avant le filtre sur le chemin (12 s) ; « offset 0 » l'ordonne.
-- Données inchangées. Retour en arrière : rejouer sql/silver/003 (bv_api) et sql/silver/054 (bv_club_roster).

create or replace view silver.bv_api with (security_invoker = true) as
select r.id as capture_id,
       r.captured_at,
       (r.captured_at at time zone 'Europe/Paris')::date as day,
       regexp_replace(split_part(r.source_url, '?', 1), '^https://(www\.)?basketvibe\.com/api/v1', '') as endpoint,
       substring(r.source_url from '/teams/([0-9a-f-]{36})') as team_id,
       r.payload->'body' as body,
       nullif(split_part(r.source_url, '?', 2), '') as query
from bronze.raw_pages r
where r.game = 'basketvibe' and r.source = 'api' and r.http_status = 200;

create or replace view silver.bv_club_roster with (security_invoker = true) as
with roster as (
  select a.capture_id, a.captured_at, a.day,
         substring(a.endpoint from '^/clubs/([^/]+)/season-roster$') as club_slug,
         (a.body->>'season_id')::uuid as season_id,
         (a.body->>'season_index')::int as season_index,
         a.body->'players' as players
  from silver.bv_api a
  where a.endpoint ~ '^/clubs/[^/]+/season-roster$' and jsonb_typeof(a.body->'players') = 'array'
),
ident as (
  select distinct on (substring(a.endpoint from '^/clubs/([^/]+)/season-history$'))
         substring(a.endpoint from '^/clubs/([^/]+)/season-history$') as club_slug,
         (a.body->>'team_id')::uuid as team_id,
         a.body->>'team_name' as team_name
  from (select endpoint, body, captured_at from silver.bv_api
        where endpoint ~ '^/clubs/[^/]+/season-history$' offset 0) a
  where a.body ? 'team_id'
  order by substring(a.endpoint from '^/clubs/([^/]+)/season-history$'), a.captured_at desc
),
cap as (
  select r.*, rank() over (partition by r.club_slug order by r.captured_at desc, r.capture_id desc) = 1 as est_derniere
  from roster r
)
select c.capture_id,
       c.captured_at,
       c.day,
       c.club_slug,
       i.team_id,
       i.team_name,
       c.season_id,
       c.season_index,
       c.est_derniere,
       (x->>'id')::uuid                                    as player_id,
       x->>'first_name' || ' ' || (x->>'last_name')        as name,
       x->>'skills_visibility'                             as skills_visibility,
       coalesce((x->'skill_brackets'->'two_point'->>'min')::int,     (x->'stats'->>'two_point')::int)     as two_point_min,
       coalesce((x->'skill_brackets'->'two_point'->>'max')::int,     (x->'stats'->>'two_point')::int)     as two_point_max,
       coalesce((x->'skill_brackets'->'three_point'->>'min')::int,   (x->'stats'->>'three_point')::int)   as three_point_min,
       coalesce((x->'skill_brackets'->'three_point'->>'max')::int,   (x->'stats'->>'three_point')::int)   as three_point_max,
       coalesce((x->'skill_brackets'->'defense'->>'min')::int,       (x->'stats'->>'defense')::int)       as defense_min,
       coalesce((x->'skill_brackets'->'defense'->>'max')::int,       (x->'stats'->>'defense')::int)       as defense_max,
       coalesce((x->'skill_brackets'->'passing'->>'min')::int,       (x->'stats'->>'passing')::int)       as passing_min,
       coalesce((x->'skill_brackets'->'passing'->>'max')::int,       (x->'stats'->>'passing')::int)       as passing_max,
       coalesce((x->'skill_brackets'->'ball_handling'->>'min')::int, (x->'stats'->>'ball_handling')::int) as ball_handling_min,
       coalesce((x->'skill_brackets'->'ball_handling'->>'max')::int, (x->'stats'->>'ball_handling')::int) as ball_handling_max,
       coalesce((x->'skill_brackets'->'rebounding'->>'min')::int,    (x->'stats'->>'rebounding')::int)    as rebounding_min,
       coalesce((x->'skill_brackets'->'rebounding'->>'max')::int,    (x->'stats'->>'rebounding')::int)    as rebounding_max,
       coalesce((x->'skill_brackets'->'stamina'->>'min')::int,       (x->'stats'->>'stamina')::int)       as stamina_min,
       coalesce((x->'skill_brackets'->'stamina'->>'max')::int,       (x->'stats'->>'stamina')::int)       as stamina_max,
       coalesce((x->'skill_brackets'->'athleticism'->>'min')::int,   (x->'stats'->>'athleticism')::int)   as athleticism_min,
       coalesce((x->'skill_brackets'->'athleticism'->>'max')::int,   (x->'stats'->>'athleticism')::int)   as athleticism_max,
       (x->>'player_strength')::numeric                    as player_strength,
       (x->>'form')::int                                   as form,
       (x->>'fatigue')::numeric                            as fatigue,
       (x->>'age')::int                                    as age,
       (x->>'height_cm')::int                              as height_cm,
       (x->>'weight_kg')::int                              as weight_kg,
       (x->>'experience')::int                             as experience,
       x->>'position'                                      as position,
       (x->>'is_former_roster')::boolean                   as is_former_roster,
       (x->>'is_academy_junior')::boolean                  as is_academy_junior,
       (x->>'injury_return_on')::date                      as injury_return_on,
       (x->'season'->>'games_played')::int                 as games_played,
       (x->'season'->'averages'->>'min')::numeric          as min_avg,
       (x->'season'->'averages'->>'pts')::numeric          as pts_avg,
       (x->'season'->'averages'->>'reb')::numeric          as reb_avg,
       (x->'season'->'averages'->>'ast')::numeric          as ast_avg,
       (x->'season'->'averages'->>'eval')::numeric         as eval_avg,
       (x->'friendly_season'->>'games_played')::int        as friendly_games_played
from cap c
left join ident i on i.club_slug = c.club_slug
cross join lateral jsonb_array_elements(c.players) x;
