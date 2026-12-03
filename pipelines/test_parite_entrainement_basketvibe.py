"""Parité du rapport d'entraînement généré par le code (rapport_entrainement_basketvibe.py) avec les 4 derniers briefs d'entraînement
écrits par l'agent (outputs/basketvibe/briefs/), sur les fixtures figées pipelines/jeu_essai/rapport_entrainement/<jour>.json.
Choix comparé : (principale, secondaire) « à saisir » par joueur. Tout écart non listé dans ECARTS_CONNUS fait échouer le test ;
un écart listé qui disparaît aussi (la liste doit rester exacte).
Lancer : python -I pipelines/test_parite_entrainement_basketvibe.py   (code 1 si un cas se trompe)"""
import json
import re
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import rapport_entrainement_basketvibe as re_  # noqa: E402

BRIEFS = ICI.parent / "outputs" / "basketvibe" / "briefs"
ESSAI = ICI / "jeu_essai" / "rapport_entrainement"
FICHIERS = {"2026-11-23": "2026-11-23-entrainement-entrainement-22-11.md", "2026-11-25": "2026-11-25-entrainement.md",
            "2026-11-26": "2026-11-26-entrainement.md", "2026-11-30": "2026-11-30-entrainement.md"}
LIBELLES = {"passes": "passing", "défense": "defense", "dribble": "ball_handling", "3 points": "three_point",
            "trois points": "three_point", "2 points": "two_point", "deux points": "two_point", "rebond": "rebounding",
            "athlétisme": "athleticism", "endurance": "stamina"}

# Écarts constatés le 03/12 et leur cause. Clé : (jour, joueur) ; valeur : (brief, code, cause).
CAUSE_RELEVE = ("fixture figée : silver.bv_player_weekly de la semaine du 22/11 porte déjà le réglage saisi APRÈS ce brief "
                "(relevé pris après la saisie) ; le code garde le réglage qu'il lit")
CAUSE_ABSENT = "joueur absent du brief : Bourdon signé après ce brief, présent dans le relevé figé"
ECARTS_CONNUS = {
    ("2026-11-23", "Baron"): CAUSE_RELEVE,
    ("2026-11-23", "Bernard"): CAUSE_RELEVE,
    ("2026-11-23", "Bourdon"): CAUSE_ABSENT,
    ("2026-11-25", "Baron"): CAUSE_RELEVE,
    ("2026-11-25", "Bernard"): CAUSE_RELEVE,
    ("2026-11-25", "Bourdon"): CAUSE_ABSENT,
    ("2026-11-26", "Bourdon"): CAUSE_ABSENT,
    ("2026-11-26", "Bernard"): ("le brief changeait Bernard en 2 points / Défense (projection de PS, aucune règle du yaml) ; "
                                "l'utilisateur a saisi 2 points / Athlétisme (brief du 30/11, « choix de l'utilisateur ») ; "
                                "le code n'a que les règles sourcées du yaml (rapport_entrainement) : garder"),
}


def code(libelle: str):
    t = re.sub(r"\s+[\d,.]+$", "", libelle.replace("*", "").strip()).strip().lower()  # « Passes 59 » → passes
    return LIBELLES.get(t)


def choix_brief(jour: str) -> dict:
    """{nom court: (principale, secondaire)} à saisir selon le brief du jour (le 26/11 ne liste que les changements : le reste
    vient du brief du 25/11, « inchangés »)."""
    t = (BRIEFS / FICHIERS[jour]).read_text(encoding="utf-8")
    res = choix_brief("2026-11-25") if jour == "2026-11-26" else {}
    for l in t.splitlines():
        c = [x.strip() for x in l.strip().strip("|").split("|")]
        if len(c) < 4 or c[0].startswith("---"):
            continue
        if jour in ("2026-11-23", "2026-11-25") and c[0] in re_.POSTES:
            nom = c[1].split(" (")[0]
            res[nom] = (code(c[2]), code(c[3]))
        elif jour == "2026-11-30" and re.match(r"^(PG|SG|SF|PF|C) \d+$", c[1]):
            res[c[0]] = (code(c[2]), code(c[3]))
        elif jour == "2026-11-26" and c[-1].startswith("CHANGER"):
            nom = re_.court(c[0].split(" (")[0])
            m = re.search(r"Principale (.+?) / secondaire (.+?)\*", c[2])
            if m:  # fiche de saisie : « **Principale X / secondaire Y** »
                res[nom] = (code(m.group(1)), code(m.group(2)))
            elif code(c[1]) and code(c[2]):  # tableau des changements : | joueur | principale | secondaire | CHANGER (…) |
                res[nom] = (code(c[1]), code(c[2]))
    return res


def choix_code(jour: str) -> dict:
    d = json.loads((ESSAI / f"{jour}.json").read_text(encoding="utf-8"))
    return {re_.court(j["name"]): (j["decision"]["principale"], j["decision"]["secondaire"]) for j in re_.joueurs(d, re_.charger_config())}


def ecarts(jour: str) -> dict:
    b, c = choix_brief(jour), choix_code(jour)
    return {n: (b.get(n), c.get(n)) for n in sorted(set(b) | set(c)) if b.get(n) != c.get(n)}


def cas():
    for jour in FICHIERS:
        b = choix_brief(jour)
        yield f"{jour} : brief lu ({len(b)} joueurs, libellés tous reconnus)", len(b) >= 10 and all(None not in v for v in b.values())
        e = ecarts(jour)
        for n, (vb, vc) in e.items():
            yield f"{jour} {n} : brief {vb} / code {vc} — {ECARTS_CONNUS.get((jour, n), 'ÉCART NON EXPLIQUÉ')}", (jour, n) in ECARTS_CONNUS
        for (j, n) in ECARTS_CONNUS:
            if j == jour and n not in e:
                yield f"{jour} {n} : écart listé mais disparu (mettre ECARTS_CONNUS à jour)", False
        yield f"{jour} : {len(choix_code(jour)) - len([n for n in e if n in choix_code(jour)])} joueurs à parité", True
    yield "30/11 (dernier brief) : parité complète", ecarts("2026-11-30") == {}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    jeux = list(cas())
    echecs = 0
    for nom, ok in jeux:
        echecs += not ok
        print(("OK " if ok else "ECHEC "), nom)
    print(f"{len(jeux) - echecs}/{len(jeux)}")
    sys.exit(1 if echecs else 0)
