-- 23/12/2026, lot 1 (accord de l'utilisateur) : extractions des ventes matérialisées. Conception :
-- docs/etudes/2026-12-23-rafraichissement-30s.md. Mesure avant : bv_sell_candidates ~125 s ; essai sur tables : 1,2 s, 0 écart.
-- Chaque extraction : silver.<nom>_src (définition d'origine), silver.<nom>_m (matérialisée), silver.<nom> lit _m : colonnes et
-- lecteurs inchangés ; les lectures voient l'état du dernier rafraîchissement. Modifier une extraction = modifier _src.
-- RETOUR EN ARRIÈRE (éditeur SQL), dans cet ordre : 1. rejouer la fonction de rafraîchissement des vues de sql/core/043 ;
--   2. do $$ declare n text; begin set local search_path = ''; for n in select left(matviewname, -2) from pg_catalog.pg_matviews
--      where schemaname = 'silver' loop execute format('create or replace view silver.%I with (security_invoker = true) as %s',
--      n, pg_get_viewdef(format('silver.%I', n || '_src')::regclass, true)); end loop; end $$;
--   3. drop function core.rafraichir_extractions(timestamptz, text); puis drop materialized view silver.*_m, drop view silver.*_src.

set local search_path = '';
set local lock_timeout = '5s';
select pg_advisory_xact_lock(7140001);  -- pas de rafraîchissement pendant la bascule

do $$
declare n text; cols text; def text;
begin
  foreach n in array array['bv_my_team', 'bv_fixtures', 'bv_matches', 'bv_match_player_stats', 'bv_match_tactics', 'bv_player_overview',
    'bv_player_training', 'bv_training_changes', 'bv_player_salary_weekly'] loop
    def := rtrim(pg_get_viewdef(format('silver.%I', n)::regclass, true), ';');
    select string_agg(quote_ident(attname), ', ' order by attnum) into cols from pg_catalog.pg_attribute
     where attrelid = format('silver.%I', n)::regclass and attnum > 0 and not attisdropped;
    execute format('create view silver.%I with (security_invoker = true) as %s', n || '_src', def);
    execute format('create materialized view silver.%I as select md5(s::text) as empreinte, '
                   'row_number() over (partition by md5(s::text)) as rang, s.* from silver.%I s', n || '_m', n || '_src');
    execute format('create unique index %I on silver.%I (empreinte, rang)', n || '_m_cle', n || '_m');
    execute format('create or replace view silver.%I with (security_invoker = true) as select %s from silver.%I',
                   n, cols, n || '_m');
    execute format('analyze silver.%I', n || '_m');
    execute format('revoke all on silver.%I from public, anon, authenticated', n || '_src');
    execute format('revoke all on silver.%I from public, anon, authenticated', n || '_m');
    execute format('grant select on silver.%I to assistant_ro', n || '_src');
    execute format('grant select on silver.%I to assistant_ro', n || '_m');
  end loop;
end $$;

-- Recalcul des extractions, dans l'ordre (chacune après celles qu'elle lit), avant les 8 vues.
create or replace function core.rafraichir_extractions(p_debut timestamptz, p_decl text)
 returns table(vue text, ms numeric)
 language plpgsql security definer set search_path to ''
as $function$
declare n text; t0 timestamptz;
begin
  foreach n in array array['bv_my_team', 'bv_fixtures', 'bv_matches', 'bv_match_player_stats', 'bv_match_tactics', 'bv_player_overview',
    'bv_player_training', 'bv_training_changes', 'bv_player_salary_weekly'] loop
    t0 := clock_timestamp();
    execute format('refresh materialized view concurrently silver.%I', n || '_m');
    execute format('analyze silver.%I', n || '_m');
    vue := 'silver.' || n || '_m'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;
    insert into core.rafraichi_journal (debut_a, vue, ms, declencheur) values (p_debut, vue, ms, p_decl);
  end loop;
end $function$;
revoke all on function core.rafraichir_extractions(timestamptz, text) from public;

create or replace function core.rafraichir_vues(p_force boolean default false)
 returns table(vue text, ms numeric)
 language plpgsql security definer set search_path to ''
as $function$
declare
  cur bigint; e core.rafraichi_etat%rowtype; t0 timestamptz; debut timestamptz := clock_timestamp(); bloque text;
  derniere timestamptz; plus_ancienne timestamptz; decl text := case when p_force then 'demande' else 'auto' end;
begin
  if not pg_try_advisory_xact_lock(7140001) then
    vue := '(déjà en cours)'; ms := 0; return next; return;
  end if;
  select * into e from core.rafraichi_etat where id = 1;
  bloque := coalesce(core.rafraichir_creneau(now(), p_force, e.debut_a, e.demande_passage_a), core.rafraichir_echec(now()));
  if bloque is not null then
    vue := '(bloqué : ' || bloque || ')'; ms := 0; return next; return;
  end if;
  select max(id) into cur from bronze.raw_pages;
  if not p_force then
    select max(p.inserted_at), min(p.inserted_at) into derniere, plus_ancienne
      from bronze.raw_pages p
     where p.id > coalesce(e.last_page_id, 0) and lower(p.game) = any (core.rafraichir_jeux());
    if derniere is null then
      if e.last_page_id is distinct from cur then
        update core.rafraichi_etat set last_page_id = cur where id = 1;
        vue := '(aucune page nouvelle des jeux des vues : pages d''autres jeux seulement, jusqu''à l''id ' || cur || ')';
      else
        vue := '(aucune page nouvelle)';
      end if;
      ms := 0; return next; return;
    end if;
    bloque := core.rafraichir_bloque(now(), false, e.debut_a, derniere, plus_ancienne);
    if bloque is not null then
      vue := '(bloqué : ' || bloque || ')'; ms := 0; return next; return;
    end if;
  end if;
  set local max_parallel_workers_per_gather = 0;
  set local hash_mem_multiplier = 1;
  delete from core.rafraichi_journal where debut_a < now() - interval '30 days';
  t0 := clock_timestamp();
  perform core.page_meta_rattraper(5000);
  vue := 'core.page_meta'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;
  insert into core.rafraichi_journal (debut_a, vue, ms, declencheur) values (debut, vue, ms, decl);

  return query select x.vue, x.ms from core.rafraichir_extractions(debut, decl) x;

  t0 := clock_timestamp();
  refresh materialized view concurrently core.standing;
  vue := 'core.standing'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;
  insert into core.rafraichi_journal (debut_a, vue, ms, declencheur) values (debut, vue, ms, decl);
  t0 := clock_timestamp();
  refresh materialized view concurrently core.player_daily;
  vue := 'core.player_daily'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;
  insert into core.rafraichi_journal (debut_a, vue, ms, declencheur) values (debut, vue, ms, decl);
  t0 := clock_timestamp();
  refresh materialized view concurrently gold.match_objective;
  vue := 'gold.match_objective'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;
  insert into core.rafraichi_journal (debut_a, vue, ms, declencheur) values (debut, vue, ms, decl);
  t0 := clock_timestamp();
  refresh materialized view concurrently gold.daily_alerts;
  vue := 'gold.daily_alerts'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;
  insert into core.rafraichi_journal (debut_a, vue, ms, declencheur) values (debut, vue, ms, decl);
  t0 := clock_timestamp();
  refresh materialized view concurrently gold.bv_sell_candidates;
  vue := 'gold.bv_sell_candidates'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;
  insert into core.rafraichi_journal (debut_a, vue, ms, declencheur) values (debut, vue, ms, decl);
  t0 := clock_timestamp();
  refresh materialized view concurrently gold.bv_sell_replacement;
  vue := 'gold.bv_sell_replacement'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;
  insert into core.rafraichi_journal (debut_a, vue, ms, declencheur) values (debut, vue, ms, decl);
  t0 := clock_timestamp();
  refresh materialized view concurrently gold.bv_matchs_autres;
  vue := 'gold.bv_matchs_autres'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;
  insert into core.rafraichi_journal (debut_a, vue, ms, declencheur) values (debut, vue, ms, decl);
  t0 := clock_timestamp();
  refresh materialized view concurrently gold.bv_match_report_m;
  vue := 'gold.bv_match_report_m'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;
  insert into core.rafraichi_journal (debut_a, vue, ms, declencheur) values (debut, vue, ms, decl);

  update core.rafraichi_etat
     set last_page_id = cur, debut_a = debut, rafraichi_a = clock_timestamp(),
         duree_ms = round(extract(epoch from clock_timestamp() - debut) * 1000)
   where id = 1;
end $function$;
revoke all on function core.rafraichir_vues(boolean) from public;
