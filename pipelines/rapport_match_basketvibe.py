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
import conseils_basketvibe as cs  # noqa: E402  (conseils exécutables, étape 1d-i bis)
import rapport  # noqa: E402  (03/12 : squelette et facteurs communs, moteur unique étape 3)
from rapport import facteurs  # noqa: E402,F401  (déplacé dans rapport.py)

RACINE = fa.RACINE
BASE = fa.BASE
CONFIG = RACINE / "docs" / "attentes" / "jeux" / "basketvibe.yaml"
IMPOSSIBLE, ILLISIBLE = 1, 2
OPS = {"=": operator.eq, ">=": operator.ge, "<=": operator.le, ">": operator.gt, "<": operator.lt}
GENRE = {"league": "ligue", "cup": "coupe", "friendly": "amical"}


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

def verdicts(donnees: dict) -> dict:
    """{id: (statut, détail)} : chaque conseil ouvert de conseils.yaml qui vise le match, jugé par son critère (pur)."""
    return {c["id"]: cs.juger(c, donnees) for c in donnees["conseils"]}


def controle_conseil(c: dict, v: tuple) -> list:
    """Lignes de rendu d'un conseil jugé."""
    statut, detail = v
    L = [f"- **{c['id']}** : **{statut}** — {c['reglage'][:160]}{'…' if len(c['reglage']) > 160 else ''}"]
    return L + [f"  - {t}" for t in detail]


# ---- Calculs ------------------------------------------------------------------------------------------------------------------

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
    amical = donnees["match"]["competition"] == "friendly"  # 28/12 : un amical permet 48 min, le plafond ne s'y applique pas
    for r in cfg["pistes"]:
        if r["id"] == "au_dela_36" and not amical:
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


def refus(donnees: dict, cfg: dict):
    """Raison de ne pas générer le rapport, None sinon (squelette commun rapport.generer)."""
    m = donnees["match"]
    if m["competition"] not in GENRE:
        return f"rapport non généré : {m['competition']} n'est ni une ligue, ni une coupe, ni un amical"
    if not m.get("my_result") or not donnees["joueurs"]:
        return "rapport non généré : match sans résultat ou sans feuille de joueurs en base (page du match à exporter)"
    return None


def generer(donnees: dict, cfg: dict) -> tuple:
    """(code, texte) : 0 et le rapport ; IMPOSSIBLE et la raison. Fonction pure (squelette commun rapport.generer, 03/12)."""
    return rapport.generer(donnees, cfg, sys.modules[__name__])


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
    au_dela = [] if m["competition"] == "friendly" else [j for j in donnees["joueurs"] if float(j["min"] or 0) > mm["valeur"]]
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
    lies = donnees["conseils"]
    V = verdicts(donnees)
    L.append("## 6. Contrôle des conseils (`outputs/basketvibe/conseils.yaml`, critères machine)")
    for c in lies:
        L += controle_conseil(c, V[c["id"]])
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
    if m["competition"] == "friendly":  # arbitrage 15 : un amical est un test, jamais d'agent
        fin = "Amical : un test, jugé par ses conseils."
    elif res == "L":
        fin = "Défaite : l'agent `analyste` continue sur ce rapport (sans recalculer ses chiffres)."
    else:
        fin = "Victoire : pas d'`analyste`."
    L += ["", fin]
    return "\n".join(L) + "\n"


# ---- Lecture de la base (seule fonction qui la touche) ------------------------------------------------------------------------

def lire_donnees(jour: dt.date, adversaire: str, executer=None, journal=None, cfg=None, fraicheur=None) -> dict:
    """Données du rapport : match (ligue, coupe, amical) du `jour` contre `adversaire` (nom ou clé) ; dict sérialisable (JSON).
    Avant la lecture : vue matérialisée à jour (cs.garantir_vue_fraiche, migration n° 1 du 03/12), sinon cs.VuePerimee."""
    if executer is None:
        import sql as sqlmod
        executer = sqlmod.executer
    (fraicheur or cs.garantir_vue_fraiche)(executer)
    cfg = cfg or charger_config()

    def lignes(q):
        cols, rows = executer(q)
        return [dict(zip(cols, r)) for r in rows]

    lit = lambda s: "'" + str(s).replace("'", "''") + "'"  # noqa: E731
    num = lambda v: None if v is None else float(v) if not isinstance(v, (bool, str, list)) else v  # noqa: E731
    rep = lignes(f"select * from gold.bv_match_report where match_day = {lit(jour)} and competition in ('league', 'cup', 'friendly')")
    a = adversaire.strip().lower()
    m = next((r for r in rep if r["opponent"].lower() == a or fa.cle_de(r["opponent"], jour) == a), None)
    if m is None:
        raise LookupError(f"aucun match contre « {adversaire} » le {jour} dans gold.bv_match_report")
    m = {k: (str(v)[:10] if k == "match_day" else v if k in ("fixture_id", "competition", "opponent", "venue", "my_result")
             else json.loads(v) if k == "quarter_margins" and isinstance(v, str) else num(v)) for k, v in m.items()}
    if m.get("round_number") is not None:
        m["round_number"] = int(m["round_number"])
    fx = lit(m["fixture_id"])
    fac = {r["my_result"]: {k: num(v) if k not in ("competition", "my_result") else v for k, v in r.items()}
           for r in lignes(f"select * from gold.bv_match_factors_by_result where competition = {lit(m['competition'])}")}
    cols = ["name", "position", "min", "pts", "fgm", "fga", "fg3m", "fg3a", "ftm", "fta", "reb", "ast", "tov", "pf", "plus_minus",
            "eval", "over_36", "defense_tier"]
    joueurs = [{k: (r[k] if k in ("name", "position", "over_36") else num(r[k])) for k in cols}
               for r in lignes(f"select {', '.join(cols)} from gold.bv_match_player_lines where fixture_id = {fx}")]
    # gold.bv_match_opp_focus dépasse le délai en HTTPS (02/12) : même calcul sur silver, plus les joueurs visés sans feuille.
    adverses = lignes(
        "with f as (select t.fixture_id, (x ->> 'opponent_player_id')::uuid as player_id, x ->> 'focus' as our_focus "
        "from silver.bv_match_tactics t join silver.bv_my_team me on me.team_id = t.team_id "
        f"cross join lateral jsonb_array_elements(t.defensive_focus) x where t.fixture_id = {fx}), "
        f"s as (select * from silver.bv_match_player_stats where fixture_id = {fx} and period = 0 and is_mine = false) "
        "select coalesce(s.name, f.player_id::text) as name, s.position, s.min, s.pts, s.fgm, s.fga, s.fg3m, s.fg3a, "
        "round(100.0 * s.fga / nullif(sum(s.fga) over (), 0), 1) as shot_share, "
        "coalesce(f.our_focus, case when (select count(*) from f) = 0 then 'plan non lu' else 'normal (pas de plan)' end) as our_focus "
        "from s full join f on f.player_id = s.player_id")
    adverses = [{k: (v if k in ("name", "position", "our_focus") else num(v)) for k, v in r.items()} for r in adverses]
    # pts/36 de saison des joueurs adverses avant le match (critère a : joueur visé en Intense).
    a_, j_ = lit(m["opponent"]), lit(m["match_day"])
    saison = {r["name"]: r for r in lignes(
        "with o as (select fixture_id, season_id, match_day from silver.bv_matches where competition in ('league', 'cup') "
        f"and status = 'finished' and {a_} in (home_team, away_team) and match_day < {j_}), "
        "s as (select season_id from o order by match_day desc limit 1) "
        "select p.name, round(36.0 * sum(p.pts) / nullif(sum(p.min), 0), 1) as pts36, count(*) as n from o "
        f"join silver.bv_match_player_stats p on p.fixture_id = o.fixture_id and p.period = 0 and p.team = {a_} and p.min > 0 "
        "where o.season_id = (select season_id from s) group by p.name")}
    # Zone jouée (même règle que gold.bv_zone_jouee, réglages utilisés ; la vue entière dépasse le délai en HTTPS).
    z = lignes("select count(*) as nb, count(distinct (x ->> 'area_step')::int) as nb_zones, min((x ->> 'area_step')::int) as zone_min "
               "from silver.bv_match_tactics t join silver.bv_my_team me on me.team_id = t.team_id "
               f"cross join lateral jsonb_array_elements(t.defensive_focus) x where t.fixture_id = {fx}")
    m["zone_jouee"] = zone_jouee(**z[0]) if z else None
    # 16/12 (E3 A) : quarts en Off. focus 5 par joueur (critère cs.crit_off_focus_primary) ; erreur ou plan non lu : clé absente
    # (critère « non testé »), jamais d'échec du rapport.
    try:
        t = lignes("select t.lineup_by_quarter, t.player_directives from silver.bv_match_tactics t "
                   f"join silver.bv_my_team me on me.team_id = t.team_id where t.fixture_id = {fx}")
        if t:
            lq, pdv = (json.loads(v) if isinstance(v, str) else v for v in (t[0]["lineup_by_quarter"], t[0]["player_directives"]))
            noms = {str(r["player_id"]): r["name"] for r in lignes(
                f"select distinct on (player_id) player_id, name from silver.bv_match_player_stats where fixture_id = {fx} and is_mine")}
            m["primary_par_joueur"] = cs.primary_par_joueur(lq, pdv, noms)
    except Exception:  # noqa: BLE001
        m.pop("primary_par_joueur", None)
    for a in adverses:
        r = saison.get(a["name"]) or {}
        a["pts36_saison"], a["n_saison"] = num(r.get("pts36")), num(r.get("n"))
    tous = cs.charger(journal or cs.FICHIER)
    lies = [c for c in tous if c["statut"] == "ouvert" and c.get("match") and cs.vise(c, m)]
    autres = sum(1 for c in tous if c["statut"] == "ouvert" and c not in lies)
    return {"jour": jour.isoformat(), "cle": fa.cle_de(m["opponent"], jour), "match": m, "facteurs": fac, "joueurs": joueurs,
            "adverses": adverses, "conseils": lies, "autres_ouverts": autres}


def zone_jouee(nb, nb_zones, zone_min):
    """Zone de gold.bv_zone_jouee : Perimeter, Middle, Rim (area_step 1-2, 3-4, 5) si une seule zone, « mixte » sinon ;
    None si aucun réglage utilisé en base (plan non lu)."""
    if not nb:
        return None
    if int(nb_zones) != 1:
        return "mixte"
    return ["Perimeter", "Perimeter", "Middle", "Middle", "Rim"][int(zone_min) - 1]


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
        except cs.VuePerimee as x:
            print(f"RAPPORT DE MATCH NON GÉNÉRÉ : {x} (gold.bv_match_report_m, attente de 12 min dépassée)")
            return ILLISIBLE
        except LookupError as x:
            print(f"RAPPORT DE MATCH NON GÉNÉRÉ : {x}")
            return IMPOSSIBLE
        except BaseException as x:  # noqa: BLE001 - SystemExit de sql.py sans accès
            print(f"RAPPORT DE MATCH NON GÉNÉRÉ : données illisibles ({str(x)[:160]})")
            return ILLISIBLE
    if opt("--figer"):
        Path(opt("--figer")).write_text(json.dumps(donnees, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    if donnees.get("conseils") and not opt("--donnees"):  # jugement écrit dans conseils.yaml (amical compris)
        V = verdicts(donnees)
        from heure_paris import paris
        cs.appliquer(V, paris().strftime("%Y-%m-%d"))
        print("conseils jugés : " + ", ".join(f"{k} {v[0]}" for k, v in V.items()))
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
