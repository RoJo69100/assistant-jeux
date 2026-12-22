"""Règle d'achat du 22/12/2026 : cinq réel, jeunes du futur, coupes sans fatigue. Sans base. python -I pipelines/test_achat_cinq.py"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etat_jour as ej  # noqa: E402
import fiche_ligue_basketvibe as fl  # noqa: E402
import prospective as pr  # noqa: E402

P = ("PG", "SG", "SF", "PF", "C")
# effectif réel du 22/12 (gold.bv_slot_fit, arrondi) : PG, SG, SF, PF, C
EFF = {"Richard": (26, 57.6, 56.9, 54.0, 51.1, 41.5), "Bourdon": (17, 53.2, 53.6, 53.2, 51.5, 44.0), "Gimenez": (27, 60.2, 61.3, 60.9, 59.6, 53.9),
       "Fournier": (29, 42.6, 46.4, 51.3, 53.0, 53.0), "Lefebvre": (30, 51.9, 56.2, 61.4, 63.4, 63.4), "Bonnet": (27, 52.5, 52.8, 51.7, 47.5, 38.5)}
FITS = {(n, s): (n, v[i + 1], "SF") for n, v in EFF.items() for i, s in enumerate(P)}
AGES = {n: v[0] for n, v in EFF.items()}


def test_kolev_remplace_fournier():
    g, sorti, _ = ej.gain_cinq_reel(FITS, AGES, "PF", 59.5, 21)
    assert round(g, 1) == 6.5 and sorti == "Fournier", (g, sorti)


def test_petrov_ne_sort_jamais_bourdon():
    libre = ej.gain_cinq_reel(FITS, AGES, "PG", 60.4, 0)  # aucun jeune protégé : Bourdon sortirait
    assert libre[1] in ("Bourdon", "Fournier"), libre
    g, sorti, _ = ej.gain_cinq_reel(FITS, AGES, "PG", 60.4, 21)
    assert sorti not in (None, "Bourdon") and AGES[sorti] > 21 and g <= libre[0] + 1e-9, (g, sorti)


def test_recrue_trop_faible_et_effectif_incomplet():
    assert ej.gain_cinq_reel(FITS, AGES, "C", 40, 21) == (0.0, None, None)
    assert ej.gain_cinq_reel({k: v for k, v in FITS.items() if k[0] in ("Richard", "Bonnet")}, AGES, "C", 60, 21) is None


def test_futur():
    cfg = ej.charger_prospective()
    w = [dict(skill=c, **{s.lower(): 1 / 8 for s in P}) for c in pr.COMPETENCES]
    joueur = lambda i, x, a: dict(player_id=str(i), name=f"J{i}", position="PF", age=a, **{c: x for c in pr.COMPETENCES})  # noqa: E731
    eff = [joueur(i, 60 - i, 24) for i in range(6)]
    tal = {str(i): 5 for i in range(6)}
    nom, seuil = pr.cinquieme_futur(w, eff, tal, cfg)
    assert nom == "J4" and seuil > 56, (nom, seuil)
    bon, faible = (pr.evaluer(w, eff, joueur(9, x, 17), "high", cfg, tal) for x in (55, 30))
    assert bon["garder"] and "entre dans notre cinq à 4 saisons (5e : J4" in pr.texte(bon), pr.texte(bon)
    assert not faible["garder"] and "n'entre pas" in pr.texte(faible)
    assert pr.evaluer(w, eff, joueur(9, 55, 17), "high", cfg)["futur"] is None  # talents non lus : ancienne règle


def test_coupe_sans_fatigue():
    C = fl.charger_config()
    d = json.loads((Path(__file__).resolve().parent / "jeu_essai/fiche_ligue/eindhoven-wizards-30-11-2026-11-30-1521.json").read_text(encoding="utf-8"))
    agress = lambda: {r[3] for r in fl.reglages_joueurs(d, C, fl.composer(d, C), {j["nom"]: 20 for j in d["joueurs"]})[0].values()}  # noqa: E731
    assert agress() == {3}  # ligue, fatigue 20
    d["match"].update(kind="coupe", nom_coupe="FR Cup")
    assert agress() == {5} and "5 pour tous : FR Cup" in fl.generer(d, C)[1]
    for nom in ("BasketVibe Cup", None):  # 25 % de fatigue, ou nom inconnu : règle normale
        d["match"]["nom_coupe"] = nom
        assert agress() == {3}, nom


if __name__ == "__main__":
    ko = 0
    for nom, f in sorted(globals().items()):
        if nom.startswith("test_"):
            try:
                f()
                print("OK ", nom)
            except Exception as e:  # noqa: BLE001
                ko += 1
                print("ECHEC", nom, type(e).__name__, str(e)[:500])
    sys.exit(1 if ko else 0)
