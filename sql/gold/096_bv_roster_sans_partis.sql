-- 22/12 (utilisateur : « ces joueurs n'existent pas, ils ont été vendus ») : le jeu renvoie encore des joueurs vendus dans
-- /teams/<mon club>/overview, avec des compétences partielles (skills_visibility = 'bracket'). Un joueur à moi est toujours 'full' ;
-- null = jour lu sur la seule page Entraînement, gardé.
create or replace view gold.bv_roster_now with (security_invoker = true) as
select distinct on (w.player_id)
       w.player_id, w.name, w.position, w.age, w.form, w.fatigue, w.experience, w.ps,
       p.height_cm, p.weight_kg, p.on_transfer_list, w.injury_return_on,
       coalesce(w.two_point_exact,     w.two_point)     as two_point,
       coalesce(w.three_point_exact,   w.three_point)   as three_point,
       coalesce(w.defense_exact,       w.defense)       as defense,
       coalesce(w.passing_exact,       w.passing)       as passing,
       coalesce(w.ball_handling_exact, w.ball_handling) as ball_handling,
       coalesce(w.rebounding_exact,    w.rebounding)    as rebounding,
       coalesce(w.stamina_exact,       w.stamina)       as stamina,
       coalesce(w.athleticism_exact,   w.athleticism)   as athleticism,
       w.week, w.day
from silver.bv_player_weekly w
join silver.bv_my_team me on me.team_id::text = w.team_id
join silver.bv_players p on p.player_id = w.player_id and p.team_id = me.team_id::text
-- Joueurs du dernier relevé d'effectif seulement : un joueur vendu n'est plus relevé (2026-11-03 : Klein, Fontaine restaient).
where w.player_id in (select d.player_id from silver.bv_player_daily d
                      where d.day = (select max(day) from silver.bv_player_daily)
                        and coalesce(d.skills_visibility, 'full') = 'full')
order by w.player_id, w.week desc, w.day desc;

-- Même filtre à la source, pour tout ce qui lit silver.bv_player_daily (fiches, ventes).
create or replace view silver.bv_player_overview with (security_invoker = true) as
select distinct on (p->>'id', a.day)
       a.day, a.captured_at, a.capture_id, a.team_id,
       (p->>'id')::uuid as player_id, p
from silver.bv_api a, jsonb_array_elements(a.body->'players') p
where a.endpoint ~ '^/teams/[0-9a-f-]{36}/overview$'
  and not (coalesce(p->>'skills_visibility', '') = 'bracket'
           and a.endpoint = '/teams/' || (select m.team_id::text from silver.bv_my_team m) || '/overview')
order by p->>'id', a.day, a.captured_at desc;
