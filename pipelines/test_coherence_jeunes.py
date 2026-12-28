"""Une seule liste des jeunes à tester ou à signer (10/12, consigne de l'utilisateur) : le plan court, le détail et la routine
donnent les mêmes « tester » et « signer » ; le plan court ne dit jamais « Décisions : – aucune » au-dessus d'un jeune à tester.

Le 10/12 à 10:11, le plan court écrivait « Décisions : – aucune » (plan_court.py:275-276), puis Lacroix, Hubert et Kupčius
« tester » (plan_court.py:278, lignes_jeunes) : la même décision par deux chemins.

Inventaire du 10/12 (grep « tester / signer / acheter » d'un jeune, hors tests) :
  etat_jour.py:1025-1031    offres_du_jour : jeune du marché sans test → candidat « tester »
  jeunes_d_abord.py:81-92    choisir_tests : fenêtre 3 h / 70 %, puis limite du jour (marché seul)
  etat_jour.py:1105-1107     decisions_achat : « acheter » / « tester » par annonce → détail, table « Qui acheter » (que_faire_blocs.py:539, 565)
  etat_jour.py:1387          lignes_transferts : « tester-<nom> » → détail, « Offres et ventes du jour »
  etat_jour.py:1112          offres_du_jour["jeunes"] = jeunes_d_abord.lignes_jeunes (jeunes_d_abord.py:108) : lu par personne
  aujourdhui.py:1195-1261    academie : verdict_prospect « tester / signer » → action du détail et jeunes_d_abord.ETAT["academie"]
  jeunes_d_abord.py:136-157  lignes_du_jour : limite du jour marché + académie → plan court (aujourdhui.py:1712), routine (passage_quotidien.py:706)
  plan_court.py:275-278      « – aucune » puis lignes_jeunes_court
Après correction : la limite du jour (marché + académie) est appliquée une fois dans choisir_tests ; la liste est calculée une
fois dans aujourdhui.plan (res["jeunes"]) et lue par le plan court et la routine ; plan_court met les « tester / signer » dans
les Décisions.

Données figées du 09/12 15:20 (pipelines/jeu_essai/2026-12-09/marche.json).

  python -I pipelines/test_coherence_jeunes.py
"""
import re
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import aujourdhui as auj  # noqa: E402
import passage_quotidien as pq  # noqa: E402
import plan_court as pc  # noqa: E402
import test_coherence_achats as TA  # noqa: E402

JOUR, MAINTENANT, S = TA.JOUR, TA.MAINTENANT, TA.S
DECIDE = re.compile(r"^- (?:\d\d:\d\d )?(?:Académie, rapport du \d\d/\d\d : )?([^(|]+?) \([^)]*\) : (tester|signer)\b")


def sans_tests_academie(d):
    """Prospects du 03/12 sans test lu : trois « tester » d'académie, plus Estrada (marché) : la limite de 3 tests joue."""
    d = dict(d)
    cols, _ = d["tests_academie"]
    d["tests_academie"] = (cols, [])
    return d


def sorties(d, s=S):
    res = auj.plan(d, {}, JOUR, MAINTENANT, "", s)
    court = pc.construire(res, d, JOUR, MAINTENANT, None, police="", fiches=[])
    detail, _ = auj.rendre_jour(res, d, {}, JOUR, MAINTENANT, s, fait="")
    routine = pq.plan_court_du_passage((d, {}, 0, ""), JOUR, MAINTENANT, s, construire=lambda *a, **k: pc.construire(*a, **k, police="", fiches=[]))
    return court, detail, routine


def decisions(texte):
    """{nom: tester|signer} : lignes « Nom (…) : tester » du plan court ou de la routine, actions d'académie et table « Qui acheter »
    du détail (dernière colonne « tester (jeune) » / « acheter (jeune) »)."""
    res = {}
    for l in texte.splitlines():
        m = DECIDE.match(l.strip())
        if m:
            res[m.group(1).strip()] = m.group(2)
        c = [x.strip() for x in l.strip().strip("|").split("|")] if l.startswith("| ") else []
        if len(c) == 10 and c[0].startswith(("🟥", "🟧")) and c[9].startswith(("tester le potentiel", "signer le jeune")):  # 28/12 : tableau Transferts
            res[c[1]] = "tester" if c[9].startswith("tester") else "signer"
        if len(c) > 3 and c[-1].startswith(("tester (jeune)", "acheter (jeune)")):
            res[c[0]] = "tester" if c[-1].startswith("tester") else "signer"
    return res


def section_decisions(court):
    lignes = court.splitlines()
    i = lignes.index("Décisions :")
    j = next((k for k in range(i + 1, len(lignes)) if not lignes[k].strip()), len(lignes))
    return lignes[i + 1:j]


def test_pas_d_aucune_au_dessus_d_un_jeune_a_tester():
    """Refus de la police sur Gentile : plus aucune enchère ; Estrada (tester) et Masson (signer) restent des décisions."""
    court, _, _ = sorties(TA.charger(), dict(S, refus_police="ne pas acheter alessandro gentile"))
    sec = section_decisions(court)
    assert any(": tester" in l or ": signer" in l for l in sec), sec
    assert "- aucune" not in sec, sec


def test_memes_tester_et_signer_partout_limite_du_jour():
    """3 prospects d'académie à tester + Estrada : limite de 3 tests par jour (marché et académie). Même liste partout."""
    import etat_jour as ej
    lu, rentable = auj.tests_declares_depuis, ej.test_academie_rentable
    auj.tests_declares_depuis = lambda *a, **k: {}  # registres fait-*.md : « test académie : malik masson = high » ignoré ici
    ej.test_academie_rentable = lambda *a, **k: (True, None)  # 10/12 : test supposé rentable (règle testée dans test_test_rentable)
    try:
        court, detail, routine = sorties(sans_tests_academie(TA.charger()))
    finally:
        auj.tests_declares_depuis, ej.test_academie_rentable = lu, rentable
    c, d, r = decisions(court), decisions(detail), decisions(routine)
    assert sum(v == "tester" for v in r.values()) >= 3, f"jeu de données : 3 prospects à tester attendus, routine {r}"
    assert c == r, f"plan court {c} ; routine {r}"
    assert c == d, f"plan court {c} ; détail {d}"
    assert sum(v == "tester" for v in c.values()) <= 3, c


def test_memes_decisions_donnees_du_jour():
    court, detail, routine = sorties(TA.charger())
    c, d, r = decisions(court), decisions(detail), decisions(routine)
    assert c == r == d, f"plan court {c} ; détail {d} ; routine {r}"


def test_une_seule_liste_calculee_une_fois():
    """lignes_du_jour n'est appelé que par aujourdhui.plan ; lignes_jeunes (liste parallèle, lue par personne) n'existe plus."""
    appels = [(f.name, i) for f in ICI.glob("*.py") if not f.name.startswith("test_")
              for i, l in enumerate(f.read_text(encoding="utf-8").splitlines(), 1)
              if re.search(r"lignes_du_jour\(|lignes_jeunes\(", l) and not l.lstrip().startswith("def ")]
    assert len(appels) == 1 and appels[0][0] == "aujourdhui.py", appels


if __name__ == "__main__":
    ko = 0
    tests = [(k, v) for k, v in dict(globals()).items() if k.startswith("test_") and callable(v)]
    for nom, f in tests:
        try:
            f()
            print("OK  ", nom)
        except Exception as e:  # noqa: BLE001
            ko += 1
            print("ÉCHEC", nom, ":", f"{type(e).__name__}: {str(e)[:900]}")
    print(f"{len(tests) - ko}/{len(tests)}")
    sys.exit(1 if ko else 0)
