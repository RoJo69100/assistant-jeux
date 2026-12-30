#!/usr/bin/env python
"""Étude du moteur Team Soccer (u 29/12, « code l'étude du moteur ») : ce que nos matchs disent des consignes et des formations.

  python -I pipelines/etude_me_teamsoccer.py     refait outputs/teamsoccer/etude-me.md (le que-faire le refait aussi, à chaque passage)

Lue à part des autres lectures du plan : en échec, trop longue ou vide, le plan sort quand même (règle fixe gardée).
Une mesure ne remplace la règle fixe que si l'écart est sûr (intervalle qui exclut 0) et assez observé (constantes ci-dessous).
Comparaison « à joueur égal » : même joueur, même poste, même formation, même style, même type d'adversaire, mêmes autres consignes.
Limite : le déroulé donne les joueurs de chaque action, pas la zone ; une action compte pour les cinq consignes de ses joueurs.
"""
import itertools
import json
import math
import statistics
import sys
import threading
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
from plan_commun import instant  # noqa: E402

RAPPORT = "etude-me.md"          # dans outputs/teamsoccer
# Choisi par Claude : à 80 actions par consigne, un écart de 20 points de tirs (30 % contre 50 %) se voit environ 6 fois sur 10 et un
# écart nul est pris pour sûr 1 fois sur 20 (2 000 tirages, 29/12).
ACTIONS_MIN = 80
MATCHS_MIN = 5                   # choisi par Claude : sous 5 matchs par consigne, la marge d'erreur ne veut rien dire
FORMATION_MATCHS_MIN = 10        # choisi par Claude : matchs par formation, contre des adversaires du même niveau
JOUEUR_ACTIONS_MIN = 15          # choisi par Claude : actions d'un joueur avant de parler de ses compétences
JOUEURS_MIN = 6                  # choisi par Claude : joueurs d'un poste avant de citer une compétence
ECART_NOTE = 5                   # choisi par Claude : adversaire « du même niveau » à 5 points de note près
MATCHS_LUS_MAX = 150             # choisi par Claude : les plus récents, pour une lecture légère
DELAI_S = 45                     # choisi par Claude : au-delà, le plan part sans l'étude

ZONES = ("Ultra déf.", "Défensive", "Médiane", "Offensive", "Finition")
FAMILLES = {"DL": "latéral", "DR": "latéral", "DC": "défenseur central", "ML": "milieu", "MC": "milieu", "MR": "milieu",
            "AL": "attaquant", "AC": "attaquant", "AR": "attaquant"}
ZONE_DE = {"latéral": "DEF", "défenseur central": "DEF", "milieu": "MIL", "attaquant": "ATT"}
NOMS_ZONE = {"DEF": "défenseurs", "MIL": "milieux", "ATT": "attaquants"}
SERT = {"Passer": "passing", "Dribbler": "dribbling", "Centrer": "crosses", "Tirer": "finishing"}
COMPETENCES = {"defense": "Défense", "ball_control": "Contrôle", "passing": "Passe", "crosses": "Centres", "dribbling": "Conduite",
               "heading": "Tête", "finishing": "Finition", "stamina": "Endurance", "pace": "Vitesse"}
FORMATIONS = ("1-4-4-2", "1-3-5-2", "1-3-4-3", "1-4-3-3", "1-4-5-1", "1-5-4-1")
LIGNE_DU_POSTE = {"LAT": 0, "DFC": 0, "EXT": 1, "MC": 1, "DEL": 2}  # abréviations vues sur la page du match (19/10 et 23/10)
# Ordre des tests proposés (choisi par Claude) : la consigne qui sépare le plus de joueurs d'abord.
QUESTIONS = ((2, "milieu", "Passer → milieux", "Dribbler"), (2, "attaquant", "Passer → milieux", "Dribbler"),
             (3, "attaquant", "Passer → attaquants", "Dribbler"), (3, "milieu", "Passer → attaquants", "Centrer → attaquants"),
             (3, "latéral", "Passer → milieux", "Centrer → attaquants"))
TYPES = {"play_tension": "Approche du but", "play_resolution": "Tir déclenché", "cross": "Centre", "cross_cleared": "Centre dégagé",
         "header": "Tête", "save": "Tir arrêté", "shot_blocked": "Tir contré", "shot_wide": "Tir à côté", "shot_post": "Poteau",
         "goal": "But", "penalty": "Penalty", "corner": "Corner", "play_lost_intercept": "Ballon intercepté",
         "play_lost_badcontrol": "Mauvais contrôle", "play_lost_outofbounds": "Ballon sorti"}
TYPES_NEUTRES = {"play_buildup", "foul", "yellow_card", "red_card", "substitution", "injury", "kickoff", "half_time", "full_time"}

# ---------------------------------------------------------------------------
# Lecture : directement dans les réponses du site. Une réponse en objet (au lieu d'une liste) est lue aussi, et une page rouverte
# sans déroulé ne cache pas la capture complète : silver.ts_match_events perd le match dans ces deux cas (test_teamsoccer_sql).
# ---------------------------------------------------------------------------
_DEROULES = """with r as (
  select (substring(source_url from 'match_id=eq[.]([0-9]+)'))::bigint as match_id, captured_at,
         case jsonb_typeof(payload->'body') when 'array' then payload->'body' else jsonb_build_array(payload->'body') end as corps
  from bronze.raw_pages
  where game = 'teamsoccer' and source = 'api' and source_url like '%/match_replays?%' and payload->>'status' = '200'
), e as (
  select r.match_id, r.captured_at, b.value->>'engine_version' as version, b.value->'events' as evts
  from r cross join lateral jsonb_array_elements(r.corps) b
  where r.match_id is not null and jsonb_typeof(b.value->'events') = 'array'
), u as (
  select distinct on (match_id) * from e where jsonb_array_length(evts) > 0
  order by match_id, jsonb_array_length(evts) desc, captured_at desc
)"""
REQUETES = {
    "matchs": """with eq as materialized (select team_id, is_bot, team_rating from silver.ts_teams)
select m.match_id, m.my_team_id, m.match_date, m.competition, m.venue, m.home_team, m.away_team, m.home_score, m.away_score,
       o.is_bot, o.team_rating as note_adv, n.team_rating as note_nous
from silver.ts_matches m
left join eq o on o.team_id = case when m.venue = 'domicile' then m.away_team_id else m.home_team_id end
left join eq n on n.team_id = m.my_team_id
where m.my_team_id is not null and m.home_score is not null and m.status in ('finished', 'played')""",
    "actions": _DEROULES + f"""
select u.match_id, u.version, u.captured_at as quand, (select jsonb_agg(jsonb_build_array(x.value->>'sequence', x.value->>'type', x.value->>'team',
         x.value->>'playId', x.value->>'actorPlayerId', x.value->>'secondaryPlayerId', x.value->>'actorName',
         x.value->>'secondaryName', x.value->>'homeScoreAfter', x.value->>'awayScoreAfter'))
       from jsonb_array_elements(u.evts) x) as evts
from u order by u.captured_at desc limit {MATCHS_LUS_MAX}""",
    "champs": _DEROULES + """
select k.key as champ, count(*) as n, max(left(k.value, 30)) as exemple
from (select evts from u order by captured_at desc limit 1) d
cross join lateral jsonb_array_elements(d.evts) x cross join lateral jsonb_each_text(x.value) k group by k.key""",
    "postes": "select match_id, side, pos, count(*) as n from silver.ts_match_ratings where coalesce(min_in, 1) <= 1 group by 1, 2, 3",
}
ESSENTIELLES = ("matchs", "actions")
CHAMPS_LUS = {"sequence", "minute", "type", "team", "playId", "phase", "phaseTotal", "actorPlayerId", "actorName", "secondaryPlayerId",
              "secondaryName", "homeScoreAfter", "awayScoreAfter", "attendanceData", "summaryData"}


def lire(executer, delai=DELAI_S) -> dict:
    """{nom: lignes} de ce qui a pu être lu en `delai` secondes, une requête après l'autre (petite base). Ne lève jamais."""
    lu = {}

    def tout():
        for nom, sql in REQUETES.items():
            try:
                lignes = executer(f"select to_jsonb(x) as v from ({sql}) x")[1]
                lu[nom] = [json.loads(v) if isinstance(v, str) else v for v, in lignes]
            except BaseException as x:  # noqa: BLE001 - sql.py termine par sys.exit
                print(f"étude, lecture {nom} : {str(x)[:200]}", file=sys.stderr)
    fil = threading.Thread(target=tout, daemon=True)
    fil.start()
    fil.join(delai)
    return dict(lu)


# ---------------------------------------------------------------------------
# Statistique : tout passe par ces trois fonctions, le match est l'unité (les actions d'un même match se ressemblent)
# ---------------------------------------------------------------------------
def quantile(ddl: int, comparaisons: int = 1) -> float:
    """Loi de Student à 95 % (développement de Cornish-Fisher), élargie quand on compare plusieurs choses à la fois."""
    z = statistics.NormalDist().inv_cdf(1 - 0.025 / max(1, comparaisons))
    return z * (1 + (z * z + 1) / (4 * ddl) + (5 * z ** 4 + 16 * z * z + 3) / (96 * ddl * ddl))


def ecart(strates: dict, comparaisons: int = 1) -> dict | None:
    """Écart B − A à strate égale, son intervalle (un match retiré à la fois) ; None sans deux matchs de chaque côté.

    strates : {strate: ([(match, somme, nombre)] pour A, la même chose pour B)} ; une strate sans A ou sans B ne compte pas."""
    utiles = {s: (a, b) for s, (a, b) in strates.items() if sum(x[2] for x in a) and sum(x[2] for x in b)}

    def valeur(sans=None):
        haut = bas = 0.0
        for a, b in utiles.values():
            sa, na, sb, nb = (sum(x[i] for x in cote if x[0] != sans) for cote in (a, b) for i in (1, 2))
            if na and nb:
                poids = na * nb / (na + nb)
                haut += poids * (sb / nb - sa / na)
                bas += poids
        return haut / bas if bas else None
    matchs = [{x[0] for ab in utiles.values() for x in ab[cote] if x[2]} for cote in (0, 1)]
    if min(len(m) for m in matchs) < 2:
        return None
    tous = sorted(matchs[0] | matchs[1])
    sans = [v for v in (valeur(m) for m in tous) if v is not None]
    if len(sans) < len(tous) or len(tous) < 4:
        return None
    moyenne_, g = sum(sans) / len(sans), len(sans)
    erreur = math.sqrt((g - 1) / g * sum((v - moyenne_) ** 2 for v in sans)) * quantile(g - 2, comparaisons)
    v = valeur()
    return {"ecart": v, "bas": v - erreur, "haut": v + erreur, "matchs": tuple(len(m) for m in matchs),
            "actions": tuple(sum(x[2] for ab in utiles.values() for x in ab[cote]) for cote in (0, 1))}


def taux(obs: list) -> tuple:
    """(rapport des sommes, bas, haut) sur [(match, somme, nombre)] ; bornes None sous trois matchs."""
    n = sum(x[2] for x in obs)
    if not n:
        return None, None, None
    matchs = sorted({x[0] for x in obs if x[2]})
    v = sum(x[1] for x in obs) / n
    if len(matchs) < 3:
        return v, None, None
    sans = []
    for m in matchs:
        reste = [x for x in obs if x[0] != m]
        sans.append(sum(x[1] for x in reste) / sum(x[2] for x in reste))
    g, mo = len(sans), sum(sans) / len(sans)
    erreur = math.sqrt((g - 1) / g * sum((x - mo) ** 2 for x in sans)) * quantile(g - 1)
    return v, v - erreur, v + erreur


# ---------------------------------------------------------------------------
# Du déroulé aux observations
# ---------------------------------------------------------------------------
def entier(v):
    return None if v is None else int(v)


def actions_du_match(m, evts) -> list:
    """Une ligne par action : à qui (l'équipe qui la commence), par qui elle passe, comment elle finit."""
    nous = "local" if m["venue"] == "domicile" else "visitor"
    actions, avant = {}, 0
    for seq, type_, equipe, cle, a, b, nom_a, nom_b, dom, ext in sorted(evts, key=lambda x: int(x[0] or 0)):
        total = None if dom is None or ext is None else int(dom) + int(ext)
        but = total is not None and total > avant
        avant = total if total is not None else avant
        if cle is None:
            continue
        x = actions.setdefault(cle, {"equipes": [], "types": [], "joueurs": set(), "but": False})
        x["types"].append(type_ or "")
        x["equipes"] += [equipe] if equipe else []
        x["joueurs"] |= {(entier(i), n) for i, n in ((a, nom_a), (b, nom_b)) if i is not None or n}
        x["but"] |= but
    return [{"nous": x["equipes"][:1] == [nous], "mixte": len(set(x["equipes"])) > 1, "types": x["types"], "joueurs": x["joueurs"],
             "tir": "play_resolution" in x["types"] or x["but"], "but": x["but"],
             "perdu": x["types"][-1].startswith("play_lost") or x["types"][-1] == "cross_cleared"} for x in actions.values()]


def rapport_match(m, actions) -> dict:
    """Mêmes colonnes que gold.ts_match_report, une action étant à l'équipe qui la commence."""
    nous, eux = ([a for a in actions if a["nous"] is cote] for cote in (True, False))
    return {"match_id": m["match_id"], "my_team_id": m["my_team_id"], "my_attacks": len(nous), "opp_attacks": len(eux),
            "my_shots": sum(a["tir"] for a in nous), "opp_shots": sum(a["tir"] for a in eux),
            "my_lost": sum(a["types"][-1].startswith("play_lost") for a in nous)}


def adversaire(m) -> tuple:
    """(type, niveau) : BOT, club marqué 🤖 par le jeu, ou humain et l'écart de note avec nous (notes actuelles)."""
    nom = str((m["away_team"] if m["venue"] == "domicile" else m["home_team"]) or "")
    genre = "BOT" if m.get("is_bot") or nom == "BOT" else "🤖" if "🤖" in nom else "humain"
    if m.get("note_adv") is None or m.get("note_nous") is None:
        return genre, "note inconnue"
    d = float(m["note_adv"]) - float(m["note_nous"])
    return genre, "plus fort" if d > ECART_NOTE else "plus faible" if d < -ECART_NOTE else "même niveau"


def buts(m) -> tuple:
    """(pour, contre)."""
    s = int(m["home_score"]), int(m["away_score"])
    return s if m["venue"] == "domicile" else s[::-1]


def formations_lues(postes) -> dict:
    """{(match, côté): formation} d'après les postes affichés ; rien quand un poste est inconnu ou que le compte n'y est pas."""
    lignes = {}
    for p in postes or []:
        n = lignes.setdefault((p["match_id"], p["side"]), [0, 0, 0, 0])
        if p["pos"] != "POR":
            n[LIGNE_DU_POSTE.get(p["pos"], 3)] += int(p["n"])
    res = {k: "1-" + "-".join(map(str, n[:3])) for k, n in lignes.items() if n[3] == 0}
    return {k: f for k, f in res.items() if f in FORMATIONS}


def observations(m, version, actions, compo, noms) -> list:
    """Une ligne par joueur de champ et par match : ses consignes et ce que donnent les actions qui passent par lui."""
    res = []
    for pid, (etiquette, cases) in compo["joueurs"].items():
        if etiquette not in FAMILLES:
            continue
        siennes = [a for a in actions if a["nous"] and any(i == pid or (i is None or i not in compo["joueurs"]) and n and n == noms.get(pid)
                                                            for i, n in a["joueurs"])]
        res.append({"match": m["match_id"], "pid": pid, "club": m["my_team_id"], "etiquette": etiquette, "cases": tuple(cases),
                    "contexte": (version, compo["formation"], compo["style"], adversaire(m)[0]), "n": len(siennes),
                    "tirs": sum(a["tir"] for a in siennes), "buts": sum(a["but"] for a in siennes),
                    "perdus": sum(a["perdu"] for a in siennes)})
    return res


def strates_consignes(obs) -> dict:
    """{(famille, zone): {strate: {consigne: [(match, tirs, actions)]}}} ; strate = tout ce qui doit rester pareil."""
    res = {}
    for o in obs:
        for k in range(5):
            strate = (o["pid"], o["etiquette"], o["contexte"], o["cases"][:k] + o["cases"][k + 1:])
            res.setdefault((FAMILLES[o["etiquette"]], k), {}).setdefault(strate, {}).setdefault(o["cases"][k], []).append(
                (o["match"], o["tirs"], o["n"]))
    return res


def paires(strates: dict) -> dict:
    """{(A, B): {strate: (observations de A, de B)}} pour les choix vus dans la même strate."""
    res = {}
    for s, bras in strates.items():
        for a, b in itertools.combinations(sorted(bras), 2):
            res.setdefault((a, b), {})[s] = (bras[a], bras[b])
    return res


def saisissable(consigne: str) -> bool:
    return bool(consigne) and "," not in consigne


def permise(etiquette: str, consigne: str) -> bool:
    """Règle confirmée le 23/10 : seuls les latéraux et les ailiers centrent, un central ne dribble pas."""
    return not (etiquette in ("DC", "MC", "AC") and consigne.startswith("Centrer") or etiquette == "DC" and consigne == "Dribbler")


def avantage(j, a: str, b: str) -> float:
    """Compétence qui sert B moins celle qui sert A."""
    va, vb = (float(j.get(SERT.get(c.split(" ")[0], ""), 0) or 0) for c in (a, b))
    return vb - va


def fr(x, n=0, signe=False) -> str:
    return "?" if x is None else f"{x:{'+' if signe else ''}.{n}f}".replace(".", ",")


def pct(t: tuple) -> str:
    v, bas, haut = t
    return "?" if v is None else f"{fr(100 * v)} %" + ("" if bas is None else f" [{fr(100 * max(0, bas))} ; {fr(100 * min(1, haut))}]")


def pluriel(n: int, mot: str) -> str:
    return f"{n} {mot}{'s' if n > 1 else ''}"


def comparer_consignes(obs, joueurs) -> tuple:
    """(lignes de comparaison, règles sûres {(famille, zone, consigne): [(meilleure, avantage minimal, phrase)]})."""
    brut = {(fam, k, a, b): s for (fam, k), st in strates_consignes(obs).items() for (a, b), s in paires(st).items()}

    def assez(e):
        return e is not None and min(e["actions"]) >= ACTIONS_MIN and min(e["matchs"]) >= MATCHS_MIN
    combien = sum(assez(ecart(s)) for s in brut.values())
    par_id, lignes, regles = {j["player_id"]: j for j in joueurs}, [], {}
    for (fam, k, a, b), s in sorted(brut.items(), key=lambda x: str(x[0])):
        e = ecart(s, combien)
        n = tuple(sum(x[2] for ab in s.values() for x in ab[c]) for c in (0, 1))
        sur = assez(e) and (e["bas"] > 0 or e["haut"] < 0)
        lignes.append({"famille": fam, "zone": k, "a": a, "b": b, "ecart": e, "actions": n, "assez": assez(e), "sur": sur})
        if not sur:
            continue
        perd, gagne = (a, b) if e["bas"] > 0 else (b, a)
        d, bas, haut = (abs(e["ecart"]), *sorted((abs(e["bas"]), abs(e["haut"]))))
        mesures = [avantage(par_id[x[0]], perd, gagne) for x in s if x[0] in par_id]
        if saisissable(gagne) and mesures:
            texte = (f"{fam}, zone {ZONES[k]} : {gagne} mieux que {perd or 'aucune consigne'}, +{fr(100 * d)} points de tirs "
                     f"[{fr(100 * bas)} ; {fr(100 * haut)}] sur {pluriel(sum(n), 'action')}")
            regles.setdefault((fam, k, perd), []).append((gagne, min(mesures), texte, d))
    return lignes, {c: [x[:3] for x in sorted(v, key=lambda x: -x[3])] for c, v in regles.items()}


def fiches_formation(matchs, compos, lues, rapports) -> list:
    res = []
    for m in matchs:
        cote = "home" if m["venue"] == "domicile" else "away"
        c = compos.get((m["match_id"], m["my_team_id"]))
        r = rapports.get(m["match_id"])
        pour, contre = buts(m)
        res.append({"match": m["match_id"], "nous": c["formation"] if c and c["formation"] in FORMATIONS else lues.get((m["match_id"], cote)),
                    "eux": lues.get((m["match_id"], "away" if cote == "home" else "home")),
                    "strate": (m["my_team_id"], m["venue"], *adversaire(m)), "bot": adversaire(m)[0] != "humain", "pour": pour, "contre": contre,
                    "part": r["my_attacks"] / (r["my_attacks"] + r["opp_attacks"]) if r else None,
                    "tirs": r and r["my_shots"], "tirs_contre": r and r["opp_shots"]})
    return res


def comparer_formations(fiches, cote="nous") -> tuple:
    """(comparaisons au même club, au même lieu et au même niveau d'adversaire, {formation: (meilleure, phrase)}).

    L'écart de buts décide ; l'écart de tirs et la part des actions sont dits pour les matchs dont on a le déroulé."""
    valeurs = {"buts": lambda f: f["pour"] - f["contre"], "part": lambda f: f["part"],
               "tirs": lambda f: None if f["tirs"] is None else f["tirs"] - f["tirs_contre"]}
    brut = {}
    for nom, valeur in valeurs.items():
        strates = {}
        for f in fiches:
            if f[cote] and valeur(f) is not None:
                strates.setdefault(f["strate"], {}).setdefault(f[cote], []).append((f["match"], valeur(f), 1))
        brut[nom] = paires(strates)

    def assez(e):
        return e is not None and min(e["matchs"]) >= FORMATION_MATCHS_MIN
    combien = sum(assez(ecart(s)) for s in brut["buts"].values())
    lignes, regles = [], {}
    for (a, b), s in sorted(brut["buts"].items()):
        e = ecart(s, combien)
        n = tuple(sum(x[2] for ab in s.values() for x in ab[c]) for c in (0, 1))
        sur = assez(e) and (e["bas"] > 0 or e["haut"] < 0)
        lignes.append({"a": a, "b": b, "ecart": e, "matchs": n, "sur": sur,
                       **{nom: ecart(brut[nom].get((a, b), {}), combien) for nom in ("tirs", "part")}})
        if sur:
            perd, gagne = (a, b) if e["bas"] > 0 else (b, a)
            d, bas, haut = (abs(e["ecart"]), *sorted((abs(e["bas"]), abs(e["haut"]))))
            if perd not in regles or d > regles[perd][2]:
                regles[perd] = (gagne, f"formation {gagne} mieux que {perd}, +{fr(d, 1)} but par match [{fr(bas, 1)} ; {fr(haut, 1)}] "
                                       f"sur {sum(n)} matchs", d)
    return lignes, {k: v[:2] for k, v in regles.items()}


def competences_utiles(obs, joueurs) -> dict:
    """{poste: joueurs, compétences dont le niveau va avec la part d'actions finies par un tir} ; un joueur = une observation."""
    par_id, res = {j["player_id"]: j for j in joueurs}, {}
    for zone in ("DEF", "MIL", "ATT"):
        cumul = {}
        for o in obs:
            if ZONE_DE[FAMILLES[o["etiquette"]]] == zone and o["pid"] in par_id:
                x = cumul.setdefault(o["pid"], [o["club"], 0, 0])
                x[1] += o["tirs"]
                x[2] += o["n"]
        gens = [(pid, club, t / n) for pid, (club, t, n) in cumul.items() if n >= JOUEUR_ACTIONS_MIN]
        clubs = {c for _, c, _ in gens}

        def centre(valeurs):  # écart à la moyenne du club : les deux clubs n'ont pas le même niveau
            moy = {c: statistics.mean(v for v, (_, k, _) in zip(valeurs, gens) if k == c) for c in clubs}
            return [v - moy[k] for v, (_, k, _) in zip(valeurs, gens)]
        liens = []
        if len(gens) >= JOUEURS_MIN + len(clubs) - 1:
            y = centre([t for _, _, t in gens])
            for comp in COMPETENCES:
                x = centre([float(par_id[p].get(comp) or 0) for p, _, _ in gens])
                if len({round(v, 6) for v in x}) > 1 and len({round(v, 6) for v in y}) > 1:
                    r = max(-0.999, min(0.999, statistics.correlation(x, y)))
                    demi = quantile(10 ** 6, 3 * len(COMPETENCES)) / math.sqrt(len(gens) - len(clubs) - 2)
                    liens.append((comp, r, math.tanh(math.atanh(r) - demi), math.tanh(math.atanh(r) + demi)))
        res[zone] = {"joueurs": len(gens), "liens": sorted(liens, key=lambda x: -abs(x[1]))}
    return res


def _etudier(lu, compos, joueurs) -> dict:
    noms = {j["player_id"]: j["name"] for j in joueurs}
    compos = {(c["match_id"], c["team_id"]): c for c in compos}
    matchs = {m["match_id"]: m for m in lu["matchs"]}
    deroules, rapports, obs, types, sans_compo = 0, {}, [], {}, 0
    mixtes = total = 0
    versions = {}
    for x in lu["actions"]:
        m = matchs.get(x["match_id"])
        if m is None:
            continue
        actions = actions_du_match(m, x["evts"] or [])
        if not actions:
            continue
        deroules += 1
        versions[x.get("version")] = versions.get(x.get("version"), 0) + 1
        rapports[m["match_id"]] = rapport_match(m, actions)
        total += len(actions)
        mixtes += sum(a["mixte"] for a in actions)
        for a in actions:
            for t in set(a["types"]):
                types.setdefault((t, a["nous"]), []).append((m["match_id"], a["tir"], a["but"]))
        c = compos.get((m["match_id"], m["my_team_id"]))
        siennes = observations(m, x.get("version"), actions, c, noms) if c else []
        sans_compo += not siennes
        obs += siennes
    lignes, regles = comparer_consignes(obs, joueurs)
    lues = formations_lues(lu.get("postes"))
    fiches = fiches_formation(lu["matchs"], compos, lues, rapports)
    f_lignes, f_regles = comparer_formations(fiches)
    return {"lu": lu, "matchs": len(matchs), "deroules": deroules, "sans_compo": sans_compo, "versions": versions, "actions": total,
            "mixtes": mixtes, "types": types, "rapports": list(rapports.values()), "obs": obs, "consignes": lignes, "regles": regles,
            "fiches": fiches, "formations": f_lignes, "formations_eux": comparer_formations(fiches, "eux")[0],
            "formations_regles": f_regles, "competences": competences_utiles(obs, joueurs)}


def mesurer(lu, compos, joueurs) -> dict:
    """L'étude, ou {'erreur': raison} : quoi qu'il arrive ici, le plan du jour continue avec la règle fixe."""
    absentes = [n for n in ESSENTIELLES if lu.get(n) is None]
    if absentes:
        return {"erreur": "la base n'a pas répondu"}
    if not lu["matchs"] or not lu["actions"]:
        return {"erreur": "aucune page de match en base"}
    try:
        return _etudier(lu, compos() if callable(compos) else compos, joueurs)
    except Exception as x:  # noqa: BLE001 - une donnée inattendue ne doit pas arrêter le plan
        print(f"étude, calcul arrêté : {type(x).__name__} {str(x)[:200]}", file=sys.stderr)
        return {"erreur": "calcul arrêté par une donnée inattendue"}


def valable(et) -> bool:
    return bool(et) and "erreur" not in et


# ---------------------------------------------------------------------------
# Ce que le plan en fait
# ---------------------------------------------------------------------------
def remplacer(et, etiquette: str, zone: int, consigne: str, j) -> str:
    """La consigne mesurée meilleure, ou la règle fixe. Jamais pour un joueur moins doué que ceux qui ont servi à mesurer."""
    for gagne, avantage_min, _ in (et or {}).get("regles", {}).get((FAMILLES.get(etiquette), zone, consigne), []):
        if permise(etiquette, gagne) and avantage(j, consigne, gagne) >= avantage_min:
            return gagne
    return consigne


def formation_mesuree(et, formation: str) -> tuple:
    """(formation à jouer, phrase ou None)."""
    return (et or {}).get("formations_regles", {}).get(formation, (formation, None))


def avancement(et) -> tuple:
    """(comparaison de consignes la plus avancée, comparaison de formations la plus avancée) ; None quand il n'y en a pas."""
    return (max((x for x in et["consignes"] if saisissable(x["a"]) and saisissable(x["b"])), key=lambda x: min(x["actions"]), default=None),
            max(et["formations"], key=lambda x: min(x["matchs"]), default=None))


def mesures(et) -> list:
    return [t for v in et["regles"].values() for _, _, t in v] + [t for _, t in et["formations_regles"].values()]


def etat_consignes(et) -> str:
    """« pas encore mesuré : N actions sur M » pour la comparaison la plus avancée, ou ce qui est mesuré."""
    if not valable(et):
        return "pas mesurées aujourd'hui"
    if et["regles"]:
        return "mesuré et appliqué : " + " ; ".join(t for v in et["regles"].values() for _, _, t in v)
    x = avancement(et)[0]
    n = min(x["actions"]) if x else 0
    detail = f" ({x['famille']}, zone {ZONES[x['zone']]}, {x['a']} ou {x['b']})" if x else ""
    if x and x["assez"]:
        return f"aucune différence sûre pour l'instant, {n} actions par consigne{detail}"
    return f"pas encore mesuré : {pluriel(n, 'action')} sur {ACTIONS_MIN}{detail}"


def etat_formations(et) -> str:
    if not valable(et):
        return "pas mesurées aujourd'hui"
    if et["formations_regles"]:
        return "mesuré et appliqué : " + " ; ".join(t for _, t in et["formations_regles"].values())
    x = avancement(et)[1]
    n = min(x["matchs"]) if x else 0
    detail = f" ({x['a']} ou {x['b']}, adversaires du même niveau)" if x else ""
    if n >= FORMATION_MATCHS_MIN:
        return f"aucune différence sûre pour l'instant, {n} matchs par formation{detail}"
    return f"pas encore mesuré : {pluriel(n, 'match')} sur {FORMATION_MATCHS_MIN}{detail}"


def prochain_test(et, xi, formation, style) -> dict | None:
    """_prochain_test, sans jamais arrêter le plan."""
    try:
        return _prochain_test(et, xi, formation, style) if valable(et) else None
    except Exception as x:  # noqa: BLE001
        print(f"étude, test non choisi : {type(x).__name__} {str(x)[:200]}", file=sys.stderr)
        return None


def _prochain_test(et, xi, formation, style) -> dict | None:
    """Le test de l'amical contre un BOT : une seule consigne changée sur un joueur de ce onze [(poste, joueur, 5 consignes)].

    Les matchs déjà joués décident du rôle du prochain : consigne changée, ou consigne habituelle (match témoin) si elle a pris du retard."""
    for zone, famille, a, b in QUESTIONS:
        if any(x["assez"] and (x["famille"], x["zone"], {x["a"], x["b"]}) == (famille, zone, {a, b}) for x in et["consignes"]):
            continue
        candidats = []
        for etiquette, j, cases in xi:
            if FAMILLES.get(etiquette) != famille or cases[zone] not in (a, b) or j.get("partant"):
                continue
            habituelle, autre = cases[zone], b if cases[zone] == a else a
            if not permise(etiquette, autre):
                continue
            reste = cases[:zone] + cases[zone + 1:]
            siennes = [o for o in et["obs"] if o["pid"] == j["player_id"] and o["etiquette"] == etiquette
                       and o["contexte"][1:] == (formation, style, "BOT") and o["cases"][:zone] + o["cases"][zone + 1:] == reste]
            n = {c: sum(o["n"] for o in siennes if o["cases"][zone] == c) for c in (a, b)}
            nb_matchs = {c: sum(o["cases"][zone] == c for o in siennes) for c in (a, b)}
            joues = [o["n"] for o in et["obs"] if o["pid"] == j["player_id"]] or [o["n"] for o in et["obs"] if FAMILLES[o["etiquette"]] == famille]
            candidats.append((-(n[autre] > 0), abs(avantage(j, a, b)), -(statistics.mean(joues) if joues else 0), j["name"],
                              j, habituelle, autre, n, nb_matchs))
        if not candidats:
            continue
        _, _, volume, _, j, habituelle, autre, n, nb_matchs = min(candidats, key=lambda c: c[:4])
        matchs = sum(max(0, MATCHS_MIN - nb_matchs[c], math.ceil((ACTIONS_MIN - n[c]) / -volume)) for c in (a, b)) if volume else None
        temoin = n[autre] > n[habituelle]
        valeur = habituelle if temoin else autre
        duree = (f"environ {matchs} matchs pour un premier verdict, consigne habituelle comprise" if matchs is not None
                 else "nombre de matchs calculé après sa première page de match")
        quoi = (f"match témoin, {j['name']} garde {habituelle} en zone {ZONES[zone]}" if temoin
                else f"une seule consigne changée, {j['name']} en zone {ZONES[zone]}, {autre} au lieu de {habituelle}")
        return {"player_id": j["player_id"], "zone": zone, "valeur": valeur, "habituelle": habituelle, "matchs": matchs,
                "joueur": j["name"], "famille": famille, "choix": (a, b),    # 30/12 : la fiche les montre en tableau
                "compte": f"{pluriel(n[autre], 'action')} sur {ACTIONS_MIN} avec {autre}, {n[habituelle]} avec {habituelle} ; {duree}",
                "texte": f"{quoi} ; {duree} ; {pluriel(n[autre], 'action')} sur {ACTIONS_MIN} avec {autre}, {n[habituelle]} avec {habituelle}"}
    return None


def phrases(et, tests=()) -> list:
    """Les quelques lignes du plan. `tests` : [{quand, test, fiche}] ; ceux de la fiche sont tous dits, sinon le premier."""
    if not valable(et):
        return [f"étude : lecture impossible aujourd'hui ({(et or {}).get('erreur', 'pas lancée')})"]
    ou_en = []
    for nom, x, cle, mot, mini in (("consignes", avancement(et)[0], "actions", "action", ACTIONS_MIN),
                                   ("formations", avancement(et)[1], "matchs", "match", FORMATION_MATCHS_MIN)):
        n = min(x[cle]) if x else 0
        ou_en.append(f"{nom} : " + (f"{pluriel(n, mot)} sur {mini}" if n < mini else "pas de différence sûre"))
    res = [f"Étude du moteur : {pluriel(et['deroules'], 'match')} lus sur {et['matchs']} joués, " + (
        "mesures sûres appliquées dans la fiche" if mesures(et) else f"aucune mesure sûre, la règle fixe reste ({' ; '.join(ou_en)})")]
    res += [t[0].upper() + t[1:] for t in mesures(et)]
    for x in [x for x in tests if x["fiche"]]:
        res.append(f"Test du moteur, {x['quand']} : {x['test']['joueur']}, réglage dans la fiche ; exporte Composition, puis la page du match")
    if tests and not any(x["fiche"] for x in tests):
        res.append(f"Prochain test du moteur, {tests[0]['quand']} : {tests[0]['test']['texte']}")
    for zone, x in et["competences"].items():
        for comp, r, bas, haut in x["liens"][:1]:
            if bas > 0 or haut < 0:
                res.append(f"Chez nos {NOMS_ZONE[zone]}, {'plus' if r > 0 else 'moins'} de {COMPETENCES[comp]} va avec plus d'actions "
                           f"finies par un tir ({x['joueurs']} joueurs)")
    return res


# ---------------------------------------------------------------------------
# Rapport
# ---------------------------------------------------------------------------
def moyenne(valeurs) -> str:
    v = [float(x) for x in valeurs if x is not None]
    if not v:
        return "?"
    if len(v) < 3:
        return fr(statistics.mean(v), 1)
    d = statistics.stdev(v) / math.sqrt(len(v)) * quantile(len(v) - 1)
    return f"{fr(statistics.mean(v), 1)} [{fr(statistics.mean(v) - d, 1)} ; {fr(statistics.mean(v) + d, 1)}]"


def intervalle(e, n, unite=100) -> str:
    return "?" if e is None else f"{fr(unite * e['ecart'], n, True)} [{fr(unite * e['bas'], n, True)} ; {fr(unite * e['haut'], n, True)}]"


def tableau_formations(fiches, cote) -> list:
    t = ["| Formation | Matchs | Contre des bots | Buts pour | Buts contre | Matchs avec déroulé | Part des actions | Tirs pour | Tirs contre |",
         "|---|---|---|---|---|---|---|---|---|"]
    for f in sorted({x[cote] for x in fiches if x[cote]}):
        g = [x for x in fiches if x[cote] == f]
        d = [x for x in g if x["part"] is not None]
        t.append(f"| {f} | {len(g)} | {sum(x['bot'] for x in g)} | {moyenne(x['pour'] for x in g)} | {moyenne(x['contre'] for x in g)} | "
                 f"{len(d)} | {pct((statistics.mean(x['part'] for x in d), None, None)) if d else '?'} | {moyenne(x['tirs'] for x in d)} | "
                 f"{moyenne(x['tirs_contre'] for x in d)} |")
    return t if len(t) > 2 else ["Aucune formation lue."]


def tableau_ecarts(lignes) -> list:
    t = [f"À club, lieu et niveau d'adversaire égaux (écart de note actuel, tranches de {ECART_NOTE} points, choisi par Claude), B − A par match :", ""]
    if not lignes:
        return t[:1] + ["aucune paire de formations jouée dans les mêmes conditions, rien à comparer."]
    t += ["| Formation A | Formation B | Matchs A / B | Buts (nous − eux) | Tirs (nous − eux) | Part des actions (points) | Verdict |",
          "|---|---|---|---|---|---|---|"]
    for x in lignes:
        n = min(x["matchs"])
        verdict = "sûr" if x["sur"] else "pas de différence sûre" if n >= FORMATION_MATCHS_MIN else f"pas encore mesuré : {n} sur {FORMATION_MATCHS_MIN}"
        t.append(f"| {x['a']} | {x['b']} | {x['matchs'][0]} / {x['matchs'][1]} | {intervalle(x['ecart'], 1, 1)} | {intervalle(x['tirs'], 1, 1)} | "
                 f"{intervalle(x['part'], 0)} | {verdict} |")
    return t


def rapport(et, quand: str, pages: dict, tests=()) -> str:
    """Le rapport entier, refait à chaque passage."""
    t = [f"# Team Soccer — étude du moteur, refaite le {quand}", ""]
    if not valable(et):
        return "\n".join(t + [*phrases(et), "", "La règle fixe des consignes et des formations reste en place."]) + "\n"
    illisible = "Lecture impossible aujourd'hui."
    t += ["## Ce que ça change", "", *(f"- {p}" for p in phrases(et, tests)), "",
          "## Ce que la base contient", "",
          f"- {et['matchs']} matchs joués, {et['deroules']} avec leur déroulé. Déroulés sans notre composition en base, qui ne disent rien des "
          f"consignes : {et['sans_compo']}.",
          f"- Sur les 40 derniers jours : {pluriel(pages.get('joues', 0), 'match')} joués ; pages à exporter : {pages.get('sans_page', 0)} ; "
          f"reçues deux jours différents sans déroulé : {pages.get('illisibles', 0)} ; absentes du jeu : {pages.get('introuvables', 0)}.",
          "- Les pages captées avant le 26/11 ont été retirées de la base le 26/12 ; elles sont dans la sauvegarde.",
          f"- {et['actions']} actions lues, moteur " + ", ".join(f"{v or 'inconnu'} ({n} matchs)" for v, n in et["versions"].items()) + ". "
          f"Actions qui portent les deux équipes, comptées à celle qui les commence : {et['mixtes']}.",
          "- Le déroulé ne dit pas dans quelle zone une action a lieu ni si le ballon a été passé ou porté : une action compte pour toutes les "
          "consignes des joueurs par qui elle passe.", "",
          "## Consignes, à joueur égal", "",
          "Même joueur, même poste, même formation, même style, même type d'adversaire, mêmes autres consignes. Mesure : part des actions "
          f"passant par le joueur qui finissent par un tir. Sûr = l'intervalle exclut 0, {ACTIONS_MIN} actions et {MATCHS_MIN} matchs au moins de "
          "chaque côté (choisi par Claude) ; l'intervalle s'élargit avec le nombre de comparaisons.", ""]
    if et["consignes"]:
        t += ["| Poste | Zone | Consigne A | Consigne B | Actions A / B | Écart B − A (points) | Verdict |", "|---|---|---|---|---|---|---|"]
        for x in et["consignes"]:
            verdict = "sûr" if x["sur"] else "pas de différence sûre" if x["assez"] else f"pas encore mesuré : {min(x['actions'])} sur {ACTIONS_MIN}"
            t.append(f"| {x['famille']} | {ZONES[x['zone']]} | {x['a'] or 'aucune'} | {x['b'] or 'aucune'} | {x['actions'][0]} / {x['actions'][1]} | "
                     f"{intervalle(x['ecart'], 0)} | {verdict} |")
    else:
        t.append("Aucun joueur n'a encore joué deux matchs où une seule de ses consignes change : rien à comparer.")
    t += ["", "## Consignes, chiffres bruts", "", "À ne pas lire comme un effet : un bon dribbleur reçoit « Dribbler », le joueur et la consigne "
          "sont mélangés.", "", "| Zone | Consigne | Matchs-joueurs | Actions | Ballon gardé | Finissent par un tir | Par un but |",
          "|---|---|---|---|---|---|---|"]
    for k in range(5):
        for c in sorted({o["cases"][k] for o in et["obs"]}):
            g = [o for o in et["obs"] if o["cases"][k] == c]
            t.append(f"| {ZONES[k]} | {c or 'aucune'} | {len(g)} | {sum(o['n'] for o in g)} | "
                     + " | ".join(pct(taux([(o['match'], f(o), o['n']) for o in g]))
                                  for f in (lambda o: o["n"] - o["perdus"], lambda o: o["tirs"], lambda o: o["buts"])) + " |")
    t += ["", "## Par type d'action", "", "| Dans l'action | Nous | Finit par un tir | Par un but | Eux | Finit par un tir | Par un but |",
          "|---|---|---|---|---|---|---|"]
    for type_, nom in TYPES.items():
        cotes = [et["types"].get((type_, c), []) for c in (True, False)]
        if any(cotes):
            t.append(f"| {nom} | " + " | ".join(f"{len(g)} | {pct(taux([(m, s, 1) for m, s, _ in g]))} | {pct(taux([(m, b, 1) for m, _, b in g]))}"
                                                 for g in cotes) + " |")
    inconnus = sorted({x for x, _ in et["types"]} - set(TYPES) - TYPES_NEUTRES)
    if inconnus:
        t += ["", "Types que l'étude ne connaît pas encore : " + ", ".join(inconnus) + "."]
    champs = et["lu"].get("champs")
    if champs is None:
        t += ["", "Liste des informations du déroulé : " + illisible[0].lower() + illisible[1:]]
    else:
        neufs = [c for c in champs if c["champ"] not in CHAMPS_LUS]
        t += ["", "Informations du déroulé que l'étude n'utilise pas : "
              + (", ".join(f"{c['champ']} (ex. {c['exemple']})" for c in neufs) if neufs else "aucune") + "."]
    t += ["", "## Nos formations", "", *tableau_formations(et["fiches"], "nous"), "", *tableau_ecarts(et["formations"]),
          "", "## Formations d'en face", "", *([illisible] if et["lu"].get("postes") is None else
                                               [*tableau_formations(et["fiches"], "eux"), "", *tableau_ecarts(et["formations_eux"])]),
          "", "## Quelle compétence va avec les tirs, par poste", "",
          f"Un joueur = une observation ({JOUEUR_ACTIONS_MIN} actions au moins, {JOUEURS_MIN} joueurs au moins, choisi par Claude), comparé à la "
          "moyenne de son club. De −1 à +1 ; compétences d'aujourd'hui.", ""]
    for zone, x in et["competences"].items():
        t.append(f"- {NOMS_ZONE[zone].capitalize()} ({pluriel(x['joueurs'], 'joueur')}) : " + (" ; ".join(
            f"{COMPETENCES[c]} {fr(r, 2, True)} [{fr(bas, 2, True)} ; {fr(haut, 2, True)}]{' sûr' if bas > 0 or haut < 0 else ''}"
            for c, r, bas, haut in x["liens"][:3]) or "pas assez de joueurs") + ".")
    return "\n".join(t) + "\n"


def conclure(et, quand: str, pages: dict, tests) -> tuple:
    """(phrases du plan, rapport) ; une panne d'écriture ne touche pas le plan."""
    try:
        return phrases(et, tests), rapport(et, quand, pages, tests)
    except Exception as x:  # noqa: BLE001
        print(f"étude, rapport non écrit : {type(x).__name__} {str(x)[:200]}", file=sys.stderr)
        vide = {"erreur": "calcul arrêté par une donnée inattendue"}
        return phrases(vide), rapport(vide, quand, pages)


def main(argv=None, executer=None) -> int:
    import aujourdhui_teamsoccer as ts
    import heure_paris
    sys.stdout.reconfigure(encoding="utf-8")
    if executer is None:
        import sql as sqlmod
        executer = sqlmod.executer
    donnees, erreurs = ts.lire(executer)
    plan = ts.construire(donnees, heure_paris.paris(), "", erreurs)
    if not plan.get("rapport_etude"):
        print("Étude non écrite, lecture en échec :", ", ".join(erreurs))
        return 1
    (ts.BASE / RAPPORT).write_text(plan["rapport_etude"], encoding="utf-8", newline="\n")
    print(plan["rapport_etude"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
