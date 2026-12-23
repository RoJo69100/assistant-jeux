-- 23/12/2026, lot 3 (accord de l'utilisateur) : pièces par jeu matérialisées. Conception :
-- docs/etudes/2026-12-23-rafraichissement-30s.md. Mesure avant : alertes 72 s (ts 26 s, hw 14 s), classement 20 s,
-- joueurs par jour 22 s, objectif 15 s ; un export BasketVibe recalculait les six jeux.
-- adapt.<nom> lit _m (définition d'origine dans _src). Les alertes gold.<j>_daily_alerts restent directes pour les scripts ;
-- seule gold.daily_alerts_src lit les copies _m. Recalcul : jeux qui ont une page en attente ; tout en automatique et au
-- premier rafraîchissement du jour (les alertes dépendent de la date).
-- RETOUR EN ARRIÈRE (éditeur SQL) : 1. rejouer la fonction de rafraîchissement des vues de sql/core/047 ; 2. recréer
--   gold.daily_alerts_src sans le suffixe _m ; 3. pour chaque adapt de core.piece : create or replace view adapt.<nom> avec la
--   définition de _src ; 4. drop function core.rafraichir_pieces(timestamptz, text, boolean, bigint), les _m, _src, core.piece.

set local search_path = '';
set local lock_timeout = '5s';
select pg_advisory_xact_lock(7140001);  -- pas de rafraîchissement pendant la bascule

create table if not exists core.piece (
  schema_nom text not null, nom text not null, jeu text not null, ordre int not null, primary key (schema_nom, nom)
);
revoke all on core.piece from public, anon, authenticated;
grant select on core.piece to assistant_ro;
insert into core.piece (schema_nom, nom, jeu, ordre) values
  ('adapt', 'basketvibe_fixture', 'basketvibe', 1),
  ('adapt', 'basketvibe_market_listing', 'basketvibe', 1),
  ('adapt', 'basketvibe_player_daily', 'basketvibe', 1),
  ('adapt', 'basketvibe_standing', 'basketvibe', 1),
  ('adapt', 'derbymanager_fixture', 'derbymanager', 1),
  ('adapt', 'derbymanager_player_daily', 'derbymanager', 1),
  ('adapt', 'derbymanager_standing', 'derbymanager', 1),
  ('adapt', 'hardwood_player_daily', 'hardwood', 1),
  ('adapt', 'hardwood_standing', 'hardwood', 1),
  ('adapt', 'hockeynation_fixture', 'hockeynation', 1),
  ('adapt', 'hockeynation_market_listing', 'hockeynation', 1),
  ('adapt', 'hockeynation_player_daily', 'hockeynation', 1),
  ('adapt', 'hockeynation_standing', 'hockeynation', 1),
  ('adapt', 'sixzeroleague_fixture', 'sixzeroleague', 1),
  ('adapt', 'sixzeroleague_market_listing', 'sixzeroleague', 1),
  ('adapt', 'sixzeroleague_player_daily', 'sixzeroleague', 1),
  ('adapt', 'sixzeroleague_standing', 'sixzeroleague', 1),
  ('adapt', 'teamsoccer_fixture', 'teamsoccer', 1),
  ('adapt', 'teamsoccer_market_listing', 'teamsoccer', 1),
  ('adapt', 'teamsoccer_player_daily', 'teamsoccer', 1),
  ('adapt', 'teamsoccer_standing', 'teamsoccer', 1),
  ('gold', 'bv_daily_alerts', 'basketvibe', 2),
  ('gold', 'hn_daily_alerts', 'hockeynation', 2),
  ('gold', 'hw_daily_alerts', 'hardwood', 2),
  ('gold', 'sz_daily_alerts', 'sixzeroleague', 2),
  ('gold', 'ts_daily_alerts', 'teamsoccer', 2)
on conflict do nothing;

do $$
declare p record; cols text; def text; source text;
begin
  for p in select * from core.piece c where c.schema_nom = 'adapt' and c.nom ~ '(fixture|market_listing)$' order by c.ordre, c.nom loop
    source := format('%I.%I', p.schema_nom, p.nom);
    if p.schema_nom = 'adapt' then
      def := rtrim(pg_get_viewdef(source::regclass, true), ';');
      select string_agg(quote_ident(attname), ', ' order by attnum) into cols from pg_catalog.pg_attribute
       where attrelid = source::regclass and attnum > 0 and not attisdropped;
      execute format('create view %I.%I with (security_invoker = true) as %s', p.schema_nom, p.nom || '_src', def);
      execute format('revoke all on %I.%I from public, anon, authenticated', p.schema_nom, p.nom || '_src');
      execute format('grant select on %I.%I to assistant_ro', p.schema_nom, p.nom || '_src');
      source := format('%I.%I', p.schema_nom, p.nom || '_src');
    end if;
    execute format('create materialized view %I.%I as select md5(s::text) as empreinte, '
                   'row_number() over (partition by md5(s::text)) as rang, s.* from %s s', p.schema_nom, p.nom || '_m', source);
    execute format('create unique index %I on %I.%I (empreinte, rang)', p.nom || '_m_cle', p.schema_nom, p.nom || '_m');
    execute format('analyze %I.%I', p.schema_nom, p.nom || '_m');
    execute format('revoke all on %I.%I from public, anon, authenticated', p.schema_nom, p.nom || '_m');
    execute format('grant select on %I.%I to assistant_ro', p.schema_nom, p.nom || '_m');
    if p.schema_nom = 'adapt' then
      execute format('create or replace view %I.%I with (security_invoker = true) as select %s from %I.%I',
                     p.schema_nom, p.nom, cols, p.schema_nom, p.nom || '_m');
    end if;
  end loop;
end $$;

do $$
declare p record; cols text; def text; source text;
begin
  for p in select * from core.piece c where c.schema_nom = 'adapt' and c.nom ~ '(player_daily|standing)$' order by c.ordre, c.nom loop
    source := format('%I.%I', p.schema_nom, p.nom);
    if p.schema_nom = 'adapt' then
      def := rtrim(pg_get_viewdef(source::regclass, true), ';');
      select string_agg(quote_ident(attname), ', ' order by attnum) into cols from pg_catalog.pg_attribute
       where attrelid = source::regclass and attnum > 0 and not attisdropped;
      execute format('create view %I.%I with (security_invoker = true) as %s', p.schema_nom, p.nom || '_src', def);
      execute format('revoke all on %I.%I from public, anon, authenticated', p.schema_nom, p.nom || '_src');
      execute format('grant select on %I.%I to assistant_ro', p.schema_nom, p.nom || '_src');
      source := format('%I.%I', p.schema_nom, p.nom || '_src');
    end if;
    execute format('create materialized view %I.%I as select md5(s::text) as empreinte, '
                   'row_number() over (partition by md5(s::text)) as rang, s.* from %s s', p.schema_nom, p.nom || '_m', source);
    execute format('create unique index %I on %I.%I (empreinte, rang)', p.nom || '_m_cle', p.schema_nom, p.nom || '_m');
    execute format('analyze %I.%I', p.schema_nom, p.nom || '_m');
    execute format('revoke all on %I.%I from public, anon, authenticated', p.schema_nom, p.nom || '_m');
    execute format('grant select on %I.%I to assistant_ro', p.schema_nom, p.nom || '_m');
    if p.schema_nom = 'adapt' then
      execute format('create or replace view %I.%I with (security_invoker = true) as select %s from %I.%I',
                     p.schema_nom, p.nom, cols, p.schema_nom, p.nom || '_m');
    end if;
  end loop;
end $$;

do $$
declare p record; cols text; def text; source text;
begin
  for p in select * from core.piece c where c.schema_nom = 'gold' and c.jeu = 'teamsoccer' order by c.ordre, c.nom loop
    source := format('%I.%I', p.schema_nom, p.nom);
    if p.schema_nom = 'adapt' then
      def := rtrim(pg_get_viewdef(source::regclass, true), ';');
      select string_agg(quote_ident(attname), ', ' order by attnum) into cols from pg_catalog.pg_attribute
       where attrelid = source::regclass and attnum > 0 and not attisdropped;
      execute format('create view %I.%I with (security_invoker = true) as %s', p.schema_nom, p.nom || '_src', def);
      execute format('revoke all on %I.%I from public, anon, authenticated', p.schema_nom, p.nom || '_src');
      execute format('grant select on %I.%I to assistant_ro', p.schema_nom, p.nom || '_src');
      source := format('%I.%I', p.schema_nom, p.nom || '_src');
    end if;
    execute format('create materialized view %I.%I as select md5(s::text) as empreinte, '
                   'row_number() over (partition by md5(s::text)) as rang, s.* from %s s', p.schema_nom, p.nom || '_m', source);
    execute format('create unique index %I on %I.%I (empreinte, rang)', p.nom || '_m_cle', p.schema_nom, p.nom || '_m');
    execute format('analyze %I.%I', p.schema_nom, p.nom || '_m');
    execute format('revoke all on %I.%I from public, anon, authenticated', p.schema_nom, p.nom || '_m');
    execute format('grant select on %I.%I to assistant_ro', p.schema_nom, p.nom || '_m');
    if p.schema_nom = 'adapt' then
      execute format('create or replace view %I.%I with (security_invoker = true) as select %s from %I.%I',
                     p.schema_nom, p.nom, cols, p.schema_nom, p.nom || '_m');
    end if;
  end loop;
end $$;

do $$
declare p record; cols text; def text; source text;
begin
  for p in select * from core.piece c where c.schema_nom = 'gold' and c.jeu <> 'teamsoccer' order by c.ordre, c.nom loop
    source := format('%I.%I', p.schema_nom, p.nom);
    if p.schema_nom = 'adapt' then
      def := rtrim(pg_get_viewdef(source::regclass, true), ';');
      select string_agg(quote_ident(attname), ', ' order by attnum) into cols from pg_catalog.pg_attribute
       where attrelid = source::regclass and attnum > 0 and not attisdropped;
      execute format('create view %I.%I with (security_invoker = true) as %s', p.schema_nom, p.nom || '_src', def);
      execute format('revoke all on %I.%I from public, anon, authenticated', p.schema_nom, p.nom || '_src');
      execute format('grant select on %I.%I to assistant_ro', p.schema_nom, p.nom || '_src');
      source := format('%I.%I', p.schema_nom, p.nom || '_src');
    end if;
    execute format('create materialized view %I.%I as select md5(s::text) as empreinte, '
                   'row_number() over (partition by md5(s::text)) as rang, s.* from %s s', p.schema_nom, p.nom || '_m', source);
    execute format('create unique index %I on %I.%I (empreinte, rang)', p.nom || '_m_cle', p.schema_nom, p.nom || '_m');
    execute format('analyze %I.%I', p.schema_nom, p.nom || '_m');
    execute format('revoke all on %I.%I from public, anon, authenticated', p.schema_nom, p.nom || '_m');
    execute format('grant select on %I.%I to assistant_ro', p.schema_nom, p.nom || '_m');
    if p.schema_nom = 'adapt' then
      execute format('create or replace view %I.%I with (security_invoker = true) as select %s from %I.%I',
                     p.schema_nom, p.nom, cols, p.schema_nom, p.nom || '_m');
    end if;
  end loop;
end $$;

do $$
declare def text;
begin
  def := rtrim(pg_get_viewdef('gold.daily_alerts_src'::regclass, true), ';');
  def := regexp_replace(def, '\mgold\.(bv|hn|hw|sz|ts)_daily_alerts\M', 'gold.\1_daily_alerts_m', 'g');
  execute 'create or replace view gold.daily_alerts_src with (security_invoker = true) as ' || def;
end $$;

create or replace function core.rafraichir_pieces(p_debut timestamptz, p_decl text, p_tout boolean, p_depuis bigint)
 returns table(vue text, ms numeric)
 language plpgsql security definer set search_path to ''
as $function$
declare p record; t0 timestamptz; jeux text[];
begin
  select coalesce(array_agg(distinct lower(r.game)), '{}') into jeux
    from bronze.raw_pages r where r.id > coalesce(p_depuis, 0);
  for p in select c.schema_nom, c.nom from core.piece c where p_tout or c.jeu = any (jeux) order by c.ordre, c.nom loop
    t0 := clock_timestamp();
    execute format('refresh materialized view concurrently %I.%I', p.schema_nom, p.nom || '_m');
    execute format('analyze %I.%I', p.schema_nom, p.nom || '_m');
    vue := p.schema_nom || '.' || p.nom || '_m'; ms := round(extract(epoch from clock_timestamp() - t0) * 1000); return next;
    insert into core.rafraichi_journal (debut_a, vue, ms, declencheur) values (p_debut, vue, ms, p_decl);
  end loop;
end $function$;
revoke all on function core.rafraichir_pieces(timestamptz, text, boolean, bigint) from public;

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
  return query select x.vue, x.ms from core.rafraichir_pieces(debut, decl,
    not p_force or e.debut_a is null
      or (e.debut_a at time zone 'Europe/Paris')::date < (debut at time zone 'Europe/Paris')::date,
    e.last_page_id) x;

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
