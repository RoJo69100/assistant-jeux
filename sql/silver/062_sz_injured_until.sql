-- Date de retour d'un blessé (`injuredUntil`) : un titulaire de retour avant le match compte pour le marché.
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
       p->'careerStats' as career_stats,
       (p->>'injuredUntil')::timestamptz as injured_until
from silver.sz_api a, jsonb_array_elements(a.body) p
where a.endpoint = '/teams/mine/players'
order by (p->>'id'), a.day, a.captured_at desc;

create or replace view silver.sz_players with (security_invoker = true) as
select distinct on (s.player_id)
       s.player_id, s.name, s.role, s.number, s.age, s.height_cm, s.preferred_hand, s.overall, s.wage,
       s.injured, s.suspended, s.retiring, s.for_sale, s.secondary_roles,
       (s.attributes->>'workEthic')::int    as work_ethic,
       (s.attributes->>'agility')::int      as agility,      (s.attributes->>'speed')::int        as speed,
       (s.attributes->>'strength')::int     as strength,     (s.attributes->>'jumping')::int      as jumping,
       (s.attributes->>'stamina')::int      as stamina,
       (s.attributes->>'passing')::int      as passing,      (s.attributes->>'shooting')::int     as shooting,
       (s.attributes->>'ballControl')::int  as ball_control, (s.attributes->>'offTheBall')::int   as off_the_ball,
       (s.attributes->>'technique')::int    as technique,
       (s.attributes->>'marking')::int      as marking,      (s.attributes->>'blocking')::int     as blocking,
       (s.attributes->>'anticipation')::int as anticipation, (s.attributes->>'duels')::int        as duels,
       (s.attributes->>'recovery')::int     as recovery,
       (s.attributes->>'reflexes')::int     as reflexes,     (s.attributes->>'oneOnOne')::int     as one_on_one,
       (s.attributes->>'handling')::int     as handling,     (s.attributes->>'distribution')::int as distribution,
       (s.attributes->>'positioning')::int  as positioning,
       s.role_overalls, s.training_progress, s.career_stats, s.day as as_of,
       s.injured_until
from silver.sz_player_snapshots s
order by s.player_id, s.day desc, s.captured_at desc;
