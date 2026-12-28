"""Réponse finale du passage quotidien BasketVibe (28/12/2026, consigne de l'utilisateur).

« Réponse finale du plan : le tableau des actions et les liens des fiches. Jamais les compos ni les consignes, et un seul tableau, pas
deux. » Un seul tableau Priorité | Catégorie | Action ; les fiches sont des liens (jamais leurs Écrans 1 à 3) ; le tableau Transferts à
10 colonnes reste dans le que-faire (lien « Détail »), ses lignes retenues entrent ici comme actions. Sous le tableau : « Agents : … »,
les agents non lancés, la ligne « git : … ». Fonctions pures. Test : python -I pipelines/test_reponse_finale.py
"""
import re

import forme
import liens
from table_transferts import RENFORTS

CATEGORIES = {c.lower(): c for c in ("Composition", "Tactique", "Entraînement", "Transferts", "Académie/Draft", "Finances", "Export", "Question", "Analyse")}
LIGNES_DOMAINE = (("Entraînement", re.compile(r"^Entraînement : ")), ("Finances", re.compile(r"^Finances : ")), ("Finances", re.compile(r"^Sponsor : ")))
MAX_ACTION = 260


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
               a_saisir_aujourdhui, refaites=None, lien_plan: str = "", exports_avant=(), exports_apres=(), appris=(), lien_page=None) -> str:
    """Réponse finale complète : titre, UN tableau, puis les lignes Agents, agents non lancés, Détail et git. `exports_avant` : exports
    qui ferment une porte du plan (🟥) ; `exports_apres` : les autres (🟩). `appris` (28/12) : ce que les mesures du jour établissent de neuf."""
    lignes = [("🟥 URGENT", "Export", _court(e)) for e in exports_avant] + [("🟩 SUIVI", "Export", _court(e)) for e in exports_apres]
    lignes += rangs_fiches(etats, maintenant, a_saisir_aujourdhui, refaites, lien_page)
    lignes += rangs_transferts(rangs_marche)
    lignes += rangs_domaines(court)
    ordre = {"🟥": 0, "🟧": 1, "🟩": 2}
    lignes.sort(key=lambda r: ordre.get(r[0][:1], 3))  # tri stable : 🟥 puis 🟧 puis 🟩, l'ordre d'origine gardé dans chaque classe
    t = [f"# BasketVibe — {jour:%d/%m} {maintenant:%H:%M}", "", "| Priorité | Catégorie | Action |", "|---|---|---|"]
    t += [f"| {p} | {c} | {a} |" for p, c, a in lignes] or ["| 🟩 SUIVI | Question | aucune action ouverte aujourd'hui |"]
    t += [""] + ([f"Appris : {' ; '.join(appris)}".replace("Off. focus", "focus offensif")] if appris else []) + [agents.strip()] + [l for l in non_lances] + ([f"Détail : {lien_plan}"] if lien_plan else []) + [f"git : {git}"]
    return "\n".join(t) + "\n"


def fautes(texte: str) -> list:
    """Contrôle de la réponse finale : un seul tableau (Priorité | Catégorie | Action), aucun écran de fiche, aucune consigne de joueur."""
    f = []
    tabs = forme.tableaux(texte)
    if len(tabs) != 1:
        f.append(f"réponse finale : {len(tabs)} tableaux au lieu d'un seul")
    if tabs and tabs[0][0][:3] != ["priorite", "categorie", "action"]:
        f.append("réponse finale : colonnes attendues Priorité | Catégorie | Action")
    if re.search(r"Écran [123]|^\| *Joueur *\|.*Min|Off\. focus|Focus défensif", texte, re.M):
        f.append("réponse finale : composition ou consigne dans la réponse (liens seulement)")
    f += forme.fautes_de(texte, "basketvibe")
    return f
