"""Tennis Web Manager — veille de la page « simulation par style » (forme en fin de tournoi), donnée par l'utilisateur le 31/12.

  python -I pipelines/veille_tenniswebmanager.py          relit la page, met le relevé à jour et dit si elle a changé

Relevé : outputs/tenniswebmanager/veille/simulation-par-style.json. Le que-faire du lundi et du jeudi relit la page, ajoute une
ligne si elle a changé (ou ne se lit plus) et recopie les chiffres dans la fiche. Test : test_aujourdhui_tenniswebmanager.py.
"""
import datetime as dt
import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path

URL = "https://www.tenniswebmanager.com/simulation-par-style-tirage-par-jeu"
RELEVE = Path("veille") / "simulation-par-style.json"
BASE = Path(__file__).resolve().parent.parent / "outputs" / "tenniswebmanager"
FORMATS = (("f5", "5 matchs, 2 sets"), ("f6", "6 matchs, 2 sets"), ("f7", "7 matchs, 2 sets"), ("gc", "Grand Chelem, 3 sets"))
EN_JEU = ("aucun", "sprinter", "marathonien", "marathonien25", "prudence", "en_avant", "reperage", "mental_acier", "second_souffle",
          "relanceur")                                          # les autres styles de la page n'existent pas encore dans le jeu


def lire() -> str:
    requete = urllib.request.Request(URL, headers={"User-Agent": "game-assistant"})
    with urllib.request.urlopen(requete, timeout=20) as r:
        return r.read().decode("utf-8")


def extraire(html: str) -> dict:
    """Perte de forme par jeu et, par format et par style, [forme finale, alerte %, blessure %] en moyenne des adversaires."""
    donnees = json.loads(re.search(r"const DONNEES = (\{.*?\})\s*;?\s*\n", html, re.S).group(1))
    noms = json.loads(re.search(r"const NOMS = (\{.*?\})", html, re.S).group(1))
    perte = re.search(r"de (\d,\d+) par jeu joué \(Prudence (\d,\d+), En avant (\d,\d+)\)", html).groups()
    tableaux = {}
    for f, _ in FORMATS:
        par_style = {}
        for style in EN_JEU:
            lignes = [x for x in donnees[f] if x[0] == style]
            par_style[noms[style]] = [round(sum(x[i] for x in lignes) / len(lignes), 1) for i in (2, 3, 4)]
        tableaux[f] = par_style
    return {"url": URL, "empreinte": hashlib.sha256(json.dumps(donnees, sort_keys=True).encode()).hexdigest()[:16],
            "perte": dict(zip(("standard", "Prudence", "En avant"), (float(x.replace(",", ".")) for x in perte))),
            "tableaux": tableaux}


def verifier(base=BASE, ouvrir=None) -> tuple:
    """(relevé, message). Sans relevé dans `base` : (None, None), aucune lecture réseau."""
    fichier = Path(base) / RELEVE
    if not fichier.exists():
        return None, None
    avant = json.loads(fichier.read_text(encoding="utf-8"))
    try:
        neuf = extraire((ouvrir or lire)())
    except Exception as x:  # noqa: BLE001 - page absente ou refaite : on le dit, on garde l'ancien relevé
        return avant, f"Page « simulation par style » illisible ({type(x).__name__}) : chiffres du {avant['lu']} conservés"
    if neuf["empreinte"] == avant["empreinte"] and neuf["perte"] == avant["perte"]:
        return avant, None
    neuf["lu"] = dt.date.today().strftime("%d/%m")
    fichier.write_text(json.dumps(neuf, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return neuf, f"La page « simulation par style » a changé depuis le {avant['lu']} : à réanalyser ({URL})"


def section(releve: dict) -> str:
    """Les chiffres de la page, pour la fiche."""
    res = ["## Forme en fin de tournoi selon le style", "",
           f"[Page « simulation par style »]({URL}), relevé du {releve['lu']}. Tous les matchs gagnés, adversaire de même niveau : "
           "forme finale moyenne (blessure %). Ce n'est pas une chance de gagner.", "",
           "| Style | " + " | ".join(nom for _, nom in FORMATS) + " |", "|---|" + "---|" * len(FORMATS)]
    for style in releve["tableaux"]["gc"]:
        cases = []
        for f, _ in FORMATS:
            forme, _, blessure = releve["tableaux"][f][style]
            cases.append(f"{forme:.0f}" + (f" ({blessure:.1f} %)".replace(".", ",") if blessure else ""))
        res.append(f"| {style} | " + " | ".join(cases) + " |")
    return "\n".join(res) + "\n"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    fichier = BASE / RELEVE
    if not fichier.exists():
        neuf = extraire(lire()) | {"lu": dt.date.today().strftime("%d/%m")}
        fichier.parent.mkdir(parents=True, exist_ok=True)
        fichier.write_text(json.dumps(neuf, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"premier relevé écrit : {fichier}")
    else:
        print(verifier()[1] or "page inchangée")
