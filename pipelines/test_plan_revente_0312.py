"""09/12 : les « Enchère maximale » du bloc des affaires (gold.bv_market_bargains, règle du 12/11 : 95 % du p25) suivent la règle
de revente du 03/12 (etat_jour.candidat_revente : p25 des comparables × 0,95 − 2 semaines de salaire, / 1,25, marge ≥ 100 000,
au plus 25 % de la capacité) et la décision de la police du jour (« ne pas acheter <nom> »).
Cas réel du 09/12 14:15 : Gentile affiché à 959 500 (legacy) alors que la règle du 03/12 donne 659 040, plafonné à 378 494, et que
la police de 10:55 avait conclu « ne pas acheter » ; Monteiro et Vieira (moins de 10 ventes comparables) rejetés par la règle.
Données figées de la base du 09/12 (lecture seule) : ventes PG 22-25 ans de Gentile et en-têtes des vues."""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aujourdhui as auj  # noqa: E402
import test_aujourdhui as ta  # noqa: E402

FIN = "2026-11-07T10:00:00"
# 10 ventes PG 22-25 ans à PS 55,4 ± 2 (p25 = 920 000 sur la base du 09/12 ; valeurs réduites au même p25)
VENTES = [("PG", "22-25", ps, fee) for ps, fee in [(54.0, 410000), (54.5, 900000), (55.0, 920000), (55.2, 920000), (55.6, 1000000),
                                                    (56.0, 1100000), (56.5, 1200000), (57.0, 1300000), (57.2, 1500000), (53.6, 1785000)]]
CAP = 1513977


def donnees(annonces=True, ventes=True):
    d = ta.figees(**{
        "gold.bv_agenda": (ta.AGENDA[0], []),
        "gold.finance_health": (["capacite_invest"], [(CAP,)]),
        "gold.bv_market_bargains": (["name", "position", "ps", "ref_n", "ref_reliable", "bid_ceiling_resale", "resale_margin_p25",
                                     "ends_paris", "price_now"], [
            ("Alessandro Gentile", "PG", 55.4, 12, True, 959500, 800000, FIN, 150000),
            ("Gil Monteiro", "SF", 56.0, 9, True, 717250, 600000, FIN, 26250)])})
    d["annonces_actives"] = None  # requête lue mais en échec (délai dépassé)
    if annonces:
        d["annonces_actives"] = (["auction_id", "name", "position", "age", "ps", "price_now", "ends_paris", "est_weekly_salary"], [
            ("a1", "Alessandro Gentile", "PG", 25, 55.4, 150000, FIN, 25100),
            ("a2", "Gil Monteiro", "SF", 26, 56.0, 26250, FIN, 24300)])
    if ventes:
        d["prix_cases_revente"] = (["position", "age_band", "ps", "fee"], VENTES)
    return d


def actions(d, police=""):
    S = ta.sources_essai()
    S["police"] = police
    return [a for a in auj.plan(d, {}, ta.JOUR, ta.SOIR, "", S)["actions"] if "Gentile" in a[2] or "Monteiro" in a[2]]


def cas():
    vu = "## achat — Alessandro Gentile — 10:55\n- Décision : enchère au plus 400 000\n"  # police du jour qui couvre Gentile (seuil 250 000)
    a = actions(donnees(), police=vu)
    g = [x[2] for x in a if "Gentile" in x[2]]
    yield "plafond de Gentile = règle du 03/12 plafonnée à 25 % de la capacité (378 494), pas 959 500", \
        g == ["Enchère maximale 378 494 sur Alessandro Gentile (PG, PS 55.4)"]
    yield "Monteiro rejeté par la règle du 03/12 (aucune ventes comparable) : aucune ligne", not [x for x in a if "Monteiro" in x[2]]
    det = next((x[3] for x in a if "Gentile" in x[2]), "")
    yield "détail : revente nette et règle du 03/12 citées", "règle du 03/12" in det and "823 800" in det
    p = actions(donnees(), police="## achat — Alessandro Gentile — 10:55\n- Décision : ne pas acheter Alessandro Gentile\n")
    yield "police du jour « ne pas acheter » : aucune ligne d'enchère", not p
    s = actions(donnees(annonces=False), police=vu)
    yield "annonce illisible : plafond inconnu, aucun montant", \
        [x[2] for x in s if "Gentile" in x[2]] == ["Enchère sur Alessandro Gentile (PG, PS 55.4) : plafond inconnu (annonces_actives illisible)"]


if __name__ == "__main__":
    ok = 0
    res = list(cas())
    for nom, v in res:
        print(("OK  " if v else "ÉCHEC ") + nom)
        ok += bool(v)
    print(f"{ok}/{len(res)}")
    sys.exit(0 if ok == len(res) else 1)
