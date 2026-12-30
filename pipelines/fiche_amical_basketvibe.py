"""Fiche d'amical BasketVibe générée par le code (étape 1b, 02/12/2026) : l'agent tactique ne fait plus les amicaux.

  python -I pipelines/fiche_amical_basketvibe.py <jour AAAA-MM-JJ> <cle_match> [--maintenant AAAA-MM-JJTHH:MM]
  python -I pipelines/fiche_amical_basketvibe.py --donnees f.json (données figées)
                                                [--sortie chemin.md] [--figer f.json]

- <cle_match> : clé de fichier de etat_jour (`<adversaire en slug>-<jj-mm>`, ex. hannover-gamblers-03-12).
- Sortie : outputs/basketvibe/briefs/<jour>-tactique-amical-<cle>.md (forme : que_faire_blocs.controle_forme_fiche, R-10).
- lire_donnees() est la seule fonction qui lit la base (dict sérialisable, figé en JSON par --figer pour les tests) ;
  generer(donnees, ...) est pure : mêmes données, même fiche.
- Règles : docs/attentes/jeux/basketvibe.yaml, blocs `fiche_amical` (neutre, jeunes, ménagés, postes) et `tactique` (quarts,
  minutes, taille). Test : aujourdhui.test_en_cours (file d'expériences + registre fait-*), jamais choisi ici.
- 16/12 : test E3 niveau A (Primary à chaque quart) : Primary choisis par primaires() parmi les joueurs de la composition
  (pts/36 de la saison de ligue, ≥ 60 min, puis minutes) ; au plus deux ; tout le reste neutre (Rôle 3).
- 28/12 (utilisateur) : nos réglages de ligue joueur par joueur, puis le test par-dessus ; E2 niveau A : deux tireurs à Tir 5 (tireurs).
- Porte : pas de fiche tant que la page du dernier amical joué n'est pas en base (« Étape 0 : exporte la page de l'amical … »).
Code retour : 0 fiche écrite, 3 porte fermée (Étape 0), 1 génération impossible, 2 données illisibles.
Tests : pipelines/test_fiche_amical_basketvibe.py (fixtures pipelines/jeu_essai/fiche_amical/, sans base).
"""
import datetime as dt
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calcul_reglages_basketvibe as cr  # noqa: E402  (28/12)
import conseils_basketvibe as cs  # noqa: E402  (conseils exécutables, étape 1d-i bis)
import experiences_deduites as xd  # noqa: E402  (15/12 : colonnes du compteur corrigé)
import horizon_saisie  # noqa: E402  (15/12 : règle d'horizon de la saisie, copie unique)
import validateur as va  # noqa: E402  (18/12 : echapper, « | » dans un nom de tableau)

RACINE = Path(__file__).resolve().parent.parent
BASE = RACINE / "outputs" / "basketvibe"
CONFIG = RACINE / "docs" / "attentes" / "jeux" / "basketvibe.yaml"
POSTES = ["PG", "SG", "SF", "PF", "C"]
JOURS = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
PORTE, IMPOSSIBLE, ILLISIBLE = 3, 1, 2


class Impossible(Exception):
    """Génération impossible (test non pris en charge, emplacements non couverts) : aucune fiche, une alerte."""


# ---- Outils ----------------------------------------------------------------------------------------------------------------

def slug(s) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def cle_de(adversaire, jour) -> str:
    """Même clé que etat_jour._cle_fichier : adversaire en slug puis jj-mm."""
    return f"{slug(adversaire)}-{jour:%d-%m}"


def _dt(v):
    return None if v in (None, "") else v if isinstance(v, dt.datetime) else dt.datetime.fromisoformat(str(v)[:19].replace(" ", "T"))


def _d(v):
    return None if v in (None, "") else v if isinstance(v, dt.date) and not isinstance(v, dt.datetime) else dt.date.fromisoformat(str(v)[:10])


def _hm(v) -> str:
    return f"{_dt(v):%d/%m %H:%M}"


def nom_court(nom: str) -> str:
    return str(nom).split()[-1]


def _cle_tri(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def charger_config(chemin=CONFIG) -> dict:
    import yaml
    y = yaml.safe_load(Path(chemin).read_text(encoding="utf-8"))
    return {"fiche": y["fiche_amical"], "tactique": y["tactique"], "duree_match_h": y["etat_jour"]["duree_match_h"],
            "coup_envoi_ligue": y["etat_jour"]["matchs"]["ligue"]["coup_envoi_defaut"],
            "off_focus_ligue": y["fiche_ligue"]["reglages"]["off_focus"],  # 16/12 : seuil pts/36 (60 min) et valeur Primary (5)
            "reglages_ligue": y["fiche_ligue"]["reglages"]}  # 28/12 : réglages par joueur quand aucun test n'est en cours


def coup_envoi(l: dict, defaut="20:00"):
    """Coup d'envoi (heure de Paris) ; absent de core.fixture : jour + heure par défaut (etat_jour.matchs.ligue.coup_envoi_defaut)."""
    return _dt(l.get("coup_envoi")) or _dt(f"{str(l['day'])[:10]}T{defaut}")


# ---- Porte ------------------------------------------------------------------------------------------------------------------

def porte(donnees: dict, duree_h: int):
    """« Étape 0 : exporte la page de l'amical <adversaire> (<date>) » si le dernier amical joué avant celui-ci (coup d'envoi +
    `duree_h` passé à `maintenant`) n'a pas sa page en base avant `maintenant` ; None sinon."""
    maintenant, match = _dt(donnees["maintenant"]), donnees["match"]
    joues = [a for a in donnees["amicaux"] if a["fixture_id"] != match["fixture_id"] and _dt(a["coup_envoi"]) < _dt(match["coup_envoi"])
             and _dt(a["coup_envoi"]) + dt.timedelta(hours=duree_h) <= maintenant]
    if not joues:
        return None
    a = max(joues, key=lambda a: _dt(a["coup_envoi"]))
    if a.get("page") and _dt(a["page"]) < maintenant:
        return None
    return f"Étape 0 : exporte la page de l'amical {a['opponent']} ({_d(a['day']):%d/%m})"


# ---- Test du jour (aujourdhui.test_en_cours) ---------------------------------------------------------------------------------

def experiences_de(donnees: dict, fichier=None) -> dict:
    """File du YAML d'expériences + faits du registre figés dans `donnees` (dates en ISO)."""
    import aujourdhui_sources as src
    import yaml
    conf = yaml.safe_load(Path(fichier or src.FICHIER_EXPERIENCES).read_text(encoding="utf-8"))
    faits = [{**f, "jour": _d(f["jour"]), "cle": f["cle"] and {**f["cle"], "date": _d(f["cle"].get("date")), "jour": _d(f["cle"]["jour"])}}
             for f in donnees["faits"]]
    return {"file": conf["experiences"], "faits": faits, "debut": _d(conf.get("debut")), "tests_en_pause": conf.get("tests_en_pause")}


def test_du_match(donnees: dict, fichier=None):
    """(expérience, niveau) de aujourdhui.test_en_cours pour cet amical ; None si aucune expérience en cours."""
    import aujourdhui as auj
    m = donnees["match"]
    r = auj.test_en_cours(experiences_de(donnees, fichier), {"match": m["opponent"], "date": _d(m["day"])}, donnees["joues"])
    return (r[0], r[1]) if r else None


def reglages(test, cfg_fiche: dict) -> dict:
    """Réglages à l'écran : neutres de la config, seul le réglage du test change. 28/12 : E2 A (tir_cran4_min), `tireurs` = nombre de
    joueurs à Tir 5, choisis après la composition (tireurs) ; `zone_test` : la zone est celle du test, pour tous. 16/12 : E3 A (primary_quarts_min) pris en charge, `primary`
    vrai ; les joueurs Primary sont choisis après la composition (primaires)."""
    n = cfg_fiche["neutre"]
    r = {k: n[k] for k in ("off_focus", "role", "tir", "agress", "focus", "zone")}
    if not test:
        return r
    e, niveau = test
    joue = (e.get("joue") or {}).get(niveau) or {}
    if "primary_quarts_min" in joue:
        r["primary"] = int(joue["primary_quarts_min"])
    if "tir_cran4_min" in joue:
        r["tireurs"] = int(joue["tir_cran4_min"])
    autres = set(joue) - {"agress_cran", "primary_quarts_min", "tir_cran4_min"}
    if autres:
        raise Impossible(f"test {e['id']} niveau {niveau} : réglage par joueur ({', '.join(sorted(autres))}) non pris en charge par le générateur")
    if "agress_cran" in joue:
        r["agress"] = joue["agress_cran"] + 1  # écran = cran + 1 (docs/fiches/basketvibe/match.md:19)
    if (e.get("zone") or {}).get(niveau):
        r["zone"] = e["zone"][niveau]
    if (e.get("constants") or {}).get("focus"):
        r["focus"] = e["constants"]["focus"]
    if (e.get("constants") or {}).get("zone") and not (e.get("zone") or {}).get(niveau):
        r["zone"] = e["constants"]["zone"]
    r["zone_test"] = bool((e.get("zone") or {}).get(niveau) or (e.get("constants") or {}).get("zone"))
    return r


# ---- Composition (flot de coût minimal : déterministe, mêmes données = même fiche) ------------------------------------------

def _flot(n_noeuds, aretes, source, puits, besoin):
    """Flot de coût minimal (chemins les plus courts successifs, Bellman-Ford, ordre des arêtes fixe) ; renvoie le flot par arête."""
    g = [[] for _ in range(n_noeuds)]
    E = []
    for u, v, cap, cout in aretes:
        g[u].append(len(E)); E.append([u, v, cap, cout, 0])
        g[v].append(len(E)); E.append([v, u, 0, -cout, 0])
    total = 0
    while total < besoin:
        dist = [None] * n_noeuds
        prec = [None] * n_noeuds
        dist[source] = 0
        for _ in range(n_noeuds):
            change = False
            for u in range(n_noeuds):
                if dist[u] is None:
                    continue
                for i in g[u]:
                    _, v, cap, cout, f = E[i]
                    if cap - f > 0 and (dist[v] is None or dist[u] + cout < dist[v]):
                        dist[v], prec[v], change = dist[u] + cout, i, True
            if not change:
                break
        if dist[puits] is None:
            break
        v = puits
        while v != source:
            i = prec[v]
            E[i][4] += 1
            E[i ^ 1][4] -= 1
            v = E[i][0]
        total += 1
    return total, [(e[0], e[1], e[4]) for i, e in enumerate(E) if i % 2 == 0]


def eligibles(j: dict, hauteurs: dict, cfg_fiche: dict, h_min: float) -> dict:
    """{emplacement: pénalité} : poste de l'effectif (0) ou voisin avec height_eff ≥ h_min (1)."""
    res = {j["poste"]: 0}
    for s in cfg_fiche["postes_voisins"].get(j["poste"], []):
        h = (hauteurs.get(j["nom"]) or {}).get(s)
        if h is not None and h >= h_min:
            res[s] = 1
    return res


def priorites(donnees: dict, cfg_fiche: dict, defaut="20:00") -> tuple:
    """(joueurs disponibles triés, {nom: groupe}, ménager ?, titulaires) ; groupe 0 jeunes ≤ jeune_age_max, 1 autres, 2 titulaires
    de ligue ménagés (ligue dans les menager_si_ligue_h heures après le coup d'envoi de l'amical)."""
    m = donnees["match"]
    debut = _dt(m["coup_envoi"])
    menager = any(debut < coup_envoi(l, defaut) <= debut + dt.timedelta(hours=cfg_fiche["menager_si_ligue_h"]) for l in donnees["ligues"])
    T = cfg_fiche["titulaires_ligue"]
    mins = sorted(donnees["minutes_ligue"], key=lambda r: (-float(r["minutes"] or 0), _cle_tri(r["nom"])))
    titulaires = [r["nom"] for r in mins[:T["n"]]]
    dispo = [j for j in donnees["joueurs"] if not (j.get("blesse_jusqu_au") and _d(j["blesse_jusqu_au"]) > _d(m["day"]))]
    groupe = {}
    for j in dispo:
        groupe[j["nom"]] = 0 if (j.get("age") is not None and j["age"] <= cfg_fiche["jeune_age_max"]) else 2 if (menager and j["nom"] in titulaires) else 1
    dispo = sorted(dispo, key=lambda j: (groupe[j["nom"]], j.get("age") or 99, _cle_tri(j["nom"])))
    return dispo, groupe, menager, titulaires


def composer(donnees: dict, cfg: dict) -> dict:
    """{'Q1'…'Q4', 'Prol.': {emplacement: nom}} : 20 emplacements couverts, au plus minutes_max / 12 quarts par joueur, un
    emplacement par quart, postes éligibles ; coût = groupe (jeunes d'abord, ménagés en dernier), puis poste voisin, puis âge."""
    F, R = cfg["fiche"], cfg["tactique"]
    quarts, prol = R["quarts"], R["prolongation"]
    max_q = R["minutes_max"]["valeur"] // R["minutes_par_quart"]
    dispo, groupe, _, _ = priorites(donnees, F, cfg["coup_envoi_ligue"])
    elig = {j["nom"]: eligibles(j, donnees["height_eff"], F, R["height_eff_min"]["valeur"]) for j in dispo}
    rang = {j["nom"]: i for i, j in enumerate(dispo)}

    def affecter(qs, quota, cout_joueur):
        n_j, n_q = len(dispo), len(qs)
        S, T = 0, 1
        P = lambda i: 2 + i  # noqa: E731
        PQ = lambda i, q: 2 + n_j + i * n_q + q  # noqa: E731
        SL = lambda q, s: 2 + n_j + n_j * n_q + q * 5 + s  # noqa: E731
        aretes = []
        for i, j in enumerate(dispo):
            aretes.append((S, P(i), quota, 0))
            for q in range(n_q):
                aretes.append((P(i), PQ(i, q), 1, cout_joueur(j)))
                for s, pen in elig[j["nom"]].items():
                    aretes.append((PQ(i, q), SL(q, POSTES.index(s)), 1, pen * 50))
        for q in range(n_q):
            for s in range(5):
                aretes.append((SL(q, s), T, 1, 0))
        besoin = 5 * n_q
        total, flot = _flot(2 + n_j + n_j * n_q + n_q * 5, aretes, S, T, besoin)
        if total < besoin:
            raise Impossible(f"{besoin - total} emplacement(s) sans joueur éligible ({', '.join(qs)}) : effectif disponible {len(dispo)}")
        res = {q: {} for q in qs}
        for u, v, f in flot:
            if f and 2 + n_j <= u < 2 + n_j + n_j * n_q and v >= 2 + n_j + n_j * n_q:
                i, q = divmod(u - 2 - n_j, n_q)
                res[qs[q]][POSTES[(v - 2 - n_j - n_j * n_q) % 5]] = dispo[i]["nom"]
        return res

    cinq = affecter(quarts, max_q, lambda j: groupe[j["nom"]] * 1000 + rang[j["nom"]])
    joues = {n: sum(n in c.values() for c in cinq.values()) for n in rang}
    # Prolongation (hors minutes) : ménagés toujours en dernier ; sinon d'abord ceux qui ont joué le moins de quarts (au-delà de
    # 36 min : −20 %, M§5.7), puis même ordre
    cinq.update(affecter([prol], 1, lambda j: (groupe[j["nom"]] == 2) * 100000 + joues[j["nom"]] * 1000 + groupe[j["nom"]] * 100 + rang[j["nom"]]))
    return {q: {s: cinq[q][s] for s in POSTES} for q in quarts + [prol]}


# ---- Primary du test E3 niveau A (16/12, choix décidé avec l'utilisateur) ---------------------------------------------------

def rendement(donnees: dict, cfg: dict) -> dict:
    """{nom: (pts/36 ou None, minutes de ligue)} : saison de ligue du dernier match terminé (même source que la règle de ligue du
    05/12, fiche_ligue.reglages.off_focus) ; moins de min_minutes = pts/36 inconnu. Donnée absente : (None, 0)."""
    mini = float(cfg["off_focus_ligue"]["min_minutes"])
    res = {}
    for r in donnees.get("pts_ligue") or []:
        m = float(r.get("min") or 0)
        res[r["nom"]] = (36.0 * float(r["pts"]) / m if m >= mini and r.get("pts") is not None else None, m)
    return res


def classement(noms, rend: dict) -> list:
    """Classement stable (mêmes données = même ordre) : pts/36 connu d'abord, décroissant ; égalité ou inconnu : minutes de
    ligue décroissantes ; puis nom."""
    def cle(n):
        p, m = rend.get(n, (None, 0.0))
        return (p is None, -(p or 0.0), -m, _cle_tri(n))
    return sorted(noms, key=cle)


def _quarts_txt(qs: list, quarts: list) -> str:
    """« Q1-Q3 » si les quarts se suivent, sinon « Q1, Q3 »."""
    i = [quarts.index(q) for q in qs]
    return f"{qs[0]}-{qs[-1]}" if len(qs) > 2 and i == list(range(i[0], i[-1] + 1)) else ", ".join(qs)


def primaires(donnees: dict, cinq: dict, cfg: dict) -> dict:
    """{'primary': [(nom, [quarts])], 'classement': [noms], 'rend': rendement()} pour E3 niveau A. Candidats : joueurs sur le
    terrain en Q1-Q4 de la composition générée (0 min : jamais Primary). Premier : tête du classement ; second, seulement si un quart
    n'a aucun Primary : le candidat qui couvre le plus de quarts manquants (égalité : classement). Deux ne couvrent pas Q1-Q4 :
    Impossible (jamais trois)."""
    quarts = cfg["tactique"]["quarts"]
    if "pts_ligue" not in donnees:  # données figées avant le 16/12 : rendement jamais lu, aucun Primary choisi à l'aveugle
        raise Impossible("test E3 niveau A : pts de ligue absents des données (relance la lecture de la base)")
    sur = {n: [q for q in quarts if n in cinq[q].values()] for q_ in quarts for n in cinq[q_].values()}
    rend = rendement(donnees, cfg)
    rang = classement(list(sur), rend)
    p = [rang[0]]
    manque = [q for q in quarts if q not in sur[rang[0]]]
    if manque:
        second = max(rang[1:], key=lambda n: (len(set(sur[n]) & set(manque)), -rang.index(n)))
        p.append(second)
        reste = [q for q in manque if q not in sur[second]]
        if reste:
            raise Impossible(f"test E3 niveau A : deux Primary ({', '.join(p)}) ne couvrent pas {', '.join(reste)} "
                             "(jamais trois Primary)")
    return {"primary": [(n, sur[n]) for n in p], "classement": rang, "rend": rend}


def ligne_primary(prim: dict, quarts: list, normal) -> str:
    """« Primary (Off. focus 5) : X (Q1-Q3), Y (Q4) ; les autres à 3 » : chaque Primary avec tous ses quarts sur le terrain."""
    parts = [f"{n} ({_quarts_txt(qs, quarts)})" for n, qs in prim["primary"]]
    return f"Primary (Off. focus 5) : {', '.join(parts)} ; les autres à {normal}"


def annexe_primary(prim: dict, cfg: dict, quarts: list) -> list:
    """Annexe « pourquoi ces Primary » : classement des joueurs qui jouent (pts/36, minutes de ligue), choix du premier et du second."""
    mini = cfg["off_focus_ligue"]["min_minutes"]
    sur = dict(prim["primary"])

    def fiche(n):
        p, m = prim["rend"].get(n, (None, 0.0))
        pts = "inconnu" if p is None else f"{p:.1f}".replace(".", ",")
        return f"{n} (pts/36 {pts}, {m:.0f} min de ligue)"
    L = ["### Primary du test E3 niveau A (choix décidé avec l'utilisateur le 16/12)",
         f"- Candidats : les joueurs sur le terrain en Q1-Q4 de cette composition (0 min : jamais Primary) ; classement : pts/36 de la "
         f"saison de ligue (au moins {mini} min, même source que la règle de ligue du 05/12), égalité ou inconnu : le plus de minutes "
         "de ligue, puis le nom. Même classement d'un jour à l'autre tant que l'effectif et les données ne bougent pas.",
         f"- Classement : {' ; '.join(fiche(n) for n in prim['classement'])}.",
         f"- Premier Primary : {prim['primary'][0][0]}, tête du classement, sur le terrain en {_quarts_txt(prim['primary'][0][1], quarts)}."]
    if len(prim["primary"]) > 1:
        n2, q2 = prim["primary"][1]
        manque = [q for q in quarts if q not in sur[prim["primary"][0][0]]]
        L.append(f"- Second Primary : {n2}, le joueur qui couvre le plus de quarts sans Primary ({', '.join(manque)}) ; "
                 f"sur le terrain en {_quarts_txt(q2, quarts)}.")
    L += ["- Rôle reste à 3 : le focus offensif bouge seul (trou H5, `docs/etudes/2026-12-16-ligue-v5-hypotheses.md`, "
          "corrélation 0,88 entre focus offensif et rôle en ligue).", ""]
    return L


# ---- Réglages réels sans test (28/12) --------------------------------------------------------------------------------------

def reglages_reels(donnees: dict, cfg: dict, cinq: dict):
    """28/12 (utilisateur : « tout à 3 alors qu'on est à la saison 3 ») : {"joueurs": {nom: (off. focus, rôle, tir)}, "zones": {adversaire: zone},
    "lignes": annexe} par les règles de ligue (reglages_ligue_basketvibe), pour un amical sans test. None si la config garde `neutre` ou si
    les données ne portent pas l'adresse au tir (données figées d'avant le 28/12). Agressivité et focus défensif : neutres."""
    if cfg["fiche"].get("sans_test") != "ligue" or not any(j.get("adresse") is not None for j in donnees["joueurs"]):
        return None
    import reglages_ligue_basketvibe as rg
    RG, quarts = cfg["reglages_ligue"], cfg["tactique"]["quarts"]
    ligue = {r["nom"]: r for r in donnees.get("pts_ligue") or []}
    js = [dict(j, pts_ligue=(ligue.get(j["nom"]) or {}).get("pts"), min_ligue=(ligue.get(j["nom"]) or {}).get("min")) for j in donnees["joueurs"]]
    off = rg.off_focus(js, cinq, quarts, RG)
    role = rg.role(js, cinq, quarts, off, RG)
    res = {j["nom"]: (off[j["nom"]], role[j["nom"]], rg.tir(j, RG)) for j in js}
    vol = donnees.get("zones") or {}
    Z = cr.regle_zone(RG["zone"], donnees.get("effets"))
    zones = {a["nom"]: rg.zone(vol.get(a["nom"]), Z) for a in donnees["apercu"]}
    v2 = lambda x: "inconnu" if x is None else f"{x:.2f}".replace(".", ",").replace("-", "−")  # noqa: E731
    v1 = lambda x: "inconnu" if x is None else f"{x:.1f}".replace(".", ",")  # noqa: E731
    L = ["### Réglages par joueur (règles de ligue, `fiche_ligue.reglages`, utilisateur 28/12)",
         "- Off. focus : par quart, 5 au meilleur pts/36 de ligue, 1 au plus faible, 3 sinon. Rôle : points par tir, les deux meilleurs 5 et 4, les "
         "deux plus faibles 2, le meneur meilleur passeur 1. Tir : points par tir à 3 moins points par tir à 2."]
    for j in ordre_ecran(js):
        p2, p3, p, t2, t3 = rg.points_par_tir(j)
        o, r, t = res[j["nom"]]
        L.append(f"- {j['nom']} : pts/36 {v1(rg.pts36(j, RG))} → Off. focus {o} ; points par tir {v2(p)}, Passe {j.get('passe') or 'inconnue'} → Rôle {r} ; "
                 f"à 2 {v2(p2)} ({t2:.0f} tirs), à 3 {v2(p3)} ({t3:.0f} tirs) → Tir {t}")
    connus = [a for a in donnees["apercu"] if vol.get(a["nom"]) and float(vol[a["nom"]][0] or 0) >= float(RG["zone"]["fga_min"])]
    L += [f"- Zones : tirs connus pour {len(connus)} adversaires sur {len(donnees['apercu'])} ; inconnu = Middle (aucun décalage).", ""]
    return {"joueurs": res, "zones": zones, "lignes": L}


# ---- Tireurs du test E2 niveau A (28/12) -----------------------------------------------------------------------------------

def tireurs(donnees: dict, cinq: dict, cfg: dict, n: int) -> list:
    """[(nom, écart points par tir à 3 − à 2, demi-intervalle à 95 %, tirs à 2, tirs à 3)] : les `n` joueurs à mettre à Tir 5. Candidats : sur
    le terrain en Q1-Q4, jamais un intérieur (plafond de tir). D'abord ceux dont l'écart n'est pas tranché (l'intervalle contient 0), du plus
    proche de 0 au moins proche ; à égalité le plus de quarts, puis le nom. Impossible si les tirs manquent ou s'il y a moins de `n` candidats."""
    import reglages_ligue_basketvibe as rg
    RG, quarts, res = cfg["reglages_ligue"], cfg["tactique"]["quarts"], []
    if not any(j.get("adresse") for j in donnees["joueurs"]):
        raise Impossible("test E2 niveau A : tirs de nos joueurs absents des données (relance la lecture de la base)")
    for j in donnees["joueurs"]:
        k = sum(j["nom"] in cinq[q].values() for q in quarts)
        p2, p3, _, t2, t3 = rg.points_par_tir(j)
        if not k or rg.plafond_tir(j, RG) < 5 or p2 is None or p3 is None:
            continue
        s2, s3 = p2 / 2, p3 / 3
        demi = 1.96 * (4 * s2 * (1 - s2) / t2 + 9 * s3 * (1 - s3) / t3) ** 0.5
        z = abs(p3 - p2) / demi if demi else 99.0
        res.append((z > 1, round(z, 4), -k, _cle_tri(j["nom"]), (j["nom"], p3 - p2, demi, t2, t3)))
    if len(res) < n:
        raise Impossible(f"test E2 niveau A : {len(res)} tireur(s) possible(s) sur le terrain, il en faut {n}")
    return [x[-1] for x in sorted(res)[:n]]


def annexe_tireurs(tir5: list, reels) -> list:
    """Annexe « pourquoi ces deux tireurs » et ce que le résultat change."""
    v = lambda x: f"{x:+.2f}".replace(".", ",").replace("-", "−")  # noqa: E731
    L = ["### Test (donné par le code) : par-dessus nos réglages de ligue (utilisateur 28/12)",
         "- Tir 5 pour les deux joueurs dont on ne sait pas encore s'ils rapportent plus à 3 ou à 2 points ; tout le reste = nos réglages de ligue."]
    for nom, e, d, t2, t3 in tir5:
        avant = f", Tir {reels['joueurs'][nom][2]} en ligue aujourd'hui" if reels else ""
        L.append(f"- {nom} : points par tir à 3 moins points par tir à 2 = {v(e)}, entre {v(e - d)} et {v(e + d)} ({t2:.0f} tirs à 2, {t3:.0f} à 3){avant}.")
    return L + ["- Ce que ça change : son Tir de ligue est recalculé chaque matin sur 60 jours de matchs, amicaux compris ; s'il rapporte plus à 3 points, "
                "il monte à 4 ou 5 en ligue, sinon il descend.", ""]


def annexe_defense(defense: dict) -> list:
    """Annexe du test de défense : ce qu'on cherche, pourquoi il ne gêne pas l'autre test, ce que le résultat change."""
    a, b = defense["noms"]
    return [f"### Test {defense['id']} en défense, en même temps (utilisateur 28/12)",
            f"- Question : la zone {b} fait-elle rater plus de tirs à 2 qu'elle n'en donne à 3, par rapport à {a} ? Relevé du 28/12 : Rim −3,4 points de % à 2 et +11,0 à 3 "
            "(14 matchs), Perimeter +2,1 et −2,8 (36 matchs).",
            "- Les deux tests ne se mélangent pas : celui-ci se lit sur les tirs de l'adversaire, l'autre sur les nôtres.",
            f"- Même match, même poste, un adversaire sur deux : ≈ {defense['amicaux']} amicaux suffisent pour les tirs à 3.",
            "- Ce que ça change : les zones de l'écran 3 en ligue sont recalculées sur ce relevé.", ""]


# ---- Rendu ------------------------------------------------------------------------------------------------------------------

def ordre_ecran(joueurs: list) -> list:
    """Écran du jeu : par poste PG, SG, SF, PF, C puis alphabétique (tactique.ordre_ecran)."""
    return sorted(joueurs, key=lambda j: (POSTES.index(j["poste"]) if j["poste"] in POSTES else 9, _cle_tri(j["nom"])))


def _releve(j: dict, maintenant) -> str:
    p = _dt(j.get("releve"))
    if p is None or p > maintenant:
        return f"{j['nom']} : forme inconnue, fatigue inconnue"
    forme = "inconnue" if j.get("forme") is None else f"{j['forme']}"
    fat = "inconnue" if j.get("fatigue") is None else f"{float(j['fatigue']):.1f}".replace(".", ",")
    return f"{j['nom']} : forme {forme}, fatigue {fat} (relevé {_hm(p)})"


def _minutes_groupees(mins: dict) -> str:
    par = {}
    for n, mn in mins.items():
        par.setdefault(mn, []).append(n)
    return " ; ".join(f"{', '.join(par[mn])} {mn}" for mn in sorted(par, reverse=True))


def generer(donnees: dict, cfg: dict, fichier_experiences=None) -> tuple:
    """(code, texte) : code 0 et la fiche ; PORTE et la ligne d'Étape 0 ; IMPOSSIBLE et la raison. Fonction pure."""
    mode = cfg["fiche"].get("porte_page_amical_precedent")  # 17/12 : « avertissement » (fiche générée + ligne d'annexe) ; oui/blocage = Étape 0
    e0 = porte(donnees, cfg["duree_match_h"]) if mode else None
    avert = None
    if e0 and str(mode).lower() == "avertissement":
        amical = e0.split("l'amical ", 1)[-1]
        avert = f"page de l'amical {amical} pas en base : le compteur E3 ne le compte pas encore"
    elif e0:
        return PORTE, e0
    try:
        test = test_du_match(donnees, fichier_experiences)
        reg = reglages(test, cfg["fiche"])
        cinq = composer(donnees, cfg)
        prim = primaires(donnees, cinq, cfg) if reg.get("primary") else None  # 16/12 : E3 niveau A
        tir5 = tireurs(donnees, cinq, cfg, reg["tireurs"]) if reg.get("tireurs") else []  # 28/12 : E2 niveau A
    except Impossible as x:
        return IMPOSSIBLE, f"fiche d'amical non générée : {x}"
    reels = None if prim else reglages_reels(donnees, cfg, cinq)  # 28/12 : nos réglages de ligue, le test par-dessus
    defense = None if not reels or reg.get("zone_test") else test_defense(donnees, fichier_experiences)
    return 0, rendre(donnees, cfg, test, reg, cinq, prim, avert, reels, tir5, defense)


GENERIQUE = re.compile(r"^(?:1er|[23]e) (?:PG|SG|SF|PF|C)$")


def adversaires_generiques(n: int = 3) -> list:
    """30/12 (utilisateur : « l'amical de demain ? on n'a pas besoin d'export ») : sans les noms adverses, le test de défense se saisit par place
    dans la liste du jeu, à chaque poste : « 1er PG », « 2e PG », « 3e PG »."""
    return [{"nom": f"{'1er' if i == 1 else f'{i}e'} {p}", "poste": p, "export": None} for p in POSTES for i in range(1, n + 1)]


def test_defense(donnees: dict, fichier=None):
    """28/12 (utilisateur : « tu ne peux pas faire 2 tests en même temps ? ») : {"id", "zones": {adversaire: zone}, "noms": les deux zones, "amicaux"} du test
    de défense (yaml des expériences, `test_defense`), joué en plus du test d'attaque ; sans les noms adverses, par place dans la liste (30/12) ;
    None sans la clé."""
    import yaml
    T = (yaml.safe_load(Path(fichier or xd.FICHIER_EXPERIENCES).read_text(encoding="utf-8")) or {}).get("test_defense")
    if not T:
        return None
    adv = donnees.get("apercu") or adversaires_generiques()
    return {**T, "noms": T["zones"], "zones": cr.zones_alternees(adv, T["zones"], _d(donnees["match"]["day"]))}


def par_zone(defense: dict, F: dict) -> str:
    """« Perimeter (1) : A, B ; Rim (5) : C, D »."""
    return " ; ".join(f"{z} ({F['zones_ecran'][z]}) : {', '.join(n for n, x in defense['zones'].items() if x == z)}" for z in defense["noms"])


def criteres_test(reg: dict, cfg: dict, prim=None) -> list:
    """Seule fonction des critères machine du conseil d'un test d'amical (toutes expériences, 16/12) : agressivité saisie (type e),
    zone si elle s'écarte du neutre (type e), minutes maximales (type c) ; E3 niveau A (reg['primary']) : un critère « Off. focus 5 »
    par Primary de la fiche, sur ses quarts (type e, cs.crit_off_focus_primary). Fonction pure."""
    crit = [cs.crit_agressivite(reg["agress"] - 1), cs.crit_minutes_max()]  # écran = cran + 1
    if reg["zone"] != cfg["fiche"]["neutre"]["zone"]:
        crit.insert(1, cs.crit_zone(reg["zone"]))
    quarts = cfg["tactique"]["quarts"]
    for nom, qs in (prim or {}).get("primary") or []:
        crit.append(cs.crit_off_focus_primary(nom, [quarts.index(q) + 1 for q in qs]))
    return crit


def conseils_fiche(donnees: dict, cfg: dict, test, reg: dict) -> list:
    """Brouillon de conseil (conseils_basketvibe.enregistrer) du test d'amical, critères de criteres_test. E3 niveau A : Primary
    recalculés comme la fiche (composer puis primaires, mêmes données) ; toute erreur de ce calcul = conseil sans critère Primary
    (comportement d'avant le 16/12, jamais d'échec du passage). Aucun test : aucun conseil. Fonction pure."""
    if not test:
        return []
    m = donnees["match"]
    prim = None
    if reg.get("primary"):
        try:
            prim = primaires(donnees, composer(donnees, cfg), cfg)
        except Exception:  # noqa: BLE001 - repli : ancien conseil (agressivité, zone, 36 min)
            prim = None
    try:
        crit = criteres_test(reg, cfg, prim)
    except Exception:  # noqa: BLE001 - repli : ancien conseil
        crit = criteres_test(reg, cfg)
    t = f"test {test[0]['id']} niveau {test[1]} : {test[0]['niveaux'].get(test[1], test[1])}"
    if reg.get("tireurs"):  # 28/12 : mêmes tireurs que la fiche ; calcul impossible = conseil sans les noms
        try:
            t += f" ({' et '.join(x[0] for x in tireurs(donnees, composer(donnees, cfg), cfg, reg['tireurs']))})"
        except Exception:  # noqa: BLE001
            pass
    return [{"match": cs.match_vise("amical", m["day"], m["opponent"]),
             "reglage": f"{t} (agressivité écran {reg['agress']}, zone {reg['zone']}, focus {reg['focus']})", "critere": crit}]


def rendre(donnees, cfg, test, reg, cinq, prim=None, avertissement=None, reels=None, tir5=(), defense=None) -> str:
    import aujourdhui as auj
    if defense:
        reels = {**reels, "zones": defense["zones"]}
    noms_t = [x[0] for x in tir5]
    noms_p = [n for n, _ in prim["primary"]] if prim else []
    off = lambda nom: cfg["off_focus_ligue"]["primary"] if nom in noms_p else reg["off_focus"]  # noqa: E731
    F, R = cfg["fiche"], cfg["tactique"]
    quarts, prol, mpq = R["quarts"], R["prolongation"], R["minutes_par_quart"]
    m, maintenant = donnees["match"], _dt(donnees["maintenant"])
    jour, d, ce = _d(donnees["jour"]), _d(m["day"]), _dt(m["coup_envoi"])
    verrou = _dt(m.get("verrou")) or ce - dt.timedelta(minutes=15)
    adv = donnees["apercu"]
    places = adversaires_generiques() if defense and not adv else []  # 30/12 : pas de nom adverse, une ligne par place dans la liste
    zone_txt = f"{reg['zone']} ({F['zones_ecran'][reg['zone']]})"
    if reels and not reg.get("zone_test"):  # 28/12 : zone de chaque adversaire ; une seule valeur = citée telle quelle
        defaut = cfg["reglages_ligue"]["zone"]["neutre"]
        zone_de = lambda n: (lambda z: f"{z} ({F['zones_ecran'][z]})")(reels["zones"].get(n, defaut))  # noqa: E731
        zone_txt = " ou ".join(sorted({zone_de(a["nom"]) for a in adv or places})) or zone_de(None)
    else:
        zone_de = lambda n: zone_txt  # noqa: E731
    trio0 = lambda nom: reels["joueurs"][nom] if reels else (off(nom), reg["role"], reg["tir"])  # noqa: E731
    trio = lambda nom: (*trio0(nom)[:2], 5) if nom in noms_t else trio0(nom)  # noqa: E731
    joueurs = ordre_ecran(donnees["joueurs"])
    n = len(joueurs)
    apercu = f"aperçu du {_hm(adv[0]['export'])} : {len(adv)} joueurs" if adv else "aucun aperçu en base" + (
        " : défense par place dans la liste, aucun export à faire" if places else "")
    t_txt = (f"test {test[0]['id']} niveau {test[1]} : {test[0]['niveaux'].get(test[1], test[1])}"
             + (f" ({' et '.join(noms_t)})" if noms_t else "") + (", le reste = nos réglages de ligue" if reels else "") if test
             else "réglages de ligue par joueur, aucun test" if reels else "aucun test en cours : réglage neutre")
    t_txt += f" ; en plus, test {defense['id']} en défense : à chaque poste, un adversaire sur deux en {defense['noms'][0]}, l'autre en {defense['noms'][1]}" if defense else ""
    releves = [_dt(j["releve"]) for j in donnees["joueurs"] if j.get("releve")]
    eff = "absent" if not releves else _hm(max(releves)) + (" (après la génération : forme et fatigue inconnues)" if max(releves) > maintenant else "")
    lieu = "à domicile" if m.get("home") else "à l'extérieur"
    L = [f"Amical contre {m['opponent']} ({d:%d/%m})",
         f"Verrou : {JOURS[verrou.weekday()]} {verrou:%d/%m %H:%M} (match {ce:%H:%M}, {lieu}) — "
         f"pas de preset, composition de {'l’amical' if reels and not test else 'TEST'}, sauvegarde du match ; {horizon_saisie.mention(verrou, maintenant)}",
         f"Adversaire : {m['opponent']} ({apercu}) — {t_txt}" + ("" if reels else " ; tout le reste au neutre"),
         f"<!-- généré le {maintenant:%Y-%m-%d %H:%M} Paris ; effectif capturé {eff} ; aperçu adverse "
         f"{_hm(adv[0]['export']) if adv else 'absent'} -->",
         "## À saisir", "### Écran 1 — Composition", "| | " + " | ".join(POSTES) + " |", "|---" * 6 + "|"]
    L += [f"| {q} | " + " | ".join(va.echapper(cinq[q][s]) for s in POSTES) + " |" for q in quarts + [prol]]
    L += ["### Écran 2 — Consignes",
          "| Joueur | Poste | " + " | ".join(quarts) + f" | {prol} | Min | Off. focus | Rôle | Tir | Agress. |", "|---" * 12 + "|"]
    mins = {}
    for j in joueurs:
        cases = [next((s for s, x in cinq[q].items() if x == j["nom"]), "—") for q in quarts + [prol]]
        mins[j["nom"]] = sum(c != "—" for c in cases[:len(quarts)]) * mpq
        L.append(f"| {va.echapper(j['nom'])} | {j['poste']} | " + " | ".join(cases) + f" | {mins[j['nom']]} | "
                 + " | ".join(map(str, trio(j["nom"]))) + f" | {reg['agress']} |")
    L += ["### Écran 3 — Adversaires", "| Adversaire | Poste | Focus défensif (1-5) | Zone |", "|---|---|---|---|"]
    L += ([f"| {va.echapper(a['nom'])} | {a['poste']} | {reg['focus']} | {zone_de(a['nom'])} |" for a in adv or places] if adv or places
          else [f"| Tous les joueurs de {va.echapper(m['opponent'])} | tous | {reg['focus']} | {zone_txt} |"])
    L += ["## Après sauvegarde, vérifie",
          f"- [ ] Min : {_minutes_groupees(mins)}",
          (f"- [ ] Agress. = {reg['agress']} pour les {n} ; Off. focus, Rôle et Tir : un réglage par joueur (tableau ci-dessus)" if reels else
           f"- [ ] Agress. = {reg['agress']} pour les {n} ; Rôle {reg['role']}, Tir {reg['tir']} pour les {n}" if prim else
           f"- [ ] Agress. = {reg['agress']} pour les {n} ; Off. focus {reg['off_focus']}, Rôle {reg['role']}, Tir {reg['tir']} pour les {n}")]
    L += [f"- [ ] {ligne_primary(prim, quarts, reg['off_focus'])}"] if prim else []
    L += [f"- [ ] Test : Tir 5 pour {' et '.join(noms_t)}"] if noms_t else []
    L += [f"- [ ] Aucun joueur à plus de {R['minutes_max']['valeur']} min ; 5 joueurs différents par quart",
          (f"- [ ] Adversaires : focus {reg['focus']} pour tous ; zones : {par_zone(defense, F)}" if defense else
           f"- [ ] Adversaires : focus {reg['focus']} et zone {zone_txt} pour tous"),
          "## À exporter ensuite",
          f"La page du match amical {m['opponent']} ({d:%d/%m}) après le match (~{ce + dt.timedelta(minutes=55):%H:%M})" + (", pour lire le test." if test or not reels else "."),
          "---", "## Annexe — pourquoi", "",
          "Fiche générée par `pipelines/fiche_amical_basketvibe.py` (aucun agent) ; règles : `docs/attentes/jeux/basketvibe.yaml` "
          "(`fiche_amical`, `tactique`).", ""]
    L += [f"⚠ {avertissement}", ""] if avertissement else []  # 17/12 : porte de la page de l'amical précédent = avertissement
    L += annexe_tireurs(tir5, reels) if tir5 else []
    L += annexe_defense(defense) if defense else []
    L += reels["lignes"] if reels else []
    L += [] if reels or tir5 else ["### Test (donné par le code)",
          (f"{auj.texte_test(test[0], test[1])} — `aujourdhui.test_en_cours` (file `docs/attentes/experiences-amicales-basketvibe.yaml` "
           f"+ registre `fait-*.md`, réglages joués `gold.bv_amical_reglage`). Seul ce réglage s'écarte du neutre." if test
           else "Aucune expérience en cours (`aujourdhui.test_en_cours`) : tout au neutre."),
          f"Neutre de la config : Off. focus {F['neutre']['off_focus']}, Rôle {F['neutre']['role']}, Tir {F['neutre']['tir']}, "
          f"Agress. {F['neutre']['agress']}, focus {F['neutre']['focus']}, zone {F['neutre']['zone']} ; ici : Agress. {reg['agress']}, "
          f"focus {reg['focus']}, zone {zone_txt}" + (f", Off. focus {off(noms_p[0])} pour {', '.join(noms_p)}" if prim else "") + ".", ""]
    if prim:
        L += annexe_primary(prim, cfg, quarts)
    dispo, groupe, menager, titulaires = priorites(donnees, F, cfg["coup_envoi_ligue"])
    nom = lambda g: ", ".join(j["nom"] + (f" ({j['age']})" if j.get("age") is not None else "") for j in dispo if groupe[j["nom"]] == g) or "aucun"  # noqa: E731
    ligues = [{**l, "coup_envoi": coup_envoi(l, cfg["coup_envoi_ligue"]).isoformat()} for l in donnees["ligues"]]
    ligues = [l for l in ligues if _dt(l["coup_envoi"]) > ce]
    prochaine = min(ligues, key=lambda l: _dt(l["coup_envoi"])) if ligues else None
    blesses = [j["nom"] for j in donnees["joueurs"] if j not in dispo]
    L += ["### Composition (règles `fiche_amical`)",
          f"- Jeunes ({F['jeune_age_max']} ans ou moins) d'abord : {nom(0)}.",
          f"- Autres : {nom(1)}.",
          (f"- Titulaires de ligue ménagés (pris en dernier) : {nom(2)} — ligue contre {prochaine['opponent']} le {_hm(prochaine['coup_envoi'])}, "
           f"moins de {F['menager_si_ligue_h']} h après l'amical." if menager else
           f"- Aucun titulaire ménagé : pas de ligue dans les {F['menager_si_ligue_h']} h après l'amical"
           + (f" (prochaine : {prochaine['opponent']} le {_hm(prochaine['coup_envoi'])})." if prochaine else ".")),
          f"- Titulaires de ligue ({F['titulaires_ligue']['n']} joueurs aux plus de minutes sur les {F['titulaires_ligue']['matchs']} derniers "
          f"matchs de ligue, `silver.bv_match_player_stats`) : {', '.join(titulaires) or 'inconnus'}.",
          f"- {R['minutes_max']['valeur']} min au plus (3 quarts), 5 joueurs différents par quart ; poste de l'effectif, ou voisin si `height_eff` "
          f"≥ {R['height_eff_min']['valeur']} (`gold.bv_slot_fit`). Départage : groupe, poste de l'effectif, âge, nom.",
          f"- Blessés exclus : {', '.join(blesses) or 'aucun'} ; aucun contrôle de fatigue en amical (règle du 24/11, M§1.2).", "",
          "### Forme et fatigue (information)"]
    L += [f"- {_releve(j, maintenant)}" for j in joueurs]
    L += ["", "### Adversaires",
          (f"Aperçu exporté le {_hm(adv[0]['export'])} (`gold.bv_saisie_adversaires`) : {len(adv)} joueurs, dans l'ordre de l'écran ; "
           f"focus {reg['focus']} et zone {zone_txt} pour tous." if adv else
           "Aucun aperçu en base avant la génération : à chaque poste, une ligne par place dans la liste du jeu, de haut en bas ; un 4e joueur au "
           "même poste prend la zone du 2e." if places else
           f"Aucun aperçu en base avant la génération : ligne « Tous les joueurs de {m['opponent']} » ; focus {reg['focus']}, zone {zone_txt}."),
          "Aucun achat, vente ni enchère."]
    return "\n".join(L) + "\n"


# ---- Lecture de la base (seule fonction qui la touche) ---------------------------------------------------------------------

def lire_donnees(jour: dt.date, cle: str, maintenant: dt.datetime, executer=None, base=BASE) -> dict:
    """Données de la fiche telles qu'en base avant `maintenant` (heure de Paris) ; dict sérialisable (JSON)."""
    if executer is None:
        import sql as sqlmod
        executer = sqlmod.executer
    import aujourdhui_sources as src

    def lignes(q):
        cols, rows = executer(q)
        return [dict(zip(cols, r)) for r in rows]

    lit = lambda s: "'" + str(s).replace("'", "''") + "'"  # noqa: E731
    av = lit(maintenant.isoformat(timespec="minutes"))
    fx = lignes("select fixture_id, team_id, competition_kind, day, scheduled_at at time zone 'Europe/Paris' as coup_envoi, "
                "(extras ->> 'verrou_at')::timestamptz at time zone 'Europe/Paris' as verrou, home, opponent from core.fixture "
                f"where game = 'basketvibe' and day between {lit(jour - dt.timedelta(days=10))} and {lit(jour + dt.timedelta(days=10))} "
                "order by scheduled_at")
    match = next((f for f in fx if f["competition_kind"] == "amical" and cle_de(f["opponent"], _d(f["day"])) == cle), None)
    if match is None:
        raise LookupError(f"aucun amical de clé {cle} dans core.fixture (±10 jours autour du {jour})")
    amicaux = [f for f in fx if f["competition_kind"] == "amical"]
    ids = ", ".join(lit(f"/friendlies/{a['fixture_id']}/{p}") for a in amicaux for p in ("period-box", "play-by-play"))
    pages = {r["fixture_id"]: r["page"] for r in lignes(
        "select substring(endpoint from '/([0-9a-f-]{36})/') as fixture_id, min(captured_at at time zone 'Europe/Paris') as page "
        f"from silver.bv_fixture_api where endpoint in ({ids}) group by 1")}
    team = lit(match["team_id"])
    roster = lignes(
        "with c as (select p.*, r.captured_at at time zone 'Europe/Paris' as paris from silver.bv_player_daily p "
        f"join bronze.raw_pages r on r.id = p.capture_id where p.team_id = {team} and p.day between {lit(jour - dt.timedelta(days=7))} "
        f"and {lit(jour)}), j as (select max(day) d from c) "  # effectif du dernier relevé du jour ; forme et fatigue d'après : inconnues
        "select distinct on (c.player_id) c.name, c.position, c.age, c.form, c.fatigue, c.injury_return_on, c.paris, c.two_point, c.three_point, "
        "c.passing from c "
        "where c.day = (select d from j) order by c.player_id, c.paris desc")
    hauteurs = {}
    for h in lignes("select name, slot, height_eff from gold.bv_slot_fit"):
        hauteurs.setdefault(nom_court(h["name"]), {})[h["slot"]] = float(h["height_eff"])
    minutes = lignes(
        "with m as (select fixture_id from silver.bv_matches where competition = 'league' and my_side is not null and status = 'finished' "
        f"and match_day <= {lit(jour)} order by match_day desc limit 4) select s.name, sum(s.min) as minutes from silver.bv_match_player_stats s "
        "join m on m.fixture_id = s.fixture_id where s.period = 0 and s.is_mine group by s.name")
    # 16/12 (E3 niveau A) : pts et minutes de la saison de ligue du dernier match terminé avant l'amical, même requête que la
    # règle de ligue du 05/12 (fiche_ligue_basketvibe.lire_donnees)
    j_ = lit(str(match["day"])[:10])
    pts = lignes(
        "with s as (select season_id from silver.bv_matches where competition = 'league' and status = 'finished' "
        f"and match_day < {j_} order by match_day desc limit 1) "
        "select p.name, sum(p.pts) as pts, sum(p.min) as mins from silver.bv_match_player_stats p join silver.bv_matches m "
        "on m.fixture_id = p.fixture_id where p.is_mine and p.period = 0 and m.competition = 'league' and m.status = 'finished' "
        f"and m.match_day < {j_} and m.season_id = (select season_id from s) group by p.name")
    # 28/12 : adresse au tir de nos joueurs et tirs adverses, mêmes lectures que la fiche de ligue (réglages par joueur sans test)
    import volume_tirs_basketvibe as vt
    adresse, volumes = vt.lire_adresse(match["day"], lignes, int(charger_config()["reglages_ligue"]["tir"]["mesure"]["jours"])), \
        vt.lire_volumes(match["opponent"], match["day"], lignes)
    apercu = lignes("select ordre, adversaire, poste, export_paris from gold.bv_saisie_adversaires where kind = 'amical' "
                    f"and fixture_id = {lit(match['fixture_id'])} and export_paris < {av} order by ordre")
    joues = lignes(xd.REQUETE_REGLAGE + " "  # 15/12 : colonnes du compteur corrigé (agress_uniforme, zone)
                   f"where match_day >= {lit(jour - dt.timedelta(days=120))} and match_day < {lit(match['day'])}")
    ex = src.lire_experiences(base, jour) or {"faits": []}
    s = lambda v: None if v is None else str(v)  # noqa: E731
    return {
        "jour": jour.isoformat(), "cle": cle, "maintenant": maintenant.isoformat(timespec="minutes"),
        "match": {k: s(match[k]) for k in ("fixture_id", "day", "coup_envoi", "verrou", "opponent")} | {"home": bool(match["home"])},
        "amicaux": [{"fixture_id": a["fixture_id"], "day": s(a["day"]), "coup_envoi": s(a["coup_envoi"]), "opponent": a["opponent"],
                     "page": s(pages.get(a["fixture_id"]))} for a in amicaux],
        "ligues": [{"day": s(f["day"]), "coup_envoi": s(f["coup_envoi"]), "opponent": f["opponent"]} for f in fx if f["competition_kind"] == "ligue"],
        "joueurs": [{"nom": nom_court(r["name"]), "poste": r["position"], "age": r["age"], "forme": r["form"],
                     "fatigue": None if r["fatigue"] is None else float(r["fatigue"]), "blesse_jusqu_au": s(r["injury_return_on"]),
                     "releve": s(r["paris"])[:16] if r["paris"] else None, "deux": r.get("two_point"), "trois": r.get("three_point"),
                     "passe": r.get("passing"), "adresse": adresse.get(r["name"]) or {}} for r in roster],
        "zones": vt.zones_apercu(volumes, [a["adversaire"] for a in apercu]), "effets": cr.effets_mesures(),
        "height_eff": hauteurs,
        "minutes_ligue": [{"nom": nom_court(r["name"]), "minutes": float(r["minutes"] or 0)} for r in minutes],
        "pts_ligue": [{"nom": nom_court(r["name"]), "pts": float(r["pts"] or 0), "min": float(r["mins"] or 0)} for r in pts],
        "apercu": [{"nom": r["adversaire"], "poste": r["poste"], "export": s(r["export_paris"])[:16]} for r in apercu],
        "joues": [{k: (s(v) if k == "match_day" else v) for k, v in r.items()} for r in joues],
        "faits": [{"id": f["id"], "niveau": f["niveau"], "jour": s(f["jour"]), "fichier": f.get("fichier"),
                   "cle": f["cle"] and {"nom": f["cle"]["nom"], "date": s(f["cle"]["date"]), "jour": s(f["cle"]["jour"]),
                                        "fichier": f["cle"].get("fichier")}} for f in ex["faits"]],
    }


def jour_conseil(donnees: dict, aujourdhui: dt.date = None) -> str:
    """16/12 : date d'un conseil de fiche (amical, ligue, coupe) = jour de génération, celui de donnees['maintenant'] (heure de
    Paris ou --maintenant), jamais après `aujourdhui` ; <jour> du générateur peut être le jour du match (etat_jour.commande_fiche).
    Maintenant illisible : repli sur donnees['jour'] (comportement d'avant le 16/12)."""
    try:
        g = dt.date.fromisoformat(str(donnees["maintenant"])[:10])
        return (min(g, aujourdhui) if aujourdhui else g).isoformat()
    except Exception:  # noqa: BLE001
        return str(donnees["jour"])[:10]


def aujourdhui_paris():
    """Jour de Paris (pipelines/heure_paris.py) ; None si illisible (jour_conseil ne plafonne pas)."""
    try:
        from heure_paris import paris
        return paris().date()
    except Exception:  # noqa: BLE001
        return None


def _saisie(texte: str) -> tuple:
    """({joueur: (Min, Off. focus, Rôle, Tir, Agress.)}, lignes de l'Écran 3, ligne « Adversaire : … ») d'une fiche."""
    e2 = texte.split("### Écran 2", 1)[-1].split("### Écran 3", 1)[0]
    e3 = texte.split("### Écran 3", 1)[-1].split("\n## ", 1)[0]
    joueurs = {c[1].strip(): tuple(x.strip() for x in c[-6:-1]) for c in (l.split("|") for l in e2.splitlines() if l.startswith("| "))}
    return joueurs, [l for l in e3.splitlines() if l.startswith("|")], next((l for l in texte.splitlines() if l.startswith("Adversaire :")), "")


def garder_ancienne(ancienne: str, nouvelle: str):
    """22/12 (utilisateur : « pourquoi tu changes encore une fiche, surtout que c'est la même ») : si seul l'ordre des quarts change (mêmes
    joueurs, minutes, réglages, adversaires et test), l'ancienne fiche, avec l'horodatage de la nouvelle ; None sinon."""
    a, n = _saisie(ancienne), _saisie(nouvelle)
    tete = re.compile(r"^<!-- généré le .*-->$", re.M)
    if not a[0] or a != n or not tete.search(ancienne) or not tete.search(nouvelle):
        return None
    return tete.sub(lambda _: tete.search(nouvelle).group(0), ancienne, count=1)


def chemin_sortie(jour: dt.date, cle: str, base=BASE) -> Path:
    return Path(base) / "briefs" / f"{jour.isoformat()}-tactique-amical-{cle}.md"


def main(argv) -> int:
    opt = lambda k: argv[argv.index(k) + 1] if k in argv else None  # noqa: E731
    if opt("--donnees"):  # données figées : jour et clé viennent du fichier
        donnees = json.loads(Path(opt("--donnees")).read_text(encoding="utf-8"))
        jour, cle = dt.date.fromisoformat(donnees["jour"]), donnees["cle"]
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
            print(f"FICHE D'AMICAL NON GÉNÉRÉE : données illisibles ({str(x)[:160]})")
            return ILLISIBLE
    if opt("--figer"):
        Path(opt("--figer")).write_text(json.dumps(donnees, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    code, texte = generer(donnees, charger_config())
    if code:
        print(texte)
        return code
    sortie = Path(opt("--sortie")) if opt("--sortie") else chemin_sortie(jour, cle)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    if sortie.is_file() and (garde := garder_ancienne(sortie.read_text(encoding="utf-8"), texte)):
        texte = garde
        print("fiche gardée : mêmes joueurs, mêmes minutes, mêmes réglages (seul l'ordre des quarts changeait), rien à ressaisir")
    sortie.write_text(texte, encoding="utf-8")
    if not opt("--donnees"):  # conseils exécutables (étape 1d-i bis) ; données figées : aucun conseil écrit
        cfg = charger_config()
        test = test_du_match(donnees)
        ids = cs.enregistrer(conseils_fiche(donnees, cfg, test, reglages(test, cfg["fiche"])), jour_conseil(donnees, aujourdhui_paris()), "fiche_amical")
        print("conseils : " + (", ".join(ids) or "aucun test en cours"))
    print(sortie.relative_to(RACINE) if sortie.is_relative_to(RACINE) else sortie)
    if not opt("--donnees"):  # 28/12 (utilisateur) : page à cases rouges avec chaque fiche
        import fiche_html_basketvibe as fh
        print(fh.apres_fiche(sortie))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
