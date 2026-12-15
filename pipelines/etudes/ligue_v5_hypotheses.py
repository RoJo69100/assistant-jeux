"""Match Engine — étude v5 des matchs de ligue des 6 ligues : six hypothèses de l'utilisateur (16/12/2026). Lecture seule.

Usage (une requête à la fois, cache pickle repris après une coupure) :
  python -I pipelines/etudes/ligue_v5_hypotheses.py lire <cache.pkl>
  python -I pipelines/etudes/ligue_v5_hypotheses.py perimetre <cache.pkl>          point 0
  python -I pipelines/etudes/ligue_v5_hypotheses.py h1 <cache.pkl> [tirages] [graine]   focus défensif posé par les autres
  python -I pipelines/etudes/ligue_v5_hypotheses.py h2 <cache.pkl>                 meilleurs joueurs par poste (v5 ligue)
  python -I pipelines/etudes/ligue_v5_hypotheses.py h3 <cache.pkl> [tirages] [graine]   réglages par joueur (H3 à H6)
Méthode : .claude/agents/data-scientist.md (n et IC 95 % pour chaque chiffre, bootstrap par grappes de matchs, graine 20261116,
un résultat par version du moteur via groupe() = docs/attentes/moteur-versions.yaml, associations et non causes).
Match complet = box période 0 + Q1 à Q4 (silver.bv_match_player_stats) + play-by-play avec coordonnées de tirs
(silver.bv_fixture_api, part play-by-play, événements dont payload.sx est renseigné).
Tests : pipelines/etudes/test_ligue_v5_hypotheses.py.
"""
import json
import math
import pickle
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent))  # pipelines/ ; python -I ne l'ajoute pas
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

SAISON = "86a63498-c133-44ea-aedb-f1310ad51ae8"
GRAINE, TIRAGES = 20261116, 2000
PAQUET = 40
LIGUE = ("v5 ligue", "v4 ligue")          # v5 d'abord, v4 en réplication
NIVEAUX = {"off": "Lock", "intense": "Intense", "normal": "Normal", "give_up": "Give up", "light": "Light"}
MIN_MATCH = 10        # minutes dans le match pour entrer dans H1 / H3
MIN_AUTRES = 2        # autres matchs de la même version pour la référence du joueur (H1)
SEUILS = (2, 4, 6, 8, 10, 12)
H2_MATCHS, H2_MIN = 3, 60   # H2 : au moins 3 matchs v5 ligue et 60 minutes au total
POSTES = ("PG", "SG", "SF", "PF", "C")
TIERS = ("offensive_focus_tier", "role_tier", "shot_tier", "defense_tier")
NOM_TIER = {"offensive_focus_tier": "focus offensif", "role_tier": "rôle", "shot_tier": "focus de tir", "defense_tier": "agressivité"}
COMP = ["two_point", "three_point", "defense", "passing", "ball_handling", "rebounding", "stamina", "athleticism"]
ABR = dict(zip(COMP, ["2P", "3P", "Déf", "Pas", "Dri", "Reb", "End", "Ath"]))


# ---------------------------------------------------------------- outils purs (testés)

def _js(x):
    if x is None or (isinstance(x, float) and x != x):
        return None
    return json.loads(x) if isinstance(x, str) else x


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def binom_sf(k, n, p):
    """P(X >= k), X ~ Binomiale(n, p)."""
    return float(sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1)))


def rogan_gladen(r, sens, fa):
    """Prévalence corrigée : (taux observé − fausses alertes) / (sensibilité − fausses alertes), bornée à [0, 1]."""
    if sens - fa <= 0:
        return float("nan")
    return float(min(1.0, max(0.0, (r - fa) / (sens - fa))))


def posterieur_crans(y, mediane, beta, sigma, crans=(0, 1, 2, 3, 4), defaut=2):
    """Probabilité de chaque cran (a priori uniforme) : y ~ N(mediane + beta (cran − defaut), sigma²)."""
    if not sigma or sigma != sigma or sigma <= 0:
        return np.full(len(crans), np.nan)
    ll = np.array([-0.5 * ((y - mediane - beta * (c - defaut)) / sigma) ** 2 for c in crans])
    w = np.exp(ll - ll.max())
    return w / w.sum()


def intra(df, y, xs, cle):
    """Variables centrées dans chaque groupe `cle` (effet fixe joueur)."""
    d = df[[cle, y] + list(xs)].copy()
    for c in [y] + list(xs):
        d[c] = d[c] - d.groupby(cle)[c].transform("mean")
    return d


def ols(X, y, w=None):
    X, y = np.asarray(X, float), np.asarray(y, float)
    w = np.ones(len(y)) if w is None else np.asarray(w, float)
    sw = np.sqrt(w)
    b, *_ = np.linalg.lstsq(X * sw[:, None], y * sw, rcond=None)
    return b


def ic(vals):
    v = np.asarray([x for x in vals if x == x], float)
    return (np.nan, np.nan) if len(v) == 0 else tuple(np.percentile(v, [2.5, 97.5]))


def poids_grappes(rng, grappes):
    """Poids multinomiaux d'un tirage bootstrap par grappes (une grappe = un match)."""
    u, inv = np.unique(np.asarray(grappes), return_inverse=True)
    return rng.multinomial(len(u), np.ones(len(u)) / len(u))[inv].astype(float)


def verdict(est, iv, n_matchs):
    if n_matchs < 8 or iv[0] != iv[0]:
        return "indéterminé : n trop petit (< 8 matchs)" if n_matchs < 8 else "indéterminé"
    return "association présente" if (iv[0] > 0 or iv[1] < 0) else "indéterminé : IC contient 0"


def complet(p0, nq, nsx):
    return bool(p0) and int(nq) == 4 and int(nsx) > 0


def f(x, d=2, signe=True):
    if x is None or x != x:
        return "-"
    return f"{x:+.{d}f}" if signe else f"{x:.{d}f}"


def fi(iv, d=2):
    return "-" if iv[0] != iv[0] else f"[{iv[0]:+.{d}f} ; {iv[1]:+.{d}f}]"


def pc(iv):
    return "-" if iv[0] != iv[0] else f"[{100 * iv[0]:.1f} ; {100 * iv[1]:.1f}]"


# ---------------------------------------------------------------- lecture (une requête à la fois, cache)

def lecture(cache: Path):
    import sql as sqlmod
    d = pickle.loads(cache.read_bytes()) if cache.exists() else {}
    d.setdefault("requetes", 0)

    def q(cle, sql):
        if cle in d:
            return d[cle]
        cols, lignes = sqlmod.executer(sql)
        d[cle] = pd.DataFrame([list(x.values()) if isinstance(x, dict) else list(x) for x in lignes], columns=cols)
        d["requetes"] += 1
        cache.write_bytes(pickle.dumps(d))
        print(f"{cle} : {len(d[cle])} lignes", flush=True)
        return d[cle]

    M = q("matchs", "select fixture_id::text as fixture_id, match_day::text as match_day, round_number, competition, "
                    "league_id::text as league_id, home_team_id::text as home_team_id, home_team, away_team_id::text as away_team_id, "
                    "away_team, my_side, my_result, overtime_periods from silver.bv_matches where status = 'finished' and "
                    "((competition = 'league' and match_day >= '2026-10-27') or competition in ('friendly', 'cup'))")
    T = q("tactiques", "select fixture_id::text as fixture_id, team_id::text as team_id, defensive_focus, player_directives, "
                       "lineup_by_quarter from silver.bv_match_tactics")
    ids = sorted(set(M[M.competition == "league"].fixture_id) | set(T.fixture_id))
    for i in range(0, len(ids), PAQUET):
        lst = ",".join(f"'{x}'" for x in ids[i:i + PAQUET])
        q(f"box_{i}", "select fixture_id::text as fixture_id, period, player_id::text as player_id, name, team_side, position, "
                      "\"min\" as minutes, pts, fgm, fga, fg3m, fg3a, ftm, fta, oreb, dreb, reb, ast, stl, blk, tov, pf, eval, "
                      f"team_id::text as team_id, team, is_mine from silver.bv_match_player_stats where fixture_id in ({lst})")
    for i in range(0, len(ids), PAQUET):
        lst = ",".join(f"'{x}'" for x in ids[i:i + PAQUET])
        q(f"pbp_{i}", "select a.fixture_id::text as fixture_id, max(jsonb_array_length(a.body -> 'play_by_play')) as nev, "
                      "max((select count(*) from jsonb_array_elements(a.body -> 'play_by_play') e where e -> 'payload' ->> 'sx' is not null)) as nsx, "
                      "max((select count(*) from jsonb_array_elements(a.body -> 'play_by_play') e where e ->> 'event_kind' in ('fg2', 'fg3', 'miss'))) as ntir "
                      f"from silver.bv_fixture_api a where a.part = 'play-by-play' and a.fixture_id in ({lst}) group by a.fixture_id")
    cols = ", ".join(f"{c}_min, {c}_max" for c in COMP)
    q("roster", "select distinct on (player_id) player_id::text as player_id, name, club_slug, team_id::text as team_id, team_name, "
                f"day::text as day, position, age, height_cm, player_strength, skills_visibility, {cols} from silver.bv_club_roster "
                "order by player_id, day desc, captured_at desc")
    q("classement", "select distinct on (team_id) team_id::text as team_id, team, day::text as day, club_strength, is_human, rank "
                    f"from silver.bv_standings_weekly where season_id = '{SAISON}' order by team_id, day desc")
    q("calendrier", "select round_number, min(match_day)::text as jour, count(*) as n, count(*) filter (where status = 'finished') as fini "
                    f"from silver.bv_fixtures where season_id = '{SAISON}' group by round_number order by round_number")
    q("moi", "select team_id::text as team_id from silver.bv_my_team")
    q("roster_nous", "select player_id::text as player_id, name, age, height_cm, day::text as day, "
                     + ", ".join(COMP) + " from gold.bv_roster_now")
    print(f"Requêtes exécutées (cumul du cache) : {d['requetes']}")
    return d


def charger(cache: Path):
    from etude_evenements_basketvibe import groupe, version_incertaine
    d = pickle.loads(cache.read_bytes())
    M = d["matchs"].copy()
    M["match_day"] = M.match_day.astype(str).str[:10]
    M["groupe"] = [groupe(c, j) for c, j in zip(M.competition, M.match_day)]
    M["incertain"] = [version_incertaine(c, j) for c, j in zip(M.competition, M.match_day)]
    M["ligue"] = M.league_id.astype(str).str[:4]
    M["is_mine"] = M.my_side.notna()
    B = pd.concat([v for k, v in d.items() if k.startswith("box_")], ignore_index=True)
    for c in ("period", "minutes", "pts", "fgm", "fga", "fg3m", "fg3a", "ftm", "fta", "oreb", "dreb", "reb", "ast", "stl", "blk",
              "tov", "pf", "eval"):
        B[c] = pd.to_numeric(B[c], errors="coerce").fillna(0)
    B["is_mine"] = B.is_mine.astype(str).str.lower().isin(["true", "t", "1"])
    P = pd.concat([v for k, v in d.items() if k.startswith("pbp_")], ignore_index=True)
    for c in ("nev", "nsx", "ntir"):
        P[c] = pd.to_numeric(P[c], errors="coerce").fillna(0)
    cov = B.groupby("fixture_id").period.agg(p0=lambda s: (s == 0).any(), nq=lambda s: s[(s >= 1) & (s <= 4)].nunique())
    M = M.merge(cov, left_on="fixture_id", right_index=True, how="left").merge(P, on="fixture_id", how="left")
    M["p0"] = M.p0.fillna(False).astype(bool)
    for c in ("nq", "nev", "nsx", "ntir"):
        M[c] = M[c].fillna(0)
    M["complet"] = [complet(a, b, c) for a, b, c in zip(M.p0, M.nq, M.nsx)]
    d["M"], d["B"] = M, B
    d["moi_id"] = str(d["moi"].team_id.iloc[0])
    return d


def joueurs_match(d, groupes):
    """Une ligne par joueur et par match complet des groupes donnés (box période 0), avec parts dans l'équipe."""
    M, B = d["M"], d["B"]
    ok = M[M.complet & M.groupe.isin(groupes)][["fixture_id", "groupe", "match_day", "ligue", "home_team_id", "away_team_id",
                                                 "competition"]]
    b = B[B.period == 0].merge(ok, on="fixture_id")
    eq = b.groupby(["fixture_id", "team_id"])[["fga", "pts", "fg3a", "ast", "minutes"]].sum().add_suffix("_eq")
    b = b.merge(eq, left_on=["fixture_id", "team_id"], right_index=True)
    b["adv_id"] = np.where(b.team_id == b.home_team_id, b.away_team_id, b.home_team_id)
    b["part"] = 100 * b.fga / b.fga_eq.replace(0, np.nan)
    b["part_pts"] = 100 * b.pts / b.pts_eq.replace(0, np.nan)
    m = b.minutes.replace(0, np.nan)
    for c in ("pts", "fga", "fg3a", "ast", "reb", "pf", "fta", "eval", "tov"):
        b[f"{c}36"] = 36 * b[c] / m
    return b


# ---------------------------------------------------------------- point 0

def perimetre(d):
    M = d["M"]
    L = M[M.competition == "league"].copy()
    print("Matchs de ligue terminés (silver.bv_matches, depuis le 27/10) par version : total / complets / à nous")
    print(L.groupby("groupe").agg(total=("fixture_id", "size"), complets=("complet", "sum"),
                                  a_nous=("is_mine", "sum"), du=("match_day", "min"), au=("match_day", "max")).to_string())
    inc = L[~L.complet]
    print(f"\nIncomplets : {len(inc)} ; sans box 0 : {int((~inc.p0).sum())} ; quarts < 4 : {int((inc.nq < 4).sum())} ; "
          f"sans coordonnées de tirs : {int((inc.nsx == 0).sum())}")
    C = L[L.complet]
    print(f"Tirs du play-by-play avec coordonnées (complets) : {int(C.nsx.sum())} sur {int(C.ntir.sum())} événements de tir")
    print("\nComplets par version et par ligue :")
    print(C.pivot_table(index="ligue", columns="groupe", values="fixture_id", aggfunc="count", fill_value=0).to_string())
    C = C.assign(semaine=pd.to_datetime(C.match_day).dt.strftime("%G-S%V"))
    print("\nComplets par version et par semaine ISO :")
    print(C.pivot_table(index="semaine", columns="groupe", values="fixture_id", aggfunc="count", fill_value=0).to_string())
    print("\nComplets par journée (v5) :")
    print(C[C.groupe == "v5 ligue"].groupby(["round_number", "match_day"]).agg(n=("fixture_id", "size"), ligues=("ligue", "nunique")).to_string())
    jm = joueurs_match(d, list(LIGUE))
    jm = jm[jm.minutes > 0]
    for g in LIGUE:
        x = jm[jm.groupe == g]
        par = x.groupby("team_id").agg(equipe=("team", "first"), matchs=("fixture_id", "nunique"), joueurs=("player_id", "nunique"))
        print(f"\n{g} : {len(par)} équipes ; matchs par équipe min/médiane/max = {par.matchs.min()}/{par.matchs.median():.0f}/{par.matchs.max()} ; "
              f"joueurs par équipe min/médiane/max = {par.joueurs.min()}/{par.joueurs.median():.0f}/{par.joueurs.max()} ; "
              f"joueurs distincts = {x.player_id.nunique()} ; joueurs-matchs = {len(x)}")
        pj = x.groupby("player_id").fixture_id.nunique()
        print(f"  matchs par joueur : médiane {pj.median():.0f}, >= 3 : {int((pj >= 3).sum())}, >= 8 : {int((pj >= 8).sum())}")
        print("  distribution des matchs par équipe : " + str(par.matchs.value_counts().sort_index().to_dict()))
        moi = par.loc[par.index == d["moi_id"]]
        if len(moi):
            print(f"  nous : {int(moi.matchs.iloc[0])} matchs, {int(moi.joueurs.iloc[0])} joueurs")
    v5 = C[C.groupe == "v5 ligue"]
    j0, j1 = pd.Timestamp(v5.match_day.min()), pd.Timestamp(v5.match_day.max())
    jours = (j1 - j0).days + 1
    rythme = len(v5) / jours
    rec = v5[v5.match_day >= "2026-12-05"]
    jr = (j1 - pd.Timestamp("2026-12-05")).days + 1
    print(f"\nRythme v5 : {len(v5)} matchs complets du {j0.date()} au {j1.date()} ({jours} jours) = {rythme:.2f} par jour ; "
          f"depuis le 05/12 : {len(rec)} en {jr} jours = {len(rec) / jr:.2f} par jour")
    manque = 400 - len(v5)
    for nom, r in (("moyen depuis le 28/11", rythme), ("depuis le 05/12", len(rec) / jr)):
        print(f"  400 au rythme {nom} : dans {math.ceil(manque / r)} jours, le {(j1 + pd.Timedelta(days=math.ceil(manque / r))).date()}")
    cal = d["calendrier"].copy()
    cal["jour"] = cal.jour.astype(str).str[:10]
    rest = cal[cal.jour > str(j1.date())]
    print(f"Calendrier (silver.bv_fixtures) : dernière journée de la saison {int(cal.round_number.max())} le {cal.jour.max()} ; "
          f"journées restantes après le {j1.date()} : {len(rest)} ({', '.join(rest.jour)})")
    print(f"  plafond de la saison si les 6 ligues sont exportées : {len(v5)} + {len(rest)} × 36 = {len(v5) + 36 * len(rest)} ; "
          f"au rythme depuis le 05/12 (1 match par journée) : {len(v5) + len(rest)}")
    print("Fiches de match finies (silver.bv_fixtures, toutes ligues de la saison) contre matchs v5 en base, par journée :")
    print(cal[cal.round_number >= 12][["round_number", "jour", "n", "fini"]].to_string(index=False))


# ---------------------------------------------------------------- H1 : focus défensif posé par les autres équipes

def ecarts(jm):
    """Écart de chaque joueur-match à la moyenne du même joueur dans ses AUTRES matchs de la même version (effet fixe joueur)."""
    x = jm[jm.minutes >= MIN_MATCH].copy()
    g = x.groupby(["groupe", "player_id"])
    for c in ("part", "pts36", "fga36"):
        s, n = g[c].transform("sum"), g[c].transform("count")
        x[f"d_{c}"] = x[c] - (s - x[c]) / (n - 1).replace(0, np.nan)
    sm, sa = g.fgm.transform("sum"), g.fga.transform("sum")
    x["d_fg"] = 100 * (x.fgm / x.fga.replace(0, np.nan) - (sm - x.fgm) / (sa - x.fga).replace(0, np.nan))
    x["autres"] = g.fixture_id.transform("count") - 1
    x["ref_part"] = (g.part.transform("sum") - x.part) / x.autres.replace(0, np.nan)
    x = x[x.autres >= MIN_AUTRES].copy()
    # rang du joueur dans son équipe (part de tirs de référence), par match
    x["rang"] = x.groupby(["fixture_id", "team_id"]).ref_part.rank(ascending=False, method="first")
    return x


def etiquettes(d):
    T = d["tactiques"]
    lignes = []
    for r in T.itertuples():
        for e in _js(r.defensive_focus) or []:
            lignes.append({"fixture_id": r.fixture_id, "player_id": str(e.get("opponent_player_id")),
                           "niveau": NIVEAUX.get(str(e.get("focus")), str(e.get("focus")))})
    return pd.DataFrame(lignes)


def h1(d, nb, graine):
    rng = np.random.default_rng(graine)
    print(f"graine = {graine} ; tirages = {nb} ; grappes = matchs ; minutes >= {MIN_MATCH} ; référence >= {MIN_AUTRES} autres matchs "
          "de la même version")
    jm = joueurs_match(d, list(LIGUE))
    X = ecarts(jm)
    E = etiquettes(d)
    X = X.merge(E, on=["fixture_id", "player_id"], how="left")
    moi = d["moi_id"]
    X["defend_moi"] = X.adv_id == moi
    cls = d["classement"][["team_id", "team", "is_human", "club_strength"]].rename(columns={"team": "equipe_def"})
    for g in LIGUE:
        print(f"\n===== {g} =====")
        x = X[X.groupe == g]
        lab = x[x.defend_moi & x.niveau.notna()]
        print(f"Étiquetés (nos matchs, focus connu) : {len(lab)} joueurs-matchs, {lab.fixture_id.nunique()} matchs ; par niveau : "
              + str(lab.groupby("niveau").agg(n=("player_id", "size"), m=("fixture_id", "nunique")).to_dict("index")))
        print("Écarts moyens par niveau (nos matchs) :")
        print("| niveau | n j-m | n matchs | Δpart (pts de %) | Δpts/36 | Δtirs/36 | Δréussite (pts de %) |")
        print("|---|---|---|---|---|---|---|")
        for niv in ("Lock", "Intense", "Normal", "Light", "Give up"):
            a = lab[lab.niveau == niv]
            if len(a):
                print(f"| {niv} | {len(a)} | {a.fixture_id.nunique()} | {f(a.d_part.mean())} | {f(a.d_pts36.mean())} | "
                      f"{f(a.d_fga36.mean())} | {f(a.d_fg.mean())} |")
        pos = lab[lab.niveau.isin(["Intense", "Lock"])]
        neg = lab[lab.niveau == "Normal"]
        npos_m = pos.fixture_id.nunique()
        print(f"\nDétecteur : alerte si Δpart <= −s. Sensibilité = alertes parmi Intense/Lock ({len(pos)} j-m, {npos_m} matchs) ; "
              f"fausses alertes = alertes parmi Normal ({len(neg)} j-m, {neg.fixture_id.nunique()} matchs). IC Wilson.")
        print("| s | sensibilité | IC | fausses alertes | IC | Youden |")
        print("|---|---|---|---|---|---|")
        best = None
        for s in SEUILS:
            kp, kn = int((pos.d_part <= -s).sum()), int((neg.d_part <= -s).sum())
            se, fa = kp / max(len(pos), 1), kn / max(len(neg), 1)
            print(f"| {s} | {kp}/{len(pos)} = {100 * se:.1f} % | {pc(wilson(kp, len(pos)))} | {kn}/{len(neg)} = {100 * fa:.1f} % | "
                  f"{pc(wilson(kn, len(neg)))} | {se - fa:+.2f} |")
            if len(pos) and (best is None or se - fa > best[1]):
                best = (s, se - fa)
        autres = x[~x.defend_moi & (x.team_id != moi)].copy()
        print(f"\nAutres équipes qui défendent : {len(autres)} joueurs-matchs, {autres.fixture_id.nunique()} matchs, "
              f"{autres.adv_id.nunique()} équipes ; écart-type de Δpart = {autres.d_part.std():.2f} (Normal chez nous : "
              f"{neg.d_part.std():.2f})")
        _h1_symetrie(rng, nb, autres, neg, cls, pos)
        if best is None or npos_m < 8:
            print(f"Calibration : {npos_m} matchs avec Intense/Lock (< 8) : indéterminé : n trop petit ; aucun taux corrigé.")
            print("Taux d'alerte brut des autres équipes par seuil (sans calibration) : "
                  + ", ".join(f"s={s} : {100 * (autres.d_part <= -s).mean():.1f} %" for s in SEUILS))
            for s in SEUILS:
                top = autres[autres.rang == 1]
                print(f"  s={s} meilleur tireur (rang 1) : {100 * (top.d_part <= -s).mean():.1f} % de {len(top)} ; "
                      f"autres rangs : {100 * (autres[autres.rang > 1].d_part <= -s).mean():.1f} %")
            continue
        s = best[0]
        print(f"Seuil retenu (Youden maximal) : s = {s}")
        _h1_prevalence(rng, nb, s, pos, neg, autres)
        _h1_niveau(lab, autres, s)
        _h1_cible(rng, nb, s, neg, autres)
        _h1_redistribution(rng, nb, s, x, autres)


def _taux(a, s):
    return float((a.d_part <= -s).mean()) if len(a) else float("nan")


def symetrie(v, s):
    """Alertes basses et hautes autour de la médiane : (n bas, n haut) avec bas = Δ − méd <= −s, haut = Δ − méd >= s."""
    v = np.asarray(v, float)
    m = np.median(v)
    return int((v - m <= -s).sum()), int((v - m >= s).sum())


def _h1_symetrie(rng, nb, autres, neg, cls, pos):
    """Contrôle sans calibration : un focus Intense/Lock creuse la queue BASSE de Δpart ; sans focus, le bruit est à peu près
    symétrique autour de la médiane du rang (la régression vers la moyenne déplace la médiane, pas la forme). Light et la
    redistribution gonflent la queue HAUTE : l'excès bas − haut sous-estime les focus (prudent)."""
    print("\nContrôle par symétrie (sans calibration) : part des joueurs-matchs avec Δpart − médiane du rang <= −s (bas) et >= +s "
          "(haut) ; excès = bas − haut ; IC bootstrap par grappes de matchs :")
    print("| rang | s | n j-m | n matchs | médiane Δpart | bas | haut | excès (pts de %) | IC 95 % | verdict |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for nom, a in (("1", autres[autres.rang == 1]), ("2", autres[autres.rang == 2]), ("3+", autres[autres.rang >= 3]),
                   ("nos Normal (tous rangs)", neg)):
        v = a.d_part.to_numpy(float)
        med = float(np.median(v)) if len(v) else float("nan")
        nm = a.fixture_id.nunique()
        for s in (4, 6, 8):
            lo, hi = symetrie(v, s)
            e = (lo - hi) / max(len(v), 1)
            bts = []
            for _ in range(nb):
                w = poids_grappes(rng, a.fixture_id)
                mw = float(np.median(np.repeat(v, w.astype(int)))) if w.sum() else med
                bts.append(((w * (v - mw <= -s)).sum() - (w * (v - mw >= s)).sum()) / w.sum())
            iv = ic(bts)
            print(f"| {nom} | {s} | {len(v)} | {nm} | {f(med)} | {100 * lo / max(len(v), 1):.1f} % | {100 * hi / max(len(v), 1):.1f} % | "
                  f"{100 * e:+.1f} | {fi(tuple(100 * np.array(iv)), 1)} | {verdict(e, iv, nm)} |")
    s = 6
    t = autres[autres.rang <= 2].copy()
    t["med"] = t.groupby("rang").d_part.transform("median")
    t["bas"], t["haut"] = (t.d_part - t.med <= -s), (t.d_part - t.med >= s)
    e = t.groupby("adv_id").agg(n=("player_id", "size"), matchs=("fixture_id", "nunique"), bas=("bas", "sum"), haut=("haut", "sum"))
    e["p"] = [binom_sf(int(b), int(b + h), 0.5) if b + h else 1.0 for b, h in zip(e.bas, e.haut)]
    e = e.merge(cls, left_on="adv_id", right_on="team_id", how="left")
    sig = e[e.p < 0.05]
    print(f"Par équipe qui défend (2 meilleurs tireurs adverses, s = {s}, test du signe bas contre haut, unilatéral) : "
          f"{len(sig)} équipes sur {len(e)} avec p < 0,05 (attendu par hasard <= {0.05 * len(e):.1f}) ; matchs par équipe : "
          f"médiane {e.matchs.median():.0f} ; humaines (classement) : {int((e.is_human == True).sum())}/{len(e)}")  # noqa: E712
    for r in sig.sort_values("p").itertuples():
        al = t[(t.adv_id == r.team_id) & t.bas]
        print(f"  {r.equipe_def} : {r.bas} bas contre {r.haut} hauts sur {r.n} joueurs-matchs ({r.matchs} matchs), p = {r.p:.3f} "
              f"(Bonferroni sur {len(e)} équipes : {'oui' if r.p < 0.05 / len(e) else 'non'}) ; alertes basses : rang 1 = "
              f"{int((al.rang == 1).sum())}, rang 2 = {int((al.rang == 2).sum())} ; postes {al.position.value_counts().to_dict()} ; "
              f"Δpts/36 moyen {al.d_pts36.mean():+.1f}, Δréussite {al.d_fg.mean():+.1f}")
    if len(pos):
        m0 = float(np.median(neg.d_part)) if len(neg) else 0.0
        lo, hi = int((pos.d_part - m0 <= -s).sum()), int((pos.d_part - m0 >= s).sum())
        print(f"  calibration (nos Intense/Lock, même s, autour de la médiane de nos Normal) : bas {lo}/{len(pos)}, hauts {hi}/{len(pos)} "
              f"→ excès par joueur visé ≈ {(lo - hi) / len(pos):+.2f} (contre {(symetrie(neg.d_part, s)[0] - symetrie(neg.d_part, s)[1]) / max(len(neg), 1):+.2f} "
              "pour nos Normal) : borne haute de prévalence = borne haute de l'IC de l'excès ÷ (excès par joueur visé − excès des Normal)")
    g = t.groupby(["fixture_id", "adv_id"])
    tot_b, tot_h = int(e.bas.sum()), int(e.haut.sum())
    print(f"  toutes équipes : {tot_b} alertes basses contre {tot_h} hautes sur {int(e.n.sum())} joueurs-matchs (rangs 1-2) ; "
          f"excès {tot_b - tot_h} = {100 * (tot_b - tot_h) / max(int(e.n.sum()), 1):.1f} % des joueurs-matchs ; "
          f"matchs-équipes (défense) avec au moins une alerte basse : {int(g.bas.any().sum())} / {g.ngroups}, "
          f"avec au moins une haute : {int(g.haut.any().sum())}")


def _h1_prevalence(rng, nb, s, pos, neg, autres):
    print("\nPrévalence d'un focus Intense/Lock (correction de Rogan-Gladen : (alertes − FA) / (sensibilité − FA)) ; IC bootstrap "
          "par grappes (matchs étiquetés et matchs des autres rééchantillonnés séparément) :")
    print("| sous-ensemble | n j-m | n matchs | alertes | prévalence | IC 95 % |")
    print("|---|---|---|---|---|---|")
    for nom, sel in (("tous les joueurs", lambda z: z), ("meilleur tireur de l'équipe (rang 1)", lambda z: z[z.rang == 1]),
                     ("rangs 1-2", lambda z: z[z.rang <= 2]), ("rangs 3 et plus", lambda z: z[z.rang >= 3])):
        a, nn = sel(autres), sel(neg)
        r, se, fa = _taux(a, s), _taux(pos, s), _taux(nn, s)
        print(f"  ({nom} : FA mesurée sur nos Normal du même rang = {int((nn.d_part <= -s).sum())}/{len(nn)})")
        est = rogan_gladen(r, se, fa)
        bts = []
        for _ in range(nb):
            wa, wp, wn = poids_grappes(rng, a.fixture_id), poids_grappes(rng, pos.fixture_id), poids_grappes(rng, nn.fixture_id)
            fr = lambda df, w: float((w * (df.d_part <= -s)).sum() / w.sum()) if w.sum() else float("nan")  # noqa: E731
            bts.append(rogan_gladen(fr(a, wa), fr(pos, wp), fr(nn, wn)))
        print(f"| {nom} | {len(a)} | {a.fixture_id.nunique()} | {100 * r:.1f} % | {100 * est:.1f} % | {pc(ic(bts))} |")


def _h1_equipes(s, pos, neg, autres, cls):
    fa = _taux(neg, s)
    t = autres[autres.rang <= 2].groupby("adv_id").agg(n=("player_id", "size"), matchs=("fixture_id", "nunique"),
                                                       k=("d_part", lambda v: int((v <= -s).sum())))
    t["p"] = [binom_sf(int(k), int(n), fa) for k, n in zip(t.k, t.n)]
    t = t.merge(cls, left_on="adv_id", right_on="team_id", how="left")
    sig = t[t.p < 0.05]
    print(f"\nPar équipe qui défend (alertes sur les 2 meilleurs tireurs adverses ; test binomial unilatéral contre FA = {100 * fa:.1f} %) : "
          f"{len(sig)} équipes sur {len(t)} avec p < 0,05 (attendu par hasard : {0.05 * len(t):.1f}).")
    print(f"  équipes humaines : {int((sig.is_human == True).sum())} / {int((t.is_human == True).sum())} ; "  # noqa: E712
          f"non humaines : {int((sig.is_human == False).sum())} / {int((t.is_human == False).sum())}")  # noqa: E712
    for r in sig.sort_values("p").itertuples():
        print(f"  {r.equipe_def} : {r.k} alertes sur {r.n} ({r.matchs} matchs), p = {r.p:.3f}, humaine = {r.is_human}")
    m = autres[autres.rang <= 2].groupby(["fixture_id", "adv_id"]).d_part.apply(lambda v: bool((v <= -s).any()))
    print(f"  matchs-équipes avec au moins une alerte sur les 2 meilleurs tireurs : {int(m.sum())} / {len(m)} = {100 * m.mean():.1f} % "
          f"(attendu sans aucun focus ≈ {100 * (1 - (1 - fa) ** 2):.1f} %)")


def _h1_niveau(lab, autres, s):
    print("\nNiveau : Δpart moyen par niveau dans nos matchs, puis répartition des alertes des autres équipes :")
    moy = lab.groupby("niveau").d_part.agg(["mean", "count"])
    print(moy.to_string())
    if "Lock" in moy.index and "Intense" in moy.index and lab[lab.niveau == "Lock"].fixture_id.nunique() >= 8:
        cut = (moy.loc["Lock", "mean"] + moy.loc["Intense", "mean"]) / 2
        al = autres[autres.d_part <= -s]
        print(f"  coupure Intense/Lock = {cut:.2f} : Lock probable {int((al.d_part <= cut).sum())} / {len(al)}")
    else:
        nl = lab[lab.niveau == "Lock"].fixture_id.nunique()
        print(f"  niveau non identifiable : Lock connu sur {nl} matchs (< 8) ; Light : Δpart positif, confondu avec le bruit "
              "(une alerte ne vise que les baisses).")


def _h1_cible(rng, nb, s, neg, autres):
    fa = _taux(neg, s)
    al = autres[autres.d_part <= -s]
    print("\nSur quel joueur (alertes des autres équipes, par rang de part de tirs de référence et par poste) ; excès = alertes − FA × n :")
    print("| rang | n j-m | alertes | taux | excès |")
    print("|---|---|---|---|---|")
    for r in (1, 2, 3, 4, 5):
        a = autres[autres.rang == r] if r < 5 else autres[autres.rang >= 5]
        k = int((a.d_part <= -s).sum())
        print(f"| {r if r < 5 else '5+'} | {len(a)} | {k} | {100 * k / max(len(a), 1):.1f} % | {k - fa * len(a):+.1f} |")
    print("| poste | n j-m | alertes | taux |")
    print("|---|---|---|---|")
    for p in POSTES:
        a = autres[autres.position == p]
        print(f"| {p} | {len(a)} | {int((a.d_part <= -p_s(s)).sum())} | {100 * _taux(a, s):.1f} % |")
    print(f"Δpts/36 et Δréussite des alertes : {al.d_pts36.mean():+.2f} pts/36, {al.d_fg.mean():+.2f} pts de % (n = {len(al)})")


def p_s(s):
    return s


def _h1_redistribution(rng, nb, s, x, autres):
    """Quand le meilleur tireur (rang 1) est en alerte : Δpart des coéquipiers rangs 2, 3, 4+ ; comparé aux matchs sans alerte."""
    top = autres[autres.rang == 1][["fixture_id", "team_id", "d_part"]].rename(columns={"d_part": "d_top"})
    co = autres[autres.rang > 1].merge(top, on=["fixture_id", "team_id"])
    co["alerte"] = co.d_top <= -s
    print("\nRedistribution quand le meilleur tireur est en alerte (Δpart des coéquipiers, pts de % des tirs de l'équipe) ; "
          "IC bootstrap par grappes de matchs :")
    print("| coéquipier | n j-m (alerte) | n matchs | Δpart (alerte) | Δpart (sans alerte) | écart | IC 95 % | verdict |")
    print("|---|---|---|---|---|---|---|---|")
    for nom, a in (("rang 2", co[co.rang == 2]), ("rang 3", co[co.rang == 3]), ("rangs 4+", co[co.rang >= 4])):
        oui, non = a[a.alerte], a[~a.alerte]
        e = oui.d_part.mean() - non.d_part.mean()
        v, m = a.d_part.to_numpy(float), a.alerte.to_numpy()
        bts = []
        for _ in range(nb):
            w = poids_grappes(rng, a.fixture_id)
            if w[m].sum() and w[~m].sum():
                bts.append((w[m] * v[m]).sum() / w[m].sum() - (w[~m] * v[~m]).sum() / w[~m].sum())
        iv = ic(bts)
        print(f"| {nom} | {len(oui)} | {oui.fixture_id.nunique()} | {f(oui.d_part.mean())} | {f(non.d_part.mean())} | {f(e)} | "
              f"{fi(iv)} | {verdict(e, iv, oui.fixture_id.nunique())} |")


# ---------------------------------------------------------------- H2 : meilleurs joueurs par poste

def comp_txt(r):
    if r is None:
        return "inconnues"
    v = []
    for c in COMP:
        lo, hi = r.get(f"{c}_min"), r.get(f"{c}_max")
        if lo is None or lo != lo:
            v.append(f"{ABR[c]} ?")
        else:
            v.append(f"{ABR[c]} {float(lo):g}" if lo == hi else f"{ABR[c]} {int(lo)}-{int(hi)}")
    return " ".join(v)


def h2(d):
    jm = joueurs_match(d, ["v5 ligue"])
    jm = jm[jm.minutes > 0]
    pos = jm.groupby("player_id").position.agg(lambda s: s.value_counts().index[0])
    a = jm.groupby("player_id").agg(nom=("name", "first"), club=("team", "last"), team_id=("team_id", "last"),
                                     matchs=("fixture_id", "nunique"), minutes=("minutes", "sum"), ev=("eval", "sum"),
                                     pts=("pts", "sum"), fga=("fga", "sum"), fg3a=("fg3a", "sum"), ast=("ast", "sum"),
                                     reb=("reb", "sum"), pf=("pf", "sum"), fta=("fta", "sum"), moi=("is_mine", "max"))
    a["poste"] = pos
    a["eval_min"] = a.ev / a.minutes
    a["pts36"] = 36 * a.pts / a.minutes
    a["fga36"] = 36 * a.fga / a.minutes
    a["part3"] = 100 * a.fg3a / a.fga.replace(0, np.nan)
    a["ast36"] = 36 * a.ast / a.minutes
    a["reb36"] = 36 * a.reb / a.minutes
    a["pf36"] = 36 * a.pf / a.minutes
    a["min_match"] = a.minutes / a.matchs
    R = d["roster"].copy()
    if "roster_nous" in d:  # nos joueurs : valeurs exactes de gold.bv_roster_now (min = max)
        N = d["roster_nous"].copy()
        for c in COMP:
            N[f"{c}_min"] = N[f"{c}_max"] = N[c]
        R = pd.concat([R[~R.player_id.isin(N.player_id)], N[[c for c in N.columns if c not in COMP]]], ignore_index=True)
    for c in ["age", "height_cm"] + [f"{c}_{s}" for c in COMP for s in ("min", "max")]:
        R[c] = pd.to_numeric(R[c], errors="coerce")
    R = R.set_index("player_id")
    a = a.join(R[["age", "height_cm", "day"] + [f"{c}_{s}" for c in COMP for s in ("min", "max")]], how="left")
    q = a[(a.matchs >= H2_MATCHS) & (a.minutes >= H2_MIN)].copy()
    print(f"v5 ligue, matchs complets : {jm.fixture_id.nunique()} ; joueurs avec minutes : {len(a)} ; qualifiés (>= {H2_MATCHS} matchs "
          f"et >= {H2_MIN} min) : {len(q)} ; avec compétences en base (silver.bv_club_roster, dernière capture) : {int(q.age.notna().sum())}")
    print("Âge et compétences : dernière capture de silver.bv_club_roster (date en colonne « relevé ») ; « inconnues » = club jamais exporté.")
    for p in POSTES:
        x = q[q.poste == p].sort_values("eval_min", ascending=False)
        print(f"\n### {p} : {len(x)} qualifiés ; top 10 par éval/min")
        print("| rang | joueur | club | matchs | min/match | éval/min | pts/36 | rang pts/36 | âge | taille | compétences (relevé) |")
        print("|---|---|---|---|---|---|---|---|---|---|---|")
        rk = x.pts36.rank(ascending=False, method="min")
        for i, (pid, r) in enumerate(x.head(10).iterrows(), 1):
            print(f"| {i} | {r.nom}{' (nous)' if r.moi else ''} | {r.club} | {r.matchs} | {r.min_match:.1f} | {r.eval_min:.3f} | "
                  f"{r.pts36:.1f} | {int(rk[pid])} | {'' if r.age != r.age else int(r.age)} | "
                  f"{'' if r.height_cm != r.height_cm else int(r.height_cm)} | "
                  f"{comp_txt(r if r.age == r.age else None)}{'' if r.age != r.age else ' (' + str(r.day)[:10] + ')'} |")
        top = x[x.eval_min >= x.eval_min.quantile(0.9)]
        nous = x[x.moi]
        cols = ["eval_min", "pts36", "fga36", "part3", "ast36", "reb36", "pf36", "min_match", "age", "height_cm"]
        print(f"Profil médian des 10 % meilleurs ({len(top)} joueurs) contre nos joueurs à ce poste ({len(nous)}) :")
        print("| mesure | médiane top 10 % | " + " | ".join(f"{r.nom}" for _, r in nous.iterrows()) + " |")
        print("|---|---|" + "---|" * len(nous))
        for c in cols:
            print(f"| {c} | {top[c].median():.2f} | " + " | ".join("-" if r[c] != r[c] else f"{r[c]:.2f}" for _, r in nous.iterrows()) + " |")
        for c in COMP:
            mt = ((top[f"{c}_min"] + top[f"{c}_max"]) / 2).median()
            print(f"| {ABR[c]} (milieu de tranche ; connus {int(top[f'{c}_min'].notna().sum())}/{len(top)}) | {f(mt, 1, False)} | "
                  + " | ".join(f(((r[f'{c}_min'] + r[f'{c}_max']) / 2), 1, False) for _, r in nous.iterrows()) + " |")
        for pid, r in nous.iterrows():
            ri = int((x.eval_min > r.eval_min).sum()) + 1
            print(f"  {r.nom} : rang {ri}/{len(x)} en éval/min ({r.eval_min:.3f} ; écart au 10e {r.eval_min - x.eval_min.iloc[min(9, len(x) - 1)]:+.3f} ; "
                  f"à la médiane top 10 % {r.eval_min - top.eval_min.median():+.3f}) ; pts/36 rang {int(rk[pid])}")
    nq = a[a.moi & ~a.index.isin(q.index)]
    if len(nq):
        print("\nNos joueurs non qualifiés : " + ", ".join(f"{r.nom} ({r.poste}, {r.matchs} matchs, {r.minutes:.0f} min)" for _, r in nq.iterrows()))


# ---------------------------------------------------------------- H3 à H6 : réglages par joueur

SIGNATURES = {  # nom : (colonne, poids, réglage principal attendu)
    "part des tirs de l'équipe (%)": ("part", None, "offensive_focus_tier"),
    "part des tirs à 3 pts (%)": ("part3", "fga", "shot_tier"),
    "passes décisives /36": ("ast36", "minutes", "role_tier"),
    "tirs /36": ("fga36", "minutes", "role_tier"),
    "fautes /36": ("pf36", "minutes", "defense_tier"),
    "lancers francs tentés /36": ("fta36", "minutes", "defense_tier"),
}


def calibration_lignes(d):
    """Nos joueurs-matchs avec consignes connues (silver.bv_match_tactics.player_directives) et box du même match."""
    T = d["tactiques"]
    lig = []
    for r in T.itertuples():
        for p in _js(r.player_directives) or []:
            lig.append({"fixture_id": r.fixture_id, "player_id": str(p.get("player_id")),
                        **{t: p.get(t) for t in TIERS}})
    D = pd.DataFrame(lig)
    for t in TIERS:
        D[t] = pd.to_numeric(D[t], errors="coerce")
    gs = sorted(set(d["M"].groupe.dropna()))
    jm = joueurs_match(d, gs)
    jm = jm[jm.is_mine & (jm.minutes >= MIN_MATCH)]
    x = jm.merge(D, on=["fixture_id", "player_id"])
    x["part3"] = 100 * x.fg3a / x.fga.replace(0, np.nan)
    inc = d["M"].set_index("fixture_id").incertain
    x["incertain"] = x.fixture_id.map(inc).fillna(False).astype(bool)
    return x[~x.incertain]


def effets_intra(rng, nb, x, col, w):
    """β des 4 crans (effet fixe joueur, MCO pondérée), IC bootstrap par grappes de matchs. Rend {cran: (β, IC)}."""
    y = x.dropna(subset=[col] + list(TIERS)).copy()
    if w:
        y = y[y[w] > 0]
    var = [t for t in TIERS if y.groupby("player_id")[t].transform("std").fillna(0).sum() > 0]
    if len(y) < 10 or not var:
        return {}, y
    c = intra(y, col, var, "player_id")
    W = y[w].to_numpy(float) if w else None
    b = ols(c[var].to_numpy(), c[col].to_numpy(), W)
    bts = []
    for _ in range(nb):
        k = poids_grappes(rng, y.fixture_id)
        bts.append(ols(c[var].to_numpy(), c[col].to_numpy(), k * (W if W is not None else 1)))
    bts = np.array(bts)
    return {t: (b[i], ic(bts[:, i])) for i, t in enumerate(var)}, y


def bruit_ligue(d, groupe, col, w):
    """Écart-type ENTRE joueurs de même poste et de même force (tercile d'éval/min dans le poste), corrigé du bruit de match.
    Inclut la variation due aux réglages des autres : borne haute du bruit (conservateur)."""
    jm = joueurs_match(d, [groupe])
    jm = jm[(jm.minutes >= MIN_MATCH) & ~jm.is_mine].copy()
    jm["part3"] = 100 * jm.fg3a / jm.fga.replace(0, np.nan)
    pos = jm.groupby("player_id").position.agg(lambda s: s.value_counts().index[0])
    g = jm.dropna(subset=[col]).groupby("player_id")
    ww = (lambda s: s) if not w else None
    rows = []
    for pid, a in g:
        if len(a) < H2_MATCHS:
            continue
        wt = a[w].to_numpy(float) if w else np.ones(len(a))
        if wt.sum() <= 0:
            continue
        m = float((wt * a[col]).sum() / wt.sum())
        v = float(a[col].var(ddof=1)) if len(a) > 1 else np.nan
        rows.append({"player_id": pid, "y": m, "n": len(a), "vw": v, "ev": a["eval"].sum() / a.minutes.sum(), "poste": pos[pid],
                     "team_id": a.team_id.iloc[-1], "equipe": a.team.iloc[-1], "fga": a.fga.sum(), "fg3a": a.fg3a.sum(),
                     "pf": a.pf.sum(), "minutes": a.minutes.sum()})
    del ww
    J = pd.DataFrame(rows)
    if J.empty:
        return J, np.nan
    J["force"] = J.groupby("poste").ev.transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=False))
    J["cell_med"] = J.groupby(["poste", "force"]).y.transform("median")
    J["res"] = J.y - J.groupby(["poste", "force"]).y.transform("mean")
    tot = float(J.res.var(ddof=1))
    intra_v = float((J.vw / J.n).mean())
    s = math.sqrt(max(tot - intra_v, 1e-9))
    J["sig"] = np.sqrt(s ** 2 + J.vw.fillna(J.vw.median()) / J.n)
    return J, s


def h3(d, nb, graine):
    rng = np.random.default_rng(graine)
    print(f"graine = {graine} ; tirages = {nb} ; grappes = matchs ; minutes >= {MIN_MATCH} ; amicaux 29/11-04/12 exclus (version incertaine)")
    X = calibration_lignes(d)
    print("Calibration : nos joueurs-matchs avec consignes connues, par version (silver.bv_match_tactics.player_directives) :")
    print(X.groupby("groupe").agg(joueurs_matchs=("player_id", "size"), matchs=("fixture_id", "nunique"),
                                  joueurs=("player_id", "nunique")).to_string())
    print("\nVariation des crans (écart-type intra-joueur moyen) et corrélation entre crans (intra-joueur), par version :")
    for g, a in X.groupby("groupe"):
        c = intra(a, "pts", TIERS, "player_id")
        sd = {NOM_TIER[t]: round(float(c[t].std()), 2) for t in TIERS}
        cor = c[list(TIERS)].corr().round(2)
        print(f"  {g} : {sd} ; corr(focus offensif, rôle) = {cor.iloc[0, 1]}, corr(focus offensif, tir) = {cor.iloc[0, 2]}, "
              f"corr(rôle, tir) = {cor.iloc[1, 2]}")
    res = {}
    print("\nEffet d'un cran (MCO intra-joueur, les 4 crans ensemble) :")
    print("| version | signature | n j-m | n matchs | focus offensif | rôle | focus de tir | agressivité |")
    print("|---|---|---|---|---|---|---|---|")
    for g, a in X.groupby("groupe"):
        nm = a.fixture_id.nunique()
        for nom, (col, w, _) in SIGNATURES.items():
            eff, y = effets_intra(rng, nb, a, col, w)
            res[(g, nom)] = (eff, y.fixture_id.nunique() if len(y) else 0)
            cel = []
            for t in TIERS:
                if t not in eff:
                    cel.append("cran constant")
                else:
                    b, iv = eff[t]
                    v = verdict(b, iv, nm)
                    cel.append(f"{b:+.2f} {fi(iv)}" + ("" if v == "association présente" else " ind."))
            print(f"| {g} | {nom} | {len(y)} | {y.fixture_id.nunique() if len(y) else 0} | " + " | ".join(cel) + " |")
    # Inversion sur la ligue (v5 d'abord, v4 en réplication) avec la calibration de la MÊME version (amical + ligue de cette version)
    for g in LIGUE:
        v = g.split()[0]
        cal = [k for k in res if k[0].split()[0] == v]
        print(f"\n===== Inversion {g} (calibration : {sorted({k[0] for k in cal})}) =====")
        print("Hypothèses : le joueur médian de sa case (poste × tercile d'éval/min) est au cran par défaut 2 ; la signature mesurée "
              "en amical vaut en ligue pour la même version ; bruit = écart-type entre joueurs de la case (borne haute).")
        print("| réglage | signature | calibration | β par cran | IC | bruit σ entre joueurs | 4β / σ | joueurs | identifiables (P >= 0,8) | "
              "haut (P(cran >= 3) >= 0,8) | bas (P(cran <= 1) >= 0,8) |")
        print("|---|---|---|---|---|---|---|---|---|---|---|")
        for nom, (col, w, t) in SIGNATURES.items():
            cands = [(k, res[k]) for k in cal if k[1] == nom and t in res[k][0]]
            if not cands:
                print(f"| {NOM_TIER[t]} | {nom} | - | - | - | - | - | - | cran jamais varié | - | - |")
                continue
            k, (eff, nm) = max(cands, key=lambda kv: (verdict(kv[1][0][t][0], kv[1][0][t][1], kv[1][1]) == "association présente",
                                                     kv[1][1]))
            b, iv = eff[t]
            J, s = bruit_ligue(d, g, col, w)
            if J.empty:
                continue
            sig_ok = verdict(b, iv, nm) == "association présente"
            sm = float(J.sig.median())
            P = np.array([posterieur_crans(r.y, r.cell_med, b, r.sig) for r in J.itertuples()])
            ident = int((P.max(axis=1) >= 0.8).sum()) if sig_ok else 0
            haut = int((P[:, 3:].sum(axis=1) >= 0.8).sum()) if sig_ok else 0
            bas = int((P[:, :2].sum(axis=1) >= 0.8).sum()) if sig_ok else 0
            J[f"haut_{col}"], J[f"bas_{col}"] = P[:, 3:].sum(axis=1), P[:, :2].sum(axis=1)
            d.setdefault("inv", {})[(g, col)] = J
            print(f"| {NOM_TIER[t]} | {nom} | {k[0]} ({nm} matchs) | {b:+.2f} | {fi(iv)} | {s:.2f} entre joueurs, {sm:.2f} avec le bruit "
                  f"de match (médiane) | {4 * abs(b) / sm:.2f} | {len(J)} | "
                  f"{ident if sig_ok else 'β non établi'} | {haut if sig_ok else '-'} | {bas if sig_ok else '-'} |")
            if sig_ok:
                J["haut"], J["bas"] = J[f"haut_{col}"] >= 0.8, J[f"bas_{col}"] >= 0.8
                e = J.groupby("team_id").agg(equipe=("equipe", "first"), joueurs=("player_id", "size"), haut=("haut", "sum"),
                                             bas=("bas", "sum"))
                e = e[e.joueurs >= 5]
                tout = e[e.haut >= e.joueurs / 2]
                print(f"    équipes (>= 5 joueurs évalués) avec la moitié ou plus de joueurs « haut » : {len(tout)}/{len(e)} "
                      + "; ".join(f"{r.equipe} {r.haut}/{r.joueurs}" for r in tout.sort_values("haut", ascending=False).itertuples())
                      + f" ; joueurs « haut » par équipe : médiane {e.haut.median():.0f}, max {e.haut.max()}")
        _equipes_extremes(d, g)
    _agressivite_equipe(rng, nb, d, X)


def _equipes_extremes(d, g):
    jm = joueurs_match(d, [g])
    t = jm.groupby(["team_id", "fixture_id"]).agg(fga=("fga", "sum"), fg3a=("fg3a", "sum"), pf=("pf", "sum"), fta=("fta", "sum"),
                                                  equipe=("team", "first"), adv=("adv_id", "first")).reset_index()
    opp = t[["fixture_id", "team_id", "fta"]].rename(columns={"team_id": "adv", "fta": "fta_adv"})
    t = t.merge(opp, on=["fixture_id", "adv"])
    e = t.groupby("team_id").agg(equipe=("equipe", "first"), matchs=("fixture_id", "nunique"), fga=("fga", "sum"),
                                 fg3a=("fg3a", "sum"), pf=("pf", "mean"), fta_adv=("fta_adv", "mean"))
    e["part3"] = 100 * e.fg3a / e.fga
    print(f"\nÉquipes ({g}) : part des tirs à 3 pts — médiane {e.part3.median():.1f} %, 90e centile {e.part3.quantile(0.9):.1f} %, "
          f"max {e.part3.max():.1f} % ; équipes >= 45 % (près du plafond ~50 % du manuel [M§6.3]) : {int((e.part3 >= 45).sum())}/{len(e)}")
    for r in e.sort_values("part3", ascending=False).head(5).itertuples():
        print(f"  {r.equipe} : {r.part3:.1f} % de tirs à 3 ({r.fg3a:.0f}/{r.fga:.0f}, {r.matchs} matchs{' < 8 : indicatif' if r.matchs < 8 else ''})")
    print(f"Fautes par match — médiane {e.pf.median():.1f}, 90e centile {e.pf.quantile(0.9):.1f}, max {e.pf.max():.1f} :")
    for r in e.sort_values("pf", ascending=False).head(5).itertuples():
        print(f"  {r.equipe} : {r.pf:.1f} fautes par match ; lancers francs adverses {r.fta_adv:.1f} par match ({r.matchs} matchs)")
    d.setdefault("eq", {})[g] = e


def _agressivite_equipe(rng, nb, d, X):
    """Niveau équipe : fautes de l'équipe et lancers francs adverses contre le cran d'agressivité moyen de nos joueurs (pondéré
    par les minutes), par version ; puis, en ligue, association fautes de l'équipe → lancers francs de l'adversaire."""
    print("\nAgressivité, niveau équipe (nos matchs) : fautes de notre équipe et LF adverses par match contre le cran moyen pondéré "
          "par les minutes ; pente par cran, IC bootstrap par matchs :")
    jm = joueurs_match(d, sorted(set(d["M"].groupe.dropna())))
    adv = jm[~jm.is_mine].groupby("fixture_id").agg(fta_adv=("fta", "sum"))
    a = X.assign(dm=X.defense_tier * X.minutes).groupby(["groupe", "fixture_id"]).agg(dm=("dm", "sum"), m=("minutes", "sum"))
    a["cran"] = a.dm / a.m
    pf = jm[jm.is_mine].groupby("fixture_id").pf.sum()
    a = a.reset_index().merge(pf, left_on="fixture_id", right_index=True).merge(adv, left_on="fixture_id", right_index=True)
    print("| version | n matchs | crans observés | fautes : pente | IC | LF adverses : pente | IC | verdict (fautes) |")
    print("|---|---|---|---|---|---|---|---|")
    for g, b in a.groupby("groupe"):
        if b.cran.std() == 0 or len(b) < 3:
            print(f"| {g} | {len(b)} | {sorted(float(c) for c in b.cran.round(1).unique())} | cran constant | - | - | - | - |")
            continue
        out = []
        for col in ("pf", "fta_adv"):
            Xm = np.c_[np.ones(len(b)), b.cran]
            est = ols(Xm, b[col])[1]
            bts = [ols(Xm, b[col], rng.multinomial(len(b), np.ones(len(b)) / len(b)))[1] for _ in range(nb)]
            out.append((est, ic(bts)))
        print(f"| {g} | {len(b)} | {b.cran.min():.1f}-{b.cran.max():.1f} | {out[0][0]:+.2f} | {fi(out[0][1])} | {out[1][0]:+.2f} | "
              f"{fi(out[1][1])} | {verdict(out[0][0], out[0][1], len(b))} |")
    for g in LIGUE:
        x = joueurs_match(d, [g])
        t = x.groupby(["fixture_id", "team_id"]).agg(pf=("pf", "sum"), adv=("adv_id", "first")).reset_index()
        f2 = x.groupby(["fixture_id", "team_id"]).fta.sum().rename("fta_adv").reset_index().rename(columns={"team_id": "adv"})
        t = t.merge(f2, on=["fixture_id", "adv"])
        Xm = np.c_[np.ones(len(t)), t.pf]
        est = ols(Xm, t.fta_adv)[1]
        bts = [ols(Xm, t.fta_adv, poids_grappes(rng, t.fixture_id))[1] for _ in range(nb)]
        iv = ic(bts)
        print(f"{g} : +1 faute de l'équipe ↔ {est:+.2f} LF tentés par l'adversaire {fi(iv)} ({len(t)} équipes-matchs, "
              f"{t.fixture_id.nunique()} matchs) : {verdict(est, iv, t.fixture_id.nunique())}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    cmd, cache = sys.argv[1], Path(sys.argv[2])
    nb = int(sys.argv[3]) if len(sys.argv) > 3 else TIRAGES
    graine = int(sys.argv[4]) if len(sys.argv) > 4 else GRAINE
    if cmd == "lire":
        lecture(cache)
        return
    d = charger(cache)
    {"perimetre": lambda: perimetre(d), "h1": lambda: h1(d, nb, graine), "h2": lambda: h2(d),
     "h3": lambda: h3(d, nb, graine)}[cmd]()


if __name__ == "__main__":
    main()
