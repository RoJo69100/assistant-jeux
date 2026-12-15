"""Tous nos amicaux BasketVibe depuis le 24/10 : inventaire, comptage par expérience, premiers effets (15/12/2026). Lecture seule.

Match Engine, étape 1 (« c'est le 20e amical au moins que je fais avec des tests », 15/12) : où le travail est perdu.
  python -I pipelines/etudes/amicaux_tous.py lire <cache.pkl>         requêtes une à une (règle N46), mises en cache
  python -I pipelines/etudes/amicaux_tous.py inventaire <cache.pkl>   point 1 : une ligne par amical, totaux par raison
  python -I pipelines/etudes/amicaux_tous.py comptes <cache.pkl>      point 3 : n par expérience et version, avant et après
Sources : core.fixture (amicaux joués), silver.bv_matches, silver.bv_fixture_api (pages), silver.bv_match_player_stats (box),
silver.bv_match_tactics (réglages par joueur et cinq par quart), gold.bv_amical_reglage, gold.bv_saisie_joueurs (écran
sauvegardé), registre outputs/basketvibe/fait-*.md (balises [expérience=…]). Versions : groupe() (docs/attentes/moteur-versions.yaml).
Tests : pipelines/etudes/test_amicaux_tous.py.
"""
import datetime as dt
import json
import pickle
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent))
RACINE = ICI.parent.parent
BASE = RACINE / "outputs" / "basketvibe"
DEBUT_INV = "2026-10-24"
PAQUET = 20
DIM_NOMS = {"agress_cran": "agressivité", "tir_cran4_min": "tireurs au cran 4", "primary_quarts_min": "quarts avec un Primary"}


def _js(x):
    if x is None:
        return None
    return json.loads(x) if isinstance(x, str) else x


def _dicts(r):
    cols, rows = r
    return [dict(zip(cols, x)) if not isinstance(x, dict) else x for x in rows]


def _jour(v):
    return v if isinstance(v, dt.date) else dt.date.fromisoformat(str(v)[:10])


def _liste(ids):
    return ",".join(f"'{i}'" for i in ids)


def lire(executer) -> dict:
    """Toutes les lectures, l'une après l'autre ; rend un dict de listes de dicts (mis en cache par `lire <cache>`)."""
    d = {"requetes": 0}

    def q(sql):
        d["requetes"] += 1
        return _dicts(executer(sql))
    d["fixtures"] = q("select fixture_id::text as fixture_id, day::text as day, opponent, my_result, home from core.fixture "
                      f"where game = 'basketvibe' and competition_kind = 'amical' and played and day >= '{DEBUT_INV}' order by day")
    ids = [f["fixture_id"] for f in d["fixtures"]]
    d["matchs"] = q("select fixture_id::text as fixture_id, status, my_side, my_result from silver.bv_matches "
                    f"where competition = 'friendly' and match_day >= '{DEBUT_INV}'")
    d["parts"] = q("select fixture_id::text as fixture_id, string_agg(distinct part, ',') as parts from silver.bv_fixture_api "
                   f"where fixture_id in ({_liste(ids)}) group by fixture_id")
    d["box"] = []
    for i in range(0, len(ids), PAQUET):
        d["box"] += q("select fixture_id::text as fixture_id, period, player_id::text as player_id, name, team_side, is_mine, "
                      "\"min\" as minutes, pts, fgm, fga, fg3m, fg3a, ftm, fta, pf from silver.bv_match_player_stats "
                      f"where fixture_id in ({_liste(ids[i:i + PAQUET])})")
    d["tactiques"] = q("select x.fixture_id::text as fixture_id, x.player_directives, x.lineup_by_quarter, x.defensive_focus "
                       "from silver.bv_match_tactics x join silver.bv_my_team me on me.team_id = x.team_id "
                       f"where x.fixture_id in ({_liste(ids)})")
    d["reglage"] = q("select fixture_id::text as fixture_id, match_day::text as match_day, opponent, agress_uniforme, agress_cran, "
                     "agress_min, agress_max, primary_quarts, focus_off_max, tir_cran4_joueurs, zone from gold.bv_amical_reglage "
                     f"where match_day >= '{DEBUT_INV}'")
    d["ecrans"] = q("select fixture_id::text as fixture_id, bool_and(sauvegarde_match) as ok from gold.bv_saisie_joueurs "
                    "where kind = 'amical' group by fixture_id")
    return d


def _vrai(x):
    return str(x).lower() in ("true", "t", "1")


def agress_quarts(tac) -> list:
    """[« 22222 », …] : crans d'agressivité de nos cinq de Q1 à Q4 (lineup_by_quarter × player_directives), triés."""
    if not tac:
        return []
    dirs = {str(x["player_id"]): x for x in _js(tac["player_directives"]) or []}
    res = []
    for ids in (_js(tac["lineup_by_quarter"]) or [])[:4]:
        res.append("".join(sorted(str(dirs.get(str(i), {}).get("defense_tier", "?")) for i in ids or [])))
    return res


def texte_agress(qs: list) -> str:
    if not qs:
        return "inconnue"
    if len(set("".join(qs)) - {"?"}) == 1:
        return f"cran {''.join(qs)[0]} partout"
    return " ".join(f"Q{i + 1} {q}" for i, q in enumerate(qs))


def lignes(d: dict) -> list:
    """Un dict par amical joué (core.fixture), avec ce que la base contient et le réglage joué."""
    import etude_evenements_basketvibe as ev
    m = {x["fixture_id"]: x for x in d["matchs"]}
    parts = {x["fixture_id"]: set(str(x["parts"] or "").split(",")) for x in d["parts"]}
    tac = {x["fixture_id"]: x for x in d["tactiques"]}
    reg = {x["fixture_id"]: x for x in d["reglage"]}
    ecr = {x["fixture_id"]: _vrai(x["ok"]) for x in d["ecrans"]}
    box = {}
    for b in d["box"]:
        box.setdefault(b["fixture_id"], set()).add(int(b["period"]))
    res = []
    for f in d["fixtures"]:
        i = f["fixture_id"]
        p = parts.get(i, set())
        per = box.get(i, set())
        r = reg.get(i)
        res.append({
            "fixture_id": i, "jour": _jour(f["day"]), "opponent": f["opponent"], "resultat": f["my_result"],
            "statut": (m.get(i) or {}).get("status") or "absent de silver.bv_matches",
            "box": 0 in per, "quarts": len(per & {1, 2, 3, 4}), "pbp": "play-by-play" in p,
            "page": (m.get(i) or {}).get("status") == "finished" and "period-box" in p,
            "tactique": i in tac, "reglage": r, "agress_q": agress_quarts(tac.get(i)), "ecran": ecr.get(i),
            "groupe": ev.groupe("friendly", f["day"]), "incertain": ev.version_incertaine("friendly", f["day"]),
        })
    return res


# ---- Comptage actuel (avant la correction) : copie par match de aujourdhui.verifier ----------------------------------------

def statuts_actuels(experiences: dict, joues: list) -> dict:
    """{fixture_id: (id, niveau, statut)} : statut « compté », « non conforme : <dimension> », « pas ouverte : <id> non
    terminée », « doublon » ou « avant la fin de l'expérience précédente ». Même logique que aujourdhui.verifier (M3, M4,
    règle du 02/12), match par match ; le total « compté » par expérience doit égaler celui de verifier (contrôlé au lancement)."""
    import aujourdhui as auj
    res = {}
    if not experiences:
        return res
    lignes_j = sorted(({**r, "jour": _jour(r["match_day"])} for r in joues or []), key=lambda r: r["jour"])
    depuis, strict, ouverte, prec = experiences.get("debut"), False, True, None
    for e in experiences["file"]:
        faits = [f for f in experiences["faits"] if f["id"] == e["id"]]
        if not ouverte:
            for f in faits:
                r = _match_du_fait(f, lignes_j, auj)
                if r and r["fixture_id"] not in res:
                    res[r["fixture_id"]] = (e["id"], f["niveau"], f"pas ouverte : {prec} non terminée")
            continue
        ouverte, dates, vus = False, [], set()
        for f in faits:
            r = _match_du_fait(f, lignes_j, auj)
            quand = (f["cle"] or {}).get("date") or f["jour"]
            j = r["jour"] if r else quand
            if depuis and (j <= depuis if strict else j < depuis):
                if r and r["fixture_id"] not in res:
                    res[r["fixture_id"]] = (e["id"], f["niveau"], "avant le début ou la fin de l'expérience précédente")
                continue
            if r is None:
                continue
            if r["fixture_id"] in vus:
                continue  # même match déclaré plusieurs fois (lignes répétées du registre)
            vus.add(r["fixture_id"])
            regle = (e.get("joue") or {}).get(f["niveau"])
            if auj.conforme(regle, r):
                res[r["fixture_id"]] = (e["id"], f["niveau"], "compté")
                dates.append(r["jour"])
            else:
                dims = [DIM_NOMS.get(k, k) for k in regle or {} if not auj.conforme({k: regle[k]}, r)]
                res[r["fixture_id"]] = (e["id"], f["niveau"], "non conforme : " + ", ".join(dims))
        n = int(e.get("amicaux_vises") or 0)
        if len(dates) >= n:
            ouverte = True
            if n:
                depuis, strict = sorted(dates)[n - 1], True
        prec = e["id"]
    return res


def _match_du_fait(f, lignes_j, auj):
    c = f["cle"]
    if c:
        return next((r for r in lignes_j if auj.cle_match([c], r["opponent"], r["jour"])), None)
    return next((r for r in lignes_j if f["jour"] <= r["jour"] <= f["jour"] + dt.timedelta(days=1)), None)


def pourquoi_sans_balise(l: dict, deduit, conf: dict) -> str:
    """Pourquoi experiences_deduites.py (seul auteur des balises depuis le 18/11) n'a rien écrit pour cet amical."""
    import experiences_deduites as xd
    if l["ecran"] is not True:
        return "écran sauvegardé non contrôlé"
    if deduit:
        return f"déduit {deduit[0]}:{deduit[1]} mais non écrit"
    if len(xd.ecarts(xd.valeurs(l["reglage"]), conf["neutre"])) > 1:
        return "plus d'une dimension ≠ neutre"
    return "aucune expérience en cours pour ce réglage (file de la règle du 18/11)"


def raison(l: dict, statut, debut, sous_raison="") -> str:
    """UNE raison par amical non compté, dans cet ordre : avant `debut`, page absente, tactique absente, sans balise,
    réglage non conforme, autre. « oui » s'il est compté. `sous_raison` précise « sans balise »."""
    if statut and statut[2] == "compté":
        return "oui"
    if debut and l["jour"] < debut:
        return "avant debut"
    if not l["page"]:
        return "page absente"
    if not l["tactique"] or not l["reglage"]:
        return "tactique absente"
    if not statut:
        return "sans balise" + (f" ({sous_raison})" if sous_raison else "")
    if statut[2].startswith("non conforme"):
        return "réglage " + statut[2]
    return "autre : " + statut[2]


def deductions(ls: list, conf: dict, faits: list) -> dict:
    """{fixture_id: (id, niveau) ou None} : ce que déduit experiences_deduites.etiqueter (règle du 18/11) au jour du match,
    avec les comptes du registre tels qu'il les lit (toutes les lignes, répétitions comprises) jusqu'au jour du match."""
    import experiences_deduites as xd
    res = {}
    comptes = {}
    for l in sorted(ls, key=lambda x: x["jour"]):
        for f in faits:
            if f["jour"] < l["jour"] and not f.get("_vu"):
                comptes[f["id"]] = comptes.get(f["id"], 0) + 1
                f["_vu"] = True
        res[l["fixture_id"]] = xd.etiqueter(l["reglage"], conf["experiences"], conf["neutre"], comptes) if l["reglage"] else None
    for f in faits:
        f.pop("_vu", None)
    return res


def charger_conf():
    import yaml
    from aujourdhui_sources import FICHIER_EXPERIENCES
    return yaml.safe_load(FICHIER_EXPERIENCES.read_text(encoding="utf-8"))


def registre(jour):
    from aujourdhui_sources import lire_experiences
    return lire_experiences(BASE, jour)


def balises(experiences: dict, ls: list) -> dict:
    """{fixture_id: ['E1:A', …]} : balises du registre rattachées à chaque amical (clé, sinon jour du registre ou lendemain)."""
    import aujourdhui as auj
    lj = sorted(({"fixture_id": l["fixture_id"], "opponent": l["opponent"], "jour": l["jour"]} for l in ls), key=lambda r: r["jour"])
    res = {}
    for f in (experiences or {}).get("faits", []):
        r = _match_du_fait(f, lj, auj)
        if r:
            b = f"{f['id']}:{f['niveau']}"
            res.setdefault(r["fixture_id"], [])
            if b not in res[r["fixture_id"]]:
                res[r["fixture_id"]].append(b)
            res[r["fixture_id"] + "#n"] = res.get(r["fixture_id"] + "#n", 0) + 1
    return res


def inventaire(d: dict, jour: dt.date) -> str:
    import aujourdhui as auj
    ls = lignes(d)
    conf = charger_conf()
    ex = registre(jour)
    joues = [r for r in d["reglage"]]
    st = statuts_actuels(ex, joues)
    total_verifier = {k: v["verifies"] for k, v in auj.verifier(ex, joues).items()}
    total_ici = {}
    for e, _, s in st.values():
        if s == "compté":
            total_ici[e] = total_ici.get(e, 0) + 1
    assert all(total_ici.get(k, 0) == v for k, v in total_verifier.items()), (total_ici, total_verifier)
    ded = deductions(ls, conf, [dict(f) for f in ex["faits"]])
    bal = balises(ex, ls)
    debut = ex.get("debut")
    t = ["| date | adversaire | rés. | version | page (statut) | box | Q1-Q4 | pbp | tactique | agressivité par quart (nos cinq) "
         "| zone | tir cran 4 | quarts Primary | écran contrôlé | déduit (18/11) | balise | compté | raison |",
         "|" + "---|" * 18]
    totaux, sous = {}, {}
    for l in ls:
        r = l["reglage"] or {}
        s = st.get(l["fixture_id"])
        dd = ded.get(l["fixture_id"])
        rz = raison(l, s, debut, pourquoi_sans_balise(l, dd, conf) if l["reglage"] else "")
        cle = rz if not rz.startswith("réglage") else "réglage non conforme"
        cle = "autre" if cle.startswith("autre") else cle
        cle = "sans balise" if cle.startswith("sans balise") else cle
        totaux[cle] = totaux.get(cle, 0) + 1
        if cle == "sans balise":
            sous[rz] = sous.get(rz, 0) + 1
        b = bal.get(l["fixture_id"])
        nb = bal.get(l["fixture_id"] + "#n", 0)
        version = (l["groupe"] or "?") + (" (v6 ?)" if l["incertain"] else "")
        t.append("| " + " | ".join([
            f"{l['jour']:%d/%m}", str(l["opponent"]).replace("|", "/"), str(l["resultat"] or "?"), version,
            "oui" if l["page"] else f"non ({l['statut']})", "oui" if l["box"] else "non", f"{l['quarts']}/4",
            "oui" if l["pbp"] else "non", "oui" if l["tactique"] else "non", texte_agress(l["agress_q"]),
            str(r.get("zone") or "-"), str(r.get("tir_cran4_joueurs") if r else "-"), str(r.get("primary_quarts") if r else "-"),
            {True: "oui", False: "non", None: "-"}[l["ecran"]], f"{dd[0]}:{dd[1]}" if dd else "aucune",
            (", ".join(b) + (f" ({nb} lignes)" if nb > len(b) else "")) if b else "non",
            "oui" if rz == "oui" else "non", "—" if rz == "oui" else rz]) + " |")
    t += ["", "| raison | amicaux |", "|---|---|"] + [f"| {k} | {v} |" for k, v in sorted(totaux.items(), key=lambda x: -x[1])]
    t += [f"| **total** | **{len(ls)}** |", "", "| dont « sans balise » | amicaux |", "|---|---|"]
    t += [f"| {k[len('sans balise ('):-1]} | {v} |" for k, v in sorted(sous.items(), key=lambda x: -x[1])]
    t += ["",
          f"Contrôle : comptés par expérience ici {dict(sorted(total_ici.items()))} = aujourdhui.verifier "
          f"{dict(sorted((k, v) for k, v in total_verifier.items() if v))}. Requêtes : {d.get('requetes')}."]
    return "\n".join(t)


# ---- Point 4 : premiers effets (méthode de l'étude du 09/12 : bootstrap par match, graine 20261116, 2 000 tirages) -------------
# Associations, pas causes. Une version à la fois. Annoncé (signe attendu) : skill basketvibe-tactique, 03-consignes-par-joueur
# (agressivité : adversaire ~53 % aux tirs en soft, ~48 % en agressif ; tirs adverses avec faute 12 / 16,5 / 21 % ; focus de tir :
# jusqu'à ~2 tirs à 3 pour 1 à 2 ; Primary ~1/3 de tirs en plus qu'un Normal) et News 2026-10-27 (Rim : 2P% adverse −3 % ;
# Perimeter : 2P% adverse jusqu'à +5 %).
MIN_MATCHS = 8  # premier_essai_communs.verdict : moins de 8 matchs au niveau = indéterminé
Z = 1.96 + 0.84  # n requis : 95 %, puissance 80 % (premier_essai_communs.n_requis)


def par_match(d: dict) -> dict:
    """{fixture_id: {opp_fg, opp_2p, opp_ftr, agress_moy, ft}} depuis la box de période 0 et les consignes."""
    import numpy as np  # noqa: F401
    tac = {x["fixture_id"]: {str(p["player_id"]): p for p in _js(x["player_directives"]) or []} for x in d["tactiques"]}
    acc = {}
    for b in d["box"]:
        if int(b["period"]) != 0:
            continue
        a = acc.setdefault(b["fixture_id"], {"o": [0] * 5, "m": 0.0, "mt": 0.0, "ft": [0, 0]})
        a["ft"][0] += int(b["ftm"] or 0)
        a["ft"][1] += int(b["fta"] or 0)
        if _vrai(b["is_mine"]):
            p = tac.get(b["fixture_id"], {}).get(str(b["player_id"]))
            mn = float(b["minutes"] or 0)
            if p is not None and p.get("defense_tier") is not None and mn > 0:
                a["m"] += mn
                a["mt"] += mn * int(p["defense_tier"])
        else:
            for k, c in enumerate(("fgm", "fga", "fg3m", "fg3a", "fta")):
                a["o"][k] += int(b[c] or 0)
    res = {}
    for i, a in acc.items():
        fgm, fga, f3m, f3a, fta = a["o"]
        res[i] = {"opp_fg": 100 * fgm / fga if fga else None, "opp_2p": 100 * (fgm - f3m) / (fga - f3a) if fga > f3a else None,
                  "opp_ftr": 100 * fta / fga if fga else None, "agress_moy": a["mt"] / a["m"] if a["m"] else None,
                  "ft": 100 * a["ft"][0] / a["ft"][1] if a["ft"][1] else None}
    return res


def ols(y, X):
    import numpy as np
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    return b


def ajuster(y, X, grappes, j, nb, graine):
    """Coefficient j de y ~ X (MCO) et IC 95 % par bootstrap des grappes (matchs) ; erreur type = celle du bootstrap, ou MCO si
    moins de la moitié des tirages est estimable (colonne sans variation dans le tirage)."""
    import numpy as np
    y, X = np.asarray(y, float), np.asarray(X, float)
    est = float(ols(y, X)[j])
    ids = sorted(set(grappes))
    pos = {g: np.flatnonzero(np.asarray(grappes) == g) for g in ids}
    rng = np.random.default_rng(graine)
    bts = []
    for _ in range(nb):
        tir = rng.choice(len(ids), len(ids), replace=True)
        rows = np.concatenate([pos[ids[t]] for t in tir])
        Xb = X[rows]
        if np.linalg.matrix_rank(Xb) < X.shape[1]:
            continue
        bts.append(float(ols(y[rows], Xb)[j]))
    if len(bts) >= nb / 2:
        ic = (float(np.percentile(bts, 2.5)), float(np.percentile(bts, 97.5)))
        se = (ic[1] - ic[0]) / (2 * 1.96)
    else:
        r = y - X @ ols(y, X)
        dl = max(len(y) - X.shape[1], 1)
        cov = (r @ r / dl) * np.linalg.pinv(X.T @ X)
        se = float(np.sqrt(max(cov[j, j], 0)))
        ic = None
    return est, ic, se, len(bts)


def statut(est, ic, n_min, signe) -> str:
    """confirmé / infirmé / indéterminé, contre le signe annoncé ; < 8 matchs au plus petit niveau : indéterminé."""
    if n_min < MIN_MATCHS or ic is None:
        return "indéterminé"
    if ic[0] > 0 or ic[1] < 0:
        return "confirmé" if (est > 0) == (signe > 0) else "infirmé"
    return "indéterminé"


PLAFOND_N = 1000  # au-delà : l'effet observé est trop proche de zéro pour qu'un n raisonnable tranche


def n_requis(n, est, se):
    """Matchs (grappes, les deux niveaux ensemble) pour qu'un effet de la taille observée sorte de zéro, l'erreur type allant en
    1/racine(n) ; jamais moins de 2 × 8 (8 matchs par niveau, premier_essai_communs.verdict)."""
    if not se or est == 0 or est != est:
        return None
    return max(int(-(-n * (Z * se / abs(est)) ** 2 // 1)), 2 * MIN_MATCHS)


def _fmt(x, d=1):
    return "-" if x is None or x != x else f"{x:+.{d}f}".replace(".", ",")


def _ic(ic, d=1):
    return "pas d'IC" if ic is None else f"[{_fmt(ic[0], d)} ; {_fmt(ic[1], d)}]"


def contraste(lignes_m: list, y: str, niveau: str, ref: str, autres: list, nb: int, graine: int, signe: int) -> dict:
    """Écart niveau − référence de y (mesure par match), avec les dimensions `autres` en covariables (indicatrices ou continues)."""
    rows = [l for l in lignes_m if l["niv"] in (niveau, ref) and l.get(y) is not None]
    n_niv, n_ref = sum(l["niv"] == niveau for l in rows), sum(l["niv"] == ref for l in rows)
    if not n_niv or not n_ref:
        return {"n": (n_niv, n_ref), "est": None}
    cols = [[1.0] * len(rows), [1.0 if l["niv"] == niveau else 0.0 for l in rows]]
    for c in autres:
        vals = [l.get(c) for l in rows]
        if isinstance(vals[0], str):
            for v in sorted(set(vals))[1:]:
                col = [1.0 if x == v else 0.0 for x in vals]
                if 0 < sum(col) < len(col):
                    cols.append(col)
        elif len(set(vals)) > 1:
            cols.append([float(x) for x in vals])
    X = list(map(list, zip(*cols)))
    if min(n_niv, n_ref) < 2:
        return {"n": (n_niv, n_ref), "est": float(ols([l[y] for l in rows], X)[1]), "ic": None, "se": None,
                "statut": "indéterminé", "n_requis": None, "seul": True}
    est, ic, se, ok = ajuster([l[y] for l in rows], X, [l["fixture_id"] for l in rows], 1, nb, graine)
    st = statut(est, ic, min(n_niv, n_ref), signe)
    return {"n": (n_niv, n_ref), "est": est, "ic": ic, "se": se, "statut": st, "tirages": ok,
            "n_requis": n_requis(len({l['fixture_id'] for l in rows}), est, se) if st == "indéterminé" else None,
            "covariables": len(cols) - 2}


def joueurs_matchs(d: dict) -> list:
    """Nos joueurs par match (période 0, ≥ 10 min) et par quart (minutes > 0), avec leurs crans de tir et de focus offensif."""
    tac = {x["fixture_id"]: {str(p["player_id"]): p for p in _js(x["player_directives"]) or []} for x in d["tactiques"]}
    res = []
    for b in d["box"]:
        if not _vrai(b["is_mine"]):
            continue
        p = tac.get(b["fixture_id"], {}).get(str(b["player_id"]))
        mn = float(b["minutes"] or 0)
        if p is None or mn <= 0:
            continue
        res.append({"fixture_id": b["fixture_id"], "period": int(b["period"]), "player_id": str(b["player_id"]), "min": mn,
                    "fga": int(b["fga"] or 0), "fg3a": int(b["fg3a"] or 0), "tir": p.get("shot_tier"),
                    "focus": p.get("offensive_focus_tier")})
    return res


def contraste_joueur(rows: list, y: str, x_niv, x_ref, cle: str, nb: int, graine: int, signe: int) -> dict:
    """Écart au sein d'un même joueur (effet fixe joueur) entre cran `x_niv` et `x_ref` de `cle` ; bootstrap par match."""
    rows = [r for r in rows if r[cle] in (x_niv, x_ref) and r.get(y) is not None]
    joueurs = sorted({r["player_id"] for r in rows if r[cle] == x_niv} & {r["player_id"] for r in rows if r[cle] == x_ref})
    rows = [r for r in rows if r["player_id"] in joueurs]
    m_niv = len({r["fixture_id"] for r in rows if r[cle] == x_niv})
    m_ref = len({r["fixture_id"] for r in rows if r[cle] == x_ref})
    if not joueurs or not m_niv:
        return {"n": (m_niv, m_ref), "est": None, "unites": 0, "joueurs": 0}
    X = [[1.0 if r[cle] == x_niv else 0.0] + [1.0 if r["player_id"] == j else 0.0 for j in joueurs] for r in rows]
    if min(m_niv, m_ref) < 2:
        return {"n": (m_niv, m_ref), "est": float(ols([r[y] for r in rows], X)[0]), "ic": None, "se": None, "statut": "indéterminé",
                "n_requis": None, "seul": True, "unites": len(rows), "joueurs": len(joueurs)}
    est, ic, se, ok = ajuster([r[y] for r in rows], X, [r["fixture_id"] for r in rows], 0, nb, graine)
    st = statut(est, ic, min(m_niv, m_ref), signe)
    return {"n": (m_niv, m_ref), "est": est, "ic": ic, "se": se, "statut": st, "unites": len(rows), "joueurs": len(joueurs),
            "n_requis": n_requis(len({r['fixture_id'] for r in rows}), est, se) if st == "indéterminé" else None}


def effets(d: dict, nb: int = 2000, graine: int = 20261116) -> str:
    import experiences_deduites as xd
    conf = charger_conf()
    pm = par_match(d)
    lignes_c = xd.compter(d["reglage"], conf)
    reg = {x["fixture_id"]: x for x in d["reglage"]}
    vers = [v for v in ("v4 amical", "v5 amical", xd.INCERTAIN, "v6 amical") if any(l["version"] == v for l in lignes_c)]

    def base(exp, v):
        out = []
        for l in lignes_c:
            niv = next((n for i, n in l["comptes"] if i == exp), None)
            if l["version"] == v and niv is not None and l["fixture_id"] in pm:
                out.append({"fixture_id": l["fixture_id"], "niv": niv, "zone": reg[l["fixture_id"]]["zone"], **pm[l["fixture_id"]]})
        return out

    def ligne(titre, v, r, unite="matchs"):
        if r.get("est") is None:
            return f"| {titre} | {v} | {r['n'][0]} / {r['n'][1]} | - | - | indéterminé : un niveau sans match |"
        if r.get("seul"):
            req = " : un niveau n'a qu'un match, variance non estimable ; il en faut au moins 8 par niveau"
        elif r.get("n_requis") and r["n_requis"] > PLAFOND_N:
            req = f" : n = {sum(r['n'])}, il en faut plus de {PLAFOND_N} (effet observé proche de zéro)"
        elif r.get("n_requis"):
            req = f" : n = {sum(r['n'])}, il en faut ≈ {r['n_requis']} (8 par niveau au moins)"
        else:
            req = ""
        return (f"| {titre} | {v} | {r['n'][0]} / {r['n'][1]} {unite} | {_fmt(r['est'])} | {_ic(r['ic'])} | {r['statut']}{req} |")

    entete = ["| mesure (niveau − référence) | version | n niveau / référence | estimé | IC 95 % | statut |", "|---|---|---|---|---|---|"]
    out = []
    # E1 : réussite adverse (%) et lancers francs adverses pour 100 tirs, cran 4 et cran 0 contre cran 2, à zone égale
    t = list(entete)
    for v in vers:
        b = base("E1", v)
        for niv, sg_fg in (("B", -1), ("cran 0", +1)):
            t.append(ligne(f"E1 réussite adverse (pts de %), {niv} − A, à zone égale", v, contraste(b, "opp_fg", niv, "A", ["zone"], nb, graine, sg_fg)))
            t.append(ligne(f"E1 lancers francs adverses / 100 tirs, {niv} − A, à zone égale", v,
                           contraste(b, "opp_ftr", niv, "A", ["zone"], nb, graine, -sg_fg)))
    out.append(("E1", t))
    # E5 : réussite adverse à 2 points (%), Middle et Rim contre Perimeter, agressivité moyenne (minutes) en covariable
    t = list(entete)
    for v in vers:
        b = base("E5", v)
        for niv in ("B", "C"):
            t.append(ligne(f"E5 réussite adverse à 2 pts (pts de %), {niv} − A, à agressivité moyenne égale", v,
                           contraste(b, "opp_2p", niv, "A", ["agress_moy"], nb, graine, -1)))
    out.append(("E5", t))
    # E2 : tirs à 3 points des tireurs au cran 4 contre les mêmes joueurs au cran 2 (joueur-match, ≥ 10 min)
    jm = joueurs_matchs(d)
    ver_m = {l["fixture_id"]: l["version"] for l in lignes_c}
    t = list(entete)
    for v in vers:
        rows = [dict(r, p36=36 * r["fg3a"] / r["min"], part=100 * r["fg3a"] / r["fga"] if r["fga"] else None)
                for r in jm if r["period"] == 0 and r["min"] >= 10 and ver_m.get(r["fixture_id"]) == v]
        for y, nom in (("p36", "tirs à 3 pts / 36 min"), ("part", "part des tirs à 3 pts (pts de %)")):
            r = contraste_joueur(rows, y, 4, 2, "tir", nb, graine, +1)
            t.append(ligne(f"E2 {nom}, même joueur, cran 4 − cran 2 ({r.get('joueurs', 0)} joueurs, {r.get('unites', 0)} joueurs-matchs)", v, r))
    out.append(("E2", t))
    # E3 : tirs du joueur Primary (cran 4) par quart joué, contre le même joueur au focus Normal (cran 2)
    t = list(entete)
    for v in vers:
        rows = [dict(r, t12=12 * r["fga"] / r["min"]) for r in jm if 1 <= r["period"] <= 4 and ver_m.get(r["fixture_id"]) == v]
        r = contraste_joueur(rows, "t12", 4, 2, "focus", nb, graine, +1)
        t.append(ligne(f"E3 tirs / 12 min dans le quart, même joueur, Primary − Normal ({r.get('joueurs', 0)} joueurs, "
                       f"{r.get('unites', 0)} joueurs-quarts)", v, r))
    out.append(("E3", t))
    # Indice de version (non une preuve) : réussite aux lancers francs, les deux équipes (le v6 baisse la part fixe, News 05/12)
    ft = []
    for v in vers:
        xs = [pm[l["fixture_id"]]["ft"] for l in lignes_c if l["version"] == v and l["fixture_id"] in pm and pm[l["fixture_id"]]["ft"]]
        if xs:
            ft.append(f"{v} : {sum(xs) / len(xs):.1f} % ({len(xs)} matchs)".replace(".", ","))
    texte = []
    for e, t in out:
        texte += [f"### {e}", ""] + t + [""]
    texte += ["Lancers francs réussis, moyenne par match, deux équipes (indice de version, pas une preuve) : " + " ; ".join(ft), "",
              f"Graine {graine}, {nb} tirages, grappes = matchs."]
    return "\n".join(texte)


def comptes(d: dict, jour: dt.date) -> str:
    """Point 3 : n par expérience et par version, avant (aujourdhui.verifier) et après (experiences_deduites.compter)."""
    import aujourdhui as auj
    import experiences_deduites as xd
    conf = charger_conf()
    avant = {k: v["verifies"] for k, v in auj.verifier(registre(jour), d["reglage"]).items()}
    lignes_c = xd.compter(d["reglage"], conf)
    eff = xd.effectifs(lignes_c)
    vers = [v for v in ("v4 amical", "v5 amical", xd.INCERTAIN, "v6 amical") if any(l["version"] == v for l in lignes_c)]
    t = ["| expérience | avant (compté, toutes versions) | " + " | ".join(f"après : {v}" for v in vers) + " | après : total |",
         "|---|---|" + "---|" * (len(vers) + 1)]
    for e in conf["experiences"]:
        cel = []
        for v in vers:
            p = eff.get(e["id"], {}).get(v, {})
            cel.append(", ".join(f"{n} {k}" for n, k in sorted(p.items())) or "0")
        tot = sum(sum(p.values()) for p in eff.get(e["id"], {}).values())
        t.append(f"| {e['id']} | {avant.get(e['id'], 0)} | " + " | ".join(cel) + f" | {tot} |")
    return "\n".join(t)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    cmd, cache = sys.argv[1], Path(sys.argv[2])
    if cmd == "lire":
        import sql
        d = lire(sql.executer)
        cache.write_bytes(pickle.dumps(d))
        print(f"{len(d['fixtures'])} amicaux joués ; {d['requetes']} requêtes ; cache {cache}")
        return 0
    d = pickle.loads(cache.read_bytes())
    jour = dt.date.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 and "-" in sys.argv[3] else dt.date.today()
    if cmd == "inventaire":
        print(inventaire(d, jour))
        return 0
    if cmd == "comptes":
        print(comptes(d, jour))
        return 0
    if cmd == "effets":
        nb = int(sys.argv[3]) if len(sys.argv) > 3 else 2000
        graine = int(sys.argv[4]) if len(sys.argv) > 4 else 20261116
        print(effets(d, nb, graine))
        return 0
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main())
