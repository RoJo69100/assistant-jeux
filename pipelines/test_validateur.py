"""Tests du validateur commun (pipelines/validateur.py, moteur unique étape 3, 03/12/2026).
Lancer : python -I pipelines/test_validateur.py
"""
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import validateur as va  # noqa: E402
import valider_fiche_basketvibe as vf  # noqa: E402


def commun():
    k = {"regle": "valeur_ecran", "type": "plage", "cle": "Joueur", "colonnes": ["Off"], "min": 1, "max": 5, "case": "Écran 2",
         "source": "manuel M§6.3"}
    e = va.valider([{"Joueur": "Bonnet", "Off. focus": "6"}, {"Joueur": "Legrand", "Off. focus": "3"}], [k])
    yield "plage : 6 hors de 1 à 5, case nommée", [(x["regle"], x["case"], x["trouve"], x["attendu"]) for x in e] == [
        ("valeur_ecran", "Écran 2 Bonnet Off", "6", "1 à 5")]
    d = {"regle": "unite", "type": "distinct", "par": "type", "champ": "valeur", "source": "resume.md", "ignorer": ["case vide"]}
    t = [{"case": "PP1 LW", "type": "PP", "valeur": "A"}, {"case": "PP2 C", "type": "PP", "valeur": "A"},
         {"case": "PK4-1 LD", "type": "PK4", "valeur": "A"}, {"case": "PP2 RW", "type": "PP", "valeur": "case vide (x)"},
         {"case": "PP1 RW", "type": "PP", "valeur": "case vide (x)"}]
    e = va.valider(t, [d])
    yield "distinct : A deux fois en PP (PP1 LW et PP2 C), pas en PK4 ; cases vides ignorées", [(x["case"], x["trouve"]) for x in e] == [
        ("PP1 LW et PP2 C", "A deux fois en PP")] and e[0]["bloquante"]
    yield "contrainte sans source : informative même si bloquante: true", not va.valider(t, [dict(d, source="", bloquante=True)])[0]["bloquante"]
    yield "egal_reference : écart à la saisie, sans référence = aucun écart", va.valider(
        [{"case": "L1 C", "cle": ("L1", "C"), "valeur": "A"}], [{"regle": "saisie", "type": "egal_reference", "champ": "valeur"}],
        {("L1", "C"): "B"})[0]["trouve"] == "B" and va.valider([{"case": "L1 C", "cle": ("L1", "C"), "valeur": "A"}], [
            {"regle": "saisie", "type": "egal_reference", "champ": "valeur"}]) == []
    yield "statuer : statut du YAML BasketVibe (valeur_ecran bloquante)", va.statuer([{"regle": "valeur_ecran"}], vf.charger_regles()[
        "regles_ecarts"])[0]["bloquante"] is True


def basketvibe():
    ks = vf.contraintes()
    yield "BasketVibe : contraintes lues de fiche.contraintes, chacune avec sa source", ks and all(k.get("source") for k in ks)
    yield "BasketVibe : lecture des tableaux déplacée (plus de _tableau ni de lire_fiche dans le validateur)", not any(
        hasattr(vf, n) for n in ("_tableau", "lire_fiche", "_cellules"))


def main():
    ok = ko = 0
    for gen in (commun, basketvibe):
        for nom, res in gen():
            ok, ko = ok + bool(res), ko + (not res)
            print(("OK  " if res else "ÉCHEC ") + nom)
    print(f"{ok}/{ok + ko}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
