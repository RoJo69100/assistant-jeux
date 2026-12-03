"""Tests du rapport d'entraînement BasketVibe (étape 1d-ii, 03/12/2026) et de ses branchements.

Données figées : pipelines/jeu_essai/rapport_entrainement/<jour>.json (--figer, relevés des 23, 25, 26 et 30/11).
Lancer : python -I pipelines/test_rapport_entrainement_basketvibe.py   (code 1 si un cas échoue)
"""
import copy
import datetime as dt
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rapport_entrainement_basketvibe as re_  # noqa: E402
import conseils_basketvibe as cs  # noqa: E402
import aujourdhui_sources as src  # noqa: E402
import passage_quotidien as pq  # noqa: E402

RACINE = re_.RACINE
ESSAI = RACINE / "pipelines" / "jeu_essai" / "rapport_entrainement"
CFG = re_.charger_config()


def fixe(jour="2026-11-30"):
    return json.loads((ESSAI / f"{jour}.json").read_text(encoding="utf-8"))


def joueur(J, nom):
    return next(j for j in J if re_.court(j["name"]) == nom)


def cas_rapport():
    d = fixe()
    code, t = re_.generer(d, CFG)
    yield "R1 rapport généré (code 0)", code == 0
    for s in ("## 1. Fiche de saisie", "## 2. Verdict par joueur", "## 3. Potentiel", "## 4. Conseils", "Limite de saisie"):
        yield f"R1 section « {s} »", s in t
    yield "R1 en-tête lu par etat_jour.verdict_entrainement : aucun changement", "Fiche de saisie (aujourd'hui, ordre de l'écran) : aucun changement" in t
    yield "R1 limite : dim. 06/12 04:00", "dim. 06/12 04:00" in t
    J = re_.joueurs(d, CFG)
    yield "R2 11 joueurs, tous « garder (defaut) » (pas de règle de changement le 30/11)", len(J) == 11 and \
        all(j["decision"]["regle"] == "defaut" for j in J)
    yield "R2 Bernard : attendu 2,20 / 1,10, écart 0", joueur(J, "Bernard")["att_p"] == 2.2 and joueur(J, "Bernard")["ecart_p"] == 0
    yield "R2 Bourdon : première mesure → attendu inconnu", joueur(J, "Bourdon")["att_p"] is None
    yield "R2 ordre de l'écran PG → C", [j["position"] for j in J] == sorted((j["position"] for j in J), key=re_.POSTES.index)
    P = {re_.court(p["name"]): p for p in re_.potentiels(d, CFG)}
    yield "R3 potentiel Bernard 10, Bourdon 6 nouveau", P["Bernard"]["valeurs"] == [10] and P["Bourdon"]["valeurs"] == [6] and P["Bourdon"]["nouveau"]
    # fiche de saisie : forme contrôlée (pipelines/forme.py, tableau « tous »)
    import forme
    lignes = [l for l in t.split("## 2.")[0].splitlines() if l.startswith("| ") and not l.startswith("| Poste")]
    yield "R4 fiche de saisie lue par aujourdhui (lire_fiche_entrainement)", _fiche_lue(t)
    yield "R4 tableau à 5 colonnes", all(l.count("|") == 6 for l in lignes)
    del forme


def _fiche_lue(t):
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "briefs").mkdir()
        (Path(tmp) / "briefs" / "2026-11-30-entrainement.md").write_text(t, encoding="utf-8")
        f = src.lire_fiche_entrainement(tmp, dt.date(2026, 11, 30))
        return f is not None and f["joueurs"].get("Bernard") == ("two_point", "athleticism") and len(f["joueurs"]) == 11


def cas_regles():
    d = fixe()
    r = {x["id"]: x for x in CFG["regles"]}
    yield "Y1 chaque règle a une source et une confiance", all(x.get("source") and x.get("confiance") for x in CFG["regles"])
    yield "Y1 dernière règle = defaut (garder)", CFG["regles"][-1]["id"] == "defaut" and CFG["regles"][-1]["effet"] == "garder"
    d80 = copy.deepcopy(d)
    p = next(x for x in d80["reglages"] if x["name"].endswith("Fournier"))
    p["rebounding_exact"] = 81.0
    f = joueur(re_.joueurs(d80, CFG), "Fournier")["decision"]
    yield "Y2 compétence entraînée ≥ 80 → changer, cible hors réglage actuel", f["regle"] == "au_dela_80" and f["effet"] == "changer" \
        and f["principale"] not in ("rebounding", "defense", "stamina")
    code, t = re_.generer(d80, CFG)
    yield "Y2 la fiche porte « → » (etat_jour.verdict_entrainement)", "changer : Rebond / Défense → " in t and "1 changement(s)" in t
    d30 = copy.deepcopy(d)
    next(x for x in d30["reglages"] if x["name"].endswith("Lefebvre"))["age"] = 30
    J30 = re_.joueurs(d30, CFG)
    yield "Y3 30 ans → age_30, garder", joueur(J30, "Lefebvre")["decision"]["regle"] == "age_30"
    yield "Y3 30 ans : aucun critère de gain", all(k["joueur"] != "Lefebvre" for k in re_.brouillon_conseil(J30, d30, CFG)["critere"])
    de = copy.deepcopy(d)
    next(g for g in de["gains"] if g["name"].endswith("Boyer") and g["skill"] == "passing")["gain"] = 0.5
    yield "Y4 écart > tolérance → ecart_gain, garder", joueur(re_.joueurs(de, CFG), "Boyer")["decision"]["regle"] == "ecart_gain"
    yield "Y5 niveau : ×0,88 à 75, ×1 à 69", re_.niveau_mult(75, CFG) == 0.88 and re_.niveau_mult(69, CFG) == 1.0
    del r


def cas_conseils():
    d = fixe()
    J = re_.joueurs(d, CFG)
    b = re_.brouillon_conseil(J, d, CFG)
    yield "C1 conseil du cycle : échéance 06/12, critères type g", b["echeance"] == "2026-12-06" and b["critere"] \
        and all(k["type"] == "g" and k["semaine"] == "2026-12-06" for k in b["critere"])
    yield "C1 22 critères (11 joueurs < 30 ans × 2)", len(b["critere"]) == 22
    c = {"id": "C-999", "critere": b["critere"], "reglage": b["reglage"]}
    bons = [{"week": "2026-12-06", "name": "X " + k["joueur"], "skill": k["competence"], "gain": k["attendu"]} for k in b["critere"]]
    yield "C2 gains = attendus → conforme", cs.juger(c, {"gains": bons})[0] == "conforme"
    faux = copy.deepcopy(bons)
    faux[0]["gain"] += 0.5
    yield "C2 un gain hors tolérance → non conforme", cs.juger(c, {"gains": faux})[0] == "non conforme"
    yield "C2 gains absents → non testé", cs.juger(c, {"gains": []})[0] == "non testé"
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "conseils.yaml"
        _, i1 = re_.ecrire_conseils(d, CFG, "2026-11-30", fichier=f)
        _, i2 = re_.ecrire_conseils(d, CFG, "2026-11-30", fichier=f)
        tous = cs.charger(f)
        yield "C3 écriture idempotente (même échéance = même conseil)", i1 == i2 and len(tous) == 1 and tous[0]["echeance"] == "2026-12-06"
        d2 = copy.deepcopy(d)
        d2["conseils"] = tous
        d2["gains_tous"] = bons
        V, _ = re_.ecrire_conseils(dict(d2, semaine="2026-12-06", jour="2026-12-07"), CFG, "2026-12-07", fichier=f)
        yield "C4 jugé au cycle suivant : statut écrit dans conseils.yaml", cs.charger(f)[0]["statut"] == "conforme" and V[i1][0] == "conforme"
        # 3.4 (03/12) : un conseil ouvert à échéance demain écrit dans learnings.md (gelé) n'est plus lu par le plan
        (Path(tmp) / "learnings.md").write_text("## Conseils\n- C-777 (2026-12-01) ouvert : Baron < 36 min ; critère : échéance "
                                                "2026-12-06\n", encoding="utf-8")
        L = src.lire_conseils(tmp, dt.date(2026, 12, 5))
        yield "C5 plan du jour : learnings.md ignoré (conseil jugé, aucun ouvert dans conseils.yaml)", [x["id"] for x in L] == []
        cs.ecrire([dict(tous[0], statut="ouvert")], f)
        yield "C5 plan du jour : échéance demain → bloc « conseils à échéance »", \
            [x["id"] for x in src.lire_conseils(tmp, dt.date(2026, 12, 5))] == [i1] and src.lire_conseils(tmp, dt.date(2026, 12, 3)) == []


def cas_ajouter():
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "conseils.yaml"
        yield "A1 sans critère ni motif → refusé", cs.refus_conseil("Vendre X", None, None) != []
        yield "A1 « critère à écrire » sans vraie raison → refusé", cs.refus_conseil("Vendre X", None, "bof") != []
        yield "A1 critère de type inconnu → refusé", cs.refus_conseil("Vendre X", [{"type": "z", "mesure": "m", "vue": "v",
                                                                               "comparaison": "=", "seuil": 1}]) != []
        yield "A1 critère sans seuil → refusé", any("seuil" in x for x in cs.refus_conseil("X", [{"type": "e", "mesure": "m", "vue": "v",
                                                                                              "comparaison": "="}]))
        yield "A2 CLI : refus = code 1, rien écrit", cs.main_ajouter(["--source", "transferts", "--reglage", "Vendre X"], fichier=f) == 1 \
            and not f.exists()
        k = json.dumps([{"type": "e", "mesure": "minutes", "vue": "gold.bv_match_player_lines.min", "comparaison": "=", "seuil": 0,
                         "champ": "minutes", "joueur": "X"}])
        yield "A2 CLI : critère machine → ajouté", cs.main_ajouter(["--source", "transferts", "--reglage", "Vendre X", "--critere", k,
                                                                   "--echeance", "2026-12-04"], fichier=f) == 0
        yield "A2 CLI : critère à écrire motivé → ajouté", cs.main_ajouter(
            ["--source", "academie", "--reglage", "Tester Y", "--critere-a-ecrire", "aucune vue ne lit encore le test de potentiel"],
            fichier=f) == 0
        t = cs.charger(f)
        yield "A3 deux conseils ouverts, source = agent", len(t) == 2 and t[0]["source"] == "agent transferts" and t[1]["critere"] == "à écrire"
        # 03/12 : identifiant, date et texte donnés par l'appelant (--id, --date, --texte = --reglage)
        yield "A5 --id et --date imposés → écrits tels quels", cs.main_ajouter(
            ["--source", "tactique", "--id", "C-900", "--date", "2026-12-01", "--texte", "Zone Rim", "--critere", k,
             "--echeance", "2026-12-05"], fichier=f) == 0 and cs.charger(f)[-1]["id"] == "C-900" \
            and cs.charger(f)[-1]["date"] == "2026-12-01" and cs.charger(f)[-1]["reglage"] == "Zone Rim" \
            and cs.charger(f)[-1]["echeance"] == "2026-12-05"
        yield "A5 --id déjà pris → refusé", cs.main_ajouter(["--source", "x", "--id", "C-900", "--texte", "Z", "--critere", k],
                                                           fichier=f) == 1 and len(cs.charger(f)) == 3
        yield "A5 --id mal formé → refusé", cs.main_ajouter(["--source", "x", "--id", "900", "--texte", "Z", "--critere", k], fichier=f) == 1
        yield "A5 --date mal formée → refusé", cs.main_ajouter(["--source", "x", "--date", "01/12", "--texte", "Z", "--critere", k],
                                                              fichier=f) == 1 and len(cs.charger(f)) == 3
    r = subprocess.run([sys.executable, "-I", str(RACINE / "pipelines" / "conseils_basketvibe.py"), "ajouter", "--source", "x"],
                       capture_output=True, text=True, encoding="utf-8")
    yield "A4 commande « ajouter » sans réglage ni critère → code 1", r.returncode == 1 and "REFUSÉ" in r.stdout


def cas_branchements():
    ag = RACINE / ".claude" / "agents"
    yield "B1 agents tactique et entrainement archivés", not (ag / "tactique.md").exists() and not (ag / "entrainement.md").exists()
    for n in ("transferts", "academie"):
        t = (ag / f"{n}.md").read_text(encoding="utf-8")
        yield f"B2 agent {n} : conseil par conseils_basketvibe.py ajouter", "conseils_basketvibe.py ajouter" in t
        yield f"B2 agent {n} : plus d'écriture dans learnings.md", "section Conseils de `outputs/<jeu>/learnings.md`" not in t
    import yaml
    y = yaml.safe_load((RACINE / "docs/attentes/jeux/basketvibe.yaml").read_text(encoding="utf-8"))["etat_jour"]["agents"]
    e = next(r for r in y if r["type"] == "entrainement")
    yield "B3 passage : export Training → script (rapport_entrainement), sortie lue par le plan", \
        e["agent"] == "rapport_entrainement" and e["sortie"] == "briefs/{jour}-entrainement.md"
    vus = []
    ok, _ = pq.generer_entrainement({"sortie": "briefs/2026-12-06-entrainement.md"}, dt.date(2026, 12, 6),
                                    executer=lambda c, **k: vus.append(c) or subprocess.CompletedProcess(c, 0, "ok", ""))
    yield "B3 passage : commande du script avec --jour et --sortie", ok and "rapport_entrainement_basketvibe.py" in vus[0][2] \
        and vus[0][vus[0].index("--jour") + 1] == "2026-12-06"
    orig, appels = (pq.generer_entrainement, pq.lancer_agent), []
    pq.generer_entrainement = lambda e, j, **k: appels.append("script") or (True, None)  # jamais le vrai script : il écrit conseils.yaml
    pq.lancer_agent = lambda e, j, **k: appels.append("claude") or (True, None)
    try:
        pq.lancer_tous([{"agent": "rapport_entrainement", "statut": "a_lancer", "sortie": "briefs/x.md"}], dt.date(2026, 12, 6))
    finally:
        pq.generer_entrainement, pq.lancer_agent = orig
    yield "B3 lancer_tous lance le script, pas claude, pour l'entraînement", appels == ["script"]


def main() -> int:
    ko = 0
    for cas in (cas_rapport, cas_regles, cas_conseils, cas_ajouter, cas_branchements):
        for nom, ok in cas():
            ko += not ok
            print(("OK   " if ok else "ÉCHEC ") + nom)
    print(f"{'ÉCHEC' if ko else 'OK'} : {ko} cas en échec")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
