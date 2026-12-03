"""Test d'acceptation de l'étape 1 du moteur unique (03/12) : conseils exécutables Hockey Nation.

- outputs/hockeynation/conseils.yaml contient les deux conseils repris des TESTS, avec critère machine ;
- rejeu de 2 matchs PRO figés (jeu_essai/hockeynation/conseils/pro-2026-12-03.json, tiré de la base en lecture seule) ;
- le cycle est commun (pipelines/conseils.py) : enregistrer est idempotent ; a_echeance lit l'échéance en matchs.
Lancer : python -I pipelines/test_conseils_hockeynation.py
"""
import json
import sys
import tempfile
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import conseils as co  # noqa: E402
import hockeynation_mesures as hm  # noqa: E402

FIX = json.loads((ICI / "jeu_essai" / "hockeynation" / "conseils" / "pro-2026-12-03.json").read_text(encoding="utf-8"))
CFG = co.config("hockeynation")
SHIFT, PP = "Plan de jeu PRO (lineup A) : shift length court", "PP1 LW : Hakkarainen"


def du_fichier():
    tous = co.charger(CFG["fichier"])
    yield "conseils.yaml : deux conseils repris, ouverts, avec critère machine", len(tous) == 2 and all(
        c["statut"] in co.STATUTS and isinstance(c["critere"], list) and c["critere"] for c in tous)
    yield "conseils.yaml : numérotation après le C-062 de learnings.md", [c["id"] for c in tous] == ["C-063", "C-064"]
    yield "conseils.yaml : sources citées (TESTS, test_shift, C-059)", any("test_shift" in s for s in tous[0]["sources"]) \
        and any("C-059" in s for s in tous[1]["sources"])
    yield "conseils.yaml : échéances reprises (10 matchs depuis le 29/10, 5 depuis le 02/11)", \
        [(c["echeance"]["matchs"], c["echeance"]["depuis"]) for c in tous] == [(10, "2026-10-29"), (5, "2026-11-02")]
    yield "conseils.yaml : seuils repris (court = 0, verdict réussi, Hakkarainen, PP ≥ 20 %)", \
        [k["seuil"] for c in tous for k in c["critere"]] == [0, "réussi", "Hakkarainen", 20]
    # 03/12 : jugés à la fin de leur fenêtre sur la base réelle (hockeynation_mesures.py --juger)
    yield "conseils.yaml : C-063 clos sans verdict (comparaison court contre normal impossible)", tous[0]["statut"] == \
        "clos sans verdict" and "comparaison impossible" in tous[0]["motif"] and tous[0]["fin_fenetre"] == "2026-11-11"
    yield "conseils.yaml : C-064 conforme, limite 20,0 % pour 20 %, PK sans seuil écrit", tous[1]["statut"] == "conforme" and any(
        "conforme, limite : 20,0 % pour un seuil de 20 %, échantillon trop petit pour conclure" in x for x in tous[1]["detail"]) \
        and "infériorité (PK) : sans seuil écrit" in tous[1]["detail"] and tous[1]["fin_fenetre"] == "2026-11-08"


def rejeu():
    tous = {c["reglage"].split(" (")[0].split(" —")[0]: c for c in co.charger(CFG["fichier"])}
    shift = next(c for r, c in tous.items() if r.startswith("Plan de jeu"))
    pp = dict(next(c for r, c in tous.items() if r.startswith("PP1 LW")), statut="ouvert", hors_critere=["infériorité (PK) : sans seuil écrit"])
    a, b = (hm.donnees_du_match(FIX, g) for g in FIX["rejoues"])
    # 03/12 (correction) : jugement sur la fenêtre (co.juger_fenetre), le réglage lu sur chaque match de la fenêtre.
    sa, sb = co.juger_fenetre(shift, a, hm), co.juger_fenetre(shift, b, hm)
    pa, pb = co.juger_fenetre(pp, a, hm), co.juger_fenetre(pp, b, hm)
    yield "08/11 shift : fenêtre incomplète (6/10) → non testé, pas de verdict", sa[0] == "non testé" and sa[1] == [
        "fenêtre incomplète : 6/10 matchs"] and not sa[2]["complete"]
    yield "02/12 shift : fenêtre finie le 11/11, court constant ; aucun « normal » prouvé → comparaison impossible, clôture", \
        sb[0] == "non testé" and "= 0 sur les 10 matchs prouvés des 10" in sb[1][1] and "comparaison impossible" in (sb[2]["cloture"] or "")
    yield "08/11 PP : fin de fenêtre, Hakkarainen prouvé, 5/25 = 20 % → conforme, limite", pa[0] == "conforme" and "5/25" in pa[1][2] \
        and "conforme, limite : 20,0 % pour un seuil de 20 %, échantillon trop petit pour conclure" in pa[1][2] \
        and "infériorité (PK) : sans seuil écrit" in pa[1]
    yield "02/12 PP (Bélanger saisi après la fenêtre) : rejeu = verdict de la fin de fenêtre, jamais non conforme", pb == pa
    yield "rejeu pur : mêmes verdicts au second passage", co.juger_fenetre(pp, b, hm) == pb


def variante(releves=None, serie=None):
    return {"serie": serie if serie is not None else FIX["serie"], "releves": releves if releves is not None else FIX["releves"]}


def fenetres():
    """Les quatre cas de la fenêtre (1.1) sur fixtures figées dérivées de la fixture réelle."""
    pp = next(c for c in co.charger(CFG["fichier"]) if c["reglage"].startswith("PP1 LW"))
    pp = dict(pp, statut="ouvert", hors_critere=["infériorité (PK) : sans seuil écrit"])
    fin, apres = "f55f0624-633c-4be2-a39e-b4afa5101508", "264b6f41-3dd5-409d-b248-52f88307de8e"
    s, det, info = co.juger_fenetre(pp, hm.donnees_du_match(variante(), fin), hm)
    yield "fenêtre complète, réglage constant → conforme, fin au 08/11", s == "conforme" and info["fin"] == "2026-11-08"
    # réglage modifié : Bélanger exporté le 07/11 (dans la fenêtre), après les exports Hakkarainen du 04/11
    rel = [dict(r, pp1_lw="Darryl Bélanger") if r["captured_at"] >= "2026-11-07" else r for r in FIX["releves"]]
    s2, det2, _ = co.juger_fenetre(pp, hm.donnees_du_match(variante(rel), apres), hm)
    yield "fenêtre avec réglage modifié le 07/11 → « réglage modifié », jamais non conforme", s2 == "réglage modifié" and any(
        "le 07/11" in x for x in det2)
    rel3 = [dict(r, pp1_lw="Darryl Bélanger") for r in FIX["releves"]]
    yield "réglage jamais appliqué (Bélanger tout du long) → non conforme", co.juger_fenetre(
        pp, hm.donnees_du_match(variante(rel3), fin), hm)[0] == "non conforme"
    serie = [m for m in FIX["serie"] if m["scheduled_at"] < "2026-11-06"]
    s4, det4, info4 = co.juger_fenetre(pp, hm.donnees_du_match(variante(serie=serie), serie[-1]["game_id"]), hm)
    yield "fenêtre incomplète (4/5) → non testé, raison dite", s4 == "non testé" and det4 == ["fenêtre incomplète : 4/5 matchs"] \
        and not info4["complete"]
    yield "rejeu après la fin de la fenêtre = verdict de la fin de fenêtre", co.juger_fenetre(
        pp, hm.donnees_du_match(variante(), apres), hm) == (s, det, info)
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "c.yaml"
        co.ecrire([dict(c, statut="ouvert", detail=[], verdict=None) for c in co.charger(CFG["fichier"])], f, hm.ENTETE)
        r1 = co.juger_echeances(f, hm.donnees_du_match(FIX, apres), hm, "2026-12-03", hm.ENTETE)
        yield "cycle : C-063 clos sans verdict (comparaison impossible), C-064 conforme", r1 == {
            "C-064": "conforme", "C-063": "clos sans verdict"} and "comparaison impossible" in co.charger(f)[0]["motif"]
        yield "cycle : rejeu = aucun nouveau verdict", co.juger_echeances(f, hm.donnees_du_match(FIX, apres), hm, "2026-12-04",
                                                                           hm.ENTETE) == {}
        g = Path(t) / "d.yaml"
        co.ecrire([dict(c, statut="ouvert", detail=[], verdict=None) for c in co.charger(CFG["fichier"])], g, hm.ENTETE)
        r3 = co.juger_echeances(g, hm.donnees_du_match(FIX, FIX["rejoues"][0]), hm, "2026-12-03", hm.ENTETE)
        yield "cycle : au 08/11, C-064 jugé (fenêtre finie), C-063 reste ouvert (6/10)", r3 == {"C-064": "conforme"} and \
            co.charger(g)[0]["statut"] == "ouvert"


def cycle():
    with tempfile.TemporaryDirectory() as t:
        f, j = Path(t) / "c.yaml", Path(t) / "learnings.md"
        j.write_text("| C-062 | …", encoding="utf-8")
        ids = co.enregistrer(hm.CONSEILS_INITIAUX, "2026-12-03", hm.SOURCE, f, j, hm.ENTETE)
        yield "cycle : enregistrer numérote après le journal", ids == ["C-063", "C-064"]
        yield "cycle : enregistrer est idempotent", co.enregistrer(hm.CONSEILS_INITIAUX, "2026-12-03", hm.SOURCE, f, j, hm.ENTETE) == ids
        tous = co.charger(f)
        jeux = [{"equipe": "PRO", "game_type": m["game_type"], "my_result": m["my_result"], "scheduled_at": m["scheduled_at"]}
                for m in FIX["serie"]]
        ech = hm.a_echeance(tous, jeux)
        yield "cycle : les deux conseils sont à échéance au 02/12 (27 et 26 matchs de ligue)", [(e[0], e[2]) for e in ech] == [
            ("C-063", 27), ("C-064", 26)]
        yield "cycle : avant le 5e match depuis le 02/11, pas d'échéance PP", [e[0] for e in hm.a_echeance(tous, jeux[:6])] == []
        co.appliquer({"C-064": ("non conforme", ["x"])}, "2026-12-03", f, hm.ENTETE)
        yield "cycle : un conseil jugé n'est plus à échéance", [e[0] for e in hm.a_echeance(co.charger(f), jeux)] == ["C-063"]


def main():
    ok = ko = 0
    for gen in (du_fichier, rejeu, fenetres, cycle):
        for nom, res in gen():
            ok, ko = ok + bool(res), ko + (not res)
            print(("OK  " if res else "ÉCHEC ") + nom)
    print(f"{ok}/{ok + ko}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
