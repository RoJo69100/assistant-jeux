"""18/12/2026 (plan d'action, étape 2, R3) : passage_quotidien.garde_fous ne signale que les sommes qui ressemblent à une proposition de
transfert (enchère, offre, prix, plafond, achat, maximum) ; coût d'investissement, solde, trésorerie, salaires et budget sont ignorés.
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
    yield "somme sans mot de transfert : aucune ligne", rouge("jauge 2 215 611 points") == []


def cas_seuil_lu():
    ancien = pq.SEUIL
    pq.SEUIL = 1000
    try:
        petit = rouge("enchère max 1 500")
    finally:
        pq.SEUIL = ancien
    yield "le seuil est lu dans SEUIL (aucune valeur recopiée) : 1 500 > 1 000", len(petit) == 1 and "1 500" in petit[0], petit


CAS = [cas_briefs_reels_18_12, cas_synthetiques, cas_seuil_lu]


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
