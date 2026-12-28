"""Fiche de ligue et de coupe BasketVibe générée par le code (étape 1c, 03/12/2026) : l'agent tactique ne fait plus ces matchs.

  python -I pipelines/fiche_ligue_basketvibe.py <jour AAAA-MM-JJ> <cle_match> [--maintenant AAAA-MM-JJTHH:MM]
  python -I pipelines/fiche_ligue_basketvibe.py --donnees f.json (données figées)       [--sortie chemin.md] [--figer f.json]

- Même architecture que fiche_amical_basketvibe.py : lire_donnees() seule lecture de la base, generer() pure, fixtures figées
  (pipelines/jeu_essai/fiche_ligue/), codes retour 0 fiche, 3 porte fermée (Étape 0), 1 impossible, 2 données illisibles.
- Portes : fraicheur.verifier (porte tactique_ligue) sur l'état reconstitué avant `maintenant` : aperçu de moins de 24 h,
  Roster après le dernier dimanche 04:00 et de moins de 24 h, page du dernier match de ligue joué (box par quart OU aperçu
  d'après-match : contenu « terminé » ou capturé à coup d'envoi + 2 h, 21/12 ; la règle est dans fraicheur.verifier, cette fiche
  lui passe `apercu`, `page` et `apercu_fini`).
- 26/12 (utilisateur : « partir du preset ») : le cinq et les réglages sont ceux du preset (`donnees["preset"]`,
  preset_ligue_basketvibe.py) ; seuls un blessé, la fatigue et l'écran 3 les changent. Les règles de composition et de réglages
  ci-dessous ne servent plus qu'aux données figées d'avant, sans clé `preset`.
- Règles : docs/attentes/jeux/basketvibe.yaml, blocs `fiche_ligue` et `tactique`. Composition : somme de fit_with_form maximale
  (Q1-Q4 et prolongation), 5 joueurs différents par quart, height_eff ≥ 95, 36 min au plus, aucun blessé, fatigue estimée > 22
  hors du cinq. Jeunes de l'académie (ligue, décision de l'utilisateur du 03/12) : en Q2 ou Q3 seulement, 2 au plus par quart,
  perte de fit du quart ≤ 3,5 par rapport à la meilleure composition ; Q1, Q4, prolongation et coupe : à fit égal seulement.
Sortie : outputs/basketvibe/briefs/<jour>-tactique-<cle>.md (ligue) ou <jour>-tactique-coupe-<cle>.md (coupe).
"""
import datetime as dt
import json
import sys
from itertools import combinations, product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_amical_basketvibe as fa  # noqa: E402  (outils communs : dates, flot, rendu des relevés)
import volume_tirs_basketvibe as vt  # noqa: E402  (« plus gros volume de tirs », commun au validateur)
import previsions_basketvibe as pv  # noqa: E402  (22/12 : prévisions jugées après le match)
import conseils_basketvibe as cs  # noqa: E402  (conseils exécutables, étape 1d-i bis)
import preset_ligue_basketvibe as pl  # noqa: E402  (26/12 : la fiche part du preset de l'utilisateur)
import horizon_saisie  # noqa: E402  (15/12 : règle d'horizon de la saisie, copie unique)
from fiche_amical_basketvibe import _d, _dt, _hm, POSTES, JOURS, PORTE, IMPOSSIBLE, ILLISIBLE, Impossible  # noqa: E402

RACINE = fa.RACINE
BASE = fa.BASE


def charger_config(chemin=fa.CONFIG) -> dict:
    import yaml
    y = yaml.safe_load(Path(chemin).read_text(encoding="utf-8"))
    return {"fiche": y["fiche_ligue"], "tactique": y["tactique"], "duree_match_h": y["etat_jour"]["duree_match_h"],
            "conseil_marge": y["rapport_match"]["conseil_marge_quart_jeunes"]}


def conseils_fiche(donnees: dict, cfg: dict, cinq: dict, jeunes: dict) -> list:
    """Brouillons de conseils (conseils_basketvibe.enregistrer) pour chaque réglage qui s'écarte du neutre : Intense (critères a et e),
    jeunes en Q2/Q3 (marge du quart, type b, et minutes saisies, type e). Fonction pure."""
    m, R = donnees["match"], cfg["tactique"]
    v = cs.match_vise(m["kind"], m["day"], m["opponent"], m.get("round_no"))
    res = [{"match": v, "reglage": f"Intense ({f}) sur {nom} (plus gros volume de tirs, joué dans 2 des 3 derniers matchs)",
            "critere": cs.crit_intense(nom)}
           for nom, (f, _) in sorted(focus_adverses(donnees, cfg).items()) if f >= cfg["fiche"]["intense"]["niveau"]]
    for q, x in jeunes.items():
        if not x["jeunes"]:
            continue
        mins = {n: sum(n in cinq[k].values() for k in R["quarts"]) * R["minutes_par_quart"] for n in x["jeunes"]}
        res.append({"match": v, "reglage": f"Jeunes en {q} : {', '.join(x['jeunes'])} (fit perdu {str(x['perte']).replace('.', ',')} sur le quart)",
                    "critere": [cs.crit_quart(int(q[1:]), cfg["conseil_marge"])]
                    + [cs.crit_saisie_minutes(n, mins[n]) for n in x["jeunes"]]})
    if cfg["fiche"].get("previsions") and cfg["fiche"].get("reglages"):  # 22/12 : prévisions de la fiche, jugées après le match
        reg, _ = reglages_joueurs(donnees, cfg, cinq, disponibles(donnees, cfg)[2])
        m_ = {j["nom"]: sum(j["nom"] in cinq[q].values() for q in R["quarts"]) * R["minutes_par_quart"] for j in donnees["joueurs"]}
        res += pv.conseils(pv.prevoir(donnees, cfg, reg, focus_adverses(donnees, cfg), m_), v, cfg["fiche"]["previsions"])
    return res


# ---- Portes (fraicheur.py, rien de recréé) ---------------------------------------------------------------------------------

def porte(donnees: dict):
    """« Étape 0 : … » (une ligne par export manquant) ou None : fraicheur.verifier, porte tactique_ligue, sur l'état d'avant
    `maintenant` ; seuls l'aperçu de CE match, le Roster et la page du dernier match de ligue comptent."""
    import fraicheur
    maintenant = _dt(donnees["maintenant"])
    m = donnees["match"]
    cols = ["fixture_id", "competition_kind", "day", "opponent", "played", "coup_envoi_paris", "apercu_paris", "page_paris",
            "apercu_fini_paris"]
    rows = [[o["fixture_id"], o["kind"], o["day"], o["opponent"], o["fixture_id"] != m["fixture_id"] and
             _dt(o["coup_envoi"]) + dt.timedelta(hours=2) <= maintenant, o["coup_envoi"], o.get("apercu"), o.get("page"),
             o.get("apercu_fini")]
            for o in donnees["officiels"]]
    etat = {"gold.bv_exports_state": (["ecran", "dernier_paris"], [[fraicheur.ROSTER, donnees.get("roster_capture")]]),
            "etat_match": (cols, rows)}
    manq = [x for x in fraicheur.verifier(etat, maintenant) if x["porte"] == "tactique_ligue"
            and not (x["ecran"].startswith("aperçu ") and x["ecran"] != f"aperçu {m['fixture_id']}")]
    if not any(r[0] == m["fixture_id"] and maintenant.date() <= _d(r[2]) <= maintenant.date() + dt.timedelta(days=1) for r in rows):
        manq.append({"quoi": f"reviens le {(_d(m['day']) - dt.timedelta(days=1)):%d/%m} : la fiche se fait la veille ou le jour du match "
                             "(aperçu de moins de 24 h, fraicheur.py)"})
    if "preset" in donnees and donnees["preset"] is None:
        manq.append({"quoi": "exporte la page de tactique d'un match de ligue pas encore sauvegardé : preset "
                             f"« {charger_config()['fiche']['preset']['nom']} » introuvable en base"})
    if not manq:
        return None
    return "\n".join(f"Étape 0 : {x['quoi']}" + (f" ({x['age']})" if x.get("age") else "") for x in manq)


# ---- Fatigue au coup d'envoi -------------------------------------------------------------------------------------------------

def fatigue_estimee(j: dict, donnees: dict, F: dict):
    """Relevé − (0,5 + 10 %) par nuit jusqu'au jour du match (tactique.fatigue) ; None (inconnue) si relevé absent, postérieur à la
    génération, ou antérieur à un match officiel joué avant celui-ci (la fatigue de ce match n'y est pas)."""
    p, maintenant, m = _dt(j.get("releve")), _dt(donnees["maintenant"]), donnees["match"]
    if p is None or j.get("fatigue") is None or p > maintenant:
        return None
    if any(o["fixture_id"] != m["fixture_id"] and p < _dt(o["coup_envoi"]) + dt.timedelta(hours=1) <= _dt(m["coup_envoi"])
           for o in donnees["officiels"]):
        return None
    e = float(j["fatigue"])
    for _ in range(max((_d(m["day"]) - p.date()).days, 0)):
        e = max(e - (F["recup_fixe"] + F["recup_taux"] * e), 0.0)
    return round(e, 1)


# ---- Composition : somme de fit_with_form maximale ---------------------------------------------------------------------------

def disponibles(donnees: dict, cfg: dict) -> tuple:
    """(joueurs disponibles triés, {nom: raison d'exclusion}, {nom: fatigue estimée})."""
    R, m = cfg["tactique"], donnees["match"]
    exclus, fat = {}, {}
    for j in donnees["joueurs"]:
        fat[j["nom"]] = fatigue_estimee(j, donnees, R["fatigue"])
        if j.get("blesse_jusqu_au") and _d(j["blesse_jusqu_au"]) > _d(m["day"]):
            exclus[j["nom"]] = f"blessé jusqu'au {_d(j['blesse_jusqu_au']):%d/%m}"
        elif fat[j["nom"]] is not None and fat[j["nom"]] > R["fatigue"]["seuil_remplacer"]:
            exclus[j["nom"]] = f"fatigue estimée {fat[j['nom']]} > {R['fatigue']['seuil_remplacer']}"
        elif not donnees["fit"].get(j["nom"]):
            exclus[j["nom"]] = "absent de gold.bv_slot_fit"
    dispo = [j for j in donnees["joueurs"] if j["nom"] not in exclus]
    dispo.sort(key=lambda j: (not est_jeune(j, cfg), j.get("age") or 99, fa._cle_tri(j["nom"])))
    return dispo, exclus, fat


def est_jeune(j: dict, cfg: dict) -> bool:
    """Jeune de l'académie : 21 ans ou moins et silver.bv_players.academy_junior ; drapeau absent des données (None) = âge seul."""
    return j.get("age") is not None and j["age"] <= cfg["fiche"]["jeune_age_max"] and j.get("academie") is not False


def composer(donnees: dict, cfg: dict) -> dict:
    """{'Q1'…'Q4', 'Prol.': {emplacement: nom}} : composition retenue (règle des jeunes appliquée), voir plan()."""
    return plan(donnees, cfg)[0]


def meilleurs_marqueurs(cinq: dict, donnees: dict, cfg: dict) -> list:
    """Les `n` meilleurs marqueurs (pts/36 de ligue) alignés en Q1-Q4 ; pts/36 inconnu : écarté."""
    import reglages_ligue_basketvibe as rg
    M, RG = cfg["fiche"].get("marqueurs"), cfg["fiche"].get("reglages")
    if not M or not RG:
        return []
    alignes = {n for q in cfg["tactique"]["quarts"] for n in cinq[q].values()}
    p = {j["nom"]: rg.pts36(j, RG) for j in donnees["joueurs"] if j["nom"] in alignes}
    return sorted((n for n in p if p[n] is not None), key=lambda n: (-p[n], n))[:M["n"]]


def etaler_marqueurs(cinq: dict, donnees: dict, cfg: dict) -> tuple:
    """22/12 (utilisateur : l'adversaire concentre sa défense sur nos marqueurs) : au moins `par_quart` des meilleurs marqueurs sur le
    terrain à chaque quart. Échange de deux joueurs au même poste entre deux quarts : somme de fit, minutes et postes inchangés ;
    jamais un jeune de l'académie (règle des quarts Q2 et Q3). (cinq, {quart: nombre} des quarts encore sous le minimum)."""
    quarts, M = cfg["tactique"]["quarts"], cfg["fiche"].get("marqueurs")
    top = set(meilleurs_marqueurs(cinq, donnees, cfg))
    if not M or len(top) < M["par_quart"]:
        return cinq, {}
    c = {q: dict(x) for q, x in cinq.items()}
    jeunes = {j["nom"] for j in donnees["joueurs"] if est_jeune(j, cfg)}
    nb = lambda q: len(top & set(c[q].values()))  # noqa: E731

    def echange(q):
        for q2 in sorted((x for x in quarts if nb(x) > M["par_quart"]), key=lambda x: (-nb(x), x)):
            for s in POSTES:
                a, b = c[q][s], c[q2][s]
                if b in top and a not in top and not {a, b} & jeunes and b not in c[q].values() and a not in c[q2].values():
                    c[q][s], c[q2][s] = b, a
                    return True
        return False
    for q in quarts:
        while nb(q) < M["par_quart"] and echange(q):
            pass
    return c, {q: nb(q) for q in quarts if nb(q) < M["par_quart"]}


def plan(donnees: dict, cfg: dict) -> tuple:
    """Preset de l'utilisateur (26/12) ; données figées sans preset : plan_fit(), puis marqueurs étalés (etaler_marqueurs, 22/12)."""
    if donnees.get("preset"):
        cinq = pl.composer(donnees, cfg)[0]
        return cinq, cinq, {}
    cinq, ref, jeunes = plan_fit(donnees, cfg)
    return etaler_marqueurs(cinq, donnees, cfg)[0], ref, jeunes


def bonus_matchs(donnees: dict, cfg: dict) -> dict:
    """22/12 : {nom: points de fit ajoutés} d'après l'évaluation / 36 min des derniers matchs (`historique`) ; {} sans donnée."""
    B = cfg["fiche"].get("matchs_joues")
    h = {j["nom"]: [x for x in j.get("historique") or [] if x.get("eval") is not None] for j in donnees["joueurs"]}
    tm = sum(x["min"] for v in h.values() for x in v)
    if not B or not tm:
        return {}
    moy, k = sum(x["eval"] for v in h.values() for x in v) / tm, B["minutes_ramenees"]
    ev = {n: 36 * ((sum(x["eval"] for x in v) + moy * k) / (sum(x["min"] for x in v) + k) - moy) for n, v in h.items()}
    return {n: round(max(-B["borne"], min(B["borne"], B["poids"] * e)), 1) for n, e in ev.items()}


def plan_fit(donnees: dict, cfg: dict) -> tuple:
    """(cinq retenu, cinq de référence, jeunes). Référence : somme de fit_with_form maximale, coût = −fit (au dixième) × 100 + rang
    (jeunes d'abord à fit égal, puis âge, puis nom). En ligue, Q1, Q4 et prolongation restent la référence ; en Q2 et Q3, chaque
    choix de 0 à 2 jeunes par quart est essayé (jeunes choisis forcés, autres jeunes interdits dans le quart) avec les quotas de
    minutes restants ; retenu : le plus de minutes de jeunes avec une perte de fit ≤ perte_fit_max dans chaque quart, puis la plus
    petite perte totale, puis le plus petit coût, puis les noms. jeunes = {quart: {'jeunes', 'ref', 'fit', 'perte'}}."""
    R, J = cfg["tactique"], cfg["fiche"]["jeunes_ligue"]
    quarts, prol = R["quarts"], R["prolongation"]
    max_q = R["minutes_max"]["valeur"] // R["minutes_par_quart"]
    h_min = R["height_eff_min"]["valeur"]
    dispo, _, _ = disponibles(donnees, cfg)
    rang = {j["nom"]: i for i, j in enumerate(dispo)}
    fit, bonus = donnees["fit"], bonus_matchs(donnees, cfg)

    def cout(nom, s):
        f = fit[nom].get(s)
        if f is None or f["height_eff"] is None or f["height_eff"] < h_min or f["fit_with_form"] is None:
            return None
        return -round((float(f["fit_with_form"]) + bonus.get(nom, 0)) * 10) * 100 + rang[nom]

    def affecter(qs, quota, cout_q=lambda nom, s, q: cout(nom, s)):
        n_j, n_q = len(dispo), len(qs)
        S, T = 0, 1
        P = lambda i: 2 + i  # noqa: E731
        PQ = lambda i, q: 2 + n_j + i * n_q + q  # noqa: E731
        SL = lambda q, s: 2 + n_j + n_j * n_q + q * 5 + s  # noqa: E731
        aretes = []
        for i, j in enumerate(dispo):
            if quota.get(j["nom"], 0) <= 0:
                continue
            aretes.append((S, P(i), quota[j["nom"]], 0))
            for q in range(n_q):
                aretes.append((P(i), PQ(i, q), 1, 0))
                for k, s in enumerate(POSTES):
                    c = cout_q(j["nom"], s, qs[q])
                    if c is not None:
                        aretes.append((PQ(i, q), SL(q, k), 1, c))
        aretes += [(SL(q, k), T, 1, 0) for q in range(n_q) for k in range(5)]
        total, flot = fa._flot(2 + n_j + n_j * n_q + n_q * 5, aretes, S, T, 5 * n_q)
        if total < 5 * n_q:
            raise Impossible(f"{5 * n_q - total} emplacement(s) sans joueur permis ({', '.join(qs)}) : {len(dispo)} joueurs disponibles")
        res = {q: {} for q in qs}
        for u, v, f in flot:
            if f and 2 + n_j <= u < 2 + n_j + n_j * n_q and v >= 2 + n_j + n_j * n_q:
                i, q = divmod(u - 2 - n_j, n_q)
                res[qs[q]][POSTES[(v - 2 - n_j - n_j * n_q) % 5]] = dispo[i]["nom"]
        return res

    tous = {j["nom"]: max_q for j in dispo}
    ref = affecter(quarts, tous)
    ref.update(affecter([prol], {j["nom"]: 1 for j in dispo}))
    ref = {q: {s: ref[q][s] for s in POSTES} for q in quarts + [prol]}
    jq = [q for q in quarts if q in J["quarts"]]
    if donnees["match"]["kind"] not in J["competitions"] or not jq:
        return ref, ref, {}
    jeunes = [j["nom"] for j in dispo if est_jeune(j, cfg)]
    fixes = [q for q in quarts if q not in jq]
    reste = {n: max_q - sum(n in ref[q].values() for q in fixes) for n in tous}
    choix = [c for k in range(J["max_par_quart"] + 1) for c in combinations(jeunes, k)]
    ref_q = {q: somme_fit(ref, fit, [q]) for q in jq}
    meilleur = None
    for ys in product(choix, repeat=len(jq)):
        y = dict(zip(jq, ys))
        if any(sum(n in y[q] for q in jq) > reste[n] for n in jeunes):
            continue

        def cout_q(nom, s, q, y=y):
            c = cout(nom, s)
            if c is None or nom not in jeunes:
                return c
            return c - 10 ** 7 if nom in y[q] else None
        try:
            r = affecter(jq, reste, cout_q)
        except Impossible:
            continue
        if any(set(y[q]) - set(r[q].values()) for q in jq):
            continue
        perte = {q: round(ref_q[q] - somme_fit(r, fit, [q]), 1) for q in jq}
        if any(p > J["perte_fit_max"] + 1e-9 for p in perte.values()):
            continue
        cle = (-sum(len(y[q]) for q in jq), round(sum(perte.values()), 1),
               sum(cout(n, s) for q in jq for s, n in r[q].items()), tuple(tuple(sorted(y[q])) for q in jq))
        if meilleur is None or cle < meilleur[0]:
            meilleur = (cle, r, y, perte)
    if meilleur is None:
        return ref, ref, {}
    _, r, y, perte = meilleur
    cinq = {q: dict(ref[q]) for q in quarts + [prol]}
    for q in jq:
        cinq[q] = {s: r[q][s] for s in POSTES}
    return cinq, ref, {q: {"jeunes": sorted(y[q], key=fa._cle_tri), "ref": ref_q[q], "fit": somme_fit(cinq, fit, [q]),
                           "perte": perte[q]} for q in jq}


def minutes_jeunes(cinq: dict, donnees: dict, cfg: dict) -> int:
    """Minutes de jeunes de l'académie sur Q1-Q4 (la prolongation n'est pas comptée : elle peut ne pas avoir lieu)."""
    R = cfg["tactique"]
    jn = {j["nom"] for j in donnees["joueurs"] if est_jeune(j, cfg)}
    return sum(n in jn for q in R["quarts"] for n in cinq[q].values()) * R["minutes_par_quart"]


def somme_fit(cinq: dict, fit: dict, quarts) -> float:
    return round(sum(float(fit[n][s]["fit_with_form"]) for q in quarts for s, n in cinq[q].items()
                     if n in fit and s in fit[n] and fit[n][s]["fit_with_form"] is not None), 1)


# ---- Écran 3 ---------------------------------------------------------------------------------------------------------------

def fenetre_tirs(donnees: dict, cfg: dict) -> dict:
    """Part de tirs moyenne de chaque joueur adverse (consigne du 03/12, fiche.intense.fenetre).

    donnees["tirs"] : matchs officiels de la saison courante de l'adversaire, du plus récent au plus ancien,
    [{"jour", "contre", "fga": {nom complet: fga}}] (joueurs entrés en jeu seulement). Part d'un match = fga / fga de l'équipe ; moyenne sur les matchs joués par le joueur.
    Candidat = joueur aux matchs joués ≥ matchs_faible_min (3) ; 3 ou 4 = « effectif faible » ; ≥ matchs_min (5) = sûr.
    "saison" si un candidat existe ; sinon "dernier" (dernier match seul, tous les joueurs) ; aucun match : "inconnu".
    Retour : {"mode", "n" (matchs de la saison), "matchs" (utilisés), "parts": {nom: (part %, matchs joués)}, "cible": {noms candidats}}.
    """
    return vt.fenetre(donnees.get("tirs"), cfg["fiche"]["intense"]["fenetre"])  # calcul commun au validateur (étape 1d-i)


def parts_apercu(donnees: dict, cfg: dict) -> dict:
    """{nom de l'aperçu (nom de famille): (part %, matchs joués) ou None} ; nom des stats = nom, ou nom complet finissant par « nom »."""
    return vt.parts_noms(fenetre_tirs(donnees, cfg), [a["nom"] for a in donnees["apercu"]])


def indisponibles(donnees: dict, cfg: dict) -> dict:
    """{nom de l'aperçu: (joués, regardés)} : écartés de l'Intense, joués dans moins de 2 des 3 derniers matchs (vt.indisponibles)."""
    return vt.indisponibles(donnees.get("tirs"), [a["nom"] for a in donnees["apercu"]], cfg["fiche"]["intense"]["disponibilite"])


def parts_tirs(donnees: dict, cfg: dict) -> dict:
    """{nom de l'aperçu: part % ou None} : fenêtre de la saison si les données la portent, sinon part figée dans l'aperçu."""
    if "tirs" in donnees:
        ind = indisponibles(donnees, cfg)
        return {n: (v[0] if v and n not in ind else None) for n, v in parts_apercu(donnees, cfg).items()}
    return {a["nom"]: a.get("part_tirs") for a in donnees["apercu"]}


def focus_adverses(donnees: dict, cfg: dict) -> dict:
    """{nom: (focus, zone)} : Intense sur le plus gros volume de tirs (part connue), Normal ailleurs ; zone neutre."""
    F = cfg["fiche"]
    adv = donnees["apercu"]
    parts = parts_tirs(donnees, cfg)
    connus = sorted((a for a in adv if parts[a["nom"]] is not None), key=lambda a: (-parts[a["nom"]], fa._cle_tri(a["nom"])))
    import reglages_ligue_basketvibe as rg  # 05/12 : zone par adversaire (part de tirs à 3)
    Z = (F.get("reglages") or {}).get("zone")
    zn = {a["nom"]: (rg.zone((donnees.get("zones") or {}).get(a["nom"]), Z) if Z and "zones" in donnees else F["zone_neutre"]) for a in adv}
    res = {a["nom"]: (F["focus_neutre"], zn[a["nom"]]) for a in adv}
    if connus and F["intense"]["sur"] == "plus_gros_volume":
        res[connus[0]["nom"]] = (F["intense"]["niveau"], zn[connus[0]["nom"]])
    return res


# ---- Rendu ------------------------------------------------------------------------------------------------------------------

def titre(m: dict) -> str:
    d = _d(m["day"])
    if m["kind"] == "coupe":
        return f"Coupe contre {m['opponent']} ({d:%d/%m})"
    return f"J{m['round_no']} : {m['opponent']} ({d:%d/%m})" if m.get("round_no") else f"Ligue contre {m['opponent']} ({d:%d/%m})"


def generer(donnees: dict, cfg: dict) -> tuple:
    """(code, texte) : 0 et la fiche ; PORTE et l'Étape 0 ; IMPOSSIBLE et la raison. Fonction pure."""
    e0 = porte(donnees)
    if e0:
        return PORTE, e0
    try:
        cinq, ref, jeunes = plan(donnees, cfg)
    except Impossible as x:
        return IMPOSSIBLE, f"fiche de {donnees['match']['kind']} non générée : {x}"
    return 0, rendre(donnees, cfg, cinq, ref, jeunes)


def verifs_ecrans(cinq, qs, adv, foc, F, zone_neutre="Middle") -> list:
    """Trois lignes « - [ ] » du bloc « Après sauvegarde, vérifie » (utilisateur, 09/12) : meneur (PG) de chaque quart, cible de
    l'Intense, zones différentes de Middle. Fonction pure, générée depuis les tableaux de la fiche."""
    intense = [a for a in adv if foc[a["nom"]][0] >= 4]
    hors = [a for a in adv if foc[a["nom"]][1] != zone_neutre]
    zn = f"{zone_neutre} ({F['zones_ecran'][zone_neutre]})"
    return ["- [ ] Meneur (PG) : " + ", ".join(f"{q} {cinq[q]['PG']}" for q in qs),
            ("- [ ] Intense (4) : " + ", ".join(f"{a['nom']} ({a['poste']})" for a in intense)
             + (" seul" if len(intense) == 1 else "") + " ; Normal (3) pour les autres") if intense
            else "- [ ] Intense : aucun ; Normal (3) pour tous",
            ("- [ ] Zones autres que Middle : " + ", ".join(f"{a['nom']} {foc[a['nom']][1]} ({F['zones_ecran'][foc[a['nom']][1]]})"
                                                           for a in hors) + f" ; {zn} pour les autres") if hors
            else f"- [ ] Zones : {zn} pour tous"]


def annexe_jeunes(donnees, cfg, cinq, ref, jeunes) -> list:
    """Lignes de l'annexe : règle des jeunes, minutes, bonus attendu, fit perdu par quart (avant = référence, après = retenu)."""
    F, J = cfg["fiche"], cfg["fiche"]["jeunes_ligue"]
    avant, apres = minutes_jeunes(ref, donnees, cfg), minutes_jeunes(cinq, donnees, cfg)
    drapeau = all(j.get("academie") is not None for j in donnees["joueurs"])
    L = [f"### Jeunes de l'académie ({F['jeune_age_max']} ans ou moins, "
         + ("`silver.bv_players.academy_junior`" if drapeau else "drapeau `academy_junior` absent des données : âge seul") + ")"]
    if donnees["match"]["kind"] not in J["competitions"]:
        return L + [f"- {donnees['match']['kind'].capitalize()} : la règle des jeunes vaut en ligue seulement ; jeunes à fit égal. "
                    f"Minutes de jeunes : {apres}.", ""]
    bonus = min(apres, J["plafond_minutes_semaine"]) * F["bonus_jeune_par_minute"]
    L += [f"- Règle (décision de l'utilisateur du 03/12) : un jeune entre en {' ou '.join(J['quarts'])} seulement, "
          f"{J['max_par_quart']} au plus par quart, si la perte de fit du quart ≤ {str(J['perte_fit_max']).replace('.', ',')} "
          "par rapport à la meilleure composition ; Q1, Q4 et prolongation : à fit égal seulement."]
    c = lambda x: str(round(float(x), 1)).replace(".", ",")  # noqa: E731
    # 09/12 : la référence est la meilleure composition sur Q1-Q4 ; avec les jeunes, Q2 et Q3 peuvent s'échanger des joueurs, donc
    # un quart peut gagner du fit (fiche BC Gelrode : Q2 perdu 1,0, Q3 gagné 1,0, total 0,0) : perte signée et total des quarts.
    for q, x in jeunes.items():
        L.append(f"- {q} : {', '.join(x['jeunes']) or 'aucun jeune'} — fit {c(x['fit'])} contre {c(x['ref'])} dans la référence, "
                 + (f"perdu {c(x['perte'])}." if x["perte"] > 0 else f"gagné {c(-x['perte'])}." if x["perte"] < 0 else "perte 0,0."))
    if len(jeunes) > 1:
        tf, tr = sum(x["fit"] for x in jeunes.values()), sum(x["ref"] for x in jeunes.values())
        L.append(f"- {' + '.join(jeunes)} : fit {c(tf)} contre {c(tr)} dans la référence, perte {c(abs(tr - tf)) if round(tr - tf, 1) else '0,0'}"
                 + (" (gain)" if round(tr - tf, 1) < 0 else "") + " ; un quart peut gagner quand des joueurs changent de quart.")
    L += [f"- Minutes de jeunes (Q1-Q4) : {apres} (meilleur fit seul : {avant}) ; bonus attendu {bonus:,} ".replace(",", " ")
          + f"({F['bonus_jeune_par_minute']} par minute de ligue, M§10.1.3 ; plafond {J['plafond_minutes_semaine']} min "
          "par semaine de ligue, minutes des autres matchs de la semaine non comptées : inconnues) ; expérience plus vite jusqu'à "
          "21 ans (M§5.4), non chiffrée.", ""]
    return L


def sans_fatigue(donnees, cfg) -> bool:
    """22/12 : coupe sans fatigue ni blessure (nom connu et hors `coupes_sans_fatigue.sauf`) ; nom inconnu ou ligue : non."""
    m, C = donnees["match"], cfg["fiche"].get("coupes_sans_fatigue")
    return bool(C and m["kind"] == "coupe" and m.get("nom_coupe") and m["nom_coupe"] not in C["sauf"])


def reglages_joueurs(donnees, cfg, cinq, fat) -> tuple:
    """({nom: (Off. focus, Rôle, Tir, Agress.)} à l'écran, lignes « Anticipation ») : mêmes valeurs pour le rendu et les prévisions."""
    import reglages_ligue_basketvibe as rg  # 05/12 : écran 2 joueur par joueur
    F, quarts, joueurs = cfg["fiche"], cfg["tactique"]["quarts"], donnees["joueurs"]
    if donnees.get("preset"):  # 26/12 : réglages du preset ; leurre et relais si l'adversaire freine les marqueurs
        return pl.reglages_focus(donnees, cfg, cinq)[:2]
    RG, e2 = F.get("reglages"), F["ecran2_neutre"]
    if not RG:
        return {j["nom"]: (e2["off_focus"], e2["role"], e2["tir"], e2["agress"]) for j in joueurs}, []
    of_ = rg.off_focus(joueurs, cinq, quarts, RG)
    ant, plan_b = anticipation(donnees, cfg, cinq, of_)  # 09/12 : focus adverse déduit ; plan B appliqué s'il est conseillé
    of_.update(plan_b)
    ro_ = rg.role(joueurs, cinq, quarts, of_, RG)  # 09/12 : rétro 05/12 point 6
    if plan_b and F["anticipation"].get("leurre"):  # 22/12 : leurre et relais prennent aussi le Rôle ; les autres 5 passent à 4
        ro_ = {**{n: min(x, 4) for n, x in ro_.items()}, **plan_b}
    libre = F["coupes_sans_fatigue"]["agress"] if sans_fatigue(donnees, cfg) else None  # 22/12 : agressif partout, rien à payer
    return {j["nom"]: (of_[j["nom"]], ro_[j["nom"]], rg.tir(j, RG), libre or rg.agressivite(fat.get(j["nom"]), RG)) for j in joueurs}, ant


def rendre(donnees, cfg, cinq, ref=None, jeunes=None) -> str:
    ref, jeunes = ref or cinq, jeunes or {}
    F, R = cfg["fiche"], cfg["tactique"]
    quarts, prol, mpq = R["quarts"], R["prolongation"], R["minutes_par_quart"]
    m, maintenant = donnees["match"], _dt(donnees["maintenant"])
    jour, d, ce = _d(donnees["jour"]), _d(m["day"]), _dt(m["coup_envoi"])
    verrou = _dt(m.get("verrou")) or ce - dt.timedelta(minutes=15)
    e2 = F["ecran2_neutre"]
    RG = F.get("reglages")
    joueurs = fa.ordre_ecran(donnees["joueurs"])
    n = len(joueurs)
    adv = donnees["apercu"]
    foc = focus_adverses(donnees, cfg)
    dispo, exclus, fat = disponibles(donnees, cfg)
    releves = [_dt(j["releve"]) for j in donnees["joueurs"] if j.get("releve")]
    eff = "absent" if not releves else _hm(max(releves)) + (" (après la génération : forme et fatigue inconnues)" if max(releves) > maintenant else "")
    intense = [a for a, (f, _) in foc.items() if f >= R["focus_intense_max"]["niveau_min"]]
    parts = parts_tirs(donnees, cfg)
    lieu = "à domicile" if m.get("home") else "à l'extérieur"
    base = donnees.get("preset")  # 26/12
    changements = pl.composer(donnees, cfg)[1] if base else []
    L = [titre(m),
         f"Verrou : {JOURS[verrou.weekday()]} {verrou:%d/%m %H:%M} (match {ce:%H:%M}, {lieu}) — "
         f"preset de l'adversaire d'abord, puis saisie et sauvegarde du match ; {horizon_saisie.mention(verrou, maintenant)}",
         f"Adversaire : {m['opponent']} (aperçu du {_hm(adv[0]['export'])} : {len(adv)} joueurs) — "
         + (f"Intense sur {intense[0]} (plus gros volume de tirs), Normal ailleurs" if intense else "Normal pour tous (parts de tirs inconnues)"),
         f"<!-- généré le {maintenant:%Y-%m-%d %H:%M} Paris ; effectif capturé {eff} ; aperçu adverse {_hm(adv[0]['export'])} -->",
         *(pl.tete(donnees, changements, *pl.reglages_focus(donnees, cfg, cinq)[2:], trop=pl.depassements(donnees, cfg, cinq)) if base else []),
         "## À saisir", "### Écran 1 — Composition", "| | " + " | ".join(POSTES) + " |", "|---" * 6 + "|"]
    L += [f"| {q} | " + " | ".join(fa.va.echapper(cinq[q][s]) for s in POSTES) + " |" for q in quarts + [prol]]
    L += ["### Écran 2 — Consignes",
          "| Joueur | Poste | " + " | ".join(quarts) + f" | {prol} | Min | Off. focus | Rôle | Tir | Agress. |", "|---" * 12 + "|"]
    mins = {}
    reg, ant = reglages_joueurs(donnees, cfg, cinq, fat)
    for j in joueurs:
        cases = [next((s for s, x in cinq[q].items() if x == j["nom"]), "—") for q in quarts + [prol]]
        mins[j["nom"]] = sum(c != "—" for c in cases[:len(quarts)]) * mpq
        o_, r_, t_, a_ = reg[j["nom"]]
        L.append(f"| {fa.va.echapper(j['nom'])} | {j['poste']} | " + " | ".join(cases) + f" | {mins[j['nom']]} | {o_} | {r_} | {t_} | {a_} |")
    L += ["### Écran 3 — Adversaires", "| Adversaire | Poste | Focus défensif (1-5) | Zone |", "|---|---|---|---|"]
    L += [f"| {fa.va.echapper(a['nom'])} | {a['poste']} | {foc[a['nom']][0]} | {foc[a['nom']][1]} ({F['zones_ecran'][foc[a['nom']][1]]}) |" for a in adv]
    L += ["## Après sauvegarde, vérifie",
          f"- [ ] Min : {fa._minutes_groupees(mins)}",
          ("- [ ] Off. focus, Rôle, Tir et Agress. joueur par joueur comme le tableau" if RG and RG.get("role") else
           f"- [ ] Off. focus, Tir et Agress. joueur par joueur comme le tableau ; Rôle {e2['role']} pour les {n}" if RG else
           f"- [ ] Off. focus {e2['off_focus']}, Rôle {e2['role']}, Tir {e2['tir']}, Agress. {e2['agress']} pour les {n}")
          + ("" if base else f" ; aucun joueur à plus de {R['minutes_max']['valeur']} min") + (" ; " if base else ", ") + "5 joueurs différents par quart",
          *verifs_ecrans(cinq, quarts + [prol], adv, foc, F),  # 09/12 (utilisateur) : meneur, Intense, zones hors Middle
          "## À exporter ensuite",
          f"La page du match {m['opponent']} ({d:%d/%m}) une fois sauvegardé, avant {verrou:%H:%M} ; après le match, la page du match.",
          "---", "## Annexe — pourquoi", "",
          "Fiche générée par `pipelines/fiche_ligue_basketvibe.py` (aucun agent) ; règles : `docs/attentes/jeux/basketvibe.yaml` "
          "(`fiche_ligue`, `tactique`).", "",
          *(ant + [""] if ant else []),  # 09/12 : raisonnement et plan B en annexe (FORME_FICHE, que_faire_blocs.ANTICIPATION)
          *annexe_reglages(donnees, cfg, reg, fat, foc),
          *(annexe_preset(donnees, exclus) if base else [
          "### Composition (somme de `fit_with_form` maximale, `gold.bv_slot_fit`)",
          f"- Somme Q1-Q4 : {somme_fit(cinq, donnees['fit'], quarts)} sur 20 emplacements ; prolongation : "
          f"{somme_fit(cinq, donnees['fit'], [prol])}. Emplacement permis si `height_eff` ≥ {R['height_eff_min']['valeur']} ; "
          f"{R['minutes_max']['valeur']} min au plus ; départage : jeune de l'académie à fit égal, puis âge, puis nom.",
          f"- Exclus : {'; '.join(f'{k} ({v})' for k, v in exclus.items()) or 'aucun'}."]),
          ""]
    if not base and (bm := bonus_matchs(donnees, cfg)):
        L[-1:-1] = ["- Matchs joués (points ajoutés au fit pour départager, 60 jours) : " + ", ".join(
            f"{n} {x:+.1f}".replace(".", ",").replace("-", "−") for n, x in sorted(bm.items(), key=lambda z: -z[1])) + " (utilisateur 22/12)."]
    M = F.get("marqueurs")
    if not base and M and RG and (top := meilleurs_marqueurs(cinq, donnees, cfg)):
        compte = {q: sum(x in top for x in cinq[q].values()) for q in quarts}
        L[-1:-1] = [f"- Marqueurs ({', '.join(top)}) sur le terrain : " + ", ".join(f"{q} {x}" for q, x in compte.items())
                    + f" ; {M['par_quart']} au moins par quart (utilisateur 22/12)"
                    + ("" if min(compte.values()) >= M["par_quart"] else " — **impossible à fit égal**") + "."]
    L += pv.lignes(pv.prevoir(donnees, cfg, reg, foc, mins) if RG else [])
    L += [] if base else annexe_jeunes(donnees, cfg, cinq, ref, jeunes)
    L += ["### Fatigue estimée au coup d'envoi (relevé − (0,5 + 10 %) par nuit ; > "
          f"{R['fatigue']['seuil_remplacer']} = {'un quart de moins' if base else 'hors du cinq'})"]
    for j in joueurs:
        e = fat[j["nom"]]
        if e is None:
            L.append(f"- {j['nom']} : inconnue ({fa._releve(j, maintenant).split(' : ', 1)[1]})")
        else:
            L.append(f"- {j['nom']} {str(float(j['fatigue'])).replace('.', ',')} → {str(e).replace('.', ',')} "
                     f"(relevé {_hm(j['releve'])}, forme {j.get('forme')})")
    # 09/12 : lignes « 3 partout » et « Perimeter pour tous » supprimées (périmées depuis les réglages du 05/12)
    L += ["", "### Écran 3 — focus (plus gros volume de tirs)",
          "- " + (f"Intense sur {intense[0]} ({str(parts[intense[0]]).replace('.', ',')} % des tirs en moyenne) ; "
                  if intense else "parts de tirs inconnues : Normal pour tous ; ")
          + "aucun Light ; zones : voir « Écran 2 et zones »." if RG else
          "- Écran 2 : aucune règle sourcée → 3 partout (neutre, à décider) ; zone neutre pour tous."]
    L += annexe_tirs(donnees, cfg, parts) + ["Aucun achat, vente ni enchère."]
    return "\n".join(L) + "\n"


def anticipation(donnees, cfg, cinq, of_) -> tuple:
    """09/12 (consigne de l'utilisateur) : section « Anticipation » — pour chaque joueur de la composition à Off. focus 5 ou
    ≥ pts36_min pts/36 : indice de neutralisation de l'adversaire (DÉDUIT, pipelines/neutralisation_basketvibe.py), perte possible
    s'il prend un Intense (acquis du Match Engine, ordre de grandeur) et plan B de répartition de l'Off. focus. Le plan B n'est
    appliqué aux tableaux que si l'adversaire neutralise plus que la ligue (IC de son indice sous la moyenne du témoin).
    Rend (lignes, {nom: Off. focus du plan B appliqué})."""
    import neutralisation_basketvibe as nb
    import reglages_ligue_basketvibe as rg
    A, RG = cfg["fiche"].get("anticipation"), cfg["fiche"]["reglages"]
    if not A:
        return [], {}
    quarts = cfg["tactique"]["quarts"]
    p36 = {j["nom"]: rg.pts36(j, RG) for j in donnees["joueurs"]}
    dans = {n: [q for q in quarts if n in cinq[q].values()] for n in p36}
    vises = [n for n in p36 if dans[n] and (of_.get(n) == A["off_focus"] or (p36[n] is not None and p36[n] >= A["pts36_min"]))]
    if not vises:
        return [], {}
    neu = donnees.get("neutralisation") or {}
    ind, tem = neu.get("indice"), neu.get("temoin")
    verdict = nb.verdict(ind, tem) if ind and tem else "inconnu"
    conseille = verdict == "neutralise plus que la ligue"
    E = A["effet_intense"]
    v = lambda x: "inconnu" if x is None else str(round(float(x), 1)).replace(".", ",")  # noqa: E731
    L = ["### Anticipation — focus adverse sur nos marqueurs (déduit)",
         "- Les réglages se saisissent avant le match : le plan B est une répartition de l'Off. focus saisie maintenant, "
         "pas une correction en cours de match.",
         (f"- Indice de neutralisation (déduit) : {nb.resume(ind, tem)}." if ind and tem else
          "- Indice de neutralisation : inconnu (matchs de l'adversaire absents de la base) → plan A gardé."),
         f"- Perte possible si Intense : {v(E['estime'])} pts/36 [{v(E['bas'])} ; {v(E['haut'])}] ({E['n']}) — {E['source']}.",
         "Anticipation (hypothèse) : plan B " + ("**appliqué aux tableaux** (l'adversaire neutralise plus que la ligue) — "
                                                 if conseille else f"non appliqué ({verdict}), les tableaux gardent le plan A — ")
         + "focus adverse déduit, jamais observé (aucune page ne l'enregistre) ; détail par joueur ci-dessous."]
    plan_b = {}
    for n in sorted(vises, key=lambda x: (-(p36[x] or 0), x)):
        reprend = {}
        for q in dans[n]:
            connus = [x for x in cinq[q].values() if x != n and p36.get(x) is not None]
            # plan B d'avant le 22/12 : relais hors des joueurs visés (répartir) ; leurre : le deuxième marqueur, visé ou non
            autres = connus if A.get("leurre") else [x for x in connus if x not in vises] or connus
            if autres:
                b = max(autres, key=lambda x: (p36[x], x))
                reprend.setdefault(b, []).append(q)
        b = max(reprend, key=lambda x: (len(reprend[x]), p36[x], x)) if reprend else None
        pb = A["plan_b_off_focus"]
        apres = None if p36[n] is None else p36[n] + E["estime"]
        if A.get("leurre"):  # 22/12 (utilisateur) : le marqueur visé sert de leurre, le relais prend le jeu
            relais = {b: A["relais"]}
            if donnees.get("preset") and b:  # 26/12 : un relais par quart ; 4 s'il partage un quart avec le premier relais
                relais.update({x: A["relais"] - any(b in cinq[q].values() for q in qs) for x, qs in reprend.items() if x != b})
            texte_b = f"{n} Off. focus et Rôle {A['leurre']} (leurre), " + ", ".join(f"{x} Off. focus et Rôle {k}" for x, k in relais.items())
        else:
            texte_b = f"{n} Off. focus {min(of_.get(n), pb)}, {b} Off. focus {max(of_.get(b), pb)}" if b else ""
        ligne = (f"- {n} (Off. focus {of_.get(n)}, {v(p36[n])} pts/36 de ligue) : si Intense, ≈ {v(apres)} pts/36"
                 + (f" [{v(p36[n] + E['bas'])} ; {v(p36[n] + E['haut'])}]" if p36[n] is not None else "")
                 + (f" ; volume repris par {b} ({v(p36[b])} pts/36, {', '.join(reprend[b])}) ; plan B : {texte_b}" if b else " ; aucun relais connu (pts/36 inconnus)"))
        L.append(ligne)
        if conseille and b and A.get("leurre"):
            if not plan_b:  # un seul leurre : le meilleur marqueur ; les autres gardent le plan A
                plan_b = {n: A["leurre"], **relais}
        elif conseille and b:
            plan_b[n] = min(of_.get(n), pb)
            plan_b[b] = max(plan_b.get(b, of_.get(b)), pb)
    return L, plan_b


def annexe_preset(donnees, exclus) -> list:
    """26/12 : d'où viennent le cinq et les réglages ; « Exclus » ne cite que les blessés (un joueur fatigué joue un quart de moins)."""
    p = donnees["preset"]
    return [f"### Composition et réglages : preset « {p['nom']} » (utilisateur 26/12, `fiche_ligue.preset`)",
            "- Cinq, minutes, Off. focus, Rôle, Tir et Agress. recopiés ; changés seulement pour un blessé, un partant, un joueur fatigué ou un "
            "adversaire qui freine les meilleurs marqueurs plus que la ligue (leurre et relais, voir Anticipation). "
            "Écart preset contre anciennes fiches du code : piste, pas preuve (docs/etudes/2026-12-26-fiches-contre-preset.md).",
            f"- Exclus : {'; '.join(f'{k} ({v})' for k, v in exclus.items() if v.startswith('blessé')) or 'aucun'}."]


def annexe_reglages(donnees, cfg, reg, fat, foc) -> list:
    """Annexe des réglages du 05/12 : une ligne par joueur (fatigue, pts/36, Trois − Deux) et par adversaire (part de tirs à 3)."""
    import reglages_ligue_basketvibe as rg
    RG = cfg["fiche"].get("reglages")
    if not RG:
        return []
    v = lambda x: "inconnu" if x is None else str(round(float(x), 1)).replace(".", ",")  # noqa: E731
    v2 = lambda x: "inconnu" if x is None else f"{float(x):+.2f}".replace(".", ",").replace("-", "−")  # noqa: E731
    haut, bas = rg.bascules(RG["zone"])
    L = ["### Écran 2 et zones (règles de l'utilisateur du 05/12, `fiche_ligue.reglages`)",
         f"- Agress. : {rg.AGRESS_ECRAN(RG['agress']['cran_agressif'])} (agressive) si fatigue estimée ≤ {RG['agress']['fatigue_max']}, "
         f"sinon {rg.AGRESS_ECRAN(RG['agress']['cran_equilibre'])} — {RG['agress']['source']}",
         f"- Off. focus : par quart, {RG['off_focus']['primary']} au meilleur pts/36 de ligue des cinq, {RG['off_focus']['low']} au plus "
         f"faible ; moins de {RG['off_focus']['min_minutes']} min = inconnu (3)",
         "- Tir : écart Trois points − Deux points ≥ 10 → 5, ≥ 5 → 4, ≤ −5 → 2, ≤ −10 → 1, sinon 3 (paliers fixés par Claude le 05/12)"
         + (" ; PF et C plafonnés à 3, à 2 si Deux points ≥ Trois points (tir à 2 au cercle : Deux points, Athlétisme, taille, poids "
            "[M§7.1, skill basketvibe-tactique 07] ; utilisateur 09/12)" if RG["tir"].get("plafond_interieurs") else "")]
    if sans_fatigue(donnees, cfg):
        L[1] = (f"- Agress. : {cfg['fiche']['coupes_sans_fatigue']['agress']} pour tous : {donnees['match']['nom_coupe']}, coupe sans fatigue ni "
                "blessure [M§3.3, News du 21/12], donc aucun coût — 22/12")
    mes = RG["tir"].get("mesure") if any(j.get("adresse") is not None for j in donnees["joueurs"]) else None
    if mes:  # 22/12 : règles mesurées, les compétences ne servent que si le joueur a trop peu tiré
        L[-1] = (f"- Tir : points par tir à 3 moins points par tir à 2 ({mes['jours']} jours, tous matchs) : "
                 + ", ".join(f"≤ {v2(s)} → {x}" for s, x in mes["paliers"]) + f", au-dessus → {mes['au_dessus']} ; moins de {mes['min_tirs']} "
                 f"tirs à 2 ou à 3 : compétences, {mes['max_sans_preuve']} au plus — utilisateur 22/12, docs/etudes/2026-12-22-curseurs-et-defense.md")
        rm = RG["role"]["mesure"]
        L.append(f"- Rôle : classement des points par tir des joueurs alignés ({rm['min_tirs']} tirs ou plus) : meilleurs "
                 f"{' et '.join(map(str, rm['haut']))}, plus faibles {rm['bas'][0]}, meneur meilleur passeur {RG['role']['passeur']}, sinon "
                 f"{RG['role']['neutre']} — utilisateur 22/12")
    elif RG.get("role"):
        L.append(f"- Rôle : {RG['role']['passeur']} (passeur) pour le PG de la composition à la Passe la plus haute, "
                 f"{RG['role']['scoreur']} (scoreur) pour le Primary, sinon {RG['role']['neutre']} — {RG['role']['source']}")
    for j in fa.ordre_ecran(donnees["joueurs"]):
        o_, r_, t_, a_ = reg[j["nom"]]
        e = None if j.get("trois") is None or j.get("deux") is None else float(j["trois"]) - float(j["deux"])
        plaf = rg.plafond_tir(j, RG)
        if mes:
            p2, p3, p, t2, t3 = rg.points_par_tir(j)
            base = (f"points par tir 3 − 2 : {v2(p3 - p2)} ({t2:.0f} et {t3:.0f} tirs)" if rg.tir_mesure(j, RG) is not None else
                    f"trop peu de tirs ({t2:.0f} à 2, {t3:.0f} à 3), Trois − Deux {v(e)}")
            L.append(f"- {j['nom']} : fatigue estimée {v(fat.get(j['nom']))} → Agress. {a_} ; pts/36 {v(rg.pts36(j, RG))} → Off. focus {o_} ; "
                     f"{base} → Tir {t_} ; points par tir {v2(p).lstrip('+')}, Passe {v(j.get('passe'))} → Rôle {r_}")
            continue
        L.append(f"- {j['nom']} : fatigue estimée {v(fat.get(j['nom']))} → Agress. {a_} ; pts/36 {v(rg.pts36(j, RG))} → Off. focus {o_} ; "
                 f"Trois − Deux {v(e)} → Tir {t_}" + (f" (plafond {plaf}, {j['poste']})" if plaf < 5 else "")
                 + (f" ; Passe {v(j.get('passe'))} → Rôle {r_}" if RG.get("role") else ""))
    if donnees.get("preset"):  # 26/12 : réglages du preset ; restent la fatigue (lue par le plan) et les zones
        L = ["### Zones (`fiche_ligue.reglages.zone`)"] + [f"- {j['nom']} : fatigue estimée {v(fat.get(j['nom']))}" for j in
                                                            fa.ordre_ecran(donnees["joueurs"])]
    L.append(f"- Zone : Perimeter si part de tirs à 3 > {round(100 * haut, 1)} %, Rim si < {round(100 * bas, 1)} %, sinon Middle ; "
             f"moins de {RG['zone']['fga_min']} tirs = Middle — {(RG['zone'].get('seuils') or RG['zone'])['source']}")
    z = donnees.get("zones") or {}
    fga_min = float(RG["zone"]["fga_min"])

    def pas_assez(a):  # 28/12 (utilisateur) : Middle par défaut faute de tirs = dit en toutes lettres
        n = z.get(a["nom"])
        return ", pas assez de tirs" if not n or n[0] is None or float(n[0]) < fga_min else ""
    L += [f"- {a['nom']} : tirs à 3 {v(rg.part3(z.get(a['nom'])))} % ({int(z[a['nom']][0]) if a['nom'] in z else 0} tirs){pas_assez(a)} → {foc[a['nom']][1]}"
          for a in donnees["apercu"]]
    return L + [""]


def annexe_tirs(donnees, cfg, parts) -> list:
    """Lignes « plus gros volume de tirs » : fenêtre, nombre de matchs, part de chaque candidat."""
    W, m = cfg["fiche"]["intense"]["fenetre"], donnees["match"]
    if "tirs" not in donnees:
        return [f"- « Plus gros volume de tirs » : part figée dans l'aperçu (fenêtre non figée dans les données) ; matchs utilisés : "
                f"{int(any(v is not None for v in parts.values()))}."]
    f = fenetre_tirs(donnees, cfg)
    pa = parts_apercu(donnees, cfg)
    us = f["matchs"]
    lim = f"{_d(us[-1]['jour']):%d/%m} au {_d(us[0]['jour']):%d/%m}" if us else ""
    tete = {"saison": f"saison courante, matchs officiels (ligue, coupe) de {m['opponent']} du {lim}",
            "dernier": f"**dernier match seul** (le {lim.split(' au ')[-1]} contre {us[0]['contre']}) : aucun joueur à "
                       f"{W['matchs_faible_min']} matchs joués ou plus dans la saison ({f['n']} match(s))" if us else "",
            "inconnu": f"aucun match officiel de {m['opponent']} dans la saison courante en base : parts inconnues"}[f["mode"]]
    L = [f"- « Plus gros volume de tirs » (part de tirs moyenne : FGA du joueur / FGA de l'équipe, moyenne sur les matchs qu'il a "
         f"joués ; candidat à {W['matchs_faible_min']} matchs joués au moins, {W['matchs_faible_min']} ou {W['matchs_min'] - 1} = "
         f"effectif faible ; source : {W['source']}) — fenêtre : {tete} ; matchs utilisés : {len(us)}."]
    pc = lambda x: str(x).replace(".", ",")  # noqa: E731
    cand = sorted(((n, p) for n, p in parts.items() if p is not None), key=lambda x: (-x[1], fa._cle_tri(x[0])))
    if cand:
        L.append("- Candidats : " + " ; ".join(
            f"{n} {pc(p)} % ({pa[n][1]} matchs" + (", **effectif faible**" if f["mode"] == "saison" and pa[n][1] < W["matchs_min"] else "")
            + ")" for n, p in cand) + ".")
    tout = f["parts"]
    trouve = lambda nom: next((v for k, v in sorted(tout.items()) if k == nom or k.endswith(" " + nom)), None)  # noqa: E731
    ind = indisponibles(donnees, cfg)
    D = cfg["fiche"]["intense"]["disponibilite"]
    if ind:
        L.append(f"- Écartés de l'Intense (joués dans moins de {D['joues_min']} des {D['derniers']} derniers matchs de leur équipe ; "
                 f"source : {D['source']}) : " + " ; ".join(f"{n} ({k} sur {r})" for n, (k, r) in sorted(ind.items(), key=lambda x: fa._cle_tri(x[0])))
                 + ".")
    ecart = sorted((n for n, p in parts.items() if p is None and n not in ind and trouve(n)), key=fa._cle_tri)
    absents = sorted((n for n, p in parts.items() if p is None and n not in ind and not trouve(n)), key=fa._cle_tri)
    if ecart:
        L.append(f"- Écartés (moins de {W['matchs_faible_min']} matchs joués) : "
                 + " ; ".join(f"{n} {pc(trouve(n)[0])} % ({trouve(n)[1]} match(s))" for n in ecart) + ".")
    if absents:
        L.append("- Aucun match joué dans la fenêtre : " + ", ".join(absents) + ".")
    return L


# ---- Lecture de la base (seule fonction qui la touche) ---------------------------------------------------------------------

def lire_donnees(jour: dt.date, cle: str, maintenant: dt.datetime, executer=None) -> dict:
    """Données de la fiche telles qu'en base avant `maintenant` (heure de Paris) ; dict sérialisable (JSON)."""
    if executer is None:
        import sql as sqlmod
        executer = sqlmod.executer

    def lignes(q):
        cols, rows = executer(q)
        return [dict(zip(cols, r)) for r in rows]

    lit = lambda s: "'" + str(s).replace("'", "''") + "'"  # noqa: E731
    av = lit(maintenant.isoformat(timespec="minutes"))
    s = lambda v: None if v is None else str(v)  # noqa: E731
    fx = lignes("select fixture_id, team_id, competition_kind, extras ->> 'competition_nom' as nom_coupe, round_no, day, scheduled_at at time zone 'Europe/Paris' as coup_envoi, "
                "(extras ->> 'verrou_at')::timestamptz at time zone 'Europe/Paris' as verrou, home, opponent from core.fixture "
                f"where game = 'basketvibe' and competition_kind in ('ligue', 'coupe') and day between {lit(jour - dt.timedelta(days=10))} "
                f"and {lit(jour + dt.timedelta(days=10))} order by scheduled_at")
    for f in fx:  # coup d'envoi absent : 20:00 (etat_jour.matchs.ligue.coup_envoi_defaut)
        f["coup_envoi"] = f["coup_envoi"] or f"{str(f['day'])[:10]}T20:00:00"
    match = next((f for f in fx if fa.cle_de(f["opponent"], _d(f["day"])) == cle), None)
    if match is None:
        raise LookupError(f"aucun match de ligue ou de coupe de clé {cle} dans core.fixture (±10 jours autour du {jour})")
    ids = ", ".join(lit(f["fixture_id"]) for f in fx)
    cap = {r["fixture_id"]: r for r in lignes(
        "select substring(endpoint from '/([0-9a-f-]{36})/') as fixture_id, "
        "max(captured_at at time zone 'Europe/Paris') filter (where endpoint ~ '/preview$') as apercu, "
        "max(captured_at at time zone 'Europe/Paris') filter (where endpoint ~ '/(period-box|play-by-play)$') as page, "
        "max(captured_at at time zone 'Europe/Paris') filter (where endpoint ~ '/preview$' and body->>'kind' = 'finished') "
        "as apercu_fini from silver.bv_api "
        f"where endpoint ~ '^/(fixtures|cup-fixtures)/' and substring(endpoint from '/([0-9a-f-]{{36}})/') in ({ids}) "
        f"and captured_at at time zone 'Europe/Paris' < {av} group by 1")}
    # 04/12 : la page Équipe du club est typée « club » depuis le 03/12 (« roster » jusqu'au 02/12) et les pages « club » comprennent
    # aussi celles des adversaires : le Roster = dernière capture qui donne l'effectif (forme, fatigue) de NOTRE équipe.
    roster_cap = lignes("select max(r.captured_at at time zone 'Europe/Paris') as c from silver.bv_player_daily p "
                        "join bronze.raw_pages r on r.id = p.capture_id "
                        f"where p.team_id = {lit(match['team_id'])} and r.captured_at at time zone 'Europe/Paris' < {av}")[0]["c"]
    roster = lignes(
        "with c as (select p.*, r.captured_at at time zone 'Europe/Paris' as paris from silver.bv_player_daily p "
        f"join bronze.raw_pages r on r.id = p.capture_id where p.team_id = {lit(match['team_id'])} "
        f"and p.day between {lit(jour - dt.timedelta(days=7))} and {lit(jour)}), j as (select max(day) d from c) "
        "select distinct on (c.player_id) c.player_id, c.name, c.position, c.age, c.form, c.fatigue, c.injury_return_on, c.paris, c.two_point, c.three_point, c.passing, "
        "(select bp.academy_junior from silver.bv_players bp where bp.player_id = c.player_id) as academie from c "
        "where c.day = (select d from j) order by c.player_id, c.paris desc")
    preset = pl.lire(lignes, av, charger_config()["fiche"]["preset"]["nom"],
                     {str(r["player_id"]): fa.nom_court(r["name"]) for r in roster if r.get("player_id")})
    fit = {}
    for h in lignes("select name, slot, height_eff, fit_with_form from gold.bv_slot_fit"):
        fit.setdefault(fa.nom_court(h["name"]), {})[h["slot"]] = {
            "height_eff": None if h["height_eff"] is None else float(h["height_eff"]),
            "fit_with_form": None if h["fit_with_form"] is None else float(h["fit_with_form"])}
    kind = match["competition_kind"]
    # Page match-tactics (même source que gold.bv_saisie_adversaires, qui ne garde que la dernière) : la plus récente avant `maintenant`.
    apercu = lignes(
        "with mt as (select r.captured_at at time zone 'Europe/Paris' as export_paris, r.payload -> 'body' as b from bronze.raw_pages r "
        f"where r.game = 'basketvibe' and r.source_url ~ {lit('/' + match['fixture_id'] + '/match-tactics$')} "
        f"and r.captured_at at time zone 'Europe/Paris' < {av} order by r.captured_at desc limit 1) "
        "select p ->> 'last_name' as adversaire, p ->> 'position' as poste, mt.export_paris from mt, jsonb_array_elements("
        "case when (mt.b ->> 'is_home')::boolean then mt.b -> 'preview' -> 'away_players' else mt.b -> 'preview' -> 'home_players' end) p "
        "order by array_position(array['PG','SG','SF','PF','C'], p ->> 'position'), p ->> 'last_name'")
    tirs = lire_tirs(match["opponent"], match["day"], lignes)
    # 05/12 : pts/36 de ligue de nos joueurs (saison du dernier match de ligue terminé) et tirs (fga, fg3a) des adversaires de l'aperçu
    j_ = lit(str(match["day"])[:10])
    pts = {r["name"]: {"pts": float(r["pts"] or 0), "mins": float(r["mins"] or 0)} for r in lignes(
        "with s as (select season_id from silver.bv_matches where competition = 'league' and status = 'finished' "
        f"and match_day < {j_} order by match_day desc limit 1) "
        "select p.name, sum(p.pts) as pts, sum(p.min) as mins from silver.bv_match_player_stats p join silver.bv_matches m "
        "on m.fixture_id = p.fixture_id where p.is_mine and p.period = 0 and m.competition = 'league' and m.status = 'finished' "
        f"and m.match_day < {j_} and m.season_id = (select season_id from s) group by p.name")}
    # 22/12 : adresse au tir de nos joueurs (réussis, tentés) sur les derniers jours, tous matchs (reglages.tir.mesure, role.mesure)
    nj = int(charger_config()["fiche"]["reglages"]["tir"]["mesure"]["jours"])
    adresse = {r["name"]: {k: float(r[k] or 0) for k in ("r2", "t2", "r3", "t3")} for r in lignes(
        "select p.name, sum(p.fgm - p.fg3m) as r2, sum(p.fga - p.fg3a) as t2, sum(p.fg3m) as r3, sum(p.fg3a) as t3 "
        "from silver.bv_match_player_stats p join silver.bv_matches m on m.fixture_id = p.fixture_id where p.is_mine and p.period = 0 "
        f"and m.status = 'finished' and m.match_day < {j_} and m.match_day >= {lit(_d(match['day']) - dt.timedelta(days=nj))} group by p.name")}
    # 22/12 : mêmes matchs un par un avec les réglages joués (prévisions) ; crans de la base 0-4 → écran 1-5
    historique = {}
    for r in lignes(
            "select p.name, p.min, p.fga, p.fg3a, p.eval, (d.v ->> 'role_tier')::int + 1 as role, (d.v ->> 'offensive_focus_tier')::int + 1 as focus, "
            "(d.v ->> 'shot_tier')::int + 1 as tir from silver.bv_match_tactics t join silver.bv_my_team me on me.team_id = t.team_id "
            "join silver.bv_matches m on m.fixture_id = t.fixture_id cross join lateral jsonb_array_elements(t.player_directives) d(v) "
            "join silver.bv_match_player_stats p on p.fixture_id = t.fixture_id and p.period = 0 and p.player_id::text = d.v ->> 'player_id' "
            f"where m.status = 'finished' and p.min >= 10 and m.match_day < {j_} and m.match_day >= {lit(_d(match['day']) - dt.timedelta(days=nj))}"):
        historique.setdefault(r["name"], []).append({k: None if r[k] is None else float(r[k]) for k in ("min", "fga", "fg3a", "eval", "role", "focus", "tir")})
    a_ = lit(match["opponent"])
    t3 = lignes(
        "with o as (select fixture_id, season_id, match_day from silver.bv_matches where competition in ('league', 'cup') "
        f"and status = 'finished' and {a_} in (home_team, away_team) and match_day < {j_}), "
        "s as (select season_id from o order by match_day desc limit 1) "
        "select p.name, sum(p.fga) as fga, sum(p.fg3a) as fg3a, sum(p.fgm) as fgm, sum(p.fg3m) as fg3m from o join silver.bv_match_player_stats p "
        f"on p.fixture_id = o.fixture_id and p.period = 0 and p.team = {a_} and p.min > 0 "
        "where o.season_id = (select season_id from s) group by p.name")
    # 09/12 : indice de neutralisation de l'adversaire (déduit), requêtes courtes par semaine, l'une après l'autre
    import neutralisation_basketvibe as nb
    A = nb.charger_config()
    nd = nb.lire(match["day"], executer)
    neutralisation = {"indice": nb.indice(nd, match["opponent"], A), "temoin": nb.temoin(nd, A)}
    zones, adresse_adv = {}, {}
    for a in apercu:
        x = next((r for r in t3 if r["name"] == a["adversaire"] or str(r["name"]).endswith(" " + str(a["adversaire"]))), None)
        if x is not None:
            zones[a["adversaire"]] = (float(x["fga"] or 0), float(x["fg3a"] or 0))
            f_, t_, f3, t3_ = (float(x[k] or 0) for k in ("fgm", "fga", "fg3m", "fg3a"))
            adresse_adv[a["adversaire"]] = {"r2": f_ - f3, "t2": t_ - t3_, "r3": f3, "t3": t3_}
    return {
        "jour": jour.isoformat(), "cle": cle, "maintenant": maintenant.isoformat(timespec="minutes"),
        "match": {"fixture_id": match["fixture_id"], "kind": kind, "round_no": match["round_no"], "day": s(match["day"]),
                  "coup_envoi": s(match["coup_envoi"]), "verrou": s(match["verrou"]), "opponent": match["opponent"], "home": bool(match["home"]),
                  "nom_coupe": match["nom_coupe"]},
        "officiels": [{"fixture_id": f["fixture_id"], "kind": f["competition_kind"], "day": s(f["day"]), "coup_envoi": s(f["coup_envoi"]),
                       "opponent": f["opponent"], "apercu": s((cap.get(f["fixture_id"]) or {}).get("apercu")),
                       "page": s((cap.get(f["fixture_id"]) or {}).get("page")),
                       "apercu_fini": s((cap.get(f["fixture_id"]) or {}).get("apercu_fini"))} for f in fx],
        "roster_capture": s(roster_cap),
        "tirs": tirs,
        "joueurs": [{"nom": fa.nom_court(r["name"]), "poste": r["position"], "age": r["age"], "forme": r["form"],
                     "academie": r["academie"],
                     "fatigue": None if r["fatigue"] is None else float(r["fatigue"]), "blesse_jusqu_au": s(r["injury_return_on"]),
                     "releve": s(r["paris"])[:16] if r["paris"] else None,
                     "deux": r.get("two_point"), "trois": r.get("three_point"), "passe": r.get("passing"),
                     "adresse": adresse.get(r["name"]) or {}, "historique": historique.get(r["name"]) or [],
                     "pts_ligue": (pts.get(r["name"]) or {}).get("pts"), "min_ligue": (pts.get(r["name"]) or {}).get("mins")} for r in roster],
        "zones": zones, "adresse_adv": adresse_adv,
        "neutralisation": neutralisation,
        "fit": fit, "preset": preset,
        "apercu": [{"nom": r["adversaire"], "poste": r["poste"], "export": s(r["export_paris"])[:16]} for r in apercu],
    }


lire_tirs = vt.lire_tirs  # calcul commun au validateur (volume_tirs_basketvibe.py)


def chemin_sortie(jour: dt.date, cle: str, kind: str, base=BASE) -> Path:
    return Path(base) / "briefs" / f"{jour.isoformat()}-tactique{'-coupe' if kind == 'coupe' else ''}-{cle}.md"


def main(argv) -> int:
    opt = lambda k: argv[argv.index(k) + 1] if k in argv else None  # noqa: E731
    if opt("--donnees"):
        donnees = json.loads(Path(opt("--donnees")).read_text(encoding="utf-8"))
    elif len(argv) < 2 or argv[0].startswith("-"):
        print(__doc__)
        return ILLISIBLE
    else:
        jour, cle = dt.date.fromisoformat(argv[0]), argv[1]
        if opt("--maintenant"):
            maintenant = dt.datetime.fromisoformat(opt("--maintenant"))
        else:
            from heure_paris import paris
            maintenant = paris().replace(tzinfo=None, second=0, microsecond=0)
        try:
            donnees = lire_donnees(jour, cle, maintenant)
        except BaseException as x:  # noqa: BLE001 - SystemExit de sql.py sans accès
            print(f"FICHE DE LIGUE NON GÉNÉRÉE : données illisibles ({str(x)[:160]})")
            return ILLISIBLE
    if opt("--figer"):
        Path(opt("--figer")).write_text(json.dumps(donnees, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    code, texte = generer(donnees, charger_config())
    if code:
        print(texte)
        return code
    sortie = Path(opt("--sortie")) if opt("--sortie") else chemin_sortie(_d(donnees["jour"]), donnees["cle"], donnees["match"]["kind"])
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(texte, encoding="utf-8")
    if not opt("--donnees"):  # conseils exécutables (étape 1d-i bis) ; données figées : aucun conseil écrit
        cfg = charger_config()
        cinq, _, jeunes = plan(donnees, cfg)
        ids = cs.enregistrer(conseils_fiche(donnees, cfg, cinq, jeunes), fa.jour_conseil(donnees, fa.aujourdhui_paris()), "fiche_ligue")
        print("conseils : " + (", ".join(ids) or "aucun réglage hors neutre"))
    print(sortie.relative_to(RACINE) if sortie.is_relative_to(RACINE) else sortie)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
