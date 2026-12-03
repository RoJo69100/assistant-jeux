"""Tests de pipelines/rapport_match_basketvibe.py (étape 1d-i) : rejeu des fixtures figées (J12, J13, J14), règles du YAML.

  python -I pipelines/test_rapport_match_basketvibe.py
"""
import copy
import json
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import rapport_match_basketvibe as rm  # noqa: E402

DOSSIER = ICI / "jeu_essai" / "rapport_match"
CFG = rm.charger_config()
CAS = ["chara-legends-28-11", "eindhoven-wizards-30-11", "povoa-riptide-02-12"]


def charger(cas):
    return json.loads((DOSSIER / f"{cas}.json").read_text(encoding="utf-8"))


def cas_fixtures():
    for cas in CAS:
        d = charger(cas)
        code, texte = rm.generer(d, CFG)
        yield f"{cas} : rejeu identique", code == 0 and texte == (DOSSIER / f"{cas}.md").read_text(encoding="utf-8")
        yield f"{cas} : fonction pure", rm.generer(copy.deepcopy(d), CFG) == (code, texte) and d == charger(cas)
        for s in ("## 1. Résultat", "## 2. Facteurs", "## 3. Marges par quart", "## 4. Joueurs", "## 5. Focus adverse",
                  "## 6. Contrôle des conseils", "## 7. Pistes", "## 8. Joueurs"):
            yield f"{cas} : section {s}", s in texte
        yield f"{cas} : résultat = my_result", f"**{d['match']['my_result']} " in texte
        p = rm.pistes(d, CFG)
        yield f"{cas} : 3 pistes au plus, n et source", len(p) <= 3 and all(n and s for _, n, s in p)


def cas_j13():
    d = charger("eindhoven-wizards-30-11")
    t = rm.generer(d, CFG)[1]
    yield "J13 : facteur principal FT rate (brief J13 : les lancers)", rm.facteurs(d, CFG)[1][1] == "FT rate"
    yield "J13 : quart décisif Q4 +20", "**Q4 +20**" in t
    yield "J13 : Gimenez au-delà de 36 min, acquis cité", "Gimenez 48 min — acquis du Match Engine" in t
    yield "J13 : pistes 36 min, Light de Boer, Intense Huisman", [x[0].split()[0:3] for x in rm.pistes(d, CFG)] == [
        ["Gimenez", "a", "joué"], ["Light", "sur", "Mark"], ["Intense", "sur", "Herman"]]
    yield "J13 : statuts déjà jugés repris mot pour mot", all(c["statut"] in t for c in d["conseils"])
    yield "J13 : victoire, pas d'analyste", t.rstrip().endswith("Victoire : pas d'`analyste`.")


def cas_conseils():
    d = charger("povoa-riptide-02-12")
    t = rm.generer(d, CFG)[1]
    yield "C-182 non conforme (Q4 −4 < −3)", "**C-182** : **non conforme**" in t and "marge Q4 = −4 (attendu ≥ −3) : non" in t
    yield "C-180 sans critère machine : critère à écrire", "**C-180** : ouvert — critère à écrire" in t
    x = copy.deepcopy(d)
    x["match"]["quarter_margins"] = []
    yield "donnée manquante : non testé", "**C-182** : **non testé**" in rm.generer(x, CFG)[1]
    x = copy.deepcopy(d)
    x["match"]["quarter_margins"] = [-6, 0, 0, -5]
    yield "« faux si » déclenché signalé", "**clause déclenchée**" in rm.generer(x, CFG)[1]
    x = copy.deepcopy(d)
    j = next(j for j in x["joueurs"] if j["name"].endswith(" Boyer"))
    x["joueurs"].remove(j)
    yield "absent de la feuille = 0 min", rm.minutes_de(x, "Boyer") == 0.0
    c = rm.lire_conseils((rm.BASE / "learnings.md").read_text(encoding="utf-8"))
    yield "journal lu : C-177 et C-182 présents", {"C-177", "C-182"} <= {k["id"] for k in c}
    yield "C-177 déjà jugé, C-182 ouvert", rm.deja_juge(next(k for k in c if k["id"] == "C-177")) and not rm.deja_juge(
        next(k for k in c if k["id"] == "C-182"))


def cas_regles():
    d = charger("povoa-riptide-02-12")
    yield "J14 : aucune piste", rm.generer(d, CFG)[1].count("Aucune piste.") == 1
    x = copy.deepcopy(d)
    x["match"]["my_result"] = "L"
    t = rm.generer(x, CFG)[1]
    yield "défaite : l'analyste continue sur le rapport", "l'agent `analyste` continue sur ce rapport" in t
    yield "défaite : écart au diff. moyen des défaites", "Écart au diff. moyen des défaites" in t
    x = copy.deepcopy(d)
    x["joueurs"][0]["min"] = 40.0
    x["adverses"] = [dict(a, our_focus="light") for a in x["adverses"]] + [
        {"name": "Absent Un", "min": 0.0, "our_focus": "intense", "shot_share": 0.0}]
    yield "plafond de 3 pistes", len(rm.pistes(x, CFG)) == 3
    x = copy.deepcopy(d)
    x["match"]["competition"] = "friendly"
    yield "amical : pas de rapport", rm.generer(x, CFG)[0] == rm.IMPOSSIBLE
    x = copy.deepcopy(d)
    x["joueurs"] = []
    yield "sans feuille : pas de rapport", rm.generer(x, CFG)[0] == rm.IMPOSSIBLE


def main():
    ok = ko = 0
    for gen in (cas_fixtures, cas_j13, cas_conseils, cas_regles):
        for nom, res in gen():
            ok, ko = ok + bool(res), ko + (not res)
            if not res:
                print("ÉCHEC", nom)
    print(f"{ok}/{ok + ko}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
