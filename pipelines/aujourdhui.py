"""Que faire aujourd'hui BasketVibe, sans modèle ni agent (refonte v3, lots L2 et L3).

Depuis 5n T7, la sortie est le rendu en 11 blocs de que_faire_blocs.py (`rendre_jour`), suivi d'un séparateur et des consignes de
session (agents à lancer) ; `plan()` reste le calcul des actions (au plus 8 lignes `HH:MM — action — détail (source)` par `rendre`,
utilisé par les tests et par le bloc 1). Lit en lecture seule les vues gold (executer() de sql.py), la décision
d'achat ouverte (learn.decision) et les fichiers du jour (aujourdhui_sources.py : briefs tactique, registre fait,
dossier, police, learnings). Critères : docs/journal-aujourdhui.md.

Usage :
  python -I pipelines/aujourdhui.py basketvibe [--jour AAAA-MM-JJ] [--maintenant HH:MM]
L'heure et le jour viennent de pipelines/heure_paris.py (jamais de l'horloge du shell) ; une action dont le verrou est passé n'est
plus proposée. --maintenant HH:MM impose l'heure pour les tests : ni instantané, ni ligne de durée.
Rejeu (--jour) : seules les vues qui savent lire un jour passé sont rejouées ; toutes les autres, qui lisent
current_date ou now(), répondent « rejeu non disponible pour <vue> ». Chaque exécution ajoute une ligne à
docs/journal-aujourdhui.md. Une donnée absente s'écrit « il me manque X — export Y ».
Règles de décision : docs/attentes/regles-decision-basketvibe.yaml (EFF-1/5, TRF-1/4, FIN-1/5) ; une règle que
le YAML ne porte pas est marquée « (à valider) ».
"""
import argparse
import datetime as dt
import importlib.util
import re
import sys
import textwrap
import time
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I n'ajoute pas le dossier du script
import amical_auto  # noqa: E402  (18/12 : interrupteur de l'amical)
import aujourdhui_sources as src  # noqa: E402
from prospective import COMPETENCES  # noqa: E402  (21/12)
import experiences_deduites as xd  # noqa: E402  (15/12 : compteur corrigé des expériences, même que la porte matchengine)

RACINE = Path(__file__).resolve().parent.parent
BASE = RACINE / "outputs/basketvibe"
JOURNAL = RACINE / "docs/journal-aujourdhui.md"
FENETRE = 7  # jours : durée de validité d'une clé de match sans date (R5)
ECRANS_AMICAL = ("Amicaux (liste)", "Amical : tactique du match")  # core.export_rule ordres 3 et 4 (24 h)
ACTIONS_MAX = 5 # + « Autres points » + « Garder » + « Exports » = 8 lignes au plus
CAT_ALERTE = {"blessure": "Composition", "fatigue": "Composition", "forme": "Composition",
              "finances": "Finances", "transferts": "Transferts", "export": "Exports"}
# Registre outputs/basketvibe/fait-<jour>.md (skill deja-fait) : écran de bv_exports_state ou catégorie
# d'agenda -> mots qui, présents dans une ligne du registre, retirent l'action du plan (« Déjà fait »).
MOTS_FAIT = {
    "Mes enchères": ("mes enchères",),
    "Amical : tactique du match": ("export de l'amical",),
    "Personnel": ("personnel",),
    "Finances": ("finances",),
    "Entraînement": ("entraînement",),
    "Académie": ("académie",),
    "Marché (enchères)": ("transferts en cours", "marché"),
    "Match de ligue : aperçu": ("aperçu",),
    "ligue": ("saisie de la ligue",),
    "amical": ("saisie de l'amical",),
}

# Phase 0 : jour de Paris dans les requêtes ; le serveur tourne en UTC, current_date se trompe de jour après minuit à Paris
JOUR_PARIS_SQL = "(now() at time zone 'Europe/Paris')::date"

# 29/12 : la vue divisait les billets du dernier export Finances par des matchs à domicile finis APRÈS cet export : billet à 0,
# solde projeté faux (-216 643 au lieu d'environ +2,6 M) et toutes les enchères bloquées. Billet = billets / matchs finis avant
# l'export ; aucun : moyenne mesurée de nos matchs de ligue à domicile. Même calcul que sql/gold/102, juste avec ou sans elle.
SOLDE_PROJETE = """with p as (select * from gold.bv_finance_projection limit 1),
moi as (select team_id from silver.bv_my_team limit 1),
vu as (select max(r.captured_at) as quand from bronze.raw_pages r, moi
       where r.game = 'basketvibe' and r.source = 'api' and r.path = '/api/v1/teams/' || moi.team_id || '/finance'),
dom as (select count(*) as total, count(*) filter (where f.status = 'finished'
               and (f.match_day + time '22:00') at time zone 'Europe/Paris' <= vu.quand) as n
        from silver.bv_fixtures f, moi, vu
        where f.is_mine and f.home_team_id = moi.team_id
          and f.season_id = (select season_id from silver.bv_fixtures where is_mine order by match_day desc limit 1)),
s as (select max(league_tickets) as billets from silver.bv_finance_seasons, moi where is_current and bv_finance_seasons.team_id = moi.team_id::text),
moyenne as (select round(avg(ticket_revenue)) as billet from silver.bv_matches where competition = 'league' and my_side = 'home'),
t as (select case when n > 0 and billets > 0 then round(billets / n) else moyenne.billet end as billet,
             total - case when n > 0 and billets > 0 then n else 0 end as a_venir from dom, s, moyenne)
select p.season_end, round(p.balance_now + t.billet * t.a_venir + p.sponsor_left - p.costs_left) as balance_end_projected,
       t.billet * t.a_venir as tickets_left, p.sponsor_left, p.costs_left from p, t"""

REQUETES = {
    "gold.derniere_capture": "select ligne from gold.derniere_capture where game = 'basketvibe'",
    "gold.base_taille": "select ligne from gold.base_taille",  # brique base (migration gold 078)
    "gold.bv_captures_manquantes": "select kind, ref, libelle, day, competition_kind, manque, age_j from gold.bv_captures_manquantes "
                                   "order by day desc nulls last, age_j desc",
    "gold.bv_agenda": "select day, at_time, priority, category, action from gold.bv_agenda "
                      "where day <= (now() at time zone 'Europe/Paris')::date + 1 order by day, at_time, priority",
    "gold.bv_exports_state": "select ordre, ecran, pour_quoi, dernier_paris, age_h, statut from gold.bv_exports_state order by ordre",
    "gold.bv_daily_alerts": "select priority, category, alert from gold.bv_daily_alerts order by priority limit 30",
    "gold.bv_finance_health": "select * from gold.bv_finance_health limit 3",  # balance = solde (jamais le budget des achats)
    "gold.finance_health": "select capacite_invest, charges_periode, reserve_periodes from gold.finance_health "
                           "where game = 'basketvibe'",  # 18/11 : capacité = capacite_invest − enchères ouvertes
    "gold.bv_position_summary": "select * from gold.bv_position_summary limit 10",
    # 09/12 (utilisateur, « un seul calcul du prix d'achat ») : gold.bv_market_bargains (plafond de revente du 12/11) et
    # gold.bv_market_candidates.ref_median ne sont plus lues ; décision et plafond : etat_jour.decisions_achat.
    "gold.bv_personnel_status": "select * from gold.bv_personnel_status limit 10",
    "joueurs_declin": "select name, age from gold.bv_roster_now where age >= 31 order by age desc",
    "decisions_achat": "select id, label, hypothesis from learn.decision where game = 'basketvibe' and domain = 'achat' "
                       "and status in ('proposed', 'accepted') and eval_after >= now() and decided_at >= now() - interval '3 days' order by id",
    # enchères décidées : fin à venir (ouvertes) ou finie depuis moins de 4 jours (résultat à lire, PB7)
    "encheres_ouvertes": "select name, ends_at at time zone 'Europe/Paris' as fin_paris from core.market_listing "
                         "where game = 'basketvibe' and not is_mine and ends_at > now() - interval '4 days' and ends_at < now() + interval '4 days'",
    "transferts_recents": "select t.name, t.settled_at, t.to_team, (t.to_team_id = m.team_id) as achete, (t.from_team_id = m.team_id) as vendu "
                          "from silver.bv_transfers t "
                          "cross join silver.bv_my_team m where t.entry_type = 'transfer' and t.settled_at >= now() - interval '6 days' "
                          "order by t.settled_at desc limit 300",
    "apercus": "select distinct match_day from gold.bv_saisie_adversaires "
               "where kind in ('ligue', 'coupe') and match_day >= (now() at time zone 'Europe/Paris')::date",
    "derniere_vente": "select max(sold_on) as derniere from gold.bv_transfer_history",
    # A1 : alertes de domaine « match » (dernier match, ligue ou coupe jouée non exportée) ; coupe_sans_resultat
    # n'existe que dans gold.daily_alerts (core.alert_rule), pas dans gold.bv_daily_alerts
    "alertes_match": "select rule_id, prio, alerte from gold.daily_alerts where game = 'basketvibe' and domaine = 'match' order by prio",
    # A2 et A3 : objectif des matchs des 7 prochains jours (règle serie, titre, rien) et dernier match officiel joué
    "objectifs": "select day, competition_kind, opponent, objectif, raison, rule_id, defaites_d_affilee "
                 "from gold.match_objective where game = 'basketvibe' order by day",
    "dernier_officiel": "select day, competition_kind, opponent, my_result from core.fixture where game = 'basketvibe' "
                        "and played and my_result is not null and competition_kind <> 'amical' "
                        "order by day desc, scheduled_at desc nulls last limit 1",
    # J5 (étape 5c) : verrou des matchs à venir depuis scheduled_at (fuseau lu dans la page), heure de Paris
    "calendrier": "select day, competition_kind, opponent, scheduled_at at time zone 'Europe/Paris' as coup_envoi_paris, "
                  "(extras ->> 'verrou_at')::timestamptz at time zone 'Europe/Paris' as verrou_paris from core.fixture "
                  "where game = 'basketvibe' and not played and scheduled_at is not null "
                  "and day between (now() at time zone 'Europe/Paris')::date - 1 and (now() at time zone 'Europe/Paris')::date + 7 order by scheduled_at",
    # H6 (étape 5d) : règles d'agenda de ligue à heure écrite, avec leur décalage relatif au coup d'envoi
    "regles_agenda": "select rule_id, category, to_char(heure, 'HH24:MI') as heure, decalage_min from core.agenda_rule "
                     "where game = 'basketvibe' and competition_kind = 'ligue' and actif and heure is not null "
                     "and decalage_min is not null",
    # K3 (étape 5e) : dernier rapport du scout, cote du potentiel à la jauge actuelle, valeur d'un High et coût du test
    "prospects": "select scout_report_at at time zone 'Europe/Paris' as rapport_paris, slot, name, position, age, tsp_min, tsp_max, ps_mid, height_cm, "
                 + ", ".join(f"{c}_min, {c}_max" for c in COMPETENCES) +
                 " from gold.bv_academy_prospects order by slot",
    # 21/12 : compétences de l'effectif, pour comparer un jeune au titulaire dans 1 à 4 saisons (prospective.py)
    "effectif_competences": "select player_id, name, position, age, " + ", ".join(COMPETENCES) + " from gold.bv_roster_now where ps is not null",
    # 18/11 : résultat des tests d'académie, lu sur la DERNIÈRE capture de la page Académie (API /teams/<id>/academy) : un prospect
    # testé a des `refined_skill_brackets` ; son potentiel est `potential_bucket` (low / decent / high).
    # Forme en CTE : « = (select … » et concat_ws dans l'URL sont bloqués par le pare-feu HTTPS de Supabase (403, 18/11).
    "tests_academie": "with d as (select max(captured_at) as m from bronze.raw_pages where game = 'basketvibe' and page_type = 'academy' "
                      "and (source_url like '%/academy' or source_url like '%/academy/tests') and jsonb_typeof(payload->'body'->'scout_candidates') = 'array') "  # 30/11
                      "select (c->>'slot')::int as slot, c->>'last_name' as name, c->>'position' as position, "
                      "(c->>'height_cm')::int as height_cm, c->>'potential_bucket' as potentiel, "
                      "c->>'potential_stars' as etoiles, "  # 31/12 : « decent » à 3 étoiles = Solid (règle du 09/12)
                      "jsonb_typeof(c->'refined_skill_brackets') = 'object' as teste, "
                      "c->'refined_skill_brackets' as brackets, "
                      "r.captured_at at time zone 'Europe/Paris' as capture_paris "
                      "from d, bronze.raw_pages r, jsonb_array_elements(r.payload->'body'->'scout_candidates') c "
                      "where r.game = 'basketvibe' and r.page_type = 'academy' and (r.source_url like '%/academy' or r.source_url like '%/academy/tests') and r.captured_at = d.m "
                      "order by slot",
    # 17/11 : PS le plus faible et le meilleur de chaque poste de l'effectif (gold.bv_position_summary ne porte que les noms)
    # 24/11 : rotation seulement (minutes en ligue > 0 sur les 4 derniers matchs, gold.bv_sell_candidates), pas tout l'effectif
    "ps_poste": "select position, min(ps) as ps_min, max(ps) as ps_max from gold.bv_sell_candidates "
                "where league_min_last4 > 0 group by position",
    # 18/11 : poids du PS par poste, pour la fourchette de PS d'un prospect testé (seuil academie_signature)
    "ps_poids": "select skill, pg, sg, sf, pf, c from gold.bv_ps_weight",
    # L3 (étape 5f) : remplaçant au même poste (force fit), écart et salaire ; tolérance de force lue dans core.game_params
    "gold.bv_sell_replacement": "select player_id, name, best_slot, fit_best, replacement_name, replacement_fit, gap, weekly_salary, "
                                "on_transfer_list, available, available_players from gold.bv_sell_replacement",
    "tolerance_vente": "select value from core.game_params where game = 'basketvibe' and key = 'vente_tolerance_force'",
    # N2 (étape 5h) : entraînement saisi (dernier export /club/training) et jour/heure de fin de cycle (règle d'agenda)
    "gold.bv_saisie_entrainement": "select ordre, nom, poste, principale, secondaire, export_le "
                                   "from gold.bv_saisie_entrainement order by ordre",
    "regle_entrainement": "select isodow, to_char(heure, 'HH24:MI') as heure from core.agenda_rule "
                          "where game = 'basketvibe' and rule_id = 'entrainement_sam' and actif",
    # N3 (étape 5h) : joueurs qui doivent jouer un match de ligue ou de coupe à venir et dont la fatigue projetée
    # dépasse la zone verte (seuil lu dans core.alert_rule par la vue)
    # contrôle V1 (phase 0) : joueurs blessés et date de retour, pour la fiche du match
    "blesses": "select name, injury_return_on from gold.bv_roster_now where injury_return_on is not null",
    # depasse OU écran non sauvegardé (audit du 13/11) : l'alerte « écran non sauvegardé » ne dépend pas de la fatigue
    "fatigue_avant_match":"select kind, match_day, opponent, joueur, minutes, defense_tier, sat_fatigue, zone_verte, "
                           "sauvegarde_match, ecran_par_defaut, depasse from gold.bv_fatigue_avant_match "
                           "where depasse or sauvegarde_match is false or ecran_par_defaut order by match_day, sat_fatigue desc nulls last",
    # 5n T3 : fatigue ajoutée par l'amical du matin aux joueurs qui entament le match de ligue du même jour (fiche tactique §2 bis :
    # minutes × 0.019 × multiplicateur d'agressivité × (1,5 − 0,008 × endurance) ; multiplicateurs de l'écran 1 à 5 : skill
    # basketvibe-joueurs, 06-fatigue-0100.md [M§6.3]). Vide si l'amical saisi n'est pas encore exporté ou s'il n'y a pas de ligue ce jour-là.
    "fatigue_amical": "select a.match_day, a.joueur, a.minutes_am, a.agress, r.stamina, round((a.minutes_am * 0.019 * (array[0.75, 0.875, 1.0, 1.325, 1.65])[a.agress] "
                      "* (1.5 - 0.008 * r.stamina))::numeric, 1) as fatigue_ajoutee "
                      "from (select match_day, joueur, nullif(substring(minutes from '^[0-9]+'), '')::int as minutes_am, agress from gold.bv_saisie_joueurs "
                      "where kind = 'amical' and match_day >= (now() at time zone 'Europe/Paris')::date) a "
                      "join (select match_day, joueur from gold.bv_saisie_joueurs where kind = 'ligue' and match_day >= (now() at time zone 'Europe/Paris')::date and q1 <> '—') l "
                      "on l.joueur = a.joueur and l.match_day = a.match_day "
                      "join gold.bv_roster_now r on r.name like '% ' || a.joueur where a.minutes_am > 0 order by a.match_day, 6 desc",
    # 5n T4 (bloc 4) : table des prix, une ligne par case âge × palier de note de 5 (ventes conclues, gold.bv_price_ref_ps)
    "prix_cases": "select ps_band, age_band, n, p25, median, p75, last_sale from gold.bv_price_ref_ps "
                  "order by case age_band when '≤21' then 1 when '22-25' then 2 when '26-29' then 3 else 4 end, ps_band",
    # 5n T4 : annonces du Marché qui se terminent dans les 24 h, dédupliquées par auction_id ; la médiane de leur case est jointe
    # depuis prix_cases dans le module (la colonne ref_median_age_pos de la vue est par poste, pas par palier de note)
    "annonces_24h": "select distinct on (c.auction_id) c.auction_id, c.name, c.position, c.age, c.ps, "
                    "greatest(c.current_price, c.starting_price) as price_now, c.ends_paris, "
                    "round((extract(epoch from (c.ends_paris - (now() at time zone 'Europe/Paris'))) / 3600)::numeric, 1) as heures, "
                    "c.gain_vs_my_second, c.enters_top8 from gold.bv_market_candidates c "
                    "where c.ends_paris > now() at time zone 'Europe/Paris' "
                    "and c.ends_paris <= (now() at time zone 'Europe/Paris') + interval '24 hours' order by c.auction_id, c.ends_paris",
    # 17/11 : toutes les annonces encore ouvertes (dédupliquées par auction_id), pour les 5 offres les moins chères par rapport à leur case
    # 15/12 : core.market_listing est une vue ; la sous-requête corrélée la recalculait par annonce (18,8 s seule, « statement
    # timeout » dans la lecture parallèle : « Transferts » non évalué au que-faire du 15/12). Lue une fois (materialized) : 2,5 s.
    "annonces_actives": "with l as materialized (select distinct on (listing_id) listing_id, player_id from core.market_listing "
                        "where game = 'basketvibe' order by listing_id) "
                        "select distinct on (c.auction_id) c.auction_id, c.name, c.position, c.age, c.ps, "
                        "greatest(c.current_price, c.starting_price) as price_now, c.ends_paris, c.est_weekly_salary, c.height_cm, c.best_slot, c.best_fit, "
                        + ", ".join(f"c.{c}" for c in COMPETENCES) + ", "
                        "l.player_id from gold.bv_market_candidates c left join l on l.listing_id = c.auction_id::text "
                        "where c.ends_paris > now() at time zone 'Europe/Paris' order by c.auction_id, c.ends_paris",
    # 5n T4 : nombre d'annonces du dernier export du Marché (phrase « aucune annonce ne se termine dans les 24 h »)
    "annonces_export": "select count(*) as n from gold.bv_market_candidates",
    # 5n T4 : mes joueurs vendables (gold.bv_sell_candidates). Les remplaçants viennent de la requête « gold.bv_sell_replacement » (déjà lue
    # par plan()), jointes par player_id dans le module (A4 : les deux vues l'exposent) : leur jointure en SQL dépasse le délai (mesuré le 10/11 : 4,7 s par vue, 18 s la jointure,
    # puis statement timeout).
    "vendre": "select player_id, name, position, age, ps, salary, best_slot, rank_in_slot, league_min_last4, on_transfer_list "
              "from gold.bv_sell_candidates order by salary desc",
    # 5n T5 (bloc 0) : captures et annonces du Marché vues depuis 24 h (le compte est affiché, aucun seuil n'est inventé)
    "captures_marche": "select count(distinct seen_at) as captures, count(distinct listing_id) as annonces, "
                       "max(seen_at at time zone 'Europe/Paris') as derniere_paris from core.market_listing "
                       "where game = 'basketvibe' and seen_at >= now() - interval '24 hours'",
    # 5n T5 (bloc 6) : matchs joués en base par jour et par type ; le module en tire « ajoutés depuis la veille », le total et k
    # (joués après la dernière étude). Aucune colonne de date d'insertion dans core.fixture : « ajoutés » = joués depuis la veille.
    "matchs_ajoutes": "select day, competition_kind, count(*) as n from core.fixture where game = 'basketvibe' and played "
                      "group by day, competition_kind order by day, competition_kind",
    # 5n A3 (bloc 6) : pour chacun de nos matchs joués, jour (Paris) de la première capture de sa page de match dans bronze.raw_pages
    # (min(captured_at) par page_url ; l'id de l'URL est le fixture_id). Les pages de match n'ont pas toutes le même page_type :
    # `match` (ligue), `friendly` (amical) mais aussi `unknown` (coupe /cup/<id> et 8 pages /friendly/<id>) ; la requête se fonde donc
    # sur le modèle de l'URL, sans la variante ?view=preview (aperçu). Les pages de matchs d'autres clubs (sans fixture chez nous) sont exclues.
    "matchs_captes": "select split_part(regexp_replace(p.page_url, '^https://www[.]basketvibe[.]com/', ''), '/', 1) as kind, "
                     "(min(p.captured_at) at time zone 'Europe/Paris')::date as premiere_jour "
                     "from bronze.raw_pages p join core.fixture f on f.game = 'basketvibe' and f.played and f.fixture_id = right(p.page_url, 36) "
                     "where p.game = 'basketvibe' and p.page_url ~ '^https://www[.]basketvibe[.]com/(match|friendly|cup)/[0-9a-f-]{36}$' "
                     "group by right(p.page_url, 36), 1",
    # 5n A7 (bloc 6) : matchs d'autres clubs (finis dans silver.bv_matches, sans fixture chez nous) avec le jour (Paris) de la première
    # capture de leur page de match ; None si la page n'a jamais été captée. Comptés dans « N en base », jamais dans k ni dans le
    # déclencheur de l'étude (nos matchs seulement). 18/11 : vue matérialisée (sql/gold/087), la requête corrélée dépassait 20 s.
    "matchs_autres": "select premiere_jour from gold.bv_matchs_autres",
    # 5n T5 (bloc 0) : dernière capture des exports hebdomadaires de l'étude, mesurée par page_type (relevé à l'étape 0 du plan :
    # onglets de ligue standings_teams / _players / _injuries ; l'onglet Transferts est déjà dans l'historique global, R6) ; les pages /c/<club> n'ont pas de page_type propre
    # (« unknown » avec 308 autres pages) : mesurées par leur page_url.
    "exports_hebdo": "select page_type, max(captured_at at time zone 'Europe/Paris') as derniere_paris from bronze.raw_pages "
                     "where game = 'basketvibe' and page_type in ('standings_teams', 'standings_players', 'standings_injuries') group by page_type union all "
                     "select 'club_adverse', max(captured_at at time zone 'Europe/Paris') from bronze.raw_pages "
                     "where game = 'basketvibe' and page_url like '%/c/%'",
    # M3 (étape 5g) : réglage réellement joué par amical (page « réglages utilisés »), pour vérifier les expériences
    # 15/12 : colonnes du compteur corrigé (experiences_deduites.REQUETE_REGLAGE : + agress_uniforme, zone), même que la porte
    "amical_reglage": xd.REQUETE_REGLAGE + " where match_day >= (now() at time zone 'Europe/Paris')::date - 120",
    # 5j (Y2, Y3) : aperçus (une ligne par capture de match-tactics, historique de silver) des matchs de ligue et de coupe des 3 jours
    "apercus_matchs": "select f.fixture_id, f.competition_kind, f.round_no, f.day, f.opponent, "
                      "a.captured_at at time zone 'Europe/Paris' as capture_paris, "
                      "(select string_agg(p ->> 'last_name', ',' order by p ->> 'last_name') from jsonb_array_elements("
                      "case when (a.body ->> 'is_home')::boolean then a.body -> 'preview' -> 'away_players' "
                      "else a.body -> 'preview' -> 'home_players' end) p) as adverse "
                      "from core.fixture f left join silver.bv_fixture_api a on a.fixture_id::text = f.fixture_id::text and a.part = 'match-tactics' "
                      "where f.game = 'basketvibe' and not f.played and f.competition_kind in ('ligue', 'coupe') "
                      "and f.day between (now() at time zone 'Europe/Paris')::date and (now() at time zone 'Europe/Paris')::date + 2 order by f.day, f.fixture_id, a.captured_at",
    # K4 (étape 5e) : décisions échues à mesurer, et décisions encore « proposed » (faits du registre à relier)
    "a_evaluer": "select count(*) as n from gold.decisions_a_evaluer where game = 'basketvibe'",
    "decisions_proposees": "select id, status, game from learn.decision where game = 'basketvibe' and status = 'proposed'",
    # A4 : solde projeté en fin de saison
    "gold.bv_finance_projection": SOLDE_PROJETE,
}
import etat_jour  # noqa: E402  (P2 : état par événement ; aucune dépendance vers ce module)
REQUETES.update(etat_jour.REQUETES)
# 04/12 : Roster = dernière capture qui donne l'effectif de NOTRE équipe (forme, fatigue ; même source que fiche_ligue_basketvibe.py,
# lu par fraicheur._captures). Le page_type « roster » n'existe plus depuis le 03/12 (page Équipe typée « club »).
REQUETES["roster_capture"] = ("select max(r.captured_at at time zone 'Europe/Paris') as dernier_paris from silver.bv_player_daily p "
                              "join bronze.raw_pages r on r.id = p.capture_id join silver.bv_my_team me on me.team_id::text = p.team_id")  # 09/12 : team_id uuid (bv_my_team) vs text (bv_player_daily)
# 18/11 : mesure du gain réel, un relevé par lundi (docs/mesures/gain-hebdomadaire.md). Pour chaque lundi, la dernière capture
# ≤ ce lundi : rang (core.standing, is_mine) ; force = PS moyen (core.player_daily) des 7 joueurs qui ont le plus de minutes sur les
# 4 derniers matchs de ligue joués avant ce lundi (règle de league_min_last4 ; silver.bv_match_player_stats, la vue
# gold.bv_match_player_lines dépasse le délai) ; trésorerie = solde et capacite_invest (formule de gold.finance_health appliquée
# au relevé de core.finance_daily : solde − reserve_periodes × charges). {n} = nombre de lundis - 1.
MESURE_SQL = """with lundis as (
  select (date_trunc('week', """ + JOUR_PARIS_SQL + """) - (g * interval '7 days'))::date as lundi from generate_series(0, {n}) g
),
rang as (
  select distinct on (l.lundi) l.lundi, s.day as rang_capture, s.rank, s.played
  from lundis l join core.standing s on s.game = 'basketvibe' and s.is_mine and s.day <= l.lundi
  order by l.lundi, s.day desc
),
fin as (
  select distinct on (l.lundi) l.lundi, f.day as fin_capture, f.balance as solde,
         f.balance - k.value::text::numeric * f.expenses as capacite_invest
  from lundis l join core.finance_daily f on f.game = 'basketvibe' and f.day <= l.lundi
  join core.game_params k on k.game = f.game and k.key = 'reserve_periodes'
  order by l.lundi, f.day desc
),
fx as (
  select l.lundi, x.fixture_id, x.match_day from lundis l cross join lateral (
    select f.fixture_id, f.day as match_day from core.fixture f
    where f.game = 'basketvibe' and f.played and f.competition_kind = 'ligue' and f.day < l.lundi
    order by f.day desc, f.fixture_id limit 4) x
),
rot as (
  select lundi, player_id, row_number() over (partition by lundi order by mins desc, player_id) as rg
  from (select fx.lundi, m.player_id::text as player_id, sum(m.min) as mins
        from fx join silver.bv_match_player_stats m on m.fixture_id::text = fx.fixture_id and m.period = 0 and m.is_mine
        group by fx.lundi, m.player_id) t
),
force as (
  select r.lundi, round(avg(p.rating), 1) as force_moy, count(p.rating) as n, max(p.day) as force_capture,
         (select max(match_day) from fx where fx.lundi = r.lundi) as dernier_match
  from rot r left join lateral (select rating, day from core.player_daily d
                                where d.game = 'basketvibe' and d.player_id = r.player_id and d.day <= r.lundi
                                order by d.day desc limit 1) p on true
  where r.rg <= 7 group by r.lundi
)
select l.lundi, r.rank, r.played, r.rang_capture, fo.force_moy, fo.n, fo.force_capture, fo.dernier_match,
       f.capacite_invest, f.solde, f.fin_capture
from lundis l left join rang r using (lundi) left join fin f using (lundi) left join force fo using (lundi)
order by l.lundi desc"""
REQUETES["mesure_semaine"] = MESURE_SQL.format(n=1)
# Vues rejouables sur un jour passé : requête de remplacement avec le paramètre {jour}.
REJEU = {
    "derniere_vente": "select max(sold_on) as derniere from gold.bv_transfer_history where sold_on <= '{jour}'",
}


def charger_sql():
    spec = importlib.util.spec_from_file_location("sqlmod", Path(__file__).resolve().parent / "sql.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _cmd_fiche(genre, adversaire, jour) -> str:
    """03/12 : commande du générateur de fiche (agent tactique archivé), etat_jour.commande_fiche_match."""
    import etat_jour as ej
    return ej.commande_fiche_match(genre, adversaire, jour)


ECHEANCE_CONSEIL = "Conseil {id} à juger, échéance le {jj}"  # phase 0 : « au plus tard » est refusé par le contrôle d'horizon (« plus tard »)
JOUR_RAPPORT_ACADEMIE = 3  # jeudi (weekday) : rapport du scout, 09:00 heure de la ligue (basketvibe-academie, 01-cycle-hebdomadaire.md l. 2)
PRIX_NON_SIGNIFICATIF = 1  # phase 0 : un prix de départ ≤ 1 ne permet pas de calculer une marge de revente
MARCHE_FRAIS_H = 6  # phase 0 : page du Marché « fraîche » (01/12, consigne de l'utilisateur : 6 h, comme perime_h du yaml)
HISTORIQUE_GLOBAL = "Historique global des transferts"


def seuil_peremption_h(ecran, cfg=None):
    """`perime_h` de l'écran dans `exports_periodiques` de docs/attentes/jeux/basketvibe.yaml (Marché et historique : 24 h) ; None si absent."""
    try:
        cfg = cfg if cfg is not None else etat_jour.charger_config()
    except Exception:
        return None
    return next((float(p["perime_h"]) for p in cfg.get("exports_periodiques", []) if p["ecran"] == ecran), None)


ECRAN_BOX_LIGUE = "Match de ligue : box"


def box_ligue_demandee(donnees, etat):
    """28/12 (utilisateur : « ne la demande que si un match de ligue a été joué depuis la dernière capture, et nomme le match. Jamais à
    l'âge seul ») : « Match de ligue : box du match contre X (JJ/MM) [et Y (JJ/MM)] » ou None. `etat` = ligne de gold.bv_exports_state de
    l'écran. Un match compte s'il est de ligue, joué (gold.bv_etat_match.played) et que son coup d'envoi (sinon le jour à 23:59) suit la
    dernière capture ; jamais exportée = tout match de ligue joué compte. Pas de match joué = pas d'export, quel que soit l'âge."""
    vu = en_heure(etat["dernier_paris"]) if etat.get("dernier_paris") else None
    matchs = []
    for m in lignes_de(donnees, "etat_match"):
        if not m.get("played") or str(m.get("competition_kind") or "").lower() not in ("ligue", "league"):
            continue
        jour = en_date(m["day"])
        ce = m.get("coup_envoi_paris")
        quand = en_heure(ce) if ce else dt.datetime.combine(jour, dt.time(23, 59))
        if vu is None or quand > vu:
            matchs.append((quand, m.get("opponent") or "adversaire inconnu", jour))
    if not matchs:
        return None
    noms = " et ".join(f"{adv} ({j:%d/%m})" for _, adv, j in sorted(matchs))
    return f"{ECRAN_BOX_LIGUE} du match contre {noms} — joué depuis la dernière capture" + (f" ({vu:%d/%m %H:%M})" if vu else " (jamais exportée)")


def age_export_h(donnees, ecran, maintenant=None):
    """Âge en heures du dernier export de l'écran : gold.bv_exports_state (age_h) ou, pour l'historique global, la dernière page
    (requête `historique_global` d'etat_jour). None si illisible."""
    if ecran == HISTORIQUE_GLOBAL:
        r = next(iter(lignes_de(donnees, "historique_global")), None)
        if not r or not r.get("derniere_paris"):
            return None
        return ((maintenant or heure_paris_naive()) - en_heure(r["derniere_paris"])).total_seconds() / 3600
    r = next((r for r in lignes_de(donnees, "gold.bv_exports_state") if r.get("ecran") == ecran), None)
    return None if r is None or r.get("age_h") in (None, "") else float(r["age_h"])


def inconnu_si_perime(donnees, ecran, maintenant=None, seuil=None):
    """Règle du 17/11 : une conclusion « aucun / aucune / 0 » tirée d'un export n'est permise que si l'export a au plus son seuil de
    péremption. Renvoie None si l'export est frais, sinon le texte « inconnu : export de X h, à refaire » (ou âge inconnu)."""
    age = age_export_h(donnees, ecran, maintenant)
    seuil = seuil if seuil is not None else seuil_peremption_h(ecran)
    if age is None:
        return f"inconnu : âge de l'export {ecran} illisible, à refaire"
    if seuil is not None and age > seuil:
        return f"inconnu : export de {int(age)} h, à refaire"
    return None


def conclusion_vide(texte, donnees, ecran, maintenant=None, seuil=None) -> str:
    """`texte` (« aucun… ») si l'export de l'écran est frais, sinon « inconnu : export de X h, à refaire »."""
    return inconnu_si_perime(donnees, ecran, maintenant, seuil) or texte


# Requêtes simultanées (K1, étape 5e) : elles sont indépendantes ; l'ordre du résultat reste celui de REQUETES. 30/12 : 8 de front dépassaient le
# délai de la petite base (10 puis 29 lectures en échec sur 80, deux passages perdus) ; 3, comme Team Soccer depuis le 29/12.
PARALLELE = 3
SURCHARGE = re.compile(r"time ?-?out|timed out|https (?:5\d\d|429)|Connection|Disconnected|URLError", re.I)  # la base était occupée : à relire


SEUIL_ECHEC = 0.5  # phase 0 : au-delà de la moitié des requêtes en échec, le plan est faux ; on le dit et on garde l'instantané


CRITIQUES = ("gold.bv_exports_state", "etat_match")  # 30/11 19:43 : sans l'âge des exports ni l'état des matchs, le plan est faux


def echec_massif(erreurs, n) -> bool:
    return n > 0 and (len(erreurs) / n > SEUIL_ECHEC or any(c in erreurs for c in CRITIQUES))


def relire_echecs(executer, donnees, erreurs, requetes) -> None:
    """01/12 : chaque requête en échec est relue une fois, à la suite (une base lente expire en parallèle) ; réussie, elle sort des erreurs."""
    for nom in list(erreurs):
        if nom not in requetes:
            continue
        try:
            donnees[nom] = executer(requetes[nom])
            del erreurs[nom]
        except SystemExit as e:
            erreurs[nom] = str(e)
        except Exception as e:  # noqa: BLE001 - l'échec reste listé
            erreurs[nom] = f"{type(e).__name__}: {e}"
    for nom in SANS_ELLE_AUCUN_ACHAT:  # etat_jour.offres_du_jour rend « solde projeté illisible, aucun plafond d'achat »
        if nom in erreurs:
            donnees[nom] = None
            print(f"{nom} illisible, aucune enchère proposée : {erreurs.pop(nom)[:80]}", file=sys.stderr)


def sortie_plan(affichage, erreurs, n):
    """01/12 21:55 (règle de l'utilisateur) : une requête encore en échec après relance = aucune ligne de décision.
    Une donnée manquante fabrique de fausses lignes (prospect déjà consommé, « aucun amical demain ») : on n'affiche que l'erreur."""
    if not erreurs:
        return affichage, 0
    noms = ", ".join(sorted(erreurs))
    return (f"## Plan non affiché — base en échec\n\n{len(erreurs)} requêtes sur {n} en échec après une relance : {noms}.\n"
            "Aucune décision n'est affichée : une donnée manquante produit de fausses lignes. Relance le script quand la base répond.\n"), 2


def ecrire_instantane(fichier, texte, erreurs, n) -> int:
    """Écrit l'instantané du jour, sauf échec massif : l'ancien fichier est conservé et le code retour vaut 2 (échec bruyant)."""
    if echec_massif(erreurs, n):
        print(f"aujourdhui.py : {len(erreurs)} requêtes sur {n} en échec ; instantané {Path(fichier).name} conservé, plan non fiable",
              file=sys.stderr)
        return 2
    Path(fichier).parent.mkdir(parents=True, exist_ok=True)
    import liens  # 25/11 : tout fichier cité est un lien complet sur main
    Path(fichier).write_text(liens.lier(texte), encoding="utf-8")
    return 0


SANS_ELLE_AUCUN_ACHAT = ("gold.bv_finance_projection",)  # 29/12 : illisible deux fois, le plan sort sans enchère au lieu d'être caché
INFO_SEULES = ("gold.base_taille", "gold.derniere_capture")  # 29/12 : lignes d'information, leur échec ne bloque pas le plan


def lire_tout(executer, jour=None, requetes=None, parallele=None):
    """{nom: (colonnes, lignes) | None | 'rejeu'} ; None = lecture impossible, message dans erreurs.
    Les requêtes partent en parallèle (K1) ; donnees et erreurs sont remplis dans l'ordre de REQUETES.
    03/12 (moteur unique, étape 2) : lecteur unique de tous les jeux ; `requetes` = requêtes du jeu (Hockey Nation :
    aujourdhui_hockeynation.REQUETES), par défaut celles de BasketVibe."""
    REQUETES = requetes if requetes is not None else globals()["REQUETES"]
    from concurrent.futures import ThreadPoolExecutor

    def une(sql):
        try:
            return executer(sql), None
        except SystemExit as e:  # sql.py termine par sys.exit(message)
            return None, str(e)
        except Exception as e:  # noqa: BLE001 - une vue en échec ne doit pas arrêter le plan
            return None, f"{type(e).__name__}: {e}"

    a_lire = {}
    for nom, sql in REQUETES.items():
        if jour:
            if nom not in REJEU:
                continue
            sql = REJEU[nom].format(jour=jour)
        a_lire[nom] = sql
    with ThreadPoolExecutor(max_workers=parallele or PARALLELE) as pool:
        futurs = {nom: pool.submit(une, sql) for nom, sql in a_lire.items()}
    # 30/12 : seconde chance, une par une, pour ce que la base occupée n'a pas rendu ; base muette (plus de la moitié en échec) : inutile
    occupees = [nom for nom, f in futurs.items() if f.result()[1] is not None and SURCHARGE.search(f.result()[1])]
    if occupees and len(occupees) * 2 <= len(futurs):
        for nom in occupees:
            with ThreadPoolExecutor(max_workers=1) as pool:
                futurs[nom] = pool.submit(une, a_lire[nom])
    donnees, erreurs = {}, {}
    for nom in REQUETES:
        if nom not in futurs:
            donnees[nom] = "rejeu"
            continue
        donnees[nom], err = futurs[nom].result()
        if err is not None and nom in INFO_SEULES:
            donnees[nom] = ([], [])
            print(f"{nom} illisible, ligne d'information omise : {err[:80]}", file=sys.stderr)
        elif err is not None:
            erreurs[nom] = err
    return donnees, erreurs, len(futurs)


def lignes_de(donnees, nom):
    d = donnees.get(nom)
    if not d or d == "rejeu":
        return []
    cols, lignes = d
    return [dict(zip(cols, l)) for l in lignes]


def manque(donnees, erreurs, nom, export):
    """Texte « il me manque … » si la vue n'est pas lisible, sinon None."""
    if donnees.get(nom) == "rejeu":
        return f"rejeu non disponible pour {nom}"
    if donnees.get(nom) is None:
        return f"il me manque {nom} ({erreurs.get(nom, 'illisible')[:60]}) — export {export}"
    return None


def heure(v):
    return None if v is None else str(v)[:5]


def lire_fait(jour, base=None):
    """Texte du registre du jour en minuscules (apostrophes droites), vide s'il n'existe pas. 03/12 : registre unique de tous
    les jeux ; `base` = dossier outputs/<jeu> (par défaut BasketVibe)."""
    f = Path(base or BASE) / f"fait-{jour.isoformat()}.md"
    return f.read_text(encoding="utf-8").lower().replace("’", "'") if f.exists() else ""


def tests_declares_depuis(jour, base=None) -> dict:
    """09/12 : {nom: potentiel} des « test académie : <nom> = <potentiel> » de tous les registres fait-<date>.md jusqu'à `jour`
    inclus (un test fait ne se refait pas ; Aubert, testé le 04/12, était encore « à tester » le 09/12)."""
    import jeunes_d_abord as jd
    res = {}
    for f in sorted(Path(base or BASE).glob("fait-????-??-??.md")):
        if f.stem[5:] <= jour.isoformat():
            res.update(jd.tests_declares(f.read_text(encoding="utf-8").lower().replace("’", "'")))
    return res


def lire_sources(donnees, jour, base=BASE):
    """Fichiers du jour (aujourdhui_sources.py) et décisions d'achat ouvertes de la base."""
    return {"tactique": src.lire_tactique(base, jour), "restes": src.lire_restes(base, jour),
            "cibles": src.lire_cibles(lignes_de(donnees, "decisions_achat"), lignes_de(donnees, "encheres_ouvertes"), base, jour),
            "conseils": src.lire_conseils(base, jour), "saisies": src.lire_saisies(base, jour),
            "cles": src.lire_cles(base, jour), "analyste": src.lire_analyste(base, jour), "brief_match": src.lire_brief_match(base, jour), "police": src.lire_police(base, jour), "refus_police": src.lire_refus_police(base, jour),
            "experiences": src.lire_experiences(base, jour), "refs_decisions": lire_refs_decisions(base, jour),
            "fiche_entrainement": src.lire_fiche_entrainement(base, jour),
            "revue_hebdo": (Path(base) / f"revue-hebdo-{jour.isoformat()}.md").exists()}


def lire_refs_decisions(base, jour):
    """K4 : `[décision=<id>]` des registres des 7 derniers jours (lecteur de relier_faits.py, sans écriture)."""
    import relier_faits
    return relier_faits.lire_references(Path(base), jour)


def deja(fait, cle, mots=None):
    """La clé est dite faite dans le registre. `mots` (03/12, défaut MOTS_FAIT de BasketVibe) : {clé: (mot, …)} ; un mot
    est une chaîne cherchée dans tout le registre, ou un tuple de chaînes qui doivent toutes être sur une même ligne
    (Hockey Nation : (« roster », « export »))."""
    table = MOTS_FAIT if mots is None else mots
    return any((m in fait) if isinstance(m, str) else any(all(x in l for x in m) for l in fait.splitlines())
               for m in table.get(cle, ()))


def declare(fait, cles, jour, nom):
    """Écran ou catégorie déclaré fait aujourd'hui : clé du registre du jour (R5), sinon l'ancienne correspondance par mots."""
    return any(c["jour"] == jour and c["date"] is None and norm(c["nom"]) == norm(nom) for c in cles) or deja(fait, nom)


def cle_match(cles, match, date):
    """Déclaration par clé d'un match à venir (R5) : même adversaire ; la date de la clé est celle du match, sans date
    la déclaration vaut pour un match des 7 jours suivant le registre."""
    for c in cles:
        if not meme_match(c["nom"], match):
            continue
        if c["date"] is not None:
            if c["date"] == date:
                return c
        elif date is None or c["jour"] <= date <= c["jour"] + dt.timedelta(days=FENETRE):
            return c
    return None


def norm(s):
    return "".join(c for c in unicodedata.normalize("NFKD", str(s).lower()) if not unicodedata.combining(c))


def meme_match(a, b):
    """Deux noms d'adversaire désignent le même club : même premier mot, sans accent."""
    return bool(a) and bool(b) and norm(a).split()[0] == norm(b).split()[0]


def montant(n):
    return f"{int(n):,}".replace(",", " ")


def propre(s):
    """Texte sur une ligne, sans coupure : une ligne longue est repliée à l'affichage par plier()."""
    return str(s).replace("|", "/").replace("\n", " ")


def plier(texte, largeur=100):
    """Replie chaque ligne sur plusieurs lignes d'affichage (suite en retrait) ; un montant « 150 000 » ne se coupe pas."""
    sortie = []
    for l in texte.splitlines():
        l = re.sub(r"(?<=\d) (?=\d{3}\b)", " ", l)
        morceaux = textwrap.wrap(l, largeur, subsequent_indent="    ", break_long_words=False, break_on_hyphens=False)
        sortie += [m.replace(" ", " ") for m in morceaux] or [""]
    return "\n".join(sortie)


def jour_fr(d):
    return f"{src.JOURS[d.weekday()]} {d:%d/%m}"


def vrai(v):
    return str(v).lower() in ("t", "true", "1", "vrai", "oui")


def regrouper(reglages):
    """[('Agress. 1','Dang'), ('Agress. 1','Albano'), ('Tir 1','Albano')] -> « Agress. 1 : Dang, Albano ; Tir 1 : Albano »."""
    par = {}
    for r, nom in reglages:
        par.setdefault(r, []).append(nom)
    return " ; ".join(f"{r} : {', '.join(n)}" for r, n in par.items())


def enchere_terminee(c, fin, donnees, erreurs, maintenant=None):
    """Ligne d'une décision d'achat dont l'enchère est finie : résultat lu dans silver.bv_transfers (PB7), jamais écrit."""
    titre = f"Enchère sur {c['nom']} ({c['poste']}) terminée le {fin:%d/%m}"
    m = manque(donnees, erreurs, "transferts_recents", "Historique global des transferts")
    if m:
        return f"{titre} : {m}"
    trouves = []
    for r in lignes_de(donnees, "transferts_recents"):
        if norm(c["nom"]) in norm(r["name"]):
            quand = dt.datetime.fromisoformat(str(r["settled_at"])[:19])
            if quand >= fin - dt.timedelta(days=1):
                trouves.append((abs((quand - fin).total_seconds()), r))
    if not trouves:
        return f"{titre} : " + conclusion_vide("résultat lu dans silver.bv_transfers : aucune ligne (export Historique global des transferts)",
                                               donnees, HISTORIQUE_GLOBAL, maintenant)
    r = min(trouves, key=lambda x: x[0])[1]
    verdict = "acheté" if vrai(r["achete"]) else f"non acheté, parti à {r['to_team']}"
    return f"{titre} : {verdict} (résultat lu dans silver.bv_transfers)"


def en_date(v):
    return v if isinstance(v, dt.date) and not isinstance(v, dt.datetime) else dt.date.fromisoformat(str(v)[:10])


def verrou_calendrier(donnees, date, match):
    """Verrou (heure de Paris) du match `match` le `date` d'après core.fixture.scheduled_at (étape 5c, J5) ;
    None si le calendrier n'a pas d'heure pour ce match : l'appelant garde alors l'heure du brief."""
    if not date:
        return None
    for r in lignes_de(donnees, "calendrier"):
        if en_date(r["day"]) == date and meme_match(r["opponent"], match):
            v = r.get("verrou_paris") or r.get("coup_envoi_paris")
            if v:
                return v if isinstance(v, dt.datetime) else dt.datetime.fromisoformat(str(v)[:19])
    return None


def en_heure(v):
    return v if isinstance(v, dt.datetime) else dt.datetime.fromisoformat(str(v)[:19])


def recaler(donnees, d, h, category, action):
    """H6 : ligne d'agenda de ligue à heure écrite -> (limite, action) recalées sur le coup d'envoi du match de ligue
    du jour `d` (core.fixture) + decalage_min de core.agenda_rule ; coup d'envoi inconnu ou règle sans décalage :
    (None, action), l'appelant garde l'heure écrite."""
    regles = lignes_de(donnees, "regles_agenda")
    ce = next((r["coup_envoi_paris"] for r in lignes_de(donnees, "calendrier")
               if r["competition_kind"] == "ligue" and en_date(r["day"]) == d and r.get("coup_envoi_paris")), None)
    if not regles or ce is None or not any(r["heure"] == h and r["category"] == category for r in regles):
        return None, action
    nouvelles = {r["heure"]: en_heure(ce) + dt.timedelta(minutes=int(r["decalage_min"])) for r in regles}
    texte = re.sub(r"\b\d{2}:\d{2}\b", lambda m: f"{nouvelles[m.group(0)]:%H:%M}" if m.group(0) in nouvelles else m.group(0), action)
    return nouvelles[h], texte


def prochain_amical(donnees, jour, maintenant):
    """H3 : premier amical d'aujourd'hui ou de demain dans core.fixture dont le verrou n'est pas passé :
    {'match', 'date', 'limite'} ; None sinon."""
    for r in lignes_de(donnees, "calendrier"):
        d = en_date(r["day"])
        v = r.get("verrou_paris") or r.get("coup_envoi_paris")
        if r["competition_kind"] == "amical" and d in (jour, jour + dt.timedelta(days=1)) and v and en_heure(v) >= maintenant:
            return {"match": r["opponent"], "date": d, "limite": en_heure(v)}
    return None


LIBELLES = {"passing": "Passes", "defense": "Défense", "ball_handling": "Dribble", "rebounding": "Rebond",
            "two_point": "2 points", "three_point": "3 points", "athleticism": "Athlétisme", "stamina": "Endurance"}


def date_du_brief(fichier):
    """Date (AAAA-MM-JJ du nom de fichier) d'un brief `briefs/AAAA-MM-JJ-tactique.md` ; None si illisible."""
    m = re.search(r"(\d{4}-\d{2}-\d{2})-tactique", str(fichier))
    return dt.date.fromisoformat(m.group(1)) if m else None


def brief_du_match(S, kind, adversaire, jour_match):
    """Brief tactique de ligue ou de coupe lu par lire_tactique pour ce match (même adversaire, même jour) ; None sinon."""
    return next((t for t in S.get("tactique", []) if t["type"] != "amical" and t["date"] == jour_match
                 and meme_match(t["match"], adversaire)), None)


def lignes_composition(donnees, S, jour, maintenant, ajoute):
    """5j, Y2 et Y3 : par match de ligue ou de coupe des 3 prochains jours, d'après les captures de l'aperçu en base.
    Y2 : aperçu en base et aucun brief daté du jour de la capture ou après -> « générer la fiche » (limite = verrou) ;
    aperçu absent : rien ici (la ligne d'export existante reste). Y3 : verrou dans moins de 24 h et dernier aperçu de plus de 24 h
    -> « Réexporte l'aperçu » (ligue) ; deux captures ou plus dont la composition adverse diffère -> « composition adverse
    changée » avec les noms entrés et sortis, sauf si un brief postérieur à la dernière capture en tient déjà compte.
    Vue absente (anciens jeux de données) : rien."""
    if "apercus_matchs" not in donnees or donnees["apercus_matchs"] in (None, "rejeu"):
        return
    matchs = {}
    for r in lignes_de(donnees, "apercus_matchs"):
        m = matchs.setdefault(r["fixture_id"], {"kind": r["competition_kind"], "manche": r.get("round_no"), "jour": _jour(r["day"]),
                                                "adv": r["opponent"], "captures": []})
        if r.get("capture_paris"):
            m["captures"].append((en_heure(r["capture_paris"]), set(filter(None, str(r.get("adverse") or "").split(",")))))
    for m in matchs.values():
        limite = verrou_calendrier(donnees, m["jour"], m["adv"])
        if m["jour"] < jour or (limite is not None and limite < maintenant) or not m["captures"]:
            continue  # match passé, verrou passé (PB9) ou aperçu absent : l'export existant reste
        m["captures"].sort(key=lambda c: c[0])
        derniere, effectif = m["captures"][-1]
        brief = brief_du_match(S, m["kind"], m["adv"], m["jour"])
        date_b = date_du_brief(brief["fichier"]) if brief else None
        couvert = date_b is not None and date_b >= derniere.date()
        titre = (f"{'J' + str(m['manche']) if m['manche'] else 'ligue'} contre {m['adv']}" if m["kind"] == "ligue"
                 else f"coupe contre {m['adv']}")
        source = "silver.bv_fixture_api, core.fixture"
        if len(m["captures"]) >= 2 and m["captures"][-2][1] != effectif and not couvert:
            avant = m["captures"][-2][1]
            ajoute(limite, 1, f"Composition {titre} : composition adverse changée : régénère la fiche : {_cmd_fiche(m['kind'], m['adv'], m['jour'])}",
                   f"entrés : {', '.join(sorted(effectif - avant)) or 'aucun'} ; sortis : {', '.join(sorted(avant - effectif)) or 'aucun'} "
                   f"(aperçus du {m['captures'][-2][0]:%d/%m %H:%M} et du {derniere:%d/%m %H:%M})", source)
        elif not couvert:
            ajoute(limite, 1, f"Composition {titre} : génère la fiche (aperçu du {derniere:%d/%m} en base) : {_cmd_fiche(m['kind'], m['adv'], m['jour'])}",
                   "aucun brief tactique daté de cet aperçu ou après" + (f" ; dernier brief du {date_b:%d/%m}" if date_b else ""), source)


def ecarts_entrainement(saisie, fiche):
    """N2 (étape 5h) : écarts entre l'entraînement saisi (gold.bv_saisie_entrainement) et la fiche de l'agent
    (joueur, focus attendu), dans l'ordre de l'écran ; « indifférent » n'est pas contrôlé ; joueur hors fiche signalé."""
    res = []
    for r in sorted(saisie, key=lambda r: int(r["ordre"])):
        attendu = fiche["joueurs"].get(r["nom"])
        if attendu is None:
            res.append(f"{r['nom']} : absent de la fiche")
            continue
        for rang, att, sai in (("principale", attendu[0], r["principale"]), ("secondaire", attendu[1], r["secondaire"])):
            if att is not None and att != sai:
                res.append(f"{r['nom']} : {rang} {LIBELLES.get(att, att)} (saisi {LIBELLES.get(sai, sai)})")
    return res


def ligne_entrainement(donnees, S, jour, maintenant):
    """N2 : (limite, action, détail, source) le jour de fin de cycle (règle entrainement_sam), seulement s'il y a des
    écarts ou s'il manque la fiche ou l'export ; None sinon (zéro écart = zéro ligne)."""
    regle = lignes_de(donnees, "regle_entrainement")
    if not regle or jour.isoweekday() != int(regle[0]["isodow"]):
        return None
    limite = dt.datetime.combine(jour, dt.time.fromisoformat(regle[0]["heure"]))
    if limite < maintenant:
        return None
    titre = f"Entraînement (fin du cycle {jour_fr(jour)} {regle[0]['heure']})"
    fiche, saisie = S.get("fiche_entrainement"), lignes_de(donnees, "gold.bv_saisie_entrainement")
    if fiche is None:
        return limite, f"{titre} : il me manque la fiche de l'agent Entraînement", "relance l'agent entraînement", \
            "gold.bv_saisie_entrainement"
    if not saisie:
        return limite, f"{titre} : il me manque l'export Entraînement", "exporte la page Entraînement", fiche["fichier"]
    e = ecarts_entrainement(saisie, fiche)
    if not e:
        return None
    return limite, f"{titre} : corrige {len(e)} écart{'s' if len(e) > 1 else ''} à l'écran", \
        " ; ".join(e) + f" ; fiche du {fiche['date']:%d/%m}", f"gold.bv_saisie_entrainement, {fiche['fichier']}"


def lignes_fatigue(donnees):
    """N3 : {(kind, date, adversaire): [lignes]} de gold.bv_fatigue_avant_match (dépassements, et tout match à écran non sauvegardé)."""
    res = {}
    for r in lignes_de(donnees, "fatigue_avant_match"):
        res.setdefault((r["kind"], _jour(r["match_day"]), r["opponent"]), []).append(r)
    return res


def _jour(v):
    return v if isinstance(v, dt.date) else dt.date.fromisoformat(str(v)[:10])


def conforme(regle, r):
    """M3 : le réglage joué `r` (ligne de gold.bv_amical_reglage) respecte la règle `joue` du niveau ; règle vide : oui."""
    for k, v in (regle or {}).items():
        if k == "agress_cran" and r.get("agress_cran") != v:
            return False
        if k == "tir_cran4_min" and (r.get("tir_cran4_joueurs") or 0) < v:
            return False
        if k == "primary_quarts_min" and (r.get("primary_quarts") or 0) < v:
            return False
    return True


def verifier(experiences, joues, exclus=(), debuts=None):
    """M3-M4 : {id: {'verifies', 'attente', 'ecarts'}} pour les faits déclarés (hors `exclus`).
    Match d'un fait : celui de sa clé, sinon le premier amical joué le jour du registre ou le lendemain.
    Vérifié = match exporté dont le réglage joué respecte `joue` ; écart = réglage différent ; attente = match non
    exporté ou pas encore joué. Un amical joué avant `debut` ne compte pas (M4) ; un match compte une fois.
    02/12 : un fait ne compte qu'après la fin de l'expérience précédente ; `debuts` (dict fourni) reçoit, par expérience
    ouverte, (borne, stricte) : amical compté si jour > borne (stricte) ou ≥ borne ; absente = expérience pas encore ouverte."""
    debuts = {} if debuts is None else debuts
    res = {e["id"]: {"verifies": 0, "attente": 0, "ecarts": []} for e in (experiences or {}).get("file", [])}
    if not experiences:
        return res
    debut = experiences.get("debut")
    lignes = sorted(({**r, "jour": _jour(r["match_day"])} for r in joues or []), key=lambda r: r["jour"])
    # 02/12 (règle de l'utilisateur) : un fait ne compte qu'après la fin de l'expérience précédente (jour de son dernier amical
    # vérifié requis) ; tant qu'elle n'est pas terminée, les faits des suivantes ne comptent pas (E5 écrit pendant E1).
    depuis, strict, ouverte = debut, False, True
    for e in experiences["file"]:
        if not ouverte:
            continue  # expérience précédente non terminée
        ouverte = False
        dates = []
        vus = set()
        for f in experiences["faits"]:
            if f in exclus or f["id"] != e["id"]:
                continue
            c = f["cle"]
            if c:
                r = next((r for r in lignes if cle_match([c], r["opponent"], r["jour"])), None)
                quand = c["date"] or f["jour"]
            else:
                r = next((r for r in lignes if f["jour"] <= r["jour"] <= f["jour"] + dt.timedelta(days=1)), None)
                quand = f["jour"]
            j = r["jour"] if r else quand
            if depuis and (j <= depuis if strict else j < depuis):
                continue  # M4 : amical d'avant le test ; 02/12 : amical d'avant la fin de l'expérience précédente
            if r is None:
                res[e["id"]]["attente"] += 1
                continue
            if r["fixture_id"] in vus:
                continue
            vus.add(r["fixture_id"])
            if conforme((e.get("joue") or {}).get(f["niveau"]), r):
                res[e["id"]]["verifies"] += 1
                dates.append(r["jour"])
            else:
                res[e["id"]]["ecarts"].append(f"{r['opponent']} {r['jour']:%d/%m}")
        debuts[e["id"]] = (depuis, strict)
        n = int(e.get("amicaux_vises") or 0)
        if len(dates) >= n:
            ouverte = True
            if n:
                depuis, strict = sorted(dates)[n - 1], True
    return res


def _pluriel(n, mot):
    return f"{n} {mot}" + ("s" if n > 1 else "")


def texte_avancement(e, v):
    """M3 : « E1 : 1 vérifié sur 4, 1 déclaré non vérifié (match à exporter) », écarts signalés."""
    t = f"{e['id']} : {_pluriel(v['verifies'], 'vérifié')} sur {e['amicaux_vises']}"
    if v["attente"]:
        t += f", {v['attente']} déclaré{'s' if v['attente'] > 1 else ''} non vérifié{'s' if v['attente'] > 1 else ''}" \
             " (match à exporter)"
    if v["ecarts"]:
        t += f", réglage joué ≠ réglage du test ({', '.join(v['ecarts'])})"
    return t


def faits_ici(experiences, amical):
    return [f for f in experiences["faits"] if f["cle"] and cle_match([f["cle"]], amical["match"], amical["date"])]


def ecart_fait(f, e, joues):
    """18/11 : vrai si l'amical du fait est joué avec un réglage différent du niveau déclaré (écart : n'avance pas l'alternance)."""
    lignes = [{**r, "jour": _jour(r["match_day"])} for r in joues or []]
    if f["cle"]:
        r = next((r for r in lignes if cle_match([f["cle"]], r["opponent"], r["jour"])), None)
    else:
        r = next((r for r in lignes if f["jour"] <= r["jour"] <= f["jour"] + dt.timedelta(days=1)), None)
    return r is not None and not conforme((e.get("joue") or {}).get(f["niveau"]), r)


def test_en_cours(experiences, amical, joues=()):
    """H1-H2 : (expérience, niveau, déjà saisi) du test à jouer sur `amical`, None si aucune expérience en cours (H4).
    Les expériences passent dans l'ordre du fichier ; un fait dont la clé désigne cet amical ne le fait pas avancer :
    il dit l'amical saisi à ce niveau. M3 (5g) : la suivante démarre quand la précédente a `amicaux_vises` amicaux
    vérifiés (réglage joué conforme dans `joues`) ; le niveau suit les vérifiés et les déclarés en attente, pas les écarts."""
    if not experiences or not amical or experiences.get("tests_en_pause"):  # 28/12 : file fermée, réglages de ligue
        return None
    ici = faits_ici(experiences, amical)
    # 15/12 (point 1, règle N_MAX_A_JOUER) : expérience et niveau = experiences_deduites.choix (compteur corrigé : réglage joué en
    # base, version du moteur de cet amical, amicaux joués AVANT lui), seule fonction de décision ; une expérience non concluable
    # par amicaux (n requis restant > N_MAX_A_JOUER) n'est jamais proposée, même déclarée saisie au registre.
    avant = [r for r in joues or [] if _jour(r["match_day"]) < amical["date"]]
    ch = xd.choix(avant, experiences, amical["date"])
    par_id = {e["id"]: e for e in experiences["file"]}
    for f in ici:
        if f["id"] in par_id and ch["statuts"][f["id"]]["statut"] == "a_jouer":
            return par_id[f["id"]], f["niveau"], True
    if ch["propose"] is None:
        return None
    return par_id[ch["propose"][0]], ch["propose"][1], False


def texte_test(e, niveau):
    nom = f"test {e['id']}" + (f" niveau {niveau}" if len(e["niveaux"]) > 1 else "")
    return f"{nom} : {e['niveaux'].get(niveau, niveau)}"


def alertes_match(donnees, erreurs, fait, cles, jour, A, exports, ajoute):
    """A1 : dernier match -> ligne « Analyse : … » ; ligue ou coupe jouée non exportée -> ligne Exports, sans doublon.
    Source absente du jeu de données (anciens tests) : rien ; illisible : « il me manque »."""
    if "alertes_match" not in donnees:
        return
    m = manque(donnees, erreurs, "alertes_match", "page du dernier match")
    if m:
        ajoute(None, 3, m)
        return
    for r in lignes_de(donnees, "alertes_match"):
        texte = propre(r["alerte"])
        if r["rule_id"] == "dernier_match":
            # phase 0 : la règle lit core.fixture (calendrier), pas la page du match exportée (« Dernier match exporté : … Opper Cards »
            # du 10/11 absent de silver.bv_matches) ; libellé faux et sans action. L'état de la dernière défaite officielle est au bloc 7.
            continue
        elif r["rule_id"] in ("ligue_sans_resultat", "coupe_sans_resultat"):
            if r["rule_id"] == "ligue_sans_resultat" and (any(e.startswith("Match de ligue : box") for e in exports)
                                                         or declare(fait, cles, jour, "Match de ligue : box")):
                continue  # l'écran box du match de ligue est déjà demandé ou déclaré fait
            if texte not in exports:
                exports.append(texte)


FENETRE_EFFECTIF = dt.timedelta(hours=48)  # 09/12, consigne de l'utilisateur : effectif adverse demandé pour un match des 48 h


def effectifs_attendus(donnees, clubs_vieux, maintenant):
    """[(club, match, nom de porte)] : clubs dont l'effectif a plus de 7 jours, adversaires d'un match non joué des 48 h
    (gold.bv_etat_match) dont la porte de fraîcheur (fraicheur.verifier) est fermée. Les autres ne sont pas des exports."""
    import fraicheur
    fermees = fraicheur.portes_fermees(fraicheur.verifier(donnees, maintenant))
    fin, out = maintenant + FENETRE_EFFECTIF, []
    for x in clubs_vieux:
        for m in lignes_de(donnees, "etat_match"):
            ce = fraicheur._dt(m.get("coup_envoi_paris"))
            dans = (maintenant <= ce <= fin) if ce else (maintenant.date() <= en_date(m["day"]) <= fin.date())
            porte = fraicheur.porte_agent("tactique", m.get("competition_kind"))
            if (not m.get("played") and dans and porte in fermees
                    and norm(str(m.get("opponent") or "")) in (norm(str(x["libelle"] or "")), norm(str(x["ref"])))):
                out.append((x, m, fraicheur.NOMS.get(porte, porte)))
                break
    return out


def defaite_officielle(donnees, erreurs, brief_analyste, ajoute):
    """A2 (arbitrage 15) : dernier match de ligue ou de coupe joué perdu, plus récent que le dernier brief analyste
    -> une ligne « Analyse : lance l'agent analyste » ; série de `gold.match_objective` (règle serie) dite en clair.
    Amicaux exclus par la requête. Source absente du jeu de données : rien."""
    if "dernier_officiel" not in donnees:
        return
    m = manque(donnees, erreurs, "dernier_officiel", "page du dernier match")
    if m:
        ajoute(None, 2, m)
        return
    o = lignes_de(donnees, "dernier_officiel")
    if not o or str(o[0]["my_result"]) != "L":
        return
    d = en_date(o[0]["day"])
    if brief_analyste is not None and brief_analyste >= d:
        return  # défaite déjà analysée
    serie = [r for r in lignes_de(donnees, "objectifs") if r["rule_id"] == "serie"]
    quoi = (f"{serie[0]['defaites_d_affilee']} défaites d'affilée en ligue ou coupe" if serie
            else f"défaite de {o[0]['competition_kind']}")
    vu = f"dernier brief analyste du {brief_analyste:%d/%m}" if brief_analyste else "aucun brief analyste"
    ajoute(None, 2, "Analyse : lance l'agent analyste",
           f"{quoi} (dernière : {o[0]['opponent']}, {d:%d/%m}, {o[0]['competition_kind']}) ; {vu}",
           "core.fixture" + (", gold.match_objective" if serie else ""))


REGLES_JEUNES = ("titre", "titre_former", "rien", "rien_former")  # core.objective_rule : titre acquis, rien à jouer


def minutes_jeunes(donnees, erreurs, ajoute, garder):
    """A3 : titre acquis ou rien à jouer (règle de gold.match_objective, pas l'objectif seul : `tester` sort aussi de la
    règle amical) -> ligne Composition « minutes aux jeunes » ; sinon demi-ligne « Garder ». Source absente : rien."""
    if "objectifs" not in donnees:
        return
    m = manque(donnees, erreurs, "objectifs", "Classement")
    if m:
        ajoute(None, 3, m)
        return
    r = next((r for r in lignes_de(donnees, "objectifs") if r["rule_id"] in REGLES_JEUNES), None)
    if r is None:
        garder.append("effectif, jeunes : ni titre acquis ni rien à jouer sur les 7 prochains jours (gold.match_objective)")
        return
    ajoute(None, 2, f"Composition : minutes aux jeunes, {r['competition_kind']} contre {r['opponent']} ({jour_fr(en_date(r['day']))})",
           propre(r["raison"]), "gold.match_objective")


def _ecart(a, b, fmt):
    if a is None:
        return "illisible"
    if b is None:
        return f"{fmt(a)} (± : semaine d'avant illisible)"
    d = float(a) - float(b)
    return f"{fmt(a)} ({'+' if d >= 0 else '−'}{fmt(abs(d))})"


def _rang(a, b):
    """Rang avec places gagnées (▲) ou perdues (▼) par rapport au lundi d'avant, jamais en +1 / −1 (règle de l'utilisateur, 18/11)."""
    if a is None:
        return "illisible"
    if b is None:
        return f"{int(a)} (semaine d'avant illisible)"
    d = int(b) - int(a)
    if d == 0:
        return f"{int(a)} (= stable)"
    n = abs(d)
    return f"{int(a)} ({'▲' if d > 0 else '▼'} {n} place{'s' if n > 1 else ''} {'gagnée' if d > 0 else 'perdue'}{'s' if n > 1 else ''})"


def ligne_mesure(donnees, erreurs, jour, ajoute):
    """18/11 : le lundi seulement, « Mesure de la semaine : rang X (±), force moyenne Y (±), trésorerie Z (±) », variation par
    rapport au lundi d'avant (MESURE_SQL). Une valeur illisible est dite illisible, jamais remplacée."""
    if jour.isoweekday() != 1 or "mesure_semaine" not in donnees:
        return
    m = manque(donnees, erreurs, "mesure_semaine", "Classement, Équipe, Finances")
    if m:
        ajoute(None, 3, m)
        return
    r = sorted(lignes_de(donnees, "mesure_semaine"), key=lambda x: str(x["lundi"]), reverse=True)
    if not r:
        return
    c, p = r[0], (r[1] if len(r) > 1 else {})
    force = (lambda v: f"{float(v):.1f}".replace(".", ",")) if c.get("n") == 7 else None
    ajoute(None, 3, f"Mesure de la semaine : rang {_rang(c.get('rank'), p.get('rank'))}, "
                    f"force moyenne {_ecart(c.get('force_moy'), p.get('force_moy'), force) if force else 'illisible (moins de 7 joueurs lus)'}, "
                    f"trésorerie capacite_invest {_ecart(c.get('capacite_invest'), p.get('capacite_invest'), montant)} "
                    f"/ solde {_ecart(c.get('solde'), p.get('solde'), montant)}",
           f"captures : classement {c.get('rang_capture')}, joueurs {c.get('force_capture')}, finances {c.get('fin_capture')}",
           "docs/mesures/gain-hebdomadaire.md")


def solde_projete(donnees, erreurs, fh, ajoute):
    """A4 : ligne Finances si le solde projeté de fin de saison est négatif ou inférieur à une semaine de masse salariale
    (`weekly_salaries` de gold.bv_finance_health, aucun seuil écrit à la main), avec la cause. Source absente : rien."""
    if "gold.bv_finance_projection" not in donnees:
        return
    m = manque(donnees, erreurs, "gold.bv_finance_projection", "Finances")
    if m:
        ajoute(None, 3, m)
        return
    p = next(iter(lignes_de(donnees, "gold.bv_finance_projection")), None)
    if p is None or p.get("balance_end_projected") is None or fh.get("weekly_salaries") is None:
        return
    fin, semaine = float(p["balance_end_projected"]), float(fh["weekly_salaries"])
    if fin >= 0 and fin >= semaine:
        return
    recettes = float(p["tickets_left"] or 0) + float(p["sponsor_left"] or 0)
    charge = max((("salaires", fh.get("weekly_salaries")), ("personnel", fh.get("weekly_personnel")),
                  ("académie", fh.get("weekly_academy"))), key=lambda x: float(x[1] or 0))
    ajoute(None, 1, f"Finances : solde projeté au {str(p['season_end'])[8:10]}/{str(p['season_end'])[5:7]} de {montant(fin)}, "
                    f"sous une semaine de salaires ({montant(semaine)})",
           f"cause : charges restantes {montant(p['costs_left'] or 0)} contre recettes restantes {montant(recettes)} ; "
           f"plus grosse charge : {charge[0]} ({montant(charge[1] or 0)} par semaine)",
           "gold.bv_finance_projection, gold.bv_finance_health")


RESERVE_AVANT, RESERVE_CHANGEE = 2, (dt.date(2026, 12, 2), dt.date(2026, 12, 8))  # règle de l'utilisateur du 02/12


def ligne_capacite(donnees, jour, ajoute):
    """02/12 : la réserve passe de 2 à 1 semaine de charges (core.game_params.reserve_periodes). Pendant la semaine du
    changement, une ligne 🟩 donne la capacité d'investissement et celle qu'aurait donnée l'ancienne règle. Charges inconnues : rien."""
    if not RESERVE_CHANGEE[0] <= jour <= RESERVE_CHANGEE[1]:
        return
    f = next(iter(lignes_de(donnees, "gold.finance_health")), None)
    if not f or any(f.get(k) in (None, "") for k in ("capacite_invest", "charges_periode", "reserve_periodes")):
        return
    cap, charges, k = float(f["capacite_invest"]), float(f["charges_periode"]), float(f["reserve_periodes"])
    ajoute(None, 3, f"Finances : capacité d'investissement {montant(cap)} ({montant(k)} semaine de charges gardée), "
                    f"{montant(cap - (RESERVE_AVANT - k) * charges)} avec 2 semaines (règle d'avant le 02/12)",
           f"solde − {montant(k)} × charges de la semaine ({montant(charges)})", "gold.finance_health")


DISPONIBLES_APRES_VENTE = 9  # L3 (étape 5f, règle de l'utilisateur) : joueurs disponibles qui doivent rester après une vente


CASE_FIABLE_N = 5  # ventes minimum d'une case de prix (âge × palier de note) pour s'y fier


def tranche_age(age) -> str:
    a = int(float(age))
    return "≤21" if a <= 21 else "22-25" if a <= 25 else "26-29" if a <= 29 else "30+"


def palier_note(ps):
    # 22/12 : joueur sans compétences en base (note vide) : aucun palier, donc aucune case de prix
    return None if ps in (None, "") else int(float(ps) // 5 * 5)


def prix_attendu(donnees, nom):
    """Médiane de la case de prix (palier de note × tranche d'âge) du joueur `nom` (gold.bv_sell_candidates, gold.bv_price_ref_ps) ;
    None si le joueur ou sa case est absent, ou si la case compte moins de CASE_FIABLE_N ventes."""
    j = next((r for r in lignes_de(donnees, "vendre") if r["name"] == nom), None)
    if j is None:
        return None
    case = next((r for r in lignes_de(donnees, "prix_cases")
                 if int(float(r["ps_band"])) == palier_note(j["ps"]) and r["age_band"] == tranche_age(j["age"])), None)
    if case is None or int(float(case["n"])) < CASE_FIABLE_N:
        return None
    return float(case["median"])


def lecteurs_page_amical(donnees, r, conseils=None):
    """09/12 (consigne de l'utilisateur, export Wrzos Zmigrod) : (besoin, lecteur) de la page d'un amical joué à qui manquent des
    parties (gold.bv_captures_manquantes). Seuls les quarts (period-box : box de période 0 et quarts) sont lus pour un amical :
    - par la porte de la fiche d'amical si c'est le dernier amical joué (fiche_amical_basketvibe.porte) → ("besoin", …) ;
    - par un conseil ouvert sur ce match (conseils.yaml : ses critères lisent gold.bv_match_player_lines, vide sans quarts) →
      ("optionnel", « jugement du conseil C-… ») ;
    sinon (None, None). Le play-by-play d'un amical n'est lu par rien (étude du Match Engine : périmètre « v4 ligue » ; la box
    de page (dom) n'est lue par aucune règle d'amical)."""
    if "quarts" not in str(r.get("manque") or ""):
        return None, None
    d = en_date(r["day"])
    # 18/12 (étape 2) : sans fiche d'amical automatique, aucune page d'amical n'est « besoin » (jamais obligatoire)
    if amical_auto.actif() and not any(x.get("competition_kind") == "amical" and vrai(x.get("played")) and en_date(x["day"]) > d
                                       for x in lignes_de(donnees, "etat_match")):
        return "besoin", "porte de la fiche d'amical : dernier amical joué (fiche_amical_basketvibe.porte)"
    if conseils is None:
        import conseils_basketvibe as cb
        try:
            conseils = cb.charger()
        except Exception:  # noqa: BLE001 - conseils.yaml illisible : le lecteur est inconnu, l'export reste optionnel
            return "optionnel", "conseils.yaml illisible : lecteur inconnu"
    ids = [c.get("id") for c in conseils or []
           if str(c.get("statut", "")).strip().lower().startswith("ouvert") and (c.get("match") or {}).get("competition") == "amical"
           and str((c.get("match") or {}).get("jour"))[:10] == d.isoformat()
           and norm(str((c.get("match") or {}).get("adversaire"))) == norm(str(r.get("libelle")))]
    if ids:
        return "optionnel", "sert au jugement du conseil " + ", ".join(ids) + " (gold.bv_match_player_lines, vide sans les quarts)"
    return None, None


def police_d_abord(nom, montant, police) -> bool:
    """17/11, règle 6 générale : le montant dépasse SEUIL_GROS_MONTANT et la trace de la police du jour (`police`) ne nomme pas `nom`."""
    from police import SEUIL_GROS_MONTANT
    return montant is not None and float(montant) > SEUIL_GROS_MONTANT["basketvibe"] and str(nom).lower() not in str(police).lower()


def _ventes_rotation(donnees, S) -> dict:
    """22/12 : vente d'après la rotation (vente_rotation.py) ; une erreur devient « non évalué », jamais un plan en échec."""
    import vente_rotation as vr
    try:
        return vr.depuis_donnees(donnees, S)
    except Exception as x:  # noqa: BLE001
        return {"inconnu": f"calcul en échec ({type(x).__name__})"}


def vendre_remplacable(donnees, ajoute, police=""):
    """L3 (étape 5f) : « Vendre X » si un joueur a au même poste un remplaçant d'écart de force (fit) au plus égal à la
    tolérance de core.game_params.vente_tolerance_force, n'est pas déjà en vente et laisse au moins 9 joueurs disponibles ;
    plusieurs candidats : le plus gros salaire. Tolérance absente ou aucun candidat : aucune ligne.
    17/11 (règle 6) : `police` = trace de l'agent police du jour (en minuscules) ; « ne pas vendre <nom> » retire le joueur."""
    tol = next((r["value"] for r in lignes_de(donnees, "tolerance_vente")), None)
    if tol in (None, ""):
        return
    tol = float(tol)
    ok = [r for r in lignes_de(donnees, "gold.bv_sell_replacement")
          if r.get("gap") is not None and r.get("weekly_salary") is not None and not vrai(r.get("on_transfer_list"))
          and float(r["gap"]) <= tol and f"ne pas vendre {str(r['name']).lower()}" not in police.lower()
          and int(r["available_players"]) - (1 if vrai(r.get("available")) else 0) >= DISPONIBLES_APRES_VENTE]
    # 09/12 : règle 14 (19/11) appliquée ici aussi : un 16-18 ans n'est vendu que si son test du marché est Low ou Decent
    # (Bourdon, 16 ans, Solid à 3 étoiles, proposé à la vente le 09/12) ; âge lu dans la requête « vendre », inconnu = règle non appliquée
    o = etat_jour.charger_offres()
    ages = {str(v["player_id"]): v.get("age") for v in lignes_de(donnees, "vendre") if v.get("player_id")}
    tests = {str(t["player_id"]): etat_jour.potentiel_marche(t) for t in lignes_de(donnees, "tests_marche") if t.get("player_id")}
    def jeune_protege(r):
        a = ages.get(str(r["player_id"])) if r.get("player_id") else None
        return a not in (None, "") and int(o["jeune_age_min"]) <= int(float(a)) <= int(o["jeune_age_max"]) \
            and tests.get(str(r.get("player_id"))) not in ("low", "decent")
    ok = [r for r in ok if not jeune_protege(r)]
    if not ok:
        return
    r = max(ok, key=lambda r: float(r["weekly_salary"]))
    fr = lambda x: str(round(float(x), 1)).replace(".", ",")
    if police_d_abord(r["name"], prix_attendu(donnees, r["name"]), police):  # règle 6 : aucune action avant la police
        # 09/12 (utilisateur) : la ligne dit aussi le remplaçant, l'écart contre la tolérance et l'économie par semaine
        ajoute(None, 2, f"Vendre {r['name']} : police d'abord : python pipelines/dossier.py basketvibe vente ; remplaçant "
                        f"{r['replacement_name']} au poste {r['best_slot']}, écart {fr(r['gap'])} (tolérance {fr(tol)}), "
                        f"économie {montant(r['weekly_salary'])} par semaine", "",
               "gold.bv_sell_replacement, gold.bv_price_ref_ps")
        return
    ajoute(None, 2, f"Vendre {r['name']} : économie {montant(r['weekly_salary'])} par semaine, remplaçant {r['replacement_name']} "
                    f"au poste {r['best_slot']}, écart {fr(r['gap'])}",
           f"force au poste {fr(r['fit_best'])} contre {fr(r['replacement_fit'])}, tolérance {fr(tol)} "
           f"(core.game_params.vente_tolerance_force)", "gold.bv_sell_replacement")


# Taille au recrutement à 16 ans par poste, en cm (skill basketvibe-academie, 07-croissance-et-bonus-homegrown.md, [M§5.2]) ;
# un junior de 17 ans a pu grandir de +4 cm au plus (même source) : borne haute + 4.
PLAGE_TAILLE = {"PG": (172, 187), "SG": (175, 190), "SF": (187, 202), "PF": (192, 202), "C": (200, 210)}
CROISSANCE_17_ANS = 4


def _fr1(x):
    return str(round(float(x), 1)).replace(".", ",")


def seuil_signature(cfg=None):
    """`academie_signature` de docs/attentes/jeux/basketvibe.yaml (seuil décidé par Claude le 18/11) ; défaut si illisible."""
    try:
        s = (cfg if cfg is not None else etat_jour.charger_config()).get("academie_signature") or {}
    except Exception:
        s = {}
    return {"potentiel": str(s.get("potentiel", "high")).lower(), "marge_haute": float(s.get("marge_haute", 5))}


def _json(v):
    """Objet JSON lu en base (dict, ou texte JSON selon le transport) ; None si illisible."""
    if isinstance(v, dict) or v is None:
        return v
    try:
        import json
        return json.loads(v)
    except (TypeError, ValueError):
        return None


def ps_fourchette_test(brackets, position, poids):
    """(bas, haut) du PS au poste d'un prospect testé : bornes `refined_skill_brackets` pondérées par gold.bv_ps_weight
    (même formule que ps_mid de gold.bv_academy_prospects). None si une compétence ou un poids manque. Règle du 18/11 appliquée par
    verdict_prospect : bas ≥ PS du plus faible de la rotation au poste ET haut ≥ PS du meilleur du poste − 5."""
    col = str(position or "").lower()
    w = {r["skill"]: r.get(col) for r in poids or []}
    if not isinstance(brackets, dict) or not w or any(v in (None, "") for v in w.values()):
        return None
    try:
        bas = sum(float(brackets[s]["min"]) * float(v) for s, v in w.items())
        haut = sum(float(brackets[s]["max"]) * float(v) for s, v in w.items())
    except (KeyError, TypeError, ValueError):
        return None
    return round(bas, 1), round(haut, 1)


def verdict_prospect(p, poste=None):
    """(verdict, bas, haut, test) d'un prospect d'académie : règle de l'utilisateur du 17/11 (voir `academie`). Partagé avec etat_jour.
    Seuil du 18/11 (décidé par Claude, contestable) pour « meilleures caractéristiques du poste » : sur la fourchette de PS du test
    (`ps_test_bas`, `ps_test_haut`), bas ≥ PS du joueur de ROTATION le plus faible au poste ET haut ≥ PS du meilleur du poste − marge_haute ;
    potentiel high seulement. `poste` = (ps_min, ps_max) des joueurs de rotation au poste (minutes en ligue > 0 sur les 4 derniers
    matchs, requête « ps_poste ») ; fourchette ou poste absent → « à juger » (mesure manquante, jamais rendu tel quel)."""
    pos, age, taille = p["position"], int(p["age"]), float(p["height_cm"])
    bas, haut = PLAGE_TAILLE[pos][0], PLAGE_TAILLE[pos][1] + (CROISSANCE_17_ANS if age >= 17 else 0)
    test = str(p.get("test_potentiel") or "").strip().lower()  # « high » / « decent » / « low » ; absent = test non lu
    # 30/11 : règle de l'utilisateur du 26/11 (docs/regles-utilisateur.md) — « on signe un joueur de l'académie surtout pour son
    # potentiel » : High et bonne taille = signer, jamais ignorer un High pour son PS actuel ; Solid (decent) = à juger sur ses
    # compétences. Le seuil de PS décidé par Claude le 18/11 est annulé (le PS du test est affiché, il ne décide plus).
    if not bas <= taille <= haut:
        verdict = "ignorer"
    elif not test:
        verdict = "tester"
    elif test == "high":
        verdict = "signer"
    elif test == "decent":  # 04/12 (utilisateur) : Decent (2 étoiles) = ne pas signer
        verdict = "ignorer"
    elif test == "solid":
        verdict = "à juger"
    else:
        verdict = "ignorer"
    return verdict, bas, haut, test


def juger_solid(p, tests, donnees):
    """01/01 (utilisateur « go », avis des amis « 3 étoiles » = peu de progression) : un Solid de l'académie ne se signe que s'il est
    exceptionnel (note du test, au milieu de la fourchette, au moins égale à celle de notre meilleur au poste) et qu'aucun test du rapport n'est
    High ; remplace la prospective du 21/12 pour les Solid. (verdict, raison) ; None si notre meilleur au poste est inconnu.
    Partagé par le plan et etat_jour (un seul verdict)."""
    t = tests.get(str(p.get("slot"))) or {}
    meilleur = next((float(r["ps_max"]) for r in lignes_de(donnees, "ps_poste") if r["position"] == p.get("position")), None)
    if meilleur is None:
        return None
    f = ps_fourchette_test(_json(t.get("brackets")), p.get("position"), lignes_de(donnees, "ps_poids"))
    note = (f[0] + f[1]) / 2 if f else None
    autre_high = any(etat_jour.potentiel_marche(x) == "high" for x in tests.values())
    raison = (f"test Solid (3 étoiles), note {_fr1(note) if note is not None else 'inconnue'}, notre meilleur au poste {_fr1(meilleur)} : "
              "signé seulement s'il est exceptionnel (au moins son égal)")
    return ("signer" if note is not None and note >= meilleur and not autre_high else "ignorer"), raison


def academie(donnees, erreurs, cles, maintenant, ajoute):
    """K3 : à l'arrivée d'un rapport du scout (moins de 7 jours, aucune clé `[clé=Académie]` au registre depuis), une ligne
    par prospect, même sous 100 % de jauge. Verdicts d'après la règle de l'utilisateur du 17/11 (seuils à valider) :
    « ignorer » = taille hors plage du poste seulement ; « tester » = taille correcte, test non lu ; « signer » = test lu
    High (8-10) et taille correcte. PS estimé (ps_mid), plus faible et meilleur du poste : affichés, ils ne décident pas.
    Le résultat d'un test n'est lisible dans aucune vue (champ `test_potentiel` absent) : jamais « signer » en production.
    L5 : la taille manque → UNE ligne pour tout le rapport.
    Vue absente ou rapport ancien : rien."""
    tests = {str(r["slot"]): r for r in lignes_de(donnees, "tests_academie") if r.get("teste") and r.get("potentiel")}  # 18/11
    poids = lignes_de(donnees, "ps_poids")
    import jeunes_d_abord as jd  # 04/12 : prospects dans la limite commune de tests
    decl = tests_declares_depuis(maintenant.date())  # 09/12 : « test académie : <nom> = … » de tous les registres jusqu'au jour
    jd.ETAT["academie"] = []
    pros = []
    for p in lignes_de(donnees, "prospects"):
        t = tests.get(str(p.get("slot")))
        f = ps_fourchette_test(_json(t.get("brackets")), p.get("position"), poids) if t else None
        pros.append(dict(p, test_potentiel=etat_jour.potentiel_marche(t) if t else (decl.get(str(p.get("name")).lower()) or p.get("test_potentiel")),
                         ps_test_bas=f[0] if f else p.get("ps_test_bas"), ps_test_haut=f[1] if f else p.get("ps_test_haut")))
    du_jour = bool(pros) and en_heure(pros[0]["rapport_paris"]).date() == maintenant.date()
    if maintenant.weekday() == JOUR_RAPPORT_ACADEMIE and not du_jour \
            and not any(norm(c["nom"]) == "academie" and c["jour"] >= maintenant.date() for c in cles):
        # phase 0 (jeudi 12/11) : le rapport du scout du jour appelle une décision, même avant son export
        ajoute(None, 2, f"Académie, rapport du jeudi {maintenant:%d/%m} : décision requise",
               "exporte la page Académie (nouveau rapport du scout du jeudi), puis tester, signer ou ignorer chaque prospect",
               "skill basketvibe-academie, references/01-cycle-hebdomadaire.md l. 2")
        return
    if not pros:
        return
    rapport = en_heure(pros[0]["rapport_paris"])
    if not (maintenant - dt.timedelta(days=FENETRE) < rapport <= maintenant):
        return
    if any(norm(c["nom"]) == "academie" and c["jour"] >= rapport.date() for c in cles):
        return
    # 02/12 (règle du 30/11, skill basketvibe-academie 01) : un seul prospect se signe par rapport ; s'il est déjà dans l'effectif,
    # le rapport est consommé et aucun autre prospect n'est proposé (même test que etat_jour._tests_academie).
    effectif = [str(r.get("name") or "").lower() for r in lignes_de(donnees, "fatigue_roster")]
    signes = [p["name"] for p in pros if p.get("name") and any(e.endswith(str(p["name"]).lower().split()[-1]) for e in effectif)]
    if signes:
        ajoute(None, 3, f"Académie, rapport du {rapport:%d/%m} : {', '.join(signes)} déjà signé, rapport consommé "
                        "(un seul prospect par rapport) : aucun autre à signer",
               "les autres prospects du rapport disparaissent à la signature", "gold.bv_academy_prospects, gold.bv_roster_now, skill basketvibe-academie 01")
        return
    postes = {r["position"]: (float(r["ps_min"]), float(r["ps_max"])) for r in lignes_de(donnees, "ps_poste")}
    n = len(pros)
    if any(p["position"] not in PLAGE_TAILLE or p.get("height_cm") in (None, "") for p in pros):
        ajoute(None, 3, f"Académie, rapport du {rapport:%d/%m} : {n} prospect{'s' if n > 1 else ''} ; taille inconnue",
               "vue à lire : gold.bv_academy_prospects (height_cm)", "gold.bv_academy_prospects")
        return
    for p in pros:
        pos, age, taille = p["position"], int(p["age"]), float(p["height_cm"])
        verdict, bas, haut, test = verdict_prospect(p, postes.get(pos))
        raison = {"tester": "taille correcte, test non lu", "signer": "test High, taille correcte", "à juger": "Solid : signer si compétences très bonnes"}.get(
            verdict, "taille hors plage" if not test else f"test {test.capitalize()}, ne pas signer")
        if verdict == "tester":  # 10/12 (utilisateur) : test de 25 000 perdu s'il ne vaut pas le coup (etat_jour.test_academie_rentable)
            ok, pas_rentable = etat_jour.test_academie_rentable(p, donnees)
            if not ok:
                verdict, raison = "ne pas tester", pas_rentable  # 21/12 : non testé = jamais « ignorer »
        if verdict == "à juger" and (solide := juger_solid(p, tests, donnees)):
            verdict, raison = solide
        jd.ETAT["academie"].append({"nom": p["name"], "poste": pos, "age": age, "verdict": verdict, "raison": raison,
                                    "tsp_max": float(p.get("tsp_max") or 0), "besoin": 100 - postes[pos][0] if pos in postes else 0.0})
        ps = f"{_fr1(p['ps_mid'])}" if p.get("ps_mid") not in (None, "") else "—"
        faible, meilleur = (_fr1(postes[pos][0]), _fr1(postes[pos][1])) if pos in postes else ("—", "—")
        tete = f"Académie, rapport du {rapport:%d/%m} : {p['name']} ({pos}, {age} ans, TSP {p['tsp_min']}-{p['tsp_max']})"
        ajoute(None, 2, f"{tete} : {verdict}",
               f"taille {int(taille)} cm (plage du poste {bas}-{haut}) ; test : "
               + (f"{test}" if test else "non lu (aucune vue ne porte le résultat d'un test)")
               + f" ; à titre d'information, sans décider : PS estimé {ps}, poste {pos} : plus faible {faible}, meilleur {meilleur}"
               " (seuils à valider)",
               "gold.bv_academy_prospects, gold.bv_roster_now, skill basketvibe-academie 07")


def boucle(donnees, refs, ajoute):
    """K4 : « n décisions à mesurer, m faits à relier » si n + m > 0 ; n = gold.decisions_a_evaluer, m = identifiants
    `[décision=<id>]` des registres des 7 derniers jours (relier_faits.lire_references) encore « proposed » en base.
    Lecture seule : les commandes qui écrivent sont citées, jamais lancées. Une source illisible compte 0."""
    import relier_faits
    a_mesurer = sum(int(r["n"]) for r in lignes_de(donnees, "a_evaluer"))
    ouvertes = {int(r["id"]): (r["status"], r["game"]) for r in lignes_de(donnees, "decisions_proposees")}
    a_relier = sum(1 for r in relier_faits.plan(refs or [], ouvertes, "basketvibe") if r["a_faire"])
    if a_mesurer + a_relier == 0:
        return
    pl = lambda n, s, p: f"{n} {s if n < 2 else p}"
    ajoute(None, 3, f"Boucle d'apprentissage : {pl(a_mesurer, 'décision à mesurer', 'décisions à mesurer')}, "
                    f"{pl(a_relier, 'fait à relier', 'faits à relier')}",
           "python -I pipelines/evaluer_decisions.py ; python -I pipelines/relier_faits.py basketvibe",
           "gold.decisions_a_evaluer, registres fait-<jour>.md")


def fiche_amical_a_jour(t, donnees, maintenant) -> bool:
    """18/12 (étape 2, G5) : le brief tactique-amical `t` est-il à jour ? Même règle que le plan court (plan_court._perimee, donc
    fiche_perimee.perimee) et brief pas plus vieux que SEUIL_VIEUX ; amical absent du calendrier : non."""
    import plan_court as pc
    m = next((x for x in pc.matchs_a_venir(donnees, maintenant) if x["kind"] == "amical" and x["jour"] == t["date"]
              and meme_match(x["adv"], t["match"])), None)
    return bool(m) and not t["vieux"] and pc._perimee(f"{pc.SORTIE.relative_to(pc.RACINE).as_posix()}/{t['fichier']}", m, donnees, maintenant) is None


def plan(donnees, erreurs, jour, maintenant, fait="", sources=None):
    """{'actions': [(limite|None, priorité 1-3, action, détail, source)], 'exports': [texte], 'garder': [texte],
    'infos': [texte]} ; infos = enchères terminées, une ligne chacune, rangées dans « Autres points »."""
    A, exports, garder, infos = [], [], [], []
    S = sources or {}
    restes = list(S.get("restes", []))
    cles = S.get("cles", [])

    def ajoute(limite, prio, action, detail="", source=""):
        A.append((limite, prio, action, detail, source))

    # 1. Matchs à venir : brief tactique du jour (verrou, tests), registre « reste à corriger »
    couverts = []
    # 1 bis (5d, H3) : test de la file d'expériences sur le prochain amical (aujourd'hui ou demain, core.fixture)
    am = prochain_amical(donnees, jour, maintenant)
    joues = lignes_de(donnees, "amical_reglage")
    test = test_en_cours(S.get("experiences"), am, joues) if amical_auto.actif() else None  # 18/12 : aucun test d'amical à saisir en pause
    # 15/12 (point 3) : décision du prochain amical (demain s'il n'y en a pas dans le calendrier lu) pour la ligne « Match Engine »
    # du plan court : experiences_deduites.choix, la même fonction que test_en_cours (amicaux joués avant lui)
    jour_am = am["date"] if am else jour + dt.timedelta(days=1)
    moteur = {"jour_amical": jour_am, "choix": xd.choix([r for r in joues if _jour(r["match_day"]) < jour_am],
                                                        S["experiences"], jour_am)} if S.get("experiences") else None
    apres = ""
    if test:
        e, niveau, _ = test
        apres = f"{texte_test(e, niveau)} (remplace l'agressivité du brief pour ce match)" if e["id"] == "E1" \
            else f"{texte_test(e, niveau)} (remplace ce réglage du brief pour ce match)"
        # 15/12 : ligne d'état = compteur corrigé (réglage joué en base, version des amicaux du jour), le même que la porte
        # matchengine (avancement.py) ; la balise du registre n'est plus qu'une annotation
        avance = xd.etats(joues, S.get("experiences"), jour)[e["id"]]["texte"]
        apres_exports = "après le match exporte : " + ", ".join(e.get("export_requis") or []) + " ; " + avance
    for t in S.get("tactique", []):
        cal = verrou_calendrier(donnees, t["date"], t["match"])
        verrou = f"{cal:%H:%M}" if cal else t["verrou"]  # scheduled_at de core.fixture d'abord, sinon l'heure du brief
        limite = cal or (dt.datetime.combine(t["date"], dt.time.fromisoformat(t["verrou"])) if t["date"] and t["verrou"] else None)
        reste = next((r for r in restes if meme_match(r["match"], t["match"])), None)
        if limite is not None and limite < maintenant:  # verrou passé : plus une action à faire maintenant (PB9)
            couverts.append(t["match"])
            if reste:
                restes.remove(reste)
            continue
        saisie = next((s for s in S.get("saisies", []) if s["date"] == t["date"] and meme_match(s["match"], t["match"])), None)
        quand = jour_fr(t["date"]) if t["date"] else "date inconnue"
        if t["type"] == "ligue":
            titre = f"Ligue {t['manche'] or ''} {'à' if t['lieu'] == 'extérieur' else 'contre'} {t['match']}".replace("  ", " ")
        elif t["type"] == "coupe":
            titre = f"Coupe contre {t['match']}"
        else:
            titre = f"Amical contre {t['match']}"
        if t["type"] == "amical" and not amical_auto.actif():  # 18/12 (étape 2, G5) : fiche d'amical déjà écrite = information, jamais une action
            if fiche_amical_a_jour(t, donnees, maintenant):
                infos.append(f"{titre} ({quand}) : fiche d'amical déjà écrite : saisie facultative ({t['fichier']})")
            continue
        if reste and reste["reglages"]:
            etat, prio = f"corrige à l'écran {len(reste['reglages'])} réglages ({regrouper(reste['reglages'])})", 1
        elif deja(fait, t["type"]) or saisie or cle_match(cles, t["match"], t["date"]):
            etat, prio = "", 1  # saisie déclarée faite (registre du jour ou d'un jour antérieur) : la ligne reste, pour l'heure limite et les conditions du test
        else:
            etat, prio = "saisis la tactique maintenant", 1
        detail = f"heure limite du verrou {verrou or 'inconnue'}"
        if t["type"] != "amical" and "apercus_matchs" in donnees:  # 5j, Y2 : brief existant et pas plus ancien que l'aperçu = saisie complète
            capt = [en_heure(r["capture_paris"]) for r in lignes_de(donnees, "apercus_matchs")
                    if r.get("capture_paris") and _jour(r["day"]) == t["date"] and meme_match(r["opponent"], t["match"])]
            db = date_du_brief(t["fichier"])
            if db and (not capt or db >= max(capt).date()):
                detail = f"Saisis la composition : python -I pipelines/composition.py \"{t['match']}\" ; " + detail
        if test and t["type"] == "amical" and t["date"] == am["date"] and meme_match(t["match"], am["match"]):
            detail = f"{apres} ; {detail} ; {apres_exports}"
            test = None  # ligne du test posée sur celle du brief
        if t["preuves"]:
            detail += " ; le test est perdu si : " + " ; ".join(propre(p.rstrip(".")) for p in t["preuves"])
        if t["vieux"]:
            detail += f" ; brief vieux de {t['age']} jours : régénère la fiche : {_cmd_fiche(t['type'], t['match'], t['date'])}"
        ajoute(limite, prio, f"{titre} ({quand})" + (f" : {etat}" if etat else ""), detail,
               t["fichier"] + (", " + reste["fichier"] if reste else ""))
        couverts.append(t["match"])
        if reste:
            restes.remove(reste)
    if test:  # amical sans brief du jour : la ligne vient de core.fixture et du fichier d'expériences
        e, niveau, saisi = test
        etat = f"{texte_test(e, niveau)} saisi" if saisi else f"saisis le {texte_test(e, niveau)}"
        ajoute(am["limite"], 1, f"Amical contre {am['match']} ({jour_fr(am['date'])}) : {etat}",
               f"heure limite du verrou {am['limite']:%H:%M} ; réglage du test à la place de celui du brief ; {apres_exports}",
               "docs/attentes/experiences-amicales-basketvibe.yaml, core.fixture")
        couverts.append(am["match"])
    for r in restes:  # reste à faire sans brief du jour
        limite = dt.datetime.combine(r["date"], dt.time.fromisoformat(r["heure"])) if r["date"] and r["heure"] else None
        couverts.append(r["match"])
        if limite is not None and limite < maintenant:  # verrou passé (PB9)
            continue
        ajoute(limite, 1, f"{r['match'] or 'Match'} : corrige à l'écran {len(r['reglages'])} réglages ({regrouper(r['reglages'])})",
               "", r["fichier"])

    lignes_composition(donnees, S, jour, maintenant, ajoute)  # 5j : Y2 et Y3

    # 1 ter (5h, N3) : fatigue projetée hors zone verte pour un joueur qui doit jouer : une ligne par match
    for (kind, d, adv), rs in lignes_fatigue(donnees).items():
        limite = verrou_calendrier(donnees, d, adv)
        if (limite is not None and limite < maintenant) or d < jour:
            continue
        # écran non sauvegardé (indicateur faux ; sans indicateur : écran par défaut, 48 min et agressivité 3 pour les 14) :
        # la fatigue projetée vient de réglages que le jeu n'utilisera pas, aucune ligne « Sors » (instantané du 12/11)
        sauve = [r.get("sauvegarde_match") for r in rs if r.get("sauvegarde_match") not in (None, "")]
        if (sauve and not any(vrai(x) for x in sauve)) or (not sauve and any(vrai(r.get("ecran_par_defaut")) for r in rs)):
            ajoute(limite, 2, f"{'Ligue' if kind == 'ligue' else 'Coupe'} contre {adv} ({jour_fr(d)}) : écran non sauvegardé, "
                              "fatigue projetée non calculée", "saisis et sauvegarde la tactique du match à l'écran",
                   "gold.bv_fatigue_avant_match (sauvegarde_match, ecran_par_defaut)")
            continue
        rs = [r for r in rs if vrai(r.get("depasse", True))]  # la requête lit aussi les joueurs sous la zone verte
        if not rs:
            continue
        noms = ", ".join(r["joueur"] for r in rs)
        detail = " ; ".join(f"{r['joueur']} {str(r['sat_fatigue']).replace('.', ',')} ({r['minutes']} min, agressivité "
                            f"{int(r['defense_tier']) + 1} à l'écran)" for r in rs)
        ajoute(limite, 2, f"Sors {noms} avant le match {'de ligue' if kind == 'ligue' else 'de coupe'} contre {adv} "
                          f"({jour_fr(d)})",
               f"fatigue projetée {detail} ; zone verte jusqu'à {rs[0]['zone_verte']}",
               "gold.bv_fatigue_avant_match, core.alert_rule")

    # 2. Enchères décidées : montant maximum, fin d'enchère, police avant l'enchère
    for c in S.get("cibles", []):
        pol = "police faite" if c["police"] else "police d'abord (aucune trace de police du jour)"
        fin = c["fin"]
        if fin is not None and fin <= maintenant:  # enchère finie : plus une action, le résultat se lit en base (PB7)
            infos.append(enchere_terminee(c, fin, donnees, erreurs, maintenant))
            continue
        detail = (f"fin {jour_fr(fin.date())} {fin:%H:%M}" if fin
                  else "fin d'enchère absente de la base : export Marché (enchères)")
        if police_d_abord(c["nom"], c["max"], S.get("police", "")):  # règle 6 : maximum non proposé avant la police sur ce joueur
            ajoute(fin, 1, f"Enchère sur {c['nom']} ({c['poste']}) : police d'abord : python pipelines/dossier.py basketvibe achat",
                   detail, "décision d'achat ouverte")
            continue
        ajoute(fin, 1, f"Enchère sur {c['nom']} ({c['poste']}) : maximum {montant(c['max'])}, {pol}", detail,
               "décision d'achat ouverte, " + ("dossier du jour" if c["dossier"] else "dossier absent : python pipelines/dossier.py basketvibe achat"))

    # 3. Conseils arrivant à échéance
    for c in S.get("conseils", []):
        ajoute(None, 3, ECHEANCE_CONSEIL.format(id=c["id"], jj=f"{c['echeance']:%d/%m}"), propre(c["conseil"]), "conseils.yaml")

    # 4. Agenda (aujourd'hui, et demain avant 10:00 après 18:00) : ce que les briefs ne couvrent pas déjà
    m = manque(donnees, erreurs, "gold.bv_agenda", "Équipe (aperçu, joueurs)")
    if m:
        ajoute(None, 2, m)
    if jour.isoweekday() == 7:  # R8 (étape 6a) : revue hebdomadaire du modèle, le dimanche seulement
        page = f"outputs/basketvibe/revue-hebdo-{jour.isoformat()}.md"
        ajoute(None, 3, f"Revue de la semaine : à lire ({page})",
               "" if S.get("revue_hebdo") else "page absente : python -I pipelines/revue_hebdo.py basketvibe",
               "pipelines/revue_hebdo.py")
    ligne_mesure(donnees, erreurs, jour, ajoute)  # 18/11 : mesure du gain réel, le lundi seulement
    ent = ligne_entrainement(donnees, S, jour, maintenant)  # N2 : contrôle de l'entraînement, remplace la ligne d'agenda
    if ent:
        ajoute(ent[0], 2, ent[1], ent[2], ent[3])
    for r in lignes_de(donnees, "gold.bv_agenda"):
        if ent and r["category"] == "entraînement":
            continue
        d = r["day"] if isinstance(r["day"], dt.date) else dt.date.fromisoformat(str(r["day"])[:10])
        h = heure(r["at_time"])
        cal, r["action"] = recaler(donnees, d, h, r["category"], r["action"])  # H6 : coup d'envoi + décalage
        h = f"{cal:%H:%M}" if cal else h
        if not (d == jour or (d == jour + dt.timedelta(days=1) and maintenant.hour >= 18 and h and h < "10:00")):
            continue
        if r["category"] in ("ligue", "amical") and any(norm(c).split()[0] in norm(r["action"]) for c in couverts if c):
            continue  # la ligne du brief est plus complète
        if r["category"] == "export" and d != jour:
            continue  # export d'après-match de demain : pas une action d'aujourd'hui
        if r["category"] == "amical" and not amical_auto.actif():
            continue  # 18/12 (étape 2, G5) : plus de preset ni de saisie d'amical demandés
        if r["category"] in ("ligue", "amical", "coupe") and h and dt.datetime.combine(d, dt.time.fromisoformat(h)) < maintenant:
            continue  # verrou de saisie passé (PB9)
        if declare(fait, cles, jour, r["category"]):
            continue
        ajoute(dt.datetime.combine(d, dt.time.fromisoformat(h)) if h else None, int(r["priority"]), r["action"], "", "gold.bv_agenda")

    # 4 bis. Brique collecte (migration 077) : fraîcheur de la collecte, matchs et clubs que la collecte n'a pas reçus.
    # Vue illisible : signalée par « vue illisible » (erreurs) ; absente des données (tests anciens) : aucune ligne.
    for r in lignes_de(donnees, "gold.derniere_capture")[:1]:
        infos.append(r["ligne"])
    for r in lignes_de(donnees, "gold.base_taille")[:1]:  # « Base : X Mo sur 500 (plan gratuit), croissance … »
        infos.append(r["ligne"])
    manquants = lignes_de(donnees, "gold.bv_captures_manquantes")
    for r in [x for x in manquants if x["kind"] == "match"][:5]:
        texte = f"Page du match contre {r['libelle']} ({en_date(r['day']):%d/%m}) : {r['manque']} manquent"
        if r.get("competition_kind") == "amical":  # 09/12 : la page d'un amical n'est un export que si quelque chose la lit
            besoin, lecteur = lecteurs_page_amical(donnees, r)
            if besoin is None:
                infos.append(f"{texte} — rien ne s'en sert aujourd'hui (info, aucun export)")
                continue
            texte += f" — {lecteur}" if besoin == "besoin" else f" — optionnel ({lecteur})"
        exports.append(texte)
    clubs_vieux = [x for x in manquants if x["kind"] == "club"]
    if clubs_vieux:  # 09/12 : jamais un export sans preuve du besoin (match des 48 h ET porte de fraîcheur fermée)
        attendus = effectifs_attendus(donnees, clubs_vieux, maintenant)
        for x, m, porte in attendus:
            exports.append(f"Effectif de {x['libelle'] or x['ref']} ({x['age_j']} j), adversaire du {en_date(m['day']):%d/%m} "
                           f"({m['competition_kind']}), porte « {porte} » fermée : page /c/{x['ref']}, onglet statistiques")
        reste = len(clubs_vieux) - len(attendus)
        if reste:
            infos.append(f"{reste} effectifs de clubs de plus de 7 jours, aucune fiche ne les attend" if reste > 1 else
                         "1 effectif de club de plus de 7 jours, aucune fiche ne l'attend")

    # 5. Exports en retard + aperçu + historique des transferts (ligne finale)
    m = manque(donnees, erreurs, "gold.bv_exports_state", "tous les écrans")
    if m:
        exports.append(m)
    etat = {r["ecran"]: r for r in lignes_de(donnees, "gold.bv_exports_state")}
    # Mes enchères : la page est vide (et jamais envoyée) sans enchère d'achat en cours ; fin inconnue = peut-être en cours (PB6)
    encheres_en_cours = any(c["fin"] is None or c["fin"] > maintenant for c in S.get("cibles", []))
    # Amicaux : liste et tactique du match ne servent que s'il y a un amical à l'agenda aujourd'hui ou demain (audit du 13/11)
    amical_proche = any(r["category"] == "amical" and jour <= en_date(r["day"]) <= jour + dt.timedelta(days=1)
                        for r in lignes_de(donnees, "gold.bv_agenda"))
    for r in etat.values():
        if r["ecran"] == "Mes enchères" and not encheres_en_cours:
            continue
        if r["ecran"] in ECRANS_AMICAL and (not amical_proche or not amical_auto.actif()):  # 18/12 : ni liste ni tactique d'amical sans fiche automatique
            continue
        if r["ecran"] == ECRAN_BOX_LIGUE:  # 28/12 (utilisateur) : jamais à l'âge seul ; seulement un match de ligue joué depuis la capture, nommé
            demande = box_ligue_demandee(donnees, r)
            if demande and not declare(fait, cles, jour, r["ecran"]):
                exports.append(demande)
            continue
        statut = str(r["statut"])
        if r["ecran"] == "Mes enchères" and statut.endswith("optionnel"):
            # R3 : « optionnel » vaut seulement sans enchère ouverte ; avec une enchère ouverte, page de plus de 24 h = à refaire
            statut = "🟧 à refaire" if r["age_h"] is None or r["age_h"] > 24 else "🟩 à jour"
        if not statut.endswith(("à jour", "optionnel")) and not declare(fait, cles, jour, r["ecran"]):
            exports.append(f"{r['ecran']} ({'jamais exporté' if r['age_h'] is None else str(int(r['age_h'])) + ' h'})")
    ligues = [r for r in lignes_de(donnees, "gold.bv_agenda") if r["category"] == "ligue"]
    apercus = {str(r["match_day"])[:10] for r in lignes_de(donnees, "apercus")}
    if donnees.get("apercus") is None:
        exports.append(manque(donnees, erreurs, "apercus", "Match de ligue : aperçu"))
    for r in ligues:
        d = str(r["day"])[:10]
        if jour <= dt.date.fromisoformat(d) <= jour + dt.timedelta(days=2) and d not in apercus and not declare(fait, cles, jour, "Match de ligue : aperçu"):
            exports.append(f"aperçu du match de ligue du {d[8:]}/{d[5:7]} (aucune ligne adverse en base)")
    vente = lignes_de(donnees, "derniere_vente")
    derniere = vente[0]["derniere"] if vente else None
    if donnees.get("derniere_vente") is None:
        exports.append(manque(donnees, erreurs, "derniere_vente", "Historique global des transferts"))
    elif derniere is None or dt.date.fromisoformat(str(derniere)[:10]) < jour - dt.timedelta(days=1):
        exports.append("historique global des transferts depuis " + ("le début" if derniere is None else str(derniere)[:10]))

    defaite_officielle(donnees, erreurs, S.get("analyste"), ajoute)

    # 6. Alertes (les exports en retard viennent déjà de bv_exports_state)
    m = manque(donnees, erreurs, "gold.bv_daily_alerts", "Équipe (aperçu, joueurs)")
    if m:
        ajoute(None, 2, m)
    for r in lignes_de(donnees, "gold.bv_daily_alerts"):
        cat = CAT_ALERTE.get(r["category"])
        if cat and cat != "Exports":
            ajoute(None, int(r["priority"]), r["alert"], "", "gold.bv_daily_alerts")
    alertes_match(donnees, erreurs, fait, cles, jour, A, exports, ajoute)
    academie(donnees, erreurs, cles, maintenant, ajoute)
    boucle(donnees, S.get("refs_decisions"), ajoute)

    # 7. Décisions par secteur (étape 6 du skill) : une ligne si la règle du YAML se déclenche, sinon « Garder »
    m = manque(donnees, erreurs, "gold.bv_position_summary", "Équipe (aperçu, joueurs)")
    pos = lignes_de(donnees, "gold.bv_position_summary")
    # Capacité (18/11, règle de l'utilisateur, remplace PB8) : capacite_invest (gold.finance_health) moins les enchères encore
    # ouvertes, jamais le solde.
    reste_cap = etat_jour.capacite_restante(donnees, S, maintenant)  # 09/12 : même calcul que la police du passage quotidien

    if m:
        ajoute(None, 3, m)
    elif pos:
        faible = min(pos, key=lambda r: float(r["ps_avg"]))
        minces = [r for r in pos if int(r["depth"]) <= 2]
        cible = minces[0] if minces else faible
        # 09/12 (utilisateur, « un seul moteur pour les transferts ») : l'ancien bloc « Acheter un {poste} de note ≥ X » (plafond =
        # médiane, « la capacité ne borne pas ») nommait Mohit Saxena à 1 499 999 et déclenchait le 🟥 Transferts. Les achats viennent
        # seulement de que_faire_blocs.lignes_transferts_du_jour (res["transferts"]) ; un poste mince reste une info, sans joueur ni prix.
        if minces:
            infos.append(f"Poste {cible['position']} mince : profondeur {cible['depth']}, PS moyen {cible['ps_avg']} (info ; achats "
                         "selon les règles jeunes, revente et amélioration, lignes Transferts)")
        else:
            garder.append(f"effectif, acheter : seuil non atteint (le poste le plus faible, {faible['position']} PS {faible['ps_avg']}, "
                          f"a assez de joueurs : {faible['depth']} contre 2 au plus pour un poste mince)")
        declin = lignes_de(donnees, "joueurs_declin")
        if donnees.get("joueurs_declin") is None:
            ajoute(None, 3, manque(donnees, erreurs, "joueurs_declin", "Équipe (aperçu, joueurs)"))
        elif declin:
            ajoute(None, 2, f"Mets {declin[0]['name']} en vente ({declin[0]['age']} ans, déclin chaque semaine)",
                   "31 ans ou plus", "gold.bv_roster_now")
        else:
            garder.append("effectif, vendre : rien de vendable (aucun joueur de 31 ans ou plus, âge du déclin)")
        if etat_jour.ventes_a_valider():  # 10/12 (utilisateur) : aucune ligne « Vendre » avant validation de la règle
            garder.append(f"effectif, {etat_jour.VENTES_A_VALIDER}")
        else:
            vendre_remplacable(donnees, ajoute, (S or {}).get("police", "") + "\n" + (S or {}).get("refus_police", ""))
        garder.append("effectif, vendre pour profit : règle non écrite — à valider (seuil de déclenchement non validé)")
        if "objectifs" not in donnees:  # A3 : sans gold.match_objective (anciens jeux de données), l'ancienne demi-ligne
            garder.append("effectif, jeunes : règle non écrite — à valider (le script ne sait pas dire si un match de ligue est gagné d'avance)")
    minutes_jeunes(donnees, erreurs, ajoute, garder)
    m = manque(donnees, erreurs, "gold.bv_finance_health", "Finances")
    fh = lignes_de(donnees, "gold.bv_finance_health")
    if m:
        ajoute(None, 3, m)
    elif fh:
        res = float(fh[0]["weekly_result_est"])
        if res < 0:
            charge = max(("personnel", float(fh[0]["weekly_personnel"])), ("académie", float(fh[0]["weekly_academy"])), key=lambda x: x[1])
            ajoute(None, 1, f"Réduis le poste {charge[0]} ({montant(charge[1])} par semaine)",
                   f"résultat hebdomadaire estimé {montant(res)}", "gold.bv_finance_health")
        else:
            garder.append(f"finances : seuil non atteint (résultat hebdo estimé +{montant(res)}, la réduction de charges commence sous 0)")
        solde_projete(donnees, erreurs, fh[0], ajoute)
    ligne_capacite(donnees, jour, ajoute)
    # 09/12 (utilisateur, « un seul calcul du prix d'achat, lu partout ») : l'ancien bloc des affaires (gold.bv_market_bargains,
    # plafond de revente du 12/11, repli de plafond_revente_0312) est supprimé. Décision et plafond de chaque annonce :
    # etat_jour.decisions_achat, lue aussi par le détail (table « Qui acheter ») et la police du passage quotidien.
    achats = etat_jour.decisions_achat(donnees, reste_cap, S or {}, maintenant)
    capa = f"(capacité restante : {montant(reste_cap)})" if reste_cap is not None else "(capacité restante illisible)"
    if achats["inconnu"]:
        garder.append(f"transferts : {achats['inconnu']} {capa}")
    elif not any(d["decision"] == "acheter" for d in achats["decisions"].values()):
        garder.append(f"transferts : aucun achat selon les règles du jour (jeunes, revente du 03/12, amélioration ≤ 25 % de la capacité) {capa}")
    m = manque(donnees, erreurs, "gold.bv_personnel_status", "Personnel")
    pers = lignes_de(donnees, "gold.bv_personnel_status")
    if m:
        ajoute(None, 3, m)
    elif pers:
        t_pers = etat_jour.texte_personnel(etat_jour.charger_personnel(), pers)  # 17/11 : ligne seulement si écart à la règle
        if t_pers:
            ajoute(None, 3, t_pers)
    # 09/12 (utilisateur) : un seul moteur pour les achats du plan court, que_faire_blocs.lignes_transferts_du_jour (etat_jour :
    # amélioration ≥ gain_ajustement_min, 25 % de la capacité et 1 par jour, revente du 03/12, jeunes d'abord). Les jeunes passent
    # par jeunes_d_abord.lignes_du_jour (même calcul) ; ici l'amélioration, la revente et la ligne de priorité.
    transferts = []
    try:
        import que_faire_blocs as qfb
        transferts = [l["consigne"] for l in qfb.lignes_transferts_du_jour(donnees, reste_cap, S or {}, maintenant)
                      if l["action"] and str(l["id"]).startswith(("amélioration-", "revente-", "offres-priorite"))]
    except Exception as e:  # noqa: BLE001 - jamais de silence : la lecture en échec est dite
        infos.append(f"Transferts du jour illisibles ({type(e).__name__} : {str(e)[:120]})")
    # 10/12 (utilisateur, « une seule liste ») : les jeunes du jour (marché et académie, tester / signer / ignorer) sont calculés
    # ici, une fois, après academie() et decisions_achat() ; plan court et routine lisent res["jeunes"].
    import jeunes_d_abord
    jeunes = jeunes_d_abord.lignes_du_jour(etat_jour.charger_offres(), reste_cap)
    return {"actions": A, "exports": exports, "garder": garder, "infos": infos, "capacite": reste_cap, "transferts": transferts,
            "achats": achats, "jeunes": jeunes, "moteur": moteur, "ventes_rotation": _ventes_rotation(donnees, S)}


def rendre(res, jour, erreurs=None):
    """Au plus 8 lignes : 5 actions triées par heure limite, Autres points, Garder, Exports à faire aujourd'hui."""
    maxi = dt.datetime.max
    rang = sorted(res["actions"], key=lambda a: (a[0] is None, a[1], a[0] or maxi))
    vues, reste = rang[:ACTIONS_MAX], rang[ACTIONS_MAX:]
    lignes = []
    for limite, _, action, detail, source in sorted(vues, key=lambda a: (a[0] is None, a[0] or maxi, a[1])):
        t = f"{limite:%H:%M}" if limite else "--:--"
        lignes.append(f"{t} — {action}" + (f" — {detail}" if detail else "") + (f" ({source})" if source else ""))
    autres = [propre(a[2]) for a in reste] + list(res.get("infos", [])) + [f"vue illisible {k}" for k in (erreurs or {})]
    if autres:
        lignes.append(f"Autres points ({len(autres)}) : " + " ; ".join(autres))
    if res["garder"]:
        lignes.append("Garder : " + " ; ".join(res["garder"]))
    lignes.append("Exports à faire aujourd'hui : " + (" ; ".join(res["exports"]) if res["exports"] else "aucun"))
    return "\n".join(lignes)


SEPARATEUR = "--- session (à exécuter, ne pas afficher) ---"


def rendre_jour(res, donnees, erreurs, jour, maintenant, S, etudes=None, base=None, fait=""):
    """5n T7 : (affichage, instantané). Affichage = blocs 0 à 10 (que_faire_blocs.rendre_blocs), puis, s'il y en a, le séparateur et les
    consignes de session ; instantané = les blocs seuls. Import différé : que_faire_blocs importe ce module."""
    import que_faire_blocs as qfb
    import fraicheur
    texte, consignes = qfb.rendre_blocs(res, donnees, erreurs, jour, maintenant, S, etudes=etudes, base=base, fait=fait)
    manquants = fraicheur.verifier(donnees, maintenant)  # 30/11 : porte de fraîcheur — le plan s'arrête à l'Étape 0
    if manquants and fraicheur.portes_fermees(manquants) == {"transferts"}:  # 02/12 : Marché > 6 h, le reste du plan suit
        texte = fraicheur.etape0_transferts(manquants) + "\n" + fraicheur.sans_transferts(texte)
        consignes = fraicheur.filtrer_consignes(consignes, {"transferts"})
    elif manquants:
        texte = fraicheur.etape0(manquants)
        consignes = fraicheur.filtrer_consignes(consignes, fraicheur.portes_fermees(manquants))
    # 18/12 (étape 1) : dernière ligne de contenu, avant les consignes de session ; même fonction que le plan court
    texte = texte.rstrip("\n") + "\n\n" + fraicheur.ligne_exports_prochain_passage(donnees, maintenant, max_exports=None) + "\n"
    if not consignes:
        return texte, texte
    return texte + "\n" + SEPARATEUR + "\n" + "\n".join(f"- {c}" for c in consignes) + "\n", texte


def journaliser(jour, secondes, requetes, quand=None):
    if not JOURNAL.exists():
        JOURNAL.write_text("# Journal de durée de `aujourdhui.py` (une ligne par exécution)\n\n"
                           "| Date | Jour du plan | Durée (s) | Requêtes |\n|---|---|---|---|\n", encoding="utf-8")
    with JOURNAL.open("a", encoding="utf-8") as f:
        f.write(f"| {(quand or heure_paris_naive()).strftime('%Y-%m-%d %H:%M')} | {jour} | {secondes:.1f} | {requetes} |\n")


def heure_paris_naive():
    """Heure de Paris (pipelines/heure_paris.py, jamais l'horloge du shell, UTC en cloud), sans fuseau pour les comparaisons."""
    from heure_paris import paris
    return paris().replace(tzinfo=None)


def reperes(jour_arg, maintenant_arg, ref):
    """(jour du plan, heure de référence) : `ref` = heure de Paris ; `--jour` change le jour, `--maintenant HH:MM` l'heure (PB9)."""
    jour = dt.date.fromisoformat(jour_arg) if jour_arg else ref.date()
    if maintenant_arg:
        try:
            h = dt.time.fromisoformat(maintenant_arg)
        except ValueError:
            sys.exit(f"aujourdhui.py : --maintenant attend HH:MM, reçu « {maintenant_arg} »")
        return jour, dt.datetime.combine(jour, h.replace(second=0, microsecond=0))
    return jour, ref


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("jeu")
    ap.add_argument("--jour", help="AAAA-MM-JJ : rejeu d'un jour passé quand la vue le permet")
    ap.add_argument("--maintenant", help="HH:MM : heure de référence pour les tests (rien n'est écrit) ; défaut : l'heure de Paris")
    ap.add_argument("--detail", action="store_true", help="plan détaillé et bloc de session (par défaut : plan court)")
    a = ap.parse_args()
    if a.jeu != "basketvibe":
        sys.exit("aujourdhui.py : seul basketvibe est branché (lot L2)")
    ref = heure_paris_naive()
    jour, maintenant = reperes(a.jour, a.maintenant, ref)
    debut = time.time()
    sqlmod = charger_sql()
    donnees, erreurs, n = lire_tout(sqlmod.executer, a.jour)
    relire_echecs(sqlmod.executer, donnees, erreurs,
                  {k: (REJEU[k].format(jour=a.jour) if a.jour else REQUETES[k]) for k in erreurs if not a.jour or k in REJEU})
    sys.stdout.reconfigure(encoding="utf-8")
    if erreurs:  # 01/12 : aucun plan sur données incomplètes ; l'instantané de la veille est conservé
        texte, code = sortie_plan("", erreurs, n)
        print(texte)
        for k in sorted(erreurs):
            print(f"- {k} : {erreurs[k][:160]}")
        if not a.maintenant:
            journaliser(a.jour or "aujourd'hui", time.time() - debut, n, ref)
        return code
    if not a.jour:  # 26/12 : lue à part, son échec ne supprime pas le plan
        import suivi_fiches
        suivi_fiches.charger(lire_tout, sqlmod.executer, donnees)
    if not a.jour and not a.maintenant:  # 28/12 (utilisateur) : tout match officiel exporté est analysé avant le plan
        import passage_quotidien
        for alerte in passage_quotidien.rapports_match(donnees, jour):
            print(alerte)
    fait = lire_fait(jour)
    S = lire_sources(donnees, jour)
    res = plan(donnees, erreurs, jour, maintenant, fait, S)
    affichage, rendu = rendre_jour(res, donnees, erreurs, jour, maintenant, S, fait=fait)
    import liens  # 25/11 : la réponse cite les fichiers en liens complets sur main
    import plan_court  # 04/12 : plan court par défaut ; détail et session en fichiers
    session = affichage.split(SEPARATEUR, 1)[1].strip() + "\n" if SEPARATEUR in affichage else ""
    if a.detail:
        print(liens.lier(affichage))
    else:
        detail = None if a.jour or a.maintenant else plan_court.ecrire(jour, rendu, session)
        court = plan_court.construire(res, donnees, jour, maintenant, detail, S=S)  # 10/12 : jeunes lus dans res["jeunes"]
        import forme_commune
        try:  # 29/12 : la forme commune à tous les jeux ; en échec, le plan court tel quel plutôt que rien
            import fiche_du_jour_basketvibe
            import fiche_html_basketvibe
            import reponse_finale
            p = forme_commune.basketvibe(court, maintenant, lien_page=lambda f: fiche_du_jour_basketvibe.lien_du_jour(maintenant.date()) or fiche_html_basketvibe.lien_page(f),
                                         cases=lambda f: fiche_html_basketvibe.cases_a_changer(f, jour, sqlmod.executer))
            if not a.jour and not a.maintenant:  # 29/12 : les 9 nouveautés du jeu, mesurées sur nos données
                import nouveautes_basketvibe
                apprises, question = nouveautes_basketvibe.phrases(sqlmod.executer, ref)
                p["etude"] += apprises
                p["decider"] += [("Question", question)] if question else []
            affiche = liens.lier(forme_commune.rendre(reponse_finale.definitif(p)))
        except Exception as x:  # noqa: BLE001
            affiche = f"🟥 Forme commune non construite ({type(x).__name__} : {str(x)[:120]})\n\n{court}"
        print(affiche, end="")
        if not a.jour and not a.maintenant:  # lu par verifier_jeux.py ; le détail écrit par le passage est gardé dessous
            forme_commune.ecrire(BASE / f"que-faire-{jour.isoformat()}.md", affiche)
        if not a.jour and not a.maintenant:  # 29/12 : le hook de sortie compare la réponse à ce plan (controle.py, m)
            (BASE / f"plan-court-{jour.isoformat()}.md").write_text(court, encoding="utf-8")
        if not a.jour and not a.maintenant:  # 29/12 : calendrier des 8 jours, produit par le code avec le plan
            try:
                import calendrier_basketvibe
                calendrier_basketvibe.ecrire(sqlmod.executer, ref, BASE / "calendrier.md")
                print(f"\nCalendrier : {liens.md((BASE / 'calendrier.md').relative_to(RACINE).as_posix())}")
            except (Exception, SystemExit) as x:  # noqa: BLE001 — le plan ne tombe jamais sur le calendrier
                print(f"\n🟥 Calendrier non écrit ({type(x).__name__} : {str(x)[:120]})")
    code = 2 if echec_massif(erreurs, n) else 0
    if not a.jour and not a.maintenant:  # instantané quotidien (écrasé si relancé le même jour) : ni rejeu ni simulation d'heure
        code = ecrire_instantane(BASE / f"aujourdhui-{jour.isoformat()}.md",
                                 f"<!-- généré le {maintenant.strftime('%Y-%m-%d %H:%M')} -->\n{rendu}\n", erreurs, n)
    elif code:
        print(f"aujourdhui.py : {len(erreurs)} requêtes sur {n} en échec, plan non fiable", file=sys.stderr)
    nonrej = [k for k, v in donnees.items() if v == "rejeu"]
    if nonrej:
        print("\n" + "\n".join(f"rejeu non disponible pour {k}" for k in nonrej))
    if not a.maintenant:
        journaliser(a.jour or "aujourd'hui", time.time() - debut, n, ref)
    return code


if __name__ == "__main__":
    sys.exit(main())
