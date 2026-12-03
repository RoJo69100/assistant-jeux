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


def rejeu():
    tous = {c["reglage"].split(" (")[0].split(" —")[0]: c for c in co.charger(CFG["fichier"])}
    shift = next(c for r, c in tous.items() if r.startswith("Plan de jeu"))
    pp = next(c for r, c in tous.items() if r.startswith("PP1 LW"))
    a, b = (hm.donnees_du_match(FIX, g) for g in FIX["rejoues"])
    sa, sb = co.juger(shift, a, hm.mesurer), co.juger(shift, b, hm.mesurer)
    pa, pb = co.juger(pp, a, hm.mesurer), co.juger(pp, b, hm.mesurer)
    yield "08/11 shift : court saisi et prouvé ; verdict à 6/10 matchs → non testé", sa[0] == "non testé" and "= 0 (attendu = 0) : oui" in sa[1][0]
    yield "02/12 shift : court saisi ; test_shift indéterminé (aucun match « normal » prouvé) → non testé", \
        sb[0] == "non testé" and "indéterminé" in sb[1][1]
    yield "08/11 PP : Hakkarainen en PP1 LW, PP 5/25 = 20 % sur les 5 matchs → conforme", pa[0] == "conforme" and "5/25" in pa[1][1]
    yield "02/12 PP : Bélanger en PP1 LW → non conforme", pb[0] == "non conforme" and "= Bélanger" in pb[1][0]
    yield "rejeu pur : mêmes verdicts au second passage", co.juger(pp, b, hm.mesurer) == pb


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
    for gen in (du_fichier, rejeu, cycle):
        for nom, res in gen():
            ok, ko = ok + bool(res), ko + (not res)
            print(("OK  " if res else "ÉCHEC ") + nom)
    print(f"{ok}/{ok + ko}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
