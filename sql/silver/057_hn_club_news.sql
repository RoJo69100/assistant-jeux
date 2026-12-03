-- 2026-12-03, demande de l'utilisateur (Hockey Nation) : lire l'export News du club (joueurs scoutés, progressions, expérience).
-- Une ligne par news (dédoublonnée par id, capture la plus récente) ; type déduit du gabarit `content` ; liens lus par `name`.
-- Types : xp_joueur, competence_plus, competence_max, coach_plus, coach_xp, scoute, autre (un gabarit nouveau tombe en « autre »).
create or replace view silver.hn_club_news with (security_invoker = true) as
with brut as (
  select distinct on (x->>'id') x, a.captured_at
  from silver.hn_api a
  cross join lateral jsonb_array_elements(case when jsonb_typeof(a.body) = 'array' then a.body
                                                     when jsonb_typeof(a.body->'data') = 'array' then a.body->'data' else '[]'::jsonb end) x
  where a.route = '/club/:id/news' and x->>'id' is not null
  order by x->>'id', a.captured_at desc
), lien as (
  select b.x, b.captured_at,
    (select l->>'text' from jsonb_array_elements(b.x->'links') l where l->>'name' in ('player', 'player1') limit 1) as joueur,
    (select nullif(l->>'resourceId', '') from jsonb_array_elements(b.x->'links') l where l->>'name' in ('player', 'player1') limit 1) as joueur_id,
    (select l->>'text' from jsonb_array_elements(b.x->'links') l where l->>'name' = 'skill' limit 1) as competence,
    (select l->>'text' from jsonb_array_elements(b.x->'links') l where l->>'name' = 'level' limit 1) as niveau,
    (select l->>'text' from jsonb_array_elements(b.x->'links') l where l->>'name' = 'scout' limit 1) as scout,
    (select l->>'text' from jsonb_array_elements(b.x->'links') l where l->>'name' in ('coach', 'coach1') limit 1) as coach,
    (select l->>'text' from jsonb_array_elements(b.x->'links') l where l->>'name' = 'league' limit 1) as ligue
  from brut b
)
select l.x->>'id' as news_id,
       (l.x->>'date')::timestamptz as quand,
       l.x->>'category' as categorie,
       case when l.x->>'content' = '{player} gained an experience level' then 'xp_joueur'
            when l.x->>'content' like '{skill} of {player} increased%' then 'competence_plus'
            when l.x->>'content' like '{skill} of {player} maxed%' then 'competence_max'
            when l.x->>'content' like '{skill} of coach {coach}%' then 'coach_plus'
            when l.x->>'content' = 'Coach {coach} gained an experience level' then 'coach_xp'
            when l.x->>'content' like '%scouted {league} draftee {player}%' then 'scoute'
            else 'autre' end as type,
       l.joueur,
       case when l.joueur_id ~ '^[0-9a-f-]{36}$' then l.joueur_id::uuid end as joueur_id,
       l.competence,
       case when l.niveau ~ '^[0-9]+$' then l.niveau::int end as niveau,
       l.scout, l.coach, l.ligue,
       l.x->>'content' as contenu,
       l.captured_at
from lien l;

grant select on silver.hn_club_news to assistant_ro;
