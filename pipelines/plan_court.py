"""Plan court BasketVibe (04/12/2026) : 40 lignes au plus, que des décisions ; le détail va dans plan-detail-<jour>.md.

python -I pipelines/aujourdhui.py basketvibe          -> plan court
python -I pipelines/aujourdhui.py basketvibe --detail -> plan détaillé + bloc de session
"""
import datetime as dt
import re
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
RACINE = ICI.parent
SORTIE = RACINE / "outputs" / "basketvibe"
LIGNES_MAX = 40
DECISION = re.compile(r"Enchère (?:sur|maximale)|Vendre |Mets .+ en vente|Acheter |tester|Tester|[Ss]igner|[Ii]gnorer|revente", re.I)
CHEMINS = {"detail": "plan-detail-{jour}.md", "session": "session-{jour}.md"}


def ligne_prochain_match(m, jour) -> str:
    genre = "ligue" if str(m.get("kind", "")).lower() in ("league", "ligue") else str(m.get("kind", "match"))
    manche = f" J{m['manche']}" if m.get("manche") not in (None, "") and genre == "ligue" else ""
    quand = "aujourd'hui" if m["jour"] == jour else f"le {m['jour']:%d/%m}"
    return f"Prochain match : {genre}{manche} {quand} contre {m['adv']}"


def fiche_du_match(m, jour):
    """(chemin relatif de la fiche si elle existe, commande du générateur sinon)."""
    import etat_jour as ej
    genre = "ligue" if str(m.get("kind", "")).lower() in ("league", "ligue") else str(m.get("kind", "amical"))
    cle = ej._cle_fichier({"type": "match", "adversaire": m["adv"], "jour": m["jour"]})
    trouves = sorted(SORTIE.rglob(f"*{cle}*.md")) if SORTIE.exists() else []
    if trouves:
        return trouves[-1].relative_to(RACINE).as_posix(), None
    return None, ej.commande_fiche_match(genre, m["adv"], m["jour"])


def construire(res, donnees, jour, maintenant, detail=None, lignes_jeunes=()) -> str:
    import liens
    L = [f"# BasketVibe — {jour:%d/%m} {maintenant:%H:%M}", ""]
    import fraicheur  # 04/12 : mêmes portes que les générateurs de fiche (fraicheur.verifier), puis les exports propres au plan
    exports = fraicheur.lignes_exports(fraicheur.verifier(donnees, maintenant)) if donnees else []
    exports += [e for e in (res.get("exports") or []) if not any(e.split(" : ")[0][:40] in x for x in exports)]
    L.append("Exports à faire : " + (" ; ".join(exports[:6]) if exports else "aucun"))
    L.append("")
    L.append("Décisions :")
    decisions = [a for a in res.get("actions", []) if DECISION.search(f"{a[2]} {a[3] or ''}") and not a[2].startswith("Académie, rapport")]
    for limite, _, action, det, _src in sorted(decisions, key=lambda a: (a[0] is None, a[0] or dt.datetime.max, a[1]))[:10]:
        L.append(f"- {limite:%H:%M} {action}" if limite else f"- {action}")
    if not decisions:
        L.append("- aucune")
    textes = " ".join(a[2] for a in decisions)
    for t in [t for t in lignes_jeunes if t.split(" (")[0] not in textes][:8]:
        L.append(f"- {t}")
    L.append("")
    try:
        import que_faire_blocs as qfb
        ms = qfb._matchs_ligue_coupe(donnees, jour, maintenant)
    except Exception:  # aperçu absent ou vue illisible : dit tel quel
        ms = []
    if ms:
        m = ms[0]
        L.append(ligne_prochain_match(m, jour))
        fiche, cmd = fiche_du_match(m, jour)
        L.append(f"Fiche : {liens.md(fiche)}" if fiche else f"Fiche : à générer — {cmd}")
    else:
        L.append("Prochain match : inconnu (aperçu adverse absent de la base)")
    if detail:
        L.append("")
        L.append(f"Détail : {liens.md(detail)} (option --detail)")
    return "\n".join(L[:LIGNES_MAX]) + "\n"


def ecrire(jour, rendu, session):
    """Écrit plan-detail-<jour>.md et session-<jour>.md ; renvoie le chemin relatif du détail."""
    SORTIE.mkdir(parents=True, exist_ok=True)
    d = SORTIE / CHEMINS["detail"].format(jour=jour.isoformat())
    d.write_text(rendu, encoding="utf-8")
    if session:
        (SORTIE / CHEMINS["session"].format(jour=jour.isoformat())).write_text(session, encoding="utf-8")
    return d.relative_to(RACINE).as_posix()
