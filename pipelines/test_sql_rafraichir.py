"""Tests de structure de sql/core/034_rafraichir_garde.sql (24/11), 036, 042 et 043 (15/12) : lecture du texte, aucune base requise.
Décisions pures de 043 (cas_passage_sql) : exécutées dans un Postgres local jetable (PG_TEST_DSN, sinon
host=localhost user=essai password=essai dbname=postgres), dans une transaction annulée ; sans Postgres local, ces cas sont
SAUTÉS (affichés, non comptés). Le contrôle sur la base réelle est fait par requête de lecture."""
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


def _t(h: str) -> dt.time:
    """Heure SQL « HH:MM » ; « 24:00 » (fin du jour, créneau coupé à minuit) = dt.time.max."""
    return dt.time.max if h == "24:00" else dt.time.fromisoformat(h)


def _fenetres(heure: str, avant: int, apres: int) -> list:
    """[(début, fin)] de heure − avant à heure + apres, coupée en (début, fin du jour) et (00:00, fin) si elle passe minuit (28/12 : 00:01)."""
    a, b = _decale(heure, -avant), _decale(heure, apres)
    return [(a, dt.time.max), (dt.time.min, b)] if a > b else [(a, b)]


def _decale(h: str, minutes: int) -> dt.time:
    return (dt.datetime.combine(dt.date(2026, 1, 1), dt.time.fromisoformat(h)) + dt.timedelta(minutes=minutes)).time()


SIG_BLOQUE = "create or replace function core.rafraichir_bloque(p_maintenant timestamptz default now())"
SIG_PURE = "create or replace function core.rafraichir_bloque(p_maintenant timestamptz, p_force boolean"
SIG_VUES = "create or replace function core.rafraichir_vues"
SIG_DEMANDE = "create or replace function core.rafraichir_si_demande"
SIG_CRENEAU = "create or replace function core.rafraichir_creneau("
SIG_ECHEC = "create or replace function core.rafraichir_echec("
SIG_DECISION = "create or replace function core.rafraichir_passage_decision("
SIG_RPC = "create or replace function public.rafraichir_pour_passage("


LIMITE_HEURE_ETE = dt.date(2027, 3, 14)
DECISIONS_HEURE_ETE = ("decaler-tache", "changer-heure", "tache-heure-de-paris")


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


def _heures_interdites(conf: dict, actifs: list) -> set:
    """Heures HH:MM dérivées de passages.yaml (passage, créneau, plage de demande, demande de 042) : jamais écrites en dur en Python."""
    res = set()
    for p in actifs:
        for m in (0, -conf["avant_min"], conf["apres_min"], -conf["demande_avant_min"],
                  -conf["plage_demande_avant_min"], conf["plage_demande_apres_min"]):
            res.add(_decale(p["heure"], m).strftime("%H:%M"))
    return res


def cas_coherence_passage(conf: dict, actifs: list, s043: str, pq, s050: str):
    """15/12 (correctif du passage, point 4) : copies des heures et durées de la demande d'un passage, tirées de passages.yaml
    ou liées à lui ici : 043 (plage, levée du créneau), rafraichir_avant_aujourdhui.py (attente), passage_quotidien.py (aucune
    heure en dur), docs/routine-quotidienne.md (étape 0, heure), docs/etudes/2026-12-15-passage-fiable.md (créneau, demande)."""
    av, ap, valide, attente = (conf.get(k) for k in ("plage_demande_avant_min", "plage_demande_apres_min",
                                                     "demande_passage_valide_min", "attente_max_s"))
    yield "passages : plage de demande 5 min avant à 25 min après, validité 15 min, attente 540 s", \
        (av, ap, valide, attente) == (5, 25, 15, 540)
    if None in (av, ap, valide, attente):
        return
    decision = corps_fonction(s050, SIG_DECISION)
    plages = tuple(sorted((_t(a), _t(b), h) for a, b, h in re.findall(
        r"h >= time '(\d\d:\d\d)' and h < time '(\d\d:\d\d)' then passage := '(\d\d:\d\d)'", decision)))
    attendues = tuple(sorted((a, b, p["heure"]) for p in actifs for a, b in _fenetres(p["heure"], av, ap)))
    yield "plage de demande : SQL (core.rafraichir_passage_decision, 050) = passages.yaml (coupée à minuit)", bool(attendues) and plages == attendues
    yield "plage de demande : le refus cite la plage entière et l'heure de chaque passage actif", all(
        f"{_decale(p['heure'], -av):%H:%M}-{_decale(p['heure'], ap):%H:%M} pour le passage de {p['heure']}" in decision for p in actifs) \
        and "'refusé : " in decision
    yield "plage de demande : heure de Paris décidée dans la fonction", "(p_maintenant at time zone 'Europe/Paris')::time" in decision
    creneau = corps_fonction(s050, SIG_CRENEAU)
    yield "levée du créneau : demande forcée d'un passage de moins de demande_passage_valide_min, pas encore servie", \
        f"p_demande_passage_a > p_maintenant - interval '{valide} minutes'" in creneau and "if p_force and" in creneau \
        and "p_demande_passage_a > p_debut_a" in creneau
    yield "levée du créneau : message de créneau pour chaque passage actif", \
        all(f"créneau du passage de {p['heure']}" in creneau for p in actifs)
    for nom, corps in (("core.rafraichir_creneau", creneau), ("core.rafraichir_passage_decision", decision)):
        yield f"décision pure : {nom} ne lit aucune table", bool(corps) and not re.search(r"\bfrom\s+[a-z_]+\.", corps)
    s_rpc = derniere_def(SIG_RPC)  # 16/12 : redéfinie par 044 (critère BasketVibe, cas_critere_passage)
    rpc = corps_fonction(s_rpc, SIG_RPC)
    yield "RPC : écrit demande_a et demande_passage_a seulement sur « demandé : »", \
        "if rep like 'demandé :%' then\n    update core.rafraichi_etat set demande_a = now(), demande_passage_a = now() where id = 1;" in rpc \
        and rpc.count("update ") == 1
    yield "RPC : pages en attente (id > last_page_id), verrou 7140001, décision pure", \
        "p.id > coalesce(e.last_page_id, 0) and lower(p.game) = " in rpc and "objid = 7140001" in rpc \
        and "core.rafraichir_passage_decision(now()," in rpc
    yield "RPC : réservée à la clé de service", \
        "revoke all on function public.rafraichir_pour_passage() from public, anon, authenticated;" in s_rpc \
        and re.findall(r"grant execute on function public\.rafraichir_pour_passage\(\) to (\w+)", s_rpc) == ["service_role"]
    yield "043 : colonne ajoutée sans perte (add column if not exists)", \
        "alter table core.rafraichi_etat add column if not exists demande_passage_a timestamptz;" in s043
    yield "043 : ligne d'annulation en en-tête", "RETOUR EN ARRIÈRE" in s043.split("\n\n", 1)[0]
    yield "043 : assistant_ro lit core.rafraichir_jeux() (critère du passage)", \
        "grant execute on function core.rafraichir_jeux() to assistant_ro;" in s043

    import rafraichir_avant_aujourdhui as ra
    src_ra = Path(ra.__file__).read_text(encoding="utf-8")
    yield "attente : MAX_S_DEFAUT = passages.yaml (attente_max_s), cité dans l'aide", \
        getattr(ra, "MAX_S_DEFAUT", None) == attente and f"MAX_S_DEFAUT = {attente} s" in (ra.__doc__ or "")
    yield "attente : --passage appelle public.rafraichir_pour_passage", "--passage" in src_ra and "rafraichir_pour_passage" in src_ra
    interdites = _heures_interdites(conf, actifs)
    for f in (Path(pq.__file__), Path(ra.__file__)):
        code = [l.split("#", 1)[0] for l in f.read_text(encoding="utf-8").splitlines()]
        trouvees = sorted({h for l in code for h in interdites if h in l})
        yield f"heures : aucune heure de passages.yaml en dur dans {f.name} ({', '.join(trouvees) or 'aucune'})", not trouvees
    routine = (RACINE / "docs/routine-quotidienne.md").read_text(encoding="utf-8")
    etape0 = "python -I pipelines/rafraichir_avant_aujourdhui.py --passage --attendre"
    yield "routine : étape 0 (--passage --attendre) avant passage_quotidien.py, relancée une fois si pas « à jour »", \
        -1 < routine.find(etape0) < routine.find("python -I pipelines/passage_quotidien.py") and "relance la même commande une fois" in routine
    heures_routine = set(re.findall(r"Heure proposée : (\d\d:\d\d)", routine))
    yield "routine : heure proposée = heure d'un passage actif", bool(heures_routine) and heures_routine <= {p["heure"] for p in actifs}
    yield "routine : attente citée = attente_max_s", f"{attente} s" in routine
    etude = (RACINE / "docs/etudes/2026-12-15-passage-fiable.md").read_text(encoding="utf-8")
    # 28/12 : l'étude du 15/12 garde les heures du passage de 10:40 (histoire) ; sa note finale donne celles de passages.yaml (00:01)
    note = etude.split("\n---\n28/12/2026", 1)[-1] if "\n---\n28/12/2026" in etude else ""
    cren = {f"{_decale(p['heure'], -conf['avant_min']):%H:%M}-{_decale(p['heure'], conf['apres_min']):%H:%M}" for p in actifs}
    plage = {f"{_decale(p['heure'], -conf['plage_demande_avant_min']):%H:%M}-{_decale(p['heure'], conf['plage_demande_apres_min']):%H:%M}" for p in actifs}
    dem = {f"de {_decale(p['heure'], -conf['demande_avant_min']):%H:%M} à {_decale(p['heure'], -conf['demande_avant_min'] + 5):%H:%M}" for p in actifs}
    yield "étude du 15/12 : heures historiques de 10:40 gardées, note du 28/12 = créneau, plage et demande de passages.yaml (050)", \
        "**10:25-11:15**" in etude and bool(note) and all(c in note for c in cren | plage | dem) and "sql/core/050" in note


SAUTE = object()  # cas non joué (pas de Postgres local) : affiché, non compté


def _pg():
    """Connexion à un Postgres local jetable (PG_TEST_DSN) ; (None, raison) sans Postgres."""
    import os
    try:
        import psycopg
    except ImportError:
        return None, "psycopg absent"
    dsn = os.environ.get("PG_TEST_DSN", "host=localhost user=essai password=essai dbname=postgres connect_timeout=3")
    try:
        return psycopg.connect(dsn), None
    except Exception as e:  # noqa: BLE001
        return None, f"{type(e).__name__}"


def cas_passage_sql():
    """15/12 (point 4) : décisions pures de 043 exécutées dans Postgres (transaction annulée, aucune table lue ni écrite).
    (a) pages en attente à 10:22, aucun rafraîchissement depuis 20 h, passage à 10:40 → demande acceptée, créneau levé ;
    (b) même cas à 09:00 ou 11:30 → refus de la RPC avec sa raison ; (c) automatique à 10:30 avec demande de passage récente →
    toujours bloqué ; (e) aucune page en attente → aucune demande. (d) : test_passage_quotidien.py (cas_passage_fiable)."""
    s043 = next((f.read_text(encoding="utf-8") for f in sorted(CORE.glob("050_*.sql"))), "")  # 28/12 : fonctions du passage de 00:01
    cx, raison = _pg()
    if cx is None:
        yield f"(a)-(c), (e) SQL : Postgres local indisponible ({raison})", SAUTE
        return
    try:
        cur = cx.cursor()
        cur.execute("create schema if not exists core")
        erreur = None
        for sig in (SIG_CRENEAU, SIG_DECISION):
            corps = corps_fonction(s043, sig)
            if not corps:
                erreur = f"{sig.split('function ')[1].split('(')[0]} absente de 050"
                break
            cur.execute(sig + corps + "$$;")
        yield "050 : décisions pures créées dans Postgres" + (f" — {erreur}" if erreur else ""), erreur is None
        if erreur:
            return

        def t(hm, jour="2026-12-15"):
            return f"{jour} {hm}+01" if hm else None

        def decision(h, en_cours=False, n=30, raf=t("14:40:00", "2026-12-14"), debut=t("14:31:00", "2026-12-14"), dem=None):
            cur.execute("select core.rafraichir_passage_decision(%s::timestamptz, %s, %s, %s::timestamptz, %s::timestamptz, "
                        "%s::timestamptz)", (t(h), en_cours, n, raf, debut, dem))
            return cur.fetchone()[0] or ""

        def creneau(h, force, debut=t("14:31:00", "2026-12-14"), dem=None):
            cur.execute("select core.rafraichir_creneau(%s::timestamptz, %s, %s::timestamptz, %s::timestamptz)", (t(h), force, debut, dem))
            return cur.fetchone()[0]

        # 28/12 : passage de 00:01 (créneau 23:46-00:36, plage de demande 23:56-00:26) ; heures d'hiver (+01)
        d = decision("00:01:00")
        c = creneau("00:02:00", True, dem=t("00:01:00"))
        yield f"(a) pages en attente, rien depuis 20 h, appel à 00:01 → « demandé : » écrit ({d[:40]}…)", d.startswith("demandé : 30 page")
        yield "(a) demande forcée de 00:02 avec demande de passage de 00:01 → créneau levé (null)", c is None
        yield "(a) témoin : la même demande forcée sans demande de passage reste bloquée (comportement de 042)", \
            (creneau("00:02:00", True) or "").startswith("créneau du passage de 00:01")
        for h in ("10:00", "11:30", "12:34"):
            r = decision(h + ":00")
            yield f"(b) appel à {h} (le plan sort à « fait », hors plage) → refus avec la plage et l'heure ({r[:60]}…)", \
                r.startswith("refusé : hors de la plage") and "23:56-00:26" in r and f"il est {h}" in r
        bornes = {h: decision(h + ":00").startswith("refusé") for h in ("23:55", "23:56", "23:59", "00:00", "00:25", "00:26")}
        yield "(b) bornes (minuit compris) : 23:55 refus, 23:56 à 00:25 acceptés, 00:26 refus", \
            bornes == {"23:55": True, "23:56": False, "23:59": False, "00:00": False, "00:25": False, "00:26": True}
        yield "(c) automatique à 23:50 avec demande de passage de 23:48 → bloqué par le créneau", \
            (creneau("23:50:00", False, dem=t("23:48:00")) or "").startswith("créneau du passage de 00:01")
        yield "(c) demande forcée, demande de passage de 16 min → bloquée", \
            (creneau("00:17:00", True, dem=t("00:01:00")) or "").startswith("créneau du passage de 00:01")
        yield "(c) demande forcée, demande de passage déjà servie (rafraîchissement lancé à 00:02) → bloquée", \
            (creneau("00:12:00", True, debut=t("00:02:00"), dem=t("00:01:00")) or "").startswith("créneau du passage de 00:01")
        borne_c = {h: creneau(h + ":00", False) is not None for h in ("23:45", "23:46", "23:59", "00:00", "00:35", "00:36")}
        yield "(c) bornes du créneau (minuit compris) : 23:45 libre, 23:46 à 00:35 bloqués, 00:36 libre", \
            borne_c == {"23:45": False, "23:46": True, "23:59": True, "00:00": True, "00:35": True, "00:36": False}
        yield "(c) hors créneau (10:00 et 10:41, automatique) → rien de bloqué ici : 10:40 n'est plus un passage", \
            creneau("10:00:00", False) is None and creneau("10:41:00", False) is None
        r = decision("00:01:00", n=0, raf=t("23:20:05", "2026-12-14"))
        yield f"(e) aucune page en attente → « à jour », aucune demande ({r[:45]}…)", r.startswith("à jour : rafraîchi à 23:20:05")
        yield "déjà en cours (verrou 7140001 pris) → « déjà en cours »", decision("00:05:00", en_cours=True).startswith("déjà en cours")
        r = decision("00:02:00", dem=t("00:01:00"))
        yield "demande de 00:01 pas encore démarrée, rappel à 00:02 → rien de réécrit (« demandé à 00:01:00 (pas encore démarré) »)", \
            r.startswith("demandé à 00:01:00 (pas encore démarré)")
        yield "demande de 00:01 jamais démarrée, rappel à 00:04 → nouvelle demande (« demandé : »)", \
            decision("00:04:00", dem=t("00:01:00")).startswith("demandé : ")
    finally:
        cx.rollback()
        cx.close()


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
    yield "passages : passage quotidien BasketVibe 00:01 actif, liste des exports seule (28/12)", \
        any(p["heure"] == "00:01" and p["actif"] and p.get("liste_seule") is True for p in passages) \
        and sum(bool(p["actif"]) for p in passages) == 1
    yield from cas_heure_ete(conf)
    actifs = [p for p in passages if p.get("actif")]
    attendus = tuple(sorted(x for p in actifs for x in _fenetres(p["heure"], 15, 35)))

    s042 = next((f.read_text(encoding="utf-8") for f in sorted(CORE.glob("042_*.sql"))), "")
    s043 = next((f.read_text(encoding="utf-8") for f in sorted(CORE.glob("043_*.sql"))), "")
    yield "042 : migration présente", bool(s042)
    yield "043 : migration présente", bool(s043)
    s044 = next((f.read_text(encoding="utf-8") for f in sorted(CORE.glob("044_*.sql"))), "")
    yield "044 : dernière définition de public.rafraichir_pour_passage (critère BasketVibe du passage)", bool(s044) and derniere_def(SIG_RPC) == s044
    s047 = next((f.read_text(encoding="utf-8") for f in sorted(CORE.glob("047_*.sql"))), "")
    s048 = next((f.read_text(encoding="utf-8") for f in sorted(CORE.glob("048_*.sql"))), "")
    s050 = next((f.read_text(encoding="utf-8") for f in sorted(CORE.glob("050_*.sql"))), "")
    yield "048 : dernière définition de core.rafraichir_vues", bool(s048) and derniere_def(SIG_VUES) == s048
    for sig in (SIG_BLOQUE, SIG_ECHEC):
        yield f"043 : dernière définition de {sig.split('function ')[1].split('(')[0]}", bool(s043) and derniere_def(sig) == s043
    for sig in (SIG_CRENEAU, SIG_DECISION, SIG_DEMANDE):  # 28/12 : passage de 00:01
        yield f"050 : dernière définition de {sig.split('function ')[1].split('(')[0]}", bool(s050) and derniere_def(sig) == s050
    yield "050 : ligne d'annulation en en-tête (corps de 043 et de 044)", "RETOUR EN ARRIÈRE" in s050.split("\n\n", 1)[0] \
        and "043_rafraichir_pour_passage.sql" in s050.split("\n\n", 1)[0] and "044_rafraichir_passage_basketvibe.sql" in s050.split("\n\n", 1)[0]
    creneau = corps_fonction(s050, SIG_CRENEAU)
    creneaux = tuple(sorted((_t(a), _t(b)) for a, b in
                            re.findall(r"h >= time '(\d\d:\d\d)' and h < time '(\d\d:\d\d)' then return", creneau)))
    yield "créneaux : SQL (core.rafraichir_creneau, 050) = passages.yaml (coupé à minuit)", bool(attendus) and creneaux == attendus
    yield "créneaux : core.rafraichir_bloque(t) = créneau sans levée puis échec (comportement de 042)", \
        "coalesce(core.rafraichir_creneau(p_maintenant, false, null, null), core.rafraichir_echec(p_maintenant))" \
        in corps_fonction(s043, SIG_BLOQUE)
    yield "créneaux : Python (CRENEAUX_BLOQUES) = passages.yaml (coupé à minuit)", tuple(sorted(pq.CRENEAUX_BLOQUES)) == attendus
    yield "créneaux : 23:46 à 00:36 bloqués (alerte de demande bloquée tue), 10:40 ne l'est plus", \
        any(a <= dt.time(23, 50) < b for a, b in pq.CRENEAUX_BLOQUES) and any(a <= dt.time(0, 30) < b for a, b in pq.CRENEAUX_BLOQUES) \
        and not any(a <= dt.time(10, 40) < b for a, b in pq.CRENEAUX_BLOQUES) and not any(a <= dt.time(0, 36) < b for a, b in pq.CRENEAUX_BLOQUES)
    yield "créneaux : Python relit passages.yaml (creneaux_bloques)", \
        hasattr(pq, "creneaux_bloques") and tuple(sorted(pq.creneaux_bloques(fyaml))) == attendus
    yield "attente après échec : 60 min (core.rafraichir_echec)", \
        "d.end_time > p_maintenant - interval '60 minutes'" in corps_fonction(s043, SIG_ECHEC)
    yield from cas_coherence_passage(conf, actifs, s043, pq, s050)

    demande = corps_fonction(s050, SIG_DEMANDE)
    avant = tuple(sorted(_decale(p["heure"], -30) for p in actifs))
    trouves = tuple(sorted(dt.time.fromisoformat(m) for m in
                           re.findall(r"h >= time '(\d\d:\d\d)' and h < time '\d\d:\d\d' then avant", demande)))
    yield "demande avant passage : passage − 30 min pour chaque passage actif, sur l'heure de Paris", \
        bool(avant) and trouves == avant and "at time zone 'Europe/Paris'" in demande
    yield "demande avant passage : seulement si des pages sont en attente (critère : cas_critere_passage)", \
        "p.id > coalesce(e.last_page_id, 0)" in demande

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

    vues = corps_fonction(s048, SIG_VUES)
    yield "rafraichir_vues : heures lues sur les seules pages en attente, puis décision pure", \
        "p.id > coalesce(e.last_page_id, 0)" in vues and "max(p.inserted_at)" in vues and "min(p.inserted_at)" in vues \
        and "core.rafraichir_bloque(now(), false," in vues
    garde = "coalesce(core.rafraichir_creneau(now(), p_force, e.debut_a, e.demande_passage_a), core.rafraichir_echec(now()))"
    yield "rafraichir_vues : verrou 7140001, état, garde du créneau (levée de passage) et des échecs, avant tout calcul", \
        -1 < vues.find("pg_try_advisory_xact_lock(7140001)") < vues.find("select * into e from core.rafraichi_etat") \
        < vues.find(garde) < vues.find("refresh materialized view")
    yield "rafraichir_vues : garde avant le test p_force (s'applique aussi à la demande)", -1 < vues.find(garde) < vues.find("if not p_force")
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
    yield "jobs : aucune commande ni horaire de job modifié par 042 ni 043", \
        all("cron.alter_job" not in s and "cron.schedule" not in s and "cron.unschedule" not in s for s in (s042, s043))
    yield "043 : aucune suppression (drop, truncate ; delete du seul journal de 30 jours)", \
        not re.search(r"\bdrop\b|\btruncate\b", s043, re.I) and re.findall(r"\bdelete from ([a-z_.]+)", s043) == ["core.rafraichi_journal"]
    yield "043 : public.rafraichir_avant_aujourdhui non recréée", "function public.rafraichir_avant_aujourdhui" not in s043
    r041 = (CORE / "041_rafraichir_par_jeu.sql").read_text(encoding="utf-8")
    jobs = re.findall(r"statement_timeout = '(\d+)min'", r041)
    yield "coupure : les deux commandes des jobs à COUPURE_MIN (15 min, 041)", jobs == [str(pq.COUPURE_MIN)] * 2 and pq.COUPURE_MIN == 15
    yield "seuil d'alerte : DUREE_ALERTE_MIN = 13, au-dessus des durées réussies (652 s) et sous la coupure", \
        pq.DUREE_ALERTE_MIN == 13 and 652 < pq.DUREE_ALERTE_MIN * 60 and pq.DUREE_ALERTE_MIN < pq.COUPURE_MIN
    yield "péremption : le passage n'a plus de seuil d'âge (PEREMPTION_H retiré, 15/12) — une page en attente suffit", \
        not hasattr(pq, "PEREMPTION_H") and hasattr(pq, "vues_en_attente")
    import rafraichir_avant_aujourdhui as ra
    max_s = getattr(ra, "MAX_S_DEFAUT", 10 ** 6)
    yield "attente : --max-s par défaut + une pause (20 s) + un appel (30 s) tient dans un appel d'outil de 600 s", max_s + 20 + 30 <= 600
    materialisees, dependances = vues_du_depot()
    yield "vues matérialisées : le parcours des fichiers SQL les trouve (sinon le contrôle suivant ne contrôle rien)", \
        {"core.standing", "core.player_daily"} <= materialisees
    for jeu in ("sixzeroleague", "teamsoccer", "hardwood", "derbymanager"):
        texte = (RACINE / ".claude/skills" / f"{jeu}-aujourdhui" / "SKILL.md").read_text(encoding="utf-8")
        commande = RACINE / "pipelines" / f"aujourdhui_{jeu}.py"
        if commande.exists():  # 28/12 : la commande lit la base elle-même ; rien à attendre si elle ne lit que des vues directes
            lues = lues_par(commande, dependances)
            yield f"{jeu} : la commande ne lit aucune vue matérialisée (sinon : rafraîchir avant de lire)", \
                bool(lues) and not lues & materialisees
            yield f"skill {jeu}-aujourdhui : lance la commande", f"pipelines/aujourdhui_{jeu}.py" in texte
        elif jeu != "hardwood":
            yield f"skill {jeu}-aujourdhui : si la réponse n'est pas « à jour », relancer la même commande", \
                "relance la même commande" in texte


def vues_du_depot():
    """(vues matérialisées, {vue: objets lus}) sur tous les fichiers sql/, toutes définitions confondues (prudent)."""
    materialisees, dependances = set(), {}
    for f in (RACINE / "sql").rglob("*.sql"):
        texte = re.sub(r"--[^\n]*", "", f.read_text(encoding="utf-8"))
        for m in re.finditer(r"create\s+(?:or\s+replace\s+)?(materialized\s+)?view\s+(?:if\s+not\s+exists\s+)?"
                             r"([a-z]+\.[a-z0-9_]+)\b(.*?);", texte, re.S | re.I):
            dependances.setdefault(m.group(2), set()).update(
                re.findall(r"(?:from|join)\s+((?:core|gold|silver)\.[a-z0-9_]+)", m.group(3), re.I))
            if m.group(1):
                materialisees.add(m.group(2))
    return materialisees, dependances


def lues_par(commande: Path, dependances: dict) -> set:
    """Toutes les vues et tables qu'une commande lit, directement ou à travers d'autres vues."""
    lues = set(re.findall(r"(?:from|join)\s+((?:core|gold|silver)\.[a-z0-9_]+)", commande.read_text(encoding="utf-8")))
    pile = list(lues)
    while pile:
        for d in dependances.get(pile.pop(), set()) - lues:
            lues.add(d)
            pile.append(d)
    return lues


def cas_critere_passage():
    """16/12 (044) : un seul contrôle des copies du critère « page en attente » de la demande d'un passage et de son attente.
    Source : docs/attentes/passages.yaml (jeu_du_passage). Copies : public.rafraichir_pour_passage et core.rafraichir_si_demande
    (dernières définitions), passage_quotidien.SQL_ATTENTE et SQL_FRAICHEUR, docs/regles.yaml (passage_critere_rafraichissement).
    Le rafraîchissement automatique (core.rafraichir_vues) garde les 6 jeux de core.rafraichir_jeux()."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import yaml
    import passage_quotidien as pq
    conf = yaml.safe_load((RACINE / "docs/attentes/passages.yaml").read_text(encoding="utf-8")) or {}
    jeu = conf.get("jeu_du_passage")
    yield "critère du passage : passages.yaml jeu_du_passage = basketvibe", jeu == "basketvibe"
    critere = f"p.id > coalesce(e.last_page_id, 0) and lower(p.game) = '{jeu}'"
    for nom, sig in (("public.rafraichir_pour_passage", SIG_RPC), ("core.rafraichir_si_demande", SIG_DEMANDE)):
        corps = corps_fonction(derniere_def(sig), sig)
        yield f"critère du passage : {nom} (dernière définition) = passages.yaml", \
            critere in corps and "rafraichir_jeux" not in corps
    yield "critère du passage : passage_quotidien.SQL_ATTENTE = passages.yaml", \
        critere in pq.SQL_ATTENTE and "rafraichir_jeux" not in pq.SQL_ATTENTE
    yield "critère du passage : passage_quotidien.SQL_FRAICHEUR (rapport de match) = passages.yaml", \
        f"(select max(p.id) from bronze.raw_pages p where lower(p.game) = '{jeu}') as max_page" in pq.SQL_FRAICHEUR
    regle = next((r for r in yaml.safe_load((RACINE / "docs/regles.yaml").read_text(encoding="utf-8"))["regles"]
                  if r["id"] == "passage_critere_rafraichissement"), {})
    yield "critère du passage : docs/regles.yaml = passages.yaml", regle.get("valeur") == jeu
    vues = corps_fonction(derniere_def(SIG_VUES), SIG_VUES)
    yield "critère automatique inchangé : core.rafraichir_vues garde les jeux de core.rafraichir_jeux()", \
        "p.id > coalesce(e.last_page_id, 0) and lower(p.game) = any (core.rafraichir_jeux())" in vues


EXTRACTIONS = ("bv_my_team", "bv_fixtures", "bv_matches", "bv_match_player_stats", "bv_match_tactics", "bv_player_overview",
               "bv_player_training", "bv_training_changes", "bv_player_salary_weekly")  # ordre : chacune après celles qu'elle lit


def cas_extractions():
    """23/12 (047, lot 1) : extractions des ventes matérialisées (docs/etudes/2026-12-23-rafraichissement-30s.md)."""
    s = next((f.read_text(encoding="utf-8") for f in sorted(CORE.glob("047_*.sql"))), "")
    yield "047 : migration présente, retour arrière en tête", bool(s) and "RETOUR EN ARRIÈRE" in s.split("\n\n", 1)[0]
    listes = [tuple(re.findall(r"'(bv_[a-z_]+)'", m)) for m in re.findall(r"array\[([^\]]*'bv_[^\]]*)\]", s)]
    yield "047 : les 9 extractions, même ordre à la création et au recalcul", listes == [EXTRACTIONS, EXTRACTIONS]
    fn = corps_fonction(s, "create or replace function core.rafraichir_extractions(")
    yield "047 : recalcul concurrent puis statistiques et journal", -1 < fn.find("refresh materialized view concurrently silver.%I") \
        < fn.find("analyze silver.%I") and "insert into core.rafraichi_journal" in fn
    vues = corps_fonction(s, SIG_VUES)
    yield "047 : extractions recalculées avant les 8 vues", \
        -1 < vues.find("core.rafraichir_extractions(") < vues.find("refresh materialized view")
    yield "047 : vues silver inchangées pour leurs lecteurs (security_invoker, assistant_ro, index unique)", \
        s.count("security_invoker = true") >= 2 and "grant select on silver.%I to assistant_ro" in s and "create unique index" in s


def cas_pieces():
    """23/12 (048, lot 3) : pièces par jeu (adaptateurs et alertes) matérialisées, recalculées pour les seuls jeux touchés."""
    s = next((f.read_text(encoding="utf-8") for f in sorted(CORE.glob("048_*.sql"))), "")
    yield "048 : migration présente, retour arrière en tête", bool(s) and "RETOUR EN ARRIÈRE" in s.split("\n\n", 1)[0]
    fn = corps_fonction(s, "create or replace function core.rafraichir_pieces(")
    yield "048 : tout recalculé si demandé, sinon les jeux qui ont une page en attente", \
        "where p_tout or c.jeu = any (jeux)" in fn and "r.id > coalesce(p_depuis, 0)" in fn
    vues = corps_fonction(s, SIG_VUES)
    yield "048 : tout recalculé en automatique et au premier rafraîchissement du jour (Paris)", \
        "not p_force or e.debut_a is null" in vues and vues.count("at time zone 'Europe/Paris')::date") == 2
    yield "048 : extractions, puis pièces, puis les 8 vues", \
        -1 < vues.find("core.rafraichir_extractions(") < vues.find("core.rafraichir_pieces(") < vues.find("refresh materialized view")
    yield "048 : les alertes lues par les scripts restent directes ; seule daily_alerts_src lit les copies", \
        "create or replace view gold.daily_alerts_src" in s and not re.search(r"create or replace view gold\.[a-z]+_daily_alerts\b", s)
    pieces = re.findall(r"\('(adapt|gold)', '([a-z_]+)', '([a-z]+)', ([12])\)", s)
    yield "048 : 21 adaptateurs et 5 alertes, chacun avec son jeu", \
        len(pieces) == 26 and sum(x[0] == "adapt" for x in pieces) == 21 and len(set(pieces)) == 26


def cas_types():
    """23/12 (049, lot 4) : une extraction n'est refaite que si une page d'un type qu'elle lit est arrivée ; job à 10 s."""
    s = next((f.read_text(encoding="utf-8") for f in sorted(CORE.glob("049_*.sql"))), "")
    yield "049 : migration présente, retour arrière en tête", bool(s) and "RETOUR EN ARRIÈRE" in s.split("\n\n", 1)[0]
    sig = "create or replace function core.rafraichir_extractions("
    # 29/12 : 053 reprend la fonction sans son delete ; les règles de 049 se contrôlent sur la dernière définition
    fn = corps_fonction(derniere_def(sig), sig)
    yield "053 : même fonction que 049, moins la seule suppression des captures absentes du bronze", bool(fn) and "delete from silver" not in fn \
        and fn.split() == re.sub(r"delete from silver\.bv_fixture_api_t [^;]*;", "", corps_fonction(s, sig)).split()
    lignes = re.findall(r"\('(bv_[a-z_]+)', (\d+), '([^']+)', (true|false)\)", s)
    motifs = {n: m for n, _, m, _ in lignes}
    yield "049 : les 9 extractions, dans l'ordre de 047", tuple(n for n, *_ in sorted(lignes, key=lambda x: int(x[1]))) == EXTRACTIONS
    yield "049 : les 5 qui lisent mon club", {n for n, *_, c in lignes if c == "true"} == \
        {"bv_fixtures", "bv_matches", "bv_match_player_stats", "bv_player_overview", "bv_player_salary_weekly"}
    i = "11111111-1111-1111-1111-111111111111"
    pages = {
        "/auth/me type=schedule": {"bv_my_team"},
        f"/leagues/{i}/seasons/{i}/fixtures type=standings": {"bv_fixtures"},
        f"/leagues/{i}/seasons/{i}/fixtures/round/1 type=standings": set(),
        f"/friendlies/{i}/preview type=friendly": {"bv_matches", "bv_match_player_stats"},
        f"/fixtures/{i}/period-box?period=2 type=match": {"bv_match_player_stats"},
        f"/cup-fixtures/{i}/play-by-play type=match": {"bv_match_player_stats"},
        f"/friendlies/{i}/match-tactics-used type=friendly": {"bv_match_tactics"},
        f"/teams/{i}/overview type=club": {"bv_player_overview", "bv_player_salary_weekly"},
        f"/teams/{i}/training type=training": {"bv_player_training"},
        f"/teams/{i}/training/recent-runs type=training": {"bv_training_changes"},
        f"/players/{i}/season-profile type=player": {"bv_player_salary_weekly"},
        " type=roster_tiles": {"bv_player_salary_weekly"},
        "/transfer-auctions?page=1 type=transfers": set(),
    }
    faux = [u for u, attendu in pages.items()
            if {n for n, m in motifs.items() if re.search(m, "https://basketvibe.com/api/v1" + u if u.startswith("/") else u)} != attendu]
    yield f"049 : chaque type de page refait les seules extractions qui le lisent {faux}", bool(motifs) and not faux
    yield "049 : tout refait en automatique et au premier rafraîchissement du jour (Paris)", \
        "tout := p_decl = 'auto' or e.debut_a is null" in fn and fn.count("at time zone 'Europe/Paris')::date") == 2
    yield "049 : pages de match copiées au fil des arrivées (marge d'id), la copie complète quand tout est refait", \
        "s.capture_id > base" in fn and "- 2000" in fn and "base := 0" in fn and "not exists" in fn
    yield "049 : mon club changé refait ce qui le lit", "x.lit_mon_club and club_change" in fn
    yield "049 : job de demande toutes les 10 s", "cron.schedule('rafraichir-demande', '10 seconds'" in s


# 29/12 (051) : clés retirées des pages de match copiées. Aucune vue ni script ne doit les lire dans silver.bv_fixture_api.
CLES_RETIREES = ("score_momentum", "home_kit", "away_kit", "home_leaders", "away_leaders", "home_recent_form", "away_recent_form",
                 "has_player_avatar", "injury_return_on", "nationality_code", "jersey_number", "height_cm", "weight_kg",
                 "court_position", "action_group")


def cas_pages_purgees():
    """29/12 : l'heure de capture des anciennes pages de match se lit dans la copie permanente, pas dans silver.bv_api (bronze)."""
    for nom in ("fiche_amical_basketvibe", "fiche_ligue_basketvibe"):
        s = (RACINE / "pipelines" / f"{nom}.py").read_text(encoding="utf-8")
        yield f"{nom} : pages de match lues dans silver.bv_fixture_api", "silver.bv_api" not in s and "silver.bv_fixture_api" in s


def cas_allegement():
    """29/12 (051) : les pages de match copiées ne gardent que ce qui est lu (accord de l'utilisateur, « Captures seulement »)."""
    s = next((f.read_text(encoding="utf-8") for f in sorted(CORE.glob("051_*.sql"))), "")
    yield "051 : migration présente, retour arrière en tête", bool(s) and "RETOUR EN ARRIÈRE" in s.split("\n\n", 1)[0]
    yield "051 : la copie passe par core.bv_alleger", "core.bv_alleger(" in s and "create or replace view silver.bv_fixture_api_src" in s
    yield "051 : table vidée puis recopiée sous le verrou du rafraîchissement", \
        -1 < s.find("pg_advisory_xact_lock(7140001)") < s.find("\ntruncate silver.bv_fixture_api_t;") < s.find("\ninsert into silver.bv_fixture_api_t")
    manque = [c for c in CLES_RETIREES if c not in s]
    yield f"051 : toutes les clés prévues sont retirées {manque}", bool(s) and not manque
    lues = []
    for f in [*RACINE.glob("sql/silver/*.sql"), *RACINE.glob("sql/gold/*.sql"), *RACINE.glob("pipelines/*.py")]:
        if f.name.startswith("test_"):
            continue
        texte = f.read_text(encoding="utf-8")
        if f.suffix == ".sql":  # instructions qui lisent la copie
            blocs = [b for b in texte.split(";") if "bv_fixture_api" in b]
        else:  # la ligne qui la nomme et les 6 suivantes
            li = texte.splitlines()
            blocs = ["\n".join(li[i:i + 7]) for i, l in enumerate(li) if "bv_fixture_api" in l]
        vu = "".join(blocs).replace(" ", "")
        lues += [f"{f.name}:{c}" for c in CLES_RETIREES if f"->'{c}'" in vu or f"->>'{c}'" in vu]
    sig = "create or replace function core.bv_sans_fiche("
    d = derniere_def(sig)
    yield "054 : fouls_drawn gardé (lu par test_quarts_play_by_play)", bool(d) and "'fouls_drawn'" not in corps_fonction(d, sig)
    yield f"051 : aucune clé retirée n'est lue par une vue ou un script {lues}", not lues


JEUX = list(cas_pages_purgees()) + list(cas_allegement()) + list(cas_types()) + list(cas_pieces()) +list(cas_extractions()) + list(cas()) + list(cas_memoire()) + list(cas_coherence()) + list(cas_heure_ete_simules()) + list(cas_passage_sql()) \
    + list(cas_critere_passage())

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    echecs = 0
    sautes = [nom for nom, ok in JEUX if ok is SAUTE]
    comptes = [(nom, ok) for nom, ok in JEUX if ok is not SAUTE]
    for nom, ok in JEUX:
        echecs += ok is not SAUTE and not ok
        print(("SAUTÉ " if ok is SAUTE else "OK " if ok else "ECHEC "), nom)
    print(f"{len(comptes) - echecs}/{len(comptes)}" + (f" ({len(sautes)} sauté(s) : sans Postgres local)" if sautes else ""))
    sys.exit(1 if echecs else 0)
