"""Portes de fraîcheur contre la base réelle (09/12/2026, lecture seule).
Le passage du 08/12 a demandé « Roster : jamais exporté » alors que l'effectif du club était capturé : la requête `roster_capture`
échouait (uuid = text) et `fraicheur._captures` traduisait l'échec en « jamais exporté ». Il demandait aussi la page du match
Naked Spartans (05/12) alors que le dernier match de ligue joué était BC KIT (07/12, sans heure de coup d'envoi en base).
Ce test lit les mêmes requêtes que le plan, applique `fraicheur.verifier`, puis vérifie chaque export demandé par une requête
indépendante : échec si une porte dit « jamais exporté », « absente » ou « périmé » alors que la base a une capture assez récente,
si une requête de la porte est en erreur, ou si la page demandée n'est pas celle du dernier match de ligue joué.
Lancer : python -I pipelines/test_portes_donnees_reelles.py   (code 1 si une porte se trompe, 2 si la base est injoignable)
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aujourdhui as au  # noqa: E402
import fraicheur as fr  # noqa: E402
import heure_paris  # noqa: E402
import sql as sqlmod  # noqa: E402

NOMS = ("gold.bv_exports_state", "etat_match", "roster_capture")


def lire(q):
    cols, lignes = sqlmod.executer(q)
    return [dict(zip(cols, l)) for l in lignes]


def capture_independante(m, etat_vue, matchs):
    """Dernière capture du contenu demandé, lue sans passer par la requête de la porte ; None si aucune."""
    e = m["ecran"]
    if e == fr.ROSTER:  # effectif de NOTRE équipe, toutes pages confondues (club, player, roster…)
        q = ("select max(r.captured_at at time zone 'Europe/Paris') as c from silver.bv_player_daily p "
             "join bronze.raw_pages r on r.id = p.capture_id where p.team_id in (select team_id::text from silver.bv_my_team)")
    elif e == fr.MARCHE:
        q = "select max(captured_at at time zone 'Europe/Paris') as c from bronze.raw_pages where game = 'basketvibe' and page_type = 'transfers'"
    elif e.startswith("aperçu "):
        fx = e.split(" ", 1)[1]
        q = (f"select max(captured_at at time zone 'Europe/Paris') as c from silver.bv_fixture_api "
             f"where fixture_id::text = {sqlmod.litteral(fx)} and part = 'preview'")
    elif e.startswith("page du match de ligue "):
        fx = e.rsplit(" ", 1)[1]
        r = next(x for x in matchs if str(x["fixture_id"]) == fx)
        debut = r.get("coup_envoi_paris") or f"{str(r['day'])[:10]}T00:00:00"
        q = (f"select max(captured_at at time zone 'Europe/Paris') as c from silver.bv_fixture_api "
             f"where fixture_id::text = {sqlmod.litteral(fx)} and captured_at at time zone 'Europe/Paris' > {sqlmod.litteral(str(debut))}")
    else:  # Finances, Entraînement : la vue des exports est la source
        return fr._dt(etat_vue.get(e))
    return fr._dt(lire(q)[0]["c"])


def seuil(m):
    """(max_h, après) de l'export dans sa porte."""
    p = fr._BV["portes"][m["porte"]]
    cle = ("roster" if m["ecran"] == fr.ROSTER else "marche" if m["ecran"] == fr.MARCHE else "finances" if m["ecran"] == fr.FINANCES
           else "entrainement" if m["ecran"] == fr.ENTRAINEMENT else "apercu" if m["ecran"].startswith("aperçu") else None)
    s = p.get(cle) or {} if cle else {}
    return s.get("max_h"), s.get("apres_traitement")


def main() -> int:
    try:
        res = au.lire_tout(sqlmod.executer, requetes={k: au.REQUETES[k] for k in NOMS})
    except Exception as e:  # noqa: BLE001
        print(f"base injoignable : {e}")
        return 2
    donnees, erreurs = res[0], res[1]
    maintenant = heure_paris.paris().replace(tzinfo=None)
    fautes = [f"requête de porte en erreur : {k} — {erreurs[k]}" for k in NOMS if erreurs.get(k)]
    if fautes and all(k in erreurs for k in ("gold.bv_exports_state", "etat_match")):
        print("base injoignable")
        return 2
    etat_vue = {r["ecran"]: r["dernier_paris"] for r in fr._rows(donnees, "gold.bv_exports_state")}
    matchs = fr._rows(donnees, "etat_match")
    dim = fr.dernier_dimanche_4h(maintenant)
    for m in fr.verifier(donnees, maintenant):
        c = capture_independante(m, etat_vue, matchs)
        if m["ecran"].startswith("page du match de ligue "):
            joues = [r for r in matchs if r.get("competition_kind") == "ligue" and r.get("played")]
            dernier = max(joues, key=lambda r: (str(r["day"]), str(r.get("coup_envoi_paris") or "")))
            if not m["ecran"].endswith(str(dernier["fixture_id"])):
                fautes.append(f"{m['quoi']} : ce n'est pas le dernier match de ligue joué ({dernier['opponent']}, {dernier['day']})")
            if c is not None:
                fautes.append(f"{m['quoi']} — {m['age']} — alors que la base a une capture d'après le match du {c:%d/%m %H:%M}")
            continue
        max_h, apres = seuil(m)
        if c is None:
            continue
        age = (maintenant - c).total_seconds() / 3600
        frais = (max_h is None or age < max_h) and (not apres or c > dim)
        if frais or "jamais" in m["age"]:
            fautes.append(f"{m['quoi']} — porte : {m['age']} — base : capture du {c:%d/%m %H:%M} ({age:.0f} h, seuil {max_h} h)")
    for f in fautes:
        print("ÉCHEC", f)
    print(f"{len(fautes)} incohérence(s) porte / base au {maintenant:%d/%m %H:%M}")
    return 1 if fautes else 0


if __name__ == "__main__":
    sys.exit(main())
