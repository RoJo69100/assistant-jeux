"""Tests de pipelines/fiche_ligue_basketvibe.py (étape 1c) : rejeu des fixtures figées, contrôle de forme, validateur, contraintes.

  python -I pipelines/test_fiche_ligue_basketvibe.py
"""
import copy
import json
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import fiche_ligue_basketvibe as fl  # noqa: E402
import que_faire_blocs as qfb  # noqa: E402
import valider_fiche_basketvibe as vf  # noqa: E402

DOSSIER = ICI / "jeu_essai" / "fiche_ligue"
CFG = fl.charger_config()
REGLES = vf.charger_regles()
R = CFG["tactique"]
CAS = ["zirmunai-25-11-2026-11-25-1100", "chara-legends-28-11-2026-11-27-2000", "eindhoven-wizards-30-11-2026-11-30-1521",
       "povoa-riptide-02-12-2026-11-30-2131", "povoa-riptide-02-12-2026-12-01-1917"]


def charger(cas):
    return json.loads((DOSSIER / f"{cas}.json").read_text(encoding="utf-8"))


def donnees_validateur(d):
    """Données du validateur construites depuis la fixture (sans base) : fatigue au relevé connu, taille, parts de tirs."""
    js = []
    for j in fl.fa.ordre_ecran(d["joueurs"]):
        connu = j.get("releve") and j["releve"] <= d["maintenant"] and j.get("fatigue") is not None
        js.append({"nom": j["nom"], "poste": j["poste"], "fatigue": j["fatigue"] if connu else None,
                   "jour_releve": j["releve"][:10] if connu else None, "blesse_jusqu_au": j.get("blesse_jusqu_au")})
    he = {n: {s: v["height_eff"] for s, v in f.items()} for n, f in d["fit"].items()}
    return {"genre": d["match"]["kind"], "date_match": d["match"]["day"][:10], "joueurs": js, "height_eff": he,
            "adversaires": [{"nom": a["nom"], "poste": a["poste"], "part_tirs": a.get("part_tirs")} for a in d["apercu"]],
            "test_attendu": None, "autres_fiches": []}


def cinq_de(texte):
    lignes = [l for l in texte.splitlines() if l.startswith("| Q") or l.startswith("| Prol.")]
    return {l.split("|")[1].strip(): [c.strip() for c in l.split("|")[2:7]] for l in lignes[:5]}


def cas_fixtures():
    for cas in CAS:
        d = charger(cas)
        code, texte = fl.generer(d, CFG)
        if cas == "povoa-riptide-02-12-2026-11-30-2131":
            yield f"{cas} : porte (2 jours avant le match)", code == fl.PORTE and texte.startswith("Étape 0 : reviens le 01/12")
            continue
        yield f"{cas} : fiche générée", code == 0
        yield f"{cas} : identique au rendu figé", texte == (DOSSIER / f"{cas}.md").read_text(encoding="utf-8")
        yield f"{cas} : forme R-10 (controle_forme_fiche)", qfb.controle_forme_fiche(texte) == []
        ecarts = vf.verifier(texte, donnees_validateur(d), REGLES)
        yield f"{cas} : validateur sans écart ({ecarts[:2]})", not ecarts
        yield f"{cas} : déterministe", fl.generer(copy.deepcopy(d), CFG) == (code, texte)
        c = cinq_de(texte)
        yield f"{cas} : 5 joueurs différents par quart", all(len(set(v)) == 5 for v in c.values())
        mins = {}
        for q in R["quarts"]:
            for n in c[q]:
                mins[n] = mins.get(n, 0) + R["minutes_par_quart"]
        yield f"{cas} : 36 min au plus, total 240", max(mins.values()) <= 36 and sum(mins.values()) == 240
        yield f"{cas} : height_eff ≥ 95 partout", all(d["fit"][n][s]["height_eff"] >= 95 for q, v in c.items()
                                                       for s, n in zip(fl.POSTES, v))


def cas_contraintes():
    d = charger("eindhoven-wizards-30-11-2026-11-30-1521")
    base = fl.composer(d, CFG)
    star = base["Q1"]["PG"]
    # Blessé : hors de la fiche.
    b = copy.deepcopy(d)
    next(j for j in b["joueurs"] if j["nom"] == star)["blesse_jusqu_au"] = "2026-12-31"
    yield "blessé hors du cinq", all(star not in q.values() for q in fl.composer(b, CFG).values())
    # Fatigue estimée > 22 : hors du cinq ; relevé postérieur à la génération : inconnue (pas d'exclusion).
    f = copy.deepcopy(d)
    j = next(j for j in f["joueurs"] if j["nom"] == star)
    j.update(fatigue=40.0, releve=f["maintenant"][:10] + "T08:00")
    yield "fatigue estimée > 22 hors du cinq", all(star not in q.values() for q in fl.composer(f, CFG).values())
    j["releve"] = f["match"]["day"][:10] + "T23:00"
    yield "relevé après la génération : fatigue inconnue", fl.fatigue_estimee(j, f, R["fatigue"]) is None
    j["releve"] = f["maintenant"][:10] + "T08:00"
    yield "estimation chiffrée", fl.fatigue_estimee(j, f, R["fatigue"]) == 40.0
    # Écran 3 : Intense sur le plus gros volume seul, aucun Light ; parts inconnues : Normal pour tous.
    foc = fl.focus_adverses(d, CFG)
    top = max((a for a in d["apercu"] if a.get("part_tirs") is not None), key=lambda a: a["part_tirs"], default=None)
    yield "Intense sur le plus gros volume seul", top is None or ([n for n, (v, _) in foc.items() if v == 4] == [top["nom"]])
    yield "aucun Light", all(v >= 3 for v, _ in foc.values())
    u = copy.deepcopy(d)
    for a in u["apercu"]:
        a["part_tirs"] = None
    yield "parts inconnues : Normal pour tous", all(v == 3 for v, _ in fl.focus_adverses(u, CFG).values())
    # Porte : aperçu absent → Étape 0.
    p = copy.deepcopy(d)
    for o in p["officiels"]:
        if o["fixture_id"] == p["match"]["fixture_id"]:
            o["apercu"] = None
    code, texte = fl.generer(p, CFG)
    yield "aperçu absent : Étape 0", code == fl.PORTE and texte.startswith("Étape 0")
    r = copy.deepcopy(d)
    r["roster_capture"] = None
    yield "Roster absent : Étape 0", fl.generer(r, CFG)[0] == fl.PORTE


def main():
    ok = ko = 0
    for gen in (cas_fixtures, cas_contraintes):
        for nom, res in gen():
            ok, ko = ok + bool(res), ko + (not res)
            if not res:
                print("ÉCHEC", nom)
    print(f"{ok}/{ok + ko}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
