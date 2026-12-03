"""Rapport d'après-match BasketVibe généré par le code (étape 1d-i, 03/12/2026) : l'agent match n'écrit plus de chiffres.

  python -I pipelines/rapport_match_basketvibe.py <jour AAAA-MM-JJ> <adversaire ou clé>   [--sortie chemin.md] [--figer f.json]
  python -I pipelines/rapport_match_basketvibe.py --donnees f.json (données figées)        [--sortie chemin.md]

- Même architecture que fiche_ligue_basketvibe.py : lire_donnees() seule lecture de la base (et du journal learnings.md),
  generer() pure, fixtures figées (pipelines/jeu_essai/rapport_match/), codes retour 0 rapport, 1 impossible, 2 données illisibles.
- Règles : docs/attentes/jeux/basketvibe.yaml, bloc `rapport_match` (facteurs, classement des joueurs, pistes, critères des conseils).
- Sections (modèles : briefs J12 et J13 du 30/11) : résultat et marge ; facteurs contre les moyennes de nos victoires et défaites
  (gold.bv_match_factors_by_result) ; marges par quart ; meilleurs et plus faibles joueurs ; joueurs au-delà de 36 min ; focus
  adverse (calcul de gold.bv_match_opp_focus) ; contrôle des conseils ; pistes (règles du YAML seulement) ; tableau des joueurs.
Sortie : outputs/basketvibe/briefs/<jour du match>-match-<clé>.md. Défaite : l'agent analyste continue sur ce fichier.
"""
import datetime as dt
import json
import operator
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_amical_basketvibe as fa  # noqa: E402  (clé de match, dates)

RACINE = fa.RACINE
BASE = fa.BASE
CONFIG = RACINE / "docs" / "attentes" / "jeux" / "basketvibe.yaml"
IMPOSSIBLE, ILLISIBLE = 1, 2
OPS = {"=": operator.eq, ">=": operator.ge, "<=": operator.le, ">": operator.gt, "<": operator.lt}
GENRE = {"league": "ligue", "cup": "coupe"}


def charger_config(chemin=CONFIG) -> dict:
    import yaml
    y = yaml.safe_load(Path(chemin).read_text(encoding="utf-8"))
    return y["rapport_match"]


# ---- Outils de rendu ---------------------------------------------------------------------------------------------------------

def nb(x, d=1) -> str:
    """Nombre au format français (virgule), d décimales ; None → « inconnu »."""
    if x is None:
        return "inconnu"
    v = round(float(x), d)
    s = f"{v:.{d}f}" if d else f"{int(round(v))}"
    return s.replace(".", ",").replace("-", "−")


def signe(x, d=0) -> str:
    return ("+" if float(x) > 0 else "") + nb(x, d)


def court(nom: str) -> str:
    return fa.nom_court(nom)


# ---- Journal des conseils (learnings.md) ------------------------------------------------------------------------------------

def lire_conseils(texte: str) -> list:
    """Lignes « | C-nnn | date | conseil | critère | statut | effet | » de la section « ## Conseils »."""
    res, dedans = [], False
    for l in texte.splitlines():
        if l.startswith("## "):
            dedans = l.strip() == "## Conseils"
        if dedans and re.match(r"^\| C-\d+", l):
            c = [x.strip() for x in l.strip().strip("|").split("|")]
            if len(c) >= 6:
                res.append({"id": c[0], "date": c[1], "conseil": c[2], "critere": c[3], "statut": c[4], "effet": c[5]})
    return res


def lie_au_match(c: dict, m: dict, cfg: dict) -> bool:
    """Conseil lié au match : entrée `criteres` du YAML pour ce match, ou critère qui cite « (J<n>) », « ligue <jour> »,
    « league, <jour> » (ligue) ou « coupe <jour> », « cup, <jour> » (coupe)."""
    y = (cfg.get("criteres") or {}).get(c["id"])
    if y and match_vise(y["match"], m):
        return True
    t, j = c["critere"], m["match_day"]
    if m["competition"] == "league":
        return (m.get("round_number") is not None and f"(J{m['round_number']})" in t) or f"ligue {j}" in t or f"league, {j}" in t
    return f"coupe {j}" in t or f"cup, {j}" in t


def match_vise(v: dict, m: dict) -> bool:
    if GENRE.get(m["competition"]) != v.get("competition"):
        return False
    if v.get("journee") is not None:
        return m.get("round_number") == v["journee"]
    return str(v.get("jour")) == m["match_day"]


def deja_juge(c: dict) -> bool:
    statut = c["statut"].replace("*", "").strip().lower()
    return not statut.startswith("ouvert") or c["effet"].strip() not in ("", "—", "-")


# ---- Contrôle machine d'un critère ------------------------------------------------------------------------------------------

def minutes_de(donnees: dict, nom: str):
    j = next((j for j in donnees["joueurs"] if j["name"] == nom or j["name"].endswith(" " + nom)), None)
    return 0.0 if j is None else float(j["min"] or 0)  # absent de la feuille = 0 min


def valeur_controle(k: dict, donnees: dict):
    """(valeur mesurée, libellé) ; valeur None = donnée manquante."""
    q = donnees["match"]["quarter_margins"] or []
    if k["quoi"] == "minutes":
        return minutes_de(donnees, k["joueur"]), f"{k['joueur']} min"
    if k["quoi"] == "over_36":
        return sum(1 for j in donnees["joueurs"] if j.get("over_36")), "joueurs au-delà de 36 min"
    if k["quoi"] == "quart":
        return (q[k["quart"] - 1] if len(q) >= k["quart"] else None), f"marge Q{k['quart']}"
    if k["quoi"] == "somme_quarts":
        ok = all(len(q) >= i for i in k["quarts"])
        return (sum(q[i - 1] for i in k["quarts"]) if ok else None), "marge " + " + ".join(f"Q{i}" for i in k["quarts"])
    if k["quoi"] in ("focus", "points_adverse"):
        a = next((a for a in donnees["adverses"] if a["name"] == k["joueur"] or a["name"].endswith(" " + k["joueur"])), None)
        if a is None:
            return None, k["joueur"]
        return (a["our_focus"], f"focus sur {k['joueur']}") if k["quoi"] == "focus" else (a["pts"], f"points de {k['joueur']}")
    return None, f"contrôle inconnu « {k['quoi']} »"


def evaluer(k: dict, donnees: dict) -> tuple:
    """(tient : True / False / None, texte)."""
    v, lib = valeur_controle(k, donnees)
    op, cible = k.get("op", "="), k["valeur"]
    o = {">=": "≥", "<=": "≤"}.get(op, op)
    if v is None:
        return None, f"{lib} : donnée manquante (attendu {o} {cible})"
    tient = OPS[op](v, cible) if not isinstance(v, str) else v == cible
    vt = v if isinstance(v, str) else nb(v, 0 if float(v) == int(float(v)) else 1)
    return tient, f"{lib} = {vt} (attendu {o} {nb(cible, 0) if not isinstance(cible, str) else cible}) : {'oui' if tient else 'non'}"


def controle_conseil(c: dict, donnees: dict, cfg: dict) -> list:
    """Lignes de rendu d'un conseil lié au match."""
    if deja_juge(c):
        return [f"- **{c['id']}** : déjà jugé, repris tel quel. Statut : {c['statut']} Effet : {c['effet']}"]
    y = (cfg.get("criteres") or {}).get(c["id"])
    if not y or not match_vise(y["match"], donnees["match"]):
        return [f"- **{c['id']}** : ouvert — critère à écrire (aucun critère lisible par machine dans `rapport_match.criteres`)."]
    res = [evaluer(k, donnees) for k in y["controles"]]
    faux = [evaluer(k, donnees) for k in y.get("faux_si") or []]
    verdict = "non testé" if any(t is None for t, _ in res) else "conforme" if all(t for t, _ in res) else "non conforme"
    L = [f"- **{c['id']}** : **{verdict}** (critère `rapport_match.criteres`)."]
    L += [f"  - {txt}" for _, txt in res]
    L += [f"  - « faux si » : {txt}" + (" → **clause déclenchée**" if t else "") for t, txt in faux]
    return L


# ---- Calculs ------------------------------------------------------------------------------------------------------------------

def facteurs(donnees: dict, cfg: dict) -> tuple:
    """(lignes du tableau [nom, nous, adv, diff, moy V, moy D, écart], facteur principal ou None)."""
    m, F = donnees["match"], donnees["facteurs"]
    res = m["my_result"]
    lignes, cands = [], []
    for f in cfg["facteurs"]:
        k, s = f["cle"], f["sens"]
        nous, adv = m.get(k), m.get("opp_" + k)
        if nous is None or adv is None:
            lignes.append([f["nom"], nous, adv, None, None, None, None])
            continue
        d = s * (float(nous) - float(adv))
        moy = {r: (F[r][k], F[r]["opp_" + k]) if F.get(r) else (None, None) for r in ("W", "L")}
        ref = moy.get(res, (None, None))
        e = None if ref[0] is None else round(d - s * (float(ref[0]) - float(ref[1])), 1)
        lignes.append([f["nom"], nous, adv, d, moy["W"], moy["L"], e])
        if e is not None:
            cands.append((e, f["nom"]))
    if not cands:
        return lignes, None
    princ = max(cands) if res == "W" else min(cands)
    return lignes, princ


def quart_decisif(q: list, res: str):
    if not q:
        return None
    i = max(range(len(q)), key=lambda i: q[i]) if res == "W" else min(range(len(q)), key=lambda i: q[i])
    return i, q[i]


def classement(donnees: dict, cfg: dict) -> tuple:
    J = cfg["joueurs"]
    js = [j for j in donnees["joueurs"] if float(j["min"] or 0) >= J["minutes_min_classement"]]
    epm = lambda j: float(j["eval"] or 0) / float(j["min"])  # noqa: E731
    tri = sorted(js, key=lambda j: (-epm(j), court(j["name"])))
    return tri[:J["meilleurs"]], list(reversed(tri))[:J["plus_faibles"]], epm


def pistes(donnees: dict, cfg: dict) -> list:
    """Pistes produites par les règles du YAML, dans l'ordre, au plus pistes_max : [(texte, n, source)]."""
    res = []
    for r in cfg["pistes"]:
        if r["id"] == "au_dela_36":
            for j in donnees["joueurs"]:
                if float(j["min"] or 0) > cfg["minutes_max"]["valeur"]:
                    res.append((r["texte"].format(joueur=court(j["name"]), min=nb(j["min"], 0)), r["n"], r["source"]))
        elif r["id"] == "light_gros_volume":
            parts = sorted((a for a in donnees["adverses"] if a.get("shot_share") is not None), key=lambda a: -float(a["shot_share"]))
            for rang, a in enumerate(parts[:r["gros_volumes"]], 1):
                if a["our_focus"] == "light":
                    res.append((r["texte"].format(joueur=a["name"], part=nb(a["shot_share"]), rang=rang), r["n"], r["source"]))
        elif r["id"] == "intense_absent":
            for a in donnees["adverses"]:
                if a["our_focus"] == "intense" and float(a.get("min") or 0) == 0:
                    res.append((r["texte"].format(joueur=a["name"]), r["n"], r["source"]))
    return res[:cfg["pistes_max"]]


# ---- Rendu ---------------------------------------------------------------------------------------------------------------------

def titre(m: dict) -> str:
    d = fa._d(m["match_day"])
    quoi = f"J{m['round_number']}" if m["competition"] == "league" and m.get("round_number") else GENRE[m["competition"]].capitalize()
    return f"# Rapport de match BasketVibe — {quoi} {m['opponent']}, {d:%d/%m/%Y}"


def generer(donnees: dict, cfg: dict) -> tuple:
    """(code, texte) : 0 et le rapport ; IMPOSSIBLE et la raison. Fonction pure."""
    m = donnees["match"]
    if m["competition"] not in GENRE:
        return IMPOSSIBLE, f"rapport non généré : {m['competition']} n'est ni une ligue ni une coupe"
    if not m.get("my_result") or not donnees["joueurs"]:
        return IMPOSSIBLE, "rapport non généré : match sans résultat ou sans feuille de joueurs en base (page du match à exporter)"
    return 0, rendre(donnees, cfg)


def rendre(donnees: dict, cfg: dict) -> str:
    m, F = donnees["match"], donnees["facteurs"]
    res, q = m["my_result"], m["quarter_margins"] or []
    comp = GENRE[m["competition"]]
    lieu = {"home": "dom.", "away": "ext."}.get(m.get("venue"), m.get("venue") or "lieu inconnu")
    L = [titre(m), "",
         "Horizon : toute action est pour aujourd'hui. Chiffres calculés par `pipelines/rapport_match_basketvibe.py` "
         "(règles : YAML `rapport_match`) ; aucun chiffre écrit par un agent.", ""]
    # 1. Résultat
    L += ["## 1. Résultat",
          f"- **{res} {nb(m['my_pts'], 0)}-{nb(m['opp_pts'], 0)}** ({lieu}), marge {signe(m['margin'])}, {comp}"
          + (f" J{m['round_number']}" if m.get("round_number") and m["competition"] == "league" else "")
          + (f", {m['overtime_periods']} prolongation(s)" if m.get("overtime_periods") else "")
          + " (`gold.bv_match_report` : `my_result`, `margin`).", ""]
    # 2. Facteurs
    lignes, princ = facteurs(donnees, cfg)
    nW, nL = (F.get("W") or {}).get("matches"), (F.get("L") or {}).get("matches")
    L += [f"## 2. Facteurs du résultat (`gold.bv_match_report` contre `gold.bv_match_factors_by_result`, {comp} : {nb(nW, 0)} V / {nb(nL, 0)} D)",
          "| Facteur | Nous | Adv. | Diff. | Moy. victoires (nous / adv.) | Moy. défaites (nous / adv.) | Écart au diff. moyen des "
          + ("victoires" if res == "W" else "défaites") + " |", "|---|---|---|---|---|---|---|"]
    for nom, nous, adv, d, w, l_, e in lignes:
        mo = lambda x: "inconnu" if x[0] is None else f"{nb(x[0])} / {nb(x[1])}"  # noqa: E731
        L.append(f"| {nom} | {nb(nous)} | {nb(adv)} | {'inconnu' if d is None else signe(d, 1)} | {mo(w) if w else 'inconnu'} | "
                 f"{mo(l_) if l_ else 'inconnu'} | {'inconnu' if e is None else signe(e, 1)} |")
    L.append("Pertes : différentiel = adversaire − nous. "
             + (f"Facteur principal (plus grand écart dans le sens du résultat, règle de lecture) : **{princ[1]}** ({signe(princ[0], 1)} pts)."
                if princ else "Facteur principal : inconnu (moyennes absentes)."))
    L.append("")
    # 3. Quarts
    qd = quart_decisif(q, res)
    noms_q = [f"Q{i + 1}" for i in range(min(len(q), 4))] + [f"Prol.{i - 3}" for i in range(4, len(q))]
    L += ["## 3. Marges par quart (`quarter_margins`)",
          "- " + (" · ".join(f"{n} {signe(v)}" for n, v in zip(noms_q, q)) if q else "inconnues")
          + (f" ; quart décisif (plus grande marge dans le sens du résultat) : **{noms_q[qd[0]]} {signe(qd[1])}**." if qd else "."), ""]
    # 4. Joueurs
    best, faibles, epm = classement(donnees, cfg)
    mm = cfg["minutes_max"]
    au_dela = [j for j in donnees["joueurs"] if float(j["min"] or 0) > mm["valeur"]]
    fiche = lambda j: f"{court(j['name'])} {nb(j['pts'], 0)} pts, éval {nb(j['eval'], 0)} en {nb(j['min'], 0)} min ({nb(epm(j), 2)}/min, {signe(j['plus_minus'])})"  # noqa: E731
    L += [f"## 4. Joueurs (`gold.bv_match_player_lines`, éval/min, {cfg['joueurs']['minutes_min_classement']} min ou plus)",
          "- Meilleurs : " + (" ; ".join(fiche(j) for j in best) if best else "aucun joueur classé") + ".",
          "- Plus faible : " + (" ; ".join(fiche(j) for j in faibles) if faibles else "aucun joueur classé") + ".",
          f"- Au-delà de {mm['valeur']} min : " + (", ".join(f"{court(j['name'])} {nb(j['min'], 0)} min" for j in au_dela) +
                                                  f" — acquis du Match Engine : {mm['acquis']} ({mm['n']} ; {mm['source']})." if au_dela else "aucun."),
          ""]
    # 5. Focus adverse
    adv = sorted(donnees["adverses"], key=lambda a: (-float(a.get("shot_share") or -1), a["name"]))
    L += ["## 5. Focus adverse (calcul de `gold.bv_match_opp_focus` sur silver ; part de tirs = FGA / FGA de l'équipe)",
          "| Joueur | Poste | Min | Pts | FG | Part de tirs | Notre focus |", "|---|---|---|---|---|---|---|"]
    for a in adv:
        fg = f"{nb(a['fgm'], 0)}/{nb(a['fga'], 0)}" if a.get("fga") else "0/0"
        L.append(f"| {a['name']} | {a.get('position') or ''} | {nb(a.get('min'), 1)} | {nb(a.get('pts'), 0)} | {fg} | "
                 f"{nb(a.get('shot_share')) + ' %' if a.get('shot_share') is not None else '—'} | {a['our_focus']} |")
    L += ["Focus de l'adversaire sur nos joueurs : inconnu (absent de la base).", ""]
    # 6. Conseils
    lies = [c for c in donnees["conseils"] if lie_au_match(c, m, cfg)]
    L.append("## 6. Contrôle des conseils (`outputs/basketvibe/learnings.md`)")
    for c in lies:
        L += controle_conseil(c, donnees, cfg)
    if not lies:
        L.append("- Aucun conseil du journal ne vise ce match.")
    L += [f"- Autres conseils ouverts, qui ne visent pas ce match : {donnees.get('autres_ouverts', 0)}.", ""]
    # 7. Pistes
    P = pistes(donnees, cfg)
    L.append(f"## 7. Pistes (règles `rapport_match.pistes`, {cfg['pistes_max']} au plus)")
    L += [f"{i}. {t} — n = {n} ; source : {s}." for i, (t, n, s) in enumerate(P, 1)] or ["Aucune piste."]
    L.append("")
    # 8. Tableau des joueurs
    L += ["## 8. Joueurs", "| Joueur | Poste | Min | Pts | FG | 3 pts | LF | Reb | Pd | Pertes | Fautes | +/- | Éval |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for j in sorted(donnees["joueurs"], key=lambda j: (-float(j["min"] or 0), -float(j["pts"] or 0), court(j["name"]))):
        if float(j["min"] or 0) == 0:
            continue
        L.append(f"| {court(j['name'])} | {j.get('position') or ''} | {nb(j['min'], 0)} | {nb(j['pts'], 0)} | {nb(j['fgm'], 0)}/{nb(j['fga'], 0)} | "
                 f"{nb(j['fg3m'], 0)}/{nb(j['fg3a'], 0)} | {nb(j['ftm'], 0)}/{nb(j['fta'], 0)} | {nb(j['reb'], 0)} | {nb(j['ast'], 0)} | "
                 f"{nb(j['tov'], 0)} | {nb(j['pf'], 0)} | {signe(j['plus_minus'])} | {nb(j['eval'], 0)} |")
    L += ["", "Défaite : l'agent `analyste` continue sur ce rapport (sans recalculer ses chiffres)." if res == "L"
          else "Victoire : pas d'`analyste`."]
    return "\n".join(L) + "\n"


# ---- Lecture de la base (seule fonction qui la touche) ------------------------------------------------------------------------

def lire_donnees(jour: dt.date, adversaire: str, executer=None, journal=None, cfg=None) -> dict:
    """Données du rapport : match de ligue ou de coupe du `jour` contre `adversaire` (nom ou clé) ; dict sérialisable (JSON)."""
    if executer is None:
        import sql as sqlmod
        executer = sqlmod.executer
    cfg = cfg or charger_config()

    def lignes(q):
        cols, rows = executer(q)
        return [dict(zip(cols, r)) for r in rows]

    lit = lambda s: "'" + str(s).replace("'", "''") + "'"  # noqa: E731
    num = lambda v: None if v is None else float(v) if not isinstance(v, (bool, str, list)) else v  # noqa: E731
    rep = lignes(f"select * from gold.bv_match_report where match_day = {lit(jour)} and competition in ('league', 'cup')")
    a = adversaire.strip().lower()
    m = next((r for r in rep if r["opponent"].lower() == a or fa.cle_de(r["opponent"], jour) == a), None)
    if m is None:
        raise LookupError(f"aucun match de ligue ou de coupe contre « {adversaire} » le {jour} dans gold.bv_match_report")
    m = {k: (str(v)[:10] if k == "match_day" else v if k in ("fixture_id", "competition", "opponent", "venue", "my_result")
             else json.loads(v) if k == "quarter_margins" and isinstance(v, str) else num(v)) for k, v in m.items()}
    if m.get("round_number") is not None:
        m["round_number"] = int(m["round_number"])
    fx = lit(m["fixture_id"])
    fac = {r["my_result"]: {k: num(v) if k not in ("competition", "my_result") else v for k, v in r.items()}
           for r in lignes(f"select * from gold.bv_match_factors_by_result where competition = {lit(m['competition'])}")}
    cols = ["name", "position", "min", "pts", "fgm", "fga", "fg3m", "fg3a", "ftm", "fta", "reb", "ast", "tov", "pf", "plus_minus",
            "eval", "over_36"]
    joueurs = [{k: (r[k] if k in ("name", "position", "over_36") else num(r[k])) for k in cols}
               for r in lignes(f"select {', '.join(cols)} from gold.bv_match_player_lines where fixture_id = {fx}")]
    # gold.bv_match_opp_focus dépasse le délai en HTTPS (02/12) : même calcul sur silver, plus les joueurs visés sans feuille.
    adverses = lignes(
        "with f as (select t.fixture_id, (x ->> 'opponent_player_id')::uuid as player_id, x ->> 'focus' as our_focus "
        "from silver.bv_match_tactics t join silver.bv_my_team me on me.team_id = t.team_id "
        f"cross join lateral jsonb_array_elements(t.defensive_focus) x where t.fixture_id = {fx}), "
        f"s as (select * from silver.bv_match_player_stats where fixture_id = {fx} and period = 0 and is_mine = false) "
        "select coalesce(s.name, f.player_id::text) as name, s.position, s.min, s.pts, s.fgm, s.fga, "
        "round(100.0 * s.fga / nullif(sum(s.fga) over (), 0), 1) as shot_share, "
        "coalesce(f.our_focus, case when (select count(*) from f) = 0 then 'plan non lu' else 'normal (pas de plan)' end) as our_focus "
        "from s full join f on f.player_id = s.player_id")
    adverses = [{k: (v if k in ("name", "position", "our_focus") else num(v)) for k, v in r.items()} for r in adverses]
    journal = Path(journal) if journal else BASE / "learnings.md"
    tous = lire_conseils(journal.read_text(encoding="utf-8"))
    lies = [c for c in tous if lie_au_match(c, m, cfg)]
    autres = sum(1 for c in tous if c not in lies and not deja_juge(c))
    return {"jour": jour.isoformat(), "cle": fa.cle_de(m["opponent"], jour), "match": m, "facteurs": fac, "joueurs": joueurs,
            "adverses": adverses, "conseils": lies, "autres_ouverts": autres}


def chemin_sortie(donnees: dict, base=BASE) -> Path:
    return Path(base) / "briefs" / f"{donnees['jour']}-match-{donnees['cle']}.md"


def main(argv) -> int:
    opt = lambda k: argv[argv.index(k) + 1] if k in argv else None  # noqa: E731
    if opt("--donnees"):
        donnees = json.loads(Path(opt("--donnees")).read_text(encoding="utf-8"))
    elif len(argv) < 2 or argv[0].startswith("-"):
        print(__doc__)
        return ILLISIBLE
    else:
        try:
            donnees = lire_donnees(dt.date.fromisoformat(argv[0]), argv[1])
        except LookupError as x:
            print(f"RAPPORT DE MATCH NON GÉNÉRÉ : {x}")
            return IMPOSSIBLE
        except BaseException as x:  # noqa: BLE001 - SystemExit de sql.py sans accès
            print(f"RAPPORT DE MATCH NON GÉNÉRÉ : données illisibles ({str(x)[:160]})")
            return ILLISIBLE
    if opt("--figer"):
        Path(opt("--figer")).write_text(json.dumps(donnees, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    code, texte = generer(donnees, charger_config())
    if code:
        print(texte)
        return code
    sortie = Path(opt("--sortie")) if opt("--sortie") else chemin_sortie(donnees)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(texte, encoding="utf-8")
    print(sortie.relative_to(RACINE) if sortie.is_relative_to(RACINE) else sortie)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
