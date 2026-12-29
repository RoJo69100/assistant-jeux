"""Jugement des conseils BasketVibe ouverts avec critère machine, match par match (04/12/2026).

  python -I pipelines/juger_conseils_basketvibe.py            juge, applique les verdicts dans outputs/basketvibe/conseils.yaml, résume
  python -I pipelines/juger_conseils_basketvibe.py --a-blanc  juge et résume sans écrire
  python -I pipelines/juger_conseils_basketvibe.py --passage  29/12 : lancé par passage_quotidien.py, MATCHS_PAR_PASSAGE matchs au plus, plus vieux d'abord

Pour chaque jour de match visé par un conseil ouvert : rapport_match_basketvibe.lire_donnees (ligue, coupe, amical) puis
rapport_match_basketvibe.verdicts (cs.juger, cycle commun de pipelines/conseils.py), puis cs.appliquer. Un réglage non prouvé sur le
match reste « non testé » (règle de cs.juger). Base en erreur 522 ou délai dépassé deux fois de suite : « base injoignable », arrêt.
29/12 (utilisateur : « on devrait tous les juger ») : 14 amicaux joués depuis le 21/11 n'avaient aucun verdict (le rapport de match ne remonte
qu'à 3 jours). Un match absent de la base plus de JOURS_SANS_PAGE jours après sa date : « non testé », la page n'a jamais été exportée.
Le résumé sépare juste / faux / pas suivi / effet non mesuré : « conforme » seul mélangeait réglage bien saisi et conseil qui a marché.
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import conseils_basketvibe as cs  # noqa: E402
import rapport_match_basketvibe as rm  # noqa: E402

MATCHS_PAR_PASSAGE = 3   # choisi par Claude : le passage lit déjà un à trois matchs pour ses rapports
JOURS_SANS_PAGE = 14     # choisi par Claude : même délai que conseils.DELAI_SANS_CRITERE_J
SAISIE = ("e", "c")      # types de critère qui prouvent le réglage joué, jamais son effet
INJOIGNABLE = ("522", "timeout", "délai", "statement timeout", "timed out")


def _panne(x) -> bool:
    return any(m in str(x).lower() for m in INJOIGNABLE)


def issue(critere: list, detail: list) -> str:
    """Ce que dit un jugement, critère par critère (une ligne de détail par critère, « … : oui », « … : non » ou « donnée manquante ») :
    pas suivi (réglage joué différent), non mesuré (rien ne mesure l'effet, ou donnée manquante), juste ou faux."""
    tient = [None if "donnée manquante" in str(d) else str(d).rstrip().endswith(": oui") for d in detail]
    if not isinstance(critere, list) or len(tient) != len(critere):
        return "non mesuré"
    saisie = [t for k, t in zip(critere, tient) if k["type"] in SAISIE]
    effet = [t for k, t in zip(critere, tient) if k["type"] not in SAISIE]
    if False in saisie:
        return "pas suivi"
    if not effet or None in saisie + effet:
        return "non mesuré"
    return "juste" if all(effet) else "faux"


def bilan(verdicts: dict, conseils: list) -> str:
    """Une ligne pour l'utilisateur : « n justes, n faux, n pas suivis, n sans effet mesuré » ; vide si rien n'a été jugé."""
    crit = {c["id"]: c["critere"] for c in conseils}
    n = [issue(crit.get(k), detail) for k, (_, detail) in verdicts.items()]
    mots = (("juste", "juste", "justes"), ("faux", "faux", "faux"), ("pas suivi", "pas suivi", "pas suivis"),
            ("non mesuré", "sans effet mesuré", "sans effet mesuré"))
    return ", ".join(f"{n.count(k)} {un if n.count(k) == 1 else plusieurs}" for k, un, plusieurs in mots if n.count(k))


def sans_match(conseils: list, jour_paris: str) -> dict:
    """Conseils dont le match n'est toujours pas en base JOURS_SANS_PAGE jours après : « non testé », sinon ils resteraient ouverts pour toujours."""
    limite = (dt.date.fromisoformat(jour_paris) - dt.timedelta(days=JOURS_SANS_PAGE)).isoformat()
    return {c["id"]: ("non testé", [f"page du match du {c['match']['jour']} jamais exportée : donnée manquante"])
            for c in conseils if str(c["match"]["jour"]) < limite}


def juger_tout(executer, jour_paris: str, ecrire=True, matchs_max=None) -> tuple:
    """(verdicts {id: (statut, détail)}, échecs [texte]) ; lève ConnectionError si la base est injoignable deux fois de suite.
    Seuls les matchs visés par un conseil ouvert sont lus, un jour à venir jamais. matchs_max : matchs jugés au plus, les plus anciens d'abord ;
    un match en échec ne compte pas (il bloquerait la file). Chaque verdict est écrit tout de suite : une coupure garde les précédents."""
    ouverts = [c for c in cs.charger() if c["statut"] == "ouvert" and isinstance(c["critere"], list) and c.get("match")]
    verdicts, echecs, pannes, lus = {}, [], 0, 0

    def garder(v):
        verdicts.update(v)
        if v and ecrire:
            cs.appliquer(v, jour_paris)
    for j in sorted({str(c["match"]["jour"]) for c in ouverts}):
        if j > jour_paris or (matchs_max and lus >= matchs_max):
            break
        du_jour = [c for c in ouverts if str(c["match"]["jour"]) == j]
        try:
            _, rows = executer(f"select competition, opponent from gold.bv_match_report where match_day = '{j}' "
                               "and competition in ('league', 'cup', 'friendly')")
            matchs = [{"competition": r[0], "opponent": r[1], "match_day": j} for r in rows]
        except BaseException as x:  # noqa: BLE001 - SystemExit de sql.py
            pannes += 1
            echecs.append(f"{j} : {str(x)[:80]}")
            if pannes >= 2 and _panne(x):
                raise ConnectionError("base injoignable")
            continue
        pannes = 0
        garder(sans_match([c for c in du_jour if not any(cs.vise(c, m) for m in matchs)], jour_paris))
        for a in [m["opponent"] for m in matchs if any(cs.vise(c, m) for c in du_jour)]:
            try:
                garder(rm.verdicts(rm.lire_donnees(dt.date.fromisoformat(j), a)))
            except BaseException as x:  # noqa: BLE001
                pannes += 1
                echecs.append(f"{j} {a} : {str(x)[:80]}")
                if pannes >= 2 and _panne(x):
                    raise ConnectionError("base injoignable")
                continue
            print("jugé", j, a, flush=True)
            pannes, lus = 0, lus + 1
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
        conseils = cs.charger()
        v, echecs = juger_tout(sqlmod.executer, paris().strftime("%Y-%m-%d"), "--a-blanc" not in argv,
                               MATCHS_PAR_PASSAGE if "--passage" in argv else None)
    except ConnectionError:
        print("base injoignable")
        return 3
    print(resume(v))
    if b := bilan(v, conseils):
        print("BILAN", b)
    for e in echecs:
        print("échec :", e)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
