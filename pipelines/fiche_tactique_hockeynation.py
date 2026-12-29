"""Fiche tactique Hockey Nation d'une équipe : tableau complet à recopier dans l'écran Lineups (lecture seule, sans modèle).

Équipes : bloc `equipes` de docs/attentes/jeux/hockeynation.yaml (PRO, ISL, ISL21, HUA ; ids dans match_engine_etat.EQUIPES_ID).
Sources lues (silver.hn_api) : dernier roster de l'équipe, dernier export Lineups (s'il existe), pages de calendrier
(prochain match). Verrouillage = coup d'envoi − 1 h (lignes prises en compte au moins 1 h avant, sinon −30 % ;
skill hockeynation-match-calendrier, 06-mises-a-jour et 07-condition-plan-de-jeu).

Règles de choix (toutes citées dans la fiche) :
- lignes et paires : postes listés du joueur seulement (hors poste −20 %, 02-lignes-pro) ; note décroissante ; seuils d'endurance
  L1 7+, L2 6+, D1 8+, D2 6+, G1 7+ tolérés à −1 (Discord talonflame1 2026-04-04, docs/attentes/jeux/hockeynation.yaml `seuils`) ;
  amateurs (−5 % pour l'équipe) et joueurs sans note lue en dernier recours ;
- jeu de puissance : SHO + PAS + SKA (Discord a_ferk, c0ntrail 2026-07-19), +1 SHO/PAS si Powerplay Specialist ;
- infériorité : DEF + CHK + SKA + PWR (guide, Players), +1 chacune si Penalty Killer ; le registre du 25/11 confirme sur 268
  équipes-matchs que l'infériorité pèse sur le résultat (PK 75,8 % en défaite, 87,0 % en victoire) ;
- 4 contre 4 : SKA + PAS + SHO ; gardien retiré : SHO + PAS ; un joueur une seule fois par type (PP, PK4, PK3, 4 contre 4) ;
- PRO (28/12, utilisateur) : au début de saison (aucun match de ligue joué) et dès que l'effectif diffère de celui du dernier match
  de ligue, toutes les cases sont recalculées avec l'effectif actuel (motif_recalcul, placer) ; sinon la saisie du jeu est gardée.

Usage : python -I pipelines/fiche_tactique_hockeynation.py <PRO|ISL|ISL21|HUA> [--jour AAAA-MM-JJ] [--ecrire]
"""
import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import match_engine_etat as me  # noqa: E402
import validateur as va  # noqa: E402  (03/12 : contraintes de la fiche PRO, moteur unique étape 3)
import sql as sqlmod  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
BRIEFS = RACINE / "outputs/hockeynation/briefs"
ID = {v: k for k, v in me.EQUIPES_ID.items()}
NOM = {"PRO": "PRO (Chomelix Cows)", "ISL": "équipe nationale d'Islande", "ISL21": "Islande U21 (nationale)", "HUA": "Huaraz Lamas (tournoi)"}
FICHIER = {"PRO": "pro", "ISL": "islande", "ISL21": "islande-u21", "HUA": "huaraz-lamas"}
EXPORT_LINEUPS = {"PRO": "l'onglet Lineups de l'équipe PRO", "ISL": "l'onglet Lineups de l'équipe nationale (Iceland)",
                  "ISL21": "l'onglet Lineups de l'équipe nationale U21 (Iceland U21)",
                  "HUA": "l'onglet Lineups de l'équipe de tournoi Huaraz Lamas (page de l'équipe dans Queens League: Nine Lives)"}
SEUIL_END = {"L1": 7, "L2": 6, "D1": 8, "D2": 6, "G1": 7}
TOLERANCE = 1
# 25/11 : unités spéciales (PP, PK, 4 contre 4) : END ≥ 5 d'abord. Chaque présence coûte de la condition selon l'END et une condition de
# 80 % = compétences à 80 % (skill hockeynation-match-calendrier, 02-lignes-pro) ; une unité spéciale ajoute des présences à celles de la
# ligne. Seuil repris de la 2e ligne (L2 6+, toléré à −1, Discord talonflame1 2026-04-04) : aucun seuil propre aux unités n'est publié.
SEUIL_UNITE = SEUIL_END["L2"] - TOLERANCE
# 28/12 : recalcul PRO. Temps de glace par match (secondes) : étude PRO, 33 matchs prouvés (match_engine_etat, étude (b)).
TEMPS_AVANT = {"L1": 1147, "L2": 992, "L3": 886, "L4": 583}
TEMPS_DEF = {"L1": 1347, "L2": 1188, "L3": 835}
# Un point d'END sous le seuil toléré coûte 10 points de note. Fixé par Claude, à valider : la perte de condition par niveau d'END n'est pas
# publiée ; avec 10, le calcul redonne les lignes saisies par l'utilisateur le 23/12.
MALUS_END = 10
PLAN = {"tempo": ("tempo", ["lent", "normal", "rapide"]), "mentality": ("mentalité", ["défensive", "équilibrée", "offensive"]),
        "aggression": ("agressivité", ["calme", "normale", "agressive"]), "puckPressure": ("pression sur le palet", ["légère", "normale", "forte"]),
        "shiftLength": ("durée des présences", ["courte (35-40 s)", "normale (41-49 s)", "longue (50-55 s)"]),
        "pullGoalie1": ("retrait du gardien à 1 but", ["jamais", "parfois", "toujours"]),
        "pullGoalie2": ("retrait du gardien à 2 buts", ["jamais", "parfois", "toujours"])}  # libellés : resume.md § Plan de jeu
UNITES = [("PP1", ["C", "LW", "RW", "D", "ANY"]), ("PP2", ["C", "LW", "RW", "D", "ANY"]),
          ("PK4-1", ["FW1", "FW2", "LD", "RD"]), ("PK4-2", ["FW1", "FW2", "LD", "RD"]),
          ("PK3-1", ["FW", "LD", "RD"]), ("PK3-2", ["FW", "LD", "RD"]),
          ("4V4-1", ["FW1", "FW2", "LD", "RD"]), ("4V4-2", ["FW1", "FW2", "LD", "RD"]), ("EXT", ["FW1", "FW2"])]
LIBELLE_UNITE = {"PP1": "jeu de puissance 1", "PP2": "jeu de puissance 2", "PK4-1": "infériorité 1 (4 joueurs)",
                 "PK4-2": "infériorité 2 (4 joueurs)", "PK3-1": "infériorité à 3, unité 1", "PK3-2": "infériorité à 3, unité 2",
                 "4V4-1": "4 contre 4, unité 1", "4V4-2": "4 contre 4, unité 2", "EXT": "gardien retiré"}

Q_ROSTER = """select body from silver.hn_api where route in ('/team/:id/roster', '/user-tournament-team/:id/roster')
 and endpoint like '%{id}%' order by captured_at desc limit 1"""
Q_LINEUPS = "select captured_at, body from silver.hn_api where route = '/team/:id/lineups' and endpoint like '%{id}%' order by captured_at desc limit 1"
Q_CAL = """select body from silver.hn_api where route in ('/club/:id/game-overview', '/team/:id/schedule', '/nation/:id/game-overview',
 '/user-tournament-team/:id/game-overview') and captured_at > now() - interval '3 days' and body::text like '%{id}%' order by captured_at desc limit 6"""


def _json(x):
    return json.loads(x) if isinstance(x, str) else x


def joueurs_de(roster):
    """[{id, nom, postes, note, comp, ...}] depuis le corps d'un roster (players[] ou liste)."""
    pl = roster.get("players", roster) if isinstance(roster, dict) else roster
    res = []
    for p in pl:
        comp = {s["id"]: s.get("lvl") for s in p.get("skills", [])}
        res.append({"id": p["id"], "nom": f"{p['firstname']} {p['lastname']}", "postes": p.get("positions") or [],
                    "note": p.get("rating"), "comp": comp, "amateur": bool(p.get("amateur")), "goalie": bool(p.get("goalie")),
                    "fatigue": p.get("tiredness"), "fatigue_bloque": bool(p.get("tired")),
                    "speciales": [s["id"] for s in p.get("specialSkills") or []],
                    "xp": p.get("xp") if isinstance(p.get("xp"), int) else None})   # 03/12 : expérience 0-10, None si absente
    return res


def c(j, k):
    return j["comp"].get(k) or 0


def valeur(j, critere):
    bonus_pp = 1 if "powerplay-specialist" in j["speciales"] else 0
    bonus_pk = 1 if "penalty-killer" in j["speciales"] else 0
    if critere == "PP":
        return c(j, "SHO") + c(j, "PAS") + c(j, "SKA") + 2 * bonus_pp
    if critere == "PK":
        return c(j, "DEF") + c(j, "CHK") + c(j, "SKA") + c(j, "PWR") + 4 * bonus_pk
    if critere == "4V4":
        return c(j, "SKA") + c(j, "PAS") + c(j, "SHO")
    return c(j, "SHO") + c(j, "PAS")  # EXT


def ordre_ligne(j, seuil):
    """Clé de tri : vrai joueur noté d'abord, note ensuite, seuil d'endurance (toléré à −1) pour départager ; un joueur sous
    le seuil est signalé (confiance faible), pas écarté : la lineup PRO validée le 29/10 garde Seppälä (END 4) en D1."""
    fiable = j["note"] is not None and not j["amateur"]
    return (fiable, j["note"] or 0, seuil is None or c(j, "END") >= seuil - TOLERANCE)


def seuil_de(ligne, poste):
    """Seuil d'END de la case (L1, L2, D1, D2), None pour L3 et L4."""
    if poste in ("LD", "RD"):
        return SEUIL_END.get({"L1": "D1", "L2": "D2"}.get(ligne))
    return SEUIL_END.get(ligne) if ligne in ("L1", "L2") else None


def affecter(valeurs):
    """Affectation de valeur totale maximale (méthode hongroise) : valeurs[case][joueur], au moins autant de joueurs que de cases.
    Rend la liste joueur par case."""
    n, m, inf = len(valeurs), len(valeurs[0]), float("inf")
    u, v, p, way = [0] * (n + 1), [0] * (m + 1), [0] * (m + 1), [0] * (m + 1)
    for i in range(1, n + 1):
        p[0], j0 = i, 0
        minv, vu = [inf] * (m + 1), [False] * (m + 1)
        while True:
            vu[j0] = True
            i0, delta, j1 = p[j0], inf, 0
            for j in range(1, m + 1):
                if not vu[j]:
                    cur = -valeurs[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j], way[j] = cur, j0
                    if minv[j] < delta:
                        delta, j1 = minv[j], j
            for j in range(m + 1):
                if vu[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while j0:
            p[j0] = p[way[j0]]
            j0 = way[j0]
    res = [None] * n
    for j in range(1, m + 1):
        if p[j]:
            res[p[j] - 1] = j - 1
    return res


def placer(patineurs, en_place):
    """28/12 : {(ligne, poste): joueur} des 18 cases, meilleure répartition d'ensemble : aucun trou évitable, amateurs en dernier, puis
    note (moins MALUS_END par point d'END sous le seuil toléré) pesée par le temps de glace ; à égalité, le joueur en place, puis l'XP."""
    cases = [(li, p) for li in TEMPS_AVANT for p in ("LW", "C", "RW")] + [(li, p) for li in TEMPS_DEF for p in ("LD", "RD")]

    def val(case, j):
        ligne, poste = case
        if poste not in j["postes"]:
            return -10 ** 10  # hors de ses postes : jamais, la case reste vide
        temps = (TEMPS_DEF if poste in ("LD", "RD") else TEMPS_AVANT)[ligne]
        seuil = seuil_de(ligne, poste)
        manque = max(0, seuil - TOLERANCE - c(j, "END")) if seuil else 0
        fiable = j["note"] is not None and not j["amateur"]
        return (0 if fiable else -10 ** 8) + temps * 100 * ((j["note"] or 0) - MALUS_END * manque) + \
            (50 if en_place.get(case) == j["nom"] else 0) + (j.get("xp") or 0)
    vides = [-10 ** 9] * len(cases)
    choix = affecter([[val(k, j) for j in patineurs] + vides for k in cases])
    return {k: patineurs[i] for k, i in zip(cases, choix) if i < len(patineurs)}


def decidees(decision, ideal):
    """{(ligne, poste): joueur} des cases décidées avec l utilisateur (lineup-decidee.json). Vide si les joueurs décidés ne sont
    plus exactement ceux que le calcul met dans ces cases (effectif changé) : la décision ne crée ainsi ni doublon ni trou."""
    cases = {tuple(k.split(" ", 1)): v for k, v in ((decision or {}).get("cases") or {}).items()}
    la = {j["id"]: j for k, j in ideal.items() if k in cases}
    return {k: la[i] for k, i in cases.items()} if cases and sorted(cases.values()) == sorted(la) else {}


def motif_recalcul(jeu, joueurs, ref):
    """28/12 : pourquoi recalculer la lineup PRO, ou None (la saisie du jeu est gardée). ref : {matchs_joues, ids_dernier_match}."""
    if not ref.get("matchs_joues"):
        return "début de saison : aucun match de ligue joué, toutes les cases sont recalculées avec l'effectif actuel"
    if any("(parti)" in str(n) or str(n).startswith("joueur hors roster") for k, n in (jeu or {}).items() if k != "gameplan"):
        return "changement d'effectif : un joueur de la lineup est parti, toutes les cases sont recalculées"
    if ref.get("ids_dernier_match") is not None and {j["id"] for j in joueurs} != set(ref["ids_dernier_match"]):
        return "changement d'effectif depuis le dernier match de ligue : toutes les cases sont recalculées"
    return None


def composer(joueurs, en_place=None, fige=None, ensemble=False):
    """{(ligne, poste): joueur} pour G, L1-L4, paires D, unités spéciales. en_place : {(ligne, poste): nom} du jeu ;
    à valeur égale, le joueur déjà en place garde la case (aucun changement sans gain)."""
    en_place = en_place or {}
    pris, out = set(), {}
    patineurs = [j for j in joueurs if not j["goalie"]]
    gardiens = sorted([j for j in joueurs if j["goalie"] and j["note"] is not None],
                      key=lambda j: (not j["fatigue_bloque"], not j["amateur"], c(j, "END") >= SEUIL_END["G1"] - TOLERANCE, j["note"]), reverse=True)
    if gardiens:
        out[("G", "SG")] = gardiens[0]
    if len(gardiens) > 1:
        out[("G", "BG")] = gardiens[1]
    if ensemble:  # 28/12 : recalcul PRO, répartition d'ensemble
        out.update(placer(patineurs, en_place))
        pris = {j["id"] for (ligne, _), j in out.items() if ligne != "G"}
    for ligne, seuil_f, seuil_d in () if ensemble else (("L1", "L1", "D1"), ("L2", "L2", "D2"), ("L3", None, None), ("L4", None, None)):
        for poste in ("C", "LW", "RW") + (("LD", "RD") if ligne != "L4" else ()):
            seuil = SEUIL_END.get(seuil_d if poste in ("LD", "RD") else seuil_f) if (seuil_d or seuil_f) else None
            cand = [j for j in patineurs if poste in j["postes"] and j["id"] not in pris]
            if not cand:
                continue
            # 03/12 : à valeur égale, le joueur en place garde la case, puis le plus expérimenté la prend
            best = max(cand, key=lambda j: (ordre_ligne(j, seuil), en_place.get((ligne, poste)) == j["nom"], j.get("xp") or 0))
            out[(ligne, poste)] = best
            pris.add(best["id"])
    dans_lignes = [j for j in patineurs if j["id"] in pris]
    avants = [j for j in dans_lignes if set(j["postes"]) & {"C", "LW", "RW"}]
    defs = [j for j in dans_lignes if set(j["postes"]) & {"LD", "RD"}]
    charge = {}  # nombre d'unités déjà tenues par joueur (sa ligne comptée 1) : sous le seuil d'END, le moins chargé d'abord
    for (ligne, _), j in out.items():  # poids de la ligne selon son temps de glace (étude PRO du 25/11 : D1 23 min, D2 20, D3 14, L4 10)
        charge[j["id"]] = {"L1": 3, "L2": 2}.get(ligne, 1)
    fige = fige or {}
    nb_unites = {}  # unités spéciales tenues par joueur (PP, PK, 4 contre 4)
    par_nom = {j["nom"]: j for j in patineurs}
    for type_, unites, crit in (("PP", ("PP1", "PP2"), "PP"), ("PK4", ("PK4-1", "PK4-2"), "PK"), ("PK3", ("PK3-1", "PK3-2"), "PK"),
                                ("4V4", ("4V4-1", "4V4-2"), "4V4"), ("EXT", ("EXT",), "EXT")):
        utilises = set()
        for (u, slot), nom in fige.items():  # cases gardées (PRO : joueur du jeu au-dessus du seuil d'END)
            if u in unites and nom in par_nom:
                out[(u, slot)] = par_nom[nom]
                utilises.add(par_nom[nom]["id"])  # 30/11 : une case gardée compte comme prise (doublon Burns en 4 contre 4)
                if type_ != "EXT":
                    nb_unites[par_nom[nom]["id"]] = nb_unites.get(par_nom[nom]["id"], 0) + 1
                charge[par_nom[nom]["id"]] = charge.get(par_nom[nom]["id"], 0) + 1
        for u in unites:
            for slot in dict(UNITES)[u]:
                if (u, slot) in out:
                    continue
                if slot in ("LD", "RD"):
                    pool = [j for j in defs if slot in j["postes"]]
                elif slot == "D":
                    pool = defs
                elif slot in ("C", "LW", "RW"):
                    pool = [j for j in avants if slot in j["postes"]]
                elif slot == "ANY":
                    pool = dans_lignes
                else:  # FW, FW1, FW2
                    pool = avants
                pool = [j for j in pool if j["id"] not in utilises]
                if pool:
                    # 25/11 : un joueur sous le seuil d'END des unités (SEUIL_UNITE) tient au plus UNE unité spéciale en plus de sa ligne,
                    # sauf s'il n'y a personne d'autre ; joueur sans note lue en dernier ; puis la formule de l'unité.
                    libre = lambda j: crit == "EXT" or c(j, "END") >= SEUIL_UNITE or nb_unites.get(j["id"], 0) == 0  # noqa: E731
                    # 30/11 : à valeur égale, le joueur déjà à cette case la garde (plus d'échange FW1 / FW2 sans gain)
                    best = max(pool, key=lambda j: (j["note"] is not None, libre(j), valeur(j, crit), en_place.get((u, slot)) == j["nom"],
                                                    j["nom"] in {v for (uu, _), v in en_place.items() if uu == u}, j["note"] or 0))
                    if crit != "EXT":
                        nb_unites[best["id"]] = nb_unites.get(best["id"], 0) + 1
                    out[(u, slot)] = best
                    utilises.add(best["id"])
                    charge[best["id"]] = charge.get(best["id"], 0) + 1
    if ensemble:  # 28/12 : FW1 et FW2 d'une unité sont équivalents, un joueur gardé reste à sa case
        for u in ("PK4-1", "PK4-2", "4V4-1", "4V4-2", "EXT"):
            a, b = out.get((u, "FW1")), out.get((u, "FW2"))
            if a and b and (en_place.get((u, "FW1")) == b["nom"] or en_place.get((u, "FW2")) == a["nom"]):
                out[(u, "FW1")], out[(u, "FW2")] = b, a
    return out


def lineup_jeu(corps, joueurs, anciens=None):
    """{(ligne, poste): nom} de la lineup A exportée ; None si l'export est vide ou absent."""
    if not corps:
        return None
    a = next((l for l in corps if l.get("id") == "A"), None)
    if not a or not any(a.get("lines", {}).values()):
        return None
    noms = {**{i: f"{n} (parti)" for i, n in (anciens or {}).items()}, **{j["id"]: j["nom"] for j in joueurs}}  # 28/12 : parti nommé
    res = {(ligne, poste): noms.get(pid, f"joueur hors roster ({pid[:8]})") for ligne, s in a["lines"].items() for poste, pid in s.items()}
    res["gameplan"] = a.get("gameplan")
    return res


def prochain(cal_bodies, team_id, maintenant):
    """(datetime UTC du coup d'envoi, adversaire, type) du prochain match de l'équipe, ou None."""
    vus = []
    for b in cal_bodies:
        for g in _json(b) if isinstance(_json(b), list) else []:
            t = g.get("teams") or {}
            ids = {(t.get("home") or {}).get("id"), (t.get("away") or {}).get("id")}
            if team_id in ids and g.get("status") == "upcoming":
                quand = me._dt(g["scheduledAt"])
                if quand > maintenant:
                    autre = t["away"] if (t.get("home") or {}).get("id") == team_id else t["home"]
                    vus.append((quand, f"{autre.get('city', '')} {autre.get('nickname', '')}".strip(), g.get("type")))
    return min(vus) if vus else None


def paris(d):
    try:
        from zoneinfo import ZoneInfo
        return d.astimezone(ZoneInfo("Europe/Paris"))
    except Exception:  # noqa: BLE001 - tzdata absent : heure d'hiver
        return d.astimezone(dt.timezone(dt.timedelta(hours=1)))


def raison_ligne(j, ligne, poste):
    seuil_nom = ("D1" if ligne == "L1" else "D2" if ligne == "L2" else None) if poste in ("LD", "RD") else (ligne if ligne in ("L1", "L2") else None)
    end = c(j, "END")
    xp = j.get("xp")
    txt = f"note {j['note']}, END {end}" + (f" (seuil {seuil_nom} {SEUIL_END[seuil_nom]}+, toléré à −1)" if seuil_nom else "")
    txt += f", XP {xp}" if xp is not None else ", XP inconnue"   # 03/12 : départage à note égale
    if j["amateur"]:
        txt += " ; amateur (−5 % pour l'équipe) : aucun joueur noté à ce poste"
    if seuil_nom and end < SEUIL_END[seuil_nom] - TOLERANCE:
        txt += " ; sous le seuil : condition plus vite perdue, garder s'il reste le meilleur du poste"
    return txt


def confiance_ligne(j, ligne, poste):
    seuil_nom = ("D1" if ligne == "L1" else "D2" if ligne == "L2" else None) if poste in ("LD", "RD") else (ligne if ligne in ("L1", "L2") else None)
    if j["note"] is None or j["amateur"] or (seuil_nom and c(j, "END") < SEUIL_END[seuil_nom] - TOLERANCE):
        return "faible"
    return "moyenne"


def raison_unite(j, u):
    crit = "PP" if u.startswith("PP") else "PK" if u.startswith("PK") else "4V4" if u.startswith("4V4") else "EXT"
    form = {"PP": "SHO+PAS+SKA", "PK": "DEF+CHK+SKA+PWR", "4V4": "SKA+PAS+SHO", "EXT": "SHO+PAS"}[crit]
    sp = [s for s in j["speciales"] if s in ("powerplay-specialist", "penalty-killer")]
    end = c(j, "END")
    return (f"{form} = {valeur(j, crit)}" + (f" (dont {', '.join(sp)})" if sp else "") + f", END {end}"
            + (f" (sous le seuil des unités {SEUIL_UNITE} : une seule unité spéciale pour lui)" if crit != "EXT" and end < SEUIL_UNITE else ""))


def critere_de(u):
    return "PP" if u.startswith("PP") else "PK" if u.startswith("PK") else "4V4" if u.startswith("4V4") else "EXT"


def echange(case, actuel, j, joueurs, avant, apres):
    """28/12 (utilisateur : « chaque case changée dit qui sort, qui entre et le gain ») : « gain — sort X (…), entre Y (…) »."""
    ligne, poste = case
    unite = ligne != "G" and not ligne.startswith("L")
    sortant = next((x for x in joueurs if x["nom"] == actuel), None)
    signe = lambda n: (f"{n:+d}".replace("-", "−") if n else "0")  # noqa: E731

    def ou(nom, lineup, verbe):
        autre = next((f"{li} {p}" for (li, p), n in lineup.items() if n == nom and li.startswith("L")), None)
        return f"{verbe} {autre}" if autre else None
    if j is None:
        return f"case vide — sort {actuel}, aucun joueur du poste"
    if unite:
        crit = critere_de(ligne)
        force = lambda x: f"{valeur(x, crit)}, END {c(x, 'END')}"  # noqa: E731
        gain = f"{signe(valeur(j, crit) - valeur(sortant, crit))} à l'unité, END {signe(c(j, 'END') - c(sortant, 'END'))}" if sortant else "case comblée"
        sort = f"{actuel} ({force(sortant)})" if sortant else (actuel or "personne")
        return f"{gain} — sort {sort}, entre {j['nom']} ({force(j)})"
    detail = lambda x: f"note {x['note']}, END {c(x, 'END')}"  # noqa: E731
    vient = ou(j["nom"], avant, "vient de")
    entre = f"{j['nom']} ({detail(j)}" + (f", {vient})" if vient else ", n'était pas dans les lignes)" if ligne != "G" else ")")
    if not sortant:
        return f"case comblée, note {j['note']} — sort {actuel or 'personne'}, entre {entre}"
    va_ = ou(actuel, apres, "passe en")
    sort = f"{actuel} ({detail(sortant)}" + (f", {va_})" if va_ else ", sort des lignes)" if ligne != "G" else ")")
    gain = f"note {signe((j['note'] or 0) - (sortant['note'] or 0))}, END {signe(c(j, 'END') - c(sortant, 'END'))}"
    return f"{gain} — sort {sort}, entre {entre}"


def lire_etude():
    """Verdicts de pipelines/etude_evenements_hockeynation.py (outputs/hockeynation/etude-evenements.json) ; None si absent."""
    f = Path(__file__).resolve().parent.parent / "outputs" / "hockeynation" / "etude-evenements.json"
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def fiche(eq, roster, lineups_corps, lineups_quand, cal, maintenant, jour, classement=None, etude=None, ref=None, decision=None):
    """etude : verdicts de l'étude des événements (lire_etude()) ; un verdict chiffré remplace « aucune règle ne porte sur ce réglage »."""
    joueurs = joueurs_de(roster)
    ref = ref or {"matchs_joues": 1}  # sans référence lue : la saisie du jeu est gardée
    jeu = lineup_jeu(lineups_corps, joueurs, ref.get("anciens"))
    en_place = {k: v for k, v in (jeu or {}).items() if k != "gameplan"}
    motif = motif_recalcul(jeu, joueurs, ref) if eq == "PRO" else None
    dispo = [j for j in joueurs if j["id"] not in (ref.get("en_route") or ())]  # renvoyé dans une autre équipe : ne joue pas
    ideal = composer(dispo, en_place, ensemble=eq == "PRO")
    voulu = decidees(decision, ideal)
    ideal.update(voulu)
    apres = {k: j["nom"] for k, j in ideal.items()}
    pro = eq == "PRO" and motif is None  # la saisie du jeu est gardée
    nx = prochain(cal, ID[eq], maintenant)
    l = [f"# Hockey Nation — fiche tactique {NOM[eq]} du {jour}", ""]
    if eq == "PRO" and classement:  # en tête du plan PRO (consigne du 25/11)
        l += [classement, ""]
    if nx:
        verrou = nx[0] - dt.timedelta(hours=1)
        l.append(f"Prochain match : **{paris(nx[0]):%d/%m/%Y %H:%M} (heure de Paris)**, {nx[2]}, contre {nx[1]}. "
                 f"Verrouillage : **{paris(verrou):%d/%m/%Y %H:%M}** (lignes prises en compte au moins 1 h avant, sinon −30 % ; skill hockeynation-match-calendrier).")
    else:
        l.append("Prochain match : inconnu (aucune page de calendrier de l'équipe exportée depuis 3 jours).")
    l.append("")
    if jeu is None:
        l.append(f"**Lineups absent ou vide** : la fiche est la composition idéale d'après le roster ({len(joueurs)} joueurs). "
                 f"Exporte {EXPORT_LINEUPS[eq]} pour que la colonne « dans le jeu » soit remplie.")
        if eq == "ISL21":
            l.append("L'équipe est marquée gérée par l'IA (`bot: true`) dans l'export de l'équipe nationale : je ne sais pas si l'écran te laisse saisir ses lignes.")
        l.append("")
    else:
        l.append(f"Lineup A lue dans l'export Lineups du {paris(me._dt(lineups_quand)):%d/%m %H:%M}. 🔁 = case à changer.")
        l.append("")
    place_bilan = len(l)  # 28/12 : « N cases changent » ou « Rien ne change : pourquoi », écrit une fois le tableau fait
    l += ["| poste | dans le jeu aujourd'hui | à saisir | raison en une phrase | confiance |", "|---|---|---|---|---|"]

    def rang(ligne, poste, j_ideal, raison, conf, garder_jeu=False):
        actuel = jeu.get((ligne, poste)) if jeu else None
        if garder_jeu and actuel and (ligne, poste) not in voulu:
            # 25/11 : le joueur gardé est jugé avec les mêmes seuils d'endurance que les autres équipes (signalé s'il est sous le seuil)
            j_jeu = next((x for x in joueurs if x["nom"] == actuel), None)
            seuil_txt = raison_ligne(j_jeu, ligne, poste) if j_jeu and ligne in ("L1", "L2", "L3", "L4") else ""
            a_saisir = actuel
            raison = "garder : effectif inchangé depuis le dernier match de ligue" + (f" ; {seuil_txt}" if seuil_txt else "")
            conf = confiance_ligne(j_jeu, ligne, poste) if j_jeu and ligne in ("L1", "L2", "L3", "L4") else "moyenne"
        else:
            a_saisir = j_ideal["nom"] if j_ideal else "case vide (aucun joueur du poste)"
        change = (actuel or "") != a_saisir
        if change and jeu is not None and actuel != a_saisir:
            raison = echange((ligne, poste), actuel, j_ideal, joueurs, en_place, apres)
        if (ligne, poste) in voulu:  # 29/12 : trios échangés à sa demande, gardés d un passage à l autre
            raison, conf = decision["raison"], "faible"
        marque = "🔁 " if change and jeu is not None else ""
        l.append(f"| {marque}{ligne} {poste} | {actuel or ('—' if jeu is not None else 'inconnu')} | {a_saisir} | {raison} | {conf} |")

    l += ["| **Gardiens** | | | | |"]
    for poste, lib in (("SG", "titulaire"), ("BG", "remplaçant")):
        j = ideal.get(("G", poste))
        r = f"note {j['note']}, END {c(j, 'END')}" + (", fatigué (ne peut pas débuter)" if j and j["fatigue_bloque"] else "") if j else "aucun gardien"
        rang("G", f"{poste} ({lib})", j, r, "moyenne") if False else None
        actuel = jeu.get(("G", poste)) if jeu else None
        a_saisir = actuel if (pro and actuel) else (j["nom"] if j else "case vide")
        raison = "garder : effectif inchangé depuis le dernier match de ligue" if pro and actuel else r
        marque = "🔁 " if jeu is not None and (actuel or "") != a_saisir else ""
        if marque and j:
            raison = echange(("G", poste), actuel, j, joueurs, en_place, apres)
        l.append(f"| {marque}G {lib} | {actuel or ('—' if jeu is not None else 'inconnu')} | {a_saisir} | {raison} | moyenne |")
    for ligne in ("L1", "L2", "L3", "L4"):
        l.append(f"| **Ligne {ligne[1]} (attaque{' + paire D' if ligne != 'L4' else ''})** | | | | |")
        for poste in ("LW", "C", "RW") + (("LD", "RD") if ligne != "L4" else ()):
            j = ideal.get((ligne, poste))
            rang(ligne, poste, j, raison_ligne(j, ligne, poste) if j else "aucun joueur du poste", confiance_ligne(j, ligne, poste) if j else "faible", garder_jeu=pro)
    for u, slots in UNITES:
        l.append(f"| **{LIBELLE_UNITE[u].capitalize()}** | | | | |")
        for s in slots:
            j = ideal.get((u, s))
            garder = pro  # 28/12 : effectif inchangé = toute la saisie est gardée, unités comprises
            conf = "faible" if j and c(j, "END") < SEUIL_UNITE else "moyenne"
            rang(u, s, j, raison_unite(j, u) if j else "aucun joueur", conf, garder_jeu=garder)
    # Rôles (automatiques ou cachés) et réglages d'équipe
    l.append("| **Rôles** | | | | |")
    fof = sorted([j for j in joueurs if not j["goalie"] and j["note"] is not None], key=lambda j: c(j, "FOF"), reverse=True)[:2]
    sho = sorted([j for j in joueurs if not j["goalie"] and j["note"] is not None], key=lambda j: c(j, "SHO"), reverse=True)[:3]
    liste = lambda js, k: ", ".join("%s %s %s" % (j["nom"], k, c(j, k)) for j in js)  # noqa: E731 (f-string imbriqué refusé avant 3.12)
    l.append(f"| mises au jeu | automatique | rien à saisir ({liste(fof, 'FOF')}) | le jeu prend les 2 attaquants au meilleur FOF sur la glace (02-lignes-pro) | solide |")
    l.append(f"| tirs au but | automatique | rien à saisir ({liste(sho, 'SHO')}) | le jeu prend les meilleurs tireurs (02-lignes-pro) | solide |")
    l.append("| **Réglages d'équipe (plan de jeu, lineup A)** | | | | |")
    gp = (jeu or {}).get("gameplan") or {}
    for k, (lib, val) in PLAN.items():
        actuel = gp.get(k)
        act_txt = val[actuel] if isinstance(actuel, int) and 0 <= actuel < len(val) else ("—" if jeu is not None else "inconnu")
        cible = actuel if actuel is not None else 1
        raison = ("garder : le test du registre ne montre aucun effet décelable (arrêts 89,8 % en court contre 88,6 % en référence)"
                  if k == "shiftLength" and eq == "PRO" else "garder la valeur du jeu : aucune règle du registre ne porte sur ce réglage"
                  if actuel is not None else "valeur médiane : aucune règle du registre ne porte sur ce réglage")
        conf = "moyenne" if k == "shiftLength" and eq == "PRO" else "faible"
        v = ((etude or {}).get("verdicts") or {}).get(k)
        if v:   # 30/11 : l'étude des événements du moteur parle avant la valeur du jeu
            source = f"étude des événements du {etude.get('jour')} : {v['raison']}"
            if v.get("valeur") is not None:
                cible, raison, conf = v["valeur"], source, v.get("confiance", "faible")
            else:
                raison = ("garder la valeur du jeu ; " if actuel is not None else "valeur médiane ; ") + source
        l.append(f"| {lib} | {act_txt} | {val[cible]} | {raison} | {conf} |")
    l += ["", "Lineups B et C : copie de la lineup A. Un joueur n'apparaît qu'une fois par type (jeu de puissance, infériorité à 4, "
          "infériorité à 3, 4 contre 4). Poids exacts des compétences dans les unités spéciales : non publiés (formules sourcées en tête du script "
          "`pipelines/fiche_tactique_hockeynation.py`)."]
    if jeu is not None:
        n = sum(x.startswith("| 🔁") for x in l)
        pourquoi = (decision["raison"] if voulu else None) or motif or ("effectif inchangé depuis le dernier match de ligue, la saisie du jeu est gardée" if eq == "PRO" else "composition calculée sur l'effectif actuel")
        l[place_bilan:place_bilan] = [f"**{n} case(s) à changer** ; {pourquoi}." if n else
                                      f"**Rien ne change** : {pourquoi}" + (" ; le calcul redonne la lineup du jeu." if motif or eq != "PRO" else "."), ""]
    return "\n".join(l), ideal, jeu


def cases_changees(texte):
    """28/12 : [(case, dans le jeu, à saisir, gain)] des cases 🔁 du tableau à saisir (annexes exclues), pour le plan du jour."""
    res = []
    for x in texte.split("## Annexe")[0].splitlines():
        if x.startswith("| 🔁"):
            k = [y.strip() for y in x.strip("|").split("|")]
            res.append((k[0].replace("🔁", "").strip(), k[1], k[2], k[3].split(" — ")[0]))
    return res


def bilan(texte):
    """Ligne « N case(s) à changer ; pourquoi » ou « Rien ne change : pourquoi » de la fiche, sans gras."""
    return next((x.replace("**", "") for x in texte.splitlines() if x.startswith("**Rien ne change**") or "case(s) à changer**" in x), "")


def empreinte(texte):
    """Empreinte du tableau à saisir et du match visé : une page publiée n'est citée que si elle montre cette fiche."""
    utile = [x for x in texte.split("## Annexe")[0].splitlines() if x.startswith("|") or x.startswith("Prochain match")]
    return hashlib.sha256("\n".join(utile).encode("utf-8")).hexdigest()[:16]


Q_CLASSEMENT = """select captured_at, body from silver.hn_api where route = '/league/:id/standings' and body::text like '%{id}%'
 order by captured_at desc limit 1"""
MATCHS_SAISON = 30  # 30 matchs de ligue ; top 4 de chaque conférence en playoffs (skill hockeynation-match-calendrier, 01-competitions)
PLACES_PLAYOFFS = 4


def en_tete_classement(corps, quand, team_id):
    """Ligne « rang, points, matchs restants, écart à la ligne des playoffs » de la conférence de l'équipe."""
    for g in (corps or {}).get("groups", []):
        e = g["standing"]["entries"]
        moi = next((x for x in e if x["id"] == team_id), None)
        if not moi:
            continue
        ligne = sorted(e, key=lambda x: x["pos"])[PLACES_PLAYOFFS - 1]
        ecart = moi["pts"] - ligne["pts"]
        noms = {t["id"]: f"{t.get('city', '')} {t.get('nickname', '')}".strip() for t in corps.get("teams", [])}
        pos_txt = f"{moi['pos']}e de la conférence {g['title']}"
        cible = (f"{-ecart} point(s) derrière la 4e place ({noms.get(ligne['id'])}, {ligne['pts']} pts, {ligne['gp']} matchs)"
                 if ecart < 0 else f"{ecart} point(s) d'avance sur la 5e place" if moi["pos"] <= PLACES_PLAYOFFS else
                 f"à égalité de points avec la 4e place ({noms.get(ligne['id'])})")
        return (f"**Classement (relevé du {paris(me._dt(quand)):%d/%m %H:%M})** : {pos_txt}, {moi['pts']} points "
                f"({moi['won']} V, {moi['lost']} D, {moi['ot']} prol.), {moi['gp']} matchs joués, {MATCHS_SAISON - moi['gp']} restants ; "
                f"ligne des playoffs (top {PLACES_PLAYOFFS}) : {cible}.")
    return "Classement : non lu (aucun export de classement de la ligue contenant l'équipe)."


RANG_VERDICT = {"idéal": 2, "correct": 1, "contre-emploi": 0}
Q_FIT = "select name, position, verdict from gold.hn_player_fit where team_level = 'PRO' and is_main"


def compo_fit(joueurs, verdicts):
    """HYPOTHÈSE : lignes et paires d'après le fit des postes (gold.hn_player_fit : talents contre compétences clés du poste,
    hypothèse gold.hn_position_keys) ; à verdict égal, la note. {(ligne, poste): (nom, verdict)}."""
    pris, out = set(), {}
    pat = [j for j in joueurs if not j["goalie"] and j["note"] is not None]
    for ligne in ("L1", "L2", "L3", "L4"):
        for poste in ("C", "LW", "RW") + (("LD", "RD") if ligne != "L4" else ()):
            cand = [j for j in pat if poste in j["postes"] and j["id"] not in pris]
            if not cand:
                continue
            v = lambda j: verdicts.get((j["nom"], poste), "correct")  # noqa: E731 - poste secondaire : verdict non calculé
            best = max(cand, key=lambda j: (RANG_VERDICT.get(v(j), 1), j["note"]))
            out[(ligne, poste)] = (best["nom"], v(best))
            pris.add(best["id"])
    return out


def annexe_pro(joueurs, jeu, verdicts, etudes):
    l = ["", "## Annexe — études PRO sur tous les matchs en base (registre du Match Engine, 25/11)", "", *etudes, "",
         "## Annexe — composition idéale d'après le fit des postes (HYPOTHÈSE, non saisie)", "",
         "Verdicts de `gold.hn_player_fit` (talents contre compétences clés du poste, hypothèse `gold.hn_position_keys` non confirmée) ; "
         "à verdict égal, la note. Aucune étude ne montre qu'un verdict « idéal » produit plus : à ne saisir qu'après un test.", "",
         "| ligne | LW | C | RW | LD | RD |", "|---|---|---|---|---|---|"]
    cf = compo_fit(joueurs, verdicts)
    for ligne in ("L1", "L2", "L3", "L4"):
        cases = []
        for p in ("LW", "C", "RW", "LD", "RD"):
            x = cf.get((ligne, p))
            if not x:
                cases.append("—")
                continue
            dans = (jeu or {}).get((ligne, p))
            cases.append(f"{'🔁 ' if dans and dans != x[0] else ''}{x[0]} ({x[1]})")
        l.append(f"| {ligne} | " + " | ".join(cases) + " |")
    l.append("Le fit prime ici sur la note : un joueur noté bas peut monter en première ligne. C'est pourquoi cette composition reste une hypothèse.")
    return l


Q_PLANS = """select captured_at, body->0->'gameplan' as a, body->1->'gameplan' as b from silver.hn_api where route = '/team/:id/lineups'
 and endpoint like '%/50cf5f9e-4fb2-4469-9f57-e291fe5ce3cd/%' order by captured_at"""


def variations_plan(rows):
    """Réglages d'équipe qui changent d'un export Lineups PRO au suivant (lineups A et B)."""
    out, prec = [], {}
    for r in rows:
        for lu in ("a", "b"):
            gp = _json(r[lu]) or {}
            for k, v in gp.items():
                if k == "instructions":
                    continue
                cle = (lu, k)
                if cle in prec and prec[cle][1] != v:
                    lib = PLAN.get(k, (k, []))
                    nom = lambda x: lib[1][x] if isinstance(x, int) and 0 <= x < len(lib[1]) else x  # noqa: E731
                    out.append(f"lineup {lu.upper()}, {lib[0]} : {nom(prec[cle][1])} → {nom(v)} entre l'export du "
                               f"{paris(me._dt(prec[cle][0])):%d/%m %H:%M} et celui du {paris(me._dt(r['captured_at'])):%d/%m %H:%M}")
                prec[cle] = (r["captured_at"], v)
    return [f"Réglages d'équipe sur {len(rows)} exports Lineups PRO : " + ("; ".join(out) if out else "aucun changement") +
            " ; tous les autres réglages (A et B) sont restés identiques."]


def cases_fiche(texte):
    """{(ligne, poste): nom à saisir} lu dans le tableau d'une fiche (colonne « à saisir »), lignes, gardiens et unités."""
    import re
    res = {}
    for l in texte.splitlines():
        m = re.match(r"\|\s*(?:🔁\s*)?(G|L[1-4]|PP[12]|PK[34]-[12]|4V4-[12]|EXT) (titulaire|remplaçant|LW|C|RW|LD|RD|D|ANY|FW|FW1|FW2)\b[^|]*\|[^|]*\|\s*([^|]+?)\s*\|", l)
        if m:
            poste = {"titulaire": "SG", "remplaçant": "BG"}.get(m.group(2), m.group(2))
            res[(m.group(1), poste)] = m.group(3)
    return res


def tableau_fiche(texte):
    """Lignes du tableau de la fiche pour validateur.valider (03/12) : {case, cle, type, bloc, valeur} ; type d'unité : PP, PK4,
    PK3, 4V4, EXT ; lignes et gardiens : bloc « lignes »."""
    return [{"case": f"{l} {p}", "cle": (l, p), "valeur": n, "bloc": "lignes" if l == "G" or l.startswith("L") else "unités",
             "type": "PP" if l.startswith("PP") else l.split("-")[0]} for (l, p), n in cases_fiche(texte).items()]


def ecarts_fiche(texte, jeu=None):
    """Écarts de la fiche aux contraintes de hockeynation.yaml (fiche.contraintes, validateur commun) ; jeu : saisie du jeu
    {(ligne, poste): nom} pour la contrainte « saisie » (remplace controle(), 03/12)."""
    return va.valider(tableau_fiche(texte), va.contraintes("hockeynation"), jeu)


def texte_saisie(fiche_txt, jeu, quand):
    """Lignes du contrôle « saisie du jeu contre la fiche » (même texte que l'ancien controle())."""
    if jeu is None:
        return ["Lineups jamais exporté (ou vide) : contrôle impossible."]
    ecarts = [f"{e['case']} : fiche {e['attendu']}, jeu {e['trouve']}" for e in ecarts_fiche(fiche_txt, jeu) if e["regle"] == "saisie"]
    return [f"Export Lineups lu : {paris(me._dt(quand)):%d/%m %H:%M}."] + (ecarts or ["aucun écart"])


def rejet(fiche_txt):
    """Lignes du rejet d'une fiche PRO (contraintes bloquantes violées, chacune nommée avec sa source) ; [] = fiche valide."""
    return [f"Fiche rejetée : {e['regle']} — {e['case']} : {e['trouve']} (attendu : {e['attendu']} ; source : {e['source']})"
            for e in va.bloquants(ecarts_fiche(fiche_txt))]


Q_DERNIER_MATCH = """select count(*), max(g.scheduled_at) from silver.hn_games g where g.my_result is not null and g.game_type = 'League'
 and '{id}' in (g.teams->'home'->>'id', g.teams->'away'->>'id') and g.scheduled_at >= (select day1 from gold.hn_today)"""
Q_ROSTER_AVANT = """select p->>'id' from (select body from silver.hn_api where route = '/team/:id/roster' and endpoint like '%{id}%'
 and captured_at <= '{quand}' order by captured_at desc limit 1) x, jsonb_array_elements(x.body->'players') p"""
Q_NOMS = "select distinct on (player_id) player_id::text, name from silver.hn_player_snapshots where player_id::text in ({ids}) order by player_id, captured_at desc"
# dernier relevé de la page du joueur : en route vers une autre équipe (renvoi en U21 ou en FRM, effet sous 3 jours)
Q_EN_ROUTE = """select id from (select distinct on (body->>'id') body->>'id' as id, body->'onTheWayTo'->>'id' as vers from silver.hn_api
 where route = '/player/:id' and captured_at > now() - interval '4 days' order by body->>'id', captured_at desc) t where vers is not null and vers <> '{id}'"""


def reference(eq, lu):
    """28/12 : ce qui décide du recalcul PRO : matchs de ligue joués cette saison, effectif au dernier, noms des partis, joueurs en route."""
    if eq != "PRO":
        return None
    tid = ID[eq]
    n, dernier = sqlmod.executer(Q_DERNIER_MATCH.format(id=tid))[1][0]
    ids = [x[0] for x in sqlmod.executer(Q_ROSTER_AVANT.format(id=tid, quand=dernier))[1]] if dernier else []
    a = next((x for x in lu or [] if x.get("id") == "A"), None) or {}
    dans = sorted({pid for s in (a.get("lines") or {}).values() if isinstance(s, dict) for pid in s.values() if pid})
    noms = sqlmod.executer(Q_NOMS.format(ids=", ".join(f"'{i}'" for i in dans)))[1] if dans else []
    return {"matchs_joues": int(n), "ids_dernier_match": ids or None, "anciens": {i: x for i, x in noms},
            "en_route": [x[0] for x in sqlmod.executer(Q_EN_ROUTE.format(id=tid))[1]]}


def lire(eq):
    tid = ID[eq]
    cols, r = sqlmod.executer(Q_ROSTER.format(id=tid))
    roster = _json(r[0][0]) if r else {"players": []}
    cols, r = sqlmod.executer(Q_LINEUPS.format(id=tid))
    lu, quand = (_json(r[0][1]), r[0][0]) if r else (None, None)
    cols, r = sqlmod.executer(Q_CAL.format(id=tid))
    return roster, lu, quand, [x[0] for x in r]


DECISIONS = RACINE / "outputs" / "hockeynation" / "lineup-decidee.json"


def lire_decision(eq):
    return json.loads(DECISIONS.read_text(encoding="utf-8")).get(eq) if DECISIONS.exists() else None


def active(decision):
    """La décision tant qu'elle n'a pas été annulée par le jugement (essai_lignes_hockeynation)."""
    return None if not decision or decision.get("verdict") == "annuler" else decision


def generer(eq, jour):
    """(texte de la fiche, lignes de rejet, roster, référence) : lecture de la base et fiche complète d'une équipe."""
    roster, lu, quand, cal = lire(eq)
    ref = reference(eq, lu)
    classement = None
    if eq == "PRO":
        cols, r = sqlmod.executer(Q_CLASSEMENT.format(id=ID["PRO"]))
        classement = en_tete_classement(_json(r[0][1]), r[0][0], ID["PRO"]) if r else en_tete_classement(None, None, ID["PRO"])
    txt, _, jeu = fiche(eq, roster, lu, quand, cal, dt.datetime.now(dt.timezone.utc), jour, classement, lire_etude(), ref, active(lire_decision(eq)))
    if eq == "PRO":  # 25/11 : annexe des études PRO et composition d'après le fit (hypothèse)
        cols, r = sqlmod.executer(Q_FIT)
        verdicts = {(x[0], x[1]): x[2] for x in r}
        cols, r2 = sqlmod.executer(Q_PLANS)
        plans = variations_plan([dict(zip(cols, x)) for x in r2])
        txt += "\n" + "\n".join(annexe_pro(joueurs_de(roster), jeu, verdicts, me.etudes_pro() + [""] + plans))
    return txt, rejet(txt) if eq == "PRO" else [], roster, ref


def chemin(eq, jour):
    return BRIEFS / f"{jour}-tactique-{FICHIER[eq]}.md"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("equipe", choices=list(FICHIER))
    ap.add_argument("--jour")
    ap.add_argument("--ecrire", action="store_true")
    ap.add_argument("--controle", action="store_true", help="compare le dernier export Lineups à la fiche commitée (git HEAD)")
    a = ap.parse_args()
    jour = a.jour or dt.date.today().isoformat()
    if a.controle:  # 27/11 : saisie du jeu contre la fiche du jour lue sur le disque (avant : git HEAD, « aucun écart » à tort)
        roster, lu, quand, _ = lire(a.equipe)
        f = chemin(a.equipe, jour)
        sys.stdout.reconfigure(encoding="utf-8")
        print(f"Contrôle {NOM[a.equipe]} contre {f.relative_to(RACINE)} (disque) :")
        txt = f.read_text(encoding="utf-8") if f.exists() else ""
        if not cases_fiche(txt):
            print(f"- fiche absente ou sans case lisible : contrôle impossible (lance d'abord `--ecrire`).")
            return 1
        print("\n".join("- " + x for x in texte_saisie(txt, lineup_jeu(lu, joueurs_de(roster)), quand)))
        return 0
    txt, refus, _, _ = generer(a.equipe, jour)
    sys.stdout.reconfigure(encoding="utf-8")
    if refus:  # 03/12 : contrainte bloquante violée = fiche rejetée, rien d'écrit
        print("\n".join(refus))
        return 1
    print(txt)
    if a.ecrire:
        f = chemin(a.equipe, jour)
        f.write_text(txt + "\n", encoding="utf-8")
        print(f"\nÉcrit : {f.relative_to(RACINE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
