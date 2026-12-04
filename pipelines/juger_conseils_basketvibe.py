"""Jugement des conseils BasketVibe ouverts avec critère machine, match par match (04/12/2026).

  python -I pipelines/juger_conseils_basketvibe.py            juge, applique les verdicts dans outputs/basketvibe/conseils.yaml, résume
  python -I pipelines/juger_conseils_basketvibe.py --a-blanc  juge et résume sans écrire

Pour chaque jour de match visé par un conseil ouvert : rapport_match_basketvibe.lire_donnees (ligue, coupe, amical) puis
rapport_match_basketvibe.verdicts (cs.juger, cycle commun de pipelines/conseils.py), puis cs.appliquer. Un réglage non prouvé sur le
match reste « non testé » (règle de cs.juger). Base en erreur 522 ou délai dépassé deux fois de suite : « base injoignable », rien d'écrit.
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import conseils_basketvibe as cs  # noqa: E402
import rapport_match_basketvibe as rm  # noqa: E402

INJOIGNABLE = ("522", "timeout", "délai", "statement timeout", "timed out")


def _panne(x) -> bool:
    return any(m in str(x).lower() for m in INJOIGNABLE)


def juger_tout(executer, jour_paris: str, ecrire=True) -> tuple:
    """(verdicts {id: (statut, détail)}, échecs [texte]) ; lève ConnectionError si la base est injoignable deux fois de suite."""
    ouverts = [c for c in cs.charger() if c["statut"] == "ouvert" and isinstance(c["critere"], list) and c.get("match")]
    verdicts, echecs, pannes = {}, [], 0
    for j in sorted({c["match"]["jour"] for c in ouverts}):
        try:
            _, rows = executer(f"select opponent from gold.bv_match_report where match_day = '{j}' "
                               "and competition in ('league', 'cup', 'friendly')")
            adversaires = [r[0] for r in rows]
        except BaseException as x:  # noqa: BLE001 - SystemExit de sql.py
            pannes, adversaires = pannes + 1, []
            echecs.append(f"{j} : {str(x)[:80]}")
            if pannes >= 2 and _panne(x):
                raise ConnectionError("base injoignable")
            continue
        pannes = 0
        for a in adversaires:
            print("jugé", j, a, flush=True)
            try:
                verdicts.update(rm.verdicts(rm.lire_donnees(dt.date.fromisoformat(j), a)))
            except BaseException as x:  # noqa: BLE001
                pannes += 1
                echecs.append(f"{j} {a} : {str(x)[:80]}")
                if pannes >= 2 and _panne(x):
                    raise ConnectionError("base injoignable")
                continue
            pannes = 0
    if verdicts and ecrire:
        cs.appliquer(verdicts, jour_paris)
    return verdicts, echecs


def resume(verdicts: dict) -> str:
    n = {s: sum(1 for v in verdicts.values() if v[0] == s) for s in ("conforme", "non conforme", "non testé")}
    L = [f"{n['conforme']} conformes / {n['non conforme']} non conformes / {n['non testé']} non testés"]
    for k, (s, detail) in sorted(verdicts.items()):
        if s == "non conforme":
            faux = next((d for d in detail if d.rstrip().endswith("non")), detail[0] if detail else "")
            L.append(f"{k} : {str(faux)[:150]}")
    return "\n".join(L)


def main(argv) -> int:
    from heure_paris import paris
    import sql as sqlmod
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        v, echecs = juger_tout(sqlmod.executer, paris().strftime("%Y-%m-%d"), "--a-blanc" not in argv)
    except ConnectionError:
        print("base injoignable")
        return 3
    print(resume(v))
    for e in echecs:
        print("échec :", e)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
