"""09/12 : la revente suit la règle du 03/12 (etat_jour.candidat_revente : p25 des comparables × 0,95 − 2 semaines de salaire, / 1,25,
marge ≥ 100 000, au plus 25 % de la capacité) et la décision de la police du jour (« ne pas acheter <nom> »).
Cas réel du 09/12 14:15 : Gentile affiché à 959 500 (gold.bv_market_bargains, règle du 12/11) alors que la règle du 03/12 donne
659 040, plafonné à 378 494, et que la police de 10:55 avait conclu « ne pas acheter ».

Remplacement du 09/12 (règle « Un seul calcul du prix d'achat, lu partout », docs/regles-utilisateur.md, 2026-12-09) : l'ancien
bloc des affaires de aujourdhui.plan (gold.bv_market_bargains, plafond_revente_0312) est supprimé ; ces cas lisent maintenant
etat_jour.decisions_achat (res["achats"]) et la ligne Transferts du moteur, sur les données réelles figées du 09/12 15:14
(pipelines/jeu_essai/2026-12-09/marche.json, celles de test_coherence_achats.py). Le cas Monteiro (moins de 10 ventes
comparables) n'est pas dans ces données : la règle des 10 ventes est testée par test_etat_jour.py (candidat_revente)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aujourdhui as auj  # noqa: E402
import test_coherence_achats as tc  # noqa: E402

GENTILE = "Alessandro Gentile"


def plan(refus="", illisible=None):
    d = dict(tc.charger())
    if illisible:
        d[illisible] = None  # requête lue mais en échec (délai dépassé)
    return auj.plan(d, {}, tc.JOUR, tc.MAINTENANT, "", dict(tc.S, refus_police=refus))


def decision(res, nom=GENTILE):
    return next((x for x in res["achats"]["decisions"].values() if x["nom"] == nom), None)


def cas():
    r = plan()
    g = decision(r)
    yield "plafond de Gentile = règle du 03/12 plafonnée à 25 % de la capacité (378 494), pas 959 500", \
        g is not None and (g["decision"], g["plafond"], g["motif"]) == ("acheter", 378494, "revente")
    t = next((x for x in r["transferts"] if GENTILE in x), "")
    yield "ligne Transferts : revente nette et règle du 03/12 citées, enchère max 378 494", \
        t.startswith("revente : Alessandro Gentile") and "enchère max 378 494" in t and "revente nette 823 800" in t and "959 500" not in t
    p = plan(refus="ne pas acheter alessandro gentile")
    gp = decision(p)
    yield "police du jour « ne pas acheter » : décision ignorer, aucune ligne Transferts", \
        gp is not None and gp["decision"] == "ignorer" and "police" in gp["raison"] and not [x for x in p["transferts"] if GENTILE in x]
    s = plan(illisible="annonces_actives")
    yield "annonce illisible : inconnu, aucun plafond ni aucune ligne Transferts", \
        s["achats"]["inconnu"] is not None and "annonces_actives illisible" in s["achats"]["inconnu"] and not s["achats"]["decisions"] \
        and not [x for x in s["transferts"] if GENTILE in x]
    yield "aucune action « Enchère maximale » hors du moteur (bloc des affaires supprimé)", \
        not [a for a in r["actions"] if a[2].startswith(("Enchère maximale", "Enchère sur"))]


if __name__ == "__main__":
    ok = 0
    res = list(cas())
    for nom, v in res:
        print(("OK  " if v else "ÉCHEC ") + nom)
        ok += bool(v)
    print(f"{ok}/{len(res)}")
    sys.exit(0 if ok == len(res) else 1)
