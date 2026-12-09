"""Plan court (09/12) : ligne 🟥 Transferts quand les transferts du jour dépassent 250 000 en cumul (police.SEUIL_GROS_MONTANT)
sans trace de l'agent police pour eux : aucune action avant `dossier.py` puis l'agent police. Données figées.

  python -I pipelines/test_plan_court_police.py
"""
import datetime as dt
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import plan_court as pc  # noqa: E402

JOUR, MAINTENANT = dt.date(2026, 12, 9), dt.datetime(2026, 12, 9, 14, 15)
POLICE = "# police basketvibe — 2026-12-09\n\n## achat — alessandro gentile — 10:55\n"


def plan(*actions):
    return pc.construire({"actions": list(actions)}, {}, JOUR, MAINTENANT, police=POLICE)


def rouge(t):
    return [l for l in t.splitlines() if l.startswith("🟥 Transferts")]


def a(texte, fin=None):
    return (fin, 2, texte, "", "s")


def test_police_d_abord_donne_la_ligne_rouge():
    t = plan(a("Enchère sur Gil Monteiro (SF, PS 56) : police d'abord : python pipelines/dossier.py basketvibe achat"))
    assert rouge(t) and "dossier.py basketvibe" in rouge(t)[0] and "police" in rouge(t)[0], t


def test_cumul_au_dessus_du_seuil_sans_police():
    # deux transferts sous le seuil chacun (150 000 + 120 000 = 270 000 > 250 000), aucun nommé par la police du jour
    t = plan(a("Enchère maximale 150 000 sur Paul Dupont (SG, PS 50)"), a("Vendre Jean Martin : mise en vente à 120 000"))
    assert rouge(t) and "270 000" in rouge(t)[0], t


def test_cumul_sous_le_seuil_ou_couvert_par_la_police():
    assert not rouge(plan(a("Enchère maximale 150 000 sur Paul Dupont (SG, PS 50)")))
    assert not rouge(plan(a("Enchère maximale 959 500 sur Alessandro Gentile (PG, PS 55.4)")))  # police du jour à 10:55


def test_alternatives_comptent_une_fois():
    # « Acheter un SG : A … ; B … » : une seule des deux sera achetée → le plus gros montant de la ligne compte
    t = plan(a("Acheter un SG de note ≥ 53,4 : Mohit Saxena (PS 60.2) : 1 499 999 à l'export, plafond de besoin 1 574 999, à valider"))
    assert rouge(t) and "1 574 999" in rouge(t)[0], t


def test_ligne_rouge_avant_les_decisions():
    t = plan(a("Enchère sur Gil Monteiro (SF, PS 56) : police d'abord : python pipelines/dossier.py basketvibe achat")).splitlines()
    assert t.index(rouge("\n".join(t))[0]) < t.index("Décisions :")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ko = 0
    for n, f in sorted(globals().items()):
        if n.startswith("test_"):
            try:
                f()
                print("OK ", n)
            except (AssertionError, TypeError) as x:
                ko += 1
                print("ECHEC", n, str(x)[:200])
    sys.exit(1 if ko else 0)
