-- Passage quotidien BasketVibe à 00:01 (28/12/2026, consigne de l'utilisateur : « déplace le passage de 10:40 à 00:01, heure de Paris ;
-- il donne seulement la liste des exports, le plan sort quand je dis fait »). Source unique : docs/attentes/passages.yaml.
--
-- RETOUR EN ARRIÈRE (éditeur SQL de Supabase) : recréer core.rafraichir_creneau et core.rafraichir_passage_decision avec leurs corps de
-- sql/core/043_rafraichir_pour_passage.sql, et core.rafraichir_si_demande avec son corps de sql/core/044_rafraichir_passage_basketvibe.sql
-- (passage de 10:40 : créneau 10:25-11:15, plage de demande 10:35-11:05, demande avant passage 10:10).
--
-- Ce qui change (les trois seules copies SQL des heures du passage) :
--   1. core.rafraichir_creneau : créneau bloqué = passage − 15 min à passage + 35 min = 23:46 à 00:36, coupé en deux à minuit
--      (23:46-24:00 puis 00:00-00:36) ; le message dit « créneau du passage de 00:01 ».
--   2. core.rafraichir_passage_decision : plage des demandes d'un passage = passage − 5 min à passage + 25 min = 23:56 à 00:26 (coupée
--      en deux à minuit). Hors de cette plage la demande du passage est refusée ; le plan qui sort à « fait » (n'importe quelle heure)
--      passe par la demande normale (rafraichir_avant_aujourdhui.py --passage --repli), inchangée.
--   3. core.rafraichir_si_demande : demande avant passage = passage − 30 min = 23:31 (5 min de tolérance).
-- Inchangés : public.rafraichir_pour_passage (044), core.rafraichir_vues, core.rafraichir_echec, core.rafraichir_bloque, jobs pg_cron,
-- verrou 7140001, les 8 vues, le critère « page BasketVibe en attente ».
-- Contrôle des copies : pipelines/test_sql_rafraichir.py (cas_coherence, cas_coherence_passage, cas_passage_sql dans Postgres local).

set lock_timeout = '5s';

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
  -- début des créneaux (docs/attentes/passages.yaml : passage − 15 min à passage + 35 min, passages actifs ; le créneau de 00:01 passe minuit)
  if h >= time '23:46' and h < time '24:00' then return 'créneau du passage de 00:01 (passage quotidien BasketVibe)'; end if;
  if h >= time '00:00' and h < time '00:36' then return 'créneau du passage de 00:01 (passage quotidien BasketVibe)'; end if;
  -- fin des créneaux
  return null;
end $$;
revoke all on function core.rafraichir_creneau(timestamptz, boolean, timestamptz, timestamptz) from public;
grant execute on function core.rafraichir_creneau(timestamptz, boolean, timestamptz, timestamptz) to assistant_ro;

create or replace function core.rafraichir_passage_decision(p_maintenant timestamptz, p_en_cours boolean, p_en_attente bigint,
                                                            p_rafraichi_a timestamptz, p_debut_a timestamptz,
                                                            p_demande_passage_a timestamptz) returns text
language plpgsql stable set search_path = '' as $$
declare h time := (p_maintenant at time zone 'Europe/Paris')::time; passage text;
begin
  -- début des plages de demande (docs/attentes/passages.yaml : passage − 5 min à passage + 25 min, passages actifs ; 00:01 passe minuit)
  if h >= time '23:56' and h < time '24:00' then passage := '00:01'; end if;
  if h >= time '00:00' and h < time '00:26' then passage := '00:01'; end if;
  -- fin des plages de demande
  if passage is null then
    return 'refusé : hors de la plage des demandes de passage (23:56-00:26 pour le passage de 00:01, heure de Paris) ; il est '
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
  if h >= time '23:31' and h < time '23:36' then avant := time '23:31'; end if;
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
