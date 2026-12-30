"""Fusion de la branche courante dans main, en fast-forward seulement, puis push de main.

Conçu le 2026-11-09 (critère T3, journal-aujourdhui.md « Garde-fous mécaniques »).
  python -I pipelines/fusion_main.py           fetch, contrôle, push de HEAD sur main
  python -I pipelines/fusion_main.py --essai   fetch, contrôle, imprime sans pousser
28/12 : si le push touche autre chose que le chemin rapide (chemin_rapide.py), porte_tests.py passe d'abord ; rouge = pas de push.
30/12 : si une autre session pousse pendant ce temps, rebase et nouvel envoi ; les tests ne sont rejoués que si du code est arrivé.
Refuse sans rien changer si origin/main n'est pas un ancêtre de HEAD (branches divergentes).
Jamais de forçage. Imprime avant/après les hashs de HEAD et d'origin/main. Code 0 = main == HEAD.
Tests : test_fusion_main.py.
"""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chemin_rapide import hors_chemin  # noqa: E402


ESSAIS = 3


def git(cwd, *args) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8")


def sortie(r: subprocess.CompletedProcess) -> None:
    for flux in (r.stdout, r.stderr):
        if flux.strip():
            print(flux.rstrip())


def hash_de(cwd, ref: str) -> str:
    r = git(cwd, "rev-parse", "--verify", "--quiet", ref)
    return r.stdout.strip() if r.returncode == 0 else ""


def etat(cwd, moment: str) -> tuple[str, str]:
    head, om = hash_de(cwd, "HEAD"), hash_de(cwd, "refs/remotes/origin/main")
    print(f"{moment} : HEAD {head[:12] or '?'} | origin/main {om[:12] or '?'}")
    return head, om


def fusion(cwd=None, essai: bool = False) -> int:
    branche = git(cwd, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    print(f"branche : {branche}")
    r = git(cwd, "fetch", "origin")
    sortie(r)
    if r.returncode:
        print("Refusé : git fetch a échoué, rien n'est changé.")
        return 1
    head, om = etat(cwd, "avant")
    if not head or not om:
        print("Refusé : HEAD ou origin/main introuvable, rien n'est changé.")
        return 1
    if head == om:
        print("Déjà à jour : origin/main == HEAD, rien à pousser.")
        return 0
    if git(cwd, "merge-base", "--is-ancestor", om, head).returncode:
        print("Refusé : main ne peut pas avancer en fast-forward (HEAD et origin/main divergent), rien n'est changé. "
              "Fais : git pull --rebase origin main, puis relance.")
        return 1
    commits = git(cwd, "log", "--oneline", f"{om}..{head}").stdout.strip()
    print(f"commits à ajouter à main ({len(commits.splitlines())}) :")
    print(commits)
    if essai:
        print("Essai : rien n'est poussé.")
        return 0
    teste = False
    for essai_n in range(1, ESSAIS + 1):
        code = hors_chemin(git(cwd, "diff", "--name-only", om, head).stdout.splitlines())
        if code and not teste:
            print(f"porte de tests ({len(code)} fichier(s) hors chemin rapide, dont {code[0]})")
            racine = git(cwd, "rev-parse", "--show-toplevel").stdout.strip()
            r = subprocess.run([sys.executable, "-I", "pipelines/porte_tests.py"], cwd=racine, capture_output=True, text=True, encoding="utf-8")
            if r.returncode:
                sortie(r)
                print("Refusé : porte de tests rouge, rien n'est poussé.")
                return 1
            teste = True
        r = git(cwd, "push", "origin", "HEAD:refs/heads/main")
        sortie(r)
        if not r.returncode:
            break
        # 30/12 : une autre session a poussé pendant les tests. Arrivées de sorties ou de doc seules : on repousse sans rejouer.
        git(cwd, "fetch", "origin")
        nouveau = hash_de(cwd, "refs/remotes/origin/main")
        if nouveau == om or essai_n == ESSAIS:
            print("Échec : git push a échoué.")
            return 1
        arrivees = hors_chemin(git(cwd, "diff", "--name-only", om, nouveau).stdout.splitlines())
        r = git(cwd, "rebase", "--autostash", "origin/main")
        if r.returncode:
            git(cwd, "rebase", "--abort")
            print("Refusé : conflit avec les commits arrivés sur main, rien n'est poussé. Fais : git pull --rebase origin main, puis relance.")
            return 1
        om, head = nouveau, hash_de(cwd, "HEAD")
        if arrivees:
            teste = False
            print(f"main a avancé avec du code ({arrivees[0]}) : tests rejoués.")
        else:
            print("main a avancé avec des sorties ou de la doc seulement : repoussé sans rejouer les tests.")
    if branche != "main" and hash_de(cwd, "refs/heads/main"):
        sortie(git(cwd, "fetch", ".", "HEAD:refs/heads/main"))
    r = git(cwd, "fetch", "origin")
    sortie(r)
    head, om = etat(cwd, "après")
    distant = git(cwd, "ls-remote", "origin", "refs/heads/main").stdout.split()
    distant = distant[0] if distant else ""
    print(f"ls-remote origin main : {distant[:12] or '?'}")
    if head == om == distant:
        print("Poussé : origin/main == HEAD.")
        return 0
    print("Push non confirmé : origin/main différent de HEAD.")
    return 1


if __name__ == "__main__":
    sys.exit(fusion(essai="--essai" in sys.argv[1:]))
