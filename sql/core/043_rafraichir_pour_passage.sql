-- Passage fiable, correctif du 15/12/2026 (accord écrit de l'utilisateur, points 1 à 6 ; docs/ligne.yaml, étape passage-fiable).
--
-- RETOUR EN ARRIÈRE (éditeur SQL de Supabase) : recréer core.rafraichir_bloque(timestamptz) et core.rafraichir_vues avec leurs
-- corps de sql/core/042_rafraichir_passages.sql ; puis
--   revoke execute on function public.rafraichir_pour_passage() from service_role;
--   revoke execute on function core.rafraichir_jeux() from assistant_ro;
-- core.rafraichir_creneau, core.rafraichir_echec, core.rafraichir_passage_decision, public.rafraichir_pour_passage et la colonne
-- core.rafraichi_etat.demande_passage_a peuvent rester (inutilisées).
--
-- Constat du 15/12 : captures arrivées à 10:22-10:25, après la demande de 10:10 (042) ; 20 min de silence puis créneau
-- 10:25-11:15 : aucun rafraîchissement avant le passage de 10:40 ; core.rafraichir_vues appelait core.rafraichir_bloque(now())
-- avant « if not p_force » : même une demande forcée était bloquée → plan refusé « vues périmées 21 h ».
--
-- 1. core.rafraichi_etat.demande_passage_a : heure de la dernière demande faite par un passage.
-- 2. core.rafraichir_passage_decision(…) : décision pure (aucune table lue) de la demande d'un passage. Plage : passage − 5 min à
--    passage + 25 min d'un passage actif de docs/attentes/passages.yaml (heure de Paris décidée dans la fonction) ; hors plage
--    « refusé : … » ; sinon « déjà en cours … », « à jour : rafraîchi à HH:MM:SS », « demandé à … (pas encore démarré) … » (demande
--    de moins de 2 min pas encore servie : rien n'est réécrit) ou « demandé : … » (seul cas où la demande est écrite).
-- 3. public.rafraichir_pour_passage() : RPC réservée à la clé de service (service_role) ; lit l'état, le verrou 7140001 et les
--    pages en attente des jeux de core.rafraichir_jeux() (id > last_page_id), appelle la décision, écrit demande_a et
--    demande_passage_a seulement sur « demandé : ». public.rafraichir_avant_aujourdhui est inchangée.
-- 4. core.rafraichir_creneau(p_maintenant, p_force, p_debut_a, p_demande_passage_a) : décision pure du créneau. Le créneau
--    (passage − 15 min à passage + 35 min, passages.yaml) est levé seulement pour une demande forcée (p_force) dont
--    demande_passage_a a moins de 15 min et n'a pas encore été servie (après debut_a). Le rafraîchissement automatique
--    (p_force faux) reste bloqué dans le créneau, sans exception.
-- 5. core.rafraichir_echec(p_maintenant) : attente de 60 min après un échec (corps inchangé de 034/042, déplacé ici).
--    core.rafraichir_bloque(p_maintenant) = créneau sans levée, puis échec : comportement inchangé.
-- 6. core.rafraichir_vues : verrou, état, puis core.rafraichir_creneau(now(), p_force, debut_a, demande_passage_a) et
--    core.rafraichir_echec(now()) ; le reste est le corps de 042 (journal, 8 vues, décision automatique à 5 arguments).
-- 7. assistant_ro peut exécuter core.rafraichir_jeux() : passage_quotidien.py compte les pages en attente des jeux des vues.
-- Inchangés : jobs pg_cron (horaires et commandes), core.rafraichir_si_demande (042), verrou 7140001, les 8 vues.
-- Contrôle des copies : pipelines/test_sql_rafraichir.py (cas_coherence) ; décisions pures : cas_passage_sql (Postgres local).

alter table core.rafraichi_etat add column if not exists demande_passage_a timestamptz;

grant execute on function core.rafraichir_jeux() to assistant_ro;

create or replace function core.rafraichir_creneau(p_maintenant timestamptz, p_force boolean, p_debut_a timestamptz,
                                                   p_demande_passage_a timestamptz) returns text
language plpgsql stable set search_path = '' as $$
declare h time := (p_maintenant at time zone 'Europe/Paris')::time;
begin
  -- levée : demande d'un passage de moins de 15 min, pas encore servie (docs/attentes/passages.yaml, demande_passage_valide_min)
  if p_force and p_demande_passage_a is not null and p_demande_passage_a <= p_maintenant
     and p_demande_passage_a > p_maintenant - interval '15 minutes'
     and (p_debut_a is null or p_demande_passage_a > p_debut_a) then
    return null;
  end if;
  -- début des créneaux (docs/attentes/passages.yaml : passage − 15 min à passage + 35 min, passages actifs)
  if h >= time '10:25' and h < time '11:15' then return 'créneau du passage de 10:40 (passage quotidien BasketVibe)'; end if;
  -- fin des créneaux
  return null;
end $$;
revoke all on function core.rafraichir_creneau(timestamptz, boolean, timestamptz, timestamptz) from public;
grant execute on function core.rafraichir_creneau(timestamptz, boolean, timestamptz, timestamptz) to assistant_ro;

create or replace function core.rafraichir_echec(p_maintenant timestamptz) returns text
language plpgsql stable security definer set search_path = '' as $$
declare echec timestamptz; e core.rafraichi_etat%rowtype;
begin
  select max(d.end_time) into echec
    from cron.job_run_details d join cron.job j using (jobid)
   where j.command like '%rafraichir%' and d.status = 'failed'
     and (d.return_message like '%statement timeout%' or d.return_message like '%canceling statement%'
          or d.return_message like '%server restarted%')
     and d.end_time > p_maintenant - interval '60 minutes';
  select * into e from core.rafraichi_etat where id = 1;
  if echec is not null and (e.rafraichi_a is null or e.rafraichi_a < echec) then
    return 'échec à ' || to_char(echec at time zone 'Europe/Paris', 'HH24:MI') || ' : pas de relance avant '
           || to_char((echec + interval '60 minutes') at time zone 'Europe/Paris', 'HH24:MI');
  end if;
  return null;
end $$;
revoke all on function core.rafraichir_echec(timestamptz) from public;

create or replace function core.rafraichir_bloque(p_maintenant timestamptz default now()) returns text
language plpgsql stable security definer set search_path = '' as $$
begin
  return coalesce(core.rafraichir_creneau(p_maintenant, false, null, null), core.rafraichir_echec(p_maintenant));
end $$;
revoke all on function core.rafraichir_bloque(timestamptz) from public;

create or replace function core.rafraichir_passage_decision(p_maintenant timestamptz, p_en_cours boolean, p_en_attente bigint,
                                                            p_rafraichi_a timestamptz, p_debut_a timestamptz,
                                                            p_demande_passage_a timestamptz) returns text
language plpgsql stable set search_path = '' as $$
declare h time := (p_maintenant at time zone 'Europe/Paris')::time; passage text;
begin
  -- début des plages de demande (docs/attentes/passages.yaml : passage − 5 min à passage + 25 min, passages actifs)
  if h >= time '10:35' and h < time '11:05' then passage := '10:40'; end if;
  -- fin des plages de demande
  if passage is null then
    return 'refusé : hors de la plage des demandes de passage (10:35-11:05 pour le passage de 10:40, heure de Paris) ; il est '
           || to_char(p_maintenant at time zone 'Europe/Paris', 'HH24:MI');
  end if;
  if p_en_cours then
    return 'déjà en cours : rafraîchissement lancé (passage de ' || passage || '), relance dans 20 s';
  end if;
  if coalesce(p_en_attente, 0) = 0 then
    return 'à jour : rafraîchi à ' || coalesce(to_char(p_rafraichi_a at time zone 'Europe/Paris', 'HH24:MI:SS'), 'heure inconnue')
           || ' (aucune page des jeux des vues en attente)';
  end if;
  if p_demande_passage_a is not null and p_demande_passage_a > p_maintenant - interval '2 minutes'
     and (p_debut_a is null or p_demande_passage_a > p_debut_a) then
    return 'demandé à ' || to_char(p_demande_passage_a at time zone 'Europe/Paris', 'HH24:MI:SS')
           || ' (pas encore démarré) : le job de chaque minute le lance, relance dans 20 s';
  end if;
  return 'demandé : ' || p_en_attente || ' page(s) des jeux des vues en attente, passage de ' || passage
         || ' ; le job de chaque minute lance le rafraîchissement (8 à 11 min), relance dans 20 s';
end $$;
revoke all on function core.rafraichir_passage_decision(timestamptz, boolean, bigint, timestamptz, timestamptz, timestamptz) from public;
grant execute on function core.rafraichir_passage_decision(timestamptz, boolean, bigint, timestamptz, timestamptz, timestamptz)
  to assistant_ro;

create or replace function public.rafraichir_pour_passage() returns text
language plpgsql volatile security definer set search_path = '' as $$
declare e core.rafraichi_etat%rowtype; n bigint; en_cours boolean; rep text;
begin
  select * into e from core.rafraichi_etat where id = 1 for update;
  en_cours := exists (select 1 from pg_locks where locktype = 'advisory' and classid = 0 and objid = 7140001 and granted);
  select count(*) into n from bronze.raw_pages p
   where p.id > coalesce(e.last_page_id, 0) and lower(p.game) = any (core.rafraichir_jeux());
  rep := core.rafraichir_passage_decision(now(), en_cours, n, e.rafraichi_a, e.debut_a, e.demande_passage_a);
  if rep like 'demandé :%' then
    update core.rafraichi_etat set demande_a = now(), demande_passage_a = now() where id = 1;
  end if;
  return rep;
end $$;
revoke all on function public.rafraichir_pour_passage() from public, anon, authenticated;
grant execute on function public.rafraichir_pour_passage() to service_role;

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
