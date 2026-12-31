"""Réponse finale du passage quotidien BasketVibe (28/12/2026, consigne de l'utilisateur).

« Réponse finale du plan : le tableau des actions et les liens des fiches. Jamais les compos ni les consignes, et un seul tableau, pas
deux. » 29/12 : la forme commune à tous les jeux (sept parties, exports et actions en tableaux) ; les fiches sont des liens (jamais leurs Écrans 1 à 3) ; le tableau Transferts à
10 colonnes reste dans le que-faire (lien « Détail »), ses lignes retenues entrent ici comme actions. Sous le tableau : « Agents : … »,
les agents non lancés, la ligne « git : … ». Fonctions pures. Test : python -I pipelines/test_reponse_finale.py
"""
import datetime as dt
import re

import forme
import forme_commune
import liens
from table_transferts import RENFORTS

# 30/12 (« s'ils ne sont pas achetés je m'en fous d'eux » ; « ta réponse doit être définitive ») : ni refus, ni écarté, ni achat pas encore contrôlé
PAS_DEFINITIF = re.compile(rf"{RENFORTS}|police d'abord|Police : \W*ne pas |sans police du jour|écarté", re.I)

CATEGORIES = {c.lower(): c for c in ("Composition", "Tactique", "Entraînement", "Transferts", "Académie/Draft", "Finances", "Export", "Question", "Analyse")}
LIGNES_DOMAINE = (("Entraînement", re.compile(r"^Entraînement : ")), ("Finances", re.compile(r"^Finances : ")), ("Finances", re.compile(r"^Sponsor : ")))
MAX_ACTION = 260
GIT_BON = re.compile(r"pouss|rien à commiter|non demandé", re.I)
TABLEAUX = (["sujet", "action"], ["sujet", "ma proposition"], ["page", "pourquoi"], ["page"])


NOMS = {"Off. focus": "Focus offensif", "Agress.": "Agressivité"}
MESURES = {"points par tir": "point par tir", "fautes/36": "faute provoquée pour 36 min", "tirs / 36": "tir pour 36 min", "points / 36": "point pour 36 min",
           "réussite adverse à 2": "% de réussite adverse à 2 points", "réussite adverse à 3": "% de réussite adverse à 3 points"}


def clair(x: str) -> str:
    """30/12 : une mesure du moteur dite en français, sans intervalle : « Tir, un cran de plus : −0,06 point par tir, c'est sûr »."""
    m = re.match(r"(?:défense, (?P<z>[^,]+), (?P<md>[^:]+)|(?P<m>[^,:]+), un cran de (?P<c>[^:]+)) : (?P<e>établi|plus établi) \((?P<v>[+−-]?[\d,.]+)", x)
    if not m:
        return re.sub(r" \[[^\]]*\]", "", x)
    quoi = f"défense {m['z']}" if m["z"] else f"{NOMS.get(m['c'], m['c'])}, un cran de plus"
    mes = (m["md"] or m["m"]).strip()
    return f"{quoi} : {m['v']} {MESURES.get(mes, mes)}, {'c’est sûr' if m['e'] == 'établi' else 'ce n’est plus sûr'}"


def _maj(t) -> str:
    return t[:1].upper() + t[1:]


def _cel(t) -> str:
    return str(t).replace("|", "/").replace("\n", " ").strip()


def _court(t, n=MAX_ACTION) -> str:
    t = _cel(t)
    return t if len(t) <= n else t[:n - 1].rstrip() + "…"


def marquer_declarees(etats: list, cles: list) -> None:
    """e["declaree"] : la composition de ce match est déclarée faite au registre (`[clé=<adversaire> jj/mm]`). 30/12 (« je t'ai dit c'est
    fait ») : elle n'est plus redemandée, sauf fiche périmée."""
    import aujourdhui as auj
    for e in etats or []:
        m = re.match(r"\w+ contre (.+), (\d\d)/(\d\d)$", e.get("evenement") or "")
        if e.get("type") != "match" or not m or not e.get("echeance") or e.get("perimee"):
            continue
        an = e["echeance"].year + (1 if int(m[3]) < e["echeance"].month else 0)
        if auj.cle_match(cles, m[1], dt.date(an, int(m[3]), int(m[2]))):
            e["declaree"] = True


def rangs_fiches(etats: list, maintenant, a_saisir_aujourdhui, refaites=None, lien_page=None, une_seule=False) -> list:
    """[(pastille, "Composition", action)] : une ligne par fiche à saisir aujourd'hui, avec son lien (jamais ses écrans). Fiche périmée
    ou régénération en échec : ligne 🟥 « ne la saisis pas ». `a_saisir_aujourdhui(echeance, maintenant)` = horizon_saisie.
    `lien_page(fiche)` (28/12) : lien de la page à cases rouges, None si elle ne montre pas la fiche actuelle. `une_seule` (30/12, « la
    grande page à la place des fiches ») : aucun lien par ligne, la page du jour est citée une fois sous le tableau."""
    refaites = refaites or {}
    out, vus = [], set()
    for e in sorted(etats or [], key=lambda e: (e.get("echeance") is None, e.get("echeance") or maintenant)):
        f, ech = e.get("fiche"), e.get("echeance")
        if e.get("type") != "match" or not f or f in vus or e.get("declaree") or not a_saisir_aujourdhui(ech, maintenant):
            continue
        vus.add(f)
        r = refaites.get(f)
        quand = f"{ech:%d/%m %H:%M}" if ech else "heure inconnue"
        rouge = lien_page(f) if lien_page else None  # 30/12 : un seul lien, la page à cases rouges ; sans elle, la fiche du match
        lien = "la fiche du jour" if une_seule else rouge or liens.md(f if str(f).startswith("outputs/") else f"outputs/basketvibe/{f}")
        genre = e.get("genre")
        if (r is not None and not r["ok"]) or (e.get("perimee") and r is None):
            # 30/12 (« fiche périmée ? je l'ai faite hier ») : jamais « ne la saisis pas » sans rien d'autre ; la dernière fiche reste la meilleure
            out.append(("🟥 URGENT", "Composition", f"{e['evenement']} : saisis la dernière fiche ({lien}) ; je n'ai pas pu la refaire avec "
                        f"l'effectif du jour, vérifie seulement qu'aucun joueur du cinq n'est blessé"))
            continue
        suite = " ; après la saisie, exporte la page du match sauvegardé" if genre in ("ligue", "coupe") else ""
        out.append(("🟥 URGENT" if genre in ("ligue", "coupe") else "🟧 IMPORTANT", "Composition",
                    f"saisis et sauvegarde {e['evenement']} avant {quand}{suite}" + ("" if une_seule else f" — {lien}")))
    return out


def rangs_domaines(court: str) -> list:
    """Lignes Entraînement, Finances et Sponsor du plan court, une ligne de tableau chacune (🟩 SUIVI, texte coupé)."""
    out = []
    for l in (court or "").splitlines():
        for cat, motif in LIGNES_DOMAINE:
            if motif.match(l):
                out.append(("🟩 SUIVI" if "🟥" not in l else "🟥 URGENT", cat, _court(re.sub(r"^[^:]+ : (?:🟥 )?", "", l))))
    return out


def rangs_academie(court: str) -> list:
    """31/12 (utilisateur : « tester Édouard Leroy en rouge pour qu'on le voie ») : les prospects de l'académie à tester ou à signer, lus sous
    « Décisions : » du plan court (marqueur « TSP max »), une ligne 🟥 chacune. Le test coûte 25 000 (skill basketvibe-academie)."""
    out = []
    for l in (court or "").splitlines():
        m = re.match(r"^- (.+?) \((\w+), (\d+) ans\) : (?:(tester)\b.*TSP max|(signer) — test )", l)
        if m:
            nom, poste, age, tester, signer = m.groups()
            verdict = tester or signer
            out.append(("🟥 URGENT", "Académie/Draft", f"{verdict} {nom} ({poste}, {age} ans)" + (" : 25 000, un seul test, résultat le jour même" if verdict == "tester" else "")))
    return out


def rangs_transferts(rangs: list, n_ecartes_nom: bool = False) -> list:
    """[(pastille, "Transferts", action)] depuis les rangs de table_transferts.table : achats et ventes que la police a acceptés ou qui n'en
    ont pas besoin. Refusés, écartés, meilleurs renforts trop chers et pas encore contrôlés restent dans le fichier du jour (30/12)."""
    return [(p, "Transferts", _court(f"{nom} : {verdict}")) for p, nom, verdict in rangs
            if p != "🟩 SUIVI" and not PAS_DEFINITIF.search(f"{nom} : {verdict}")]


def definitif(p: dict) -> dict:
    """30/12 : la réponse sans ce qui n'est pas tranché (transfert refusé ou pas encore contrôlé, mesure sur laquelle on ne peut pas conclure)."""
    p["alertes"] = [x for x in p["alertes"] if not PAS_DEFINITIF.search(str(x))]
    p["faire"] = [x for x in p["faire"] if not (x[1] == "Transferts" and PAS_DEFINITIF.search(str(x[2])))]
    p["decider"] = [x for x in p["decider"] if not (x[0] == "Transferts" and PAS_DEFINITIF.search(str(x[1])))]
    p["etude"] = [x for x in p["etude"] if "pas encore assez" not in x]
    return p


def construire(jour, maintenant, court: str, etats: list, rangs_marche: list, agents: str, non_lances: list, git: str,
               a_saisir_aujourdhui, refaites=None, lien_plan: str = "", exports_avant=(), exports_apres=(), appris=(), lien_page=None, etude=(), question=None,
               page_du_jour: str | None = None) -> str:
    """Réponse finale complète, dans la forme commune à tous les jeux (forme_commune.py). `exports_avant` : exports qui ferment une porte du
    plan (🟥) ; `exports_apres` : les autres (🟩). `appris` (28/12) : ce que les mesures du jour établissent de neuf. 30/12 (« épuré et simple à
    lire ») : agents et git ne s'affichent que s'ils ont échoué ; le reste est dans le fichier du jour (lien « Détail »)."""
    lignes = rangs_fiches(etats, maintenant, a_saisir_aujourdhui, refaites, lien_page, une_seule=bool(page_du_jour))
    lignes += rangs_transferts(rangs_marche)
    lignes += rangs_domaines(court)
    lignes += rangs_academie(court)
    # 31/12 (utilisateur : « il faut dire aussi export des matchs pour le Match Engine ») : un export d'étude du moteur est une action, pas « quand tu as le temps »
    moteur = [e for e in exports_apres if "étude du moteur" in str(e)]
    lignes += [("🟧 IMPORTANT", "Tactique", f"exporte {str(e)[:1].lower()}{str(e)[1:]}") for e in moteur]
    exports_apres = [e for e in exports_apres if e not in moteur]
    p = forme_commune.basketvibe(court or "", maintenant, faire=lignes, exports=[("🟥", e) for e in exports_avant] + [("🟩", e) for e in exports_apres])
    p["etude"] += [_maj(clair(x)) for x in appris]  # 30/12 : une ligne par chose apprise, en français
    p["etude"] += list(etude)  # 29/12 : les nouveautés du jeu mesurées sur nos données
    p["decider"] += [("Question", question)] if question else []
    p = definitif(p)
    if page_du_jour:
        p["lien"] = page_du_jour
    p["notes"] = [f"🟧 {_maj(x)}" for x in non_lances] + ([] if GIT_BON.search(git) else [f"🟥 Pas envoyé sur main : {git}"]) \
        + ([f"Détail : {lien_plan}"] if lien_plan else [])
    return forme_commune.rendre(p)


def fautes(texte: str) -> list:
    """Contrôle de la réponse finale : les tableaux de la forme commune seulement, aucun écran de fiche, aucune consigne de joueur."""
    f = []
    tabs = forme.tableaux(texte)
    if any(x[0] not in TABLEAUX for x in tabs) or len(tabs) > 3:
        f.append(f"réponse finale : {len(tabs)} tableaux, attendus au plus trois (exports, à faire, à décider)")
    f += [f"réponse finale : manque {x}" for x in forme_commune.fautes(texte)]  # 29/12 : même forme que les autres jeux
    if re.search(r"Écran [123]|^\| *Joueur *\|.*Min|Off\. focus|Focus défensif", texte, re.M):
        f.append("réponse finale : composition ou consigne dans la réponse (liens seulement)")
    f += forme.fautes_de(texte, "basketvibe")
    return f
