"""Tests de pipelines/conseils_basketvibe.py (étape 1d-i bis) : format, numérotation, enregistrement idempotent, types a à e, reprise.

  python -I pipelines/test_conseils_basketvibe.py
"""
import copy
import json
import sys
import tempfile
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import conseils_basketvibe as cs  # noqa: E402

FIX = ICI / "jeu_essai" / "rapport_match"
CLES = {"id", "date", "match", "reglage", "critere", "statut", "verdict"}
CLES_CRIT = {"type", "mesure", "vue", "comparaison", "seuil", "fenetre"}


def cas_fichier():
    tous = cs.charger()
    yield "conseils.yaml : champs du format", all(CLES <= set(c) for c in tous)
    yield "statuts permis", all(c["statut"] in cs.STATUTS for c in tous)
    yield "critère machine : champs du format", all(CLES_CRIT <= set(k) for c in tous if isinstance(c["critere"], list) for k in c["critere"])
    yield "sinon « à écrire »", all(c["critere"] == "à écrire" for c in tous if not isinstance(c["critere"], list))
    ids = [c["id"] for c in tous]
    yield "ids uniques", len(ids) == len(set(ids))
    yield "repris : C-149, C-174, C-177, C-178, C-180, C-182", {"C-149", "C-174", "C-177", "C-178", "C-180", "C-182"} <= set(ids)
    yield "learnings.md non réécrit (C-186 toujours présent)", "| C-186 |" in cs.JOURNAL.read_text(encoding="utf-8")


def cas_numerotation():
    yield "après le plus grand C-nnn de learnings.md", cs.prochain_id([], "| C-186 | x\n| C-128b |") == "C-187"
    yield "après le plus grand de conseils.yaml", cs.prochain_id([{"id": "C-190"}], "| C-186 |") == "C-191"


def cas_enregistrer():
    with tempfile.TemporaryDirectory() as t:
        f, j = Path(t) / "c.yaml", Path(t) / "l.md"
        j.write_text("| C-186 | x |\n", encoding="utf-8")
        m = {"competition": "ligue", "jour": "2026-12-05", "adversaire": "X", "journee": 15}
        b = [{"match": m, "reglage": "Intense sur A", "critere": cs.crit_intense("A")}]
        ids = cs.enregistrer(b, "2026-12-03", "fiche_ligue", f, j)
        yield "premier id C-187", ids == ["C-187"]
        yield "même fiche régénérée : pas de doublon", cs.enregistrer(copy.deepcopy(b), "2026-12-03", "fiche_ligue", f, j) == ["C-187"]
        b2 = [{"match": m, "reglage": "Intense sur B", "critere": cs.crit_intense("B")}]
        ids2 = cs.enregistrer(b2, "2026-12-04", "fiche_ligue", f, j)
        tous = cs.charger(f)
        vieux = next(c for c in tous if c["id"] == "C-187")
        yield "fiche changée : nouveau conseil, l'ancien « non testé » (remplacé)", ids2 == ["C-188"] and vieux["statut"] == "non testé" \
            and "remplacé par C-188" in vieux["detail"][0]


def cas_types():
    d = json.loads((FIX / "povoa-riptide-02-12.json").read_text(encoding="utf-8"))
    mon = next(a for a in d["adverses"] if a["name"].endswith("Monteiro"))
    att = round(36 * mon["pts"] / mon["min"] - mon["pts36_saison"], 1)
    yield "a : pts/36 match − saison", cs.mesurer(cs.crit_intense("Monteiro")[1], d)[0] == att
    yield "b : marge Q4 = −4", cs.evaluer(cs.crit_quart(4, -3), d)[0] is False
    yield "c : minutes max (tous)", cs.evaluer(cs.crit_minutes_max(), d)[0] is True
    k = cs.crit("d", "part de tirs", "silver", "<", 100, joueur="Monteiro")
    yield "d : part de tirs", cs.evaluer(k, d)[0] is True
    yield "e : focus saisi", cs.evaluer(cs._foc("Monteiro", "intense"), d)[0] is True
    x = copy.deepcopy(d)
    for j in x["joueurs"]:
        j["defense_tier"] = 2.0
    k = cs.crit("e", "agressivité", "gold.bv_match_player_lines.defense_tier", "=", 2, champ="defense_tier", joueur="tous")
    yield "e : defense_tier uniforme", cs.evaluer(k, x)[0] is True
    next(j for j in x["joueurs"] if float(j["min"] or 0) > 0)["defense_tier"] = 4.0
    yield "e : defense_tier mixte = non", cs.evaluer(k, x)[0] is False
    yield "critère à écrire : non testé", cs.juger({"critere": "à écrire"}, d) == ("non testé", ["critère à écrire"])


def cas_generateurs():
    import fiche_amical_basketvibe as fa
    import fiche_ligue_basketvibe as fl
    c = fl.charger_config()
    d = json.loads((ICI / "jeu_essai" / "fiche_ligue" / "povoa-riptide-02-12-2026-12-01-1917.json").read_text(encoding="utf-8"))
    cinq, _, jeunes = fl.plan(d, c)
    b = fl.conseils_fiche(d, c, cinq, jeunes)
    yield "ligue : un conseil Intense (types e et a) sur la cible de la fiche", b[0]["reglage"].startswith("Intense (4) sur Monteiro") \
        and [k["type"] for k in b[0]["critere"]] == ["e", "a"]
    yield "ligue : un conseil par quart de jeunes (type b ≥ −3, minutes type e)", [x["critere"][0]["quart"] for x in b[1:]] == [2, 3] \
        and all(x["critere"][0]["seuil"] == -3 and x["critere"][1]["type"] == "e" for x in b[1:])
    yield "ligue : match visé", b[0]["match"] == {"competition": "ligue", "jour": "2026-12-02", "adversaire": d["match"]["opponent"],
                                                  "journee": d["match"]["round_no"]}
    yield "ligue : fonction pure", fl.conseils_fiche(copy.deepcopy(d), c, cinq, jeunes) == b
    ca = fa.charger_config()
    a = json.loads((ICI / "jeu_essai" / "fiche_amical" / "benyo-30-11-1155.json").read_text(encoding="utf-8"))
    import yaml
    from aujourdhui_sources import FICHIER_EXPERIENCES
    conf = yaml.safe_load(FICHIER_EXPERIENCES.read_text(encoding="utf-8"))
    fermee = Path(tempfile.mkdtemp()) / "experiences.yaml"
    fermee.write_text(yaml.safe_dump({**conf, "tests_en_pause": {"depuis": "2026-12-28"}}, allow_unicode=True), encoding="utf-8")
    yield "amical : file fermée (tests_en_pause) → aucun test, donc aucun conseil", fa.test_du_match(a, fermee) is None
    rouverte = Path(tempfile.mkdtemp()) / "experiences.yaml"
    rouverte.write_text(yaml.safe_dump(conf, allow_unicode=True), encoding="utf-8")
    t = fa.test_du_match(a, rouverte)
    x = fa.conseils_fiche(a, ca, t, fa.reglages(t, ca["fiche"]))
    yield "amical : test → agressivité saisie (e) et minutes max (c)", len(x) == 1 and [k["type"] for k in x[0]["critere"]] == ["e", "c"]
    reg = dict(fa.reglages(t, ca["fiche"]), zone="Rim")
    yield "amical : zone hors neutre → critère zone", [k.get("champ") for k in fa.conseils_fiche(a, ca, t, reg)[0]["critere"]][1] == "zone"
    yield "amical : aucun test → aucun conseil", fa.conseils_fiche(a, ca, None, reg) == []


def cas_menage():
    base = [{"id": "C-001", "date": "2026-11-18", "critere": "à écrire", "statut": "ouvert"},
            {"id": "C-002", "date": "2026-11-19", "critere": "à écrire", "statut": "ouvert"},
            {"id": "C-003", "date": "2026-11-01", "critere": [cs.crit_minutes_max()], "statut": "ouvert"},
            {"id": "C-004", "date": "2026-11-01", "critere": "à écrire", "statut": "conforme"}]
    x = copy.deepcopy(base)
    clos = cs.clore_sans_verdict(x, "2026-12-03")
    yield "sans critère et > 14 jours : clos sans verdict (motif, date)", clos == ["C-001"] and x[0]["statut"] == "clos sans verdict" \
        and x[0]["motif"] and x[0]["verdict"] == "2026-12-03"
    yield "14 jours pile, critère machine ou déjà jugé : inchangés", [c["statut"] for c in x[1:]] == ["ouvert", "ouvert", "conforme"]
    yield "rien supprimé", [c["id"] for c in x] == [c["id"] for c in base]
    tous = cs.charger()
    yield "conseils.yaml : aucun ouvert sans critère de plus de 14 jours", not cs.clore_sans_verdict(copy.deepcopy(tous), "2026-12-03")
    yield "conseils.yaml : clos sans verdict gardés avec motif", any(c["statut"] == "clos sans verdict" and c.get("motif") for c in tous)


def cas_zone():
    import rapport_match_basketvibe as rm
    yield "zone : Perimeter (1), Middle (3), Rim (5)", [rm.zone_jouee(11, 1, z) for z in (1, 3, 5)] == ["Perimeter", "Middle", "Rim"]
    yield "zone : plusieurs zones = mixte ; aucun réglage = inconnu", rm.zone_jouee(11, 2, 1) == "mixte" and rm.zone_jouee(0, 0, None) is None
    d = json.loads((FIX / "povoa-riptide-02-12.json").read_text(encoding="utf-8"))
    d["match"]["zone_jouee"] = "Rim"
    yield "critère zone jugé : Rim = Rim", cs.evaluer(cs.crit_zone("Rim"), d)[0] is True
    d["match"]["zone_jouee"] = "Perimeter"
    yield "critère zone jugé : Perimeter ≠ Rim", cs.evaluer(cs.crit_zone("Rim"), d)[0] is False
    d["match"]["zone_jouee"] = None
    yield "zone non lue : non testé", cs.evaluer(cs.crit_zone("Rim"), d)[0] is None
    q = []

    def faux(sql):
        q.append(sql)
        if "area_step" in sql:
            return ["nb", "nb_zones", "zone_min"], [(14, 1, 5)]
        if "from gold.bv_match_report" in sql:
            m = json.loads((FIX / "povoa-riptide-02-12.json").read_text(encoding="utf-8"))["match"]
            return list(m), [tuple(m.values())]
        return [], []
    m = rm.lire_donnees(__import__("datetime").date(2026, 12, 2), "Póvoa Riptide", executer=faux, journal=Path(tempfile.mkdtemp()) / "c.yaml")
    yield "rapport.lire_donnees : zone lue (Rim)", m["match"]["zone_jouee"] == "Rim"


def cas_generateurs_critere():
    import fiche_ligue_basketvibe as fl
    c = fl.charger_config()
    for f in sorted((ICI / "jeu_essai" / "fiche_ligue").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        cinq, _, jeunes = fl.plan(d, c)
        yield f"{f.stem} : tout conseil généré a un critère machine", all(
            isinstance(x["critere"], list) and x["critere"] for x in fl.conseils_fiche(d, c, cinq, jeunes))


def cas_fraicheur():
    """1.1 (03/12, migration n° 1) : gold.bv_match_report lit une vue matérialisée ; périmée → rafraîchissement demandé et attendu."""
    demandes = []
    etats = iter(["vues périmées : gold.bv_match_report_m 0.5 h", None])
    r = cs.garantir_vue_fraiche(None, demander=lambda s: demandes.append(s), perimee=lambda ex: next(etats))
    yield "fraîcheur : vue périmée → rafraîchissement demandé (attente 720 s)", r is True and demandes == [720]
    demandes.clear()
    r = cs.garantir_vue_fraiche(None, demander=lambda s: demandes.append(s), perimee=lambda ex: None)
    yield "fraîcheur : vue à jour → rien demandé", r is False and demandes == []
    try:
        cs.garantir_vue_fraiche(None, demander=lambda s: None, perimee=lambda ex: "vues périmées : x")
        yield "fraîcheur : attente dépassée → exception", False
    except cs.VuePerimee as x:
        yield "fraîcheur : attente dépassée → message exact", str(x) == "vue périmée, rafraîchissement en cours"
    yield "fraîcheur : vue surveillée = gold.bv_match_report_m, 12 min au plus", cs.VUE_MAT == "gold.bv_match_report_m" \
        and cs.ATTENTE_MAX_S == 12 * 60
    import passage_quotidien as pq
    yield "fraîcheur : la vue est dans VUES_MAT du passage", cs.VUE_MAT in pq.VUES_MAT
    cmd = []
    cs._demander(720, executer=lambda c, **k: cmd.append((c, k)))
    yield "fraîcheur : demande = rafraichir_avant_aujourdhui.py --attendre --max-s 720", bool(cmd) \
        and cmd[0][0][-3:] == ["--attendre", "--max-s", "720"] and cmd[0][0][2].endswith("rafraichir_avant_aujourdhui.py") \
        and cmd[0][1]["timeout"] >= 720
    perime = []
    cs._perimee(lambda q: perime.append(q) or (["rafraichi_a", "last_page_id", "max_page", "maintenant"],
                                                [["2026-12-03T10:00:00+00:00", 100, 101, "2026-12-03T10:05:00+00:00"]]))
    yield "fraîcheur : une page arrivée 5 min après le rafraîchissement suffit (plafond 0 h)", \
        cs._perimee(lambda q: (["rafraichi_a", "last_page_id", "max_page", "maintenant"],
                               [["2026-12-03T10:00:00+00:00", 100, 101, "2026-12-03T10:05:00+00:00"]])) is not None \
        and cs._perimee(lambda q: (["rafraichi_a", "last_page_id", "max_page", "maintenant"],
                                   [["2026-12-03T10:00:00+00:00", 101, 101, "2026-12-03T10:05:00+00:00"]])) is None


def cas_ouverts_mesurables():
    """04/12 : tout conseil ouvert a un critère machine valide, ou une raison « non mesurable » ; jugement sur les réglages réels."""
    tous = cs.charger()
    ouv = [c for c in tous if c["statut"] == "ouvert"]
    # 15/12 : le motif écrit par `ajouter --critere-a-ecrire` est dans motif_critere (C-197 du 11/12), non_mesurable vient des reprises
    yield "ouverts : critère machine ou non_mesurable / motif_critere motivé", all(
        isinstance(c["critere"], list) or len((c.get("non_mesurable") or c.get("motif_critere") or "").strip()) >= cs.MOTIF_MIN
        for c in ouv)
    yield "ouverts avec critère : match visé et types valides", all(
        c.get("match") and all(k["type"] in cs.TYPES for k in c["critere"]) for c in ouv if isinstance(c["critere"], list)
        # conseil d'entraînement (critères « g ») : jugé à son échéance, pas sur un match
        and not (c.get("echeance") and all(k["type"] == "g" for k in c["critere"])))
    c130 = next(c for c in tous if c["id"] == "C-130")  # conseil cran 4 / Perimeter ; joué : cran 2, zone Middle (bv_amical_reglage 22/11)
    base = {"joueurs": [{"name": "Baron", "min": 36, "defense_tier": 2, "over_36": 0}], "adverses": []}
    yield "C-130 : cran 2 et zone Middle jouées = non conforme", cs.juger(c130, {**base, "match": {"zone_jouee": "Middle"}})[0] == "non conforme"
    c184 = next(c for c in tous if c["id"] == "C-184")  # E5 : zone Rim, jouée « mixte » le 03/12 (bv_amical_reglage)
    yield "C-184 (E5) : zone mixte jouée ≠ Rim = non conforme", cs.juger(c184, {**base, "match": {"zone_jouee": "mixte"}})[0] == "non conforme"
    yield "donnée absente = non testé, jamais conforme", cs.juger(c130, {"match": {"zone_jouee": None}, "joueurs": [], "adverses": []})[0] == "non testé"


def main():
    ok = ko = 0
    for gen in (cas_fichier, cas_numerotation, cas_enregistrer, cas_types, cas_generateurs, cas_menage, cas_zone, cas_generateurs_critere,
                cas_fraicheur, cas_ouverts_mesurables):
        for nom, res in gen():
            ok, ko = ok + bool(res), ko + (not res)
            if not res:
                print("ÉCHEC", nom)
    print(f"{ok}/{ok + ko}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
