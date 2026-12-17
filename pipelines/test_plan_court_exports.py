"""17/12/2026 (utilisateur) : une seule liste d'exports pour le plan court et le plan détaillé, sans coupe ; le jeudi, la ligne
« exporte la page Académie » y est ; « Matchs des 24 h » ne lie jamais une fiche périmée.
  python -I pipelines/test_plan_court_exports.py   (code 1 si un cas se trompe ; sans base)
"""
import datetime as dt
import re
import sys
import tempfile
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import plan_court as pc  # noqa: E402
import que_faire_blocs as qfb  # noqa: E402
import test_etat_jour as tej  # noqa: E402

JEUDI = dt.datetime(2026, 11, 19, 10, 0)  # jeudi : rapport du scout 09:00
S = {"analyste": dt.date(2026, 11, 10), "cles": [], "cibles": [], "police": ""}


def exports_detail(d):
    """Textes des rangées « Export » du plan détaillé (bloc_etat rendu en tableau)."""
    lignes, _ = qfb.bloc_etat(d, S, "/nonexistent", JEUDI.date(), JEUDI)
    return [l.split(" | ", 2)[2].rstrip(" |") for l in lignes if l.startswith("|") and " | Export | " in l]


def exports_court(d):
    texte = pc.construire({"actions": []}, d, JEUDI.date(), JEUDI, S=S, police="", base="/nonexistent")
    ligne = next(l for l in texte.splitlines() if l.startswith("Exports à faire : "))
    return ligne.removeprefix("Exports à faire : ").split(" ; ")


def cas_exports():
    d = tej.donnees()
    det, court = exports_detail(d), exports_court(d)
    yield f"fixture : le plan détaillé demande plus de 3 exports ({len(det)})", len(det) > 3
    cle = lambda t: re.split(r" [—:] ", t.removeprefix("exporte "))[0][:40]  # noqa: E731
    manquants = [t for t in det if not any(cle(t) in c for c in court)]
    yield f"chaque export du plan détaillé est dans le plan court (manquants : {manquants})", not manquants
    yield "le jeudi, « la page Académie » est dans le plan court", any("page Académie" in c for c in court)
    yield "le jeudi, « la page Académie » est dans le plan détaillé", any("page Académie" in t for t in det)
    yield "aucune coupe : le plan court a au moins autant d'exports que le détaillé", len(court) >= len(det)


def cas_matchs_24h():
    with tempfile.TemporaryDirectory() as tmp:
        fiche = Path(tmp) / "fiche.md"
        fiche.write_text("Amical contre Adv B (19/11)\n\n<!-- généré le 2026-11-18 10:41 Paris ; effectif capturé 18/11 09:52 ; "
                         "aperçu adverse absent -->\n## À saisir\n", encoding="utf-8")
        d = tej.donnees(roster_capture=(["dernier_paris"], [("2026-11-18T20:54:00",)]))
        d["etat_match"] = (tej.COLS_EM, [("f2", "amical", "2026-11-19", "Adv B", True, False, None, "2026-11-19T18:00:00",
                                           "2026-11-19T17:45:00", None, None, None, None, None)])
        ancien = pc.fiche_du_match
        pc.fiche_du_match = lambda m, jour: (str(fiche), None)
        try:
            lignes = pc.matchs_24h(d, JEUDI.date(), JEUDI)
        finally:
            pc.fiche_du_match = ancien
    ligne = next(l for l in lignes if "Adv B" in l)
    yield f"fiche périmée (effectif plus ancien que la capture) : « périmée », aucun lien ({ligne[:90]})", \
        "périmée" in ligne and "http" not in ligne and str(fiche) not in ligne
    with tempfile.TemporaryDirectory() as tmp:
        fiche = Path(tmp) / "fiche.md"
        fiche.write_text("Amical contre Adv B (19/11)\n\n<!-- généré le 2026-11-19 09:00 Paris ; effectif capturé 18/11 20:54 ; "
                         "aperçu adverse absent -->\n## À saisir\n", encoding="utf-8")
        ancien = pc.fiche_du_match
        pc.fiche_du_match = lambda m, jour: (str(fiche), None)
        try:
            ligne = next(l for l in pc.matchs_24h(d, JEUDI.date(), JEUDI) if "Adv B" in l)
        finally:
            pc.fiche_du_match = ancien
    yield "fiche à jour : lien conservé", "périmée" not in ligne and "fiche" in ligne


def main():
    echecs = 0
    for cas in (cas_exports, cas_matchs_24h):
        for nom, ok in cas():
            print(("OK  " if ok else "ECHEC  ") + nom)
            echecs += not ok
    print("tests : " + ("tous verts" if not echecs else f"{echecs} en échec"))
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())
