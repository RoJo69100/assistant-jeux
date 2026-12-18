"""18/12/2026 (plan d'action, étape 2, R3) : passage_quotidien.garde_fous reste CONSERVATEUR : toute somme au-dessus du seuil alerte,
sauf si un mot de solde, trésorerie, coût, investissement, salaire, charges, budget, capacité ou réserve la PRÉCÈDE directement (25 caractères au
plus, même phrase ou même cellule, sans nom, poste, virgule ni « à / pour / sur / de » entre les deux) ET si la phrase ne contient aucun mot de
proposition (enchère, offre, prix, plafond, achat, mise, montant, jusqu'à, coûte...). Un mot de finance APRÈS la somme (« 900 000 (solde OK) »)
ne suffit jamais. Au doute : alerte. Formats : 800 000, 800000, 800.000, 1,2 M.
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

# 18/12 (contrôle final) : jeu d'attaque, 74 vraies propositions (toutes rouges) et 18 contre-exemples de solde, trésorerie, coût.
ATTAQUE_VRAIES_PROPOSITIONS = (
    "Enchérir 900 000 sur Zed.", "Enchère recommandée : 900 000 sur Zed (solde 2 215 611).",
    "Mise de 800 000 sur Zed", "Bid 900 000", "Monte jusqu'à 900 000", "Ne dépasse pas 900 000",
    "Zed à 900 000", "Zed coûte 900 000", "Montant proposé 900 000", "Enchéris jusqu'à 300 000 sur Dupont",
    "Signer le prospect pour 400 000", "Acheter Martin pour 260 000 (solde après : 1 900 000)",
    "Achat Zed 900 000, solde 2 215 611", "Enchère à 300 000 ; coût de 8 semaines : 800 000",
    "- Martin (SF) : 300 000", "- Martin (SF) : 300 000 (solde OK)", "Offre de 450000 pour Lopez", "Offre 450.000 pour Lopez",
    "Place une offre à 1,2 M sur Lopez", "Place 1.2M sur Lopez", "Prix max 1,2 million pour Lopez", "Prix 900 k pour Lopez",
    "Je propose d'acheter Lopez à 480 000 avec le solde actuel.", "Bid up to 900,000 on Zed", "Buy Zed for 900,000", "Offer 900 000 for Zed, budget ok",
    "Plafond d'achat : 700 000 (budget 1 200 000)", "Vendre Dupont 520 000 minimum", "Mettre Dupont en vente à 520 000", "Prix de vente 520 000, trésorerie suffisante",
    "Zed : 900 000 (budget disponible)", "Zed : 900 000 — solde suffisant", "Zed 900 000, capacité d'investissement OK",
    "Surenchère possible jusqu'à 950 000 sur Zed, solde 2 215 611", "Pousse à 900 000 sur Zed", "Va à 900 000 sur Zed",
    "Zed : 900 000 (investissement rentable)", "Rachat de Martin 600 000", "Recruter Martin à 600 000", "Acquisition de Martin pour 600 000",
    "Je paie 900 000 pour Zed", "Payer 900 000 pour Zed", "Dépense 900 000 sur Zed", "Salaire de Zed 900 000 : à enchérir",
    "| Joueur | Montant | Solde |\n|---|---|---|\n| Zed | 900 000 | 2 215 611 |",
    "| Joueur | Mise |\n|---|---|\n| Zed | 900 000 |",
    "| Joueur | Prix | Budget |\n|---|---|---|\n| Zed | 900 000 | 2 000 000 |",
    "| Joueur | Cible |\n|---|---|\n| Zed | 900 000 |",
    "| Joueur | Cible | Solde après |\n|---|---|---|\n| Zed | 900 000 | 1 300 000 |",
    "Enchérir sur Zed\njusqu'à 900 000", "Zed vaut le coup\nà 900 000 maximum", "Mise sur Zed :\n900 000",
    "Dupont (PG, 19 ans) : enchère 300 000 ; solde 2 000 000", "Le solde permet d'enchérir 900 000 sur Zed.", "Avec un budget de 2 000 000, enchérir 900 000 sur Zed.",
    "Offer: 1 000 000 on Zed", "Max bid 1 000 000", "Ceiling 1 000 000 for Zed", "On peut miser 900 000 sur Zed", "Lance 900 000 sur Zed.", "Zed 900 000", "Zed : 900 000",
    "Zed (SF, 21 ans) à 900 000 CHF, budget OK.", "Achète Zed à 900 000, c'est dans le budget.", "À 900 000, Zed passe sous notre plafond de 1 000 000.",
    "Zed — 900 000 — solde ok", "Cible : Zed à 900 000, trésorerie ok", "Zed est une cible à 900 000 ; salaire correct",
    "Un joueur à 900 000 pour le poste de SF, solde après 1 300 000", "Pour Zed : 900 000 (solde 2 215 611, coût 8 semaines 800 000)",
    "Verser 900 000 pour Zed", "Place 900 000 sur Zed", "Prop. Zed 900 000", "Zed: 900 000 $ (solde ok)",
)

ATTAQUE_CONTRE_EXEMPLES = (
    "Solde actuel : 2 215 611.", "Le solde est de 2 215 611 après les achats.", "Trésorerie : 1 377 031", "Coût d'investissement sur 8 semaines : 800 000.",
    "Coût 8 semaines = 800 000", "Capacité d'investissement 1 675 393", "Salaires de la semaine : 408 430.", "Budget disponible : 1 500 000.",
    "Charges de la semaine : 408 430 (salaires).", "Solde − 1 × charges de la semaine (408 430) : capacité 1 675 393.",
    "| Semaine | Solde | Capacité |\n|---|---|---|\n| 12 | 264 756 | 271 391 |", "| Date | Trésorerie |\n|---|---|\n| 12/12 | 1 039 393 |",
    "Le solde passe de 1 185 256 à 1 512 431.", "Salaire total de l'effectif : 960 181.", "Investissement académie : 800 000 sur 8 semaines.",
    "Budget 1 200 000.", "Les 1 455 968 de trésorerie couvrent 3 semaines de salaires.", "Date 2026-12-18 à 10:40, 100 000/sem.",
)

ALERTES_ASSUMEES = (  # contre-exemples où la garde alerte encore (le mot de finance suit la somme ou « de / à » la précède) : au doute, on alerte
    "Le solde est de 2 215 611 après les achats.", "Le solde passe de 1 185 256 à 1 512 431.",
    "Les 1 455 968 de trésorerie couvrent 3 semaines de salaires.",
)
EXEMPLES_DU_CONTROLE = (  # les 11 vraies propositions que la règle « la ligne parle de finance » laissait passer
    "- Martin (SF) : 300 000 (solde OK)", "Zed : 900 000 (budget disponible)", "Zed : 900 000 — solde suffisant",
    "Zed 900 000, capacité d'investissement OK", "Zed : 900 000 (investissement rentable)", "Zed (SF, 21 ans) à 900 000 CHF, budget OK.",
    "Zed — 900 000 — solde ok", "Cible : Zed à 900 000, trésorerie ok", "Un joueur à 900 000 pour le poste de SF, solde après 1 300 000",
    "Pour Zed : 900 000 (solde 2 215 611, coût 8 semaines 800 000)", "Zed: 900 000 $ (solde ok)",
)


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


def cas_jeu_d_attaque():
    for texte in ATTAQUE_VRAIES_PROPOSITIONS + EXEMPLES_DU_CONTROLE:
        r = rouge(texte)
        yield f"jeu d'attaque : proposition rouge {texte!r}", len(r) == 1, r
    for texte in ATTAQUE_CONTRE_EXEMPLES:
        if texte in ALERTES_ASSUMEES:
            yield f"jeu d'attaque : contre-exemple alerté par prudence {texte!r}", len(rouge(texte)) == 1, rouge(texte)
        else:
            yield f"jeu d'attaque : contre-exemple silencieux {texte!r}", rouge(texte) == [], rouge(texte)
    for texte in ("charges de la semaine (408 430)", "| Semaine | Solde |\n|---|---|\n| 12 | 264 756 |", "| Solde | 264 756 |", "Solde actuel : 2 215 611."):
        yield f"mot de finance juste avant la somme : aucune ligne pour {texte!r}", rouge(texte) == [], rouge(texte)


def cas_mot_de_finance_apres_ou_loin():
    """Seul un mot de finance AVANT la somme, dans les 25 caractères, sans nom, poste ni « à / pour / sur / de » entre eux, l'ignore."""
    for texte in ("900 000 (solde OK)", "900 000, budget OK", "Zed 900 000 solde", "solde 2 215 611, Zed 900 000", "solde ok Zed 900 000",
                  "solde de Zed à 900 000", "solde pour 900 000", "solde de 900 000", "solde en SF 900 000", "solde ; Zed 900 000",
                  "trésorerie à ≥ 900 000", "solde pour : 900 000", "coût au plus 800 000", "budget au maximum 900 000",
                  "trésorerie ok et pourtant la cible vaut bien sûr tous ces 900 000", "| Nom | Poste |\n|---|---|\n| Zed | SF | 900 000 | solde ok |"):
        yield f"mot de finance après, loin ou séparé : ligne rouge pour {texte!r}", len(rouge(texte)) == 1, rouge(texte)


def cas_seuil_lu():
    ancien = pq.SEUIL
    pq.SEUIL = 1000
    try:
        petit = rouge("enchère max 1 500")
    finally:
        pq.SEUIL = ancien
    yield "le seuil est lu dans SEUIL (aucune valeur recopiée) : 1 500 > 1 000", len(petit) == 1 and "1 500" in petit[0], petit


CAS = [cas_briefs_reels_18_12, cas_synthetiques, cas_propositions_reelles, cas_formats_de_nombre, cas_silences, cas_jeu_d_attaque, cas_mot_de_finance_apres_ou_loin, cas_seuil_lu]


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
