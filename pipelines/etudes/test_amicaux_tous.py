"""Tests de pipelines/etudes/amicaux_tous.py (sans base). Lancer : python -I pipelines/etudes/test_amicaux_tous.py (code 1 si KO).

Point 1 : raison unique par amical, agressivité par quart, statuts « avant » identiques à aujourdhui.verifier.
"""
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import amicaux_tous as at  # noqa: E402
import aujourdhui as auj  # noqa: E402

J = dt.date


def ligne(jour, page=True, tactique=True, reglage=True, ecran=True, agress=2, zone="Perimeter", tir=0, primary=0, uniforme=True):
    r = {"fixture_id": f"f{jour}", "match_day": str(jour), "opponent": f"Adv{jour}", "agress_uniforme": uniforme,
         "agress_cran": agress if uniforme else None, "zone": zone, "tir_cran4_joueurs": tir, "primary_quarts": primary}
    return {"fixture_id": f"f{jour}", "jour": jour, "opponent": f"Adv{jour}", "page": page, "tactique": tactique,
            "reglage": r if reglage else None, "ecran": ecran}


def fait(id_, niv, jour, adv=None):
    return {"id": id_, "niveau": niv, "jour": jour, "fichier": "x",
            "cle": {"nom": adv, "date": jour, "jour": jour, "fichier": "x"} if adv else None}


def cas():
    conf = at.charger_conf()
    debut = J(2026, 11, 10)
    yield "raison : avant debut prime sur page absente", at.raison(ligne(J(2026, 11, 9), page=False), None, debut) == "avant debut"
    yield "raison : page absente", at.raison(ligne(J(2026, 11, 21), page=False), None, debut) == "page absente"
    yield "raison : tactique absente", at.raison(ligne(J(2026, 11, 24), tactique=False, reglage=False), None, debut) == "tactique absente"
    yield "raison : sans balise, avec sa précision", at.raison(ligne(J(2026, 12, 1)), None, debut, "x") == "sans balise (x)"
    yield "raison : non conforme cite la dimension", \
        at.raison(ligne(J(2026, 12, 1)), ("E1", "B", "non conforme : agressivité"), debut) == "réglage non conforme : agressivité"
    yield "raison : compté = oui", at.raison(ligne(J(2026, 12, 1)), ("E1", "A", "compté"), debut) == "oui"
    yield "raison : expérience pas ouverte = autre", \
        at.raison(ligne(J(2026, 11, 28)), ("E5", "A", "pas ouverte : E1 non terminée"), debut).startswith("autre")
    # agressivité par quart lue dans les cinq et les consignes
    tac = {"player_directives": json.dumps([{"player_id": i, "defense_tier": 0 if i == 1 else 2} for i in range(1, 7)]),
           "lineup_by_quarter": json.dumps([[1, 2, 3, 4, 5], [2, 3, 4, 5, 6], [2, 3, 4, 5, 6], [2, 3, 4, 5, 6], [1]])}
    q = at.agress_quarts(tac)
    yield "agressivité par quart : 4 quarts, prolongation ignorée", q == ["02222", "22222", "22222", "22222"]
    yield "texte : non uniforme = détail par quart", at.texte_agress(q) == "Q1 02222 Q2 22222 Q3 22222 Q4 22222"
    yield "texte : uniforme = « cran 2 partout »", at.texte_agress(["22222"] * 4) == "cran 2 partout"
    # statuts « avant » = aujourdhui.verifier, y compris lignes répétées et expérience suivante fermée
    joues = [ligne(J(2026, 11, d))["reglage"] for d in (14, 18, 19, 20)]
    joues[3]["agress_cran"] = 4
    joues[2]["zone"] = "Middle"
    faits = [fait("E1", "A", J(2026, 11, 14), "Adv2026-11-14")] + [fait("E1", "A", J(2026, 11, 18), "Adv2026-11-18") for _ in range(5)] + \
        [fait("E5", "B", J(2026, 11, 19), "Adv2026-11-19"), fait("E1", "B", J(2026, 11, 20), "Adv2026-11-20")]
    ex = {"file": conf["experiences"], "faits": faits, "debut": debut}
    st = at.statuts_actuels(ex, joues)
    n = sum(1 for s in st.values() if s[2] == "compté")
    yield "avant : 3 comptés (lignes répétées comptées une fois) = verifier", n == 3 == auj.verifier(ex, joues)["E1"]["verifies"]
    yield "avant : E5 du 19/11 = pas ouverte (E1 à 3 sur 4)", st["f2026-11-19"][2] == "pas ouverte : E1 non terminée"
    # experiences_deduites lit les lignes répétées : E1 « finie » pour lui, d'où plus aucune balise E1 (cause de l'arrêt)
    ls = [ligne(J(2026, 11, 28))]
    ded = at.deductions(ls, conf, faits)
    yield "règle du 18/11 : avec 7 lignes E1 au registre, un amical neutre est étiqueté E5:A, jamais E1:A", ded["f2026-11-28"] == ("E5", "A")
    yield "sans balise : écran non contrôlé", at.pourquoi_sans_balise(ligne(J(2026, 12, 1), ecran=None), None, conf) == \
        "écran sauvegardé non contrôlé"


def main() -> int:
    res = list(cas())
    for nom, ok in res:
        print(("OK  " if ok else "KO  ") + nom)
    ko = sum(not ok for _, ok in res)
    print(f"{len(res) - ko}/{len(res)}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.exit(main())
