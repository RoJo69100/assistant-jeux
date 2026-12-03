"""Rapport de match Hockey Nation (moteur unique, étape 3 du 03/12/2026) : un fichier par match PRO joué,
outputs/hockeynation/rapports/AAAA-MM-JJ-pro-<adversaire>.md.

Squelette commun pipelines/rapport.py (refus, rendre). Contenu propre au jeu, déplacé tel quel d'aujourdhui_hockeynation.py :
moyennes, juge_match (xG, réalisation, arrêts du gardien), regles_du_match. Le bloc 3 du plan lit les mêmes fonctions (juger) :
le rapport reprend mot pour mot ses lignes pour le match, puis le jugement des conseils (cycle commun pipelines/conseils.py,
appelé ici après chaque match PRO exporté : conseils.juger_echeances).
Écarts du rapport au bloc 3 (aucun dans les lignes du match) : un titre ; une section « facteurs contre les moyennes V/D »
absente (aucune clé rapport_match.facteurs dans hockeynation.yaml : rien de calculé) ; une section des conseils jugés.
"""
import re
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import match_engine_etat as me  # noqa: E402
import rapport  # noqa: E402

RACINE = ICI.parent
DOSSIER = RACINE / "outputs" / "hockeynation" / "rapports"
ENTETES = (["Équipe", "Match", "Résultat", "Mérité ou non", "Règle du registre"],
           ["Équipe", "Match perdu", "Échelle", "Pouvait-on gagner", "Changer la structure"])


def moyennes(ms, gardiens_par_match, exclu):
    """Réalisation et arrêts moyens des autres matchs de ligue de l'équipe : (buts, tirs, arrêts, tirs subis, n)."""
    autres = [m for m in ms if m["game_id"] != exclu]
    gb, gt = sum(m["bn"] for m in autres), sum(m["tn"] for m in autres)
    ga = gs = 0
    for m in autres:
        g = gardiens_par_match.get(m["game_id"])
        if g:
            ga, gs = ga + g["arrets"], gs + g["tirs"]
    return gb, gt, ga, gs, len(autres)


def juge_match(m, comparaison, gardien):
    """(mérité, pouvait-on gagner, changer la structure, échelle) en mots, avec n et intervalle (H3a, H3b)."""
    gb, gt, ga, gs, n = comparaison
    if m.get("xn") is None or m.get("xe") is None:   # 01/12 : page sans xG (ancienne ou match en cours)
        return "indéterminé : xG absent de la page du match", "indéterminé : xG absent", "non : pas de mesure", "xG absent · tactique non mesurable"
    if not n or not gt:
        return "indéterminé : aucun autre match de ligue de l'équipe cette saison", "indéterminé : aucun match de comparaison", "non : pas de comparaison", "composition non lue · tactique non mesurable"
    r_moy = gb / gt
    a_moy = ga / gs if gs else None
    r_bas = me.wilson(m["bn"], m["tn"])[1] < r_moy if m["tn"] else False
    arr = (gardien["arrets"], gardien["tirs"]) if gardien and gardien["tirs"] else None
    a_bas = bool(arr and a_moy is not None and me.wilson(*arr)[1] < a_moy)
    r_sous = bool(m["tn"] and m["bn"] / m["tn"] < r_moy)
    a_sous = bool(arr and a_moy is not None and arr[0] / arr[1] < a_moy)
    volume_pour = m["xn"] > m["xe"]
    mesures = f"réalisation {me.pct(m['bn'], m['tn'])} ({me.ic(m['bn'], m['tn'])}) contre {100 * r_moy:.1f} % en moyenne" + \
              (f" ; arrêts {me.pct(*arr)} contre {100 * a_moy:.1f} %" if arr and a_moy is not None else "")
    if m["my_result"] == "L":
        merite = ("non mérité" if volume_pour and (r_sous or a_sous) else "mérité" if not volume_pour else "indéterminé") + f", sur {n} matchs"
    elif m["my_result"] == "W":
        merite = ("non mérité" if not volume_pour and (not r_sous or not a_sous) and (m["bn"] / m["tn"] >= r_moy if m["tn"] else False) else "mérité" if volume_pour else "indéterminé") + f", sur {n} matchs"
    else:
        merite = "indéterminé"
    if m["my_result"] != "L":
        return merite, "", "", ""
    if volume_pour and (r_bas or a_bas):
        gagner = f"oui : xG {m['xn']:.2f} contre {m['xe']:.2f} et {mesures}"
    elif not volume_pour and m["tn"] < m["te"]:
        gagner = f"non : xG {m['xn']:.2f} contre {m['xe']:.2f}, tirs {m['tn']} contre {m['te']}"
    else:
        gagner = f"indéterminé : {mesures}"
    echelle = f"force relative : xG {m['xn']:.2f} contre {m['xe']:.2f} · hasard : {'écart décelable' if (r_bas or a_bas) else 'écart non décelable'} · tactique non mesurable"
    return merite, gagner, "", echelle


def regles_du_match(m, gardien):
    """Règles du registre que ce match soutient (« pour ») ou contredit (« contre »), dites en mots."""
    res = []
    reussite_bas = m["tn"] and m["te"] and m["bn"] / m["tn"] < m["bo"] / m["te"]
    sv = gardien["arrets"] / gardien["tirs"] if gardien and gardien["tirs"] else None
    if m["my_result"] == "L":
        if reussite_bas:
            res.append("réalisation, pas volume : pour")
        if sv is not None and sv < me.SEUIL_GARDIEN_D:
            res.append("gardien sous le seuil d'arrêts : pour")
        if (m.get("ppge") or 0) > 0:
            res.append("défense en infériorité (but adverse en jeu de puissance) : pour")
        if m["fow"] >= m["fol"] and m["fow"] + m["fol"]:
            res.append("mises au jeu sans lien avec le résultat : pour")
    elif m["my_result"] == "W":
        if reussite_bas:
            res.append("réalisation, pas volume : contre")
        if sv is not None and sv < me.SEUIL_GARDIEN_D:
            res.append("gardien sous le seuil d'arrêts : contre")
    return res


def juger(j, d, pool, gardiens, serie_ligue):
    """(mérité, règles en mots, (échelle, pouvait-on gagner, changer la structure) si défaite sinon None) d'un match joué.
    serie_ligue : matchs de ligue de l'équipe (saison, ou tous à défaut) ; corps sorti de aujourdhui_hockeynation.bloc_matchs."""
    merite, gagner, _, echelle = juge_match(d, moyennes(pool, gardiens, j["game_id"]), gardiens.get(j["game_id"]))
    regles = regles_du_match(d, gardiens.get(j["game_id"]))
    defaite = None
    if j["my_result"] == "L":
        derniers = sorted([m for m in serie_ligue if m.get("xn") is not None and m.get("xe") is not None], key=lambda m: str(m["jour"]))[-5:]   # 01/12 : sans xG écarté
        contre_nous = sum(1 for m in derniers if m["xn"] < m["xe"])
        changer = (f"oui : volume contre nous dans {contre_nous} des {len(derniers)} derniers matchs de ligue"
                   if gagner.startswith("non") and contre_nous >= 3 else
                   f"non : volume contre nous dans {contre_nous} des {len(derniers)} derniers matchs de ligue")
        defaite = (echelle, gagner, changer)
    return merite, " ; ".join(regles) if regles else "aucune règle concernée", defaite


# ---- Rapport (squelette commun rapport.generer) ----------------------------------------------------------------------------

def table(entetes, rows):
    """Même rendu que aujourdhui_hockeynation.table."""
    return ["| " + " | ".join(entetes) + " |", "|" + "---|" * len(entetes)] + ["| " + " | ".join(str(c).replace("|", "/") for c in r) + " |" for r in rows]


def refus(donnees, cfg):
    if donnees.get("equipe") != "PRO":
        return "rapport non généré : seuls les matchs PRO ont un rapport"
    if not donnees.get("ligne") or donnees["ligne"][2] not in ("Victoire", "Défaite"):
        return "rapport non généré : match sans résultat (my_result) en base"
    return None


def rendre(donnees, cfg):
    ligne, defaite = donnees["ligne"], donnees.get("defaite")
    L = [f"# Rapport de match PRO — {ligne[1]}", "",
         "Chiffres calculés par `pipelines/rapport_match_hockeynation.py` (mêmes fonctions que le bloc 3 du plan) ; aucun chiffre "
         "écrit par un agent.", "", "## 1. Résultat et mérite", ""] + table(ENTETES[0], [ligne]) + [""]
    if defaite:
        L += table(ENTETES[1], [defaite]) + [""]
    L += ["## 2. Facteurs contre les moyennes victoires et défaites", "",
          "Non calculés : aucune clé `rapport_match.facteurs` dans docs/attentes/jeux/hockeynation.yaml." if not cfg.get("facteurs")
          else "Facteurs : voir rapport.facteurs.", "", "## 3. Conseils jugés après ce match", ""]
    juges = donnees.get("conseils") or {}
    L += [f"- {cid} : {statut}" for cid, statut in juges.items()] or ["- aucun conseil dont la fenêtre se termine à ce match"]
    return "\n".join(L) + "\n"


def nom_fichier(jour, ligne):
    m = re.search(r"contre (.+)$", ligne[1])
    adv = re.sub(r"[^a-z0-9]+", "-", (m.group(1) if m else "adversaire").lower()).strip("-")
    return f"{jour}-pro-{adv}.md"


def ecrire(par_match, dossier=DOSSIER, juger_conseils=True, date=None, base=None, fichier_conseils=None):
    """Un rapport par match PRO joué du bloc 3 sans fichier ; juge d'abord les conseils dont la fenêtre se termine à ce match
    (lecture de la base : hockeynation_mesures.lire_base). par_match : {game_id: {equipe, jour, ligne, defaite, scheduled_at}}.
    Retour : chemins écrits."""
    ecrits = []
    for gid, x in sorted(par_match.items(), key=lambda kv: str(kv[1]["scheduled_at"])):
        if x["equipe"] != "PRO":
            continue
        f = Path(dossier) / nom_fichier(x["jour"], x["ligne"])
        if f.exists():
            continue
        donnees = dict(x)
        if juger_conseils:
            import conseils as co
            import hockeynation_mesures as hm
            base = base or hm.lire_base()
            m = next((s for s in base["serie"] if s["game_id"] == str(gid)), None)
            if m is not None:
                donnees["conseils"] = co.juger_echeances(fichier_conseils or co.config("hockeynation")["fichier"], {**base, "match": m}, hm,
                                                         str(date or x["jour"]), hm.ENTETE)
        code, texte = rapport.generer(donnees, {}, sys.modules[__name__])
        if code == 0:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(texte, encoding="utf-8")
            ecrits.append(f)
    return ecrits
