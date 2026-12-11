-- Rafraîchissement automatique par jeu et au plus une fois par heure (11/12/2026, accord écrit de l'utilisateur, point A).
-- Constat (docs/etudes/2026-12-11-lenteur-base.md) : la garde « page nouvelle » comparait max(id) de TOUTE la table raw_pages ;
-- 52 lancements de plus de 60 s en 72 h (486 à 904 s chacun), 271 min de calcul le 09/12, 25 lancés après une à douze pages de
-- Hockey Nation seules ; 10/12 10:40:23 « server restarted » à la fin d'un rafraîchissement de 623 s (coïncidence, cause non prouvée).
-- Job rafraichir-vues désactivé le 11/12 à 14:53 (Paris) ; cette migration le réactive.
--
-- 1. core.rafraichir_jeux() : jeux dont une page peut changer une des 8 vues rafraîchies. Déduits des définitions (dépendances
--    récursives des vues matérialisées jusqu'à bronze.raw_pages, 11/12) :
--      core.standing, core.player_daily, gold.match_objective, gold.daily_alerts, gold.bv_matchs_autres : silver.bv_api, hn_api,
--        sz_api, ts_api, dm_pages / dm_team_src / dm_matches, hw_pages (6 jeux) ;
--      gold.bv_sell_candidates, gold.bv_sell_replacement, gold.bv_match_report_m : basketvibe seul ;
--      lecteurs sans filtre de jeu : silver.calendrier (jeux de core.calendrier_page : basketvibe), gold.exports_state (jeux de
--        core.export_rule : les 6). Les 16 jeux lite n'alimentent aucune vue. Hockey Nation en alimente 5 (captures api).
--    Le bloc « contrôle » ci-dessous refait cette déduction sur la base et annule la migration si elle diffère.
-- 2. core.rafraichir_vues : sans demande explicite (p_force = false),
--    - une page d'un jeu hors de core.rafraichir_jeux() ne déclenche rien (last_page_id avance jusqu'à elle, pour que
--      public.rafraichir_avant_aujourdhui et passage_quotidien.vues_perimees ne voient pas de page nouvelle) ;
--    - au plus un lancement par 60 minutes, mesuré sur core.rafraichi_etat.debut_a.
--    Inchangés : la demande explicite (core.rafraichir_si_demande → rafraichir_vues(true), avant les passages de 08:40 et 18:30),
--    les créneaux 08:25-09:15 et 18:15-19:05 et l'attente de 60 min après un échec (core.rafraichir_bloque, 034), le verrou
--    7140001, la coupure à 15 min (commandes des jobs), les réglages mémoire (036), les 8 vues.
--    Chaque refus rend une ligne qui dit pourquoi.
-- 3. Commandes des deux jobs réécrites à l'identique (coupure 15 min) ; rafraichir-vues réactivé.
-- Copies contrôlées par pipelines/test_sql_rafraichir.py (cas_coherence) : intervalle 60 min, créneaux, coupure, seuils d'alerte.
--
-- RETOUR EN ARRIÈRE (à coller dans l'éditeur SQL de Supabase) :
--   select cron.alter_job(jobid, active := false) from cron.job where jobname = 'rafraichir-vues';  -- si la base rame encore
--   puis recréer core.rafraichir_vues avec le corps de sql/core/036_rafraichir_memoire.sql, en ajoutant après gold.bv_matchs_autres :
--     t0 := clock_timestamp();
--     refresh materialized view concurrently gold.bv_match_report_m;
--     vue := 'gold.bv_match_report_m'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;
--   (corps relu sur la base le 11/12 avant cette migration) ; puis
--   drop function core.rafraichir_jeux();
--   select cron.alter_job(jobid, active := true) from cron.job where jobname = 'rafraichir-vues';

create or replace function core.rafraichir_jeux() returns text[]
language sql immutable set search_path = '' as $$
  select array['basketvibe', 'derbymanager', 'hardwood', 'hockeynation', 'sixzeroleague', 'teamsoccer']::text[]
$$;
revoke all on function core.rafraichir_jeux() from public;

-- Contrôle : refait la déduction des jeux sur la base ; toute différence annule la migration.
do $$
declare
  deduits text[]; sans_jeu text[]; cal text[]; regles text[];
begin
  with recursive dep(top, obj, lvl) as (
    select c.oid, c.oid, 0 from pg_class c
     where c.relkind = 'm' and c.relnamespace in ('core'::regnamespace, 'gold'::regnamespace)
    union
    select dep.top, d.refobjid, dep.lvl + 1
      from dep join pg_rewrite r on r.ev_class = dep.obj
      join pg_depend d on d.objid = r.oid and d.classid = 'pg_rewrite'::regclass and d.refclassid = 'pg_class'::regclass
     where d.refobjid <> dep.obj and dep.lvl < 15
  ), lecteurs as (
    select distinct obj from dep
     where exists (select 1 from pg_rewrite r join pg_depend d on d.objid = r.oid
                    where r.ev_class = dep.obj and d.refobjid = 'bronze.raw_pages'::regclass)
  ), lit as (
    select l.obj, (select array_agg(distinct m[1]) from regexp_matches(pg_get_viewdef(l.obj), 'game\)?\s*=\s*''([a-z]+)''', 'g') m) as jeux
      from lecteurs l
  )
  select array(select distinct j from lit, unnest(lit.jeux) j order by 1),
         array(select obj::regclass::text from lit where jeux is null order by 1)
    into deduits, sans_jeu;
  select array_agg(distinct lower(game)) into cal from core.calendrier_page;
  select array_agg(distinct lower(game)) into regles from core.export_rule;
  if not (sans_jeu <@ array['gold.exports_state', 'silver.calendrier']) then
    raise exception 'lecteur de raw_pages sans filtre de jeu non prévu : % — refaire la déduction', sans_jeu;
  end if;
  if not (deduits || cal || regles) <@ core.rafraichir_jeux() or not core.rafraichir_jeux() <@ (deduits || cal || regles) then
    raise exception 'jeux déduits % (calendrier %, règles %) ≠ core.rafraichir_jeux() %', deduits, cal, regles, core.rafraichir_jeux();
  end if;
end $$;

create or replace function core.rafraichir_vues(p_force boolean default false)
 returns table(vue text, ms numeric)
 language plpgsql security definer set search_path to ''
as $function$
declare
  cur bigint; e core.rafraichi_etat%rowtype; t0 timestamptz; debut timestamptz := clock_timestamp(); bloque text;
begin
  if not pg_try_advisory_xact_lock(7140001) then
    vue := '(déjà en cours)'; ms := 0; return next; return;
  end if;
  bloque := core.rafraichir_bloque(now());
  if bloque is not null then
    vue := '(bloqué : ' || bloque || ')'; ms := 0; return next; return;
  end if;
  select max(id) into cur from bronze.raw_pages;
  select * into e from core.rafraichi_etat where id = 1;
  if not p_force then
    if not exists (select 1 from bronze.raw_pages p
                    where p.id > coalesce(e.last_page_id, 0) and lower(p.game) = any (core.rafraichir_jeux())) then
      if e.last_page_id is distinct from cur then
        update core.rafraichi_etat set last_page_id = cur where id = 1;
        vue := '(aucune page nouvelle des jeux des vues : pages d''autres jeux seulement, jusqu''à l''id ' || cur || ')';
      else
        vue := '(aucune page nouvelle)';
      end if;
      ms := 0; return next; return;
    end if;
    if e.debut_a > now() - interval '60 minutes' then
      vue := '(bloqué : dernier rafraîchissement lancé à ' || to_char(e.debut_a at time zone 'Europe/Paris', 'HH24:MI')
             || ', automatique au plus une fois par heure : pas avant '
             || to_char((e.debut_a + interval '60 minutes') at time zone 'Europe/Paris', 'HH24:MI') || ')';
      ms := 0; return next; return;
    end if;
  end if;
  set local max_parallel_workers_per_gather = 0;
  set local hash_mem_multiplier = 1;
  t0 := clock_timestamp();
  perform core.page_meta_rattraper(5000);
  vue := 'core.page_meta'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;

  t0 := clock_timestamp();
  refresh materialized view concurrently core.standing;
  vue := 'core.standing'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;
  t0 := clock_timestamp();
  refresh materialized view concurrently core.player_daily;
  vue := 'core.player_daily'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;
  t0 := clock_timestamp();
  refresh materialized view concurrently gold.match_objective;
  vue := 'gold.match_objective'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;
  t0 := clock_timestamp();
  refresh materialized view concurrently gold.daily_alerts;
  vue := 'gold.daily_alerts'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;
  t0 := clock_timestamp();
  refresh materialized view concurrently gold.bv_sell_candidates;
  vue := 'gold.bv_sell_candidates'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;
  t0 := clock_timestamp();
  refresh materialized view concurrently gold.bv_sell_replacement;
  vue := 'gold.bv_sell_replacement'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;
  t0 := clock_timestamp();
  refresh materialized view concurrently gold.bv_matchs_autres;
  vue := 'gold.bv_matchs_autres'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;
  t0 := clock_timestamp();
  refresh materialized view concurrently gold.bv_match_report_m;
  vue := 'gold.bv_match_report_m'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;

  update core.rafraichi_etat
     set last_page_id = cur, debut_a = debut, rafraichi_a = clock_timestamp(),
         duree_ms = round(extract(epoch from clock_timestamp() - debut) * 1000)
   where id = 1;
end $function$;
revoke all on function core.rafraichir_vues(boolean) from public;

-- Commandes des jobs (coupure 15 min, inchangée) ; rafraichir-vues réactivé.
select cron.alter_job(jobid, command := $$set statement_timeout = '15min'; select * from core.rafraichir_vues(false)$$, active := true)
  from cron.job where jobname = 'rafraichir-vues';
select cron.alter_job(jobid, command := $$set statement_timeout = '15min'; select core.rafraichir_si_demande()$$)
  from cron.job where jobname = 'rafraichir-demande';
