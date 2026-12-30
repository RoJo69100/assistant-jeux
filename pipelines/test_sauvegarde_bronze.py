"""22/12 : la sauvegarde échouait depuis la purge Discord du 11/12 (208 748 sauvegardées, 52 810 en base)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sauvegarde_bronze as sb  # noqa: E402


def cas():
    garde = sb.config_rpc, sb.executer
    sb.config_rpc = lambda: None
    base = {"n": 0}
    sb.executer = lambda sql: (["n"], [(base["n"],)])
    try:
        etat = {"discord_messages": {"count": 208748, "last_id": 426177}, "raw_pages": {"count": 100, "last_id": 100}}
        base["n"] = 52810 - 4025 - 35843
        yield "purges Discord du 11/12 et du 30/12 (deux) retranchées : identique", sb.verifier("discord_messages", "bronze.discord_messages", etat)[0]
        base["n"] = 52809 - 4025 - 35843
        yield "une ligne perdue en plus : écart", not sb.verifier("discord_messages", "bronze.discord_messages", etat)[0]
        base["n"] = 100 - 6083 - 2424 - 2713
        yield "purges raw_pages du 26/12 et du 29/12 (deux) retranchées : identique", sb.verifier("raw_pages", "bronze.raw_pages", etat)[0]
        sb.PURGES, purges = {}, sb.PURGES
        base["n"] = 99
        yield "table sans purge : égalité exigée", not sb.verifier("raw_pages", "bronze.raw_pages", etat)[0]
        sb.PURGES = purges
    finally:
        sb.config_rpc, sb.executer = garde


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    jeux = list(cas())
    for nom, ok in jeux:
        print(("OK " if ok else "ECHEC "), nom)
    echecs = sum(not ok for _, ok in jeux)
    print(f"{len(jeux) - echecs}/{len(jeux)}")
    sys.exit(1 if echecs else 0)
