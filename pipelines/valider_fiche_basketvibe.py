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

RACINE = Path(__file__).resolve().parent.parent
CONFIG = RACINE / "docs" / "attentes" / "jeux" / "basketvibe.yaml"


# ---- Lecture de la fiche (texte → tableaux) ---------------------------------------------------------------------------------

def _cellules(ligne: str) -> list:
    return [c.strip() for c in ligne.strip().strip("|").split("|")]


def _tableau(lignes: list, titre: str) -> list:
    """Lignes (dict colonne → valeur) du premier tableau qui suit le titre `### Écran n`."""
    debut = next((i for i, l in enumerate(lignes) if l.startswith("###") and titre.lower() in l.lower()), None)
    if debut is None:
        return []
    corps = []
    for l in lignes[debut + 1:]:
        if l.startswith("#") or l.strip() == "---":
            break
        if l.strip().startswith("|"):
            corps.append(_cellules(l))
        elif corps:
            break
    if len(corps) < 2:
        return []
    entete = corps[0]
    return [dict(zip(entete, c)) for c in corps[2:]]


def lire_fiche(texte: str) -> dict:
    lignes = texte.splitlines()
    avant = []
    for l in lignes:
        if l.strip() == "---":
            break
        avant.append(l)
    titre = lignes[0].strip() if lignes else ""
    return {"titre": titre, "lignes_avant_separateur": len(avant),  # même compte que que_faire_blocs.controle_forme_fiche
            "ecran1": _tableau(lignes, "Écran 1"), "ecran2": _tableau(lignes, "Écran 2"), "ecran3": _tableau(lignes, "Écran 3"),
            "texte": texte}


def _col(ligne: dict, *noms):
    for n in noms:
        for k, v in ligne.items():
            if k.lower().startswith(n.lower()):
                return v
    return None


def _entier(v):
    m = re.match(r"\s*(\d+)", v or "")
    return int(m.group(1)) if m else None


def _zone(v: str):
    m = re.match(r"\s*([A-Za-z]+)", v or "")
    return m.group(1).capitalize() if m else None


# ---- Contrôles ------------------------------------------------------------------------------------------------------------

def verifier(fiche, donnees: dict, regles: dict) -> list:
    """Écarts de la fiche (texte ou dict de lire_fiche) par rapport aux règles du bloc `tactique` et aux données du jour."""
    f = lire_fiche(fiche) if isinstance(fiche, str) else fiche
    R = regles
    ecarts = []

    def ecart(regle, case, trouve, attendu):
        ecarts.append({"regle": regle, "case": case, "trouve": trouve, "attendu": attendu})

    quarts, prol, slots = R["quarts"], R["prolongation"], R["emplacements"]
    if not f["ecran1"] or not f["ecran2"]:
        ecart("forme", "À saisir", "Écran 1 ou Écran 2 absent", "trois écrans (R-10)")
        return ecarts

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

    # Écran 2 : joueurs, minutes, postes, consignes
    joueurs = {j["nom"]: j for j in donnees.get("joueurs", [])}
    lignes2 = [l for l in f["ecran2"] if (_col(l, "Joueur") or "").strip()]
    total = 0
    for l in lignes2:
        nom = _col(l, "Joueur").strip()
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
        mn = _entier(_col(l, "Min"))
        attendu = n_quarts * R["minutes_par_quart"]
        if mn != attendu:
            ecart("minutes_quarts", f"Écran 2 {nom} Min", mn, attendu)
        jouees = sum(1 for q in quarts if nom in cinq.get(q, {}).values()) * R["minutes_par_quart"]  # minutes de l'écran 1
        if jouees > R["minutes_max"]["valeur"]:
            ecart("minutes_max", f"Écran 1 {nom}", jouees, f"≤ {R['minutes_max']['valeur']}")
        total += attendu
        for c in ("Off", "Rôle", "Tir", "Agress"):
            v = _entier(_col(l, c))
            if v is None or not 1 <= v <= 5:
                ecart("valeur_ecran", f"Écran 2 {nom} {c}", _col(l, c), "1 à 5")
        j = joueurs.get(nom)
        if j and attendu and j.get("blesse_jusqu_au") and j["blesse_jusqu_au"] > donnees["date_match"]:
            ecart("blesse", f"Écran 2 {nom}", f"{attendu} min, blessé jusqu'au {j['blesse_jusqu_au']}", "0 min")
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
            nom = _col(l, "Joueur").strip()
            mn = _entier(_col(l, "Min")) or 0
            if mn and estimees.get(nom, 0) > F["seuil_remplacer"]:
                ecart("fatigue", f"Écran 2 {nom}", f"{mn} min, fatigue estimée {estimees[nom]}", f"0 min au-delà de {F['seuil_remplacer']}")
        annexe = f["texte"].split("\n---\n", 1)[-1]
        for nom, avant, apres in re.findall(r"([A-ZÀ-Ý][\w’'-]+) (\d+(?:[,.]\d+)?) → (\d+(?:[,.]\d+)?)", annexe):
            if nom in estimees and abs(float(apres.replace(",", ".")) - estimees[nom]) > F["tolerance_annexe"]:
                ecart("fatigue_formule", f"Annexe {nom}", apres, estimees[nom])

    # Écran 3 : adversaires
    adv = donnees.get("adversaires") or []
    lignes3 = [l for l in f["ecran3"] if (_col(l, "Adversaire") or "").strip()]
    niv = {l["Adversaire"].strip(): _entier(_col(l, "Focus")) for l in lignes3}
    zon = {l["Adversaire"].strip(): _zone(_col(l, "Zone")) for l in lignes3}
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
    Z = R["zone_rim_part3_max"]
    for a in adv:
        if a.get("part_3pts") is not None and zon.get(a["nom"]) == "Rim" and a["part_3pts"] >= Z["valeur"]:
            ecart("zone_tireur_3pts", f"Écran 3 {a['nom']}", f"Rim, {a['part_3pts']} % de ses tirs à 3 pts", f"Perimeter ou Middle (< {Z['valeur']} %)")
    if adv:
        noms_adv = [a["nom"] for a in adv]
        for n in niv:
            if n not in noms_adv:
                ecart("apercu_adverse", f"Écran 3 {n}", n, "joueur de l'aperçu adverse")
        for n in noms_adv:
            if n not in niv:
                ecart("apercu_adverse", f"Écran 3 {n}", "absent", "une ligne par joueur de l'aperçu")

    # Test amical en cours (E1 : agressivité uniforme ; constantes de zone et de focus)
    test = donnees.get("test") or {}
    if test.get("id") in R["agressivite_uniforme_si_test"]["tests"]:
        valeurs = {_entier(_col(l, "Agress")) for l in lignes2}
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

    # Ordre de l'écran et nombre de lignes
    if joueurs:
        ordre = [j["nom"] for j in donnees["joueurs"]]
        vus = [_col(l, "Joueur").strip() for l in lignes2]
        if [n for n in vus if n in ordre] != [n for n in ordre if n in vus]:
            ecart("ordre_joueurs", "Écran 2", ", ".join(vus), ", ".join(n for n in ordre if n in vus))
        if len(lignes2) != len(ordre):
            ecart("nombre_lignes", "Écran 2", len(lignes2), len(ordre))
    if adv:
        vus = [l["Adversaire"].strip() for l in lignes3]
        ordre = [a["nom"] for a in adv]
        if [n for n in vus if n in ordre] != [n for n in ordre if n in vus]:
            ecart("ordre_adversaires", "Écran 3", ", ".join(vus), ", ".join(n for n in ordre if n in vus))
        if len(lignes3) != len(ordre):
            ecart("nombre_lignes", "Écran 3", len(lignes3), len(ordre))
    if f["lignes_avant_separateur"] > R["lignes_max_avant_separateur"]["valeur"]:
        ecart("nombre_lignes", "avant ---", f["lignes_avant_separateur"], f"≤ {R['lignes_max_avant_separateur']['valeur']}")
    return ecarts


# ---- Règles (YAML) --------------------------------------------------------------------------------------------------------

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


def lire_donnees(fiche: Path, jour=None, avant=None, executer=None) -> dict:
    """Données du jour de la fiche (effectif, fatigue, blessés, taille par emplacement, aperçu adverse, parts de tirs),
    telles qu'en base avant `avant` (heure de Paris ISO ; défaut : fin du jour de la fiche)."""
    if executer is None:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import sql as sqlmod
        executer = sqlmod.executer
    fiche = Path(fiche)
    texte = fiche.read_text(encoding="utf-8")
    m = re.match(r"(\d{4}-\d\d-\d\d)", fiche.name)
    jour = jour or (dt.date.fromisoformat(m.group(1)) if m else dt.date.today())
    t = _titre(texte, jour)

    def lignes(sql):
        cols, rows = executer(sql)
        return [dict(zip(cols, r)) for r in rows]

    lit = lambda s: "'" + str(s).replace("'", "''") + "'"  # noqa: E731
    avant = avant or (jour + dt.timedelta(days=1)).isoformat()  # heure de Paris de la fiche ; défaut : fin du jour de la fiche
    premier = next((l["Joueur"].strip() for l in lire_fiche(texte)["ecran2"] if l.get("Joueur")), "")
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
    parts = {}
    if t["genre"] != "amical":
        # 02/12 : gold.bv_match_opp_focus dépasse le délai en HTTPS ; même calcul sur silver (dernière rencontre officielle).
        stats = lignes("with m as (select fixture_id from silver.bv_matches where competition in ('league', 'cup') and status = 'finished' "
                       f"and {lit(t['adversaire'])} in (home_team, away_team) and match_day < {lit(t['date_match'])} "
                       "order by match_day desc limit 1) select s.name, s.fga, s.fg3a from silver.bv_match_player_stats s "
                       f"where s.fixture_id = (select fixture_id from m) and s.period = 0 and s.team = {lit(t['adversaire'])}")
        total_fga = sum(float(p["fga"] or 0) for p in stats)
        for p in stats:
            fga = float(p["fga"] or 0)
            parts[p["name"].split()[-1]] = (round(100.0 * fga / total_fga, 1) if total_fga else None,
                                            round(100.0 * float(p["fg3a"] or 0) / fga, 1) if fga else None)
    adversaires = [{"nom": a["adversaire"], "poste": a["poste"], "part_tirs": parts.get(a["adversaire"], (None, None))[0],
                    "part_3pts": parts.get(a["adversaire"], (None, None))[1], "export_paris": str(a["export_paris"])[:16]} for a in adv]
    test = None
    if t["test_declare"]:
        test = {"id": t["test_declare"][0], "niveau": t["test_declare"][1], "source": "déclaré par la fiche (ligne 3)"}
    return {"fiche": fiche.name, "jour_fiche": jour.isoformat(), "avant": avant, "genre": t["genre"], "date_match": t["date_match"],
            "adversaire": t["adversaire"], "joueurs": js, "height_eff": {j["nom"]: hauteurs.get(j["nom"], {}) for j in js},
            "adversaires": adversaires, "test": test}


def completer_test(donnees: dict, regles: dict) -> dict:
    """Ajoute au test déclaré ses constantes (agressivité, zone, focus) depuis la file d'expériences (YAML, pas de base)."""
    t = donnees.get("test")
    if not t or "agress_ecran" in t:
        return donnees
    import yaml
    exps = yaml.safe_load((RACINE / regles["experiences"]).read_text(encoding="utf-8"))["experiences"]
    e = next((x for x in exps if x["id"] == t["id"]), None)
    if e:
        joue = (e.get("joue") or {}).get(t["niveau"]) or {}
        if "agress_cran" in joue:
            t["agress_ecran"] = joue["agress_cran"] + 1
        t["zone"] = (e.get("zone") or {}).get(t["niveau"]) or (e.get("constants") or {}).get("zone")
        t["focus"] = (e.get("constants") or {}).get("focus")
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
    if ecarts:
        print(f"FICHE REFUSÉE : {fiche.name} — {len(ecarts)} écart(s)\n{texte_ecarts(ecarts)}")
        return 1
    print(f"FICHE VALIDE : {fiche.name}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
