"""Réponse finale du passage quotidien BasketVibe (28/12/2026, consigne de l'utilisateur).

« Réponse finale du plan : le tableau des actions et les liens des fiches. Jamais les compos ni les consignes, et un seul tableau, pas
deux. » 29/12 : la forme commune à tous les jeux (sept parties, exports et actions en tableaux) ; les fiches sont des liens (jamais leurs Écrans 1 à 3) ; le tableau Transferts à
10 colonnes reste dans le que-faire (lien « Détail »), ses lignes retenues entrent ici comme actions. Sous le tableau : « Agents : … »,
les agents non lancés, la ligne « git : … ». Fonctions pures. Test : python -I pipelines/test_reponse_finale.py
"""
import re

import forme
import forme_commune
import liens
from table_transferts import RENFORTS

CATEGORIES = {c.lower(): c for c in ("Composition", "Tactique", "Entraînement", "Transferts", "Académie/Draft", "Finances", "Export", "Question", "Analyse")}
LIGNES_DOMAINE = (("Entraînement", re.compile(r"^Entraînement : ")), ("Finances", re.compile(r"^Finances : ")), ("Finances", re.compile(r"^Sponsor : ")))
MAX_ACTION = 260
GIT_BON = re.compile(r"pouss|rien à commiter|non demandé", re.I)
TABLEAUX = (["sujet", "action"], ["sujet", "ma proposition"], ["page", "pourquoi"], ["page"])


def _maj(t) -> str:
    return t[:1].upper() + t[1:]


def _cel(t) -> str:
    return str(t).replace("|", "/").replace("\n", " ").strip()


def _court(t, n=MAX_ACTION) -> str:
    t = _cel(t)
    return t if len(t) <= n else t[:n - 1].rstrip() + "…"


def rangs_fiches(etats: list, maintenant, a_saisir_aujourdhui, refaites=None, lien_page=None) -> list:
    """[(pastille, "Composition", action)] : une ligne par fiche à saisir aujourd'hui, avec son lien (jamais ses écrans). Fiche périmée
    ou régénération en échec : ligne 🟥 « ne la saisis pas ». `a_saisir_aujourdhui(echeance, maintenant)` = horizon_saisie.
    `lien_page(fiche)` (28/12) : lien de la page à cases rouges, None si elle ne montre pas la fiche actuelle."""
    refaites = refaites or {}
    out, vus = [], set()
    for e in sorted(etats or [], key=lambda e: (e.get("echeance") is None, e.get("echeance") or maintenant)):
        f, ech = e.get("fiche"), e.get("echeance")
        if e.get("type") != "match" or not f or f in vus or not a_saisir_aujourdhui(ech, maintenant):
            continue
        vus.add(f)
        r = refaites.get(f)
        quand = f"{ech:%d/%m %H:%M}" if ech else "heure inconnue"
        lien = liens.md(f if str(f).startswith("outputs/") else f"outputs/basketvibe/{f}")
        rouge = (lien_page(f) if lien_page else None) or ""
        rouge += " · " if rouge else ""
        genre = e.get("genre")
        if (r is not None and not r["ok"]) or (e.get("perimee") and r is None):
            out.append(("🟥 URGENT", "Composition", f"{e['evenement']} : fiche périmée, ne la saisis pas — "
                        f"{(r or {}).get('raison') or e.get('perimee')} ({lien})"))
            continue
        suite = " ; après la saisie, exporte la page du match sauvegardé" if genre in ("ligue", "coupe") else ""
        out.append(("🟥 URGENT" if genre in ("ligue", "coupe") else "🟧 IMPORTANT", "Composition",
                    f"saisis et sauvegarde {e['evenement']} avant {quand}{suite} — {rouge}fiche : {lien}"))
    return out


def rangs_domaines(court: str) -> list:
    """Lignes Entraînement, Finances et Sponsor du plan court, une ligne de tableau chacune (🟩 SUIVI, texte coupé)."""
    out = []
    for l in (court or "").splitlines():
        for cat, motif in LIGNES_DOMAINE:
            if motif.match(l):
                out.append(("🟩 SUIVI" if "🟥" not in l else "🟥 URGENT", cat, _court(re.sub(r"^[^:]+ : (?:🟥 )?", "", l))))
    return out


def rangs_transferts(rangs: list, n_ecartes_nom: bool = False) -> list:
    """[(pastille, "Transferts", action)] depuis les rangs de table_transferts.table : achats, refus de la police et ventes (🟧) ;
    les écartés (🟩) restent dans le que-faire, sauf la ligne des meilleurs renforts (28/12, utilisateur : « tu dois connaître les meilleurs
    joueurs et ceux qui amélioreraient notre équipe »)."""
    return [(p, "Transferts", _cel(f"{nom} : {verdict}") if nom == RENFORTS else _court(f"{nom} : {verdict}"))
            for p, nom, verdict in rangs if p != "🟩 SUIVI" or nom == RENFORTS]


def construire(jour, maintenant, court: str, etats: list, rangs_marche: list, agents: str, non_lances: list, git: str,
               a_saisir_aujourdhui, refaites=None, lien_plan: str = "", exports_avant=(), exports_apres=(), appris=(), lien_page=None, etude=(), question=None) -> str:
    """Réponse finale complète, dans la forme commune à tous les jeux (forme_commune.py). `exports_avant` : exports qui ferment une porte du
    plan (🟥) ; `exports_apres` : les autres (🟩). `appris` (28/12) : ce que les mesures du jour établissent de neuf. 30/12 (« épuré et simple à
    lire ») : agents et git ne s'affichent que s'ils ont échoué ; le reste est dans le fichier du jour (lien « Détail »)."""
    lignes = rangs_fiches(etats, maintenant, a_saisir_aujourdhui, refaites, lien_page)
    lignes += rangs_transferts(rangs_marche)
    lignes += rangs_domaines(court)
    p = forme_commune.basketvibe(court or "", maintenant, faire=lignes, exports=[("🟥", e) for e in exports_avant] + [("🟩", e) for e in exports_apres])
    p["etude"] += [f"Appris : {' ; '.join(appris)}".replace("Off. focus", "focus offensif")] if appris else []
    p["etude"] += list(etude)  # 29/12 : les nouveautés du jeu mesurées sur nos données
    p["decider"] += [("Question", question)] if question else []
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
