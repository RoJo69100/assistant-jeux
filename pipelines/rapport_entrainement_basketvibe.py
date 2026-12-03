"""Rapport d'entraînement BasketVibe généré par le code (étape 1d-ii, 03/12/2026) : l'agent entrainement n'écrit plus ni chiffres
ni conseils.

  python -I pipelines/rapport_entrainement_basketvibe.py [--jour AAAA-MM-JJ] [--sortie chemin.md] [--figer f.json] [--sans-conseils]
  python -I pipelines/rapport_entrainement_basketvibe.py --donnees f.json (données figées)  [--sortie chemin.md]

- Même architecture que rapport_match_basketvibe.py : lire_donnees() seule lecture de la base (et de conseils.yaml), generer() pure,
  fixtures figées (pipelines/jeu_essai/rapport_entrainement/), codes retour 0 rapport, 1 impossible, 2 données illisibles.
- Règles : docs/attentes/jeux/basketvibe.yaml, bloc `rapport_entrainement` (une règle de changement par ligne, avec sa source et sa
  confiance ; aucune ne s'applique : « garder »). Modèle : brief 2026-11-30-entrainement.md.
- Sections : 1. fiche de saisie (réglage actuel de chaque joueur, silver.bv_player_weekly ; décision) ; 2. verdict par joueur
  (gold.bv_training_gains_exact contre attendu = base × potentiel de la semaine précédente × âge × niveau) ; 3. potentiel
  (gold.bv_potential_estimate, confiance) ; 4. conseils jugés et écrits ; 5. limite de saisie.
- Conseils (outputs/basketvibe/conseils.yaml, type g) : un conseil par cycle, critère = gain mesuré au cycle suivant contre attendu
  (± tolérance) pour chaque joueur de moins de 30 ans ; jugé par ce script au cycle suivant.
Sortie : outputs/basketvibe/briefs/<jour>-entrainement.md (lue par aujourdhui_sources.lire_fiche_entrainement et etat_jour).
"""
import datetime as dt
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import conseils_basketvibe as cs  # noqa: E402

RACINE = Path(__file__).resolve().parent.parent
BASE = RACINE / "outputs" / "basketvibe"
CONFIG = RACINE / "docs" / "attentes" / "jeux" / "basketvibe.yaml"
IMPOSSIBLE, ILLISIBLE = 1, 2
SOURCE = "rapport_entrainement_basketvibe.py"
SKILLS = ["two_point", "three_point", "defense", "passing", "ball_handling", "rebounding", "stamina", "athleticism"]
LIB = {"two_point": "2 points", "three_point": "3 points", "defense": "Défense", "passing": "Passes",
       "ball_handling": "Dribble", "rebounding": "Rebond", "stamina": "Endurance", "athleticism": "Athlétisme"}
POSTES = ["PG", "SG", "SF", "PF", "C"]
JOURS = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]


def charger_config(chemin=CONFIG) -> dict:
    import yaml
    return yaml.safe_load(Path(chemin).read_text(encoding="utf-8"))["rapport_entrainement"]


# ---- Outils --------------------------------------------------------------------------------------------------------------------

def nb(x, d=2) -> str:
    if x is None:
        return "inconnu"
    return f"{round(float(x), d):.{d}f}".replace(".", ",").replace("-", "−")


def court(nom: str) -> str:
    return nom.split(" ", 1)[1] if " " in nom else nom


def niveau_mult(v, cfg) -> float:
    """Multiplicateur de niveau [M§8.4] : ×1 sous 70, interpolation linéaire entre paliers (hypothèse du bloc YAML)."""
    p = cfg["niveau_mult"]["paliers"]
    v = float(v)
    if v <= p[0][0]:
        return p[0][1]
    for (a, ma), (b, mb) in zip(p, p[1:]):
        if v <= b:
            return round(ma + (mb - ma) * (v - a) / (b - a), 4)
    return p[-1][1]


def pot_mult(pot, cfg):
    return None if pot is None else cfg["potentiel_mult"]["valeurs"][int(pot) - 1]


def prochain_traitement(jour: dt.date) -> dt.date:
    """Dimanche suivant strictement (traitement du dimanche 04:00 ; le dimanche même, le traitement est passé)."""
    return jour + dt.timedelta(days=(6 - jour.weekday()) or 7)


# ---- Calculs (purs) ------------------------------------------------------------------------------------------------------------

def potentiel_avant(pots: list, nom: str, semaine: str):
    """Potentiel estimé au cycle précédent (dernière semaine < `semaine`) ; None = première mesure."""
    av = [p for p in pots if p["name"] == nom and p["week"] < semaine and p.get("potential_est") is not None]
    return int(max(av, key=lambda p: p["week"])["potential_est"]) if av else None


def attendus(joueur: dict, pot, age_factor, cfg) -> tuple:
    """(attendu principale, attendu secondaire) pour les valeurs avant ; None si potentiel ou facteur d'âge inconnu."""
    m = pot_mult(pot, cfg)
    if m is None or age_factor is None:
        return None, None
    b = cfg["base"]
    return tuple(round(b[k] * m * float(age_factor) * niveau_mult(joueur[f"{k}_avant"], cfg), 3)
                 if joueur.get(f"{k}_avant") is not None else None for k in ("principale", "secondaire"))


def cible(options: list, nom: str, exclus: set, cfg) -> str:
    """Compétence non entraînée de plus grand poids au poste × multiplicateur de niveau (règle `cible` du YAML)."""
    cand = [o for o in options if o["name"] == nom and o["skill"] not in exclus and o["skill"] != "stamina"]
    if not cand:
        return None
    return max(cand, key=lambda o: (float(o["ps_weight"] or 0) * niveau_mult(o["value"], cfg), -float(o["value"])))["skill"]


def decider(j: dict, cfg: dict, options: list) -> dict:
    """Première règle du YAML qui s'applique au joueur : {regle, effet, texte, source, confiance, principale, secondaire}."""
    tol = cfg["tolerance"]["valeur"]
    vals = {k: j.get(f"{k}_actuel") for k in ("principale", "secondaire")}
    for r in cfg["regles"]:
        s = r.get("seuil")
        if r["id"] == "age_30":
            ok = j["age"] is not None and j["age"] >= s
        elif r["id"] == "au_dela_80":
            ok = any(v is not None and v >= s for v in vals.values())
        elif r["id"] == "ecart_gain":
            ok = any(e is not None and abs(e) > tol for e in (j.get("ecart_p"), j.get("ecart_s")))
        elif r["id"] == "entre_75_80":
            ok = any(v is not None and v >= s for v in vals.values())
        elif r["id"] == "defaut":
            ok = True
        else:
            raise ValueError(f"règle inconnue du YAML : {r['id']}")
        if not ok:
            continue
        d = {"regle": r["id"], "effet": r["effet"], "texte": r["texte"], "source": r["source"], "confiance": r["confiance"],
             "principale": j["primary"], "secondaire": j["secondary"]}
        if r["effet"] == "changer":
            haut = {k for k, v in vals.items() if v is not None and v >= s}
            exclus = {j["primary"], j["secondary"]}
            for k in ("principale", "secondaire"):
                if k in haut:
                    c = cible(options, j["name"], exclus, cfg)
                    if c is None:
                        return dict(d, effet="garder", texte=d["texte"] + " ; aucune cible lisible (gold.bv_training_options) : garder")
                    d[k] = c
                    exclus.add(c)
        return d
    raise ValueError("aucune règle « defaut » dans le YAML")


def joueurs(donnees: dict, cfg: dict) -> list:
    """Une ligne par joueur du dernier relevé : réglage actuel, gains de la semaine, attendus, écarts, décision."""
    sem = donnees["semaine"]
    gains = {(g["name"], g["skill"]): g for g in donnees["gains"]}
    pots = donnees["potentiels"]
    res = []
    for p in donnees["reglages"]:
        j = {"name": p["name"], "position": p["position"], "age": p["age"], "primary": p["training_primary"],
             "secondary": p["training_secondary"], "injury": p.get("injury_return_on")}
        for k, sk in (("principale", j["primary"]), ("secondaire", j["secondary"])):
            j[f"{k}_actuel"] = p.get(f"{sk}_exact") if sk else None
            g = gains.get((p["name"], sk))
            j[f"{k}_avant"] = g["v_before"] if g else None
            j[f"{k}_apres"] = g["v_after"] if g else None
            j[f"gain_{k[0]}"] = g["gain"] if g else None
        pe = next((x for x in pots if x["name"] == p["name"] and x["week"] == sem), None)
        j["pot_avant"] = potentiel_avant(pots, p["name"], sem)
        j["att_p"], j["att_s"] = attendus(j, j["pot_avant"], pe and pe.get("age_factor"), cfg)
        j["ecart_p"] = None if j["att_p"] is None or j["gain_p"] is None else round(j["gain_p"] - j["att_p"], 3)
        j["ecart_s"] = None if j["att_s"] is None or j["gain_s"] is None else round(j["gain_s"] - j["att_s"], 3)
        j["decision"] = decider(j, cfg, donnees.get("options", []))
        res.append(j)
    return sorted(res, key=lambda j: (POSTES.index(j["position"]) if j["position"] in POSTES else 9, court(j["name"])))


def potentiels(donnees: dict, cfg: dict) -> list:
    """Par joueur : potentiel (ou 2 valeurs plausibles), confiance, semaines concordantes, source du facteur d'âge."""
    tab, n_min = cfg["potentiel_mult"]["valeurs"], cfg["potentiel"]["semaines_concordantes"]
    res = []
    for nom in sorted({p["name"] for p in donnees["reglages"]}, key=court):
        L = sorted((p for p in donnees["potentiels"] if p["name"] == nom and p.get("potential_est") is not None),
                   key=lambda p: p["week"])
        if not L:
            res.append({"name": nom, "age": None, "valeurs": [], "confiance": "inconnue (aucune mesure)", "n": 0})
            continue
        der = L[-1]
        n = sum(1 for p in L if p["potential_est"] == der["potential_est"])
        med = statistics.median(float(p["implied_mult"]) for p in L)
        vals = [int(der["potential_est"])]
        hyp = "hypothèse" in (der.get("age_factor_source") or "")
        if hyp and n < n_min:  # fiche, Données : âge interpolé → 2 potentiels plausibles, sauf semaines concordantes
            voisin = min((i + 1 for i in range(len(tab)) if i + 1 != vals[0]), key=lambda i: abs(tab[i - 1] - med))
            vals = sorted(vals + [voisin])
        res.append({"name": nom, "age": der["age"], "valeurs": vals, "confiance": der.get("confidence") or "inconnue", "n": n,
                    "semaines": len(L), "mediane": round(med, 3), "source_age": der.get("age_factor_source"),
                    "nouveau": len(L) == 1})
    return res


def brouillon_conseil(J: list, donnees: dict, cfg: dict) -> dict:
    """Conseil du cycle : réglages à saisir et, pour chaque joueur de moins de 30 ans, gain attendu au traitement suivant."""
    tol = cfg["tolerance"]["valeur"]
    ech = prochain_traitement(dt.date.fromisoformat(donnees["jour"]))
    crit = []
    for j in J:
        pe = next((x for x in donnees["potentiels"] if x["name"] == j["name"] and x["week"] == donnees["semaine"]), None)
        pot = pe and pe.get("potential_est")
        if j["decision"]["regle"] == "age_30" or pot is None or pe.get("age_factor") is None:
            continue
        d = j["decision"]
        for k, sk in (("principale", d["principale"]), ("secondaire", d["secondaire"])):
            v = next((o["value"] for o in donnees.get("options", []) if o["name"] == j["name"] and o["skill"] == sk), None) \
                if sk != j.get("primary" if k == "principale" else "secondary") else j.get(f"{k}_actuel")
            if v is None or sk is None:
                continue
            att = round(cfg["base"][k] * pot_mult(pot, cfg) * float(pe["age_factor"]) * niveau_mult(v, cfg), 3)
            crit.append(cs.crit("g", f"|gain − attendu| {k}", "gold.bv_training_gains_exact", "<=", tol, fenetre="cycle suivant",
                                joueur=court(j["name"]), competence=sk, semaine=ech.isoformat(), attendu=att))
    chg = [j for j in J if j["decision"]["effet"] == "changer"]
    texte = (f"Entraînement du {ech:%d/%m} : " + ("garder les " + str(len(J)) + " réglages" if not chg else
             "changer " + ", ".join(f"{court(j['name'])} {LIB.get(j['decision']['principale'])} / {LIB.get(j['decision']['secondaire'])}"
                                    for j in chg) + f", garder les {len(J) - len(chg)} autres")
             + f" ; gain mesuré au traitement du {ech:%d/%m} = attendu ± {nb(tol)} ({SOURCE})")
    return {"reglage": texte, "critere": crit, "echeance": ech.isoformat()}


def verdicts(donnees: dict) -> dict:
    """{id: (statut, détail)} des conseils d'entraînement ouverts dont l'échéance est la semaine mesurée (pur)."""
    d = {"gains": donnees["gains_tous"]}
    return {c["id"]: cs.juger(c, d) for c in donnees["conseils"]}


# ---- Rendu ---------------------------------------------------------------------------------------------------------------------

def generer(donnees: dict, cfg: dict) -> tuple:
    """(code, texte) ; code 1 si aucun relevé ou aucun gain."""
    if not donnees.get("reglages"):
        return IMPOSSIBLE, "RAPPORT D'ENTRAÎNEMENT NON GÉNÉRÉ : aucun relevé hebdomadaire (exporte la page Entraînement après dimanche 04:00)"
    J = joueurs(donnees, cfg)
    jour = dt.date.fromisoformat(donnees["jour"])
    ech = prochain_traitement(jour)
    sem = dt.date.fromisoformat(donnees["semaine"])
    chg = [j for j in J if j["decision"]["effet"] == "changer"]
    L = [f"# Rapport d'entraînement BasketVibe — {jour:%d/%m/%Y} (semaine du {sem:%d/%m})", "",
         f"Généré par `pipelines/{SOURCE}` ; règles : `docs/attentes/jeux/basketvibe.yaml`, bloc `rapport_entrainement`. "
         f"Relevé : `silver.bv_player_weekly` du {donnees['jour_releve']} ; gains : `gold.bv_training_gains_exact`, semaine {donnees['semaine']}.", ""]
    titre = "aucun changement" if not chg else f"{len(chg)} changement(s)"
    L += [f"## 1. Fiche de saisie (aujourd'hui, ordre de l'écran) : {titre}", "",
          "| Poste | Joueur | Principale | Secondaire | Décision |", "|---|---|---|---|---|"]
    for j in J:
        d = j["decision"]
        if d["effet"] == "changer":
            dec = (f"changer : {LIB.get(j['primary'])} / {LIB.get(j['secondary'])} → {LIB.get(d['principale'])} / "
                   f"{LIB.get(d['secondaire'])} ({d['regle']})")
        else:
            dec = f"garder ({d['regle']})"
        L.append(f"| {j['position']} | {court(j['name'])} | {LIB.get(d['principale'], 'inconnu')} | {LIB.get(d['secondaire'], 'inconnu')} | {dec} |")
    L += ["", f"**Limite de saisie : sauvegarder avant {JOURS[ech.weekday()]} {ech:%d/%m} {cfg['saisie']['heure']} (Paris)** "
          f"[{cfg['saisie']['source']}]." + ("" if chg else " Rien à ressaisir : vérifie seulement l'écran."), ""]
    # 2. Verdict
    tol = cfg["tolerance"]["valeur"]
    L += ["## 2. Verdict par joueur", "",
          f"Attendu = base (principale {nb(cfg['base']['principale'], 1)}, secondaire {nb(cfg['base']['secondaire'], 1)}) × potentiel "
          f"estimé au cycle précédent [{cfg['potentiel_mult']['source']}] × facteur d'âge (`gold.bv_potential_estimate`) × niveau "
          f"[{cfg['niveau_mult']['source']}, interpolation : hypothèse]. Tolérance ± {nb(tol)} [{cfg['tolerance']['source']}].", "",
          "| Joueur | Âge | Principale : avant → après (gain) | Attendu | Écart | Secondaire : avant → après (gain) | Attendu | Écart | Règle | Confiance |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for j in J:
        def cel(k, g):
            sk = j["primary" if k == "principale" else "secondary"]
            if j[f"{k}_avant"] is None:
                return f"{LIB.get(sk, 'inconnu')} : gain absent de la semaine"
            return f"{LIB.get(sk)} {nb(j[f'{k}_avant'])} → {nb(j[f'{k}_apres'])} ({'+' if float(g or 0) > 0 else ''}{nb(g, 3)})"
        att = lambda a: "inconnu (première mesure)" if a is None and j["pot_avant"] is None else nb(a, 3)  # noqa: E731
        d = j["decision"]
        L.append(f"| {court(j['name'])} | {j['age']} | {cel('principale', j['gain_p'])} | {att(j['att_p'])} | {nb(j['ecart_p'], 3)} | "
                 f"{cel('secondaire', j['gain_s'])} | {att(j['att_s'])} | {nb(j['ecart_s'], 3)} | {d['regle']} | {d['confiance']} |")
    L += ["", "Règles (la première qui s'applique, dans l'ordre) : "
          + " ; ".join(f"**{r['id']}** {r['texte']} [{r['source']}]" for r in cfg["regles"]) + "."]
    hauts = [f"{court(j['name'])} {LIB.get(j[k[0]])} {nb(j[k[1]], 1)}" for j in J
             for k in (("primary", "principale_actuel"), ("secondary", "secondaire_actuel")) if j[k[1]] is not None and j[k[1]] >= 70]
    L += ["", "Compétences entraînées à 70 ou plus : " + (", ".join(hauts) if hauts else "aucune") + " (`silver.bv_player_weekly`).", ""]
    # 3. Potentiel
    if cfg["potentiel"]["present"]:
        L += ["## 3. Potentiel", "", f"Source : `gold.bv_potential_estimate` ; règle des 2 valeurs plausibles (âge interpolé, moins de "
              f"{cfg['potentiel']['semaines_concordantes']} semaines concordantes) : {cfg['potentiel']['source']}.", "",
              "| Joueur | Âge | Potentiel | Confiance | Semaines concordantes / mesurées | Médiane `implied_mult` | Facteur d'âge |",
              "|---|---|---|---|---|---|---|"]
        for p in potentiels(donnees, cfg):
            v = " ou ".join(map(str, p["valeurs"])) or "inconnu"
            L.append(f"| {court(p['name'])} | {p['age'] if p['age'] is not None else 'inconnu'} | {v}{' (nouveau)' if p.get('nouveau') else ''} | "
                     f"{p['confiance']} | {p['n']} / {p.get('semaines', 0)} | {nb(p.get('mediane'), 3)} | {p.get('source_age') or 'inconnu'} |")
        L.append("")
    # 4. Conseils
    L += ["## 4. Conseils", ""]
    V = verdicts(donnees)
    for c in donnees["conseils"]:
        st, det = V[c["id"]]
        L.append(f"- **{c['id']}** ({c['reglage'][:90]}…) : **{st}**")
        L += [f"  - {t}" for t in det if not t.endswith(": oui")][:12] or ["  - tous les gains dans la tolérance"]
    if not donnees["conseils"]:
        L.append("- Aucun conseil d'entraînement à juger cette semaine.")
    b = brouillon_conseil(J, donnees, cfg)
    L += [f"- Nouveau conseil (écrit dans `outputs/basketvibe/conseils.yaml`) : {b['reglage']} ; {len(b['critere'])} critères machine "
          f"(type g), jugés au traitement du {dt.date.fromisoformat(b['echeance']):%d/%m}.", ""]
    # 5. Ce qui prouverait que j'ai tort
    L += ["## 5. Ce qui prouverait que j'ai tort", "",
          f"- Au relevé suivant, un gain hors de l'attendu ± {nb(tol)} : réglage non sauvegardé, blessure ou potentiel mal estimé "
          "(jugé par ce script, conseil ci-dessus).",
          f"- Changement de saison (+1 an) avant le {ech:%d/%m} : facteur d'âge différent, attendus faux pour tous."]
    return 0, "\n".join(L) + "\n"


# ---- Lecture de la base (seule fonction qui la touche) ------------------------------------------------------------------------

def lire_donnees(jour: dt.date, executer=None, fichier_conseils=None) -> dict:
    """Données du rapport au `jour` (relevés et gains datés d'au plus `jour`) ; dict sérialisable (JSON)."""
    if executer is None:
        import sql as sqlmod
        executer = sqlmod.executer

    def lignes(q):
        cols, rows = executer(q)
        return [dict(zip(cols, r)) for r in rows]

    num = lambda v: None if v is None else float(v) if not isinstance(v, (bool, str)) else v  # noqa: E731
    j = f"'{jour.isoformat()}'"
    s = lignes(f"select max(week)::text as w from gold.bv_training_gains_exact where week <= {j}")
    if not s or not s[0]["w"]:
        raise LookupError(f"aucun gain d'entraînement daté d'au plus le {jour} dans gold.bv_training_gains_exact")
    sem = s[0]["w"][:10]
    w = f"'{sem}'"
    ex = ", ".join(f"{k}_exact" for k in SKILLS)
    # Dernier relevé de la semaine daté d'au plus `jour` ; à défaut (relevé recapturé plus tard), le plus ancien de la semaine.
    reg = lignes(f"select distinct on (player_id) day::text as jr, name, position, age, training_primary, training_secondary, "
                 f"injury_return_on::text, {ex} from silver.bv_player_weekly where week = {w} "
                 f"order by player_id, (day <= {j}) desc, case when day <= {j} then day end desc nulls last, day")
    jr = max((r.pop("jr") for r in reg), default=None)
    reg = [{k: (num(v) if k.endswith("_exact") or k == "age" else v) for k, v in r.items()} for r in reg]
    for r in reg:
        r["age"] = int(r["age"]) if r["age"] is not None else None
    gt = lignes("select week::text, name, skill, v_before, v_after, gain from gold.bv_training_gains_exact "
                f"where week <= {w} and week >= ({w}::date - 14) and (skill = training_primary or skill = training_secondary)")
    gt = [{"week": r["week"][:10], "name": r["name"], "skill": r["skill"], "v_before": num(r["v_before"]), "v_after": num(r["v_after"]),
           "gain": num(r["gain"])} for r in gt]
    pots = lignes("select week::text, name, age, potential_est, implied_mult, age_factor, age_factor_source, distance_to_table, "
                  f"confidence from gold.bv_potential_estimate where week <= {w}")
    pots = [{k: (v[:10] if k == "week" else int(v) if k in ("age", "potential_est") and v is not None
                 else v if k in ("name", "age_factor_source", "confidence") else num(v)) for k, v in r.items()} for r in pots]
    opts = [{"name": r["name"], "skill": r["skill"], "value": num(r["value"]), "ps_weight": num(r["ps_weight"])}
            for r in lignes("select name, skill, value, ps_weight from gold.bv_training_options")]
    ouverts = [c for c in cs.charger(fichier_conseils or cs.FICHIER)
               if c["statut"] == "ouvert" and c.get("source") == SOURCE and str(c.get("echeance"))[:10] <= sem
               and isinstance(c["critere"], list)]
    return {"jour": jour.isoformat(), "semaine": sem, "jour_releve": jr, "reglages": reg,
            "gains": [g for g in gt if g["week"] == sem], "gains_tous": gt, "potentiels": pots, "options": opts, "conseils": ouverts}


def ecrire_conseils(donnees: dict, cfg: dict, date: str, fichier=None) -> tuple:
    """Juge les conseils ouverts (échéance atteinte) puis écrit le conseil du cycle (idempotent : même échéance = remplacé)."""
    fichier = fichier or cs.FICHIER
    V = verdicts(donnees)
    if V:
        cs.appliquer(V, date, fichier)
    b = brouillon_conseil(joueurs(donnees, cfg), donnees, cfg)
    if not b["critere"]:  # aucun attendu calculable (potentiel ou facteur d'âge absents) : pas de conseil sans critère machine
        return V, None
    tous = cs.charger(fichier)
    meme = next((c for c in tous if c["statut"] == "ouvert" and c.get("source") == SOURCE and c.get("echeance") == b["echeance"]), None)
    if meme:
        meme.update(reglage=b["reglage"], critere=b["critere"], date=date)
        cs.ecrire(tous, fichier)
        return V, meme["id"]
    return V, cs.ajouter(b["reglage"], b["critere"], SOURCE, date, echeance=b["echeance"], fichier=fichier)


def chemin_sortie(donnees: dict, base=BASE) -> Path:
    return Path(base) / "briefs" / f"{donnees['jour']}-entrainement.md"


def main(argv) -> int:
    opt = lambda k: argv[argv.index(k) + 1] if k in argv else None  # noqa: E731
    from heure_paris import paris
    if opt("--donnees"):
        donnees = json.loads(Path(opt("--donnees")).read_text(encoding="utf-8"))
    else:
        try:
            donnees = lire_donnees(dt.date.fromisoformat(opt("--jour")) if opt("--jour") else paris().date())
        except LookupError as x:
            print(f"RAPPORT D'ENTRAÎNEMENT NON GÉNÉRÉ : {x}")
            return IMPOSSIBLE
        except BaseException as x:  # noqa: BLE001 - SystemExit de sql.py sans accès
            print(f"RAPPORT D'ENTRAÎNEMENT NON GÉNÉRÉ : données illisibles ({str(x)[:160]})")
            return ILLISIBLE
    if opt("--figer"):
        Path(opt("--figer")).write_text(json.dumps(donnees, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    cfg = charger_config()
    code, texte = generer(donnees, cfg)
    if code:
        print(texte)
        return code
    if not opt("--donnees") and "--sans-conseils" not in argv:
        V, cid = ecrire_conseils(donnees, cfg, paris().strftime("%Y-%m-%d"))
        print("conseils jugés : " + (", ".join(f"{k} {v[0]}" for k, v in V.items()) or "aucun") + f" ; conseil du cycle : {cid}")
    sortie = Path(opt("--sortie")) if opt("--sortie") else chemin_sortie(donnees)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(texte, encoding="utf-8")
    print(sortie.relative_to(RACINE) if sortie.is_relative_to(RACINE) else sortie)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
