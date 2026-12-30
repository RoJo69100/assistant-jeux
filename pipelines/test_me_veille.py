"""Tests de me_veille (02/12) : déclencheurs du lundi, ligne « rien de neuf », lancement, état, acquis du resume.md."""
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import amical_auto  # noqa: E402
amical_auto.actif = lambda: True  # 18/12 (étape 2) : ce test affirme le comportement d'avant, amical_auto vrai ; le mode faux est dans test_amical_auto
import me_veille as m  # noqa: E402
import passage_quotidien as pq  # noqa: E402

LUNDI, MARDI = dt.date(2026, 12, 7), dt.date(2026, 12, 8)
ETAT = {"matchs_v4_ligue": 465, "lock_matchs": 3, "intense_matchs": 10, "e1_verifies": 3, "date": "2026-12-02"}
C = m.config({})
ETUDE = ("# É\n\n## Acquis confirmés\n- Deux points → éval/min — n 129, IC [+0,011 ; +0,048], v4, 07/12/2026\n\n## Nouveau\n- X — n 8\n\n"
         "## (c) Exports qui débloquent le plus\n- Pour comprendre le Match Engine, j'ai besoin de : exporte A, parce que B\n")


def mes(**k):
    return dict({"matchs_v4_ligue": 470, "lock_matchs": 3, "intense_matchs": 10, "e1_verifies": 3}, **k)


def cas():
    import yaml

    def trouve(d):  # section du yaml qui porte etude_match_engine (celle que passage_quotidien reçoit en cfg)
        if isinstance(d, dict):
            if "etude_match_engine" in d:
                return d
            return next((x for x in map(trouve, d.values()) if x), None)
        return None
    reel = trouve(yaml.safe_load((m.RACINE / "docs/attentes/jeux/basketvibe.yaml").read_text(encoding="utf-8")))
    yield "config : seuils lus du yaml réel (20 matchs, 8 matchs de focus, lundi, data-scientist), à côté de agent_timeout_min", \
        reel is not None and "agent_timeout_min" in reel and m.config(reel) == dict(C, timeout_min=30) \
        and (C["nouveaux_matchs_min"], C["niveau_focus_min"], C["jour"], C["agent"]) == (20, 8, 0, "data-scientist")
    yield "déclencheur : 19 nouveaux matchs → rien", m.declencheurs(mes(matchs_v4_ligue=484), ETAT, C) == []
    yield "déclencheur : 20 nouveaux matchs → étude", m.declencheurs(mes(matchs_v4_ligue=485), ETAT, C) == ["20 nouveaux matchs de ligue v4 (≥ 20)"]
    yield "15/12 : moteur de ligue v4 → v5 (moins de matchs dans le nouveau groupe) → étude, sans écart de matchs", \
        m.declencheurs(mes(matchs_v4_ligue=120, groupe_ligue="v5 ligue"), ETAT, C) == \
        ["moteur de ligue changé (v4 ligue → v5 ligue) : étude à refaire sur v5 ligue, sans mélanger les versions"]
    yield "15/12 : même groupe v5 que l'état, 20 matchs de plus → « ligue v5 »", \
        m.declencheurs(mes(matchs_v4_ligue=140, groupe_ligue="v5 ligue"), dict(ETAT, matchs_v4_ligue=120, groupe_ligue="v5 ligue"), C) \
        == ["20 nouveaux matchs de ligue v5 (≥ 20)"]
    yield "15/12 : consigne sur le groupe en vigueur, ME_GROUPE passé au script", \
        "ME_GROUPE='v5 ligue'" in m.consigne(LUNDI, "x", ["r"], "v5 ligue") and "(v5 ligue, nos matchs" in m.consigne(LUNDI, "x", ["r"], "v5 ligue")
    yield "déclencheur : nouvel amical E1 vérifié → étude", any("E1" in r for r in m.declencheurs(mes(e1_verifies=4), ETAT, C))
    yield "déclencheur : Lock atteint 8 matchs → étude ; Intense déjà au-dessus → rien", \
        m.declencheurs(mes(lock_matchs=8), ETAT, C) == ["focus Lock : 8 matchs (≥ 8)"] and m.declencheurs(mes(intense_matchs=12), ETAT, C) == []
    yield "rien de neuf : « étude du Match Engine : rien de neuf (5 matchs depuis le 02/12) »", \
        m.ligne_rien(mes(), ETAT) == "étude du Match Engine : rien de neuf (5 matchs depuis le 02/12)"
    yield "e1_verifies lu dans la ligne d'avancement du plan", m.e1_verifies("Avancement des expériences : E1 : 3 vérifiés sur 4 ; E5 : 2") == 3
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "2026-12-02-match-engine.md").write_text(ETUDE, encoding="utf-8")
        etat_f, resume = t / "etat.json", t / "resume.md"
        etat_f.write_text(json.dumps(ETAT), encoding="utf-8")
        resume.write_text("# Résumé\n\n## Jeu\n- x\n", encoding="utf-8")
        appels = []
        kw = dict(dossier=t, etat_f=etat_f, resume=resume)
        yield "mardi : aucune ligne, aucun lancement", m.passer({}, MARDI, "", lambda e: appels.append(e), mesures=mes(), **kw) == [] and appels == []
        rien = m.passer({}, LUNDI, "", lambda e: appels.append(e), mesures=mes(), **kw)
        yield "lundi sans déclencheur : la ligne « rien de neuf », aucun lancement", rien == ["étude du Match Engine : rien de neuf (5 matchs depuis le 02/12)"] and appels == []

        def lancer(e):
            appels.append(e)
            (t / e["sortie"]).write_text(ETUDE, encoding="utf-8")
            return True, None
        ok = m.passer({}, LUNDI, "", lancer, mesures=mes(matchs_v4_ligue=490), **kw)
        yield "lundi avec 25 nouveaux matchs : agent data-scientist lancé, sortie docs/etudes/2026-12-07-match-engine.md", \
            len(appels) == 1 and appels[0]["agent"] == "data-scientist" and appels[0]["sortie"] == "2026-12-07-match-engine.md" \
            and "match_engine_2026_12_02.py" in appels[0]["prompt"] and "2026-12-02-match-engine.md" in appels[0]["prompt"] \
            and ok[0].startswith("étude du Match Engine lancée (25 nouveaux matchs")
        yield "après l'étude : état réécrit (490 matchs, date du 07/12)", json.loads(etat_f.read_text(encoding="utf-8"))["matchs_v4_ligue"] == 490 \
            and json.loads(etat_f.read_text(encoding="utf-8"))["date"] == "2026-12-07"
        r = resume.read_text(encoding="utf-8")
        yield "resume.md : section « Acquis du Match Engine » avec les confirmés, n, intervalle et date", \
            "## Acquis du Match Engine" in r and "- Deux points → éval/min — n 129, IC [+0,011 ; +0,048], v4, 07/12/2026" in r and "- X — n 8" not in r
        m.regenerer_resume(ETUDE.replace("Deux points", "Rebond"), LUNDI, resume)
        r2 = resume.read_text(encoding="utf-8")
        yield "resume.md : régénérée, jamais dupliquée", r2.count("## Acquis du Match Engine") == 1 and "Rebond" in r2 and "Deux points" not in r2
        yield "resume.md absent : False", m.regenerer_resume(ETUDE, LUNDI, t / "absent.md") is False
        echec = m.passer({}, LUNDI, "", lambda e: (False, "délai dépassé"), mesures=mes(matchs_v4_ligue=520), dossier=t, etat_f=t / "e2.json", resume=resume)
        yield "lancement en échec : une ligne qui dit pourquoi", echec[0].startswith("étude du Match Engine non lancée") and "délai dépassé" in echec[0]
    yield "passage : comptes illisibles → une ligne, pas d'arrêt", \
        pq.etude_match_engine({}, LUNDI, "", passer=lambda *a: 1 / 0)[0].startswith("étude du Match Engine : comptes illisibles")
    vu = []
    pq.etude_match_engine({}, LUNDI, "", lancer=False, passer=lambda cfg, j, r, lanceur: vu.append(lanceur({"agent": "x"})) or [])
    yield "passage sans agents : jamais lancé", vu == [(False, "passage sans agents")]
    yield "fiche réelle : section « Acquis du Match Engine » présente dans resume.md", "## Acquis du Match Engine" in m.RESUME.read_text(encoding="utf-8")
    yield "étude réelle du 02/12 : 5 acquis, 3 nouveaux, 5 exports", \
        [len(f((m.ETUDES / "2026-12-02-match-engine.md").read_text(encoding="utf-8"))) for f in (m.acquis, m.nouveaux, m.exports)] \
        == [5, 3, 5]  # 15/12 : fichier nommé ; derniere_etude() rend le 09/12 depuis le 09/12 (relance sans section « Acquis confirmés »)

    # 30/12 (utilisateur : « je t'ai déjà fait les exports du 28/12 ») : une demande marquée reçue n'est plus affichée
    import datetime as dt2
    import tempfile as tf
    import que_faire_blocs as q
    with tf.TemporaryDirectory() as d:
        P = "Pour comprendre le Match Engine, j'ai besoin de : "
        (m.Path(d) / "2026-12-28-match-engine.md").write_text(
            f"# étude\n\n## (c) Exports qui débloquent le plus\n- {P}exporte A, parce que x\n- {P}exporte B, parce que y\n", encoding="utf-8")
        (m.Path(d) / "demandes-traitees.md").write_text(
            "| début de la demande | statut | date | question liée | raison |\n|---|---|---|---|---|\n| exporte A | fait | 2026-12-30 | — | reçu |\n",
            encoding="utf-8")
        lignes = q.bloc_6({}, [], dt2.date(2026, 12, 30), dossier_me=d)[0]
    yield "demande déjà reçue : plus affichée ; les autres restent", \
        not any("exporte A" in x for x in lignes) and any("exporte B" in x for x in lignes)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    jeux = list(cas())
    echecs = sum(not ok for _, ok in jeux)
    for nom, ok in jeux:
        print(("OK " if ok else "ECHEC "), nom)
    print(f"{len(jeux) - echecs}/{len(jeux)}")
    sys.exit(1 if echecs else 0)
