"""Tests de pipelines/fiche_perimee.py (16/12/2026, point 1 : « le plan ne recopie jamais une fiche périmée »).
Fixtures : les deux fiches réelles du passage du 16/12 (jeu_essai/fiche_perimee/), telles qu'elles étaient à 10:40.
Copies de la logique comparées ici : fiche_perimee.perimee (seule règle), etat_jour.construire (état de l'événement),
etat_jour.agents_a_lancer (régénération à la même place), passage_quotidien.a_saisir (section « À saisir aujourd'hui »).
Lancer : python -I pipelines/test_fiche_perimee.py   (code 1 si un cas se trompe)"""
import datetime as dt
import shutil
import sys
import tempfile
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import amical_auto  # noqa: E402
amical_auto.actif = lambda: True  # 18/12 (étape 2) : ce test affirme le comportement d'avant, amical_auto vrai ; le mode faux est dans test_amical_auto
import fiche_perimee as fp  # noqa: E402

FIX = ICI / "jeu_essai" / "fiche_perimee"
AGUIAS = "2026-12-15-tactique-aguias-do-guadiana-16-12.md"
BENYO = "2026-12-15-tactique-amical-benyo-fighters-17-12.md"
M = dt.datetime(2026, 12, 16, 10, 40)
VERROU_AG = dt.datetime(2026, 12, 16, 19, 45)
VERROU_BE = dt.datetime(2026, 12, 17, 7, 45)
NOBLES = {"genre": "amical", "adversaire": "New York Nobles", "coup_envoi": dt.datetime(2026, 12, 16, 8, 0), "joue": True}
LBOYS = {"genre": "amical", "adversaire": "Paris LBoys", "coup_envoi": dt.datetime(2026, 12, 15, 8, 0), "joue": True}
CAPTURE = dt.datetime(2026, 12, 16, 9, 52, 30)
APERCU_AG = dt.datetime(2026, 12, 16, 9, 51, 54)


def lire(nom):
    return (FIX / nom).read_text(encoding="utf-8")


def frais(texte, genere="2026-12-16 10:30", effectif="16/12 09:52", apercu="16/12 09:51"):
    import re
    return re.sub(r"<!-- généré le .*? -->",
                  f"<!-- généré le {genere} Paris ; effectif capturé {effectif} ; aperçu adverse {apercu} -->", texte, count=1)


def cas_regle():
    ag, be = lire(AGUIAS), lire(BENYO)
    e = fp.entete(ag)
    yield "en-tête : « généré le », effectif et aperçu lus (année déduite de « généré le »)", \
        e["genere"] == dt.datetime(2026, 12, 15, 13, 52) and e["effectif"] == dt.datetime(2026, 12, 15, 13, 39) \
        and e["apercu"] == dt.datetime(2026, 12, 15, 13, 39) and e["effectif_txt"] == "15/12 13:39"
    yield "en-tête : fiche sans commentaire → None", fp.entete("J20 : X (16/12)\n## À saisir\n") is None
    r = fp.perimee(ag, "ligue", M, VERROU_AG, roster_capture=CAPTURE)
    yield "(a) fiche du 15/12 13:52 (effectif 15/12 13:39), effectif du 16/12 09:52 en base → périmée", \
        r is not None and "15/12 13:39" in r and "16/12 09:52" in r
    yield "(a) fiche faite après la dernière capture → pas périmée", \
        fp.perimee(frais(ag), "ligue", M, VERROU_AG, roster_capture=CAPTURE, matchs=[NOBLES, LBOYS], apercu_base=APERCU_AG) is None
    yield "(a) même minute que la capture (secondes ignorées) → pas périmée", \
        fp.perimee(frais(ag), "ligue", M, VERROU_AG, roster_capture=dt.datetime(2026, 12, 16, 9, 52, 59)) is None
    yield "(a) capture inconnue (lecture en échec) → aucune conclusion", fp.perimee(ag, "ligue", M, VERROU_AG, roster_capture=None) is None
    r = fp.perimee(ag, "ligue", M, VERROU_AG, matchs=[NOBLES, LBOYS])
    yield "(b) amical joué le 16/12 08:00 après la fiche du 15/12 13:52 → périmée, l'adversaire est nommé", \
        r is not None and "New York Nobles" in r
    yield "(b) un match joué avant la fiche ne compte pas", fp.perimee(ag, "ligue", M, VERROU_AG, matchs=[LBOYS]) is None
    pas_joue = dict(NOBLES, joue=False, coup_envoi=dt.datetime(2026, 12, 16, 10, 0))
    yield "(b) match pas encore fini ni marqué joué → ne compte pas", fp.perimee(ag, "ligue", M, VERROU_AG, matchs=[pas_joue]) is None
    r = fp.perimee(ag, "ligue", M, VERROU_AG, apercu_base=APERCU_AG)
    yield "(c) ligue : aperçu du 16/12 09:51 en base, fiche sur celui du 15/12 13:39 → périmée", r is not None and "aperçu" in r
    yield "(c) amical : l'aperçu n'est jamais comparé", \
        fp.perimee(frais(be, apercu="absent"), "amical", M, VERROU_BE, apercu_base=APERCU_AG) is None
    yield "(c) amical : liste des adversaires arrivée après la fiche → périmée (test de défense absent)", \
        "défense" in str(fp.perimee(frais(be, apercu="absent"), "amical", M, VERROU_BE, adversaires=True))
    yield "(c) amical : test de défense par place (30/12) → la fiche reste bonne quand les noms arrivent", \
        fp.perimee(frais(be, apercu="absent") + "\n| 1er PG | PG | 3 | Rim (5) |\n", "amical", M, VERROU_BE, adversaires=True) is None
    yield "(c) amical : la fiche a déjà les adversaires → pas périmée par eux", \
        fp.perimee(frais(be), "amical", M, VERROU_BE, adversaires=True) is None
    r = fp.perimee(be, "amical", M, VERROU_BE, test_attendu=("E3", "A"))
    yield "(d) amical : test E1 A écrit, E3 A à jouer → périmée", r is not None and "E1 niveau A" in r and "E3 niveau A" in r
    yield "(d) amical : même test → pas périmée", fp.perimee(be, "amical", M, VERROU_BE, test_attendu=("E1", "A")) is None
    yield "(d) amical : test inconnu (expériences illisibles) → aucune conclusion", fp.perimee(be, "amical", M, VERROU_BE) is None
    yield "(d) amical : aucun test en cours attendu alors que la fiche en porte un → périmée", \
        fp.perimee(be, "amical", M, VERROU_BE, test_attendu=None) is not None
    yield "(d) test au niveau unique (E4 habituel) lu", fp.test_ecrit("x\ny\nAdversaire : X — test E4 niveau habituel : y ; z") == ("E4", "habituel")
    tout = dict(roster_capture=CAPTURE, matchs=[NOBLES], apercu_base=APERCU_AG, test_attendu=("E3", "A"))
    yield "après le verrou : jamais périmée (jamais régénérée)", \
        fp.perimee(ag, "ligue", dt.datetime(2026, 12, 16, 19, 46), VERROU_AG, **tout) is None
    yield "verrou inconnu : jamais périmée", fp.perimee(ag, "ligue", M, None, **tout) is None
    yield "fiche sans en-tête : jamais périmée (ancien comportement)", \
        fp.perimee("J20 : X (16/12)\n## À saisir\n", "ligue", M, VERROU_AG, **tout) is None


def _etat_jour_fixture(t, maintenant=M, capture=CAPTURE, copier=True):
    """Base de test : briefs/ avec les deux fiches du 15/12, données du passage du 16/12 10:40 (gold.bv_etat_match réduite).
    copier=False : relit l'état sur les fiches déjà présentes (comme le passage après lancer_tous)."""
    import etat_jour as ej
    if copier:
        (Path(t) / "briefs").mkdir()
        for n in (AGUIAS, BENYO):
            shutil.copy(FIX / n, Path(t) / "briefs" / n)
    cols = ["fixture_id", "competition_kind", "day", "opponent", "home", "played", "my_result", "coup_envoi_paris", "verrou_paris",
            "apercu_paris", "page_paris", "sauvegarde", "saisie_export_paris", "joueurs_saisis"]
    d = {"etat_match": (cols, [
            ("a1", "amical", "2026-12-16", "New York Nobles", True, True, "W", "2026-12-16T08:00:00", "2026-12-16T07:45:00",
             "2026-12-16T09:48:51", "2026-12-16T09:48:51", None, None, None),
            ("l1", "ligue", "2026-12-16", "Águias do Guadiana", False, False, None, "2026-12-16T20:00:00", "2026-12-16T19:45:00",
             "2026-12-16T09:51:54", None, None, None, None),
            ("a2", "amical", "2026-12-17", "Benyo Fighters", True, False, None, "2026-12-17T08:00:00", "2026-12-17T07:45:00",
             None, None, None, None, None)]),
         "roster_capture": (["dernier_paris"], [(capture.isoformat(),)]),
         "ecran_joueurs": (["fixture_id", "joueur", "minutes", "off_focus", "role", "tir", "agress"], []),
         "blessures_match": (["player_id", "name", "injury_return_on", "fixture_id", "competition_kind", "day", "indisponible"], []),
         "fatigue_roster": (["name", "fatigue"], []), "seuil_fatigue": (["seuil_bas"], [(20,)]),
         "prospects": (["rapport_paris"], []), "gold.bv_exports_state": (["ecran", "dernier_paris"], []),
         "a_evaluer": (["n"], [(0,)]), "transferts_recents": (["name"], [])}
    S = {"analyste": None, "cles": [], "cibles": [], "police": ""}
    cfg = ej.charger_config()
    return ej.lignes(ej.construire(d, S, t, maintenant.date(), maintenant, cfg), cfg, maintenant), cfg


def cas_etat_et_saisie():
    """Les trois lecteurs comparés sur la même fixture : état de l'événement, agents à lancer, section « À saisir aujourd'hui »."""
    import etat_jour as ej
    import passage_quotidien as pq
    with tempfile.TemporaryDirectory() as t:
        ls, cfg = _etat_jour_fixture(t)
        lg = next(l for l in ls if l["genre"] == "ligue")
        attendu = fp.perimee(lire(AGUIAS), "ligue", M, VERROU_AG, roster_capture=CAPTURE,
                             matchs=[NOBLES], apercu_base=APERCU_AG)
        yield "état : la ligue Águias (fiche du 15/12) est périmée, même raison que la fonction unique", \
            lg.get("perimee") == attendu and attendu is not None
        yield "état : la fiche périmée repasse « à lancer » (prochain = fiche, consigne « fiche périmée »)", \
            lg["prochain"] == "fiche" and lg["action"] and "périmée" in lg["consigne"]
        prevus = ej.agents_a_lancer(ls, cfg, t, M.date())
        p = next(e for e in prevus if e["id"] == "l1")
        yield "agents : la fiche périmée est à régénérer à la même place (pas « déjà présente »)", \
            p["statut"] == "a_lancer" and p["sortie"] == f"briefs/{AGUIAS}" and p.get("perimee")
        s = pq.a_saisir(ls, M, base=t)
        yield "saisie : aucune fiche périmée recopiée (pas d'Écran 1)", "### Écran 1" not in s
        yield "saisie : la ligne rouge dit « Fiche périmée, ne pas la saisir » avec la raison", \
            s.count("🟥 Fiche périmée, ne pas la saisir : ") == 2 and "16/12 09:52" in s
        # régénération réussie : le générateur réécrit la fiche à la même place
        (Path(t) / "briefs" / AGUIAS).write_text(frais(lire(AGUIAS), genere="2026-12-16 10:41"), encoding="utf-8")
        ls2, _ = _etat_jour_fixture(t, copier=False)
        lg2 = next(l for l in ls2 if l["genre"] == "ligue")
        yield "état : la fiche refaite après la dernière capture n'est plus périmée", lg2.get("perimee") is None and lg2["prochain"] != "fiche"
        s = pq.a_saisir(ls2, M, base=t, refaites={f"briefs/{AGUIAS}": {"ok": True, "raison": None, "avant": "15/12 13:39"}})
        yield "saisie : fiche refaite recopiée, en-tête « fiche refaite le 16/12 10:41 (effectif du 16/12 09:52 au lieu du 15/12 13:39) »", \
            "### Écran 1" in s and "fiche refaite le 16/12 10:41 (effectif du 16/12 09:52 au lieu du 15/12 13:39" in s
        s = pq.a_saisir(ls2, M, base=t, refaites={f"briefs/{AGUIAS}": {"ok": False, "raison": "refusée par le validateur", "avant": "15/12 13:39"}})
        yield "saisie : régénération refusée → pas de tableau recopié, ligne rouge avec la raison", \
            "### Écran 1" not in s and "refusée par le validateur" in s and "🟥 Fiche périmée, ne pas la saisir" in s
    with tempfile.TemporaryDirectory() as t:
        apres = dt.datetime(2026, 12, 16, 19, 50)
        ls, cfg = _etat_jour_fixture(t, maintenant=apres)
        lg = next(l for l in ls if l["genre"] == "ligue")
        yield "après le verrou : pas périmée, aucune régénération prévue", \
            lg.get("perimee") is None and not any(e["id"] == "l1" and e["statut"] == "a_lancer" for e in ej.agents_a_lancer(ls, cfg, t, apres.date()))


def cas_repli():
    """Garde-fou du passage de 10:40 : une exception dans la nouvelle logique retombe sur l'ancien comportement + ligne rouge."""
    import etat_jour as ej
    import passage_quotidien as pq
    vrai = fp.perimee
    try:
        def casse(*a, **k):
            raise RuntimeError("panne simulée")
        fp.perimee = casse
        with tempfile.TemporaryDirectory() as t:
            ls, cfg = _etat_jour_fixture(t)
            lg = next(l for l in ls if l["genre"] == "ligue")
            yield "repli : exception → pas périmée (ancien comportement), erreur portée par la ligne", \
                lg.get("perimee") is None and "panne simulée" in (lg.get("perimee_erreur") or "")
            s = pq.a_saisir(ls, M, base=t)
            yield "repli : la fiche est recopiée comme avant, avec une ligne rouge « contrôle de fiche périmée en échec »", \
                "### Écran 1" in s and "🟥 Contrôle « fiche périmée » en échec" in s
            prevus = ej.agents_a_lancer(ls, cfg, t, M.date())
            yield "repli : aucune régénération déclenchée par l'erreur", \
                all(e["statut"] != "a_lancer" or not e.get("perimee") for e in prevus)
    finally:
        fp.perimee = vrai
    yield "repli : a_saisir ne tombe jamais (état mal formé)", \
        isinstance(pq.a_saisir([{"type": "match", "fiche": "briefs/x.md", "echeance": "pas une date"}], M, base="/nonexistent"), str)


def cas_passage():
    """Passage : l'amical périmé est régénéré à la même place (--sortie), la relance de 16:30 ne l'écarte pas, et le bilan
    des régénérations (refaites) dit réussie ou en échec avec la raison."""
    import subprocess
    import passage_quotidien as pq
    appels = []

    def run(cmd, **kw):
        appels.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, "", "")
    e = {"agent": "tactique", "type": "match", "genre": "amical", "cle": "benyo-fighters-17-12", "statut": "a_lancer",
         "sortie": f"briefs/{BENYO}", "perimee": "test E1 niveau A dans la fiche", "effectif_avant": "14/12 08:58", "id": "a2"}
    pq.generer_amical(e, M.date(), executer=run, base=Path("/b"))
    yield "passage : amical périmé régénéré à la même place (--sortie <fiche>)", \
        appels and "--sortie" in appels[0] and appels[0][appels[0].index("--sortie") + 1] == str(Path("/b") / "briefs" / BENYO)
    appels.clear()
    pq.generer_amical(dict(e, perimee=None), M.date(), executer=run, base=Path("/b"))
    yield "passage : amical non périmé, commande inchangée (sans --sortie)", appels and "--sortie" not in appels[0]
    etats = [{"id": "a2", "arrivee": None}]
    r = pq.filtrer_relance([e], etats, dt.datetime(2026, 12, 16, 10, 40))
    yield "relance : une fiche périmée reste à lancer sans nouveau prérequis", r[0]["statut"] == "a_lancer"
    res = [dict(e, lance=True), dict(e, sortie="briefs/y.md", lance=False, raison="refusée par le validateur"),
           {"agent": "academie", "lance": True, "sortie": "briefs/z.md"}]
    ref = pq.refaites_du_passage(res)
    yield "passage : bilan des régénérations (réussie / en échec avec la raison), seulement les fiches périmées", \
        ref == {f"briefs/{BENYO}": {"ok": True, "raison": None, "avant": "14/12 08:58"},
                "briefs/y.md": {"ok": False, "raison": "refusée par le validateur", "avant": "14/12 08:58"}}
    yield "passage : bilan illisible → vide, jamais d'exception", pq.refaites_du_passage([None, 3]) == {}


CAS = [cas_regle, cas_etat_et_saisie, cas_repli, cas_passage]

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    echecs = 0
    jeux = []
    for c in CAS:
        try:
            jeux += list(c())
        except Exception as x:  # noqa: BLE001
            jeux.append((f"{c.__name__} : exception {type(x).__name__}: {x}", False))
    for nom, ok in jeux:
        echecs += not ok
        print(("OK " if ok else "ECHEC "), nom)
    print(f"{len(jeux) - echecs}/{len(jeux)}")
    sys.exit(1 if echecs else 0)
