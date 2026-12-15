"""Cohérence plan / générateur de fiche (04/12/2026) : une porte bloquante du générateur de fiche de ligue est toujours listée par
le plan court (« Exports à faire »), avec son âge et son seuil. Cas figé du 04/12 14:47 : Roster du club capturé le 02/12 23:28 (39 h,
seuil 24 h) alors que la vue des exports montre un aperçu d'équipe de 09:02 (autre club) ; aperçu de Naked Spartans jamais exporté.
Lancer : python -I pipelines/test_coherence_exports.py   (code 1 si un cas se trompe)
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_ligue_basketvibe as fl  # noqa: E402
import fraicheur as fr  # noqa: E402
import plan_court as pc  # noqa: E402

MAINT = dt.datetime(2026, 12, 4, 14, 47)
FRAIS = "2026-12-04T09:02:00"
COLS = ["fixture_id", "competition_kind", "day", "opponent", "played", "coup_envoi_paris", "apercu_paris", "page_paris"]
JOUE = ["j14", "ligue", "2026-12-02", "Póvoa Riptide", True, "2026-12-02T20:00:00", "2026-12-02T10:00:00", "2026-12-02T22:30:00"]
PROCHAIN = ["j15", "ligue", "2026-12-05", "Naked Spartans", False, "2026-12-05T20:00:00", None, None]


def donnees_plan(roster_capture="2026-12-02T23:28:00"):
    d = {"gold.bv_exports_state": (["ecran", "dernier_paris"], [[fr.ROSTER, FRAIS], [fr.MARCHE, FRAIS], [fr.FINANCES, FRAIS], [fr.ENTRAINEMENT, FRAIS]]),
         "etat_match": (COLS, [JOUE, PROCHAIN])}
    if roster_capture is not None:
        d["roster_capture"] = (["dernier_paris"], [[roster_capture]])
    return d


def donnees_fiche(roster_capture="2026-12-02T23:28:00"):
    """Mêmes faits, au format du générateur (fiche_ligue_basketvibe.porte)."""
    offs = [{"fixture_id": r[0], "kind": r[1], "day": r[2], "opponent": r[3], "coup_envoi": r[5], "apercu": r[6], "page": r[7]} for r in (JOUE, PROCHAIN)]
    return {"maintenant": MAINT.isoformat(), "match": {"fixture_id": "j15", "day": "2026-12-05"}, "officiels": offs, "roster_capture": roster_capture}


def test_cas_fige_deux_lignes():
    manq = [x for x in fr.verifier(donnees_plan(), MAINT) if x["porte"] == "tactique_ligue"]
    assert len(manq) == 2, manq
    L = fr.lignes_exports(manq)
    assert any("Roster" in x and "39 h" in x and "seuil 24 h" in x for x in L), L
    assert any("aperçu du match contre Naked Spartans" in x and "jamais exporté" in x for x in L), L


def test_generateur_refuse_donc_plan_liste():
    refus = fl.porte(donnees_fiche())
    assert refus and refus.count("Étape 0") == 2, refus
    plan = pc.construire({"exports": [], "actions": []}, donnees_plan(), MAINT.date(), MAINT)
    ligne = next(l for l in plan.splitlines() if l.startswith("Exports à faire"))
    for etape in refus.splitlines():
        quoi = etape.split(" : ", 1)[1].split(" (")[0].removeprefix("exporte ")
        assert quoi in ligne, (quoi, ligne)


def test_roster_frais_aucune_ligne_roster():
    d = donnees_plan("2026-12-04T13:00:00")
    assert not [x for x in fr.verifier(d, MAINT) if x["ecran"] == fr.ROSTER]
    assert fl.porte(dict(donnees_fiche("2026-12-04T13:00:00"))).count("Roster") == 0


def test_sans_requete_roster_la_vue_sert_de_repli():
    assert not [x for x in fr.verifier(donnees_plan(None), MAINT) if x["ecran"] == fr.ROSTER]  # anciens appelants : comportement inchangé


def test_personnel_jamais_coupe_13_12():
    """15/12 (point 4) : le 11/12 et le 13/12, Personnel était « à refaire » (206 h puis 254 h, seuil 168 h, gold.bv_exports_state)
    mais le plan court ne gardait que les 6 premiers exports (exports[:6]) : la page Personnel, 7e, disparaissait sans trace."""
    res = {"exports": ["Page du match contre Astur Hoops (12/12) : page manquent", "Entraînement (73 h)", "Tactique (73 h)",
                       "Amical : tactique du match (96 h)", "Personnel (254 h)"], "actions": []}
    plan = pc.construire(res, donnees_plan(), MAINT.date(), MAINT)
    ligne = next(l for l in plan.splitlines() if l.startswith("Exports à faire"))
    assert "Personnel (254 h)" in ligne, ligne
    assert all(e.split(" (")[0] in ligne for e in res["exports"]), ligne


if __name__ == "__main__":
    echecs = 0
    for nom, f in sorted(globals().items()):
        if nom.startswith("test_"):
            try:
                f()
                print("OK ", nom)
            except AssertionError as e:
                echecs += 1
                print("ECHEC", nom, e)
    sys.exit(1 if echecs else 0)
