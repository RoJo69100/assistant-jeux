"""Tests de pipelines/jeux_lite.py (registre, état, prochaine action).

Lancer : python -I pipelines/test_jeux_lite.py   (code 1 si un cas se trompe ; aucune requête en base)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jeux_lite as jl  # noqa: E402


def cas():
    reg = jl.charger()
    jeux = reg["jeux"]
    slugs = [j["slug"] for j in jeux]
    yield "registre : au moins 20 jeux", len(slugs) >= 20
    yield "registre : slugs uniques", len(slugs) == len(set(slugs))
    domaines = [d for j in jeux for d in j["domaines"]]
    yield "registre : aucun domaine en double", len(domaines) == len(set(domaines))
    yield "registre : valider() ne rend aucun écart", jl.valider(reg) == []
    yield "registre : 16 jeux lite", sum(j["niveau"] == "lite" for j in jeux) == 16
    yield "registre : existants = hardwood, derbymanager, teamsoccer, sixzeroleague", \
        sorted(j["slug"] for j in jeux if j["niveau"] == "existant") == ["derbymanager", "hardwood", "sixzeroleague", "teamsoccer"]
    faux = {"jeux": [dict(jeux[6]), dict(jeux[6])]}
    yield "valider : refuse un slug en double", any("double" in e for e in jl.valider(faux))
    faux = {"jeux": [dict(jeux[6], domaines=[], domaine_preuve={"url": "x", "titre": "y"})]}
    yield "valider : refuse une preuve sans domaine", jl.valider(faux) != []
    faux = {"jeux": [dict(jeux[6], famille="golf")]}
    yield "valider : refuse une famille inconnue", jl.valider(faux) != []
    a_conf = dict(jeux[6], domaines=[], domaine_preuve="a_confirmer")
    yield "valider : accepte a_confirmer sans domaine", jl.valider({"jeux": [a_conf]}) == []
    yield "confirme : a_confirmer = non", not jl.confirme(a_conf)
    yield "confirme : preuve + domaine = oui", jl.confirme(jeux[6])

    # ordre des prochaines actions sur un état figé
    base = {"captures": 5, "regles": 3, "discord": 300, "fiche": True, "rythme": 2}
    j = {"slug": "zz", "domaines": ["zz.org"], "domaine_preuve": {"url": "u", "titre": "t"}}
    pa = lambda **k: jl.prochaine_action(j if "j" not in k else k.pop("j"), dict(base, **k))  # noqa: E731
    yield "action 1 : domaine a_confirmer", pa(j=a_conf, captures=0) == "donne l'adresse du jeu"
    yield "action 2 : captures = 0", pa(captures=0, regles=0, discord=0).startswith("installe le userscript (docs/jeux-lite/installer.md)")
    yield "action 3 : captures sans page de règles", pa(regles=0, discord=0) == "ouvre le manuel, la FAQ, le guide"
    yield "action 4 : Discord = 0", pa(discord=0, fiche=False) == \
        "exporte le Discord en .txt dans data/discord/zz/ puis python pipelines/import_discord.py zz"
    yield "action 5 : fiche absente, Discord ≥ 200", pa(fiche=False, regles=1, discord=200) == "dis à Claude : fiche zz"
    yield "action 5 : fiche absente, règles ≥ 3", pa(fiche=False, discord=10) == "dis à Claude : fiche zz"
    yield "action 6 : fiche absente sans assez de matière, rythme vide", \
        pa(fiche=False, regles=1, discord=10, rythme=0) == "dis-moi ce qu'il y a à faire cette semaine"
    yield "action 6 : rythme vide", pa(rythme=0) == "dis-moi ce qu'il y a à faire cette semaine"
    yield "action 7 : tout en place", pa() == "montre ta compo ou dis cette semaine"

    # état : lignes et valeurs hors registre sur des comptes figés
    captures = {"hattrick": (12, "2026-12-09", 4), "BasketVibe": (1, "2026-12-10", 0), "inconnu": (3, "2026-12-01", 0)}
    discord = {"hattrick": (250, "2026-11-01", "2026-12-01", 3), "Hockey Nation HQ": (40, "2026-10-01", "2026-10-02", 1)}
    lignes, hors = jl.lignes_etat(reg, captures, discord)
    ht = next(l for l in lignes if l["slug"] == "hattrick")
    yield "état : une ligne par jeu existant ou lite", len(lignes) == 20 and "basketvibe" not in [l["slug"] for l in lignes]
    yield "état : comptes de hattrick lus", ht["captures"] == 12 and ht["regles"] == 4 and ht["discord"] == 250
    yield "état : game normalisé en minuscules (BasketVibe = registre)", "basketvibe" not in hors
    yield "état : valeurs hors registre listées", sorted(hors) == ["hockey nation hq", "inconnu"]
    yield "état : sokker sans capture → installer", next(l for l in lignes if l["slug"] == "sokker")["action"].startswith("installe")
    t = jl.tableau_etat(lignes, hors)
    yield "état : tableau Markdown avec la colonne prochaine action", "| prochaine action |" in t.splitlines()[0] and "hockey nation hq" in t


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        res = list(cas())
    except Exception as e:  # noqa: BLE001
        print("ECHEC", type(e).__name__, e)
        print("0/1")
        sys.exit(1)
    echecs = 0
    for nom, ok in res:
        echecs += not ok
        print("OK " if ok else "ECHEC ", nom)
    print(f"{len(res) - echecs}/{len(res)}")
    sys.exit(1 if echecs else 0)
