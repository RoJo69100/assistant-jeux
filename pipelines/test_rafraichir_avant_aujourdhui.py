"""Tests de pipelines/rafraichir_avant_aujourdhui.py (15/12, --passage) : sans réseau (appel et horloge simulés).
Lancer : python -I pipelines/test_rafraichir_avant_aujourdhui.py   (code 1 si un cas se trompe)"""
import contextlib
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rafraichir_avant_aujourdhui as ra  # noqa: E402


def jouer(reponses, attendre=True, max_s=ra.MAX_S_DEFAUT):
    """(code, nombre d'appels, pauses) avec des réponses données dans l'ordre (la dernière se répète)."""
    appels, pauses, t = [], [], [0.0]

    def appel():
        appels.append(1)
        return reponses[min(len(appels), len(reponses)) - 1]

    def pause(s):
        pauses.append(s)
        t[0] += s + 1
    with contextlib.redirect_stdout(io.StringIO()):
        code = ra.attendre(appel, attendre, max_s, pause=pause, horloge=lambda: t[0])
    return code, len(appels), pauses


def cas():
    yield "--passage : RPC public.rafraichir_pour_passage, l'autre inchangée", \
        (ra.RPC_PASSAGE, ra.RPC) == ("rafraichir_pour_passage", "rafraichir_avant_aujourdhui")
    code, n, _ = jouer(["à jour : rafraîchi à 10:20:05 (aucune page des jeux des vues en attente)"])
    yield "(e) aucune page en attente → « à jour » au premier appel, code 0, aucune attente", (code, n) == (0, 1)
    code, n, p = jouer(["demandé : 30 page(s)…", "demandé à 10:40:00 (pas encore démarré)…", "déjà en cours : …",
                        "déjà en cours : …", "à jour : rafraîchi à 10:50:12"])
    yield "(a) demandé → en cours → à jour : code 0, pauses de 20 s", code == 0 and n == 5 and set(p) == {20}
    code, n, _ = jouer(["refusé : hors de la plage des demandes de passage (10:35-11:05 …) ; il est 09:00"])
    yield "(b) refus hors plage → arrêt immédiat, code 1", (code, n) == (1, 1)
    code, n, _ = jouer(["refusé : …"], attendre=False)
    yield "(b) refus sans --attendre → code 1", code == 1
    code, n, _ = jouer(["déjà en cours : …"], max_s=100)
    yield "(d) jamais « à jour » dans l'attente → code 1 (la routine relance une fois)", code == 1 and 1 < n <= 7
    vus = []
    f = ra.avec_repli(lambda rpc: vus.append(rpc) or ("refusé : hors de la plage" if rpc == ra.RPC_PASSAGE else "demandé"))
    yield "--repli : passage refusé → demande normale, puis elle seule", (f(), f()) == ("demandé", "demandé") and vus == [ra.RPC_PASSAGE, ra.RPC, ra.RPC]
    code, n, _ = jouer(["demandé : …"], attendre=False)
    yield "sans --attendre : une demande acceptée → code 0, un seul appel", (code, n) == (0, 1)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    jeux = list(cas())
    echecs = 0
    for nom, ok in jeux:
        echecs += not ok
        print(("OK " if ok else "ECHEC "), nom)
    print(f"{len(jeux) - echecs}/{len(jeux)}")
    sys.exit(1 if echecs else 0)
