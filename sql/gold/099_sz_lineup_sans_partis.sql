-- 28/12 : gold.sz_lineup_natural gardait les joueurs partis, car silver.sz_players conserve le dernier relevé de chacun.
-- Seuls comptent les joueurs du dernier relevé d'effectif (même filtre que gold.sz_effectif_bilan et que la commande).
-- gold.sz_role_report et gold.sz_saisie_tactique lisent cette vue : corrigées du même coup.
create or replace view gold.sz_lineup_natural with (security_invoker = true) as
with slots(slot, ord) as (values ('GK',1), ('CB',2), ('LB',3), ('RB',4), ('LW',5), ('RW',6), ('P',7)),
cand as (
  select s.slot, s.ord, p.player_id, p.name, p.age, p.role, (p.role_overalls->>s.slot)::int as rating,
         p.injured or p.suspended as unavailable,
         p.role = s.slot as primary_role
  from slots s
  join silver.sz_players p on p.role = s.slot or p.secondary_roles ? s.slot
  where p.as_of = (select max(as_of) from silver.sz_players)
)
select c.*, rank() over (partition by c.slot order by c.unavailable, c.rating desc, c.age) as rank_in_slot
from cand c
order by c.ord, rank_in_slot;
