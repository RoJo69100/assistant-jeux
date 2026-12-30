#!/usr/bin/env python
"""Étude du moteur Six Zero League : ce que nos feuilles de match permettent de mesurer, refaite à chaque « que faire ».

Usage : python -I pipelines/etude_me_sixzeroleague.py     (réécrit outputs/sixzeroleague/etude-me.md)

`aujourdhui_sixzeroleague.main` l'appelle seul : elle compte les feuilles, mesure ce qu'elles permettent et rend quelques
phrases (plan["etude"]) et le prochain test. Elle ne bloque jamais le plan : lecture à part, délai court, toute panne = une phrase.
Règles :
- les deux moteurs (avant et depuis la 0.6.8) ne sont jamais mélangés ; seul l'actuel donne des conseils ;
- « sûr » = l'intervalle à 95 % exclut 0, assez de matchs, et le nombre de mesures regardées à la fois est compté ;
- un réglage n'est jugé que sur des matchs où tous les autres réglages sont ceux d'aujourd'hui ;
- un test accepté par l'utilisateur est écrit dans TESTS : plus jamais proposé, compté match par match, jugé seul au dernier.
"""
import datetime as dt
import json
import math
import statistics
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I n'ajoute pas le dossier du script
import plan_commun  # noqa: E402
from plan_commun import instant, local  # noqa: E402

MOTEUR, MOTEUR_JOUR = "0.6.8", dt.date(2026, 12, 8)  # forme du jour supprimée [outputs/sixzeroleague/veille/2026-12-29.md]
FORME_JOUR = dt.date(2026, 11, 8)                    # forme du jour ajoutée : avant, encore un autre moteur, pas étudié

# Seuils choisis par Claude
MATCHS_MIN = 8          # matchs avec le même moteur avant de dire « sûr »
COTE_MIN = 4            # matchs de chaque côté d'une comparaison
TIRS_MIN = 30           # tirs d'un poste ou d'un joueur
LIGUE_MIN = 20          # matchs de toute la ligue par moteur
RISQUE = 0.05           # intervalle à 95 %
EFFET_UTILE = 10        # points de réussite au tir : un effet plus petit demanderait plus d'une saison de matchs
NOTE_JOURS = 14         # relevé de note le plus proche du match, sinon note inconnue
REGLAGE_JOURS = 7       # réglage enregistré avant le match, quand la feuille ne le donne pas
PHRASES_MAX = 5         # dans le plan ; le rapport les a toutes
DELAI_S = 25            # au-delà, le plan sort sans l'étude

ILLISIBLE = "Étude : lecture impossible aujourd'hui"
TEST, RETOUR = "Prochain test", "Reviens à"          # débuts des phrases qui touchent la tactique
TESTS = "tests-acceptes.json"                        # 30/12 : les tests acceptés, du plus vieux au plus récent ; le dernier compte

MESURES = (("shot_pct", "notre réussite au tir", " %"), ("save_pct", "les arrêts de notre gardien", " %"),
           ("shots", "nos tirs", ""), ("turnovers", "nos pertes de balle", ""), ("exclusions", "nos exclusions", ""),
           ("seven_m_shots", "nos jets de 7 m", ""))
# Clé de l'API : (nom à l'écran, mesure jugée, son nom, tirs de cette mesure, sens, valeurs à essayer dans l'ordre).
# 6-0 en dernier : l'attaque 5-1, celle de presque tous, est la meilleure contre elle [skill match, 0.6.1].
# 4-2 jamais proposé : il se joue sans demi-centre [skill match, 0.6.1].
REGLAGES = {
    "defenseFormation": ("Formation de défense", "opp_shot_pct", "la réussite au tir de l'adversaire", "opp_shots", -1,
                         ("3-2-1", "5-1", "3-3", "6-0")),
    "attackDirection": ("Direction d'attaque", "shot_pct", "notre réussite au tir", "shots", 1,
                        ("right-center", "left-center", "mixed")),
    "aggression": ("Agressivité", "opp_shot_pct", "la réussite au tir de l'adversaire", "opp_shots", -1,
                   ("light", "hard", "normal")),
    "attackFormation": ("Formation d'attaque", "shot_pct", "notre réussite au tir", "shots", 1, ("5-1",)),
}
SOUCIS = {"save_pct": ("defenseFormation", 1), "shot_pct": ("attackDirection", 1), "exclusions": ("aggression", -1)}

_sql = plan_commun.sql_json
REQUETES = {
    "feuilles": _sql("select match_id, round, competition, opponent, venue, result, goals, opp_goals, shots, opp_shots, "
                     "shot_pct, opp_shot_pct, save_pct, turnovers, exclusions, seven_m_shots, played_at, captured_at from silver.sz_matches"),
    "joueurs": _sql("select match_id, is_mine, player_id, name, role, goals, shots, seven_m_goals, seven_m_shots, saves, "
                    "goals_conceded, technical_fouls, exclusions from silver.sz_match_players"),
    # Les réglages joués, quand la feuille les donne (depuis la 0.6.1, parfois vides).
    "tactiques": _sql("select r.match_id, e.v->'tactics' as tactique from silver.sz_match_stats_raw r "
                      "cross join lateral jsonb_array_elements(r.body->'teams') e(v) "
                      "where (e.v->>'teamId')::uuid = (select team_id from silver.sz_my_team)"),
    # Tous les réglages enregistrés avec leur date : silver.sz_tactics n'a que le dernier.
    "enregistres": _sql("select captured_at, body->>'attackFormation' as \"attackFormation\", body->>'defenseFormation' as "
                        "\"defenseFormation\", body->>'attackDirection' as \"attackDirection\", body->>'aggression' as aggression "
                        "from silver.sz_api where endpoint = '/teams/mine/tactics/default' order by captured_at"),
    # Coups d'envoi de toutes les saisons captées : le calendrier du jeu ne garde que la saison en cours.
    "horaires": _sql("select distinct (e.v->>'roundNumber')::int as round, (e.v->>'scheduledAt')::timestamptz as scheduled_at "
                     "from silver.sz_api a cross join lateral jsonb_array_elements(a.body->'steps') e(v) "
                     "where a.endpoint = '/seasons/current' and e.v->>'competitionType' = 'league'"),
    "pauses": _sql("select distinct on (match_id) match_id, home_score, away_score from silver.sz_match_incidents "
                   "where clock_s <= 1800 and home_score is not null and away_score is not null "
                   "order by match_id, clock_s desc, seq desc"),
    "notes": _sql("select player_id, day, overall from silver.sz_player_snapshots where overall is not null"),
    "ligue": _sql("select round, match_id, home_team_id, away_team_id, home_score, away_score from silver.sz_fixtures "
                  "where home_score is not null and away_score is not null"),
}


def lire(executer, delai=DELAI_S):
    """({nom: [dict]}, {nom: erreur}). Fils démons : une requête pendue ne retient ni le plan ni la fin du programme."""
    lus, erreurs = {}, {}

    def une(nom, sql):
        try:
            _, lignes = executer(sql)
            lus[nom] = [json.loads(l[0]) if isinstance(l[0], str) else l[0] for l in lignes]
        except (Exception, SystemExit) as e:  # noqa: BLE001 - sql.py termine par sys.exit(message)
            erreurs[nom] = f"{type(e).__name__} : {e}"

    fils = [threading.Thread(target=une, args=x, daemon=True) for x in REQUETES.items()]
    for f in fils:
        f.start()
    fin = time.monotonic() + delai
    for f in fils:
        f.join(max(0, fin - time.monotonic()))
    lus = dict(lus)
    return lus, {n: erreurs.get(n, f"pas de réponse en {delai} s") for n in REQUETES if n not in lus}


# ---------------------------------------------------------------------------
# Intervalles
# ---------------------------------------------------------------------------
def student(risque, ddl) -> float:
    """Quantile de Student des deux côtés, par développement autour de la loi normale."""
    z = statistics.NormalDist().inv_cdf(1 - risque / 2)
    return (z + (z**3 + z) / (4 * ddl) + (5 * z**5 + 16 * z**3 + 3 * z) / (96 * ddl**2)
            + (3 * z**7 + 19 * z**5 + 17 * z**3 - 15 * z) / (384 * ddl**3))


def ecart(a, b, risque=RISQUE):
    """(moyenne de a - moyenne de b, bas, haut), ou None quand la dispersion ne se mesure pas."""
    if len(a) < 2 or len(b) < 2:
        return None
    va, vb = statistics.variance(a) / len(a), statistics.variance(b) / len(b)
    if va + vb == 0:
        return None
    ddl = (va + vb) ** 2 / (va**2 / (len(a) - 1) + vb**2 / (len(b) - 1))
    d, marge = statistics.fmean(a) - statistics.fmean(b), student(risque, ddl) * math.sqrt(va + vb)
    return d, d - marge, d + marge


def part(k, n, risque=RISQUE):
    """(part, bas, haut) d'un compte, intervalle de Wilson."""
    z = statistics.NormalDist().inv_cdf(1 - risque / 2)
    p, c = k / n, 1 + z * z / n
    m, r = (p + z * z / (2 * n)) / c, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / c
    return p, max(0.0, m - r), min(1.0, m + r)


def ecart_parts(k1, n1, k2, n2, risque=RISQUE):
    """(part 1 - part 2, bas, haut), intervalle de Newcombe."""
    (p1, b1, h1), (p2, b2, h2) = part(k1, n1, risque), part(k2, n2, risque)
    return p1 - p2, p1 - p2 - math.hypot(p1 - b1, h2 - p2), p1 - p2 + math.hypot(h1 - p1, p2 - b2)


def exclut_zero(e) -> bool:
    return e is not None and (e[1] > 0 or e[2] < 0)


def assez(a, b) -> bool:
    return len(a) + len(b) >= MATCHS_MIN and min(len(a), len(b)) >= COTE_MIN


# ---------------------------------------------------------------------------
# Matchs : date, moteur, réglages, notes
# ---------------------------------------------------------------------------
def moteur(quand):
    """« actuel », « avant », ou None : date inconnue, jour même de la mise à jour, ou moteur d'avant la forme du jour."""
    if quand is None:
        return None
    jour = local(quand).date()
    if jour == MOTEUR_JOUR or jour < FORME_JOUR:
        return None
    return "actuel" if jour > MOTEUR_JOUR else "avant"


def valeurs(matchs, cle) -> list:
    return [float(m[cle]) for m in matchs if m.get(cle) is not None]


def texte(v):
    """La valeur d'un réglage en minuscules, ou None si ce n'est pas un texte."""
    return v.lower() if isinstance(v, str) and v else None


def reglages_joues(m, tactiques, enregistres) -> dict:
    """Le réglage écrit sur la feuille, sinon le dernier enregistré avant le match (pas plus vieux que REGLAGE_JOURS)."""
    feuille = tactiques.get(m["match_id"])
    feuille = feuille if isinstance(feuille, dict) else {}
    avant = {}
    if m["quand"]:
        for e in enregistres:
            if dt.timedelta(0) <= m["quand"] - instant(e["captured_at"]) <= dt.timedelta(days=REGLAGE_JOURS):
                avant = e
    return {k: texte(feuille.get(k)) or texte(avant.get(k)) for k in REGLAGES}


def prise_pendant_le_match(etape, feuille) -> bool:
    """Page ouverte avant la fin : le score n'est pas celui du calendrier. Reprise après le match, elle est toujours gardée."""
    return (tuple(etape["score"]) != (feuille.get("goals"), feuille.get("opp_goals"))
            and instant(feuille["captured_at"]) < instant(etape["scheduled_at"]) + dt.timedelta(hours=2))


def preparer(d, contexte) -> list:
    """Les feuilles, de la plus vieille à la plus récente, avec leur date, leur moteur et les réglages joués."""
    programme = {s["match_id"]: s for s in contexte["attendus"] if s.get("match_id")}
    tactiques = {x["match_id"]: x.get("tactique") for x in d.get("tactiques", [])}
    pauses = {x["match_id"]: x for x in d.get("pauses", [])}
    enregistres = sorted(d.get("enregistres", []), key=lambda e: instant(e["captured_at"]))
    horaires = {}
    for h in d.get("horaires", []):
        horaires.setdefault(h["round"], []).append(instant(h["scheduled_at"]))
    res = []
    for f in d["feuilles"]:
        s, p = programme.get(f["match_id"]), pauses.get(f["match_id"])
        if s and prise_pendant_le_match(s, f):
            continue
        quand = ((s or {}).get("scheduled_at") or f.get("played_at")   # saison passée : même journée, juste avant la capture
                 or max((h for h in horaires.get(f.get("round"), []) if h < instant(f["captured_at"])), default=None))
        m = {**f, "quand": instant(quand), "marge": (f.get("goals") or 0) - (f.get("opp_goals") or 0)}
        m["moteur"] = moteur(m["quand"])
        m["reglages"] = reglages_joues(m, tactiques, enregistres)
        m["marge_1"] = None
        if p and f.get("venue") in ("home", "away") and f.get("competition") == "league":
            m["marge_1"] = (p["home_score"] - p["away_score"]) * (1 if f["venue"] == "home" else -1)
        res.append(m)
    return sorted(res, key=lambda m: m["quand"] or instant("2000-01-01"))


def note_au_match(notes, joueur, quand):
    """La note du relevé le plus proche du match, ou None."""
    if quand is None:
        return None
    jour = local(quand).date()
    proches = [(abs((dt.date.fromisoformat(j) - jour).days), note) for j, note in notes.get(joueur, ())]
    ecart_j, note = min(proches, default=(NOTE_JOURS + 1, None))
    return note if ecart_j <= NOTE_JOURS else None


def nom_match(m) -> str:
    return f"J{m['round']}" if m.get("round") else (m.get("opponent") or "?")


# ---------------------------------------------------------------------------
# Mesures
# ---------------------------------------------------------------------------
def victoires_defaites(matchs) -> list:
    """[(clé, nom, unité, moyenne en victoire, en défaite, écart, sûr ?)] ; matchs d'un seul moteur."""
    v, p = ([m for m in matchs if m["result"] == r] for r in ("W", "L"))
    res = []
    for cle, nom, unite in MESURES:
        a, b = valeurs(v, cle), valeurs(p, cle)
        e = ecart(a, b, RISQUE / len(MESURES))
        res.append((cle, nom, unite, statistics.fmean(a) if a else None, statistics.fmean(b) if b else None, e,
                    assez(a, b) and exclut_zero(e)))
    return res


def groupes(matchs, cle, actuels) -> dict:
    """{valeur du réglage: matchs} : seulement les matchs où tous les autres réglages sont ceux d'aujourd'hui."""
    res = {}
    for m in matchs:
        r = m["reglages"]
        if r[cle] and all(r[k] == actuels[k] for k in REGLAGES if k != cle):
            res.setdefault(r[cle], []).append(m)
    return res


def effet_reglage(matchs, cle, actuels) -> dict:
    """Le réglage d'aujourd'hui contre l'autre valeur la plus jouée, sur la mesure qu'il touche."""
    mesure = REGLAGES[cle][1]
    g = groupes(matchs, cle, actuels)
    ici = g.pop(actuels[cle], [])
    res = {"actuel": actuels[cle], "ici": ici, "autre": None, "la": [], "ecart": None, "sur": False,
           "joues": sorted({m["reglages"][cle] for m in matchs if m["reglages"][cle]})}
    if g:
        res["autre"], res["la"] = max(g.items(), key=lambda x: (len(x[1]), x[0]))
        a, b = valeurs(ici, mesure), valeurs(res["la"], mesure)
        res["ecart"] = ecart(a, b)
        res["sur"] = assez(a, b) and exclut_zero(res["ecart"])
    return res


def besoin(matchs, cle) -> int:
    """Matchs à jouer avec chaque valeur pour voir EFFET_UTILE quatre fois sur cinq, d'après la dispersion de nos feuilles."""
    _, mesure, _, tirs, *_ = REGLAGES[cle]
    x, n = valeurs(matchs, mesure), valeurs(matchs, tirs)
    hasard = 100 * math.sqrt(0.25 / statistics.fmean(n)) if n and statistics.fmean(n) else 0  # le tirage au sort des tirs seul
    s = max(hasard, statistics.stdev(x) if len(x) >= COTE_MIN else 0)
    normale = statistics.NormalDist()
    return max(COTE_MIN, math.ceil(2 * ((normale.inv_cdf(1 - RISQUE / 2) + normale.inv_cdf(0.8)) * s / EFFET_UTILE) ** 2))


# ---- Le test accepté (30/12, utilisateur : « lancer le test, c'est bien ») ----
def lire_tests(base) -> list:
    f = Path(base) / TESTS
    try:
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    except ValueError as e:
        print(f"étude, {TESTS} illisible : {e}", file=sys.stderr)
        return []


def comparer(test, matchs, actuels) -> tuple:
    """(matchs joués avec la valeur testée, matchs avec celle d'avant), tous les autres réglages égaux."""
    g = groupes(matchs, test["cle"], actuels)
    return g.get(test["valeur"], []), g.get(test["avant"], [])


def juger(test, matchs, actuels, maintenant) -> None:
    """Écrit le verdict dans `test` au dernier match prévu, une seule fois : écart sûr, sinon la meilleure moyenne."""
    ici, la = comparer(test, matchs, actuels)
    if test.get("verdict") or len(ici) < test["matchs"] or len(la) < COTE_MIN:
        return
    _, mesure, nom_mesure, _, sens, _ = REGLAGES[test["cle"]]
    a, b = valeurs(ici, mesure), valeurs(la, mesure)
    x, y = statistics.fmean(a), statistics.fmean(b)
    garder = (x - y) * sens >= 0
    test.update(verdict="garder" if garder else "revenir", garde=test["valeur"] if garder else test["avant"],
                juge_le=local(maintenant).date().isoformat(),
                motif=f"{nom_mesure} est à {fr(x)} % contre {fr(y)} % avec {test['avant']} ({len(ici)} et {len(la)} matchs), "
                      + ("écart sûr" if exclut_zero(ecart(a, b)) else "pas d'écart net"))


def phrase_test(test, matchs, actuels) -> str:
    quoi = f"{test['reglage']} {test['valeur']}"
    if test.get("verdict"):
        return f"Test fini : {quoi}, {test['motif']} : {'garde' if test['verdict'] == 'garder' else 'reviens à'} {test['garde']}"
    ici, la = comparer(test, matchs, actuels)
    n = f"{len(ici)} match{'s' if len(ici) > 1 else ''} sur {test['matchs']} ({len(la)} avec {test['avant']})"
    if len(ici) >= test["matchs"]:                    # l'autre côté manque (nouveau moteur…) : dit, jamais jugé quand même
        return f"Test joué : {quoi}, {n} : trop peu de matchs avec {test['avant']} pour comparer"
    if ici:
        return f"Test en cours : {quoi} au lieu de {test['avant']}, {n} ; ne change aucun autre réglage"
    return (f"Test accepté le {dt.date.fromisoformat(test['accepte_le']):%d/%m} : {quoi} au lieu de {test['avant']} dès {test['des']}, {n} ; "
            f"je regarde {REGLAGES[test['cle']][2]} et je te donne le verdict au {test['matchs']}e")


def prochain_test(matchs, actuels, a_venir, juges=()):
    """La phrase du test : celui en cours, sinon un seul réglage à changer, là où nos défaites pèchent le plus."""
    if not matchs:
        return None
    manquants = [REGLAGES[k][0] for k in REGLAGES if not actuels.get(k)]
    if manquants:
        return f"{TEST} : il me manque tes réglages enregistrés ({', '.join(manquants)}), exporte Équipe → Tactique"
    contre = " puis ".join(filter(None, [", ".join(a_venir[:3]), "les suivants" if len(a_venir) > 3 else ""])) \
        or "tes prochains adversaires de ligue"
    essais = {k: effet_reglage(matchs, k, actuels) for k in REGLAGES}
    for k, e in essais.items():                       # un réglage changé depuis peu va au bout avant d'en essayer un autre
        il_faut = besoin(matchs, k)
        recent = k not in juges and e["autre"] and (not e["ici"] or e["ici"][0]["quand"] > e["la"][-1]["quand"])
        if recent and not e["sur"] and len(e["ici"]) < il_faut:
            return (f"{TEST} : continue celui en cours, {REGLAGES[k][0]} {e['actuel']} au lieu de {e['autre']} "
                    f"({len(e['ici'])} match{'s' if len(e['ici']) > 1 else ''} sur {il_faut}), contre {contre} ; ne change rien d'autre")
    poids = {}
    for cle, _, _, _, _, e, _ in victoires_defaites(matchs):
        if cle in SOUCIS and e and e[0] * SOUCIS[cle][1] > 0:  # plus faible en défaite : écart rapporté à son incertitude
            poids[SOUCIS[cle][0]] = abs(e[0]) / (e[2] - e[0])
    for k in sorted(REGLAGES, key=lambda k: -poids.get(k, 0)):
        nom, _, mesure, _, _, choix = REGLAGES[k]
        reste = [v for v in choix if v != actuels[k] and v not in groupes(matchs, k, actuels)]
        if reste:
            deja = len(essais[k]["ici"])
            return (f"{TEST}, seulement avec ton accord : {nom} {reste[0]} au lieu de {actuels[k]}, rien d'autre ne change, contre "
                    f"{contre} ; il faut {besoin(matchs, k)} matchs avec chaque réglage ({deja} déjà joué{'s' if deja > 1 else ''} avec "
                    f"{actuels[k]}), jugés sur {mesure}")
    return None


def tirs_hors_7m(lignes) -> tuple:
    """(buts, tirs) hors jets de 7 m, que le jeu donne toujours au même tireur ; (0, 0) si les comptes ne tiennent pas."""
    lignes = list(lignes)
    buts, tirs = (sum((j.get(a) or 0) - (j.get(b) or 0) for j in lignes)
                  for a, b in (("goals", "seven_m_goals"), ("shots", "seven_m_shots")))
    return (buts, tirs) if 0 <= buts <= tirs else (0, 0)


def par_poste(joueurs) -> list:
    """[(poste, (nos buts, nos tirs), (buts, tirs) des deux équipes, écart avec les autres postes, sûr ?)]."""
    champ = [j for j in joueurs if j.get("role") not in (None, "GK")]
    postes = sorted({j["role"] for j in champ})
    res = []
    for p in postes:
        ici, ailleurs = tirs_hors_7m(j for j in champ if j["role"] == p), tirs_hors_7m(j for j in champ if j["role"] != p)
        e = ecart_parts(*ici, *ailleurs, RISQUE / len(postes)) if ici[1] and ailleurs[1] else None
        res.append((p, tirs_hors_7m(j for j in champ if j["role"] == p and j["is_mine"]), ici, e,
                    min(ici[1], ailleurs[1]) >= TIRS_MIN and exclut_zero(e)))
    return res


def par_joueur(joueurs, matchs, notes) -> list:
    """Nos joueurs, un poste à la fois : note au moment des matchs, matchs, buts et tirs (gardien : arrêts et tirs subis)."""
    quand = {m["match_id"]: m["quand"] for m in matchs}
    lots = {}
    for j in joueurs:
        if j["is_mine"]:
            lots.setdefault((j.get("role") or "?", j["name"]), []).append(j)
    res = []
    for (poste, nom), l in lots.items():
        vues = [n for j in l if (n := note_au_match(notes, j["player_id"], quand.get(j["match_id"]))) is not None]
        arrets = sum(j.get("saves") or 0 for j in l)
        compte = ((arrets, arrets + sum(j.get("goals_conceded") or 0 for j in l)) if poste == "GK" else tirs_hors_7m(l))
        res.append({"poste": poste, "nom": nom, "note": statistics.fmean(vues) if vues else None, "matchs": len(l), "compte": compte,
                    "fautes": sum(j.get("technical_fouls") or 0 for j in l), "exclusions": sum(j.get("exclusions") or 0 for j in l)})
    return sorted(res, key=lambda x: (x["poste"], -x["compte"][1], x["nom"]))


def selon_la_note(lignes) -> list:
    """Même poste, deux joueurs de notes différentes, assez de tirs chacun : le mieux noté fait-il mieux ?"""
    res = []
    for poste in sorted({x["poste"] for x in lignes}):
        duo = [x for x in lignes if x["poste"] == poste and x["note"] is not None and x["compte"][1] >= TIRS_MIN][:2]
        if len(duo) == 2 and duo[0]["note"] != duo[1]["note"]:
            haut, bas = sorted(duo, key=lambda x: -x["note"])
            res.append((poste, haut, bas, ecart_parts(*haut["compte"], *bas["compte"])))
    return res


def note_equipe(joueurs, matchs, notes):
    """(corrélation note moyenne de nos joueurs alignés / écart au score, bas, haut, matchs), ou (None, …, n) sous MATCHS_MIN."""
    paires = []
    for m in matchs:
        n = [note_au_match(notes, j["player_id"], m["quand"]) for j in joueurs if j["is_mine"] and j["match_id"] == m["match_id"]]
        if n and None not in n:
            paires.append((statistics.fmean(n), m["marge"]))
    if len(paires) < MATCHS_MIN or any(len(set(x)) < 2 for x in zip(*paires)):
        return None, None, None, len(paires)
    r = max(-0.999, min(0.999, statistics.correlation(*zip(*paires))))
    marge = statistics.NormalDist().inv_cdf(1 - RISQUE / 2) / math.sqrt(len(paires) - 3)
    return r, math.tanh(math.atanh(r) - marge), math.tanh(math.atanh(r) + marge), len(paires)


def le_plus_fort(ligue, dates) -> dict:
    """{moteur: (victoires du plus fort, matchs)} sur toute la ligue. Plus fort = meilleure différence de buts moyenne dans ses
    autres matchs de la saison ; forfaits écartés."""
    joues = [f for f in ligue if 0 not in (f["home_score"], f["away_score"])]
    diffs = {}
    for f in joues:
        d = f["home_score"] - f["away_score"]
        diffs.setdefault(f["home_team_id"], {})[f["match_id"]] = d
        diffs.setdefault(f["away_team_id"], {})[f["match_id"]] = -d
    res = {"avant": (0, 0), "actuel": (0, 0)}
    for f in joues:
        quel = moteur(dates.get(f["round"]))
        autres = [[x for k, x in diffs[t].items() if k != f["match_id"]] for t in (f["home_team_id"], f["away_team_id"])]
        if quel is None or min(map(len, autres)) < COTE_MIN:
            continue
        force = statistics.fmean(autres[0]) - statistics.fmean(autres[1])
        if force:
            k, n = res[quel]
            res[quel] = k + ((f["home_score"] - f["away_score"]) * force > 0), n + 1
    return res


# ---------------------------------------------------------------------------
# Phrases et rapport
# ---------------------------------------------------------------------------
def fr(x, n=0) -> str:
    return "?" if x is None else f"{x:.{n}f}".replace(".", ",")


def signe(x, n=0) -> str:
    return "?" if x is None else f"{x:+.{n}f}".replace(".", ",")


def intervalle(e, n=1, facteur=1) -> str:
    return "—" if e is None else f"{signe(facteur * e[0], n)} [{signe(facteur * e[1], n)} ; {signe(facteur * e[2], n)}]"


def verdict(sur, a, b) -> str:
    return "sûr" if sur else "pas encore sûr" if assez(a, b) else f"trop peu de matchs ({len(a)} et {len(b)})"


def phrases_reglages(matchs, actuels, juges=()) -> list:
    if matchs and not any(m["reglages"][k] for m in matchs for k in REGLAGES):
        return ["Réglages joués inconnus : ni les feuilles ni un export Équipe → Tactique d'avant les matchs ne les donnent"]
    res, mesurable = [], False
    for k, (nom, mesure, nom_mesure, _, sens, _) in REGLAGES.items():
        e = effet_reglage(matchs, k, actuels)
        mesurable = mesurable or bool(e["autre"])
        if k in juges:                                # le verdict du test accepté est déjà dit, une seule fois
            continue
        if not e["sur"]:
            if len(e["ici"]) >= besoin(matchs, k) and len(e["la"]) >= COTE_MIN:
                res.append(f"Testé ({len(e['ici'])} et {len(e['la'])} matchs) : {nom} {e['actuel']} ou {e['autre']}, pas d'écart net, "
                           f"garde {e['actuel']}")
            continue
        x, y = (fr(statistics.fmean(valeurs(l, mesure))) for l in (e["ici"], e["la"]))
        n = f"{len(e['ici'])} et {len(e['la'])} matchs"
        if e["ecart"][0] * sens > 0:
            res.append(f"Sûr ({n}) : {nom} {e['actuel']}, {nom_mesure} est à {x} % contre {y} % avec {e['autre']} : garde {e['actuel']}")
        else:
            res.append(f"{RETOUR} {nom} {e['autre']} : sûr ({n}), {nom_mesure} était à {y} % contre {x} % avec {e['actuel']}")
    if matchs and not mesurable:
        res.append(f"Aucun réglage n'a été changé seul depuis la {MOTEUR} : l'effet de la tactique n'est pas encore mesurable")
    return res


def phrases(matchs, joueurs, contexte, actuels, ligue, illisibles=(), tests=()) -> list:
    """Le résultat en phrases, la plus utile d'abord, le prochain test en dernier. Test accepté en cours : aucun autre avis sur les réglages."""
    lues = {m["match_id"] for m in matchs}
    total = len(contexte["attendus"])
    muettes = [i for i in contexte["recues"] if i not in lues]
    res = []
    if muettes:                                       # reçues mais vides pour les vues : c'est le code qu'il faut corriger
        s = "s" if len(muettes) > 1 else ""
        res.append(f"Étude : {len(muettes)} page{s} de match reçue{s} mais illisible{s} : le jeu a changé sa page, ne réexporte rien, "
                   "le code est à corriger")
    if not matchs:
        return res or [f"0 feuille de match{f' sur {total}' if total else ''} : l'étude démarre dès que tu exportes les pages"]
    ici = [m for m in matchs if m["moteur"] == "actuel"]
    n = sum(1 for s in contexte["attendus"] if s.get("match_id") in lues)
    saison = f"{n} feuille{'s' if n > 1 else ''} de ligue sur {total} cette saison, " if total else ""
    res.append(f"Étude : {saison}{len(ici)} match{'s' if len(ici) > 1 else ''} avec le moteur actuel ({MOTEUR})"
               + (f" ; il en faut {MATCHS_MIN} pour conclure" if len(ici) < MATCHS_MIN else ""))
    if illisibles:
        res.append(f"Étude : lecture impossible aujourd'hui pour {', '.join(illisibles)}, le reste est à jour")
    accepte = tests[-1] if tests else None
    en_cours = accepte and not accepte.get("verdict")
    juges = {x["cle"] for x in tests if x.get("verdict")}
    if accepte:
        res.append(phrase_test(accepte, ici, actuels))
    res += phrases_reglages(ici, actuels, juges) if all(actuels.values()) and not en_cours else []      # d'abord ce qui se règle
    if len(ici) >= MATCHS_MIN:
        surs = [x for x in victoires_defaites(ici) if x[6]]
        nb = sum(m["result"] in ("W", "L") for m in ici)
        for _, nom, unite, v, p, _, _ in surs[:2]:
            res.append(f"Sûr ({nb} matchs) : {nom}, {fr(v)}{unite} en victoire, {fr(p)}{unite} en défaite")
        if not surs:
            res.append(f"Rien de sûr encore sur ce qui sépare nos victoires de nos défaites ({nb} matchs)")
        ids = {m["match_id"] for m in ici}
        for p, _, (k, t), e, sur in par_poste([j for j in joueurs if j["match_id"] in ids]):
            if sur and e[0] > 0:
                res.append(f"Sûr ({t} tirs) : le poste {p} marque {fr(100 * k / t)} % de ses tirs, {fr(100 * (k / t - e[0]))} % ailleurs")
    (ka, na), (kd, nd) = ligue["avant"], ligue["actuel"]
    if min(na, nd) >= LIGUE_MIN and exclut_zero(ecart_parts(kd, nd, ka, na)):
        res.append(f"Sûr (toute la ligue) : le plus fort gagne {kd} fois sur {nd} depuis la {MOTEUR}, {ka} sur {na} avant")
    a_remettre = accepte and accepte.get("verdict") == "revenir" and actuels[accepte["cle"]] == accepte["valeur"]
    if en_cours or a_remettre or any(x.startswith(RETOUR) for x in res):        # un seul changement à la fois
        return res
    test = prochain_test(ici, actuels, contexte["a_venir"], juges)
    return res + ([test] if test else [])


def section(titre, matchs, joueurs, notes, actuels) -> list:
    """Toutes les mesures d'un seul moteur."""
    t = ["", f"## {titre} : {len(matchs)} match{'s' if len(matchs) > 1 else ''}"]
    if not matchs:
        return t + ["", "Aucune feuille."]
    ids = {m["match_id"] for m in matchs}
    joueurs = [j for j in joueurs if j["match_id"] in ids]
    v, p = ([m for m in matchs if m["result"] == r] for r in ("W", "L"))
    t += ["", "| Match | Adversaire | Score | Réglages joués (défense, direction, agressivité, attaque) |", "|---|---|---|---|"]
    t += [f"| {nom_match(m)} | {m.get('opponent') or '?'} | {m['goals']}-{m['opp_goals']} | "
          f"{', '.join(m['reglages'][k] or 'inconnu' for k in REGLAGES)} |" for m in matchs]
    t += ["", f"### Victoires ({len(v)}) et défaites ({len(p)})", "",
          "| Mesure | En victoire | En défaite | Écart [intervalle] | Verdict |", "|---|---|---|---|---|"]
    t += [f"| {nom} | {fr(a, 1)}{u} | {fr(b, 1)}{u} | {intervalle(e)} | {verdict(sur, valeurs(v, c), valeurs(p, c))} |"
          for c, nom, u, a, b, e, sur in victoires_defaites(matchs)]
    t += ["", "### Réglages : aujourd'hui contre l'autre valeur jouée, tout le reste égal", "",
          "| Réglage | Aujourd'hui | Autre valeur | Mesure | Écart [intervalle] | Écart au score | Verdict |", "|---|---|---|---|---|---|---|"]
    for k, (nom, mesure, nom_mesure, *_) in REGLAGES.items():
        e = effet_reglage(matchs, k, actuels)
        if e["autre"]:
            buts = (f"{signe(statistics.fmean(valeurs(e['ici'], 'marge')), 1) if e['ici'] else '?'} contre "
                    f"{signe(statistics.fmean(valeurs(e['la'], 'marge')), 1)}")
            quoi = verdict(e["sur"], valeurs(e["ici"], mesure), valeurs(e["la"], mesure))
        else:
            buts = "—"
            quoi = ("changé en même temps qu'un autre réglage : pas séparable" if set(e["joues"]) - {e["actuel"]}
                    else "réglage inconnu sur ces matchs" if not e["joues"] else "jamais varié, donc pas mesurable")
        t.append(f"| {nom} | {e['actuel'] or 'inconnu'} | {e['autre'] or '—'} | {nom_mesure} | {intervalle(e['ecart'])} | {buts} | {quoi} |")
    t += ["", "### Par poste, hors jets de 7 m", "", "| Poste | Nous | Les deux équipes | Écart avec les autres postes | Verdict |",
          "|---|---|---|---|---|"]
    for poste, nous, tous, e, sur in par_poste(joueurs):
        t.append(f"| {poste} | {reussite(*nous)} | {reussite(*tous)} | {intervalle(e, 0, 100)} points | "
                 f"{'sûr' if sur else 'pas encore sûr' if tous[1] >= TIRS_MIN else 'trop peu de tirs'} |")
    lignes = par_joueur(joueurs, matchs, notes)
    t += ["", "### Nos joueurs (gardien : arrêts sur tirs subis ; autres : buts sur tirs, hors 7 m)", "",
          "| Joueur | Poste | Note | Matchs | Rendement | Fautes techniques | Exclusions |", "|---|---|---|---|---|---|---|"]
    t += [f"| {x['nom']} | {x['poste']} | {fr(x['note'], 1)} | {x['matchs']} | {reussite(*x['compte'])} | {x['fautes']} | "
          f"{x['exclusions']} |" for x in lignes]
    duos = selon_la_note(lignes)
    t += [""] + ([f"Selon la note, en {poste} : {a['nom']} ({fr(a['note'], 1)}) contre {b['nom']} ({fr(b['note'], 1)}), "
                  f"{intervalle(e, 0, 100)} points : {'sûr' if exclut_zero(e) else 'pas encore sûr'}." for poste, a, b, e in duos]
                 or [f"Selon la note : pas mesurable, aucun poste n'a deux de nos joueurs à {TIRS_MIN} tirs et de notes connues."])
    r, bas, haut, n = note_equipe(joueurs, matchs, notes)
    t.append(f"Note moyenne de nos joueurs alignés et écart au score : corrélation {fr(r, 2)} [{fr(bas, 2)} ; {fr(haut, 2)}] sur {n} matchs."
             if r is not None else f"Note de notre équipe et résultat : pas mesurable ({n} match{'s' if n > 1 else ''} avec des notes "
             f"connues, il en faut {MATCHS_MIN}).")
    demi = [(m["marge"] - m["marge_1"]) - m["marge_1"] for m in matchs if m["marge_1"] is not None]
    t.append("Fatigue : la feuille ne donne ni la fatigue ni les minutes, pas mesurable par joueur."
             + (f" Repère d'équipe, 2e mi-temps moins 1re : {signe(statistics.fmean(demi), 1)} but par match sur {len(demi)} matchs."
                if demi else ""))
    return t


def reussite(k, n) -> str:
    if not n:
        return "—"
    p, bas, haut = part(k, n)
    return f"{k}/{n}, {fr(100 * p)} % [{fr(100 * bas)} ; {fr(100 * haut)}]"


def etudier(d, contexte, maintenant, illisibles=(), tests=()) -> tuple:
    """(phrases du plan, texte du rapport). Le dernier de `tests` reçoit son verdict ici quand tous ses matchs sont joués."""
    matchs = preparer(d, contexte)
    joueurs = d.get("joueurs", [])
    notes = {}
    for x in d.get("notes", []):
        notes.setdefault(x["player_id"], []).append((x["day"], x["overall"]))
    enregistres = sorted(d.get("enregistres", []), key=lambda e: instant(e["captured_at"]))
    dernier = enregistres[-1] if enregistres else {}
    actuels = {k: texte(dernier.get(k)) or (matchs[-1]["reglages"][k] if matchs else None) for k in REGLAGES}
    ligue = le_plus_fort(d.get("ligue", []), contexte["dates"])
    if tests:
        juger(tests[-1], [m for m in matchs if m["moteur"] == "actuel"], actuels, maintenant)
    dites = phrases(matchs, joueurs, contexte, actuels, ligue, illisibles, tests)
    t = [f"# Six Zero League — étude du moteur de match, {local(maintenant):%d/%m/%Y %H:%M}", "", *[f"- {x}." for x in dites]]
    if matchs:
        t += section(f"Moteur actuel (depuis la {MOTEUR}, {MOTEUR_JOUR:%d/%m/%Y})", [m for m in matchs if m["moteur"] == "actuel"],
                     joueurs, notes, actuels)
        t += section(f"Moteur d'avant ({FORME_JOUR:%d/%m/%Y} au {MOTEUR_JOUR - dt.timedelta(days=1):%d/%m/%Y})",
                     [m for m in matchs if m["moteur"] == "avant"], joueurs, notes, actuels)
        ecartes = [nom_match(m) for m in matchs if m["moteur"] is None]
        if ecartes:
            t += ["", f"Écartés, moteur incertain (date inconnue, jour de la mise à jour, ou avant le {FORME_JOUR:%d/%m/%Y}) : {', '.join(ecartes)}."]
    (ka, na), (kd, nd) = ligue["avant"], ligue["actuel"]
    t += ["", "## Le plus fort gagne-t-il plus souvent ? (tous les matchs de notre ligue)", "",
          "Plus fort = meilleure différence de buts moyenne dans ses autres matchs de la saison. Le jeu ne donne pas la note des autres clubs.", "",
          "| Moteur | Victoires du plus fort |", "|---|---|", f"| Avant la {MOTEUR} | {reussite(ka, na)} |", f"| Depuis la {MOTEUR} | {reussite(kd, nd)} |"]
    if na and nd:
        e = ecart_parts(kd, nd, ka, na)
        t += ["", f"Écart : {intervalle(e, 0, 100)} points, "
              + ("sûr." if min(na, nd) >= LIGUE_MIN and exclut_zero(e) else "pas encore sûr.")]
    t += ["", "## Comment c'est compté", "",
          "- Intervalles à 95 %. Pour les victoires et défaites et pour les postes, ils tiennent compte du nombre de mesures regardées ensemble.",
          f"- « Sûr » : l'intervalle exclut 0, {MATCHS_MIN} matchs au moins dont {COTE_MIN} de chaque côté ({TIRS_MIN} tirs pour un poste). "
          "Seuils choisis par Claude.",
          "- Réglage joué : celui de la feuille ; sinon le dernier enregistré avant le match "
          f"({REGLAGE_JOURS} jours au plus). Places de défense et ordres de match : la feuille ne les donne pas, pas mesurés.",
          f"- Matchs demandés pour un test : de quoi voir un écart de {EFFET_UTILE} points de réussite au tir quatre fois sur cinq."]
    inconnues = sorted({c for x in d.get("tactiques", []) if isinstance(x.get("tactique"), dict) and x["tactique"]
                        and not set(x["tactique"]) & set(REGLAGES) for c in x["tactique"]})
    if inconnues:                                     # le jeu a renommé ses réglages : le dire, pas deviner
        t.append(f"- À corriger dans le code : réglages de la feuille non reconnus ({', '.join(inconnues)}).")
    return dites if len(dites) <= PHRASES_MAX else dites[:PHRASES_MAX - 1] + dites[-1:], "\n".join(t) + "\n"


def passer(executer, contexte, maintenant, base) -> list:
    """Lit, écrit <base>/etude-me.md et rend les phrases du plan. Feuilles illisibles : une phrase, le rapport de la veille reste."""
    d, erreurs = lire(executer)
    for nom, err in erreurs.items():
        print(f"étude, lecture {nom} : {err}", file=sys.stderr)
    if "feuilles" in erreurs:
        return [ILLISIBLE]
    noms = {"joueurs": "les joueurs", "tactiques": "les réglages joués", "enregistres": "les réglages enregistrés",
            "horaires": "les dates des saisons passées", "pauses": "les mi-temps", "notes": "les notes",
            "ligue": "les autres matchs de la ligue"}
    tests = lire_tests(base)
    avant = json.dumps(tests)
    dites, rapport = etudier(d, contexte, maintenant, [noms[n] for n in noms if n in erreurs], tests)
    Path(base).mkdir(parents=True, exist_ok=True)
    if json.dumps(tests) != avant:                    # le verdict vient de tomber
        (Path(base) / TESTS).write_text(json.dumps(tests, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    (Path(base) / "etude-me.md").write_text(rapport, encoding="utf-8", newline="\n")
    return dites


def main() -> int:
    import aujourdhui_sixzeroleague as sz  # ici seulement : c'est elle qui importe ce fichier
    import heure_paris
    import sql
    sys.stdout.reconfigure(encoding="utf-8")
    d, erreurs = sz.lire(sql.executer)
    dites = sz.etude_du_jour(sql.executer, d, heure_paris.paris(), sz.BASE, erreurs)
    print("\n".join(dites))
    return 1 if ILLISIBLE in dites else 0


if __name__ == "__main__":
    sys.exit(main())
