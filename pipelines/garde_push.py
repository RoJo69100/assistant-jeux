"""Hook PreToolUse / PostToolUse : un push n'est « poussé » que si git le confirme.

Conçu le 2026-11-03 (rétro : `git push -q` échouait faute de suivi distant, sortie non lue, succès supposé).
  PreToolUse   refuse `git push -q` / `--quiet` (la sortie doit rester lisible) ; refuse tout push ailleurs que sur main
               (28/12, utilisateur : « qu'on ne crée plus de branche du tout ») ; supprimer une branche reste permis.
  PostToolUse  après un `git push`, lit `git status -sb` : pas de branche distante suivie ou commits
               en avance = push non confirmé, message renvoyé à Claude (code 2).
Outils surveillés : Bash et PowerShell. Tests : test_garde_push.py.
"""

import json
import re
import subprocess
import sys

PUSH = re.compile(r"\bgit\s+(?:-[Cc]\s+\S+\s+)*push\b([^;&|\n]*)")
MUET = re.compile(r"\bgit\s+(?:-[Cc]\s+\S+\s+)*push\b[^;&|\n]*\s(?:-q|--quiet)\b")


def statut_branche() -> str:
    sortie = subprocess.run(["git", "status", "-sb"], capture_output=True, text=True, encoding="utf-8")
    return sortie.stdout.splitlines()[0] if sortie.stdout else ""


def branche_courante() -> str:
    return subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], capture_output=True, text=True, encoding="utf-8").stdout.strip()


def hors_main(arguments: str, branche: str | None = None) -> str | None:
    """Destination d'un `git push <arguments>` si elle n'est pas main ; None si main, suppression de branche ou essai."""
    mots = [m.strip("'\"") for m in re.sub(r"\d?>.*", "", arguments).split()]
    options = [m for m in mots if m.startswith("-")]
    if {"--delete", "-d", "--dry-run", "-n"} & set(options):
        return None
    if {"--all", "--mirror", "--branches"} & set(options):
        return "toutes les branches"
    for ref in [m for m in mots if not m.startswith("-")][1:] or ["HEAD"]:
        source, deux_points, cible = ref.lstrip("+").partition(":")
        if deux_points and not source:
            continue
        cible = cible or source
        cible = (branche or branche_courante()) if cible == "HEAD" else cible
        if cible.removeprefix("refs/heads/") != "main":
            return cible
    return None


def verdict(evenement: str, commande: str, statut: str | None = None, branche: str | None = None) -> str | None:
    """Message de refus, ou None si rien à signaler."""
    if not PUSH.search(commande):
        return None
    if evenement == "PreToolUse":
        if MUET.search(commande):
            return "Refusé : retire -q/--quiet, la sortie doit être lue."
        for m in PUSH.finditer(commande):
            if cible := hors_main(m.group(1), branche):
                return (f"Refusé : push vers « {cible} ». L'utilisateur ne veut aucune branche (règle du 30/11, redite le 28/12) : "
                        "python -I pipelines/fusion_main.py (tests puis push sur main).")
        return None
    if evenement == "PostToolUse":
        statut = statut_branche() if statut is None else statut
        if "..." not in statut:
            return f"Push non confirmé : aucune branche distante suivie ({statut}). Utiliser `git push -u origin main`."
        if "[ahead" in statut:
            return f"Push non confirmé : {statut}. Ne pas écrire « poussé »."
    return None


def main() -> int:
    try:
        entree = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    if entree.get("tool_name") not in ("Bash", "PowerShell"):
        return 0
    commande = (entree.get("tool_input") or {}).get("command", "")
    message = verdict(entree.get("hook_event_name", ""), commande)
    if message:
        sys.stderr.reconfigure(encoding="utf-8")
        print(message, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
