"""Validateur de fiche tactique BasketVibe (étape 1a, 02/12/2026) : python -I pipelines/valider_fiche_basketvibe.py <fiche.md> [--donnees f.json]

- verifier(fiche, donnees, regles) : fonction pure, renvoie la liste des écarts {regle, case, trouve, attendu}.
- lire_donnees(fiche, ...) : seule fonction qui lit la base ; renvoie un dict sérialisable (JSON).
- regles : bloc `tactique` de docs/attentes/jeux/basketvibe.yaml (chaque seuil y porte sa source ; aucun seuil dans ce code).
Code retour : 0 fiche valide, 1 fiche refusée (au moins un écart), 2 fiche illisible ou données absentes.
Tests : pipelines/test_valider_fiche_basketvibe.py (fixtures figées pipelines/jeu_essai/valider_fiche/, sans base).
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import heure_paris  # noqa: E402  (28/12 : date de Paris, jamais celle du shell)
import que_faire_blocs as qfb  # noqa: E402  (controle_forme_fiche : contrat de forme commun)
import preset_ligue_basketvibe as pl  # noqa: E402  (26/12 : fiche partie du preset)
import volume_tirs_basketvibe as vt  # noqa: E402  (« plus gros volume de tirs », commun au générateur de fiche)
import validateur as va  # noqa: E402  (03/12 : lecture des tableaux et contraintes communes, moteur unique étape 3)

RACINE = Path(__file__).resolve().parent.parent
CONFIG = RACINE / "docs" / "attentes" / "jeux" / "basketvibe.yaml"
ECRANS = {"ecran1": "Écran 1", "ecran2": "Écran 2", "ecran3": "Écran 3"}  # tableaux lus par validateur.lire_fiche


# ---- Lecture de la fiche (texte → tableaux) ---------------------------------------------------------------------------------

def _zone(v: str):
    m = re.match(r"\s*([A-Za-z]+)", v or "")
    return m.group(1).capitalize() if m else None


# ---- Contrôles ------------------------------------------------------------------------------------------------------------

def verifier(fiche, donnees: dict, regles: dict) -> list:
    """Écarts de la fiche (texte ou dict de lire_fiche) par rapport aux règles du bloc `tactique` et aux données du jour."""
    f = va.lire_fiche(fiche, ECRANS) if isinstance(fiche, str) else fiche
    R = regles
    ecarts = []

    def ecart(regle, case, trouve, attendu):
        ecarts.append({"regle": regle, "case": case, "trouve": trouve, "attendu": attendu})

    quarts, prol, slots = R["quarts"], R["prolongation"], R["emplacements"]
    for d in qfb.controle_forme_fiche(f["texte"]):  # même contrôle que le plan et le hook de forme (40 → 20 lignes hors tableaux)
        ecart("forme", "forme de la fiche", d, "que_faire_blocs.FORME_FICHE")
    if not f["ecran1"] or not f["ecran2"]:
        ecart("forme", "À saisir", "Écran 1 ou Écran 2 absent", "trois écrans (R-10)")
        return va.statuer(ecarts, R.get("regles_ecarts") or {})

    # Écran 1 : cinq par quart, emplacements
    cinq = {}
    for l in f["ecran1"]:
        q = (list(l.values())[0] or "").strip()
        q = prol if q.lower().startswith(("prol", "ot")) else q
        cinq[q] = {s: (l.get(s) or "").strip() for s in slots}
    for q in quarts + ([prol] if prol in cinq else []):
        if q not in cinq:
            ecart("cinq_par_quart", f"Écran 1 {q}", "ligne absente", "5 joueurs")
            continue
        noms = [n for n in cinq[q].values() if n and n not in ("—", "-")]
        if len(noms) != 5 or len(set(noms)) != 5:
            ecart("cinq_par_quart", f"Écran 1 {q}", ", ".join(noms), "5 joueurs différents")

    du_preset = pl.part_du_preset(f["texte"])
    # Écran 2 : joueurs, minutes, postes, consignes
    joueurs = {j["nom"]: j for j in donnees.get("joueurs", [])}
    lignes2 = [l for l in f["ecran2"] if (va.col(l, "Joueur") or "").strip()]
    total = 0
    for l in lignes2:
        nom = va.col(l, "Joueur").strip()
        if joueurs and nom not in joueurs:
            ecart("joueur_inconnu", f"Écran 2 {nom}", nom, "joueur de l'effectif du jour")
        n_quarts = 0
        for q in quarts + [prol]:
            v = (l.get(q) or l.get("OT") or "").strip() if q == prol else (l.get(q) or "").strip()
            v = "" if v in ("—", "-") else v
            ecran1 = next((s for s, n in cinq.get(q, {}).items() if n == nom), "")
            if q in cinq and v != ecran1:
                ecart("poste_ecran", f"Écran 2 {nom} {q}", v or "—", ecran1 or "—")
            if v and q in quarts:
                n_quarts += 1
            if v and nom in joueurs:
                h = (donnees.get("height_eff") or {}).get(nom, {}).get(v)
                if h is not None and h < R["height_eff_min"]["valeur"]:
                    ecart("taille_emplacement", f"Écran 2 {nom} {q}", f"height_eff {h} en {v}", f"≥ {R['height_eff_min']['valeur']}")
        mn = va.entier(va.col(l, "Min"))
        attendu = n_quarts * R["minutes_par_quart"]
        if mn != attendu:
            ecart("minutes_quarts", f"Écran 2 {nom} Min", mn, attendu)
        jouees = sum(1 for q in quarts if nom in cinq.get(q, {}).values()) * R["minutes_par_quart"]  # minutes de l'écran 1
        # 28/12 (utilisateur) : 36 min aussi avec le preset ; exceptés la coupe (sans fatigue : 48 min permises) et l'absence de remplaçant, écrite en tête
        permis = du_preset and (donnees.get("genre") == "coupe" or f"{nom} reste à {jouees} min (aucun remplaçant" in f["texte"])
        if jouees > R["minutes_max"]["valeur"] and not permis:
            ecart("minutes_max", f"Écran 1 {nom}", jouees, f"≤ {R['minutes_max']['valeur']}")
        total += attendu
        j = joueurs.get(nom)
        if j and attendu and j.get("blesse_jusqu_au") and j["blesse_jusqu_au"] > donnees["date_match"]:
            ecart("blesse", f"Écran 2 {nom}", f"{attendu} min, blessé jusqu'au {j['blesse_jusqu_au']}", "0 min")
    for e in va.valider(lignes2, [k for k in contraintes() if k.get("tableau") == "ecran2"]):  # 03/12 : fiche.contraintes du YAML
        ecart(e["regle"], e["case"], e["trouve"], e["attendu"])
    if total != R["minutes_total"]["valeur"]:
        ecart("minutes_total", "Écran 2 Min (somme Q1-Q4)", total, R["minutes_total"]["valeur"])

    # Fatigue estimée au coup d'envoi (ligue, coupe)
    F = R["fatigue"]
    if donnees.get("genre") in F["genres"]:
        estimees = {}
        for nom, j in joueurs.items():
            if j.get("fatigue") is None or not j.get("jour_releve"):
                continue
            nuits = (dt.date.fromisoformat(donnees["date_match"]) - dt.date.fromisoformat(j["jour_releve"])).days
            e = float(j["fatigue"])
            for _ in range(max(nuits, 0)):
                e = max(e - (F["recup_fixe"] + F["recup_taux"] * e), 0.0)
            estimees[nom] = round(e, 1)
        for l in lignes2:
            nom = va.col(l, "Joueur").strip()
            mn = va.entier(va.col(l, "Min")) or 0
            if mn and estimees.get(nom, 0) > F["seuil_remplacer"] and not du_preset:  # 26/12 : un quart de moins, jamais hors du cinq
                ecart("fatigue", f"Écran 2 {nom}", f"{mn} min, fatigue estimée {estimees[nom]}", f"0 min au-delà de {F['seuil_remplacer']}")
        annexe = f["texte"].split("\n---\n", 1)[-1]
        for nom, avant, apres in re.findall(r"([A-ZÀ-Ý][\w’'-]+) (\d+(?:[,.]\d+)?) → (\d+(?:[,.]\d+)?)", annexe):
            if nom in estimees and abs(float(apres.replace(",", ".")) - estimees[nom]) > F["tolerance_annexe"]:
                ecart("fatigue_formule", f"Annexe {nom}", apres, estimees[nom])

    # Écran 3 : adversaires
    adv = donnees.get("adversaires") or []
    lignes3 = [l for l in f["ecran3"] if (va.col(l, "Adversaire") or "").strip()]
    niv = {l["Adversaire"].strip(): va.entier(va.col(l, "Focus")) for l in lignes3}
    zon = {l["Adversaire"].strip(): _zone(va.col(l, "Zone")) for l in lignes3}
    for nom, v in niv.items():
        if v is None or not 1 <= v <= 5:
            ecart("valeur_ecran", f"Écran 3 {nom} Focus", v, "1 à 5")
        if zon[nom] not in R["zones"]:
            ecart("valeur_ecran", f"Écran 3 {nom} Zone", zon[nom], "/".join(R["zones"]))
    I = R["focus_intense_max"]
    forts = [n for n, v in niv.items() if (v or 0) >= I["niveau_min"]]
    if len(forts) > I["valeur"]:
        ecart("focus_intense_max", "Écran 3 Focus", f"{len(forts)} ({', '.join(forts)})", f"≤ {I['valeur']}")
    L = R["light"]
    parts = sorted((a for a in adv if a.get("part_tirs") is not None), key=lambda a: -a["part_tirs"])
    for a in parts[:L["plus_gros_volumes"]]:
        if (niv.get(a["nom"]) or 3) <= L["niveau_max"]:
            ecart("light_gros_volume", f"Écran 3 {a['nom']}", f"focus {niv[a['nom']]} ({a['part_tirs']} % des tirs)", f"> {L['niveau_max']}")
    if adv and "1er PG" not in niv:  # 30/12 : fiche d'amical par place dans la liste, écrite avant que les noms arrivent
        noms_adv = [a["nom"] for a in adv]
        for n in niv:
            if n not in noms_adv:
                ecart("apercu_adverse", f"Écran 3 {n}", n, "joueur de l'aperçu adverse")
        for n in noms_adv:
            if n not in niv:
                ecart("apercu_adverse", f"Écran 3 {n}", "absent", "une ligne par joueur de l'aperçu")

    # Test amical : déclaré par la fiche (ligne 3) contre celui que donne le code (file du YAML + registre fait-*, lire_donnees)
    declare = test_declare(f["texte"])
    if donnees.get("genre") == "amical" and "test_attendu" in donnees:
        att = donnees["test_attendu"]
        att = (att["id"], att["niveau"]) if att else None
        if declare != att:
            ecart("test_amical", "en-tête (ligne 3)", " niveau ".join(declare) if declare else "aucun test",
                  " niveau ".join(att) if att else "aucun test")
    moi = donnees.get("avant") or ""
    for o in donnees.get("autres_fiches") or []:
        if o["titre"] == f["titre"] and (o.get("horodatage") or "") > moi and tuple(o.get("test") or ()) != tuple(declare or ()):
            ecart("fiche_remplacee", f["titre"], f"test {' niveau '.join(declare) if declare else 'aucun'} ({moi})",
                  f"remplacée par {o['fichier']} (test {' niveau '.join(o['test']) if o.get('test') else 'aucun'}, {o['horodatage']})")

    # Constantes du test de référence (agressivité uniforme ; zone et focus constants)
    test = donnees.get("test_ref") or donnees.get("test") or {}
    if test.get("id") in R["agressivite_uniforme_si_test"]["tests"]:
        valeurs = {va.entier(va.col(l, "Agress")) for l in lignes2}
        if len(valeurs) > 1:
            ecart("agressivite_uniforme", "Écran 2 Agress.", sorted(v for v in valeurs if v is not None), "une seule valeur (test E1)")
        if test.get("agress_ecran") and valeurs != {test["agress_ecran"]}:
            ecart("agressivite_niveau", "Écran 2 Agress.", sorted(v for v in valeurs if v is not None), test["agress_ecran"])
    if test.get("zone"):
        for n, z in zon.items():
            if z != test["zone"]:
                ecart("zone_test", f"Écran 3 {n} Zone", z, f"{test['zone']} (test {test['id']})")
    if test.get("focus"):
        for n, v in niv.items():
            if v != test["focus"]:
                ecart("focus_test", f"Écran 3 {n} Focus", v, f"{test['focus']} (test {test['id']})")

    # 16/12 : test E3 niveau A (Primary à chaque quart) : un Primary sur le terrain à chaque quart Q1-Q4, aucun Primary à 0 min,
    # au plus deux Primary, tout le reste neutre (Off. focus des autres, Rôle, Tir, Agress.)
    if test.get("primary_quarts_min"):
        n, P = test["neutre"], test["primary_ecran"]
        off = {va.col(l, "Joueur").strip(): va.entier(va.col(l, "Off")) for l in lignes2}
        prims = [nom for nom, v in off.items() if v == P]
        for q in quarts:
            if not set(prims) & set(cinq.get(q, {}).values()):
                ecart("primary_quart", f"Écran 1 {q}", "aucun Primary sur le terrain", f"un joueur à Off. focus {P} (test {test['id']})")
        for nom in prims:
            if not any(nom in cinq.get(q, {}).values() for q in quarts):
                ecart("primary_zero_minute", f"Écran 2 {nom} Off. focus", f"{P} à 0 min", f"{n['off_focus']} (jamais Primary à 0 min)")
        if len(prims) > 2:
            ecart("primary_nombre", "Écran 2 Off. focus", f"{len(prims)} Primary ({', '.join(prims)})", "au plus 2")
        for l in lignes2:
            nom = va.col(l, "Joueur").strip()
            for c, k in (("Off", "off_focus"), ("Rôle", "role"), ("Tir", "tir"), ("Agress", "agress")):
                v = va.entier(va.col(l, c))
                if v != n[k] and not (k == "off_focus" and v == P):
                    ecart("reglage_non_neutre", f"Écran 2 {nom} {c}", v, f"{n[k]} (test {test['id']} : seul le focus offensif change)")

    # 28/12 : test E2 niveau A par-dessus nos réglages : au moins `tir_cran4_min` joueurs sur le terrain (Q1-Q4) à Tir 5
    if test.get("tir_cran4_min"):
        t5 = [nom for l in lignes2 if (nom := va.col(l, "Joueur").strip()) and va.entier(va.col(l, "Tir")) == 5
              and any(nom in cinq.get(q, {}).values() for q in quarts)]
        if len(t5) < test["tir_cran4_min"]:
            ecart("tir_test", "Écran 2 Tir", f"{len(t5)} joueur(s) à Tir 5 sur le terrain", f"au moins {test['tir_cran4_min']} (test {test['id']})")

    # Ordre de l'écran et nombre de lignes
    if joueurs:
        ordre = [j["nom"] for j in donnees["joueurs"]]
        vus = [va.col(l, "Joueur").strip() for l in lignes2]
        if [n for n in vus if n in ordre] != [n for n in ordre if n in vus]:
            ecart("ordre_joueurs", "Écran 2", ", ".join(vus), ", ".join(n for n in ordre if n in vus))
        if len(lignes2) != len(ordre):
            ecart("nombre_lignes", "Écran 2", len(lignes2), len(ordre))
    if adv and "1er PG" not in niv:
        vus = [l["Adversaire"].strip() for l in lignes3]
        ordre = [a["nom"] for a in adv]
        if [n for n in vus if n in ordre] != [n for n in ordre if n in vus]:
            ecart("ordre_adversaires", "Écran 3", ", ".join(vus), ", ".join(n for n in ordre if n in vus))
        if len(lignes3) != len(ordre):
            ecart("nombre_lignes", "Écran 3", len(lignes3), len(ordre))
    return va.statuer(ecarts, R.get("regles_ecarts") or {})


def test_declare(texte: str):
    """(expérience, niveau) déclarés à la ligne 3 de la fiche (« test E1 niveau A »), None sinon."""
    lignes = texte.splitlines()
    m = re.search(r"test (E\d+) niveau ([A-Z])", lignes[2] if len(lignes) > 2 else "")
    return (m.group(1), m.group(2)) if m else None


# ---- Règles (YAML) --------------------------------------------------------------------------------------------------------

def contraintes(chemin=CONFIG) -> list:
    """Contraintes de la fiche (clé fiche.contraintes du YAML, chacune avec sa source), lues par validateur.valider."""
    return va.contraintes("basketvibe", Path(chemin).parents[3])


def charger_regles(chemin=CONFIG) -> dict:
    import yaml
    return yaml.safe_load(Path(chemin).read_text(encoding="utf-8"))["tactique"]


# ---- Lecture de la base (seule fonction qui la touche) ------------------------------------------------------------------

def _titre(texte: str, jour: dt.date) -> dict:
    t = texte.splitlines()[0]
    m = re.search(r"\((\d\d)/(\d\d)\)", t)
    date = dt.date(jour.year, int(m.group(2)), int(m.group(1))) if m else None
    if date and date < jour - dt.timedelta(days=180):
        date = date.replace(year=jour.year + 1)
    genre = "amical" if t.lower().startswith("amical") else "coupe" if "coupe" in t.lower() else "ligue"
    adversaire = re.sub(r"^(Amical contre|Coupe[^:]*:|J\d+ :)\s*", "", t).rsplit(" (", 1)[0].strip()
    test = re.search(r"test (E\d+) niveau ([A-Z])", texte.splitlines()[2] if len(texte.splitlines()) > 2 else "")
    return {"genre": genre, "date_match": date.isoformat() if date else None, "adversaire": adversaire,
            "test_declare": (test.group(1), test.group(2)) if test else None}


def parts_adverses(tirs, noms) -> dict:
    """{nom d'aperçu: part de tirs % ou None} : même calcul et mêmes seuils que le générateur (volume_tirs_basketvibe)."""
    pa = vt.parts_noms(vt.fenetre(tirs, vt.charger_fenetre()), noms)
    ind = vt.indisponibles(tirs, noms, vt.charger_disponibilite())  # 2 des 3 derniers matchs joués (03/12), comme le générateur
    return {n: (v[0] if v and n not in ind else None) for n, v in pa.items()}


def lire_donnees(fiche: Path, jour=None, avant=None, executer=None, base=None, horodatage=None) -> dict:
    """Données du jour de la fiche (effectif, fatigue, blessés, taille par emplacement, aperçu adverse, parts de tirs),
    telles qu'en base avant `avant` (heure de Paris ISO ; défaut : fin du jour de la fiche)."""
    if executer is None:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import sql as sqlmod
        executer = sqlmod.executer
    fiche = Path(fiche)
    texte = fiche.read_text(encoding="utf-8")
    import aujourdhui_sources as src
    jour = jour or src.jour_fiche(fiche, texte) or heure_paris.aujourdhui()  # 16/12 : « généré le » d'abord, nom du fichier en repli
    t = _titre(texte, jour)

    def lignes(sql):
        cols, rows = executer(sql)
        return [dict(zip(cols, r)) for r in rows]

    lit = lambda s: "'" + str(s).replace("'", "''") + "'"  # noqa: E731
    avant = avant or (jour + dt.timedelta(days=1)).isoformat()  # heure de Paris de la fiche ; défaut : fin du jour de la fiche
    premier = next((l["Joueur"].strip() for l in va.lire_fiche(texte, ECRANS)["ecran2"] if l.get("Joueur")), "")
    kind = {"ligue": "ligue", "amical": "amical", "coupe": "coupe"}[t["genre"]]
    def releve(filtre_heure: str):
        return lignes(
            f"with eq as (select team_id from silver.bv_player_daily where name like {lit('% ' + premier)} and day <= {lit(jour)} "
            "order by day desc limit 1), "
            "c as (select p.*, (r.captured_at at time zone 'Europe/Paris') paris from silver.bv_player_daily p join bronze.raw_pages r "
            f"on r.id = p.capture_id where p.day <= {lit(jour)} and p.day >= {lit(jour - dt.timedelta(days=7))}{filtre_heure}), "
            "j as (select max(day) d from c where team_id = (select team_id from eq)) "
            "select distinct on (c.player_id) c.name, c.position, c.fatigue, c.day, c.injury_return_on, c.paris from c "
            "where c.team_id = (select team_id from eq) and c.day = (select d from j) order by c.player_id, c.paris desc")

    # Effectif : dernier relevé du jour (silver garde une capture par jour) ; fatigue : dernier relevé capturé avant la fiche,
    # inconnue (None) s'il précède un match officiel joué avant celui de la fiche (la fatigue de ce match n'y est pas).
    joueurs = releve("")
    fat = {f["name"]: f for f in releve(f" and (r.captured_at at time zone 'Europe/Paris') < {lit(avant)}")}
    # fin d'un match officiel = coup d'envoi + 1 h (heure de Paris)
    fins = [f"{str(x['match_day'])[:10]}T{int(str(x['kickoff_time'] or '20:00')[:2]) + 1:02d}:00" for x in lignes(
        "select match_day, kickoff_time from silver.bv_matches where competition in ('league', 'cup') and my_side is not null "
        f"and match_day >= {lit(jour - dt.timedelta(days=7))} and match_day < {lit(t['date_match'])}")]
    for j in joueurs:
        f = fat.get(j["name"])
        perime = f is None or any(str(f["paris"])[:16].replace(" ", "T") < fin for fin in fins)
        j["fatigue"], j["day"] = (None, None) if perime else (f["fatigue"], f["day"])
    ordre_ecran = lignes(f"select joueur, ordre from gold.bv_saisie_joueurs where kind = {lit(kind)} and match_day = {lit(t['date_match'])} "
                         f"and opponent = {lit(t['adversaire'])} order by ordre")
    rang = {o["joueur"]: int(o["ordre"]) for o in ordre_ecran}
    postes = {p: i for i, p in enumerate(["PG", "SG", "SF", "PF", "C"])}
    js = [{"nom": j["name"].split()[-1], "poste": j["position"], "fatigue": float(j["fatigue"]) if j["fatigue"] is not None else None,
           "jour_releve": str(j["day"])[:10] if j["day"] else None, "blesse_jusqu_au": str(j["injury_return_on"])[:10] if j["injury_return_on"] else None}
          for j in joueurs]
    js.sort(key=lambda j: (rang.get(j["nom"], 99), postes.get(j["poste"], 9), j["nom"]))
    hauteurs = {}
    for h in lignes("select name, slot, height_eff from gold.bv_slot_fit"):
        hauteurs.setdefault(h["name"].split()[-1], {})[h["slot"]] = float(h["height_eff"])
    adv = lignes(f"select adversaire, poste, export_paris from gold.bv_saisie_adversaires where kind = {lit(kind)} and match_day = {lit(t['date_match'])} "
                 f"and opponent = {lit(t['adversaire'])} and export_paris < {lit(avant)} order by ordre")
    parts, tirs = {}, None
    if t["genre"] != "amical":
        # 03/12 (étape 1d-i) : même « volume de tirs » que le générateur (volume_tirs_basketvibe : moyenne de la saison, mêmes seuils).
        tirs = vt.lire_tirs(t["adversaire"], t["date_match"], lignes)
        parts = parts_adverses(tirs, [a["adversaire"] for a in adv])
    adversaires = [{"nom": a["adversaire"], "poste": a["poste"], "part_tirs": parts.get(a["adversaire"]),
                    "export_paris": str(a["export_paris"])[:16]} for a in adv]
    test = None
    if t["test_declare"]:
        test = {"id": t["test_declare"][0], "niveau": t["test_declare"][1], "source": "déclaré par la fiche (ligne 3)"}
    sortie = {"fiche": fiche.name, "jour_fiche": jour.isoformat(), "avant": avant, "genre": t["genre"], "date_match": t["date_match"],
              "adversaire": t["adversaire"], "joueurs": js, "height_eff": {j["nom"]: hauteurs.get(j["nom"], {}) for j in js},
              "adversaires": adversaires, "tirs": tirs, "test": test}
    if t["genre"] == "amical":
        # Test que donne le code : file du YAML + registre fait-* (aujourdhui_sources.lire_experiences), alternance de
        # aujourdhui.test_en_cours sur les réglages joués (gold.bv_amical_reglage) avant ce match.
        import aujourdhui as auj
        import experiences_deduites as xd
        joues = lignes(xd.REQUETE_REGLAGE + " "  # 15/12 : colonnes du compteur corrigé (agress_uniforme, zone)
                       f"where match_day >= {lit(jour - dt.timedelta(days=120))} and match_day < {lit(t['date_match'])}")
        r = auj.test_en_cours(src.lire_experiences(base or fiche.parent.parent, jour),
                              {"match": t["adversaire"], "date": dt.date.fromisoformat(t["date_match"])}, joues)
        sortie["test_attendu"] = {"id": r[0]["id"], "niveau": r[1], "deja_saisi": r[2]} if r else None
    # Autres fiches du même match (même première ligne) : la plus ancienne, si son test diffère, est remplacée.
    horodatage = horodatage or (lambda p: dt.datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="minutes"))
    sortie["autres_fiches"] = [
        {"fichier": p.name, "titre": p.read_text(encoding="utf-8").splitlines()[0].strip(), "horodatage": horodatage(p),
         "test": test_declare(p.read_text(encoding="utf-8"))}
        for p in sorted(fiche.parent.glob("*-tactique*.md")) if p != fiche
        and p.read_text(encoding="utf-8").splitlines()[:1] == texte.splitlines()[:1]]
    return sortie


def completer_test(donnees: dict, regles: dict) -> dict:
    """`test_ref` = test attendu par le code (sinon déclaré), avec ses constantes (agressivité, zone, focus) du YAML d'expériences."""
    t = donnees.get("test_attendu") if "test_attendu" in donnees else donnees.get("test")
    if not t:
        donnees["test_ref"] = None
        return donnees
    t = dict(t)
    import yaml
    exps = yaml.safe_load((RACINE / regles["experiences"]).read_text(encoding="utf-8"))["experiences"]
    e = next((x for x in exps if x["id"] == t["id"]), None)
    if e:
        joue = (e.get("joue") or {}).get(t["niveau"]) or {}
        if "agress_cran" in joue:
            t["agress_ecran"] = joue["agress_cran"] + 1
        t["zone"] = (e.get("zone") or {}).get(t["niveau"]) or (e.get("constants") or {}).get("zone")
        t["focus"] = (e.get("constants") or {}).get("focus")
        if "tir_cran4_min" in joue:  # 28/12 : E2 A, le reste = réglages de ligue (non contrôlés ici)
            t["tir_cran4_min"] = int(joue["tir_cran4_min"])
        if "primary_quarts_min" in joue:  # 16/12 : E3 A, tout le reste au neutre de fiche_amical (écran 3 compris)
            y = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
            t["primary_quarts_min"] = int(joue["primary_quarts_min"])
            t["neutre"] = y["fiche_amical"]["neutre"]
            t["primary_ecran"] = int(y["fiche_ligue"]["reglages"]["off_focus"]["primary"])
            t["zone"], t["focus"] = t["zone"] or t["neutre"]["zone"], t["focus"] or t["neutre"]["focus"]
    donnees["test_ref"] = t
    return donnees


def texte_ecarts(ecarts: list) -> str:
    return "\n".join(f"- {e['regle']} — {e['case']} : trouvé {e['trouve']}, attendu {e['attendu']}" for e in ecarts)


def main(argv) -> int:
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    fiche = Path(argv[0])
    if not fiche.is_file():
        print(f"fiche introuvable : {fiche}")
        return 2
    regles = charger_regles()
    if "--donnees" in argv:
        donnees = json.loads(Path(argv[argv.index("--donnees") + 1]).read_text(encoding="utf-8"))
    else:
        try:
            donnees = lire_donnees(fiche)
        except BaseException as x:  # noqa: BLE001 - SystemExit de sql.py sans accès
            print(f"FICHE NON VALIDÉE : données du jour illisibles ({str(x)[:120]})")
            return 2
    ecarts = verifier(fiche.read_text(encoding="utf-8"), completer_test(donnees, regles), regles)
    bloquants = [e for e in ecarts if e["bloquante"]]
    infos = [e for e in ecarts if not e["bloquante"]]
    if bloquants:
        print(f"FICHE REFUSÉE : {fiche.name} — {len(bloquants)} écart(s)\n{texte_ecarts(bloquants)}")
    else:
        print(f"FICHE VALIDE : {fiche.name}")
    if infos:
        print(f"Pour information ({len(infos)}, non bloquant) :\n{texte_ecarts(infos)}")
    return 1 if bloquants else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
