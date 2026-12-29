"""Tests de pipelines/jeux_lite.py (registre, état, prochaine action).

Lancer : python -I pipelines/test_jeux_lite.py   (code 1 si un cas se trompe ; aucune requête en base)
"""
import re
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
    yield "registre : 16 jeux lite (29/12 : tenniswebmanager a son que faire)", sum(j["niveau"] == "lite" for j in jeux) == 16
    yield "registre : existants = hardwood, derbymanager, teamsoccer, sixzeroleague, tenniswebmanager", \
        sorted(j["slug"] for j in jeux if j["niveau"] == "existant") == ["derbymanager", "hardwood", "sixzeroleague", "teamsoccer", "tenniswebmanager"]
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
    yield "état : une ligne par jeu existant ou lite", len(lignes) == 21 and "basketvibe" not in [l["slug"] for l in lignes]
    yield "état : comptes de hattrick lus", ht["captures"] == 12 and ht["regles"] == 4 and ht["discord"] == 250
    yield "état : game normalisé en minuscules (BasketVibe = registre)", "basketvibe" not in hors
    yield "état : valeurs hors registre listées", sorted(hors) == ["hockey nation hq", "inconnu"]
    yield "état : sokker sans capture → installer", next(l for l in lignes if l["slug"] == "sokker")["action"].startswith("installe")
    t = jl.tableau_etat(lignes, hors)
    yield "état : tableau Markdown avec la colonne prochaine action", "| prochaine action |" in t.splitlines()[0] and "hockey nation hq" in t

    yield from cas_userscripts(reg)


def cas_userscripts(reg):
    import json
    import subprocess
    import tempfile
    racine = jl.RACINE
    lites = [j for j in reg["jeux"] if j["niveau"] == "lite" and jl.confirme(j)]
    for j in lites:
        s = j["slug"]
        src, gen = racine / "userscripts" / "jeux" / f"{s}.js", racine / "userscripts" / f"{s}.user.js"
        ok = src.is_file() and gen.is_file()
        texte = gen.read_text(encoding="utf-8") if ok else ""
        matchs = all(f"// @match        *://{d}/*" in texte and f"// @match        *://*.{d}/*" in texte for d in j["domaines"])
        yield f"userscript {s} : fichier, @match, JEU.game", ok and matchs and f"game: '{s}'" in texte and bool(re.search(r"^// @version\s+\d+\.\d+\.\d+$", texte, re.M))  # 11/12 : version montée à chaque changement (build_userscripts)
    a_conf = [j["slug"] for j in reg["jeux"] if not jl.confirme(j)]
    yield "userscripts : aucun script pour un domaine a_confirmer", \
        not any((racine / "userscripts" / f"{s}.user.js").exists() for s in a_conf)
    marques = [jl.marque(racine / "userscripts" / "jeux" / f"{j['slug']}.js") for j in lites]
    yield "userscripts lite : short uniques", len({m[0] for m in marques}) == len(marques)
    yield "userscripts lite : couleurs uniques", len({m[1] for m in marques}) == len(marques)
    r = subprocess.run([sys.executable, "-I", "pipelines/build_userscripts.py", "--check"], cwd=racine, capture_output=True, text=True)
    yield "build_userscripts --check vert", r.returncode == 0
    import importlib.util
    spec = importlib.util.spec_from_file_location("build_userscripts", racine / "pipelines" / "build_userscripts.py")
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    attendus = [j["slug"] for j in reg["jeux"] if j["niveau"] in ("complet", "existant") or (j["niveau"] == "lite" and jl.confirme(j))]
    yield "build : liste lue dans le registre (6 existants + lite confirmés)", b.jeux_migres() == attendus and "TOUS" not in vars(b)

    # html gardé seulement pour les pages de règles, chemin et paramètres ; pageType générique
    js = (racine / "userscripts" / "jeux" / "teamhb.js").read_text(encoding="utf-8")
    sonde = """
const corps = require('fs').readFileSync(process.argv[2], 'utf8').replace(/^\\/\\/ ==UserScript==[\\s\\S]*?\\/\\/ ==\\/UserScript==\\n/, '');
const res = [];
for (const [p, q] of [['/index.php', '?page=home&subpage=rules'], ['/club/12', ''], ['/r%C3%A8gles/', ''], ['/Help/Rules/', '']]) {
  const location = { pathname: p, search: q };
  const J = new Function('location', corps + '\\nreturn JEU;')(location);
  res.push([J.dom.html instanceof RegExp && J.dom.html.test(p), J.pageType('https://x.org' + p + q, 'https://x.org')]);
}
console.log(JSON.stringify(res));
"""
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "sonde.js"
        f.write_text(sonde, encoding="utf-8")
        r = subprocess.run(["node", str(f), str(racine / "userscripts" / "jeux" / "teamhb.js")], capture_output=True, text=True)
    res = json.loads(r.stdout) if r.returncode == 0 else []
    yield "gabarit : html des règles (paramètres ?page=…&subpage=rules)", bool(res) and res[0] == [True, "index_home_rules"]
    yield "gabarit : pas de html hors règles, pageType avec id", bool(res) and res[1] == [False, "club_id"]
    yield "gabarit : html des « règles » (chemin encodé) et Help/Rules", bool(res) and res[2][0] and res[3][0]
    yield "gabarit : secretKeys et skipUrl génériques", "secretKeys:" in js and "skipUrl:" in js and "owner" not in js

    # nouveau sur un registre temporaire
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "jeux").mkdir()
        regt = d / "registre.yaml"
        regt.write_text(jl.REGISTRE.read_text(encoding="utf-8"), encoding="utf-8")
        for j in lites:
            (d / "jeux" / f"{j['slug']}.js").write_text((racine / "userscripts" / "jeux" / f"{j['slug']}.js").read_text(encoding="utf-8"), encoding="utf-8")
        entree = jl.nouveau("zebragame", "Zebra Game", "football", ["zebra-game.net", "zebra.io"], registre=regt, jeux_dir=d / "jeux")
        reg2 = jl.charger(regt)
        z = next((j for j in reg2["jeux"] if j["slug"] == "zebragame"), None)
        yield "nouveau : entrée ajoutée, registre valide", z is not None and z["domaines"] == ["zebra-game.net", "zebra.io"] and jl.valider(reg2) == []
        yield "nouveau : commentaires du registre gardés", regt.read_text(encoding="utf-8").startswith("# Registre des jeux")
        zjs = (d / "jeux" / "zebragame.js").read_text(encoding="utf-8")
        yield "nouveau : script avec ses @match et JEU.game", "// @match        *://zebra.io/*" in zjs and "// @match        *://*.zebra-game.net/*" in zjs \
            and "game: 'zebragame'" in zjs
        autres = {jl.marque(d / "jeux" / f"{j['slug']}.js") for j in lites}
        m = jl.marque(d / "jeux" / "zebragame.js")
        yield "nouveau : short et couleur uniques", m[0] not in {a[0] for a in autres} and m[1] not in {a[1] for a in autres} and entree["short"] == m[0]
        refus = []
        for args in (("zebragame", "Z", "football", ["autre.org"]), ("autre", "A", "football", ["zebra.io"]), ("autre", "A", "golf", ["autre.org"])):
            try:
                jl.nouveau(*args, registre=regt, jeux_dir=d / "jeux")
                refus.append(False)
            except ValueError:
                refus.append(True)
        yield "nouveau : refuse slug pris, domaine pris, famille inconnue", all(refus)

    # installer.md : un lien par jeu au domaine confirmé
    inst = (racine / "docs" / "jeux-lite" / "installer.md").read_text(encoding="utf-8")
    yield "installer.md : un lien raw par jeu lite confirmé", all(
        f"https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/{j['slug']}.user.js" in inst for j in lites)
    yield "installer.md : à jour avec le registre", inst == jl.texte_installer(reg)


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
