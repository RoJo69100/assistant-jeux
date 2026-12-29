-- 29/12/2026 (accord de l'utilisateur, « Préparer l'étape 1 ») : silver.bv_fixture_api_t est permanente. Le rafraîchissement
-- n'efface plus les captures absentes du bronze, pour que les pages de match anciennes puissent en être purgées (la
-- sauvegarde les garde). Étude : /mnt/project-files/etudes/2026-12-29-tables-permanentes.md.
-- Conséquence : ne plus jamais vider la table (ce que faisaient 051 et le retour arrière de 049) : le bronze purgé ne la
-- reconstitue plus. Changer le format = update sur place. Un déclencheur refuse delete et truncate.
-- core.rafraichir_extractions = celle de 049 moins la seule instruction delete.
-- RETOUR EN ARRIÈRE (éditeur SQL) : drop trigger bv_fixture_api_t_permanente on silver.bv_fixture_api_t ; rejouer la fonction
-- de 049. Après une purge du bronze, ce retour efface les matchs purgés : restaurer d'abord les pages depuis la sauvegarde.
-- ÉTAT au 29/12 : NON APPLIQUÉE en base (attend l'accord de l'utilisateur).

set local search_path = '';
set local lock_timeout = '5s';
select pg_advisory_xact_lock(7140001);  -- pas de rafraîchissement pendant la bascule

create or replace function core.rafraichir_extractions(p_debut timestamptz, p_decl text)
 returns table(vue text, ms numeric)
 language plpgsql security definer set search_path to ''
as $function$
declare
  x record; e core.rafraichi_etat%rowtype; t0 timestamptz; tout boolean; nouvelles text[]; base bigint;
  avant text; apres text; club_change boolean := false;
begin
  select * into e from core.rafraichi_etat where id = 1;  -- état du rafraîchissement précédent, mis à jour en fin seulement
  tout := p_decl = 'auto' or e.debut_a is null
          or (e.debut_a at time zone 'Europe/Paris')::date < (p_debut at time zone 'Europe/Paris')::date;
  -- pages arrivées depuis (marge : une page peut être validée après une autre d'id supérieur)
  select coalesce(array_agg(coalesce(r.source_url, '') || ' type=' || coalesce(r.page_type, '')), '{}') into nouvelles
    from bronze.raw_pages r
   where r.game = 'basketvibe' and r.id > coalesce(e.last_page_id, 0) - 2000
     and (r.id > coalesce(e.last_page_id, 0) or r.inserted_at > e.debut_a - interval '1 minute');

  t0 := clock_timestamp();
  select coalesce(max(t.capture_id), 0) - 2000 into base from silver.bv_fixture_api_t t;
  if tout then
    base := 0;
  end if;
  insert into silver.bv_fixture_api_t
    select s.* from silver.bv_fixture_api_src s
     where s.capture_id > base and not exists (select 1 from silver.bv_fixture_api_t t where t.capture_id = s.capture_id);
  if found then analyze silver.bv_fixture_api_t; end if;
  vue := 'silver.bv_fixture_api_t'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;
  insert into core.rafraichi_journal (debut_a, vue, ms, declencheur) values (p_debut, vue, ms, p_decl);

  for x in select c.nom, c.motif, c.lit_mon_club from core.extraction c order by c.ordre loop
    continue when not tout and not (x.lit_mon_club and club_change)
              and not exists (select 1 from unnest(nouvelles) as u(page) where u.page ~ x.motif);
    t0 := clock_timestamp();
    if x.nom = 'bv_my_team' then
      select string_agg(m.team_id::text, ',' order by m.team_id::text) into avant from silver.bv_my_team m;
    end if;
    execute format('refresh materialized view concurrently silver.%I', x.nom || '_m');
    execute format('analyze silver.%I', x.nom || '_m');
    if x.nom = 'bv_my_team' then
      select string_agg(m.team_id::text, ',' order by m.team_id::text) into apres from silver.bv_my_team m;
      club_change := avant is distinct from apres;
    end if;
    vue := 'silver.' || x.nom || '_m'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;
    insert into core.rafraichi_journal (debut_a, vue, ms, declencheur) values (p_debut, vue, ms, p_decl);
  end loop;
end $function$;
revoke all on function core.rafraichir_extractions(timestamptz, text) from public;

create or replace function core.table_permanente() returns trigger
 language plpgsql set search_path to '' as $$
begin
  raise exception '%.% est permanente : delete et truncate refusés (bronze purgeable, voir sql/core/053)', tg_table_schema, tg_table_name;
end $$;
revoke all on function core.table_permanente() from public;

drop trigger if exists bv_fixture_api_t_permanente on silver.bv_fixture_api_t;
create trigger bv_fixture_api_t_permanente before delete or truncate on silver.bv_fixture_api_t
  for each statement execute function core.table_permanente();
