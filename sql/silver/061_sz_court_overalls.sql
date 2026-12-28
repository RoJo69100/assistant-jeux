-- La page Players ne donne pas `roleOveralls` (absent des relevés du 19, 24 et 28/12) : la note au rôle est
-- `courtOveralls.attack` (au rôle naturel, proche de `overall` ; la défense n'est pas comptée).
create or replace view silver.sz_player_snapshots with (security_invoker = true) as
select distinct on ((p->>'id'), a.day)
       a.day, a.captured_at,
       (p->>'id')::uuid as player_id, p->>'name' as name, p->>'role' as role, (p->>'number')::int as number,
       (p->>'age')::int as age, (p->>'height')::int as height_cm, p->>'preferredHand' as preferred_hand, p->>'country' as country,
       (p->>'overall')::int as overall, (p->>'wage')::int as wage,
       (p->>'injured')::bool as injured, (p->>'suspended')::bool as suspended, (p->>'retiring')::bool as retiring, (p->>'forSale')::bool as for_sale,
       p->'secondaryRoles' as secondary_roles,
       p->'attributes' as attributes, p->'trainingProgress' as training_progress,
       coalesce(p->'roleOveralls', p->'courtOveralls'->'attack') as role_overalls,
       p->'careerStats' as career_stats
from silver.sz_api a, jsonb_array_elements(a.body) p
where a.endpoint = '/teams/mine/players'
order by (p->>'id'), a.day, a.captured_at desc;
