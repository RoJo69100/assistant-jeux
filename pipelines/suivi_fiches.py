"""Suivi des fiches BasketVibe sur les matchs officiels (26/12/2026) : une ligne du plan court, qui compte et n'explique pas.

Spec : docs/superpowers/specs/2026-12-26-suivi-fiches-design.md. Test : python -I pipelines/test_suivi_fiches.py
"""
import datetime as dt
import re

DEBUT = dt.date(2026, 12, 2)
SEUIL_SUIVIE = 0.8  # part des réglages joués égaux à la fiche
MINUTES_MAX = 36
AGE_MAX_FICHE = 7  # jours : au-delà, c'est la fiche du match aller contre le même club
ASSEZ = 10  # matchs « suivie » ET « sans fiche » avant de retirer la réserve
CLE = "suivi_officiels"
REGLAGES = ("off", "role", "tir", "agress")
GROUPES = (("suivie", "fiche suivie"), ("peu suivie", "peu suivie"), ("sans fiche", "sans fiche"))
ILLISIBLE = "Suivi des fiches : non calculé (base illisible)"
# paliers de la page du match : 0 à 4 en base, 1 à 5 à l'écran ; jointure externe : un match sans page garde une ligne, sans joueur
SQL = ("select r.fixture_id, r.match_day::text as jour, r.competition, r.opponent, r.my_result, r.margin, l.name, l.min, "
       "l.offensive_focus_tier + 1 as off, l.role_tier + 1 as role, l.shot_tier + 1 as tir, l.defense_tier + 1 as agress "
       "from gold.bv_match_report r left join gold.bv_match_player_lines l on l.fixture_id = r.fixture_id "
       f"where r.competition in ('league', 'cup') and r.match_day >= date '{DEBUT}' order by r.match_day")


def charger(lire_tout, executer, donnees) -> None:
    """Lue hors du lot commun : une requête en échec dans ce lot supprime tout le plan (aujourdhui.main, 01/12)."""
    lu, _, _ = lire_tout(executer, None, {CLE: SQL})
    donnees[CLE] = lu[CLE]


def classer(joueurs, fiche, jour) -> str:
    """« suivie », « peu suivie », « sans fiche » ou « inconnu » (page du match absente ou rien de comparable)."""
    import etat_jour as ej
    entres = [j for j in joueurs if float(j.get("min") or 0) > 0]
    if not entres:
        return "inconnu"
    date = re.search(r"(\d{4}-\d{2}-\d{2})", (fiche or {}).get("fichier") or "")
    if not fiche or not fiche.get("joueurs") or (date and (jour - dt.date.fromisoformat(date.group(1))).days > AGE_MAX_FICHE):
        return "sans fiche"
    egaux = total = 0
    for j in entres:
        f = next((x for x in fiche["joueurs"] if x.get("minutes") and ej._meme(x["nom"], j["name"])), None)
        for cle in REGLAGES if f else ():
            if f.get(cle) is not None and j.get(cle) is not None:
                total += 1
                egaux += int(f[cle]) == int(j[cle])
    return "inconnu" if not total else "suivie" if egaux / total >= SEUIL_SUIVIE else "peu suivie"


def _bilan(libelle, matchs) -> str:
    if not matchs:
        return f"{libelle} 0"
    v = sum(m["my_result"] == "W" for m in matchs)
    marge = f"{sum(float(m['margin']) for m in matchs) / len(matchs):+.1f}".removesuffix(".0").replace("-", "−").replace(".", ",")
    return f"{libelle} {len(matchs)} ({v} V {len(matchs) - v} D, {marge})"


def ligne(donnees, fiche_de) -> str | None:
    """Ligne du plan court ; None sans donnée (rejeu, aucun match). `fiche_de(genre, adversaire, jour du match, jour)`."""
    if CLE not in donnees or donnees[CLE] == "rejeu":
        return None
    if donnees[CLE] is None:
        return ILLISIBLE
    cols, lignes = donnees[CLE]
    matchs = {}
    for l in lignes:
        r = dict(zip(cols, l))
        matchs.setdefault(str(r["fixture_id"]), []).append(r)
    if not matchs:
        return None
    groupes, longs = {}, []
    for joueurs in matchs.values():
        m, jour = joueurs[0], dt.date.fromisoformat(str(joueurs[0]["jour"])[:10])
        try:
            genre = "coupe" if m["competition"] == "cup" else "ligue"
            groupe = classer(joueurs, fiche_de(genre, m["opponent"], jour, jour), jour)
        except Exception:  # noqa: BLE001 — une fiche illisible ne supprime pas le plan ; le match est compté « inconnu »
            groupe = "inconnu"
        groupes.setdefault(groupe, []).append(m)
        if any(float(j.get("min") or 0) > MINUTES_MAX for j in joueurs):
            longs.append(m)
    parts = [_bilan(libelle, groupes.get(g, [])) for g, libelle in GROUPES]
    if groupes.get("inconnu"):
        parts.append(f"inconnu {len(groupes['inconnu'])}")
    parts.append(_bilan(f"plus de {MINUTES_MAX} min", longs))
    peu = min(len(groupes.get(g, [])) for g in ("suivie", "sans fiche")) < ASSEZ
    return f"{len(matchs)} officiels depuis le {DEBUT:%d/%m} : " + " · ".join(parts) + (" — trop peu pour conclure" if peu else "")
