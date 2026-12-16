-- Rafraîchissement du passage : pages BasketVibe seulement (16/12/2026, consigne de l'utilisateur).
--
-- RETOUR EN ARRIÈRE (éditeur SQL de Supabase) : recréer public.rafraichir_pour_passage avec son corps de
-- sql/core/043_rafraichir_pour_passage.sql et core.rafraichir_si_demande avec son corps de sql/core/042_rafraichir_passages.sql
-- (critère « lower(p.game) = any (core.rafraichir_jeux()) »).
--
-- Constat : le 14/12, 30 pages Hockey Nation en attente ont déclenché un rafraîchissement de 8 à 14 min dans le créneau du
-- passage de 10:40 ; le plan a fini en base-indisponible. Le plan de 10:40 ne lit que des données BasketVibe.
--
-- Critère de la demande d'un passage et de son attente : une page BasketVibe en attente (id > last_page_id et
-- lower(p.game) = 'basketvibe'), au lieu d'une page d'un des 6 jeux de core.rafraichir_jeux(). Source : docs/attentes/passages.yaml
-- (jeu_du_passage). Copies changées ensemble :
--   1. public.rafraichir_pour_passage (demande du passage, étape 0 de la routine) ;
--   2. core.rafraichir_si_demande (demande 30 min avant le passage) ;
--   3. passage_quotidien.SQL_ATTENTE (le passage refuse le plan tant qu'une page est en attente) ;
--   4. passage_quotidien.SQL_FRAICHEUR (vues_perimees : attente du rapport de match lancé par le passage).
-- Inchangés : core.rafraichir_vues (rafraîchissement automatique de l'heure, 6 jeux de core.rafraichir_jeux()), les décisions
-- pures (core.rafraichir_passage_decision, core.rafraichir_creneau), jobs pg_cron, verrou 7140001, les 8 vues.
-- Contrôle des copies : pipelines/test_sql_rafraichir.py (cas_critere_passage).

set lock_timeout = '5s';

create or replace function public.rafraichir_pour_passage() returns text
language plpgsql volatile security definer set search_path = '' as $$
declare e core.rafraichi_etat%rowtype; n bigint; en_cours boolean; rep text;
begin
  select * into e from core.rafraichi_etat where id = 1 for update;
  en_cours := exists (select 1 from pg_locks where locktype = 'advisory' and classid = 0 and objid = 7140001 and granted);
  select count(*) into n from bronze.raw_pages p
   where p.id > coalesce(e.last_page_id, 0) and lower(p.game) = 'basketvibe';
  rep := core.rafraichir_passage_decision(now(), en_cours, n, e.rafraichi_a, e.debut_a, e.demande_passage_a);
  if rep like 'demandé :%' then
    update core.rafraichi_etat set demande_a = now(), demande_passage_a = now() where id = 1;
  end if;
  return rep;
end $$;
revoke all on function public.rafraichir_pour_passage() from public, anon, authenticated;
grant execute on function public.rafraichir_pour_passage() to service_role;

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
                  where p.id > coalesce(e.last_page_id, 0) and lower(p.game) = 'basketvibe') then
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

reset lock_timeout;
