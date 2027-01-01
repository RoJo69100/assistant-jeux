"""Test de pipelines/aujourdhui.py et aujourdhui_sources.py sur des données figées (sans réseau ni base).

Jeu d'essai : pipelines/jeu_essai/2026-11-06/ (copie des briefs, du registre, des learnings et du dossier du 06/11).
Critères L1-L4, F1-F2, D1 : docs/journal-aujourdhui.md.
Lancer : python pipelines/test_aujourdhui.py   (code 1 si un cas se trompe)
"""
import datetime as dt
import importlib.util
import re
import sys
import tempfile
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent
sys.path.insert(0, str(DOSSIER))
import amical_auto  # noqa: E402
amical_auto.actif = lambda: True  # 18/12 (étape 2) : ce test affirme le comportement d'avant, amical_auto vrai ; le mode faux est dans test_amical_auto
spec = importlib.util.spec_from_file_location("aujourdhui", DOSSIER / "aujourdhui.py")
auj = importlib.util.module_from_spec(spec)
spec.loader.exec_module(auj)
src = auj.src
import que_faire_blocs as qfb  # noqa: E402  (tableau « Qui vendre » du bloc 4)
from test_ventes_a_valider import regle_validee  # noqa: E402
from test_test_rentable import rentable_suppose  # noqa: E402

JOUR = dt.date(2026, 11, 6)
SOIR = dt.datetime(2026, 11, 6, 19, 0)
ESSAI = DOSSIER / "jeu_essai" / "2026-11-06"
JOUR9 = dt.date(2026, 11, 9)  # jeu d'essai du 09/11 : briefs et registre du 08/11 (critères PB5 à PB9)
ESSAI9 = DOSSIER / "jeu_essai" / "2026-11-09"
TOT = dt.datetime(2026, 11, 9, 6, 0)
FAIT = (ESSAI / "fait-2026-11-06.md").read_text(encoding="utf-8").lower().replace("’", "'")
DECISIONS = [{"id": 1076, "label": "Enchères 07-08/11 : Fujita C (max 150 000) et Stankevičius SF (max 100 000)",
              "hypothesis": "Un C de PS 55,5 améliore le titulaire Fournier (52,4)"}]
ENCHERES = [{"name": "Yuma Fujita", "fin_paris": "2026-11-08T03:50:46.834"},
            {"name": "Bronius Stankevičius", "fin_paris": "2026-11-08T03:46:12.027"}]
AGENDA = (["day", "at_time", "priority", "category", "action"], [
    (JOUR, "20:50", 2, "export", "Après le match (~20:50) : exporter la page du match J3"),
    (JOUR + dt.timedelta(days=1), "07:45", 1, "amical", "Avant 07:45 : preset amical sur le match contre Knight Jays (domicile)"),
    (JOUR + dt.timedelta(days=1), "08:55", 3, "export", "Après l'amical (~08:55) : exporter la page du match"),
    (JOUR + dt.timedelta(days=3), "04:30", 1, "export", "trop loin"),
])


def figees(**remplace):
    d = {
        "gold.bv_agenda": AGENDA,
        "gold.bv_exports_state": (["ordre", "ecran", "pour_quoi", "dernier_paris", "age_h", "statut"], [
            (1, "Équipe (aperçu, joueurs)", "effectif", None, 5, "🟩 à jour"),
            (8, "Marché (enchères)", "cibles", None, 3, "🟩 à jour"),
            (13, "Personnel", "staff", None, None, "🟥 jamais"),
            (9, "Mes enchères", "ventes", None, 51, "🟧 à refaire"),
        ]),
        "gold.bv_daily_alerts": (["priority", "category", "alert"], [
            (2, "fatigue", "Dupont : fatigue 25 (hors zone verte)"),
            (3, "export", "Finances : dernier export il y a 8 jour(s)"),
        ]),
        "gold.bv_finance_health": (["balance", "weekly_result_est", "weekly_personnel", "weekly_academy"], [(279666, 108847, 60000, 100000)]),
        "gold.finance_health": (["capacite_invest"], [(279666,)]),  # 18/11 : capacité = capacite_invest, jamais le solde
        "gold.bv_position_summary": (["position", "depth", "ps_avg", "ps_max"], [
            ("PG", 3, 49.4, 56.2), ("SG", 4, 46.4, 51.6), ("C", 3, 49.4, 52.4)]),
        "gold.bv_market_bargains": (["name", "position", "ps", "ref_n", "ref_reliable", "bid_ceiling_resale",
                                     "resale_margin_p25", "ends_paris"], [
            ("Martin", "PG", 57.0, 9, True, 120000, 40000, "2026-11-07T10:00:00"),
            ("Yuma Fujita", "C", 55.5, 9, True, 735722, 700000, "2026-11-08T03:50:00")]),
        "gold.bv_market_candidates": (["name", "position", "ps", "would_rank_in_slot", "enters_top8", "current_price", "ends_paris"], []),
        "gold.bv_personnel_status": (["week", "role", "hired", "slots"], [("2026-11-02", "médecin", 2, 2), ("2026-11-02", "marketing", 0, 2)]),
        "joueurs_declin": (["name", "age"], []),
        "decisions_achat": (["id", "label", "hypothesis"], [(d["id"], d["label"], d["hypothesis"]) for d in DECISIONS]),
        "encheres_ouvertes": (["name", "fin_paris"], [(e["name"], e["fin_paris"]) for e in ENCHERES]),
        "transferts_recents": (["name", "settled_at", "to_team", "achete"], []),
        "apercus": (["match_day"], []),
        "derniere_vente": (["derniere"], [(dt.date(2026, 11, 5),)]),
    }
    d.update(remplace)
    return d


def sources_essai(base=ESSAI):
    return {"tactique": src.lire_tactique(base, JOUR), "restes": src.lire_restes(base, JOUR),
            "cibles": src.lire_cibles(DECISIONS, ENCHERES, base, JOUR), "conseils": src.lire_conseils(base, JOUR)}


def texte(donnees, erreurs=None, fait="", sources=None, maintenant=SOIR):
    return auj.rendre(auj.plan(donnees, erreurs or {}, JOUR, maintenant, fait, sources), JOUR, erreurs)


def cas():
    S = sources_essai()
    t = texte(figees(), fait=FAIT, sources=S)
    lignes = t.splitlines()
    # L1 : briefs tactique du jour
    yield "L1 ligue : Póvoa 19:45", any(l.startswith("19:45") and "Póvoa" in l for l in lignes)
    yield "L1 amical : Knight Jays 07:45", any(l.startswith("07:45") and "Knight Jays" in l for l in lignes)
    yield "L1 tests « prouvera que j'avais tort » lus", "Faux si" in t and "Test 1" in t
    yield "L1 les 3 conditions du Test 1 en entier", \
        "Test 1 (Lefebvre Q1-Q2-Q4) : Q2 inférieur à −5 ou Q3 inférieur à +3 ou rebond offensif sous 9" in t
    yield "L1 les 2 conditions de l'amical en entier", "Faux si opp_fg2_pct > 53,4 %" in t \
        and "Faux si Dang, Albano ou Ungureanu commettent plus de fautes que le reste du cinq ou si opp_ft_rate dépasse celui de la ligue" in t
    povoa = next(l for l in lignes if "Póvoa" in l)
    yield "L1 Póvoa : heure limite et conditions, ni « rien à ressaisir » ni « saisie déclarée faite »", \
        "heure limite du verrou 19:45" in povoa and "Test 1" in povoa and "ressaisir" not in t and "saisie déclarée" not in t \
        and "saisis la tactique" not in t
    yield "L1 sans registre : saisie demandée", "saisis la tactique maintenant" in texte(figees(), sources=S)
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "briefs").mkdir()
        vieux = (ESSAI / "briefs" / "2026-11-06-tactique.md").read_text(encoding="utf-8").replace("sam. 07/11", "ven. 06/11")
        (Path(tmp) / "briefs" / "2026-11-01-tactique.md").write_text(vieux, encoding="utf-8")
        tv = src.lire_tactique(tmp, JOUR)
        yield "L1 brief de 5 jours pour un match du jour : signalé", len(tv) == 1 and tv[0]["vieux"] and tv[0]["age"] == 5 \
            and "vieux de 5 jours" in texte(figees(), sources={"tactique": tv})
        yield "L1 brief absent : lecteur vide", src.lire_tactique(tmp + "/inexistant", JOUR) == []
        # phase 0 : un titre sans date ne prouve pas qu'il s'agit de ce match (jamais la fiche du match précédent)
        (Path(tmp) / "briefs" / "2026-11-01-tactique.md").write_text(re.sub(r"\d{2}/\d{2}", "", vieux), encoding="utf-8")
        yield "L1 brief sans date dans le titre : jamais repris", src.lire_tactique(tmp, JOUR) == []
    # L2 : cibles d'achat
    yield "L2 Fujita 150 000", any("Fujita" in l and "150 000" in l for l in lignes)
    yield "L2 Stankevičius 100 000", any("Stankevičius" in l and "100 000" in l for l in lignes)
    yield "L2 police absente : police d'abord", sum("police d'abord" in l for l in lignes) == 2
    yield "L2 aucune cible ni source ne montre un numéro de décision", not re.search(r"\bD-\d+", t)
    yield "L2 fin d'enchère en tête de ligne (03:50)", any(l.startswith("03:50") and "Fujita" in l for l in lignes)
    yield "L2 pas de 2e ligne (bonne affaire) sur une cible décidée", t.count("Fujita") == 1
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "police-2026-11-06.md").write_text("police faite", encoding="utf-8")
        c = src.lire_cibles(DECISIONS, ENCHERES, tmp, JOUR)
        yield "L2 police du jour présente : police faite", all(x["police"] for x in c) \
            and "police faite" in texte(figees(), sources={"cibles": c})
    # L3 : registre « reste à corriger »
    yield "L3 quatre réglages à corriger", "4 réglages" in t
    yield "L3 réglages regroupés", "Agress. 1 : Dang, Albano, Ungureanu ; Tir 1 : Albano" in t
    yield "L3 la saisie déclarée n'est pas seulement retirée", sum("Knight Jays" in l for l in lignes) == 1
    # L4 : conseils à échéance
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "conseils.yaml").write_text(  # 03/12 (étape 1d-ii) : bloc branché sur conseils.yaml
            "conseils:\n- {id: C-900, reglage: Juger Fuchs, statut: ouvert, match: {competition: ligue, jour: '2026-11-07'}}\n"
            "- {id: C-901, reglage: Autre, statut: conforme, echeance: '2026-11-07'}\n"
            "- {id: C-902, reglage: Loin, statut: ouvert, echeance: '2026-11-20'}\n", encoding="utf-8")
        cs = src.lire_conseils(tmp, JOUR)
        yield "L4 conseil ouvert à échéance demain lu, les autres écartés", [c["id"] for c in cs] == ["C-900"]
        yield "L4 conseil dans le plan", "C-900" in texte(figees(), sources={"conseils": cs}) or "C-900" in texte(figees(), sources={"conseils": cs})
    # F1 : format
    yield "F1 au plus 8 lignes", len(lignes) <= 8
    yield "F1 chaque ligne d'action : HH:MM — action", all(re.match(r"^(\d\d:\d\d|--:--) — ", l) for l in lignes
                                                           if not l.startswith(("Autres points", "Garder", "Exports à faire")))
    yield "F1 dernière ligne = exports", lignes[-1].startswith("Exports à faire aujourd'hui :")
    yield "F1 aucune ligne clé=valeur", not re.search(r"\w+=\S+", t)
    heures = [l[:5] for l in lignes if re.match(r"^\d\d:\d\d", l)]
    yield "F1 triées par échéance complète (06/11 20:50, 07/11 07:45 et 19:45, 08/11 03:46 et 03:50)", \
        heures == ["20:50", "07:45", "19:45", "03:46", "03:50"]
    beaucoup = [(dt.datetime(2026, 11, 6, 20, i), 2, f"action {i}", "", "") for i in range(7)]
    tb = auj.rendre({"actions": beaucoup, "exports": [], "garder": []}, JOUR).splitlines()
    yield "F1 surplus dans « Autres points », toujours 8 lignes au plus", len(tb) <= 8 and tb[-2].startswith("Autres points (2)")
    # F2 : Personnel
    import etat_jour as ej_p
    yield "F2 personnel conforme à la règle : aucune ligne Personnel", "personnel :" not in t and "Personnel (médecin" not in t
    regle = {"roles": [{"role": "médecin", "garder": 2, "cout_unitaire": 10000, "raison": "r1"},
                       {"role": "psychologue", "garder": 0, "cout_unitaire": 10000, "raison": "forme 8,1 ≥ 8"}]}
    ecart = ej_p.texte_personnel(regle, [{"role": "médecin", "hired": 2, "slots": 2}, {"role": "psychologue", "hired": 2, "slots": 2}])
    yield "F2 écart : « personnel : action (±coût par semaine) : raison »", ecart.startswith("personnel : licencie 2 psychologue (2 → 0) (−") \
        and "par semaine) : psychologue : forme 8,1 ≥ 8" in ecart and "médecin" not in ecart
    yield "F2 conforme : aucune ligne", ej_p.texte_personnel(regle, [{"role": "médecin", "hired": 2, "slots": 2}]) == ""
    # D1 : décisions par secteur
    yield "D1 poste le plus faible : garder en demi-ligne, pas en ligne", \
        "Garder : effectif, acheter : seuil non atteint (le poste le plus faible, SG" in t \
        and not any(l.startswith(("--:--", "0", "1", "2")) and "effectif" in l for l in lignes)
    yield "D1 finances : garder si résultat hebdo positif", "finances : seuil non atteint (résultat hebdo estimé +108 847" in t
    garder = next(l for l in lignes if l.startswith("Garder"))
    yield "D1 Garder dit pourquoi, secteur par secteur (rien de vendable, règle non écrite, seuil non atteint)", \
        "vendre : rien de vendable" in garder and "vendre pour profit : règle non écrite — à valider" in garder \
        and "jeunes : règle non écrite — à valider" in garder and "seuil non atteint" in garder
    vieux = figees(**{"joueurs_declin": (["name", "age"], [("Vétéran", 33)])})
    yield "D1 joueur de 31 ans ou plus : vendre", "Mets Vétéran en vente (33 ans" in texte(vieux) \
        and "rien de vendable" not in texte(vieux)
    cap17 = figees(**{"gold.bv_finance_health": (["balance", "weekly_result_est", "weekly_personnel", "weekly_academy"], [(1500018, 141948, 60000, 100000)]),
                      "gold.finance_health": (["capacite_invest"], [(666868,)])})
    yield "18/11 budget des achats = capacite_invest 666 868, jamais le solde 1 500 018", \
        auj.plan(cap17, {}, JOUR9, TOT, "", {})["capacite"] == 666868
    yield "D1 capacité restante = capacite_invest − enchères ouvertes (18/11)", "réserve" not in t \
        and "(capacité restante : 29 666)" in t
    mince = figees(**{"gold.bv_position_summary": (["position", "depth", "ps_avg", "ps_max"], [("PG", 2, 49.4, 56.2), ("SG", 4, 46.4, 51.6)])})
    # 09/12, règle de l'utilisateur « Un seul moteur pour les transferts » (docs/regles-utilisateur.md) : remplace « poste mince =
    # acheter un PG de note ≥ 57,2 » ; un poste mince est une info sans joueur ni prix, jamais une ligne d'achat
    pm = auj.plan(mince, {}, JOUR, SOIR, "", {})
    yield "D1 EFF-1 (09/12) : poste mince = info « Poste PG mince », aucune ligne « Acheter un »", \
        any(i.startswith("Poste PG mince : profondeur 2") for i in pm["infos"]) and not any(a[2].startswith("Acheter un") for a in pm["actions"])
    rouge = figees(**{"gold.bv_finance_health": (["weekly_result_est", "weekly_personnel", "weekly_academy"], [(-5000, 60000, 100000)])})
    yield "D1 FIN-1 : résultat négatif = réduire le plus gros poste", "Réduis le poste académie (100 000" in texte(rouge)
    # 09/12 (règle « Un seul calcul du prix d'achat, lu partout », docs/regles-utilisateur.md, 2026-12-09) : remplace « affaire fiable = enchère maximale »
    # (gold.bv_market_bargains, bid_ceiling_resale du 12/11) ; la décision d'achat est etat_jour.decisions_achat (res["achats"])
    r_trf = auj.plan(figees(), {}, JOUR, SOIR, "", {})
    yield "D1 TRF-1 (09/12) : aucune « Enchère maximale » tirée de gold.bv_market_bargains, décisions dans res['achats']", \
        "Martin" not in texte(figees()) and "decisions" in r_trf["achats"] and not any(a[2].startswith("Enchère maximale") for a in r_trf["actions"])
    yield "D1 capacité restante (capacite_invest 279 666 − 250 000 d'enchères ouvertes) dite dans Garder", \
        "Martin" not in t and "(capacité restante : 29 666)" in t
    perime = figees(**{"gold.bv_exports_state": (["ordre", "ecran", "pour_quoi", "dernier_paris", "age_h", "statut"],
                                                 [(8, "Marché (enchères)", "cibles", None, 30, "🟧 à refaire")])})
    tp = texte(perime)
    # 5i X2 : une page du Marché ancienne n'est plus cachée ; l'annonce encore ouverte reste, avec l'âge de la page
    # 09/12 (règle « Un seul calcul du prix d'achat, lu partout », docs/regles-utilisateur.md, 2026-12-09) : l'annonce de gold.bv_market_bargains n'est plus une ligne ; Marché périmé = décisions « inconnu »
    yield "D1 TRF-4 (09/12) : Marché de 30 h = ligne Export, achats inconnus, aucune affaire nommée", \
        "Marché (enchères) (30 h)" in tp and "Martin" not in tp and auj.plan(perime, {}, JOUR, SOIR, "", {})["achats"]["inconnu"]
    # Lisibilité : ni coupure par « … », ni code interne, une ligne longue passe sur plusieurs lignes d'affichage
    alerte = figees(**{"gold.bv_daily_alerts": (["priority", "category", "alert"], [
        (1, "blessure", "Gimenez blessé : absent 3 jours, retire-le du cinq de départ avant le verrou")])})
    ta = texte(alerte, fait=FAIT, sources=S)
    autres = next((l for l in ta.splitlines() if l.startswith("Autres points")), "")
    yield "Alerte : un joueur blessé s'affiche en entier dans « Autres points »", \
        "Gimenez blessé : absent 3 jours, retire-le du cinq de départ avant le verrou" in autres
    interne = re.compile(r"\b(EFF|FIN|TRF)-\d|\bE8\b|\bD-\d+|\bL-\d+")
    sortie = [t, ta, texte(mince), texte(rouge), texte(perime)]
    yield "Aucun code interne dans la sortie", not any(interne.search(x) for x in sortie)
    yield "Aucune ligne coupée par « … »", not any("…" in x for x in sortie)
    pl = auj.plier(ta)
    yield "Repli : lignes d'affichage de 100 caractères au plus, rien perdu", \
        all(len(l) <= 100 for l in pl.splitlines()) and len(pl.splitlines()) > len(ta.splitlines()) \
        and re.sub(r"\s+", " ", pl) == re.sub(r"\s+", " ", ta)
    yield "Repli : un montant ne se coupe pas", "150 000" in pl and "100 000" in pl
    # comportements conservés
    ap = texte(figees(), sources=S)
    yield "export en retard nommé dans la ligne finale", "Mes enchères (51 h)" in ap and "Personnel (jamais exporté)" in ap
    yield "registre : export déjà fait non redemandé", "Mes enchères" not in t and "Personnel (jamais" not in t
    yield "agenda : jour lointain écarté", "trop loin" not in t
    yield "agenda : export d'après-match de demain écarté", "08:55" not in t
    yield "agenda : export du jour gardé", "20:50 — Après le match" in ap
    yield "alerte export non doublée", "Finances : dernier export il y a 8" not in t
    yield "aperçu demandé (aucune ligne adverse)", "aperçu du match de ligue du 06/11" in texte(figees(**{"gold.bv_agenda": (
        AGENDA[0], [(JOUR, "19:45", 1, "ligue", "Avant 19:45 : focus du match J3 contre Póvoa")])}))
    yield "historique des transferts demandé (vente du 03/11)", "historique global des transferts depuis 2026-11-03" in texte(
        figees(**{"derniere_vente": (["derniere"], [(dt.date(2026, 11, 3),)])}))
    yield "donnée absente", "il me manque gold.bv_finance_health" in texte(
        figees(**{"gold.bv_finance_health": None}), {"gold.bv_finance_health": "boum"})
    yield "rejeu non disponible", "rejeu non disponible pour gold.bv_agenda" in texte(figees(**{"gold.bv_agenda": "rejeu"}))
    yield "après 18:00 : demain avant 10:00 ajouté", "tôt demain" in texte(figees(**{"gold.bv_agenda": (
        AGENDA[0], [(JOUR + dt.timedelta(days=1), "04:30", 1, "entraînement", "tôt demain")])}))
    yield "avant 18:00 : demain non ajouté", "tôt demain" not in texte(figees(**{"gold.bv_agenda": (
        AGENDA[0], [(JOUR + dt.timedelta(days=1), "04:30", 1, "entraînement", "tôt demain")])}), maintenant=dt.datetime(2026, 11, 6, 12, 0))
    # PB5 : une saisie déclarée dans un registre antérieur retire l'action de saisie
    vide = figees(**{"gold.bv_agenda": (AGENDA[0], [])})
    saisies = src.lire_saisies(ESSAI9, JOUR9)
    yield "PB5 la ligne de 10:34 UTC du 08/11 est lue : Garden City, 09/11", \
        [(s["match"], s["date"]) for s in saisies] == [("Garden City", JOUR9)]
    tactique9 = src.lire_tactique(ESSAI9, JOUR9)
    avec = auj.rendre(auj.plan(vide, {}, JOUR9, TOT, "", {"tactique": tactique9, "saisies": saisies}), JOUR9)
    sans = auj.rendre(auj.plan(vide, {}, JOUR9, TOT, "", {"tactique": tactique9, "saisies": []}), JOUR9)
    garden = next(l for l in avec.splitlines() if "Garden City" in l)
    yield "PB5 Garden City : la ligne reste (verrou, test) sans « saisis la tactique »", \
        garden.startswith("07:45") and "heure limite du verrou 07:45" in garden and "saisis la tactique" not in garden
    yield "PB5 sans la déclaration : « saisis la tactique » pour Garden City", \
        "saisis la tactique maintenant" in next(l for l in sans.splitlines() if "Garden City" in l)
    yield "PB5 la ligue non déclarée (Naked Spartans) reste à saisir", \
        "saisis la tactique maintenant" in next(l for l in avec.splitlines() if "Naked Spartans" in l)
    yield "PB5 une saisie datée d'un jour passé n'est pas retenue", \
        src.lire_saisies(ESSAI9, dt.date(2026, 11, 10)) == []
    # PB6 : Mes enchères jamais en ligne Export sans enchère d'achat dont la fin est à venir
    cibles9 = src.lire_cibles(DECISIONS, ENCHERES, ESSAI9, JOUR9)  # Fujita et Stankevičius ont fini le 08/11
    retard = figees(**{"gold.bv_agenda": (AGENDA[0], []), "gold.bv_exports_state": (
        ["ordre", "ecran", "pour_quoi", "dernier_paris", "age_h", "statut"],
        [(9, "Mes enchères", "ventes", None, 119, "🟧 à refaire"), (13, "Personnel", "staff", None, 80, "🟧 à refaire")])})
    t6 = auj.rendre(auj.plan(retard, {}, JOUR9, TOT, "", {"cibles": cibles9}), JOUR9)
    yield "PB6 09/11 : aucune ligne Mes enchères (enchères finies le 08/11)", "Mes enchères" not in t6
    yield "PB6 les autres exports en retard restent demandés", "Personnel (80 h)" in t6
    ouvertes = [dict(c, fin=dt.datetime(2026, 11, 10, 3, 50)) for c in cibles9]
    yield "PB6 une enchère dont la fin est à venir : Mes enchères demandé", "Mes enchères (119 h)" in auj.rendre(
        auj.plan(retard, {}, JOUR9, TOT, "", {"cibles": ouvertes}), JOUR9)
    inconnue = [dict(c, fin=None) for c in cibles9]
    yield "PB6 fin d'enchère inconnue : Mes enchères demandé (peut-être en cours)", "Mes enchères (119 h)" in auj.rendre(
        auj.plan(retard, {}, JOUR9, TOT, "", {"cibles": inconnue}), JOUR9)
    yield "PB6 aucune décision d'achat : aucune ligne Mes enchères", "Mes enchères" not in auj.rendre(
        auj.plan(retard, {}, JOUR9, TOT, "", {"cibles": []}), JOUR9)
    # PB7 : une enchère terminée n'est plus une action ; le résultat se lit dans silver.bv_transfers
    resultats = (["name", "settled_at", "to_team", "achete"], [
        ("Yuma Fujita", "2026-11-08T02:51:00+00:00", "San Jacobo", False),
        ("Bronius Stankevičius", "2026-11-08T02:47:00+00:00", "Toronto Moose", False),
        ("Bronius Stankevičius", "2026-10-04T09:05:00+00:00", "FC Dąb", False)])
    d7 = figees(**{"gold.bv_agenda": (AGENDA[0], []), "transferts_recents": resultats})
    t7 = auj.rendre(auj.plan(d7, {}, JOUR9, TOT, "", {"cibles": cibles9}), JOUR9)
    yield "PB7 09/11 : plus de ligne d'action pour Fujita ni Stankevičius (ni montant maximum, ni police)", \
        not any(re.match(r"^(\d\d:\d\d|--:--) — ", l) and ("Fujita" in l or "Stankevi" in l) for l in t7.splitlines()) \
        and "maximum 150 000" not in t7 and "police d'abord" not in t7
    autres7 = next(l for l in t7.splitlines() if l.startswith("Autres points"))
    yield "PB7 Fujita : terminée le 08/11, non acheté, résultat lu dans silver.bv_transfers", \
        "Fujita (C) terminée le 08/11 : non acheté, parti à San Jacobo (résultat lu dans silver.bv_transfers)" in autres7
    yield "PB7 Stankevičius : le transfert récent, pas celui du 04/10", \
        "Stankevičius (SF) terminée le 08/11 : non acheté, parti à Toronto Moose" in autres7 and "FC Dąb" not in t7
    achete = figees(**{"gold.bv_agenda": (AGENDA[0], []), "transferts_recents": (resultats[0], [
        ("Yuma Fujita", "2026-11-08T02:51:00+00:00", "San Jacobo", True)])})
    yield "PB7 acheté par mon équipe : dit « acheté »", "Fujita (C) terminée le 08/11 : acheté (résultat lu" in auj.rendre(
        auj.plan(achete, {}, JOUR9, TOT, "", {"cibles": cibles9}), JOUR9)
    hg = lambda h: {"historique_global": (["derniere_paris"], [((TOT - dt.timedelta(hours=h)).isoformat(),)])}  # noqa: E731
    yield "PB7 aucune ligne en base, historique frais : le dit, sans inventer", "aucune ligne (export Historique global des transferts)" in auj.rendre(
        auj.plan(figees(**{"gold.bv_agenda": (AGENDA[0], [])}, **hg(2)), {}, JOUR9, TOT, "", {"cibles": cibles9}), JOUR9)
    yield "PB7 aucune ligne en base, historique de 100 h : inconnu, jamais « aucune »", "inconnu : export de 100 h, à refaire" in auj.rendre(
        auj.plan(figees(**{"gold.bv_agenda": (AGENDA[0], [])}, **hg(100)), {}, JOUR9, TOT, "", {"cibles": cibles9}), JOUR9)
    yield "PB7 vue illisible : « il me manque transferts_recents »", "il me manque transferts_recents" in auj.rendre(
        auj.plan(figees(**{"gold.bv_agenda": (AGENDA[0], []), "transferts_recents": None}), {"transferts_recents": "boum"},
                 JOUR9, TOT, "", {"cibles": cibles9}), JOUR9)
    # 18/11 : capacité = capacite_invest − enchères encore ouvertes (une enchère finie ne retient plus d'argent), jamais de réserve
    bargains9 = (["name", "position", "ps", "ref_n", "ref_reliable", "bid_ceiling_resale", "resale_margin_p25", "ends_paris"], [
        ("Martin", "PG", 57.0, 9, True, 120000, 40000, "2026-11-09T21:00:00")])  # fin ce soir : encore une action
    d8 = figees(**{"gold.bv_agenda": (AGENDA[0], []), "gold.bv_market_bargains": bargains9})
    t8_finies = auj.rendre(auj.plan(d8, {}, JOUR9, TOT, "", {"cibles": cibles9}), JOUR9)
    t8_ouvertes = auj.rendre(auj.plan(d8, {}, JOUR9, TOT, "", {"cibles": ouvertes}), JOUR9)
    # 09/12 (règle « Un seul calcul du prix d'achat, lu partout », docs/regles-utilisateur.md, 2026-12-09) : la capacité reste capacite_invest − enchères ouvertes (etat_jour.capacite_restante, lue aussi par la police) ;
    # l'affaire de gold.bv_market_bargains n'est plus une ligne
    yield "PB8 enchères finies : rien n'est retenu, capacité 279 666", \
        auj.plan(d8, {}, JOUR9, TOT, "", {"cibles": cibles9})["capacite"] == 279666 and "Martin" not in t8_finies
    yield "PB8 enchères ouvertes (250 000) : capacité 29 666", \
        auj.plan(d8, {}, JOUR9, TOT, "", {"cibles": ouvertes})["capacite"] == 29666 and "(capacité restante : 29 666)" in t8_ouvertes
    # instantané du 12/11 : Bērziņš en URGENT avec un gain de -1,8 sur une page du Marché de 28 h ; Torres à 1 de prix de départ avec une
    # « marge » de 1 003 436 ; deux plafonds (726 750 dans l'action, 999 000 dans le tableau du bloc 4)
    cb12 = ["name", "position", "ps", "ref_n", "ref_reliable", "bid_ceiling_resale", "resale_margin_p25", "ends_paris", "price_now"]
    b12 = [("Edgars Bērziņš", "PF", 56.8, 67, True, 726750, 126750, "2026-11-12T22:33:00", 600000),
           ("Hilario Torres", "SG", 55.4, 23, True, 1003438, 1003436, "2026-11-13T09:33:00", 1)]
    ca = ["auction_id", "name", "position", "age", "ps", "price_now", "ends_paris", "heures", "gain_vs_my_second", "enters_top8"]

    def plan12(age_h, gain):
        d = figees(**{"gold.bv_agenda": (AGENDA[0], []), "gold.bv_market_bargains": (cb12, b12),
                      "gold.bv_finance_health": (["balance", "weekly_result_est", "weekly_personnel", "weekly_academy"], [(5000000, 98227, 60000, 100000)]),
                      "gold.finance_health": (["capacite_invest"], [(5000000,)]),
                      "gold.bv_exports_state": (["ordre", "ecran", "pour_quoi", "dernier_paris", "age_h", "statut"], [(8, "Marché (enchères)", "cibles", None, age_h, "")]),
                      "annonces_24h": (ca, [(1, "Edgars Bērziņš", "PF", 29, 56.8, 600000, "2026-11-12T22:33:00", 7.7, gain, False)])})
        return auj.plan(d, {}, dt.date(2026, 11, 12), dt.datetime(2026, 11, 12, 14, 51), "", {})
    r12 = plan12(28, -1.8)
    # 09/12 (règle « Un seul calcul du prix d'achat, lu partout », docs/regles-utilisateur.md, 2026-12-09) : remplace les contrôles X du 12/11 (Bērziņš URGENT selon le gain et l'âge de la page, Torres « marge non
    # calculable ») : gold.bv_market_bargains n'est plus lue ; aucune ligne pour eux hors du moteur unique
    yield "X 12/11 (09/12) : Bērziņš et Torres (gold.bv_market_bargains) ne donnent plus aucune action", \
        not any(n in a[2] for a in r12["actions"] + plan12(3, 1.0)["actions"] for n in ("Bērziņš", "Torres"))
    sans_solde = figees(**{"gold.bv_agenda": (AGENDA[0], []), "gold.finance_health": (["capacite_invest"], []), "gold.bv_finance_health": (
        ["weekly_result_est", "weekly_personnel", "weekly_academy"], [(108847, 60000, 100000)])})
    yield "capacite_invest illisible : capacité dite illisible, affaire non écartée", "(capacité restante illisible)" in auj.rendre(
        auj.plan(sans_solde, {}, JOUR9, TOT, "", {"cibles": cibles9}), JOUR9) or "Martin" in auj.rendre(
        auj.plan(sans_solde, {}, JOUR9, TOT, "", {"cibles": cibles9}), JOUR9)
    yield "PB8 le mot « réserve » n'apparaît dans aucune sortie", \
        not any("réserve" in x for x in (t, t8_finies, t8_ouvertes, auj.rendre(auj.plan(sans_solde, {}, JOUR9, TOT, "", {}), JOUR9)))
    # PB9 : une action dont le verrou est passé n'est plus « à faire maintenant »
    matin = dt.datetime(2026, 11, 9, 9, 18)
    S9 = {"tactique": tactique9, "saisies": []}
    t9_tot = auj.rendre(auj.plan(vide, {}, JOUR9, TOT, "", S9), JOUR9)
    t9_matin = auj.rendre(auj.plan(vide, {}, JOUR9, matin, "", S9), JOUR9)
    yield "PB9 à 06:00 : la ligne amical de 07:45 est présente", any(l.startswith("07:45") and "Garden City" in l for l in t9_tot.splitlines())
    yield "PB9 à 09:18 : la ligne amical de 07:45 est absente", "Garden City" not in t9_matin and not any(l.startswith("07:45") for l in t9_matin.splitlines())
    yield "PB9 à 09:18 : la ligue de 19:45 reste", any(l.startswith("19:45") and "Naked Spartans" in l for l in t9_matin.splitlines())
    yield "PB9 à 20:00 : la ligue de 19:45 est absente aussi", "Naked Spartans" not in auj.rendre(
        auj.plan(vide, {}, JOUR9, dt.datetime(2026, 11, 9, 20, 0), "", S9), JOUR9)
    agenda9 = figees(**{"gold.bv_agenda": (AGENDA[0], [
        (JOUR9, "07:45", 1, "amical", "Avant 07:45 : preset amical sur le match contre Garden City (domicile)"),
        (JOUR9, "19:30", 2, "export", "Avant 19:45 si possible : exporter la page Preview du match J4")])})
    ta = auj.rendre(auj.plan(agenda9, {}, JOUR9, matin, "", {}), JOUR9)
    yield "PB9 ligne d'agenda sans brief : verrou 07:45 passé, absente à 09:18 ; l'export de 19:30 reste", \
        "preset amical" not in ta and "19:30 — Avant 19:45 si possible" in ta
    yield "PB9 la même ligne d'agenda est présente à 06:00", "preset amical" in auj.rendre(auj.plan(agenda9, {}, JOUR9, TOT, "", {}), JOUR9)
    reste9 = {"restes": [{"match": "Garden City", "date": JOUR9, "heure": "07:45", "reglages": [("Tir 1", "Albano")], "texte": "", "fichier": "fait.md"}]}
    yield "PB9 réglage à corriger au verrou passé : absent à 09:18, présent à 06:00", \
        "Garden City" not in auj.rendre(auj.plan(vide, {}, JOUR9, matin, "", reste9), JOUR9) \
        and "Garden City : corrige à l'écran 1 réglages" in auj.rendre(auj.plan(vide, {}, JOUR9, TOT, "", reste9), JOUR9)
    finie = figees(**{"gold.bv_agenda": (AGENDA[0], []), "gold.bv_market_bargains": (bargains9[0], [
        ("Zhang", "PG", 55.1, 9, True, 120000, 541500, "2026-11-08T19:55:44"),   # fin hier soir : plus une action
        ("Martin", "PG", 57.0, 9, True, 120000, 40000, "2026-11-09T21:00:00")])})
    tf = auj.rendre(auj.plan(finie, {}, JOUR9, matin, "", {}), JOUR9)
    # 09/12 (règle « Un seul calcul du prix d'achat, lu partout », docs/regles-utilisateur.md, 2026-12-09) : remplace « celle de ce soir reste » et « fin inconnue : l'affaire reste proposée » (gold.bv_market_bargains) ;
    # la fin des annonces est filtrée par la requête annonces_actives du moteur (ends_paris > maintenant)
    yield "PB9 (09/12) : aucune affaire de gold.bv_market_bargains en ligne, finie ou non", "Zhang" not in tf and "Martin" not in tf
    ref = dt.datetime(2026, 11, 9, 10, 28)
    yield "PB9 défaut inchangé : jour et heure de Paris", auj.reperes(None, None, ref) == (JOUR9, ref)
    yield "PB9 --maintenant 09:18 : même jour, heure imposée", auj.reperes(None, "09:18", ref) == (JOUR9, matin)
    yield "PB9 --jour : jour imposé, heure de Paris", auj.reperes("2026-11-06", None, ref) == (dt.date(2026, 11, 6), ref)
    try:
        auj.reperes(None, "neuf heures", ref)
        refus = False
    except SystemExit as e:
        refus = "HH:MM" in str(e)
    yield "PB9 --maintenant illisible : refus qui dit le format", refus
    hp = auj.heure_paris_naive()
    yield "PB9 l'heure vient de heure_paris.py : datetime sans fuseau", isinstance(hp, dt.datetime) and hp.tzinfo is None
    yield "PB7 enchère encore ouverte : reste une action", "Enchère sur Fujita (C) : maximum 150 000" in auj.rendre(
        auj.plan(d7, {}, JOUR9, TOT, "", {"cibles": ouvertes}), JOUR9)

    # R3 : Mes enchères « optionnel » (sans page récente) n'est jamais demandé
    optionnel = figees(**{"gold.bv_agenda": (AGENDA[0], []), "gold.bv_exports_state": (
        ["ordre", "ecran", "pour_quoi", "dernier_paris", "age_h", "statut"],
        [(9, "Mes enchères", "ventes", None, 120, "🟩 optionnel"), (13, "Personnel", "staff", None, 80, "🟧 à refaire")])})
    en_cours = [dict(c, fin=dt.datetime(2026, 11, 10, 3, 50)) for c in cibles9]  # enchère ouverte : PB6 ne filtre pas
    tr3 = auj.rendre(auj.plan(optionnel, {}, JOUR9, TOT, "", {"cibles": cibles9}), JOUR9)
    yield "R3 Mes enchères non demandé : « 🟩 optionnel » sans enchère ouverte (absent)", "Mes enchères" not in tr3
    yield "R3 les autres écrans en retard restent demandés", "Personnel (80 h)" in tr3
    tr3b = auj.rendre(auj.plan(optionnel, {}, JOUR9, TOT, "", {"cibles": en_cours}), JOUR9)
    yield "R3 Mes enchères avec enchère ouverte et page de 120 h (présent)", "Mes enchères (120 h)" in tr3b
    # R5 : déclarations par clé `[clé=…]`, registres des 7 derniers jours
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "briefs").mkdir()
        for f in (ESSAI9 / "briefs").glob("*.md"):
            (tmp / "briefs" / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8")

        def registre(jour_fichier, *lignes):
            (tmp / f"fait-{jour_fichier}.md").write_text("\n".join(lignes) + "\n", encoding="utf-8")

        def garden(cles):
            r = auj.rendre(auj.plan(vide, {}, JOUR9, TOT, "", {"tactique": tactique9, "cles": cles}), JOUR9)
            return next(l for l in r.splitlines() if "Garden City" in l)
        registre("2026-11-08", "- [10:34 UTC] [clé=Garden City 09/11] Amical Garden City : composition et consignes faites — source : déclaré par l'utilisateur")
        cles = src.lire_cles(tmp, JOUR9)
        yield "R5 la clé du 08/11 est lue : Garden City, 09/11", [(c["nom"], c["date"], c["jour"]) for c in cles] == [("Garden City", JOUR9, dt.date(2026, 11, 8))]
        yield "R5 sans aucun mot connu du registre, la clé seule retire « saisis la tactique » (déclarée le 08/11, reconnue le 09/11)", \
            "saisis la tactique" not in garden(cles) and "heure limite du verrou 07:45" in garden(cles)
        yield "R5 sans la clé : « saisis la tactique maintenant » (contrôle)", "saisis la tactique maintenant" in garden([])
        registre("2026-11-08", "- [10:34 UTC] [clé=Garden City 14/11] Amical : composition faite")
        yield "R5 clé datée d'un autre jour : le match du 09/11 reste à saisir", "saisis la tactique maintenant" in garden(src.lire_cles(tmp, JOUR9))
        registre("2026-11-08", "- [10:34 UTC] [clé=Garden City] Amical : composition faite")
        yield "R5 clé sans date : valable pour un match des 7 jours suivants", "saisis la tactique" not in garden(src.lire_cles(tmp, JOUR9))
        registre("2026-11-08", "- [10:34 UTC] [clé=Garden City 09/11] reste à corriger : Tir 1 : Albano")
        yield "R5 une ligne « reste à … » n'est jamais une déclaration faite", src.lire_cles(tmp, JOUR9) == []
        registre("2026-11-08", "- [clé=Garden City 09/11] Amical : composition faite")
        yield "R5 registre de 7 jours : lu le 14/11, ignoré le 15/11", \
            len(src.lire_cles(tmp, dt.date(2026, 11, 14))) == 1 and src.lire_cles(tmp, dt.date(2026, 11, 15)) == []
        yield "R5 registre du lendemain d'un jour futur : jamais lu", src.lire_cles(tmp, dt.date(2026, 11, 7)) == []
        # écran déclaré par clé : même jour seulement
        registre("2026-11-09", "- [08:00 UTC] [clé=Personnel] Export Personnel — source : déclaré par l'utilisateur")
        registre("2026-11-08", "- [08:00 UTC] [clé=Finances] Export Finances — source : déclaré par l'utilisateur")
        retard9 = figees(**{"gold.bv_agenda": (AGENDA[0], []), "gold.bv_exports_state": (
            ["ordre", "ecran", "pour_quoi", "dernier_paris", "age_h", "statut"],
            [(13, "Personnel", "staff", None, 80, "🟧 à refaire"), (10, "Finances", "semaine", None, 80, "🟧 à refaire")])})
        tc = auj.rendre(auj.plan(retard9, {}, JOUR9, TOT, "", {"cles": src.lire_cles(tmp, JOUR9)}), JOUR9)
        yield "R5 écran déclaré aujourd'hui par clé (Personnel) : non redemandé", "Personnel (80 h)" not in tc
        yield "R5 écran déclaré hier par clé (Finances) : redemandé, la base fait foi", "Finances (80 h)" in tc
    yield "R5 repli : l'ancienne correspondance par mots garde son effet sans clé", \
        "Personnel (80 h)" not in auj.rendre(auj.plan(retard9, {}, JOUR9, TOT, "- [10:00 utc] export personnel", {"cles": []}), JOUR9) \
        and "Personnel (80 h)" in auj.rendre(auj.plan(retard9, {}, JOUR9, TOT, "", {"cles": []}), JOUR9)
    yield from cas_etape5a()


ETAT_VIDE = (["ordre", "ecran", "pour_quoi", "dernier_paris", "age_h", "statut"], [])
COLS_AM = ["rule_id", "prio", "alerte"]


def plan5a(**remplace):
    """Plan du 09/11 à 06:00 sur une base sans agenda ni export en retard, plus les sources de l'étape 5a."""
    d = figees(**{"gold.bv_agenda": (AGENDA[0], []), "gold.bv_exports_state": ETAT_VIDE,
                  "gold.bv_daily_alerts": (["priority", "category", "alert"], [])})
    d.update(remplace)
    return auj.rendre(auj.plan(d, {}, JOUR9, TOT, "", {}), JOUR9)


def cas_etape5a():
    # A1 : alertes de domaine « match »
    dernier = (2, "Dernier match exporté : 08/11 (amical, L 94-96 contre New York City Cyclones)")
    t = plan5a(alertes_match=(COLS_AM, [("dernier_match",) + dernier]))
    # phase 0 (instantanés des 10 et 11/11 : « Dernier match exporté : 10/11 (amical, W 141-117 contre Opper Cards) ») : la règle lit
    # core.fixture (calendrier), pas les pages de match exportées ; le libellé est faux et l'amical n'appelle aucune analyse : ligne retirée
    yield "A1 dernier match : plus de ligne « Dernier match exporté »", "Dernier match exporté" not in t
    d = figees(**{"gold.bv_agenda": (AGENDA[0], []), "gold.bv_exports_state": ETAT_VIDE,
                  "gold.bv_daily_alerts": (["priority", "category", "alert"], [])}, alertes_match=(COLS_AM, [("dernier_match",) + dernier]))
    a = auj.plan(d, {}, JOUR9, TOT, "", {})["actions"]
    yield "A1/A6 « Dernier match » : aucune action", [x for x in a if x[2].startswith("Analyse : Dernier")] == []
    t = plan5a(alertes_match=(COLS_AM, [("coupe_sans_resultat", 2, "Match de coupe joué non exporté : J2 du 08/11")]))
    yield "A1 coupe jouée non exportée : dans la ligne Exports (présent)", \
        "Match de coupe joué non exporté : J2 du 08/11" in t.splitlines()[-1]
    # 28/12 (utilisateur) : la box de ligue n'est demandée que si un match de ligue a été joué depuis la dernière capture, et elle nomme
    # le match ; jamais à l'âge seul.
    COLS_EM = ["day", "competition_kind", "opponent", "played", "coup_envoi_paris"]
    joue = (COLS_EM, [(dt.date(2026, 11, 7), "ligue", "Póvoa Riptide", True, dt.datetime(2026, 11, 7, 20, 0))])
    avant = dt.datetime(2026, 11, 5, 15, 0)
    box = (ETAT_VIDE[0], [(6, "Match de ligue : box", "match", avant, 87, "🟧 à refaire")])
    t = plan5a(alertes_match=(COLS_AM, [("ligue_sans_resultat", 2, "Match de ligue joué non exporté : J4 du 07/11")]),
               **{"gold.bv_exports_state": box, "etat_match": joue})
    yield "A1 ligue non exportée et écran box déjà demandé : pas de doublon", \
        "Match de ligue : box" in t and "non exporté" not in t
    yield "box : match joué depuis la dernière capture → demandée, match nommé (adversaire et date)", \
        "Match de ligue : box du match contre Póvoa Riptide (07/11)" in t and "87 h" not in t
    t = plan5a(**{"gold.bv_exports_state": box, "etat_match": (COLS_EM, [])})
    yield "box : 87 h de retard mais aucun match joué depuis la capture → jamais à l'âge seul", "Match de ligue : box" not in t
    t = plan5a(**{"gold.bv_exports_state": (ETAT_VIDE[0], [(6, "Match de ligue : box", "match", dt.datetime(2026, 11, 7, 23, 30), 30, "🟧 à refaire")]),
                  "etat_match": joue})
    yield "box : capture postérieure au match → pas demandée", "Match de ligue : box" not in t
    nonjoue = (COLS_EM, [(dt.date(2026, 11, 9), "ligue", "Póvoa Riptide", False, dt.datetime(2026, 11, 9, 20, 0))])
    t = plan5a(**{"gold.bv_exports_state": box, "etat_match": nonjoue})
    yield "box : match pas encore joué → pas demandée", "Match de ligue : box" not in t
    t = plan5a(**{"gold.bv_exports_state": (ETAT_VIDE[0], [(6, "Match de ligue : box", "match", None, None, "🟥 jamais")]), "etat_match": joue})
    yield "box : jamais exportée mais match joué → demandée avec le match nommé", "Match de ligue : box du match contre Póvoa Riptide (07/11)" in t
    deux = (COLS_EM, joue[1] + [(dt.date(2026, 11, 8), "ligue", "Naked Spartans", True, dt.datetime(2026, 11, 8, 20, 0))])
    t = plan5a(**{"gold.bv_exports_state": box, "etat_match": deux})
    yield "box : deux matchs joués → les deux nommés", "Póvoa Riptide (07/11)" in t and "Naked Spartans (08/11)" in t
    coupe = (COLS_EM, [(dt.date(2026, 11, 7), "coupe", "Ploppers", True, dt.datetime(2026, 11, 7, 20, 0))])
    t = plan5a(**{"gold.bv_exports_state": box, "etat_match": coupe})
    yield "box : un match de coupe ne déclenche pas la box de ligue", "Match de ligue : box" not in t
    t = plan5a(alertes_match=(COLS_AM, [("ligue_sans_resultat", 2, "Match de ligue joué non exporté : J4 du 07/11")]))
    yield "A1 ligue non exportée sans écran box demandé : dans la ligne Exports", "Match de ligue joué non exporté : J4 du 07/11" in t
    t = plan5a(alertes_match=(COLS_AM, []))
    yield "A1 aucune alerte de match (absent)", "Analyse :" not in t and "non exporté" not in t
    yield "A1 alertes illisibles : « il me manque »", "il me manque alertes_match" in plan5a(alertes_match=None)
    # A2 : défaite de ligue ou de coupe -> analyste ce soir
    COLS_OBJ = ["day", "competition_kind", "opponent", "objectif", "raison", "rule_id", "defaites_d_affilee"]
    COLS_OFF = ["day", "competition_kind", "opponent", "my_result"]
    serie = (COLS_OBJ, [(JOUR9, "ligue", "Naked Spartans", "corriger", "2 défaites d'affilée", "serie", 2)])
    perdu = (COLS_OFF, [(dt.date(2026, 11, 7), "ligue", "Póvoa Riptide", "L")])
    t = plan5a(objectifs=serie, dernier_officiel=perdu)
    l = next((x for x in t.splitlines() if "analyste" in x), "")
    yield "A2 série de 2 défaites de ligue : « lance l'agent analyste » (présent)", \
        "Analyse : lance l'agent analyste" in l and "2 défaites d'affilée" in l and "Póvoa Riptide, 07/11" in l
    t = plan5a(objectifs=(COLS_OBJ, []), dernier_officiel=(COLS_OFF, [(dt.date(2026, 11, 8), "coupe", "Ploppers", "L")]))
    yield "A2 défaite de coupe sans série : même ligne", "lance l'agent analyste" in t and "défaite de coupe" in t
    t = plan5a(objectifs=(COLS_OBJ, []), dernier_officiel=(COLS_OFF, [(dt.date(2026, 11, 7), "ligue", "Póvoa Riptide", "W")]))
    yield "A2 dernier match officiel gagné (absent)", "analyste" not in t
    d = figees(**{"gold.bv_agenda": (AGENDA[0], []), "gold.bv_exports_state": ETAT_VIDE,
                  "gold.bv_daily_alerts": (["priority", "category", "alert"], [])}, objectifs=serie, dernier_officiel=perdu)
    t = auj.rendre(auj.plan(d, {}, JOUR9, TOT, "", {"analyste": dt.date(2026, 11, 8)}), JOUR9)
    yield "A2 défaite déjà analysée (brief analyste plus récent) : absent", "analyste" not in t
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "briefs").mkdir()
        for n in ("2026-11-05-analyste.md", "2026-10-24-analyse-defaite-j21.md", "2026-11-10-analyste.md", "2026-11-08-tactique.md"):
            (Path(tmp) / "briefs" / n).write_text("x", encoding="utf-8")
        yield "A2 lecteur : dernier brief analyste daté d'au plus le jour", src.lire_analyste(tmp, JOUR9) == dt.date(2026, 11, 5)
    t = plan5a(alertes_match=(COLS_AM, [("dernier_match", 2, "Dernier match exporté : 07/11 (ligue, L 80-90 contre Póvoa Riptide)")]),
               objectifs=serie, dernier_officiel=perdu)
    yield "A1/A2 même match : une seule ligne Analyse", sum("Analyse :" in x for x in t.splitlines()) == 1
    t = plan5a(alertes_match=(COLS_AM, [("dernier_match",) + dernier]))
    yield "A2 amical perdu seul (dernier match amical) : pas d'analyste", "analyste" not in t
    # A3 : titre acquis ou rien à jouer -> minutes aux jeunes
    amical = (JOUR9 + dt.timedelta(days=1), "amical", "Opper Cards", "tester", "amical : tester", "amical", 2)
    rien = (dt.date(2026, 11, 14), "ligue", "BC Gelrode", "former", "rien à jouer (8e sur 12)", "rien_former", 0)
    t = plan5a(objectifs=(COLS_OBJ, [amical, rien]))
    yield "A3 rien à jouer : « minutes aux jeunes » (présent)", \
        "Composition : minutes aux jeunes, ligue contre BC Gelrode (sam. 14/11)" in t and "rien à jouer (8e sur 12)" in t
    t = plan5a(objectifs=(COLS_OBJ, [amical, serie[1][0]]))
    yield "A3 amicaux « tester » et série seulement : aucune ligne jeunes (absent)", \
        "minutes aux jeunes" not in t and "ni titre acquis ni rien à jouer" in t and "règle non écrite — à valider (le script" not in t
    # A4 : solde projeté sous une semaine de masse salariale
    COLS_FH = ["balance", "weekly_result_est", "weekly_salaries", "weekly_personnel", "weekly_academy"]
    fh = (COLS_FH, [(960181, 97137, 294625, 60000, 100000)])
    COLS_PR = ["season_end", "balance_end_projected", "tickets_left", "sponsor_left", "costs_left"]
    t = plan5a(**{"gold.bv_finance_health": fh,
                  "gold.bv_finance_projection": (COLS_PR, [("2026-12-21", 200000, 2800000, 480000, 2727750)])})
    l = next((x for x in t.splitlines() if "solde projeté" in x), "")
    yield "A4 solde projeté 200 000 < une semaine de salaires 294 625 : ligne Finances avec la cause (présent)", \
        "Finances : solde projeté au 21/12 de 200 000, sous une semaine de salaires (294 625)" in t \
        and "cause : charges restantes 2 727 750 contre recettes restantes 3 280 000" in t and "salaires (294 625 par semaine)" in t
    t = plan5a(**{"gold.bv_finance_health": fh,
                  "gold.bv_finance_projection": (COLS_PR, [("2026-12-21", -50000, 0, 0, 500000)])})
    yield "A4 solde projeté négatif : ligne Finances", "solde projeté au 21/12 de -50 000" in t
    t = plan5a(**{"gold.bv_finance_health": fh,
                  "gold.bv_finance_projection": (COLS_PR, [("2026-12-21", 1512431, 2800000, 480000, 2727750)])})
    yield "A4 solde projeté 1 512 431 (base du 09/11) : aucune ligne (absent)", "solde projeté" not in t

    # J5 (étape 5c) : verrou depuis core.fixture.scheduled_at (lignes de la base du 09/11 16:20), sinon heure du brief
    COLS_CAL = ["day", "competition_kind", "opponent", "coup_envoi_paris", "verrou_paris"]
    CAL = (COLS_CAL, [("2026-11-09", "ligue", "Naked Spartans", "2026-11-09T20:00:00", "2026-11-09T19:45:00"),
                      ("2026-11-12", "coupe", "Stare Kotlety", "2026-11-12T20:00:00", "2026-11-12T20:00:00")])
    MIDI = dt.datetime(2026, 11, 9, 12, 0)
    tac = [{"type": "ligue", "match": "Naked Spartans", "date": JOUR9, "verrou": "19:30", "manche": "J4", "lieu": "domicile",
            "preuves": [], "fichier": "briefs/essai.md", "age": 0, "vieux": False},
           {"type": "coupe", "match": "Stare Kotlety", "date": dt.date(2026, 11, 12), "verrou": None, "manche": None,
            "lieu": "domicile", "preuves": [], "fichier": "briefs/essai.md", "age": 0, "vieux": False}]
    vide = figees(**{"gold.bv_agenda": (AGENDA[0], [])})
    def ligne(d, nom):
        return next(l for l in d["actions"] if nom in l[2])
    avec = auj.plan(figees(**{"gold.bv_agenda": (AGENDA[0], []), "calendrier": CAL}), {}, JOUR9, MIDI, "", {"tactique": tac})
    sans = auj.plan(vide, {}, JOUR9, MIDI, "", {"tactique": tac})
    yield "J5 ligue J4 : verrou 19:45 Paris pris dans scheduled_at (le brief disait 19:30)", \
        ligne(avec, "Naked Spartans")[0] == dt.datetime(2026, 11, 9, 19, 45) and "verrou 19:45" in ligne(avec, "Naked Spartans")[3]
    yield "J5 ligue J4 sans scheduled_at : ancienne heure du brief (19:30)", \
        ligne(sans, "Naked Spartans")[0] == dt.datetime(2026, 11, 9, 19, 30) and "verrou 19:30" in ligne(sans, "Naked Spartans")[3]
    yield "J5 coupe 12/11 : limite 20:00 Paris depuis scheduled_at, titre « Coupe contre »", \
        ligne(avec, "Stare Kotlety")[0] == dt.datetime(2026, 11, 12, 20, 0) and ligne(avec, "Stare Kotlety")[2].startswith("Coupe contre")
    yield "J5 coupe sans scheduled_at : verrou inconnu (jamais supposé)", \
        ligne(sans, "Stare Kotlety")[0] is None and "verrou inconnue" in ligne(sans, "Stare Kotlety")[3]

    yield from cas_experiences(COLS_CAL, MIDI)
    yield from cas_academie()
    yield from cas_vente()
    yield from cas_boucle()
    yield from cas_marche_5i()
    yield from cas_composition_5j()
    yield from cas_experience_e5()
    yield from cas_entrainement()
    yield from cas_fatigue()
    yield from cas_amical_export()
    yield from cas_ecran_non_sauvegarde()
    yield from cas_revue()
    yield from cas_mesure()
    yield from cas_echec_bruyant()


def cas_echec_bruyant():
    """Phase 0 : plus de la moitié des requêtes en échec → code retour ≠ 0, l'instantané de la veille est conservé ; PyYAML installé ;
    jour de Paris dans les requêtes (le serveur tourne en UTC : current_date se trompe de jour entre minuit et 1 h ou 2 h à Paris)."""
    yield "phase 0 : 3 échecs sur 4 = échec massif", auj.echec_massif({"a": "x", "b": "x", "c": "x"}, 4) is True
    yield "phase 0 : 2 échecs sur 4 = pas d'échec massif", auj.echec_massif({"a": "x", "b": "x"}, 4) is False
    yield "phase 0 : aucune requête = pas d'échec massif", auj.echec_massif({}, 0) is False
    yield "30/11 : tests_academie ignore une capture où scout_candidates n'est pas un tableau (« cannot extract elements from a scalar »)", \
        "jsonb_typeof(payload->'body'->'scout_candidates') = 'array'" in auj.REQUETES["tests_academie"]
    yield "30/11 : une requête critique en échec (âge des exports) = échec, même sous la moitié", \
        auj.echec_massif({"gold.bv_exports_state": "TimeoutError"}, 66) is True
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "aujourdhui-2026-11-13.md"
        f.write_text("ancien", encoding="utf-8")
        code = auj.ecrire_instantane(f, "nouveau", {"a": "x", "b": "x", "c": "x"}, 4)
        garde = f.read_text(encoding="utf-8")
        code_ok = auj.ecrire_instantane(f, "nouveau", {}, 4)
        yield "phase 0 : échec massif, instantané conservé, code ≠ 0", code != 0 and garde == "ancien"
        yield "phase 0 : lecture normale, instantané écrit, code 0", code_ok == 0 and f.read_text(encoding="utf-8") == "nouveau"
    # 01/12 21:55 : 19 requêtes sur 66 expirées → lignes fausses affichées (Robert/Cousin à signer, « aucun amical demain »).
    # Règle : une requête en échec après relance = aucune ligne de décision, seulement l'erreur.
    texte, code_e = auj.sortie_plan("| 🟧 IMPORTANT | Académie/Draft | signe Oscar Robert |", {"fatigue_roster": "TimeoutError"}, 66)
    yield "01/12 : une requête en échec = plan non affiché, code ≠ 0", \
        code_e != 0 and "Robert" not in texte and "fatigue_roster" in texte and "plan non affiché" in texte.lower()
    texte_ok, code_ok2 = auj.sortie_plan("| 🟩 SUIVI | Transferts | x |", {}, 66)
    yield "01/12 : aucune requête en échec = plan affiché, code 0", code_ok2 == 0 and texte_ok == "| 🟩 SUIVI | Transferts | x |"
    appels = []

    def executer_instable(sql):
        appels.append(sql)
        if len(appels) == 1:
            raise TimeoutError("lecture expirée")
        return (["n"], [[1]])
    d, e = {"a": None}, {"a": "TimeoutError"}
    auj.relire_echecs(executer_instable, d, e, {"a": "select 1"})
    d2, e2 = {"a": None}, {"a": "TimeoutError"}
    auj.relire_echecs(executer_instable, d2, e2, {"a": "select 1"})
    yield "01/12 : une requête expirée est relue une fois ; réussie, elle sort des erreurs", \
        "a" in e and e2 == {} and d2["a"] == (["n"], [[1]])
    racine = Path(auj.__file__).resolve().parent.parent
    yield "phase 0 : PyYAML dans requirements.txt", "pyyaml" in (racine / "requirements.txt").read_text(encoding="utf-8").lower()
    dc = (racine / "pipelines" / "deps_cloud.py").read_text(encoding="utf-8")
    yield "phase 0 : deps_cloud installe si yaml manque", '"yaml"' in dc
    yield "phase 0 : aucune requête sur current_date (jour de Paris)", not any("current_date" in q for q in auj.REQUETES.values()) \
        and sum(auj.JOUR_PARIS_SQL in q for q in auj.REQUETES.values()) >= 6


def cas_revue():
    """R8 (étape 6a) : ligne « Revue de la semaine : à lire (…) » le dimanche, rien les autres jours."""
    DIM = dt.date(2026, 11, 15)

    def revue(jour, existe=True):
        p = auj.plan(figees(), {}, jour, dt.datetime.combine(jour, dt.time(10, 0)), "", {"revue_hebdo": existe})
        return [a for a in p["actions"] if a[2].startswith("Revue de la semaine")]

    l = revue(DIM)
    yield "R8 dimanche, présent : une ligne « à lire » avec le chemin de la page", \
        len(l) == 1 and l[0][2] == "Revue de la semaine : à lire (outputs/basketvibe/revue-hebdo-2026-11-15.md)" \
        and l[0][3] == ""
    yield "R8 dimanche, page absente : la ligne dit la commande", \
        "python -I pipelines/revue_hebdo.py basketvibe" in revue(DIM, False)[0][3]
    yield "R8 lundi, absent : aucune ligne de revue", revue(JOUR9) == []
    yield "R8 samedi, absent : aucune ligne de revue", revue(dt.date(2026, 11, 14)) == []


def cas_mesure():
    """18/11 : ligne « Mesure de la semaine » le lundi seulement, variation par rapport au lundi d'avant, rien d'inventé."""
    COLS = ["lundi", "rank", "played", "rang_capture", "force_moy", "n", "force_capture", "dernier_match",
            "capacite_invest", "solde", "fin_capture"]
    LUN = dt.date(2026, 11, 16)
    deux = (COLS, [["2026-11-16", 8, 5, "2026-11-13", 54.7, 7, "2026-11-16", "2026-11-14", 585181, 1494431, "2026-11-13"],
                   ["2026-11-09", 7, 3, "2026-11-08", 54.5, 7, "2026-11-09", "2026-11-07", 50931, 960181, "2026-11-08"]])

    def mes(jour, d):
        p = auj.plan(figees(mesure_semaine=d), {}, jour, dt.datetime.combine(jour, dt.time(10, 0)), "", {})
        return [a for a in p["actions"] if a[2].startswith("Mesure de la semaine")]

    l = mes(LUN, deux)
    yield "mesure lundi : une ligne SUIVI, rang ▼ 1 place perdue, force +0,2", len(l) == 1 and l[0][1] == 3 \
        and l[0][2].startswith("Mesure de la semaine : rang 8 (▼ 1 place perdue), force moyenne 54,7 (+0,2), trésorerie capacite_invest ") \
        and "/ solde " in l[0][2] and "2026-11-13" in l[0][3]
    yield "mesure mardi : aucune ligne", mes(dt.date(2026, 11, 17), deux) == []
    l = mes(LUN, (COLS, [["2026-11-16", None, None, None, 54.7, 6, None, None, None, None, None]]))
    yield "mesure lundi, valeurs absentes : « illisible », rien de remplacé", len(l) == 1 and l[0][2].count("illisible") == 4
    yield "mesure : rang ▲ places gagnées, = stable, jamais de +/−", auj._rang(5, 7) == "5 (▲ 2 places gagnées)" \
        and auj._rang(7, 7) == "7 (= stable)" and auj._rang(10, 8) == "10 (▼ 2 places perdues)"
    yield "mesure : requête sur le jour de Paris, deux lundis", auj.JOUR_PARIS_SQL in auj.REQUETES["mesure_semaine"] \
        and "generate_series(0, 1)" in auj.REQUETES["mesure_semaine"]


def cas_fatigue():
    """N3 (étape 5h) : « sors X avant le match Y » seulement si la fatigue projetée dépasse la zone verte."""
    COLS = ["kind", "match_day", "opponent", "joueur", "minutes", "defense_tier", "sat_fatigue", "zone_verte"]
    CAL = (["day", "competition_kind", "opponent", "coup_envoi_paris", "verrou_paris"],
           [("2026-11-09", "ligue", "Naked Spartans", "2026-11-09T20:00:00", "2026-11-09T19:45:00")])
    MIDI = dt.datetime(2026, 11, 9, 12, 0)

    def lignes(rows, maintenant=MIDI):
        d = figees(**{"fatigue_avant_match": (COLS, rows), "calendrier": CAL})
        return [a for a in auj.plan(d, {}, JOUR9, maintenant, "", {})["actions"] if a[2].startswith("Sors ")]

    deux = [("ligue", "2026-11-09", "Naked Spartans", "Bernard", 36, 3, 24.6, 20),
            ("ligue", "2026-11-09", "Naked Spartans", "Boyer", 36, 2, 21.2, 20)]
    l = lignes(deux)
    yield "N3 dépassement, présent : une ligne par match, joueurs nommés, verrou du calendrier, zone verte lue", \
        len(l) == 1 and l[0][2] == "Sors Bernard, Boyer avant le match de ligue contre Naked Spartans (lun. 09/11)" \
        and l[0][0] == dt.datetime(2026, 11, 9, 19, 45) and "Bernard 24,6 (36 min, agressivité 4 à l'écran)" in l[0][3] \
        and "zone verte jusqu'à 20" in l[0][3]
    yield "N3 aucun dépassement (vue vide), absent : aucune ligne « Sors »", lignes([]) == []
    yield "N3 verrou passé, absent : aucune ligne « Sors »", lignes(deux, dt.datetime(2026, 11, 9, 20, 0)) == []
    yield "N3 aucun seuil dans le code : la zone verte affichée vient de la vue", \
        "zone verte jusqu'à 25" in lignes([deux[0][:7] + (25,)])[0][3]
    # instantané du 12/11 : « Sors Bonnet, Gimenez, Richard, Lefebvre, Fournier avant le match de coupe contre Stare Kotlety » calculé
    # depuis l'écran non sauvegardé (48 min, agressivité 3 pour tous) ; aucune ligne « Sors », « écran non sauvegardé » à la place
    COLS2 = COLS + ["sauvegarde_match", "ecran_par_defaut"]
    CAL2 = (CAL[0], [("2026-11-12", "coupe", "Stare Kotlety", "2026-11-12T19:15:00", "2026-11-12T19:00:00")])
    coupe = [("coupe", "2026-11-12", "Stare Kotlety", n, 48, 2, 27.0, 20) for n in ("Bonnet", "Gimenez", "Richard", "Lefebvre", "Fournier")]

    def plan12(rows):
        d = figees(**{"fatigue_avant_match": (COLS2, rows), "calendrier": CAL2})
        return auj.plan(d, {}, dt.date(2026, 11, 12), dt.datetime(2026, 11, 12, 14, 51), "", {})["actions"]
    for nom, rows in (("indicateur faux", [r + (False, False) for r in coupe]), ("indicateur absent, écran par défaut", [r + (None, True) for r in coupe])):
        acts = plan12(rows)
        yield f"N3 écran non sauvegardé ({nom}) : aucune ligne « Sors », « écran non sauvegardé » affiché", \
            not any(a[2].startswith("Sors ") for a in acts) \
            and any(a[2] == "Coupe contre Stare Kotlety (jeu. 12/11) : écran non sauvegardé, fatigue projetée non calculée" for a in acts)
    yield "N3 écran sauvegardé : ligne « Sors » gardée", any(a[2].startswith("Sors Bonnet") for a in plan12([r + (True, False) for r in coupe]))
    yield "N3 requête : lit l'indicateur de sauvegarde", "sauvegarde_match" in auj.REQUETES["fatigue_avant_match"] \
        and "ecran_par_defaut" in auj.REQUETES["fatigue_avant_match"]


def cas_amical_export():
    """Audit du 13/11, défaut 1 : un export amical (liste, tactique du match) n'est demandé que si un amical est à l'agenda
    aujourd'hui ou demain (règle d'expiration 24 h : sql/core/005_export_rule.sql, ordres 3 et 4)."""
    etat = (["ordre", "ecran", "pour_quoi", "dernier_paris", "age_h", "statut"], [
        (3, "Amicaux (liste)", "amical du jour", None, 30, "🟧 à refaire"),
        (4, "Amical : tactique du match", "saisie de l'amical", None, 30, "🟧 à refaire"),
        (13, "Personnel", "staff", None, 80, "🟧 à refaire")])

    def exports(lignes_agenda):
        d = figees(**{"gold.bv_exports_state": etat, "gold.bv_agenda": (AGENDA[0], lignes_agenda)})
        return auj.rendre(auj.plan(d, {}, JOUR, SOIR, "", {}), JOUR)
    sans = exports([])
    yield "Audit1 aucun amical à l'agenda : ni la liste ni la tactique de l'amical redemandées", \
        "Amicaux (liste)" not in sans and "Amical : tactique du match" not in sans
    yield "Audit1 les autres exports en retard restent demandés", "Personnel (80 h)" in sans
    demain = [(JOUR + dt.timedelta(days=1), "07:45", 1, "amical", "Avant 07:45 : preset sur le match contre Knight Jays")]
    avec = exports(demain)
    yield "Audit1 amical demain à l'agenda : les deux exports sont demandés", \
        "Amicaux (liste) (30 h)" in avec and "Amical : tactique du match (30 h)" in avec
    loin = [(JOUR + dt.timedelta(days=3), "07:45", 1, "amical", "Avant 07:45 : preset sur le match contre Knight Jays")]
    yield "Audit1 amical dans 3 jours : pas encore redemandé", "Amicaux (liste)" not in exports(loin)


def cas_ecran_non_sauvegarde():
    """Audit du 13/11, défaut 2 : « écran non sauvegardé » pour tout match à venir dont sauvegarde_match est faux, même sous la
    zone verte ; la ligne « Sors » ne nomme que les joueurs qui dépassent."""
    COLS = ["kind", "match_day", "opponent", "joueur", "minutes", "defense_tier", "sat_fatigue", "zone_verte",
            "sauvegarde_match", "ecran_par_defaut", "depasse"]
    CAL = (["day", "competition_kind", "opponent", "coup_envoi_paris", "verrou_paris"],
           [("2026-11-12", "coupe", "Stare Kotlety", "2026-11-12T19:15:00", "2026-11-12T19:00:00")])

    def actions(rows):
        d = figees(**{"fatigue_avant_match": (COLS, rows), "calendrier": CAL})
        return [a[2] for a in auj.plan(d, {}, dt.date(2026, 11, 12), dt.datetime(2026, 11, 12, 14, 51), "", {})["actions"]]
    ligne = lambda n, sauve, dep, fat=15.0: ("coupe", "2026-11-12", "Stare Kotlety", n, 36, 2, fat, 20, sauve, False, dep)
    msg = "Coupe contre Stare Kotlety (jeu. 12/11) : écran non sauvegardé, fatigue projetée non calculée"
    sous = actions([ligne("Bonnet", False, False), ligne("Richard", False, False)])
    yield "Audit2 sauvegarde_match faux, fatigue sous la zone verte : « écran non sauvegardé »", \
        msg in sous and not any(a.startswith("Sors ") for a in sous)
    yield "Audit2 écran sauvegardé, fatigue sous la zone verte : aucune ligne", \
        not any("Bonnet" in a or "non sauvegardé" in a for a in actions([ligne("Bonnet", True, False)]))
    mixte = actions([ligne("Bonnet", True, True, 25.0), ligne("Richard", True, False)])
    yield "Audit2 écran sauvegardé : « Sors » ne nomme que les joueurs qui dépassent", \
        any(a.startswith("Sors Bonnet avant") for a in mixte) and not any("Richard" in a for a in mixte)
    yield "Audit2 requête : lit aussi les écrans non sauvegardés sous la zone verte et la colonne depasse", \
        "sauvegarde_match is false" in auj.REQUETES["fatigue_avant_match"] and "depasse" in auj.REQUETES["fatigue_avant_match"].split("from")[0]


def cas_entrainement():
    """N2 (étape 5h) : contrôle focus attendu (fiche de l'agent) contre focus saisi, le jour de fin de cycle."""
    SAM = dt.date(2026, 11, 14)  # samedi, isodow 6
    MATIN = dt.datetime(2026, 11, 14, 10, 0)
    REGLE = (["isodow", "heure"], [(6, "23:00")])
    COLS = ["ordre", "nom", "poste", "principale", "secondaire", "export_le"]
    SAISIE = (COLS, [(1, "Albano", "PF", "rebounding", "defense", None), (2, "Baron", "PG", "passing", "defense", None),
                     (3, "Dang", "SG", "three_point", "defense", None)])
    FICHE = {"date": dt.date(2026, 11, 8), "fichier": "briefs/2026-11-08-entrainement.md",
             "joueurs": {"Albano": ("rebounding", "defense"), "Baron": ("passing", "defense"), "Dang": (None, None)}}
    AG = (AGENDA[0], [("2026-11-14", "23:00:00", 2, "entraînement",
                       "Avant dimanche 04:00 : vérifier et sauvegarder les choix d'entraînement")])

    def lignes(saisie=SAISIE, fiche=FICHE, jour=SAM, maintenant=MATIN, regle=REGLE):
        d = figees(**{"gold.bv_agenda": AG, "gold.bv_saisie_entrainement": saisie, "regle_entrainement": regle})
        return [a for a in auj.plan(d, {}, jour, maintenant, "", {"fiche_entrainement": fiche})["actions"]
                if "ntraînement" in a[2]]

    yield "N2 zéro écart, absent : aucune ligne de contrôle, la ligne d'agenda reste", \
        [a[2] for a in lignes()] == ["Avant dimanche 04:00 : vérifier et sauvegarder les choix d'entraînement"]
    ecart = (COLS, [(1, "Albano", "PF", "defense", "defense", None), (2, "Baron", "PG", "passing", "ball_handling", None),
                    (3, "Dang", "SG", "passing", "stamina", None), (4, "Ungureanu", "C", "rebounding", "passing", None)])
    l = lignes(saisie=ecart)
    yield "N2 écarts, présent : une ligne, principale et secondaire attendues, joueur hors fiche, « indifférent » ignoré", \
        len(l) == 1 and l[0][0] == dt.datetime(2026, 11, 14, 23, 0) and "corrige 3 écarts" in l[0][2] \
        and l[0][3] == "Albano : principale Rebond (saisi Défense) ; Baron : secondaire Défense (saisi Dribble) ; " \
                       "Ungureanu : absent de la fiche ; fiche du 08/11" and "Dang" not in l[0][3]
    yield "N2 autre jour que celui de la règle, absent : aucune ligne de contrôle même avec écarts", \
        not any("corrige" in a[2] for a in lignes(saisie=ecart, jour=dt.date(2026, 11, 13), maintenant=dt.datetime(2026, 11, 13, 10)))
    yield "N2 cycle passé (après 23:00), absent : aucune ligne de contrôle", \
        not any("corrige" in a[2] for a in lignes(saisie=ecart, maintenant=dt.datetime(2026, 11, 14, 23, 30)))
    yield "N2 fiche absente, présent : « il me manque la fiche de l'agent Entraînement »", \
        any("il me manque la fiche" in a[2] for a in lignes(fiche=None))
    yield "N2 règle absente, absent : aucune ligne de contrôle", \
        not any("corrige" in a[2] for a in lignes(saisie=ecart, regle=(["isodow", "heure"], [])))
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "briefs").mkdir()
        (Path(tmp) / "briefs" / "2026-11-08-entrainement.md").write_text(
            "| Joueur | Âge | Principale : gain |\n|---|---|---|\n| Baron (PG) | 17 | Passes +1 |\n\n"
            "| Poste | Joueur (âge) | Principale (valeur) | Secondaire (valeur) | Gain |\n|---|---|---|---|---|\n"
            "| PG | Baron (17) | Passes 54,6 | Défense 41,4 | +1,6 |\n| SG | Dang (30) | indifférent (3PT) | indifférent | 0 |\n"
            "| C | Bernard (18) | Rebond 63,2 | Athlétisme 53,6 | +2,2 |\n", encoding="utf-8")
        f = src.lire_fiche_entrainement(tmp, SAM)
        yield "N2 lecteur de fiche, présent : 3 joueurs, libellés traduits, « indifférent » = None", \
            f["joueurs"] == {"Baron": ("passing", "defense"), "Dang": (None, None), "Bernard": ("rebounding", "athleticism")} \
            and f["date"] == dt.date(2026, 11, 8)
        yield "N2 lecteur de fiche, absent (brief postérieur au jour) : None", \
            src.lire_fiche_entrainement(tmp, dt.date(2026, 11, 7)) is None


def cas_experiences(COLS_CAL, MIDI):
    """H7 (étape 5d) : file d'expériences amicales et décalage d'agenda ; cas présent et cas absent pour chacun."""
    with tempfile.TemporaryDirectory() as tmp:
        reg = Path(tmp)

        def exps(*lignes, jour=JOUR9, debut=None):
            """Registre du 08/11 ; `debut` remplace celui du YAML (None : pas de borne M4, cas H7 d'avant 5g)."""
            (reg / "fait-2026-11-08.md").write_text("\n".join(lignes) + "\n", encoding="utf-8")
            x = src.lire_experiences(reg, jour)
            if x is not None:
                x["debut"] = debut
                # 15/12 (règle N_MAX_A_JOUER) : mécanique de la file sans n requis (manque de `ordre`) ; la règle elle-même
                # (E1 et E5 non concluables, plus petit n requis restant) : test_experiences_deduites.cas_choix
                x["file"] = [{k: v for k, v in e.items() if k != "n_requis"} for e in x["file"]]
            return x

        AM = {"match": "Opper Cards", "date": dt.date(2026, 11, 10), "limite": dt.datetime(2026, 11, 10, 7, 45)}
        def niveau(x, joues=()):
            t = auj.test_en_cours(x, AM, joues)
            return t and (t[0]["id"], t[1], t[2])
        e1 = lambda n: ["- [08:00 UTC] Saisie de l'amical [expérience=E1:" + "ABAB"[i] + "]" for i in range(n)]
        # M3 (5g) : faits à clé distincte et réglage joué en base (gold.bv_amical_reglage), un club par amical
        CLUBS = ["Alpha", "Bravo", "Charlie", "Delta", "Echo", "Fox", "Golf", "Hotel", "India", "Juliet", "Kilo", "Lima",
                 "Mike", "Nova", "Oscar", "Papa", "Quebec", "Romeo", "Sierra", "Tango", "Ultra", "Victor", "Whisky",
                 "Xray", "Yankee", "Zulu", "Ares", "Bora", "Ceres", "Dune", "Eris", "Faro", "Gaia"]
        jour_i = lambda i: dt.date(2026, 11, 1) + dt.timedelta(days=i)  # 02/12 : une date par club, croissante (règle E5)
        def joue(i, cran=0, pq=0, t4=0, zone="Perimeter"):  # 15/12 : + agress_uniforme et zone (colonnes du compteur corrigé)
            return {"fixture_id": f"f{i}", "match_day": jour_i(i).isoformat(), "opponent": f"{CLUBS[i]} BC",
                    "agress_uniforme": True, "agress_cran": cran, "zone": zone, "primary_quarts": pq, "tir_cran4_joueurs": t4}
        def fait(i, exp, niv):
            return f"- [x] [clé={CLUBS[i]} BC {jour_i(i):%d/%m}] [expérience={exp}:{niv}]"
        e1v = lambda n: ([fait(i, "E1", "ABAB"[i]) for i in range(n)], [joue(i, cran=(2, 4)["ABAB"[i] == "B"]) for i in range(n)])
        yield "H7 E1 alternance, absent (aucun fait) : niveau A", niveau(exps()) == ("E1", "A", False)
        # 15/12 : le niveau est le premier manquant du compteur corrigé (réglage joué en base) ; une balise seule n'avance rien
        yield "15/12 balises sans réglage joué en base : n'avancent pas E1, encore niveau A", \
            [niveau(exps(*e1(n)))[1] for n in (1, 2, 3)] == ["A", "A", "A"]
        f3, j3 = e1v(3)
        f4, j4 = e1v(4)
        yield "H7 passage à E2, absent (E1 à 3 vérifiés sur 4) : encore E1", niveau(exps(*f3), j3) == ("E1", "B", False)
        # 15/12 : les 4 amicaux d'E1 joués en Perimeter servent aussi E5 niveau A (compteur corrigé) → E5 niveau B
        yield "H7 passage à E5 (5j : E5 entre E1 et E2), présent (E1 à 4 vérifiés sur 4, Perimeter joué) : E5 niveau B", \
            niveau(exps(*f4), j4) == ("E5", "B", False)
        # 02/12 (règle de l'utilisateur) : un fait d'une expérience ne compte qu'après la fin de la précédente (4e vérifié d'E1).
        # Registre réel : E5 B (BG Bangers 19/11), E5 A (Saile 28/11), E5 A (LA TreePlanter 29/11) écrits pendant E1.
        f_tot = [fait(0, "E1", "A"), fait(1, "E5", "B"), fait(2, "E1", "B"), fait(3, "E5", "A"), fait(4, "E1", "A"), fait(5, "E5", "A"),
                 fait(6, "E1", "B")]
        j_tot = [joue(i, cran=c) for i, c in enumerate((2, 2, 4, 2, 2, 2, 4))]
        # 15/12 : les balises ne comptent plus ; E1 complète (A 5, B 2), E5 a son A (Perimeter joué 7 fois) → E5 niveau B
        yield "15/12 E1 complète en base, Perimeter déjà joué : E5 niveau B, pas E2", \
            niveau(exps(*f_tot), j_tot) == ("E5", "B", False)
        yield "02/12 E5 pendant E1 : ces faits ne comptent pas (0 vérifié, 0 en attente)", \
            auj.verifier(exps(*f_tot), j_tot)["E5"] == {"verifies": 0, "attente": 0, "ecarts": []}
        f_apres = f_tot + [fait(7, "E5", "A")]
        yield "02/12 E5 après E1, présent (un fait E5 A après la fin d'E1) : 1 vérifié, niveau suivant B", \
            auj.verifier(exps(*f_apres), j_tot + [joue(7, cran=2)])["E5"]["verifies"] == 1 \
            and niveau(exps(*f_apres), j_tot + [joue(7, cran=2)]) == ("E5", "B", False)
        yield "02/12 E1 non terminée (3 vérifiés) : les faits E5 ne comptent pas, encore E1", \
            niveau(exps(*f_tot[:-1]), j_tot[:-1]) == ("E1", "B", False) and auj.verifier(exps(*f_tot[:-1]), j_tot[:-1])["E5"]["verifies"] == 0
        suite = [(i, e, n, kw) for i, (e, n, kw) in enumerate([("E5", "A", {})] * 3 + [("E2", "A", {"t4": 2})] * 3 + [("E3", "A", {"pq": 4})] * 7
                                                              + [("E4", "habituel", {})] * 16, start=4)]
        toutes = f4 + [fait(i, e, n) for i, e, n, _ in suite]
        jt = j4 + [joue(i, **kw) for i, _, _, kw in suite]
        # 15/12 : toutes complètes dans UNE version (v5 amical : 16 amicaux du 01 au 16/11, chacun servant plusieurs expériences)
        jv5 = [joue(i, cran=(2, 4, 2, 4)[i] if i < 4 else 2, zone=("Perimeter", "Middle", "Rim")[i] if i < 3 else "Perimeter",
                    pq=4 if 4 <= i < 11 else 0, t4=2 if 11 <= i < 14 else 0) for i in range(16)]
        am20 = {"match": "Opper Cards", "date": dt.date(2026, 11, 20)}
        yield "H4 toutes complètes dans la version de l'amical (compteur corrigé) : aucune expérience en cours", \
            auj.test_en_cours(exps(*toutes), am20, jv5) is None
        yield "H4 absent : 15 amicaux seulement (E4 à 15 sur 16) : E4 en cours", \
            (lambda t: t and t[0]["id"])(auj.test_en_cours(exps(), am20, jv5[:15])) == "E4"
        yield "H4 version : les mêmes 16 amicaux ne comptent pas pour un amical v6 (16/12) → E1 niveau A", \
            (lambda t: t and (t[0]["id"], t[1]))(auj.test_en_cours(exps(), {"match": "X", "date": dt.date(2026, 12, 16)}, jv5)) == ("E1", "A")
        # M3 : déclarés, vérifiés, écarts
        yield "M3 passage, absent (4 déclarés, aucun exporté) : encore E1, rien ne passe à E2", \
            niveau(exps(*f4), []) == ("E1", "A", False)
        j_ecart = j4[:3] + [joue(3, cran=0)]
        yield "M3 écart, présent (4e amical joué en cran 0 au lieu de 4) : encore E1, niveau B rejoué", \
            niveau(exps(*f4), j_ecart) == ("E1", "B", False)
        av = lambda x, j: auj.texte_avancement(x["file"][0], auj.verifier(x, j)["E1"])
        yield "M3 ligne, présent : « E1 : 1 vérifié sur 4, 1 déclaré non vérifié (match à exporter) »", \
            av(exps(*e1v(2)[0]), e1v(1)[1]) == "E1 : 1 vérifié sur 4, 1 déclaré non vérifié (match à exporter)"
        yield "M3 ligne, absent (rien déclaré) : « E1 : 0 vérifié sur 4 », sans attente ni écart", \
            av(exps(), j4) == "E1 : 0 vérifié sur 4"
        yield "M3 écart, présent : « réglage joué ≠ réglage du test (Delta BC 04/11) »", \
            av(exps(*f4), j_ecart) == "E1 : 3 vérifiés sur 4, réglage joué ≠ réglage du test (Delta BC 04/11)"
        yield "M3 écart, absent (réglages conformes) : aucun « ≠ »", "≠" not in av(exps(*f4), j4)
        yield "M3 sans clé : fait du 08/11 rattaché à l'amical joué le 08 ou le 09", \
            auj.verifier(exps(*e1(1)), [{"fixture_id": "g", "match_day": "2026-11-09", "opponent": "Garden City",
                                         "agress_cran": 2, "primary_quarts": 0, "tir_cran4_joueurs": 0}])["E1"]["verifies"] == 1
        yield "M3 un match compte une fois (deux faits sur le même amical) : 1 vérifié", \
            auj.verifier(exps(fait(0, "E1", "A"), fait(0, "E1", "A")), [joue(0, cran=2)])["E1"]["verifies"] == 1
        # M4 : amical joué avant le début du test
        d10 = dt.date(2026, 11, 10)
        yield "M4 avant le début, présent (amical du 01/11, début 10/11) : ne compte pour rien", \
            auj.verifier(exps(fait(0, "E1", "A"), debut=d10), [joue(0, cran=2)])["E1"] == {"verifies": 0, "attente": 0, "ecarts": []}
        yield "M4 avant le début, absent (sans début) : le même amical compte", \
            auj.verifier(exps(fait(0, "E1", "A")), [joue(0, cran=2)])["E1"]["verifies"] == 1
        yield "M4 YAML : début 2026-11-10", src.lire_experiences(reg, JOUR9)["debut"] == d10
        yield "M4 aucune écriture au registre : fichiers inchangés après vérification", \
            sorted(p.name for p in reg.iterdir()) == ["fait-2026-11-08.md"]
        yield "H7 fichier absent : None, plan sans ligne de test", \
            src.lire_experiences(reg, JOUR9, reg / "absent.yaml") is None and auj.test_en_cours(None, AM) is None
        yield "H7 fichier présent : E1, E5 (5j), E2 à E4 dans l'ordre", [e["id"] for e in exps()["file"]] == ["E1", "E5", "E2", "E3", "E4"]
        yield "H7 ligne « reste à » ignorée, présent : aucun fait", \
            exps("- reste à faire : saisie de l'amical [expérience=E1:A]")["faits"] == []
        yield "H7 ligne « reste à » ignorée, absent (ligne normale) : 1 fait", len(exps(*e1(1))["faits"]) == 1
        deja = exps("- [16:00 UTC] [clé=Opper Cards 10/11] Saisie de l'amical [expérience=E1:A]", jour=JOUR9)
        yield "H2 fait avec la clé du prochain amical : saisi au niveau A, n'avance pas l'expérience", \
            niveau(deja) == ("E1", "A", True)

        CAL = (COLS_CAL, [("2026-11-10", "amical", "Opper Cards", "2026-11-10T08:00:00", "2026-11-10T07:45:00")])
        donnees = figees(**{"gold.bv_agenda": (AGENDA[0], [
            ("2026-11-10", "07:45:00", 1, "amical", "Avant 07:45 : preset amical sur le match contre Opper Cards")]),
            "calendrier": CAL})
        sans_brief = auj.plan(donnees, {}, JOUR9, MIDI, "", {"experiences": exps()})
        l = [a for a in sans_brief["actions"] if "Opper" in a[2]]
        yield "H3 amical sans brief, présent : une ligne E1 niveau A, verrou 07:45 du calendrier, exports après le match", \
            len(l) == 1 and l[0][0] == dt.datetime(2026, 11, 10, 7, 45) \
            and "test E1 niveau A : agressivité 3 à l'écran (cran 2, équilibrée) sur tous les joueurs" in l[0][2] and "verrou 07:45" in l[0][3] \
            and "après le match exporte : la page du match ;" in l[0][3] and "page Équipe" not in l[0][3] + l[0][2]
        yield "H3 amical sans brief, absent (pas d'amical aujourd'hui ni demain) : aucune ligne de test", \
            not any("test E" in a[2] + a[3] for a in auj.plan(figees(**{"gold.bv_agenda": (AGENDA[0], [])}), {}, JOUR9, MIDI,
                                                                "", {"experiences": exps()})["actions"])
        tac = [{"type": "amical", "match": "Opper Cards", "date": dt.date(2026, 11, 10), "verrou": "07:30", "manche": None,
                "lieu": "domicile", "preuves": [], "fichier": "briefs/2026-11-09-tactique-amical.md", "age": 0, "vieux": False}]
        avec_brief = [a for a in auj.plan(donnees, {}, JOUR9, MIDI, "", {"experiences": exps(), "tactique": tac})["actions"]
                      if "Opper" in a[2]]
        yield "H3 amical avec brief : une seule ligne, celle du brief, qui porte le test à la place de l'agressivité", \
            len(avec_brief) == 1 and "tactique-amical" in avec_brief[0][4] \
            and "test E1 niveau A : agressivité 3 à l'écran (cran 2, équilibrée) sur tous les joueurs (remplace l'agressivité du brief pour ce match)" in avec_brief[0][3]
        yield "M3 plan, présent : la ligne du test porte l'avancement « E1 : 0 vérifié sur 4 »", \
            "E1 : 0 vérifié sur 4" in l[0][3] and "E1 : 0 vérifié sur 4" in avec_brief[0][3]
        cle_ici = "- [16:00 UTC] [clé=Opper Cards 10/11] Saisie de l'amical [expérience=E1:A]"
        l_ici = [a for a in auj.plan(donnees, {}, JOUR9, MIDI, "", {"experiences": exps(cle_ici)})["actions"] if "Opper" in a[2]]
        # 15/12 : la ligne d'état est le compteur corrigé (réglage joué en base, version) ; une balise déclarée n'y compte plus
        yield "M3 plan, saisie déclarée pour cet amical : compteur corrigé, la balise ne compte pas (15/12)", \
            "E1 : 0 vérifié sur 4 (v5 amical, réglage joué en base : A 0, B 0 ; manque A)" in l_ici[0][3] \
            and "déclaré" not in l_ici[0][3] and "après le match exporte : la page du match" in l_ici[0][3]
        yield "H4 fichier absent : plan sans ligne de test, sans plantage", \
            not any("test E" in a[2] + a[3] for a in auj.plan(donnees, {}, JOUR9, MIDI, "", {"experiences": None})["actions"])

    # H6 : règle de ligue à heure écrite recalée sur le coup d'envoi + decalage_min ; sans coup d'envoi, l'heure écrite
    REG = (["rule_id", "category", "heure", "decalage_min"], [("ligue_preview", "export", "19:30", -30),
                                                              ("ligue_preset", "ligue", "19:45", -15),
                                                              ("ligue_export", "export", "20:50", 50)])
    AG = (AGENDA[0], [("2026-11-09", "19:45:00", 1, "ligue", "Avant 19:45 : vérifier le preset de ligue contre Naked Spartans"),
                      ("2026-11-09", "19:30:00", 2, "export", "Avant 19:45 si possible : exporter la page Preview du match J4")])
    tard = (COLS_CAL, [("2026-11-09", "ligue", "Naked Spartans", "2026-11-09T20:30:00", "2026-11-09T20:15:00")])
    avec = auj.plan(figees(**{"gold.bv_agenda": AG, "calendrier": tard, "regles_agenda": REG}), {}, JOUR9, MIDI, "", {})
    sans = auj.plan(figees(**{"gold.bv_agenda": AG, "regles_agenda": REG}), {}, JOUR9, MIDI, "", {})
    def ag(d, mot):
        return next(a for a in d["actions"] if mot in a[2])
    yield "H6 décalage, présent (coup d'envoi 20:30) : preset 20:15, preview 20:00 « Avant 20:15 si possible »", \
        ag(avec, "preset")[0] == dt.datetime(2026, 11, 9, 20, 15) and ag(avec, "preset")[2].startswith("Avant 20:15") \
        and ag(avec, "Preview")[0] == dt.datetime(2026, 11, 9, 20, 0) and ag(avec, "Preview")[2].startswith("Avant 20:15 si")
    yield "H6 décalage, absent (pas de coup d'envoi) : heures écrites 19:45 et 19:30", \
        ag(sans, "preset")[0] == dt.datetime(2026, 11, 9, 19, 45) and ag(sans, "Preview")[0] == dt.datetime(2026, 11, 9, 19, 30) \
        and ag(sans, "preset")[2].startswith("Avant 19:45")


COLS_PROS = ["rapport_paris", "slot", "name", "position", "age", "tsp_min", "tsp_max"]
PROS = (COLS_PROS, [("2026-11-05T09:00:00.849", 0, "Nael Lopez", "PG", 16, 207, 367),
                    ("2026-11-05T09:00:00.849", 1, "Nathan Vidal", "PF", 16, 219, 379),
                    ("2026-11-05T09:00:00.849", 2, "Sacha Aubert", "C", 17, 244, 404)])
COTE = (["academy_score", "p_high_8_10"], [(79, 21.2)])


def cas_academie():
    """K3 (étape 5e) : une ligne par prospect du dernier rapport ; cas présent et cas absent."""
    MIDI9 = dt.datetime(2026, 11, 9, 12, 0)

    def lignes(donnees, cles=()):
        A = []
        auj.academie(donnees, {}, list(cles), MIDI9, lambda *a: A.append(a))
        return A

    # 17/11 : plus aucune dépendance à academie_valeur_high ; la taille manque : UNE ligne pour le rapport (L5)
    manque = lignes({"prospects": PROS})
    yield "L5 (remplace K3) taille inconnue : UNE ligne pour le rapport", \
        len(manque) == 1 and manque[0][2] == "Académie, rapport du 05/11 : 3 prospects ; taille inconnue" \
        and manque[0][3] == "vue à lire : gold.bv_academy_prospects (height_cm)" and manque[0][1] == 3
    un_seul = lignes({"prospects": (COLS_PROS, PROS[1][:1])})
    yield "L5 un seul prospect : « 1 prospect » au singulier", len(un_seul) == 1 and "1 prospect ; taille inconnue" in un_seul[0][2]
    yield "K3 absent : aucun rapport en base, aucune ligne", lignes({"prospects": (COLS_PROS, [])}) == [] and lignes({}) == []
    vieux = (COLS_PROS, [("2026-10-29T09:00:00", 0, "X", "PG", 16, 200, 300)])
    yield "K3 absent : rapport de plus de 7 jours, aucune ligne", lignes({"prospects": vieux, "cote_potentiel": COTE}) == []
    cle = {"nom": "Académie", "date": None, "jour": dt.date(2026, 11, 6), "fichier": "fait-2026-11-06.md"}
    yield "K3 absent : décision déclarée au registre ([clé=Académie]) après le rapport, aucune ligne", \
        lignes({"prospects": PROS, "cote_potentiel": COTE}, [cle]) == []
    ancien = dict(cle, jour=dt.date(2026, 11, 4))
    yield "K3 présent : clé Académie antérieure au rapport, la ligne reste (une seule, L5)", len(lignes({"prospects": PROS}, [ancien])) == 1
    # 02/12 (règle du 30/11, commit 4425b5b, skill basketvibe-academie 01) : un prospect du rapport déjà dans l'effectif = rapport
    # consommé ; plus aucun « signer » pour les autres (Bourdon signé, Robert et Cousin proposés à tort dans le plan du 02/12)
    signe = {"prospects": PROS, "fatigue_roster": (["name", "fatigue", "day"], [("Nathan Vidal", 10, "2026-11-08")])}
    ls = lignes(signe)
    yield "02/12 académie : prospect déjà signé → une ligne « rapport consommé », aucun autre prospect proposé", \
        len(ls) == 1 and "Nathan Vidal déjà signé" in ls[0][2] and "Lopez" not in ls[0][2] + ls[0][3] and ls[0][1] == 3
    yield from cas_academie_verdict()
    # instantané du jeudi 12/11 : rapport du 05/11 en base, nouveau rapport du jour pas encore exporté : aucune ligne d'académie
    def jeudi(donnees, cles=(), quand=dt.datetime(2026, 11, 12, 14, 51)):
        A = []
        auj.academie(donnees, {}, list(cles), quand, lambda *a: A.append(a))
        return A
    j12 = jeudi({"prospects": PROS, "cote_potentiel": COTE})
    yield "Académie jeudi 12/11 : une ligne priorité 2 « décision requise »", len(j12) == 1 and j12[0][1] == 2 \
        and j12[0][2] == "Académie, rapport du jeudi 12/11 : décision requise"
    yield "Académie jeudi sans aucun rapport en base : la ligne reste", len(jeudi({})) == 1
    yield "Académie vendredi 13/11 : aucune ligne", jeudi({"prospects": PROS}, quand=dt.datetime(2026, 11, 13, 9, 0)) == []
    yield "Académie jeudi, décision déclarée au registre du jour : aucune ligne", \
        jeudi({"prospects": PROS}, [dict(cle, jour=dt.date(2026, 11, 12))]) == []


@rentable_suppose  # 10/12 : test supposé rentable (test_test_rentable) ; ce cas teste la règle de taille
def cas_academie_verdict():
    """17/11 (règle révisée à 10:11) : ignorer = taille hors plage du poste seulement (skill basketvibe-academie 07) ;
    tester = taille correcte, test non lu ; signer = test lu High (8-10) et taille correcte. PS estimé, plus faible et meilleur
    du poste : affichés à titre d'information, ils ne décident pas. Seuils à valider."""
    MIDI9 = dt.datetime(2026, 11, 9, 12, 0)
    cols = COLS_PROS + ["ps_mid", "height_cm", "test_potentiel"]
    postes = (["position", "ps_min", "ps_max"], [("PG", 44.9, 56.6), ("PF", 47.9, 63.2), ("C", 48.3, 52.6)])

    def verdict(pos, age, ps, h, test=None, ps_poste=postes):
        A = []
        auj.academie({"prospects": (cols, [("2026-11-05T09:00:00.849", 0, "X Y", pos, age, 200, 360, ps, h, test)]),
                      "ps_poste": ps_poste}, {}, [], MIDI9, lambda *a: A.append(a))
        return A
    v = lambda *a, **k: verdict(*a, **k)[0][2].rsplit(": ", 1)[1]
    # 31/12 (Leroy) : « decent » à 3 étoiles = Solid (règle du 09/12) ; 01/01 : un Solid de l'académie ne se signe que s'il est exceptionnel
    import etat_jour
    import prospective
    poids = (["skill", "pg", "sg", "sf", "pf", "c"], [("two_point", 1, 1, 1, 1, 1)])
    br = lambda note: {"two_point": {"min": note - 5, "max": note + 5}}

    def avec_prospective(f):
        vrais = etat_jour.prospective_de, prospective.texte
        etat_jour.prospective_de, prospective.texte = lambda *a: {"garder": True}, lambda j: "prospective simulée"
        try:
            return f()
        finally:
            etat_jour.prospective_de, prospective.texte = vrais

    def tests(etoiles, note):  # note = milieu de la fourchette du test ; notre meilleur PG = 56,6
        return (["slot", "teste", "potentiel", "etoiles", "brackets"], [(0, True, "decent", etoiles, br(note))])

    def solid(etoiles, note):
        A = []
        avec_prospective(lambda: auj.academie({"prospects": (cols, [("2026-11-05T09:00:00.849", 0, "X Y", "PG", 16, 200, 360, 46.0, 180, None)]),
                                               "tests_academie": tests(etoiles, note), "ps_poste": postes, "ps_poids": poids},
                                              {}, [], MIDI9, lambda *a: A.append(a)))
        return A[0][2].rsplit(": ", 1)[1]

    def etat(note):
        return avec_prospective(lambda: etat_jour._tests_academie({
            "prospects": (["slot", "name", "position", "age", "height_cm"], [(0, "X Y", "PG", 16, 180)]),
            "tests_academie": tests("3", note), "ps_poste": postes, "ps_poids": poids})[1][0])
    yield "01/01 ligne d'état : même verdict que le plan (Solid ordinaire = ignorer)", (etat(52)["potentiel"], etat(52)["verdict"]) == ("solid", "ignorer")
    yield "01/01 Solid sous notre meilleur au poste (Leroy) : ignorer, même avec une bonne prospective", solid("3", 52) == "ignorer"
    yield "01/01 Solid déjà au niveau de notre meilleur au poste : signer", solid("3", 60) == "signer"
    yield "31/12 decent à 2 étoiles : ignorer, même avec une bonne prospective", solid("2", 60) == "ignorer"
    yield "31/12 requête des tests : les étoiles sont lues", "potential_stars" in auj.REQUETES["tests_academie"]
    yield "31/12 requête des tests : la réponse d'un test (/academy/tests) est lue, deux fois (capture et lignes)", \
        auj.REQUETES["tests_academie"].count("/academy/tests") == 2
    yield "Audit5 taille et PS corrects, test non fait : tester", v("PG", 16, 46.0, 180) == "tester"
    yield "Audit5 taille hors plage (PG 190 > 187, 16 ans) : ignorer", v("PG", 16, 50.0, 190) == "ignorer"
    yield "Audit5 17 ans : borne haute +4 (PG 190 <= 191) : tester", v("PG", 17, 50.0, 190) == "tester"
    yield "Audit5 taille sous la plage (C 195 < 200) : ignorer", v("C", 16, 50.0, 195) == "ignorer"
    yield "Audit5 PS estimé sous le plus faible du poste (44,0 < 44,9) : ne décide pas, tester", v("PG", 16, 44.0, 180) == "tester"
    # 30/11 : règle de l'utilisateur du 26/11 (« on signe surtout pour son potentiel ») — le seuil de PS de Claude du 18/11 est annulé
    yield "Règle26 test lu High, taille correcte, fourchette du test absente : signer", v("C", 16, 40.0, 205, "High") == "signer"
    P = {"position": "PG", "age": 16, "height_cm": 180}
    vp = lambda test, b, h, poste=(44.9, 56.6): auj.verdict_prospect(dict(P, test_potentiel=test, ps_test_bas=b, ps_test_haut=h), poste)[0]
    yield "Règle26 High, PS du test sous la rotation : signer quand même", vp("High", 44.0, 60.0) == "signer"
    yield "Règle26 High, haut sous le meilleur − 5 : signer quand même", vp("High", 46.0, 51.5) == "signer"
    yield "Roussel PG high 41,95–51,95 contre Boyer 48,7 : signer (règle du 26/11)", vp("High", 41.95, 51.95, (48.7, 56.6)) == "signer"
    yield "04/12 decent (2 étoiles) : ignorer (règle de l'utilisateur, remplace le « à juger » du 26/11 pour Decent)", vp("Decent", 40.0, 50.0) == "ignorer"
    yield "Règle26 low : ignorer", vp("Low", 40.0, 50.0) == "ignorer"
    yield "requête ps_poste : rotation seulement (minutes en ligue > 0 sur 4 matchs)", \
        "league_min_last4 > 0" in auj.REQUETES["ps_poste"] and "bv_sell_candidates" in auj.REQUETES["ps_poste"]
    yield "04/12 Decent aux bonnes compétences : ignorer aussi ; Solid reste à juger", vp("Decent", 50.0, 60.0) == "ignorer" and vp("Solid", 50.0, 60.0) == "à juger"
    yield "Règle26 High, poste absent de l'effectif : signer", vp("High", 50.0, 60.0, None) == "signer"
    poids = [{"skill": s, "pg": w} for s, w in (("two_point", .15), ("three_point", .15), ("passing", .15), ("ball_handling", .15),
                                                  ("defense", .15), ("rebounding", .05), ("athleticism", .1), ("stamina", .1))]
    br = {s: {"min": 40, "max": 60} for s in ("two_point", "three_point", "passing", "ball_handling", "defense", "rebounding",
                                              "athleticism", "stamina")}
    yield "Seuil18 fourchette de PS du test = somme pondérée des bornes (40-60 partout → 40,0-60,0)", \
        auj.ps_fourchette_test(br, "PG", poids) == (40.0, 60.0)
    yield "Seuil18 fourchette illisible (compétence manquante) : None", auj.ps_fourchette_test({"defense": {"min": 1, "max": 2}}, "PG", poids) is None
    yield "Seuil18 clé academie_signature du yaml : potentiel high, marge haute 5", \
        auj.seuil_signature() == {"potentiel": "high", "marge_haute": 5.0}
    yield "Seuil18 requêtes : brackets du test et poids PS", "refined_skill_brackets" in auj.REQUETES["tests_academie"] \
        and "brackets" in auj.REQUETES["tests_academie"] and "bv_ps_weight" in auj.REQUETES.get("ps_poids", "")
    yield "Audit5 test lu Decent, taille correcte : hors règle de signature, pas signer", v("C", 16, 53.0, 205, "Decent") != "signer"
    yield "Audit5 test High mais taille hors plage : ignorer", v("C", 16, 53.0, 190, "High") == "ignorer"
    yield "Audit5 sans résultat de test lisible : jamais signer (même PS >= meilleur)", v("C", 16, 60.0, 205) == "tester"
    d = verdict("PG", 16, 46.0, 180)[0][3]
    yield "Audit5 détail : PS estimé, plage de taille, plus faible, meilleur, test", \
        "PS estimé 46,0" in d and "taille 180 cm (plage du poste 172-187)" in d and "plus faible 44,9" in d \
        and "meilleur 56,6" in d and "test : non lu" in d and "seuils à valider" in d and "information" in d
    yield "Audit5 détail avec résultat de test lu", "test : high" in verdict("C", 16, 53.0, 205, "High")[0][3]
    sans_effectif = verdict("PG", 16, 46.0, 180, ps_poste=(["position", "ps_min", "ps_max"], []))
    yield "Audit5 effectif absent : le verdict est rendu (le PS du poste est une information), poste « — »", \
        len(sans_effectif) == 1 and sans_effectif[0][2].endswith(": tester") and "plus faible —, meilleur —" in sans_effectif[0][3]
    src_code = Path(auj.__file__).read_text(encoding="utf-8")
    yield "Audit5 plus aucune dépendance à academie_valeur_high ni au seuil de profondeur", \
        "academie_valeur_high" not in src_code and "SEUIL_PROFONDEUR_SIGNER" not in src_code \
        and "valeurs_academie" not in auj.REQUETES and "ps_poste" in auj.REQUETES and "height_cm" in auj.REQUETES["prospects"]


COLS_REMP = ["name", "best_slot", "fit_best", "replacement_name", "replacement_fit", "gap", "weekly_salary",
             "on_transfer_list", "available", "available_players"]
# Extrait de gold.bv_sell_replacement du 2026-11-09 16:25 Paris (4 lignes sur 14)
REMP = [("Maël Bernard", "PF", 47.8, "Anselmo Albano", 47.8, 0.0, 17303, False, True, 14),
        ("Catalin Ungureanu", "C", 48.5, "Maël Bernard", 47.8, 0.7, 19030, False, True, 14),
        ("Sacha Leclerc", "SG", 42.3, "Nolan Baron", 41.1, 1.2, 13767, False, True, 14),
        ("Léo Lefebvre", "PF", 63.1, "Hadrien Gimenez", 58.8, 4.3, 31803, False, True, 14)]
TOL = (["value"], [(1.0,)])


def cas_vente():
    """L3 (étape 5f) : ligne « Vendre X » ; cas présent et cas absent."""
    def lignes(remp, tol=TOL):
        A = []
        auj.vendre_remplacable({"gold.bv_sell_replacement": (COLS_REMP, remp), "tolerance_vente": tol}, lambda *a: A.append(a))
        return A

    un = lignes(REMP)
    yield "L3 présent : une seule ligne, le plus gros salaire sous la tolérance (Ungureanu 19 030, écart 0,7)", \
        len(un) == 1 and un[0][2] == ("Vendre Catalin Ungureanu : économie 19 030 par semaine, remplaçant Maël Bernard "
                                      "au poste C, écart 0,7") and un[0][4] == "gold.bv_sell_replacement"
    yield "L3 présent : la tolérance vient de la base (2,0 → Lefebvre exclu à 4,3, Ungureanu reste)", \
        lignes(REMP, (["value"], [(2.0,)]))[0][2].startswith("Vendre Catalin Ungureanu")
    yield "L3 absent : aucun écart sous la tolérance, aucune ligne", lignes(REMP[2:]) == []
    yield "L3 absent : tolérance absente de core.game_params, aucune ligne", lignes(REMP, (["value"], [])) == [] \
        and (lambda A: (auj.vendre_remplacable({"gold.bv_sell_replacement": (COLS_REMP, REMP)}, lambda *a: A.append(a)), A)[1])([]) == []
    neuf = [r[:9] + (9,) for r in REMP]
    yield "L3 absent : 9 disponibles, 8 après la vente, aucune ligne", lignes(neuf) == []
    dix = [r[:9] + (10,) for r in REMP]
    yield "L3 présent : 10 disponibles, 9 après la vente, la ligne sort", len(lignes(dix)) == 1
    en_vente = [REMP[0], REMP[1][:7] + (True, False, 14)]
    yield "L3 joueur déjà en vente exclu : Bernard (17 303) à la place d'Ungureanu", \
        lignes(en_vente)[0][2].startswith("Vendre Maël Bernard : économie 17 303")
    # 17/11 (règle 6) : vente de gros montant contrôlée par la police du jour ; « ne pas vendre X » retire la ligne
    def avec_police(texte, remp=REMP[:1]):
        A = []
        auj.vendre_remplacable({"gold.bv_sell_replacement": (COLS_REMP, remp), "tolerance_vente": TOL}, lambda *a: A.append(a), texte)
        return A
    yield "Audit4 police du jour absente : la ligne reste", len(avec_police("")) == 1
    yield "Audit4 police du jour « ne pas vendre Maël Bernard » : ligne retirée", \
        avec_police("- Décision : ne pas vendre Maël Bernard ; si vente, minimum 525 000") == []
    yield "Audit4 la police d'un autre joueur ne retire pas la ligne", len(avec_police("- Décision : ne pas vendre Léo Lefebvre")) == 1
    with tempfile.TemporaryDirectory() as tmp:
        yield "Audit4 lire_police : fichier absent = texte vide", src.lire_police(tmp, JOUR) == ""
        (Path(tmp) / f"police-{JOUR.isoformat()}.md").write_text("- Décision : Ne pas vendre Maël Bernard", encoding="utf-8")
        yield "Audit4 lire_police : texte du jour, en minuscules", src.lire_police(tmp, JOUR) == "- décision : ne pas vendre maël bernard"
        yield "Audit4 la police lue retire la ligne", avec_police(src.lire_police(tmp, JOUR)) == []
    yield "L3 absent : dernier du poste (aucun remplaçant, écart nul), aucune ligne", \
        lignes([("X", "C", 30.0, None, None, None, 10000, False, True, 14)]) == []
    yield from cas_regle6_generale()


@regle_validee  # 10/12 : la règle de vente est suspendue (test_ventes_a_valider) ; ce cas teste son comportement une fois validée
def cas_regle6_generale():
    """17/11, règle 6 générale : une ligne « Vendre » ou « Enchère » dont le prix attendu dépasse SEUIL_GROS_MONTANT (250 000)
    n'apparaît que si police-<jour>.md couvre le joueur ; sinon « police d'abord » et aucune action."""
    baron = ("Nolan Baron", "PG", 44.7, "Jonathan Durand", 44.1, 0.6, 16691, False, True, 12)
    cases = lambda med, n=78: (["ps_band", "age_band", "n", "median"], [(40, "≤21", n, med)])
    vendre = (["name", "age", "ps"], [("Nolan Baron", 17, 44.9)])

    def ligne(police="", med=294999, **plus):
        A = []
        d = {"gold.bv_sell_replacement": (COLS_REMP, [baron]), "tolerance_vente": TOL, "vendre": vendre, "prix_cases": cases(med)}
        d.update(plus)
        auj.vendre_remplacable(d, lambda *a: A.append(a), police)
        return A
    sans = ligne()
    # 09/12, règle de l'utilisateur (docs/regles-utilisateur.md, vente « remplaçable ») : remplace « ni économie ni remplaçant » ;
    # la ligne reste « police d'abord » en tête, sans prix de vente, et dit le remplaçant, l'écart et l'économie par semaine
    yield "Règle6 vente > 250 000 sans police : « police d'abord » en tête, aucun prix de vente ; remplaçant et économie dits (09/12)", \
        len(sans) == 1 and sans[0][2].startswith("Vendre Nolan Baron : police d'abord : python pipelines/dossier.py basketvibe vente ; ") \
        and "remplaçant " in sans[0][2] and "économie " in sans[0][2] and "par semaine" in sans[0][2] \
        and not any(m in sans[0][2] + sans[0][3] for m in ("mise en vente", "prix attendu", "294 999"))
    yield "Règle6 la police couvre le joueur (sans « ne pas vendre ») : la ligne normale", \
        ligne("- décision : vendre nolan baron")[0][2].startswith("Vendre Nolan Baron : économie 16 691")
    yield "Règle6 la police couvre un autre joueur : toujours « police d'abord »", \
        "police d'abord" in ligne("- décision : vendre léo lefebvre")[0][2]
    yield "Règle6 prix attendu sous 250 000 : ligne normale sans police", ligne(med=200000)[0][2].startswith("Vendre Nolan Baron : économie")
    yield "Règle6 prix attendu pile 250 000 : pas au-dessus du seuil", ligne(med=250000)[0][2].startswith("Vendre Nolan Baron : économie")
    yield "Règle6 case peu fiable (n < 5) : prix inconnu, ligne normale", \
        ligne(**{"prix_cases": cases(294999, n=3)})[0][2].startswith("Vendre Nolan Baron : économie")
    yield "Règle6 « ne pas vendre » : toujours retirée", ligne("- décision : ne pas vendre nolan baron") == []
    # enchère décidée (cibles) : maximum > 250 000
    cible = {"nom": "Yuma Fujita", "poste": "C", "max": 300000, "police": True, "dossier": True, "fin": None}
    t = lambda police: [a[2] for a in auj.plan(figees(), {}, JOUR, SOIR, "", {"cibles": [cible], "police": police})["actions"] if "Fujita" in a[2]]
    yield "Règle6 enchère > 250 000 sans police sur ce joueur : « police d'abord », pas de maximum", \
        t("") == ["Enchère sur Yuma Fujita (C) : police d'abord : python pipelines/dossier.py basketvibe achat"]
    yield "Règle6 enchère > 250 000 couverte par la police : maximum affiché", \
        any("maximum 300 000" in x for x in t("- décision : acheter yuma fujita"))
    # tableau « Qui vendre » du bloc 4 : plus de « vendable » pour un joueur que la police interdit ou que personne n'a contrôlé
    lig = ["Maël Bernard"]
    row = {"player_id": "b", "name": "Maël Bernard", "position": "C", "age": 18, "ps": 48.3, "salary": 17303, "best_slot": "C",
           "rank_in_slot": 5, "league_min_last4": 6.0, "on_transfer_list": False, "replacement_name": "Anselmo Albano", "gap": 0.4,
           "available": True, "available_players": 12}
    cols = list(row)
    donnees = {"vendre": (cols, [tuple(row.values())]), "gold.bv_sell_replacement": (cols, [tuple(row.values())]),
               "prix_cases": (["ps_band", "age_band", "n", "median", "p25", "p75", "last_sale"], [(45, "≤21", 47, 795000, 525000, 1568897, "2026-11-13")])}
    tab = lambda police: "\n".join(qfb.bloc_4(donnees, {}, 300000, 1.0, (), police))
    rangee = lambda police: next(l for l in tab(police).splitlines() if l.startswith("| Maël Bernard"))
    yield "Règle6 tableau Qui vendre : Bernard « ne pas vendre » après la police, plus « vendable »", \
        rangee("- décision : ne pas vendre maël bernard").endswith("| ne pas vendre (police du jour) |")
    yield "Règle6 tableau Qui vendre : > 250 000 sans police : « police d'abord », jamais « vendable »", \
        rangee("").endswith("| police d'abord (prix attendu au-dessus de 250 000) |")


def cas_boucle():
    """K4 (étape 5e) : ligne de compte de la boucle d'apprentissage ; cas présent et cas absent."""
    def lignes(n, proposees, refs):
        A = []
        d = {"a_evaluer": (["n"], [(n,)]), "decisions_proposees": (["id", "status", "game"], [(i, "proposed", "basketvibe") for i in proposees])}
        auj.boucle(d, refs, lambda *a: A.append(a))
        return A

    ref = lambda i: {"id": i, "fichier": "fait-2026-11-09.md", "ligne": 1}
    deux = lignes(2, [1076], [ref(1076)])
    yield "K4 présent : « 2 décisions à mesurer, 1 fait à relier »", \
        len(deux) == 1 and deux[0][2] == "Boucle d'apprentissage : 2 décisions à mesurer, 1 fait à relier"
    yield "K4 présent : fait seul (décision « proposed » citée au registre), 0 à mesurer", \
        lignes(0, [1076], [ref(1076)])[0][2] == "Boucle d'apprentissage : 0 décision à mesurer, 1 fait à relier"
    yield "K4 absent : n = 0 et aucun fait, aucune ligne", lignes(0, [], []) == []
    yield "K4 absent : identifiant du registre déjà done (pas « proposed »), aucune ligne", lignes(0, [], [ref(1070)]) == []
    yield "K4 absent : sources illisibles, aucune ligne", (lambda A: (auj.boucle({}, None, lambda *a: A.append(a)), A)[1])([]) == []
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "fait-2026-11-09.md").write_text("- [x] saisie [décision=1076]\n- reste à faire [décision=1077]\n", encoding="utf-8")
        refs = auj.lire_refs_decisions(tmp, JOUR9)
    yield "K4 registre lu : [décision=1076] pris, ligne « reste à » ignorée", [r["id"] for r in refs] == [1076]


def cas_marche_5i():
    """5i (X2, X3, X4, X6, X8) : Marché ancien, joueur de besoin, deux plafonds ; chaque cas présent et absent."""
    cb = ["name", "position", "ps", "price_now", "ref_n", "ref_reliable", "bid_ceiling_resale", "resale_margin_p25", "ends_paris"]
    cc = ["name", "position", "ps", "would_rank_in_slot", "enters_top8", "current_price", "price_now", "ends_paris", "ref_median"]
    vieux = (["ordre", "ecran", "pour_quoi", "dernier_paris", "age_h", "statut"],
             [(8, "Marché (enchères)", "cibles", "2026-11-05T13:00:00", 30, "🟧 à refaire")])
    mince = (["position", "depth", "ps_avg", "ps_max"], [("PG", 2, 49.4, 56.2), ("SG", 4, 46.4, 51.6)])

    def plan5i(bargains, candidates, etat=None):
        d = figees(**{"gold.bv_agenda": (AGENDA[0], []), "gold.bv_daily_alerts": (["priority", "category", "alert"], []),
                      "gold.bv_exports_state": etat or vieux, "gold.bv_position_summary": mince,
                      "gold.bv_market_bargains": (cb, bargains), "gold.bv_market_candidates": (cc, candidates)})
        return auj.plan(d, {}, JOUR, SOIR, "", {})

    # X2 : 3 affaires ouvertes (+ 1 au-delà de 3, 1 finie, 1 référence non fiable) sur une page de 30 h
    affaires = [("Martin", "PG", 57.0, 80000, 9, True, 120000, 40000, "2026-11-06T22:00:00"),
                ("Durand", "SG", 50.0, 10000, 9, True, 60000, 50000, "2026-11-07T09:00:00"),
                ("Perrin", "C", 52.0, 5000, 9, True, 50000, 45000, "2026-11-07T10:00:00"),
                ("Quatre", "C", 51.0, 5000, 9, True, 40000, 35000, "2026-11-07T11:00:00"),
                ("Fini", "PG", 55.0, 1000, 9, True, 90000, 89000, "2026-11-06T08:00:00"),
                ("Fragile", "SF", 50.0, 1000, 2, False, 90000, 89000, "2026-11-07T08:00:00")]
    p = plan5i(affaires, [])
    lig = [a for a in p["actions"] if a[2].startswith("Enchère maximale")]
    martin = next((a for a in lig if "Martin" in a[2]), None)
    # 09/12 (règle « Un seul calcul du prix d'achat, lu partout », docs/regles-utilisateur.md, 2026-12-09) : remplace X2 (3 affaires de gold.bv_market_bargains au plus, plafond de revente du 12/11) ; Marché de 30 h :
    # les décisions d'achat sont « inconnu » (17/11 : périmé = inconnu), aucune affaire nommée
    yield "X2 (09/12) : aucune ligne d'affaire de gold.bv_market_bargains", lig == []
    yield "X2 (09/12) : Marché de 30 h = achats inconnus dits dans Garder", \
        any(g.startswith("transferts : inconnu : export de 30 h, à refaire") for g in p["garder"])
    # X3 : joueur de besoin au poste PG (note ≥ 57,2), capacité 279 666 (capacite_invest, aucune enchère ouverte)
    cands = [("Dupuis", "PG", 58.0, 1, True, 100000, 100000, "2026-11-06T21:00:00", 150000),
             ("Borne", "PG", 58.5, 1, True, 200000, 200000, "2026-11-07T10:00:00", 400000),
             ("Cher", "PG", 59.0, 1, True, 300000, 300000, "2026-11-07T10:00:00", 250000),
             ("Bas", "PG", 56.0, 2, True, 1000, 1000, "2026-11-07T10:00:00", 5000),
             ("Ailier", "SF", 60.0, 1, True, 1000, 1000, "2026-11-07T10:00:00", 5000),
             ("Tard", "PG", 60.0, 1, True, 1000, 1000, "2026-11-06T08:00:00", 5000)]
    # 09/12, règle de l'utilisateur « Un seul moteur pour les transferts » (docs/regles-utilisateur.md) : remplace les contrôles X3
    # (« Acheter un PG de note ≥ 57,2 : Dupuis … plafond de besoin 150 000 », médiane non bornée par la capacité, du 02/12) ;
    # les achats viennent seulement de lignes_transferts_du_jour, le poste mince est une info sans joueur ni prix.
    p3 = plan5i([], cands)
    yield "X3 (09/12) : aucune annonce de besoin nommée, aucun « Acheter un », aucun « plafond de besoin »", \
        not any(a[2].startswith("Acheter un") or any(n in a[2] for n, *_ in cands) or "plafond de besoin" in a[2] + a[3]
                for a in p3["actions"])
    yield "X3 (09/12) : le poste mince reste dit, en info, sans joueur ni prix", \
        any(i.startswith("Poste PG mince") and not any(n in i for n, *_ in cands) for i in p3["infos"])
    frais = (vieux[0], [(8, "Marché (enchères)", "cibles", "2026-11-06T13:00:00", 6, "🟩 à jour")])
    pa = plan5i([], [], frais)
    yield "X3 (09/12) : aucune annonce, Marché à jour : pas de ligne « Acheter un PG », info du poste mince", \
        not any(a[2].startswith("Acheter un PG") for a in pa["actions"]) and any(i.startswith("Poste PG mince") for i in pa["infos"])
    # R4 : Marché périmé (règle de gold.bv_exports_state) : « Acheter un X : aucune annonce » devient la demande d'export du Marché
    pp = plan5i([], [])
    yield "R4 Marché périmé, aucune annonce : plus de ligne « Acheter un PG », l'export du Marché est demandé", \
        not any(a[2].startswith("Acheter un PG") for a in pp["actions"]) and "Marché (enchères) (30 h)" in pp["exports"]
    pj = plan5i([], [], (vieux[0], [(8, "Marché (enchères)", "cibles", None, None, "🟥 jamais")]))
    yield "R4 Marché jamais exporté, aucune annonce : même demande", not any(a[2].startswith("Acheter un PG") for a in pj["actions"]) \
        and "Marché (enchères) (jamais exporté)" in pj["exports"]
    yield "R4 (09/12) Marché périmé, des annonces au poste : toujours aucune ligne « Acheter un PG » nommée", not any(
        a[2].startswith("Acheter un PG") or "Dupuis" in a[2] for a in plan5i([], [("Dupuis", "PG", 58.0, 1, True, 100000, 100000, "2026-11-06T21:00:00", 150000)])["actions"])
    # X4 et X8
    yield "X4 chaque ligne d'enchère dit « fenêtre de mise non mesurée »", all("fenêtre de mise non mesurée : mise près de la fin ; ne dépasse pas le plafond" in a[3]
                                                                            for a in p3["actions"] + p["actions"] if a[2].startswith("Enchère maximale"))
    # 09/12 (règle « Un seul calcul du prix d'achat, lu partout », docs/regles-utilisateur.md, 2026-12-09) : remplace X8 (affaire de gold.bv_market_bargains) ; aucun « plafond de besoin » ni affaire nommée
    yield "X8 (09/12) : ni affaire ni « plafond de besoin »", martin is None \
        and not any("plafond de besoin" in a[2] + a[3] for a in p["actions"])
    # X6 : 8 lignes au plus, les enchères qui finissent aujourd'hui passent en tête
    p6 = plan5i(affaires, cands)
    p6["actions"] += [(dt.datetime(2026, 11, 6, 20, i), 2, f"action {i}", "", "") for i in range(7)]
    t6 = auj.rendre(p6, JOUR)
    # 09/12 (règle « Un seul calcul du prix d'achat, lu partout », docs/regles-utilisateur.md, 2026-12-09) : Martin venait de gold.bv_market_bargains, il n'est plus une action
    yield "X6 8 lignes au plus ; ni Martin (affaire) ni Dupuis (besoin) nommés (09/12)", \
        len(t6.splitlines()) <= 8 and "Martin" not in t6 and "Dupuis" not in t6


def cas_composition_5j():
    """5j (Y2, Y3) : lignes de composition d'après les aperçus en base ; cas présent et cas absent."""
    cols = ["fixture_id", "competition_kind", "round_no", "day", "opponent", "capture_paris", "adverse"]
    cal = (["day", "competition_kind", "opponent", "coup_envoi_paris", "verrou_paris"], [
        ("2026-11-09", "ligue", "Naked Spartans", "2026-11-09T20:00:00", "2026-11-09T19:45:00"),
        ("2026-11-10", "ligue", "BC KIT", "2026-11-10T20:00:00", "2026-11-10T19:45:00")])
    matin = dt.datetime(2026, 11, 9, 10, 0)
    brief = lambda jour_b: {"type": "ligue", "match": "Naked Spartans", "manche": "J4", "lieu": "domicile", "date": JOUR9, "verrou": "19:45",
                            "preuves": [], "fichier": f"briefs/{jour_b}-tactique.md", "age": 1, "vieux": False}

    def lignes(rows, S=None, maintenant=matin):
        d = figees(**{"gold.bv_agenda": (AGENDA[0], []), "calendrier": cal, "apercus_matchs": (cols, rows)})
        return auj.plan(d, {}, JOUR9, maintenant, "", S or {})

    def spart(capture, adverse="A,B,C", jour="2026-11-09", adv="Naked Spartans", rang=4):
        return ("f1", "ligue", rang, jour, adv, capture, adverse)

    def a(p, mot):
        return [x for x in p["actions"] if mot in x[2] or mot in x[3]]

    # Y2 : aperçu en base et aucun brief plus récent
    p = lignes([spart("2026-11-08T11:31:58")])
    y2 = a(p, "génère la fiche (aperçu du 08/11 en base) : python -I pipelines/fiche_ligue_basketvibe.py 2026-11-09 naked-spartans-09-11")
    yield "Y2 présent : « Composition J4 contre Naked Spartans : génère la fiche (aperçu du 08/11 en base) : python -I pipelines/fiche_ligue_basketvibe.py … », limite = verrou 19:45", \
        len(y2) == 1 and y2[0][2].startswith("Composition J4 contre Naked Spartans") and y2[0][0] == dt.datetime(2026, 11, 9, 19, 45)
    yield "Y2 présent : le plan rendu reste à 8 lignes au plus", len(auj.rendre(p, JOUR9).splitlines()) <= 8
    p2 = lignes([spart("2026-11-08T11:31:58")], {"tactique": [brief("2026-11-08")]})
    yield "Y2 présent : brief du jour de l'aperçu = « Saisis la composition : python -I pipelines/composition.py » dans la ligne du match, pas de relance", \
        not a(p2, "génère la fiche (aperçu") and len(a(p2, "Saisis la composition : python -I pipelines/composition.py \"Naked Spartans\"")) == 1
    p3 = lignes([spart("2026-11-08T11:31:58")], {"tactique": [brief("2026-11-07")]})
    yield "Y2 présent : brief plus ancien que l'aperçu = relance, pas de saisie proposée", \
        len(a(p3, "génère la fiche (aperçu")) == 1 and not a(p3, "Saisis la composition")
    yield "Y2 absent : aperçu absent (aucune capture), aucune ligne de composition", \
        not a(lignes([spart(None)]), "Composition") and not a(lignes([]), "Composition")
    yield "Y2 absent : verrou passé, aucune ligne", not a(lignes([spart("2026-11-08T11:31:58")], maintenant=dt.datetime(2026, 11, 9, 20, 30)), "Composition")
    # Y3 : rappel J-1
    ancien = lignes([spart("2026-11-08T08:00:00")])
    yield "Y3 présent : verrou dans moins de 24 h et aperçu de plus de 24 h = pas de « Réexporte » (01/01)", \
        not a(ancien, "Réexporte l'aperçu")
    yield "Y3 absent : aperçu de 8 h", not a(lignes([spart("2026-11-09T02:00:00")]), "Réexporte l'aperçu")
    yield "Y3 absent : verrou à plus de 24 h (BC KIT le 10/11 19:45)", not a(lignes([spart("2026-11-06T08:00:00", jour="2026-11-10", adv="BC KIT", rang=5)]), "Réexporte l'aperçu")
    deux = lignes([spart("2026-11-08T08:00:00", "A,B,C"), spart("2026-11-09T02:00:00", "A,B,D")])
    ch = a(deux, "composition adverse changée : régénère la fiche : python -I pipelines/fiche_ligue_basketvibe.py")
    yield "Y3 présent : deux aperçus qui diffèrent = « composition adverse changée », entrés D, sortis C", \
        len(ch) == 1 and "entrés : D" in ch[0][3] and "sortis : C" in ch[0][3] and not a(deux, "génère la fiche (aperçu")
    yield "Y3 absent : deux aperçus identiques", not a(lignes([spart("2026-11-08T08:00:00"), spart("2026-11-09T02:00:00")]), "composition adverse changée")
    yield "Y3 absent : un brief daté de la dernière capture en tient compte", \
        not a(lignes([spart("2026-11-08T08:00:00", "A,B,C"), spart("2026-11-09T02:00:00", "A,B,D")], {"tactique": [brief("2026-11-09")]}), "composition adverse changée")
    yield "Y5 plan complet avec composition et rappel : 8 lignes au plus", len(auj.rendre(deux, JOUR9).splitlines()) <= 8


def cas_experience_e5():
    """5j, Y4 : E5 « zone défensive » dans le vrai fichier des expériences, entre E1 et E2 ; E1 écrit ses constantes."""
    exps = src.lire_experiences(ESSAI, JOUR)
    ids = [e["id"] for e in exps["file"]]
    e1, e5 = exps["file"][0], next((e for e in exps["file"] if e["id"] == "E5"), None)
    yield "Y4 présent : E5 placée après E1 et avant E2", ids[:3] == ["E1", "E5", "E2"]
    yield "Y4 présent : E5 alterne Perimeter, Middle, Rim, une zone par niveau, focus 3 constant", e5 is not None \
        and e5["zone"] == {"A": "Perimeter", "B": "Middle", "C": "Rim"} and e5["ordre"] == ["A", "B", "C"] and e5["constants"] == {"focus": 3}
    yield "Y4 présent : E1 écrit zone Perimeter et focus 3 comme constantes", e1["constants"] == {"zone": "Perimeter", "focus": 3}
    termine = {"file": [{**e1, "amicaux_vises": 0}] + exps["file"][1:], "faits": [], "debut": None}
    am = {"match": "Opper Cards", "date": dt.date(2026, 11, 10), "limite": dt.datetime(2026, 11, 10, 7, 45)}
    t = auj.test_en_cours(termine, am, [])
    # 15/12 (règle N_MAX_A_JOUER) : E5 (n requis > 1 000) n'est plus jamais proposée ; 28/12 : E3 est jouée par nos réglages de ligue → E2
    yield "Y4 présent (15/12) : E1 terminée, E5 non concluable par amicaux → test E2 niveau A, pas E5", \
        t is not None and (t[0]["id"], t[1]) == ("E2", "A")
    yield "Y4 texte du niveau A de E5 inchangé", \
        auj.texte_test(e5, "A") == "test E5 niveau A : zone Perimeter (1) sur les adversaires"
    yield "Y4 absent : aucune expérience ne teste le focus défensif par joueur adverse", \
        not any("joueur adverse" in e["reglage"] or "focus défensif" in e["reglage"] for e in exps["file"])
    yield "Y4 absent : fichier d'expériences illisible, aucune expérience (H4)", src.lire_experiences(ESSAI, JOUR, ESSAI / "absent.yaml") is None


def cas_t7():
    """5n T7 : sortie du script = blocs 0 à 10, puis séparateur et consignes ; l'instantané n'a ni séparateur ni consigne."""
    res = {"actions": [(None, 1, "Composition J5 contre Naked Spartans : lance l'agent tactique (aperçu du 10/11 en base)", "", "s")],
           "exports": [], "garder": [], "infos": [], "capacite": None}
    jour, maint = dt.date(2026, 11, 10), dt.datetime(2026, 11, 10, 15, 50)
    import fraicheur  # 30/11 : porte ouverte ici (exports frais) ; la porte fermée est testée dans test_fraicheur.py
    porte_fermee, _ = auj.rendre_jour(res, {}, {}, jour, maint, {}, etudes=[], base=ESSAI)  # vue des exports absente = jamais exporté
    # porte transferts et entraînement fermée, porte tactique ouverte (aucun match en base) : l'agent tactique garde sa consigne
    yield "T7 porte fermée (30/11) : le plan commence par l'Étape 0, puis seulement les consignes des portes ouvertes", \
        porte_fermee.startswith("## Étape 0 : exports à faire avant tout") and "Bloc 4" not in porte_fermee \
        and "lance l'agent tactique" in porte_fermee.partition(auj.SEPARATEUR)[2]
    verifier, fraicheur.verifier = fraicheur.verifier, lambda donnees, maintenant: []
    try:
        affichage, instantane = auj.rendre_jour(res, {}, {}, jour, maint, {}, etudes=[], base=ESSAI)
        aff2, inst2 = auj.rendre_jour(dict(res, actions=[(None, 1, "Export : page Effectif", "", "s")]), {}, {}, jour, maint, {},
                                      etudes=[], base=ESSAI)
    finally:
        fraicheur.verifier = verifier
    avant, _, apres = affichage.partition(auj.SEPARATEUR)
    yield "T7 sortie : la section d'état et les blocs 2, 4 à 9 sont avant le séparateur, sans bloc 0, 1, 3 ni 10 (18/11)", "## Aujourd'hui — état par événement" in avant and all(f"## Bloc {n} — " in avant for n in (2, 4, 5, 6, 7, 8, 9)) and not any(f"## Bloc {n} — " in avant for n in (0, 1, 3, 10))
    yield "T7 sortie : le séparateur est exact", auj.SEPARATEUR == "--- session (à exécuter, ne pas afficher) ---" and affichage.count(auj.SEPARATEUR) == 1
    yield "T7 sortie : la consigne de l'agent tactique est après le séparateur, jamais avant", "lance l'agent tactique" in apres and "lance l'agent tactique" not in avant
    yield "T7 instantané : le rendu sans séparateur ni consigne", auj.SEPARATEUR not in instantane and "lance l'agent tactique" not in instantane \
        and instantane.strip() == avant.strip()
    yield "T7 sortie : sans consigne, pas de séparateur", auj.SEPARATEUR not in aff2 and aff2.strip() == inst2.strip()
    source = Path(auj.__file__).read_text(encoding="utf-8")
    yield "T7 main : imprime le rendu en blocs (rendre_jour), plus rendre/plier", "rendre_jour(" in source.split("def main")[1] and "plier(rendre(" not in source


def cas_reserve():
    """02/12 (règle de l'utilisateur) : réserve passée de 2 à 1 semaine de charges ; le plan affiche la nouvelle capacité et
    l'ancienne (avec 2 semaines) du 02/12 au 08/12, sans le mot « réserve » (PB8)."""
    j, h = dt.date(2026, 12, 2), dt.datetime(2026, 12, 2, 10, 0)
    d = figees(**{"gold.finance_health": (["capacite_invest", "charges_periode", "reserve_periodes"], [(1401243, 408430, 1)])})
    t = auj.rendre(auj.plan(d, {}, j, h, "", {}), j)
    yield "02/12 capacité 1 semaine affichée avec l'ancienne (2 semaines)", \
        "capacité d'investissement 1 401 243 (1 semaine de charges gardée)" in t and "992 813 avec 2 semaines" in t
    yield "02/12 la ligne de capacité ne dit pas « réserve » (PB8)", not any("réserve" in l for l in t.splitlines() if "capacité d'investissement" in l)
    t9 = auj.rendre(auj.plan(d, {}, JOUR9, TOT, "", {}), JOUR9)
    yield "02/12 ligne de capacité absente hors de la semaine du changement", "capacité d'investissement 1 401 243" not in t9
    vieux = figees()  # gold.finance_health sans charges_periode (requête d'avant) : aucune ligne, aucune erreur
    yield "02/12 charges inconnues : pas de ligne de capacité", "capacité d'investissement" not in auj.rendre(auj.plan(vieux, {}, j, h, "", {}), j)


def cas_marche_6h():
    """02/12 (règle de l'utilisateur) : Marché de plus de 6 h → aucune ligne d'achat ni de vente, seulement l'Étape 0
    « exporte le Marché » ; le reste du plan (composition…) reste. Seuil lu par fraicheur.verifier."""
    import fraicheur as fr
    maint = dt.datetime(2026, 12, 2, 10, 0)
    etat = lambda h: {"gold.bv_exports_state": (["ecran", "dernier_paris"], [(fr.MARCHE, (maint - dt.timedelta(hours=h)).isoformat()),
                                                                           (fr.FINANCES, (maint - dt.timedelta(hours=1)).isoformat())])}
    marche = lambda h: [m for m in fr.verifier(etat(h), maint) if m["ecran"] == fr.MARCHE]
    yield "02/12 Marché de 7 h → porte transferts fermée ; 5 h → ouverte", \
        [m["porte"] for m in marche(7)] == ["transferts"] and marche(5) == []
    res = {"actions": [(None, 2, "Acheter un SG de note ≥ 53,3 : Isaac Martin (PS 58.8) : 777 777 à l'export", "", "s"),
                       (None, 2, "Enchère maximale 147 250 sur Pietro Belluzzi (SF, PS 50.9)", "", "s"),
                       (None, 1, "Vendre Étienne Bourdon : police d'abord", "", "s")],
           "exports": [], "garder": [], "infos": [], "capacite": 1401243}
    manq = [{"porte": "transferts", "ecran": fr.MARCHE, "quoi": "exporte le Marché (toutes les pages)",
             "age": "export de 12 h (capture du 01/12 22:00)", "pourquoi": "achat, vente, enchère : prix du Marché de moins de 6 h"}]
    verifier, fr.verifier = fr.verifier, lambda donnees, maintenant: manq
    try:
        aff, _ = auj.rendre_jour(res, {}, {}, maint.date(), maint, {}, etudes=[], base=ESSAI)
    finally:
        fr.verifier = verifier
    yield "02/12 Marché de 12 h : le plan commence par l'Étape 0 « exporte le Marché », le reste suit (Bloc 2)", \
        aff.startswith("## Étape 0 : exporte le Marché") and "exporte le Marché (toutes les pages) — export de 12 h" in aff and "## Bloc 2 — " in aff
    yield "02/12 Marché de 12 h : ni « Acheter », ni « Enchère », ni « Qui acheter », ni « Qui vendre », ni « Vendre »", \
        not any(m in aff for m in ("Acheter", "Enchère", "Qui acheter", "Qui vendre", "Vendre Étienne", "Isaac Martin", "Belluzzi"))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    echecs = 0
    jeux = list(cas()) + list(cas_t7()) + list(cas_reserve()) + list(cas_marche_6h())
    for nom, ok in jeux:
        echecs += not ok
        print(("OK " if ok else "ECHEC "), nom)
    n = len(jeux)
    print(f"{n - echecs}/{n}")
    sys.exit(1 if echecs else 0)
