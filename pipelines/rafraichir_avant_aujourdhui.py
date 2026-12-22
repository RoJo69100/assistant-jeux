"""Demande le rafraîchissement des vues matérialisées avant le que faire d'aujourd'hui (refonte v3, S4b).

Usage : python -I pipelines/rafraichir_avant_aujourdhui.py [--passage] [--attendre]
Appelle public.rafraichir_avant_aujourdhui() en POST (HTTPS, clé de service) : la fonction écrit une demande, que le job pg_cron
« rafraichir-demande » exécute dans la minute. Pas par sql.py : sql_ro est en lecture seule et ne peut pas écrire la demande.
Réponses : « à jour : rafraîchi à HH:MM:SS » | « demandé … » | « déjà demandé … » | « en cours … ».
--passage (15/12, sql/core/043) : appelle public.rafraichir_pour_passage() à la place, seulement dans la plage d'un passage actif de
docs/attentes/passages.yaml (sinon « refusé : … », sans attente) ; la demande lève le créneau bloqué du passage. Réponses :
« à jour : rafraîchi à HH:MM:SS » | « demandé … » | « déjà en cours … » | « refusé : … ». Étape 0 de la routine quotidienne.
--repli (22/12, étape « exports faits ») : si la demande de passage est refusée (hors de sa plage), pose la demande normale à la place.
--attendre : repose la question toutes les 20 s (MAX_S_DEFAUT = 540 s au plus, --max-s N pour changer) jusqu'à « à jour ».
Un rafraîchissement réussi dure 486 à 652 s (09-14/12) : 540 s + une pause de 20 s + un appel de 30 s au plus tiennent dans un appel
d'outil de 600 s. Dans une session, lancer avec un délai d'outil de 600 s. Réponse finale autre que « à jour » (code 1) : relancer
la même commande une fois.
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sql import lire_env  # noqa: E402

MAX_S_DEFAUT = 540  # = attente_max_s de docs/attentes/passages.yaml (test_sql_rafraichir.py)
RPC = "rafraichir_avant_aujourdhui"
RPC_PASSAGE = "rafraichir_pour_passage"


def appeler(rpc: str = RPC) -> str:
    base, cle = lire_env("SUPABASE_URL"), lire_env("SUPABASE_SECRET_KEY")
    if not base or not cle:
        sys.exit("SUPABASE_URL / SUPABASE_SECRET_KEY absents de .env et de l'environnement")
    req = urllib.request.Request(
        base.rstrip("/") + f"/rest/v1/rpc/{rpc}", data=b"{}", method="POST",
        headers={"apikey": cle, "Authorization": f"Bearer {cle}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"erreur (https {e.code}) : {e.read().decode('utf-8', 'replace')[:300]}")


def attendre(appel, attendre: bool, max_s: int, pause=time.sleep, horloge=time.perf_counter) -> int:
    """Pose la question, puis la repose toutes les 20 s jusqu'à « à jour » (au plus `max_s`). Un refus (« refusé : … », hors de la
    plage d'un passage) arrête l'attente. Code 0 sur « à jour » (ou sans --attendre), 1 sinon."""
    t0 = horloge()
    rep = appel()
    print(rep, flush=True)
    while attendre and not rep.startswith(("à jour", "refusé")) and horloge() - t0 < max_s:
        pause(20)
        rep = appel()
        print(rep, flush=True)
    print(f"({horloge() - t0:.1f} s)")
    return 0 if rep.startswith("à jour") or (not attendre and not rep.startswith("refusé")) else 1


def avec_repli(appel):
    """Demande de passage, puis, dès le premier refus, la demande normale (et elle seule)."""
    refuse = []

    def f():
        if not refuse:
            rep = appel(RPC_PASSAGE)
            if not rep.startswith("refusé"):
                return rep
            refuse.append(rep)
        return appel(RPC)
    return f


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--attendre", action="store_true")
    p.add_argument("--passage", action="store_true", help="demande d'un passage (public.rafraichir_pour_passage)")
    p.add_argument("--repli", action="store_true", help="avec --passage : demande normale si celle du passage est refusée")
    p.add_argument("--max-s", type=int, default=MAX_S_DEFAUT, help=f"attente maximale en secondes ({MAX_S_DEFAUT} par défaut)")
    a = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    rpc = RPC_PASSAGE if a.passage else RPC
    return attendre(avec_repli(appeler) if a.passage and a.repli else lambda: appeler(rpc), a.attendre, a.max_s)


if __name__ == "__main__":
    sys.exit(main())
