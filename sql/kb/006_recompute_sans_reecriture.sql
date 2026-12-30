-- 30/12 : recompute_confidence réécrivait toutes les lignes du jeu à chaque lot importé
-- (64 000 mises à jour, kb.claim à 16 Mo pour 1,7 Mo de contenu). Même calcul, mais seules
-- les lignes dont la confiance ou le statut change sont mises à jour. Retour = lignes modifiées.
create or replace function kb.recompute_confidence(p_game text default null)
returns int
language plpgsql
security definer
set search_path = kb, public
as $$
declare n int;
begin
  with patch as (
    select game, domain, max(said_at) as p from kb.claim
    where source_kind = 'patchnote' and said_at is not null group by 1, 2),
  sup as (select claim_id, count(distinct author) as n from kb.support group by 1),
  calc as (
    select c.id,
      least(1, greatest(0,
          (case c.source_kind when 'manuel' then 0.90 when 'devlog' then 0.90 when 'patchnote' then 0.90
                              when 'observation' then 0.80 when 'discord' then 0.40 when 'forum' then 0.35
                              else 0.30 end
           + least(0.30, 0.10 * coalesce(s.n, 0)))
          * case when p.p is not null and c.source_kind <> 'patchnote' and c.said_at < p.p then 0.5 else 1 end
          + case when c.data_verdict = 'confirmé' then 0.20 else 0 end))::numeric(3,2) as confidence,
      case when c.data_verdict = 'infirmé' then 'contredit' else c.status end as status
    from kb.claim c
    left join sup s on s.claim_id = c.id
    left join patch p on p.game = c.game and p.domain = c.domain
    where p_game is null or c.game = p_game)
  update kb.claim c set confidence = k.confidence, status = k.status
  from calc k
  where c.id = k.id and (c.confidence, c.status) is distinct from (k.confidence, k.status);
  get diagnostics n = row_count;

  update kb.claim c set status = 'contredit'
  where (p_game is null or c.game = p_game) and c.status not in ('obsolete', 'contredit')
    and exists (select 1 from kb.claim x
                where (x.id = any(c.contradicts) or c.id = any(x.contradicts))
                  and x.status <> 'obsolete' and x.confidence > c.confidence);
  return n;
end $$;
revoke all on function kb.recompute_confidence(text) from public, anon, authenticated;
grant execute on function kb.recompute_confidence(text) to service_role;
