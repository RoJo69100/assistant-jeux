"""18/12/2026 (plan d'action, étape 2, R3) : passage_quotidien.garde_fous reste CONSERVATEUR : toute somme au-dessus du seuil alerte,
sauf si sa phrase ou sa ligne de tableau parle clairement de solde, trésorerie, coût, investissement, salaire, budget ou capacité ET ne contient
aucun mot de proposition (enchère, offre, prix, plafond, achat, mise, montant, jusqu'à, coûte...). Au doute : alerte. Formats : 800 000, 800000, 800.000, 1,2 M.
Le 18/12, il avait lu 800 000 (coût de 8 semaines d'investissement) et 2 215 611 (solde) dans le brief d'académie et écrit une ligne rouge.
  python -I pipelines/test_garde_fous_sommes.py   (code 1 si un cas se trompe ; sans base)
"""
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import passage_quotidien as pq  # noqa: E402

BRIEFS = ICI.parent / "outputs" / "basketvibe" / "briefs"


def rouge(texte, police=""):
    return pq.garde_fous(texte, police)


def cas_briefs_reels_18_12():
    for nom in ("2026-12-18-academie-academie-17-12.md", "2026-12-18-tactique-amical-canidelo-20-12.md"):
        t = (BRIEFS / nom).read_text(encoding="utf-8")
        yield f"brief réel du 18/12 {nom} : aucune ligne rouge", rouge(t) == [], rouge(t)
    t = (BRIEFS / "2026-12-18-academie-academie-17-12.md").read_text(encoding="utf-8")
    yield "le brief d'académie contient bien 800 000 et 2 215 611 (le test porte sur la bonne faute)", "800 000" in t and "2 215 611" in t


def cas_synthetiques():
    yield "« Enchère maximum 800 000 sur X » : ligne rouge", len(rouge("Enchère maximum 800 000 sur X")) == 1
    yield "« solde projeté 2 245 672 » : aucune ligne", rouge("solde projeté 2 245 672") == []
    yield "coût d'investissement 800 000 : aucune ligne", rouge("Garder 100 000/sem. : coût 8 semaines = 800 000") == []
    yield "trésorerie et salaires : aucune ligne", rouge("trésorerie 1 900 000 ; salaires de la semaine 420 000") == []
    yield "prix d'achat, offre, plafond : ligne rouge", all(len(rouge(t)) == 1 for t in
                                                        ("prix d'achat 300 000", "offre de 300 000", "plafond 480 000", "acheter à 300 000"))
    yield "tableau « Prix attendu » : ligne rouge (existant)", len(rouge("| Nom | Prix attendu |\n|---|---|\n| Zed (PF) | 300 000 |")) == 1
    yield "tableau « Solde » : aucune ligne", rouge("| Nom | Solde |\n|---|---|\n| Club | 300 000 |") == []
    yield "une proposition et un solde dans la même ligne : seule la proposition compte", \
        "480 000" in rouge("solde 2 215 611 ; enchère max 480 000 sur Zed")[0] and "2 215 611" not in rouge("solde 2 215 611 ; enchère max 480 000 sur Zed")[0]
    yield "trace de la police du jour : rien", rouge("enchère max 800 000", "verdict police") == []
    yield "somme sans aucun mot (doute) : ligne rouge, comme main", len(rouge("jauge 2 215 611 points")) == 1

VRAIES_PROPOSITIONS = (  # 18/12 (contrôle adverse G2) : toutes doivent rester rouges
    "Mise de 800 000 sur Zed", "Bid 900 000", "Monte jusqu'à 900 000", "Ne dépasse pas 900 000", "Zed à 900 000", "Zed coûte 900 000",
    "Montant proposé 900 000", "Enchéris jusqu'à 300 000 sur Dupont", "Signer le prospect pour 400 000",
    "Acheter Martin pour 260 000 (solde après : 1 900 000)", "Achat Zed 900 000, solde 2 215 611",
    "Enchère à 300 000 ; coût de 8 semaines : 800 000", "- Martin (SF) : 300 000", "* Zed (PF) : 480 000 (SF)",
    "| Nom | Montant |\n|---|---|\n| Zed | 900 000 |", "| Nom | Mise |\n|---|---|\n| Zed | 800 000 |",
    "| Nom | Poste | Offre |\n|---|---|---|\n| Zed | PF | 300 000 |", "| Zed | 900 000 |",
    "Enchère maximum\n800 000 sur Zed", "Tu peux payer\nZed 400 000", "Vends Zed pour 900 000", "Dépense 500 000 sur Zed",
    "Revente de Burke après 1 semaine : 95 % de 545 000 (hors salaire)", "Enchère 480 000,00 sur Zed", "Si gagné : 650 000 laissent 330 000 de marge de revente",
)
FORMATS = ("Enchère max 800000", "Enchère max 800.000", "Enchère max 800,000", "Enchère max 1,2 M", "Enchère max 1.2M",
           "Enchère max 1,2 million", "Enchère max 900 k", "Enchère max 900k", "Enchère max 800 000", "Enchère max 800 000",
           "Enchère max 1 200 000")
SILENCES = ("solde projeté 2215611", "trésorerie 1,9 M", "budget 1.900.000", "salaires de la semaine 420 000", "capacité 900 000",
            "Coût d'investissement : 800 000", "| Nom | Solde |\n|---|---|\n| Club | 2 215 611 |",
            "| Poste | Trésorerie |\n|---|---|\n| Club | 1 900 000 |", "Aucune somme > 250 000 : pas de « police requise »",
            "Garder 100 000/sem. : coût 8 semaines = 800 000", "solde 2 215 611 ; enchère max 100 000 sur Zed",
            "date 2026-12-18, version 4.12.1, 18.12.2026, 12:30, jauge 93,4 %, 300 points")


def cas_propositions_reelles():
    for t in VRAIES_PROPOSITIONS:
        yield f"proposition réelle gardée rouge : {t!r}", len(rouge(t)) == 1, rouge(t)


def cas_formats_de_nombre():
    for t in FORMATS:
        r = rouge(t)
        yield f"format de nombre détecté : {t!r}", len(r) == 1, r


def cas_silences():
    for t in SILENCES:
        yield f"solde, trésorerie, coût, budget : aucune ligne pour {t!r}", rouge(t) == [], rouge(t)
    r = rouge("solde 2 215 611 ; enchère max 480 000 sur Zed")
    yield "ligne rouge : la proposition seule est citée", len(r) == 1 and "480 000" in r[0] and "2 215 611" not in r[0], r
    r = rouge("Enchère maximum :\nsolde 2 215 611, 800 000")
    yield "phrase coupée : le mot de proposition de la ligne d'avant compte", len(r) == 1, r


def cas_seuil_lu():
    ancien = pq.SEUIL
    pq.SEUIL = 1000
    try:
        petit = rouge("enchère max 1 500")
    finally:
        pq.SEUIL = ancien
    yield "le seuil est lu dans SEUIL (aucune valeur recopiée) : 1 500 > 1 000", len(petit) == 1 and "1 500" in petit[0], petit


CAS = [cas_briefs_reels_18_12, cas_synthetiques, cas_propositions_reelles, cas_formats_de_nombre, cas_silences, cas_seuil_lu]


def main():
    ok = ko = 0
    for cas in CAS:
        try:
            for r in cas():
                if r[1]:
                    ok += 1
                else:
                    ko += 1
                    print(f"ÉCHEC {r[0]} {r[2] if len(r) > 2 else ''}"[:600])
        except Exception as x:  # noqa: BLE001
            ko += 1
            print(f"ÉCHEC {cas.__name__} : {type(x).__name__} {x}"[:600])
    print(f"{ok}/{ok + ko}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.exit(main())
