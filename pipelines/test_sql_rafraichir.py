"""Tests de structure de sql/core/034_rafraichir_garde.sql (24/11) : lecture du texte, aucune base requise.
Le contrôle sur la base (core.rafraichir_bloque à 08:40, 18:30, 08:24, 09:15, maintenant) est fait par requête de lecture."""
import datetime as dt
import re
import sys
from pathlib import Path

SQL = (Path(__file__).resolve().parent.parent / "sql/core/034_rafraichir_garde.sql").read_text(encoding="utf-8")


def cas():
    corps = SQL.split("create or replace function core.rafraichir_vues", 1)[1]
    yield "plafond : les deux jobs passent à 8 min", SQL.count("statement_timeout = '8min'") == 2 \
        and "15min" not in SQL.split("select cron.alter_job", 1)[1]
    yield "créneau : aucun lancement de 08:25 à 09:15", "h >= time '08:25' and h < time '09:15'" in SQL
    yield "créneau : aucun lancement de 18:15 à 19:05", "h >= time '18:15' and h < time '19:05'" in SQL
    yield "attente : 60 min après un timeout, une annulation ou un redémarrage", \
        all(m in SQL for m in ("%statement timeout%", "%canceling statement%", "%server restarted%")) and "interval '60 minutes'" in SQL
    yield "attente : levée par un rafraîchissement réussi après l'échec", "e.rafraichi_a < echec" in SQL
    i_verrou, i_garde, i_refresh = corps.find("pg_try_advisory_xact_lock(7140001)"), corps.find("core.rafraichir_bloque(now())"), corps.find("refresh materialized view")
    yield "ordre : verrou, puis garde, puis rafraîchissement", -1 < i_verrou < i_garde < i_refresh
    yield "garde : s'applique aussi à une demande forcée (avant le test p_force)", i_garde < corps.find("if not p_force")
    yield "vues : les 7 vues matérialisées restent rafraîchies", len(re.findall(r"refresh materialized view concurrently", corps)) == 7


MEM = (Path(__file__).resolve().parent.parent / "sql/core/036_rafraichir_memoire.sql").read_text(encoding="utf-8")
META = (Path(__file__).resolve().parent.parent / "sql/core/035_page_meta.sql").read_text(encoding="utf-8")


def cas_memoire():
    corps = MEM.split("create or replace function core.rafraichir_vues", 1)[1]
    i_refresh = corps.find("refresh materialized view")
    yield "mémoire : sans worker parallèle ni hachage doublé, avant le premier rafraîchissement", \
        -1 < corps.find("set local max_parallel_workers_per_gather = 0") < i_refresh \
        and -1 < corps.find("set local hash_mem_multiplier = 1") < i_refresh
    yield "mémoire : page_meta rattrapée avant les vues", -1 < corps.find("core.page_meta_rattraper(") < i_refresh
    yield "mémoire : garde de 034 conservée (verrou puis créneaux et attente)", \
        -1 < corps.find("pg_try_advisory_xact_lock(7140001)") < corps.find("core.rafraichir_bloque(now())") < i_refresh
    yield "mémoire : les 7 vues restent rafraîchies", corps.count("refresh materialized view concurrently") == 7
    vue = META.split("create or replace view gold.exports_state", 1)[1]
    yield "exports_state : lit core.page_meta, et bronze seulement au-delà du dernier rattrapage", \
        "from core.page_meta m" in vue and "r.id > (select coalesce(max(page_id), 0) from core.page_meta)" in vue
    yield "exports_state : mêmes colonnes (game, ordre, ecran, pour_quoi, dernier_paris, age_h, statut, team_id, club)", \
        all(c in vue for c in ("as dernier_paris", "as age_h", "as statut", "e.team_id, e.club"))
    yield "page_meta : aucun déclencheur sur bronze.raw_pages (ingestion intacte)", "trigger" not in META.lower()


CORE = Path(__file__).resolve().parent.parent / "sql/core"


def derniere_def(motif: str) -> str:
    """Texte de la dernière migration de sql/core (ordre des noms) qui contient `motif` ; '' si aucune."""
    textes = [f.read_text(encoding="utf-8") for f in sorted(CORE.glob("*.sql"))]
    return next((t for t in reversed(textes) if motif in t), "")


def cas_coherence():
    """11/12 (041, règle N51) : un seul contrôle de toutes les copies du déclenchement et des délais du rafraîchissement.
    Copies : core.rafraichir_vues et les commandes des jobs (041), core.rafraichir_bloque (034), public.rafraichir_avant_aujourdhui
    (019/020), passage_quotidien.py (créneaux, coupure, seuil d'alerte, intervalle automatique, péremption)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import passage_quotidien as pq
    r041 = (CORE / "041_rafraichir_par_jeu.sql")
    s041 = r041.read_text(encoding="utf-8") if r041.exists() else ""
    yield "041 : migration présente", bool(s041)
    vues = derniere_def("create or replace function core.rafraichir_vues")
    yield "041 : dernière définition de core.rafraichir_vues", bool(s041) and vues == s041
    corps = vues.split("create or replace function core.rafraichir_vues", 1)[-1].split("$function$;", 1)[0]
    intervalle = getattr(pq, "INTERVALLE_AUTO_MIN", None)
    yield "intervalle automatique : même valeur en SQL (debut_a) et en Python (INTERVALLE_AUTO_MIN = 60)", \
        intervalle == 60 and f"e.debut_a > now() - interval '{intervalle} minutes'" in corps
    i_force, i_intervalle = corps.find("if not p_force"), corps.find("e.debut_a > now() - interval")
    yield "intervalle automatique : ne s'applique pas à la demande explicite (après le test p_force)", -1 < i_force < i_intervalle
    yield "jeux : une page d'un jeu hors des vues ne déclenche rien (core.rafraichir_jeux() lu par la garde)", \
        "core.rafraichir_jeux()" in corps and "p.id > coalesce(e.last_page_id, 0)" in corps
    yield "refus : chaque décision de ne pas rafraîchir dit pourquoi", \
        corps.count("vue := '(") >= 4 and "'(bloqué : '" in corps and "(aucune page nouvelle" in corps
    yield "inchangé : verrou 7140001, puis garde des créneaux et des échecs, avant tout calcul", \
        -1 < corps.find("pg_try_advisory_xact_lock(7140001)") < corps.find("core.rafraichir_bloque(now())") < corps.find("refresh materialized view")
    yield "inchangé : les 8 vues rafraîchies", corps.count("refresh materialized view concurrently") == 8
    bloque = derniere_def("create or replace function core.rafraichir_bloque")
    creneaux = tuple(tuple(dt.time.fromisoformat(h) for h in m)
                     for m in re.findall(r"h >= time '(\d\d:\d\d)' and h < time '(\d\d:\d\d)'", bloque))
    yield "créneaux bloqués : mêmes valeurs en SQL (rafraichir_bloque) et en Python (CRENEAUX_BLOQUES)", \
        creneaux == pq.CRENEAUX_BLOQUES == ((dt.time(8, 25), dt.time(9, 15)), (dt.time(18, 15), dt.time(19, 5)))
    yield "attente après échec : 60 min (rafraichir_bloque)", "d.end_time > p_maintenant - interval '60 minutes'" in bloque
    jobs = re.findall(r"statement_timeout = '(\d+)min'", s041)
    yield "coupure : les deux commandes des jobs à COUPURE_MIN (15 min)", jobs == [str(pq.COUPURE_MIN)] * 2 and pq.COUPURE_MIN == 15
    yield "seuil d'alerte de durée sous la coupure (DUREE_ALERTE_MIN < COUPURE_MIN)", pq.DUREE_ALERTE_MIN < pq.COUPURE_MIN
    yield "péremption : plus longue que l'intervalle automatique + la coupure (pas de fausse alerte due à l'intervalle)", \
        intervalle is not None and pq.PEREMPTION_H * 60 >= intervalle + pq.COUPURE_MIN


JEUX = list(cas()) + list(cas_memoire()) + list(cas_coherence())

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    echecs = 0
    for nom, ok in JEUX:
        echecs += not ok
        print(("OK " if ok else "ECHEC "), nom)
    print(f"{len(JEUX) - echecs}/{len(JEUX)}")
    sys.exit(1 if echecs else 0)
