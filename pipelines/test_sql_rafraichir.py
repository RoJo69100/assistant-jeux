"""Tests de structure de sql/core/034_rafraichir_garde.sql (24/11), 036 et 042 (15/12) : lecture du texte, aucune base requise.
Le contrôle sur la base (core.rafraichir_bloque à l'heure du passage, décision simulée) est fait par requête de lecture."""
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


RACINE = Path(__file__).resolve().parent.parent
CORE = RACINE / "sql/core"


def derniere_def(motif: str) -> str:
    """Texte de la dernière migration de sql/core (ordre des noms) qui contient `motif` ; '' si aucune."""
    textes = [f.read_text(encoding="utf-8") for f in sorted(CORE.glob("*.sql"))]
    return next((t for t in reversed(textes) if motif in t), "")


def corps_fonction(texte: str, signature: str) -> str:
    """Corps de `signature` dans `texte`, jusqu'à la fin du bloc ($function$ ou $$) ; '' si absent."""
    if signature not in texte:
        return ""
    return re.split(r"\$(?:function)?\$;", texte.split(signature, 1)[1], maxsplit=1)[0]


def _decale(h: str, minutes: int) -> dt.time:
    return (dt.datetime.combine(dt.date(2026, 1, 1), dt.time.fromisoformat(h)) + dt.timedelta(minutes=minutes)).time()


SIG_BLOQUE = "create or replace function core.rafraichir_bloque(p_maintenant timestamptz default now())"
SIG_PURE = "create or replace function core.rafraichir_bloque(p_maintenant timestamptz, p_force boolean"
SIG_VUES = "create or replace function core.rafraichir_vues"
SIG_DEMANDE = "create or replace function core.rafraichir_si_demande"


LIMITE_HEURE_ETE = dt.date(2027, 3, 14)
DECISIONS_HEURE_ETE = ("decaler-tache", "changer-heure")


def cas_heure_ete(conf: dict, jour: dt.date | None = None):
    """15/12 (demande de l'utilisateur) : la tâche planifiée du passage est en UTC (40 9 * * *), soit 11:40 Paris après le
    28/03/2027. À partir du 14/03/2027, échec tant que passages.yaml (heure_ete.decision) ne porte pas la décision."""
    if jour is None:
        from zoneinfo import ZoneInfo
        jour = dt.datetime.now(ZoneInfo("Europe/Paris")).date()
    decision = ((conf or {}).get("heure_ete") or {}).get("decision")
    ok = jour < LIMITE_HEURE_ETE or decision in DECISIONS_HEURE_ETE
    yield ("heure d'été : décision écrite dans docs/attentes/passages.yaml (heure_ete.decision) avant le 14/03/2027 — la tâche "
           "planifiée est en UTC, le passage passe à 11:40 Paris après le 28/03/2027 ; deux options : décaler la tâche "
           "(decaler-tache : 40 8 * * * UTC) ou changer l'heure dans passages.yaml et la migration qui en dérive (changer-heure)"
           + ("" if ok else f" — aujourd'hui {jour:%d/%m/%Y}, décision : {decision or 'aucune'}")), ok


def cas_heure_ete_simules():
    """Le cas daté lui-même : avant la limite il passe, après il échoue sans décision et passe avec l'une des deux."""
    sans = {"heure_ete": {"decision": None}}
    avant, apres = dt.date(2027, 3, 13), dt.date(2027, 3, 14)
    yield "heure d'été (simulé) : le 13/03/2027 sans décision → vert", all(ok for _, ok in cas_heure_ete(sans, avant))
    yield "heure d'été (simulé) : le 14/03/2027 sans décision → rouge, le message nomme les deux options", \
        all(not ok and "décaler la tâche" in nom and "changer l'heure dans passages.yaml" in nom for nom, ok in cas_heure_ete(sans, apres))
    yield "heure d'été (simulé) : le 14/03/2027 avec decaler-tache ou changer-heure → vert", all(
        ok for d in DECISIONS_HEURE_ETE for _, ok in cas_heure_ete({"heure_ete": {"decision": d}}, apres))
    yield "heure d'été (simulé) : une décision inconnue ne passe pas", \
        not any(ok for _, ok in cas_heure_ete({"heure_ete": {"decision": "inconnue"}}, apres))


def cas_coherence():
    """15/12 (042, point D) : un seul contrôle de toutes les copies du déclenchement et des délais du rafraîchissement.
    Source unique des créneaux : docs/attentes/passages.yaml (de passage − 15 min à passage + 35 min, passages actifs).
    Copies : core.rafraichir_bloque (créneaux, SQL), CRENEAUX_BLOQUES (Python), demande 30 min avant le passage
    (core.rafraichir_si_demande), décision pure du rafraîchissement automatique (core.rafraichir_bloque à 5 arguments),
    journal (core.rafraichi_journal), commandes des jobs (041), attente de rafraichir_avant_aujourdhui.py, skills -aujourdhui."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import yaml
    import passage_quotidien as pq
    fyaml = RACINE / "docs/attentes/passages.yaml"
    yield "passages : docs/attentes/passages.yaml présent", fyaml.exists()
    conf = (yaml.safe_load(fyaml.read_text(encoding="utf-8")) if fyaml.exists() else None) or {}
    passages = conf.get("passages") or []
    yield "passages : chaque entrée a nom, heure, jours, source, actif (et une raison si inactive)", bool(passages) and all(
        {"nom", "heure", "jours", "source", "actif"} <= set(p) and (p["actif"] or p.get("raison")) for p in passages)
    yield "passages : créneau de 15 min avant à 35 min après ; demande 30 min avant", \
        (conf.get("avant_min"), conf.get("apres_min"), conf.get("demande_avant_min")) == (15, 35, 30)
    yield "passages : passage quotidien BasketVibe 10:40 actif", any(p["heure"] == "10:40" and p["actif"] for p in passages)
    yield from cas_heure_ete(conf)
    actifs = [p for p in passages if p.get("actif")]
    attendus = tuple(sorted((_decale(p["heure"], -15), _decale(p["heure"], 35)) for p in actifs))

    s042 = next((f.read_text(encoding="utf-8") for f in sorted(CORE.glob("042_*.sql"))), "")
    yield "042 : migration présente", bool(s042)
    for sig in (SIG_VUES, SIG_BLOQUE, SIG_DEMANDE):
        yield f"042 : dernière définition de {sig.split('function ')[1].split('(')[0]}", bool(s042) and derniere_def(sig) == s042
    bloque = corps_fonction(s042, SIG_BLOQUE)
    creneaux = tuple(sorted(tuple(dt.time.fromisoformat(h) for h in m)
                            for m in re.findall(r"h >= time '(\d\d:\d\d)' and h < time '(\d\d:\d\d)' then return", bloque)))
    yield "créneaux : SQL (core.rafraichir_bloque) = passages.yaml", bool(attendus) and creneaux == attendus
    yield "créneaux : Python (CRENEAUX_BLOQUES) = passages.yaml", tuple(sorted(pq.CRENEAUX_BLOQUES)) == attendus
    yield "créneaux : Python relit passages.yaml (creneaux_bloques)", \
        hasattr(pq, "creneaux_bloques") and tuple(sorted(pq.creneaux_bloques(fyaml))) == attendus
    yield "attente après échec : 60 min (rafraichir_bloque)", "d.end_time > p_maintenant - interval '60 minutes'" in bloque

    demande = corps_fonction(s042, SIG_DEMANDE)
    avant = tuple(sorted(_decale(p["heure"], -30) for p in actifs))
    trouves = tuple(sorted(dt.time.fromisoformat(m) for m in
                           re.findall(r"h >= time '(\d\d:\d\d)' and h < time '\d\d:\d\d' then avant", demande)))
    yield "demande avant passage : passage − 30 min pour chaque passage actif, sur l'heure de Paris", \
        bool(avant) and trouves == avant and "at time zone 'Europe/Paris'" in demande
    yield "demande avant passage : seulement si des pages des jeux des vues sont en attente", \
        "core.rafraichir_jeux()" in demande and "p.id > coalesce(e.last_page_id, 0)" in demande

    pure = corps_fonction(s042, SIG_PURE)
    yield "décision : fonction pure à 5 arguments (heures en arguments, aucune table lue)", \
        bool(pure) and not re.search(r"\bfrom\s+(?!p_)", pure.split("$$", 1)[-1], re.I)
    silence, plafond = getattr(pq, "SILENCE_AUTO_MIN", None), getattr(pq, "ATTENTE_MAX_AUTO_MIN", None)
    intervalle = getattr(pq, "INTERVALLE_AUTO_MIN", None)
    yield "décision : silence (SILENCE_AUTO_MIN = 20) et plafond (ATTENTE_MAX_AUTO_MIN = 120), mêmes valeurs en SQL", \
        (silence, plafond) == (20, 120) and f"interval '{silence} minutes'" in pure and f"interval '{plafond} minutes'" in pure
    yield "décision : intervalle automatique 60 min (INTERVALLE_AUTO_MIN), même valeur en SQL", \
        intervalle == 60 and f"p_debut_a > p_maintenant - interval '{intervalle} minutes'" in pure
    yield "décision : la demande explicite passe (p_force)", "when p_force then null" in pure

    vues = corps_fonction(s042, SIG_VUES)
    yield "rafraichir_vues : heures lues sur les seules pages en attente, puis décision pure", \
        "p.id > coalesce(e.last_page_id, 0)" in vues and "max(p.inserted_at)" in vues and "min(p.inserted_at)" in vues \
        and "core.rafraichir_bloque(now(), false," in vues
    yield "rafraichir_vues : verrou 7140001, garde des créneaux et des échecs, avant tout calcul", \
        -1 < vues.find("pg_try_advisory_xact_lock(7140001)") < vues.find("core.rafraichir_bloque(now())") < vues.find("refresh materialized view")
    yield "rafraichir_vues : garde des créneaux avant le test p_force (s'applique à la demande)", \
        -1 < vues.find("core.rafraichir_bloque(now())") < vues.find("if not p_force")
    yield "rafraichir_vues : page_meta puis les 8 vues", vues.count("refresh materialized view concurrently") == 8 \
        and -1 < vues.find("core.page_meta_rattraper(") < vues.find("refresh materialized view")
    yield "rafraichir_vues : réglages mémoire de 036 conservés", "set local max_parallel_workers_per_gather = 0" in vues \
        and "set local hash_mem_multiplier = 1" in vues
    yield "journal : une ligne par étape (page_meta + 8 vues), déclencheur auto ou demande", \
        vues.count("insert into core.rafraichi_journal") == 9 and "case when p_force then 'demande' else 'auto' end" in vues
    yield "journal : table, clé (debut_a, vue), 30 jours, lisible par assistant_ro", \
        "create table if not exists core.rafraichi_journal" in s042 and "primary key (debut_a, vue)" in s042 \
        and "interval '30 days'" in vues and "grant select on core.rafraichi_journal to assistant_ro" in s042
    yield "refus : chaque décision de ne pas rafraîchir dit pourquoi", \
        "'(bloqué : '" in vues and "(aucune page nouvelle" in vues and pure.count("then '") + pure.count("then 'dernier") >= 3
    yield "jobs : aucune commande ni horaire de job modifié par 042", "cron.alter_job" not in s042 and "cron.schedule" not in s042
    r041 = (CORE / "041_rafraichir_par_jeu.sql").read_text(encoding="utf-8")
    jobs = re.findall(r"statement_timeout = '(\d+)min'", r041)
    yield "coupure : les deux commandes des jobs à COUPURE_MIN (15 min, 041)", jobs == [str(pq.COUPURE_MIN)] * 2 and pq.COUPURE_MIN == 15
    yield "seuil d'alerte : DUREE_ALERTE_MIN = 13, au-dessus des durées réussies (652 s) et sous la coupure", \
        pq.DUREE_ALERTE_MIN == 13 and 652 < pq.DUREE_ALERTE_MIN * 60 and pq.DUREE_ALERTE_MIN < pq.COUPURE_MIN
    yield "péremption : plus longue que l'intervalle automatique + la coupure", \
        intervalle is not None and pq.PEREMPTION_H * 60 >= intervalle + pq.COUPURE_MIN
    import rafraichir_avant_aujourdhui as ra
    max_s = getattr(ra, "MAX_S_DEFAUT", 10 ** 6)
    yield "attente : --max-s par défaut + une pause (20 s) + un appel (30 s) tient dans un appel d'outil de 600 s", max_s + 20 + 30 <= 600
    for skill in ("sixzeroleague-aujourdhui", "teamsoccer-aujourdhui"):
        texte = (RACINE / ".claude/skills" / skill / "SKILL.md").read_text(encoding="utf-8")
        yield f"skill {skill} : si la réponse n'est pas « à jour », relancer la même commande", "relance la même commande" in texte


JEUX = list(cas()) + list(cas_memoire()) + list(cas_coherence()) + list(cas_heure_ete_simules())

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    echecs = 0
    for nom, ok in JEUX:
        echecs += not ok
        print(("OK " if ok else "ECHEC "), nom)
    print(f"{len(JEUX) - echecs}/{len(JEUX)}")
    sys.exit(1 if echecs else 0)
