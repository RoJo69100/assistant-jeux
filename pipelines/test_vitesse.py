"""31/12, « les tests étaient très longs » : les deux calculs les plus lents et la fin d'étape ne refont plus le même travail.

Chaque accélération est vérifiée sans chronomètre (nombre d'évaluations), avec le même résultat qu'avant."""
import itertools
import random
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))

import etat_jour as ej  # noqa: E402


def _exhaustif(joueurs, fits, impose):
    """L'ancien calcul : toutes les permutations de joueurs ET de places."""
    slots = [s for s in ej.SLOTS_CINQ if not impose or s != impose[0]]
    best = (-1.0, {})
    k = min(len(slots), len(joueurs))
    for choix in itertools.permutations(joueurs, k):
        for places in itertools.permutations(slots, k):
            tot = sum(fits.get((p, s), (None, 0.0))[1] for p, s in zip(choix, places))
            if tot > best[0]:
                best = (tot, dict(zip(places, choix)))
    return (best[0] + (impose[1] if impose else 0.0)), best[1]


class _Compte(dict):
    lus = 0

    def get(self, cle, defaut=None):
        self.lus += 1
        return super().get(cle, defaut)


def test_meilleur_cinq_meme_resultat_sans_doublons():
    h = random.Random(1)
    for n, impose in ((8, None), (8, (ej.SLOTS_CINQ[2], 60.0)), (5, None), (3, None)):
        joueurs = list(range(n))
        fits = _Compte({(p, s): (None, float(h.randint(0, 4))) for p in joueurs for s in ej.SLOTS_CINQ})  # ex aequo fréquents
        attendu = _exhaustif(joueurs, fits, impose)
        fits.lus = 0
        assert ej._meilleur_cinq(joueurs, fits, impose) == attendu, (n, impose)
        places = 5 - bool(impose)
        k = min(places, n)
        affectations = len(list(itertools.combinations(joueurs, k))) * len(list(itertools.permutations(range(places), k)))
        assert fits.lus == affectations * k, (fits.lus, affectations * k)


def test_saison_tennis_simulee_une_fois_par_releve():
    import aujourdhui_tenniswebmanager as twm
    appels, vrai = [], twm.saison2.simuler
    twm.saison2.simuler = lambda cle, essais=6000, **k: appels.append((cle, essais)) or vrai(cle, essais=essais, **k)
    try:
        nom = next(iter(twm.JOUEURS))
        a = twm.lignes_saison2(nom, 80, essais=20)
        b = twm.lignes_saison2(nom, 80, essais=20)
        assert a == b and len(appels) == 1, appels
        twm.lignes_saison2(nom, 40, essais=20)  # énergie différente : nouveau calcul
        assert len(appels) == 2, appels
    finally:
        twm.saison2.simuler = vrai


def test_fin_d_etape_en_parallele():
    import tempfile
    import threading

    import fin_etape
    with tempfile.TemporaryDirectory() as d:
        dossier = Path(d)
        for nom in ("test_a.py", "test_b.py"):
            (dossier / nom).write_text(f"print({nom!r})\n", encoding="utf-8")
        barriere, vrai = threading.Barrier(2, timeout=10), fin_etape.derniere_ligne
        fin_etape.derniere_ligne = lambda cwd, f: barriere.wait() is not None and vrai(cwd, f)
        try:
            sorties = fin_etape.lignes_tests(dossier, sorted(dossier.glob("test_*.py")))  # bloque si lancés un par un
        finally:
            fin_etape.derniere_ligne = vrai
    assert sorties == ["test_a.py", "test_b.py"], sorties


def main() -> int:
    ko = 0
    tests = [v for k, v in globals().items() if k.startswith("test_")]
    for t in tests:
        try:
            t()
            print("OK   ", t.__name__)
        except Exception as x:  # noqa: BLE001
            ko += 1
            print("ECHEC", t.__name__, ":", type(x).__name__, str(x)[:300])
    print(f"{len(tests) - ko}/{len(tests)}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
