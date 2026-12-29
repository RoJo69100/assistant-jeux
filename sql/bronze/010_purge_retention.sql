-- Purge du 29/12/2026, accord de l'utilisateur dans le fil du projet : règle de rétention à plus de 30 jours, testée en local
-- (vues SQL et scripts Python). 2 424 lignes de bronze.raw_pages (basketvibe 1 534, hockeynation 890), toutes dans la
-- sauvegarde du 29/12 (run 52523925206, jusqu'à l'id 117429). Déjà appliqué : ne pas rejouer.
-- Gardé : 30 derniers jours ; transferts, marché, joueurs, effectif, entraînement, overview, finances, classements, coachs,
-- staff, scouting, lineups ; pages d'un match : première et dernière capture ; le reste : la première puis une par semaine
-- (mardi à lundi). Retirés sans condition d'âge : le fond de carte countries-50m et les copies au texte identique du guide HN.
-- L'immuabilité est levée pour cette seule transaction ; un ensemble de lignes différent annule tout.
set local lock_timeout = '10s';
alter table bronze.raw_pages disable trigger raw_pages_immutable;

do $$
declare ids bigint[]; h text; n bigint;
begin
  with b as (select id, lower(game) g, captured_at t, coalesce(source,'') src, coalesce(source_url,'') su, coalesce(source_url,page_url,'') k,
    case when page_type='guide' and source='dom' then md5(payload->>'text') end gt from bronze.raw_pages),
  r as (select *, su ~ '/(fixtures|friendlies|cup-fixtures)/[0-9a-f-]{36}/' or su ~ '/api/game/' m,
    row_number() over (partition by g,src,k order by t,id) f, row_number() over (partition by g,src,k order by t desc,id desc) l,
    row_number() over (partition by g,src,k,date_trunc('week',(t at time zone 'Europe/Paris') - interval '1 day') order by t desc,id desc) w,
    row_number() over (partition by g,gt order by t desc,id desc) gl from b)
  select array_agg(id order by id), md5(string_agg(id::text, ',' order by id)) into ids, h from r
  where case when su like '%countries-50m%' then true when gt is not null then gl>1
    when k ~* '(transfer|market|free-agent|trade)' then false
    when k ~* '/(training|overview|finances?|finance-transactions|season-profile|roster|players?|standings|coach[a-z-]*|coaching-staff|scouting|lineups)([/?]|$)' then false
    when t >= timestamptz '2026-12-29 10:00+00' - interval '30 days' then false
    when m then f>1 and l>1 else f>1 and w>1 end;
  if h is distinct from 'beb8fafcbe530034c5706bd9ec58efc1' then
    raise exception 'purge annulée : ensemble différent (% lignes)', coalesce(array_length(ids,1),0);
  end if;
  delete from bronze.raw_pages where id = any(ids);
  get diagnostics n = row_count;
  if n <> 2424 then raise exception 'purge annulée : % lignes au lieu de 2424', n; end if;
end $$;

alter table bronze.raw_pages enable trigger raw_pages_immutable;
