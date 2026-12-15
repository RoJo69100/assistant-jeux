-- Passage fiable : créneaux du passage réel, silence avant le rafraîchissement automatique, vues fraîches avant le passage,
-- journal des rafraîchissements (15/12/2026, accord écrit de l'utilisateur, point D ; étude docs/etudes/2026-12-15-passage-fiable.md).
-- Remplace la « 042 » annoncée le 11/12, jamais écrite.
--
-- Constat (D1) : le 14/12, core.rafraichir_vues lancé par le job 1 à 10:40:00 (Paris) ; 6 requêtes sql_ro du passage coupées à 8 s
-- entre 10:41:29 et 10:41:51 (gold.bv_etat_match, gold.bv_captures_manquantes, gold.bv_finance_projection…) ; base interrompue
-- (« last known up at 10:41:47 »), de retour à 11:58. Les créneaux de 034 protégeaient 08:40 et 18:30 ; le passage tourne à 10:40.
--
-- 1. core.rafraichir_bloque(p_maintenant) : créneaux tirés de docs/attentes/passages.yaml (passage − 15 min à passage + 35 min,
--    passages actifs : 10:40 seul) ; attente de 60 min après un échec inchangée.
-- 2. core.rafraichir_bloque(p_maintenant, p_force, p_debut_a, p_derniere_page, p_plus_ancienne_page) : décision pure du
--    rafraîchissement automatique (surcharge du même nom, aucune table lue) : la demande explicite passe ; sinon il faut une page
--    en attente, 60 min depuis le dernier lancement (041), et 20 min de silence depuis la dernière page en attente
--    (SILENCE_AUTO_MIN) ou une page en attente depuis au moins 120 min (ATTENTE_MAX_AUTO_MIN, plafond de retard).
-- 3. core.rafraichir_vues : lit les heures sur les seules pages en attente (id > last_page_id, index de la clé primaire, EXPLAIN
--    du 15/12 : 1,6 ms), appelle la décision pure ; écrit une ligne par étape réussie dans core.rafraichi_journal (même
--    transaction : un rafraîchissement qui échoue n'écrit rien) et garde 30 jours de journal.
-- 4. core.rafraichir_si_demande : à passage − 30 min (heure de Paris, 5 min de tolérance si le job de la minute a manqué),
--    s'il y a des pages des jeux des vues en attente et aucune demande depuis ce moment, pose une demande explicite.
-- Inchangés : jobs pg_cron (horaires et commandes, 041), verrou 7140001, réglages mémoire (036), les 8 vues, public.rafraichir_avant_aujourdhui.
-- Contrôle des copies : pipelines/test_sql_rafraichir.py (cas_coherence).
--
-- RETOUR EN ARRIÈRE (éditeur SQL de Supabase) : recréer core.rafraichir_bloque(timestamptz) avec le corps de 034,
-- core.rafraichir_vues avec le corps de 041, core.rafraichir_si_demande avec le corps relu le 15/12 :
--   select * into e from core.rafraichi_etat where id = 1;
--   if e.demande_a is not null and e.demande_a > now() - interval '5 minutes' and (e.debut_a is null or e.demande_a > e.debut_a)
--   then perform * from core.rafraichir_vues(true); end if;
-- La surcharge à 5 arguments et core.rafraichi_journal peuvent rester (inutilisées).

create table if not exists core.rafraichi_journal (
  debut_a     timestamptz not null,
  vue         text        not null,
  ms          numeric     not null,
  declencheur text        not null check (declencheur in ('auto', 'demande')),
  primary key (debut_a, vue)
);
grant select on core.rafraichi_journal to assistant_ro;

create or replace function core.rafraichir_bloque(p_maintenant timestamptz default now()) returns text
language plpgsql stable security definer set search_path = '' as $$
declare h time := (p_maintenant at time zone 'Europe/Paris')::time; echec timestamptz; e core.rafraichi_etat%rowtype;
begin
  -- début des créneaux (docs/attentes/passages.yaml : passage − 15 min à passage + 35 min, passages actifs)
  if h >= time '10:25' and h < time '11:15' then return 'créneau du passage de 10:40 (passage quotidien BasketVibe)'; end if;
  -- fin des créneaux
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
revoke all on function core.rafraichir_bloque(timestamptz) from public;

create or replace function core.rafraichir_bloque(p_maintenant timestamptz, p_force boolean, p_debut_a timestamptz,
                                                  p_derniere_page timestamptz, p_plus_ancienne_page timestamptz) returns text
language sql stable set search_path = '' as $$
  select case
    when p_force then null
    when p_derniere_page is null then 'aucune page nouvelle des jeux des vues'
    when p_debut_a > p_maintenant - interval '60 minutes'
      then 'dernier rafraîchissement lancé à ' || to_char(p_debut_a at time zone 'Europe/Paris', 'HH24:MI')
           || ', automatique au plus une fois par heure : pas avant '
           || to_char((p_debut_a + interval '60 minutes') at time zone 'Europe/Paris', 'HH24:MI')
    when p_derniere_page > p_maintenant - interval '20 minutes'
         and p_plus_ancienne_page > p_maintenant - interval '120 minutes'
      then 'page reçue à ' || to_char(p_derniere_page at time zone 'Europe/Paris', 'HH24:MI')
           || ', 20 min de silence attendues (plus ancienne page en attente : '
           || to_char(p_plus_ancienne_page at time zone 'Europe/Paris', 'HH24:MI') || ', plafond 120 min) : pas avant '
           || to_char(least(p_derniere_page + interval '20 minutes', p_plus_ancienne_page + interval '120 minutes')
                      at time zone 'Europe/Paris', 'HH24:MI')
    else null
  end
$$;
revoke all on function core.rafraichir_bloque(timestamptz, boolean, timestamptz, timestamptz, timestamptz) from public;
grant execute on function core.rafraichir_bloque(timestamptz, boolean, timestamptz, timestamptz, timestamptz) to assistant_ro;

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
  bloque := core.rafraichir_bloque(now());
  if bloque is not null then
    vue := '(bloqué : ' || bloque || ')'; ms := 0; return next; return;
  end if;
  select max(id) into cur from bronze.raw_pages;
  select * into e from core.rafraichi_etat where id = 1;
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

create or replace function core.rafraichir_si_demande()
 returns void
 language plpgsql security definer set search_path to ''
as $function$
declare
  e core.rafraichi_etat%rowtype; maintenant timestamptz := now();
  h time := (maintenant at time zone 'Europe/Paris')::time; jour date := (maintenant at time zone 'Europe/Paris')::date;
  avant time;
begin
  -- début des demandes avant passage (docs/attentes/passages.yaml : passage − 30 min, 5 min de tolérance)
  if h >= time '10:10' and h < time '10:15' then avant := time '10:10'; end if;
  -- fin des demandes avant passage
  select * into e from core.rafraichi_etat where id = 1;
  if avant is not null
     and (e.demande_a is null or e.demande_a < ((jour + avant) at time zone 'Europe/Paris'))
     and exists (select 1 from bronze.raw_pages p
                  where p.id > coalesce(e.last_page_id, 0) and lower(p.game) = any (core.rafraichir_jeux())) then
    update core.rafraichi_etat set demande_a = maintenant where id = 1;
    e.demande_a := maintenant;
  end if;
  if e.demande_a is not null
     and e.demande_a > now() - interval '5 minutes'
     and (e.debut_a is null or e.demande_a > e.debut_a) then
    perform * from core.rafraichir_vues(true);
  end if;
end $function$;
revoke all on function core.rafraichir_si_demande() from public;
