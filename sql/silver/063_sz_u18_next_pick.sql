-- V-20261229-11 : l'API U18 donne la date du prochain choix (nextPickAt), plus un nombre de journées.
create or replace view silver.sz_u18 with (security_invoker = true) as
select a.day, (a.body->>'available')::bool as available, (a.body->>'squadFull')::bool as squad_full,
       (a.body->>'roundsUntilNextPick')::int as rounds_until_next_pick, a.body->'prospects' as prospects,
       (a.body->>'nextPickAt')::timestamptz as next_pick_at
from silver.sz_api a where a.endpoint = '/teams/mine/u18'
order by a.captured_at desc limit 1;
