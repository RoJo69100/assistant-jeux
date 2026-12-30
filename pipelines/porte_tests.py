"""Porte de tests avant fusion dans main (workflow .github/workflows/fusion-claude.yml).

  python -I pipelines/porte_tests.py            lance chaque pipelines/test_*.py ; code 1 si un test rate hors rouges connus
  python -I pipelines/porte_tests.py --mesure   même rapport, code 0 toujours (mesure de la suite sur main)
Options : --delai S (défaut 180 s par test), --jobs N (défaut 4).
Rouges connus : pipelines/tests_rouges_connus.txt, une ligne « nom_du_test : raison » (sans .py ; « # » = commentaire).
Sans base : les variables SUPABASE_*, DATABASE_*, PG* et POSTGRES* ne sont pas transmises aux tests.
Écrit le résumé dans $GITHUB_STEP_SUMMARY (tests en échec nommés) et sur stdout. Tests : test_porte_tests.py.
"""

import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
LISTE = Path(__file__).resolve().parent / "tests_rouges_connus.txt"
PREFIXES_BASE = ("SUPABASE", "DATABASE", "PG", "POSTGRES")
# 30/12 : le fichier des règles rejoue un test par règle (266), 200 s seul sur un conteneur à 4 cœurs : il a son propre délai
# 30/12 : test_suivi_hockeynation prend 150 s seul (calcul pur) et dépasse 180 s quand quatre fichiers tournent ensemble
DELAIS = {"test_regles_comportement": 480, "test_suivi_hockeynation": 480}


def rouges_connus(chemin: Path = LISTE) -> dict[str, str]:
    """nom → raison. Une ligne sans « : » est refusée (la raison est obligatoire)."""
    connus = {}
    for n, ligne in enumerate(chemin.read_text(encoding="utf-8").splitlines(), 1):
        ligne = ligne.strip()
        if not ligne or ligne.startswith("#"):
            continue
        nom, sep, raison = ligne.partition(":")
        if not sep or not raison.strip() or not nom.strip():
            raise ValueError(f"{chemin.name} ligne {n} : « nom : raison » attendu, trouvé {ligne!r}")
        connus[nom.strip().removesuffix(".py")] = raison.strip()
    return connus


def classer(resultats: dict[str, dict], connus: dict[str, str]) -> dict[str, list[str]]:
    """resultats : nom → {'ok': bool, ...}. Rend nouveaux rouges, rouges connus, rouges connus redevenus verts, connus sans fichier."""
    rates = sorted(n for n, r in resultats.items() if not r["ok"])
    return {
        "nouveaux": [n for n in rates if n not in connus],
        "connus": [n for n in rates if n in connus],
        "gueris": sorted(n for n in connus if n in resultats and resultats[n]["ok"]),
        "absents": sorted(n for n in connus if n not in resultats),
    }


def lancer(fichier: Path, delai: int) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(PREFIXES_BASE)}
    debut = time.monotonic()
    try:
        r = subprocess.run([sys.executable, "-I", str(fichier)], cwd=RACINE, env=env, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=delai)
        sortie = (r.stdout + "\n" + r.stderr).strip().splitlines()
        return {"ok": r.returncode == 0, "code": r.returncode, "fin": sortie[-1].strip() if sortie else "(aucune sortie)",
                "queue": "\n".join(sortie[-15:]), "duree": time.monotonic() - debut}
    except subprocess.TimeoutExpired:
        return {"ok": False, "code": None, "fin": f"délai de {delai} s dépassé", "queue": "", "duree": time.monotonic() - debut}


def rapport(resultats, classes, connus, duree, mesure) -> str:
    L = [f"## Porte de tests : {len(resultats)} tests en {duree:.0f} s" + (" (mesure, sans verdict)" if mesure else "")]
    L.append(f"- Échecs hors rouges connus : **{len(classes['nouveaux'])}**" +
             (" → " + ", ".join(f"`{n}`" for n in classes["nouveaux"]) if classes["nouveaux"] else ""))
    L.append(f"- Rouges connus qui ratent : {len(classes['connus'])}" +
             (" → " + ", ".join(f"`{n}`" for n in classes["connus"]) if classes["connus"] else ""))
    if classes["gueris"]:
        L.append("- Rouges connus devenus verts (à retirer de la liste) : " + ", ".join(f"`{n}`" for n in classes["gueris"]))
    if classes["absents"]:
        L.append("- Rouges connus sans fichier de test : " + ", ".join(f"`{n}`" for n in classes["absents"]))
    echecs = classes["nouveaux"] + classes["connus"]
    if echecs:
        L += ["", "| Test | État | Dernière ligne | s |", "|---|---|---|---|"]
        for n in echecs:
            r = resultats[n]
            etat = "rouge connu : " + connus[n] if n in connus else "**NOUVEAU**"
            L.append(f"| `{n}` | {etat} | {r['fin'][:120].replace('|', '/')} | {r['duree']:.0f} |")
    for n in classes["nouveaux"]:
        L += ["", f"<details><summary>{n} : fin de sortie</summary>", "", "```", resultats[n]["queue"][-2500:], "```", "</details>"]
    lents = sorted(resultats.items(), key=lambda kv: -kv[1]["duree"])[:5]
    L += ["", "Plus lents : " + ", ".join(f"`{n}` {r['duree']:.0f} s" for n, r in lents)]
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--mesure", action="store_true")
    p.add_argument("--delai", type=int, default=180)
    p.add_argument("--jobs", type=int, default=4)
    a = p.parse_args(argv)
    connus = rouges_connus()
    fichiers = sorted((RACINE / "pipelines").glob("test_*.py"))
    debut = time.monotonic()
    with ThreadPoolExecutor(a.jobs) as ex:
        sorties = list(ex.map(lambda f: lancer(f, max(a.delai, DELAIS.get(f.stem, 0))), fichiers))
    resultats = {f.stem: s for f, s in zip(fichiers, sorties)}
    classes = classer(resultats, connus)
    texte = rapport(resultats, classes, connus, time.monotonic() - debut, a.mesure)
    print(texte)
    for n, r in sorted(resultats.items()):
        print(f"{'OK    ' if r['ok'] else 'ROUGE '} {n} : {r['fin'][:100]} ({r['duree']:.0f} s)")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(texte)
    return 0 if a.mesure or not classes["nouveaux"] else 1


if __name__ == "__main__":
    sys.exit(main())
