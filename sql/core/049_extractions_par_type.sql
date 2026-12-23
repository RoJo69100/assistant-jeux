-- 23/12/2026, lot 4 (accord de l'utilisateur) : une extraction n'est refaite que si une page d'un type qu'elle lit est
-- arrivée ; job de demande à 10 s. Conception : docs/etudes/2026-12-23-rafraichissement-30s.md.
-- silver.bv_fixture_api (pages de match, lue 4 fois par le calcul : 8,8 s à chaque fois qu'on la relit) devient une table
-- qui copie silver.bv_fixture_api_src au fil des arrivées (bronze est immuable) : les règles restent écrites une seule fois,
-- dans _src. Copie entière reconstituée en automatique et au premier rafraîchissement du jour. Modifier la vue = modifier
-- _src puis vider la table.
-- RETOUR EN ARRIÈRE (éditeur SQL), dans cet ordre : 1. rejouer la fonction des extractions de sql/core/047 ;
--   2. select cron.schedule('rafraichir-demande', '* * * * *', $$set statement_timeout = '15min'; select core.rafraichir_si_demande()$$);
--   3. create or replace view silver.bv_fixture_api with (security_invoker = true) as <pg_get_viewdef de silver.bv_fixture_api_src> ;
--   4. drop table silver.bv_fixture_api_t ; drop view silver.bv_fixture_api_src ; drop table core.extraction.

set local search_path = '';
set local lock_timeout = '5s';
select pg_advisory_xact_lock(7140001);  -- pas de rafraîchissement pendant la bascule

do $$
declare cols text; def text;
begin
  def := rtrim(pg_get_viewdef('silver.bv_fixture_api'::regclass, true), ';');
  select string_agg(quote_ident(attname), ', ' order by attnum) into cols from pg_catalog.pg_attribute
   where attrelid = 'silver.bv_fixture_api'::regclass and attnum > 0 and not attisdropped;
  execute 'create view silver.bv_fixture_api_src with (security_invoker = true) as ' || def;
  execute 'create table silver.bv_fixture_api_t as select * from silver.bv_fixture_api_src';
  execute 'alter table silver.bv_fixture_api_t add primary key (capture_id)';
  execute 'create or replace view silver.bv_fixture_api with (security_invoker = true) as select ' || cols
          || ' from silver.bv_fixture_api_t';
end $$;
analyze silver.bv_fixture_api_t;
revoke all on silver.bv_fixture_api_src, silver.bv_fixture_api_t from public, anon, authenticated;
grant select on silver.bv_fixture_api_src, silver.bv_fixture_api_t to assistant_ro;

-- Ce que lit chaque extraction : motif appliqué à « adresse type=type de page » ; une extraction qui lit mon club est aussi
-- refaite quand celui-ci change.
create table if not exists core.extraction (
  nom text primary key, ordre int not null, motif text not null, lit_mon_club boolean not null
);
revoke all on core.extraction from public, anon, authenticated;
grant select on core.extraction to assistant_ro;
insert into core.extraction (nom, ordre, motif, lit_mon_club) values
  ('bv_my_team', 1, '/auth/me(\?| )', false),
  ('bv_fixtures', 2, '/leagues/[0-9a-f-]{36}/seasons/[0-9a-f-]{36}/fixtures(\?| )', true),
  ('bv_matches', 3, '/(fixtures|friendlies|cup-fixtures)/[0-9a-f-]{36}/preview(\?| )', true),
  ('bv_match_player_stats', 4, '/(fixtures|friendlies|cup-fixtures)/[0-9a-f-]{36}/(preview|period-box|play-by-play)(\?| )', true),
  ('bv_match_tactics', 5, '/(fixtures|friendlies|cup-fixtures)/[0-9a-f-]{36}/match-tactics-used(\?| )', false),
  ('bv_player_overview', 6, '/teams/[0-9a-f-]{36}/overview(\?| )', true),
  ('bv_player_training', 7, '/teams/[0-9a-f-]{36}/training(\?| )', false),
  ('bv_training_changes', 8, '/teams/[0-9a-f-]{36}/training/recent-runs(\?| )', false),
  ('bv_player_salary_weekly', 9, '(/season-profile|/teams/[0-9a-f-]{36}/overview(\?| )| type=roster_tiles$)', true)
on conflict (nom) do update set ordre = excluded.ordre, motif = excluded.motif, lit_mon_club = excluded.lit_mon_club;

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
    delete from silver.bv_fixture_api_t t where not exists (select 1 from bronze.raw_pages r where r.id = t.capture_id);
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

select cron.schedule('rafraichir-demande', '10 seconds', $$set statement_timeout = '15min'; select core.rafraichir_si_demande()$$);
