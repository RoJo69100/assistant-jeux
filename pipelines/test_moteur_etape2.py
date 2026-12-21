"""Tests d'acceptation de l'étape 2 du moteur unique (03/12/2026) : porte de fraîcheur et lecture communes
(docs/etudes/2026-12-03-moteur-unique.md, section 4, étape 2). Sans réseau ni base.

- fixture Hockey Nation (Roster de 30 h, Lineups de 2 h) → « Étape 0 : exporte Roster » et aucune fiche ;
- sorties identiques à bloc_exports et porte_tactique d'avant le déplacement sur les registres fait-*.md existants, plan
  BasketVibe identique octet pour octet : pipelines/test_parite_moteur.py (sorties figées avant le déplacement) ;
- tests de fraicheur.py passés sans changement du fichier de test ;
- chaque seuil des clés `fraicheur` des deux yaml a sa source ; lecteur et registre uniques appelés par Hockey Nation.
Lancer : python -I pipelines/test_moteur_etape2.py   (code 1 si un cas se trompe)
"""
import json
import subprocess
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent
sys.path.insert(0, str(ICI))
import amical_auto  # noqa: E402
amical_auto.actif = lambda: True  # 18/12 (étape 2) : ce test affirme le comportement d'avant, amical_auto vrai ; le mode faux est dans test_amical_auto
import aujourdhui as auj  # noqa: E402
import aujourdhui_hockeynation as hn  # noqa: E402
import fraicheur as fr  # noqa: E402
import test_aujourdhui_hockeynation as th  # noqa: E402


def lancer(script):
    p = subprocess.run([sys.executable, "-I", str(ICI / script)], capture_output=True, text=True, encoding="utf-8")
    return p.returncode, (p.stdout.strip().splitlines() or [""])[-1]


def age(ecran, h, statut):
    def f(l):
        for r in l:
            if r["k"] == "export":
                e = json.loads(r["v"])
                if e["ecran"].startswith(ecran):
                    e["age_h"], e["statut"] = h, statut
                    r["v"] = json.dumps(e, ensure_ascii=False)
    return f


def porte_hn():
    d = th.modifier(th.charger(), "divers", age("Roster", 30, "🟧 à refaire"))
    d = th.modifier(d, "divers", age("Lineups PRO", 2, "🟩 à jour"))
    t2 = th.plan(d)["temps2"]
    yield "HN Roster 30 h, Lineups 2 h → « ## Étape 0 : exporte Roster » en tête", t2.split("\n", 3)[2] == "## Étape 0 : exporte Roster"
    yield "HN Roster 30 h → ligne au format commun (🟥 URGENT | Export | exporte Roster — 30 h …)", \
        "| 🟥 URGENT | Export | exporte Roster — 30 h (relevé du 2026-11-06 16:24) — pourquoi : forme, fatigue et effectif des 4 équipes |" in t2
    yield "HN Roster 30 h → aucune fiche ni saisie de lineup PRO", "Saisis la lineup PRO" not in t2 and "Génère la fiche PRO" not in t2 \
        and "tactique-pro" not in t2
    yield "HN Lineups 2 h seul en règle : pas d'Étape 0 sur Lineups", "exporte Lineups PRO" not in t2
    yield "HN exports frais → pas d'Étape 0", "Étape 0" not in th.plan(th.charger())["temps2"]


def seuils_sources():
    bv, hnc = fr.config("basketvibe"), fr.config("hockeynation")
    seuils = [s for p in bv["portes"].values() for k, s in p.items() if isinstance(s, dict)]
    seuils += [bv["traitement"], bv["fenetre_match_jours"]] + [s for p in hnc["portes"].values() for s in p["exports"]] + hnc["exports_utiles"]
    yield f"chaque seuil des deux yaml a une source ({len(seuils)} seuils)", all(s.get("source") for s in seuils)
    yield "BasketVibe : Marché 6 h, Roster de ligue 24 h après dimanche 04:00, amical 72 h, Finances 24 h (yaml)", (
        fr.MARCHE_MAX_H, bv["portes"]["tactique_ligue"]["roster"]["max_h"], bv["portes"]["tactique_amical"]["roster"]["max_h"],
        bv["portes"]["transferts"]["finances"]["max_h"], bv["traitement"]["jour"], bv["traitement"]["heure"]) == (6, 24, 72, 24, "dimanche", "04:00")
    yield "Hockey Nation : plus de PORTE_TACTIQUE_H ni d'EXPORTS_UTILES dans le code", not hasattr(hn, "PORTE_TACTIQUE_H") \
        and not hasattr(hn, "EXPORTS_UTILES")


def lecture_commune():
    def lent(sql):
        raise TimeoutError("The read operation timed out")
    d, err, n = auj.lire_tout(lent, requetes=hn.REQUETES)
    yield "lecteur unique : requêtes Hockey Nation lues par aujourdhui.lire_tout, un délai = vue illisible", \
        list(d) == list(hn.REQUETES) and all(v is None for v in d.values()) and len(err) == n == len(hn.REQUETES)
    yield "registre unique : aujourdhui.lire_fait lit le registre Hockey Nation", \
        auj.lire_fait(th.JOUR, base=th.ESSAI).splitlines() == th.FAIT and th.FAIT
    yield "registre unique : deja (mot et verbe sur la même ligne)", auj.deja("roster exporté\nnews", "roster", hn.MOTS_FAIT) \
        and not auj.deja("roster\nexporté", "roster", hn.MOTS_FAIT) and not auj.deja("news", "news", hn.MOTS_FAIT)
    yield "doublons supprimés de Hockey Nation (lire_tout, lire_fait, fait_dit, porte_tactique)", not any(
        hasattr(hn, f) for f in ("lire_tout", "lire_fait", "fait_dit", "porte_tactique"))


def parite():
    code, fin = lancer("test_parite_moteur.py")
    yield f"parité (plan BasketVibe octet pour octet, bloc_exports et porte Hockey Nation) : {fin}", code == 0
    code, fin = lancer("test_fraicheur.py")
    diff = subprocess.run(["git", "diff", "--quiet", "e2a9aae", "--", "pipelines/test_fraicheur.py"], cwd=RACINE).returncode
    yield f"tests de fraicheur.py : {fin}, fichier de test inchangé depuis le début de l'étape", code == 0 and diff == 0


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ok = ko = 0
    for g in (porte_hn, seuils_sources, lecture_commune, parite):
        for nom, res in g():
            ok, ko = ok + bool(res), ko + (not res)
            print(("OK  " if res else "ÉCHEC ") + nom)
    print(f"{ok}/{ok + ko}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.exit(main())
