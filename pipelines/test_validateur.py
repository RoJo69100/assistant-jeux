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
    yield "cellules : « \\| » est une barre dans la cellule, pas un séparateur (18/12, NEC | Ascendant)", \
        va.cellules("| Tous les joueurs de NEC \\| Ascendant | tous | 3 | Perimeter (1) |") == [
            "Tous les joueurs de NEC | Ascendant", "tous", "3", "Perimeter (1)"]
    yield "echapper : barre échappée, aller-retour avec cellules", va.echapper("NEC | Ascendant") == "NEC \\| Ascendant" \
        and va.cellules("| " + va.echapper("A|B") + " | x |") == ["A|B", "x"] and va.echapper("Baron") == "Baron"
    yield "statuer : statut du YAML BasketVibe (valeur_ecran bloquante)", va.statuer([{"regle": "valeur_ecran"}], vf.charger_regles()[
        "regles_ecarts"])[0]["bloquante"] is True


def basketvibe():
    ks = vf.contraintes()
    yield "BasketVibe : contraintes lues de fiche.contraintes, chacune avec sa source", ks and all(k.get("source") for k in ks)
    yield "BasketVibe : lecture des tableaux déplacée (plus de _tableau ni de lire_fiche dans le validateur)", not any(
        hasattr(vf, n) for n in ("_tableau", "lire_fiche", "_cellules"))


FICHES = sorted((ICI / "jeu_essai" / "hockeynation" / "fiches").glob("*-tactique-pro.md"))  # copies figées du 03/12


def controle_avant(fiche_txt, jeu, quand):
    """fiche_tactique_hockeynation.controle tel qu'il était avant le 03/12 (référence figée du test de parité)."""
    import match_engine_etat as me
    ft = __import__("fiche_tactique_hockeynation")
    if jeu is None:
        return ["Lineups jamais exporté (ou vide) : contrôle impossible."]
    ecarts = [f"{l} {p} : fiche {n}, jeu {jeu.get((l, p)) or 'vide'}" for (l, p), n in ft.cases_fiche(fiche_txt).items()
              if not n.startswith("case vide") and jeu.get((l, p)) != n]
    return [f"Export Lineups lu : {ft.paris(me._dt(quand)):%d/%m %H:%M}."] + (ecarts or ["aucun écart"])


def hockeynation():
    import fiche_tactique_hockeynation as ft
    ks = va.contraintes("hockeynation")
    yield "Hockey Nation : contraintes bloquantes = celles qui ont une source écrite", all(
        k.get("source") for k in ks if va.bloquante(k)) and not va.bloquante(next(k for k in ks if k["regle"] == "ligne_distincte"))
    dernier = FICHES[-1].read_text(encoding="utf-8")
    yield "fiche PRO figée du 02/12 : valide (aucune contrainte bloquante violée)", len(ft.cases_fiche(dernier)) == 54 and ft.rejet(dernier) == []
    double = dernier.replace("| PP2 LW | Jimi Hakkarainen | Jimi Hakkarainen |", "| PP2 LW | Jimi Hakkarainen | Alexander de Bruin |", 1)
    r = ft.rejet(double)
    yield "même fiche, de Bruin en PP1 C et PP2 LW : rejetée, contrainte nommée", len(r) == 1 and "unite_distincte" in r[0] and \
        "PP1 C et PP2 LW : Alexander de Bruin deux fois en PP" in r[0] and "resume.md" in r[0]
    yield "fiches du 25/11 et du 27/11 : doublon Burns en 4 contre 4 (corrigé le 30/11) rejeté", all(
        "Gerard Burns deux fois en 4V4" in " ".join(ft.rejet(f.read_text(encoding="utf-8"))) for f in FICHES[:2])
    # parité : texte_saisie (validateur commun) = ancien controle() sur les 5 fiches figées, saisie identique, modifiée ou absente
    quand, ok = "2026-12-02T20:15:37.978+00:00", True
    for f in FICHES:
        t = f.read_text(encoding="utf-8")
        cases = ft.cases_fiche(t)
        for jeu in (dict(cases), {k: ("Autre Joueur" if i % 7 == 0 else v) for i, (k, v) in enumerate(cases.items())},
                    {k: v for i, (k, v) in enumerate(cases.items()) if i % 5}, None):
            ok = ok and ft.texte_saisie(t, jeu, quand) == controle_avant(t, jeu, quand)
    yield "parité : contrôle de la saisie identique à l'ancien controle() (5 fiches × 4 saisies)", ok
    yield "fiche_tactique.controle supprimé", not hasattr(ft, "controle")


def main():
    ok = ko = 0
    for gen in (commun, basketvibe, hockeynation):
        for nom, res in gen():
            ok, ko = ok + bool(res), ko + (not res)
            print(("OK  " if res else "ÉCHEC ") + nom)
    print(f"{ok}/{ok + ko}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
