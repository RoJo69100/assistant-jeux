"""Étiquettes `[expérience=<id>:<niveau>]` déduites des données (18/11) : python -I pipelines/experiences_deduites.py [--ecrire]

Un amical joué (gold.bv_amical_reglage) depuis `debut` reçoit une ligne au registre `outputs/basketvibe/fait-<jour du match>.md`
quand : (1) son écran sauvegardé est contrôlé en base (gold.bv_saisie_joueurs, kind amical, sauvegarde_match vrai sur
toutes les lignes du fixture) ; (2) au plus une dimension du réglage joué diffère du `neutre` du YAML ; (3) cette dimension
(ou, tout neutre, l'expérience en cours) correspond à un niveau du YAML. Deux dimensions modifiées : aucune ligne.
Source écrite : « déduit de l'écran sauvegardé et du réglage joué ». Sans --ecrire : affiche seulement. Idempotent.
15/12 : ces balises ne sont plus qu'une annotation. Ce qui COMPTE pour une expérience est `compter()` (réglage joué en base,
version du moteur, sans `debut` ni ordre de file), seule fonction lue par la porte matchengine et le que-faire.
Tests : test_experiences_deduites.py.
"""
import datetime as dt
import importlib.util
import re
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
BASE = RACINE / "outputs/basketvibe"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from aujourdhui_sources import FICHIER_EXPERIENCES, lire_experiences  # noqa: E402

SOURCE = "déduit de l'écran sauvegardé et du réglage joué"
DIMS = ("agress", "zone", "tir", "primary")


def valeurs(a: dict) -> dict:
    """Valeur de chaque dimension pour une ligne de gold.bv_amical_reglage."""
    return {"agress": a.get("agress_cran") if a.get("agress_uniforme") in (True, "True", "true") else None,
            "zone": a.get("zone"), "tir": int(a.get("tir_cran4_joueurs") or 0), "primary": int(a.get("primary_quarts") or 0)}


def ecarts(v: dict, neutre: dict) -> set:
    """Dimensions qui diffèrent du neutre."""
    d = set()
    if v["agress"] is None or int(v["agress"]) != int(neutre["agress_cran"]):
        d.add("agress")
    if v["zone"] != neutre["zone"]:
        d.add("zone")
    if v["tir"] > int(neutre["tir_cran4_max"]):
        d.add("tir")
    if v["primary"] > int(neutre["primary_quarts_max"]):
        d.add("primary")
    return d


def specs(exp: dict) -> dict:
    """{niveau: [(dimension, test)]} pour les niveaux vérifiables d'une expérience (`joue` ou `zone`)."""
    res = {}
    for niv, j in (exp.get("joue") or {}).items():
        c = []
        if "agress_cran" in j:
            c.append(("agress", lambda v, x=int(j["agress_cran"]): v is not None and int(v) == x))
        if "tir_cran4_min" in j:
            c.append(("tir", lambda v, x=int(j["tir_cran4_min"]): v >= x))
        if "primary_quarts_min" in j:
            c.append(("primary", lambda v, x=int(j["primary_quarts_min"]): v >= x))
        if c:
            res[str(niv)] = c
    for niv, z in (exp.get("zone") or {}).items():
        res.setdefault(str(niv), []).append(("zone", lambda v, x=z: v == x))
    return res


def en_cours(file: list, comptes: dict):
    for e in file:
        if comptes.get(e["id"], 0) < int(e.get("amicaux_vises") or 0):
            return e["id"]
    return None


def etiqueter(a: dict, file: list, neutre: dict, comptes: dict):
    """(id, niveau) ou None pour un amical déjà contrôlé (écran sauvegardé)."""
    v = valeurs(a)
    d = ecarts(v, neutre)
    if len(d) > 1:
        return None
    cands = []
    for e in file:
        for niv, conds in specs(e).items():
            dims = {k for k, _ in conds}
            if d <= dims and all(t(v[k]) for k, t in conds):
                cands.append((e["id"], niv))
    if not d:  # tout neutre : seulement l'expérience en cours, à son niveau neutre
        cur = en_cours(file, comptes)
        cands = [c for c in cands if c[0] == cur]
    return cands[0] if len({c[0] for c in cands}) == 1 and len(cands) == 1 else None


# ---- Compteur unique (15/12, Match Engine étape 1, point 3) ------------------------------------------------------------------
# Un amical compte pour une expérience selon le réglage RÉELLEMENT JOUÉ en base (gold.bv_amical_reglage, tiré de
# silver.bv_match_tactics), jamais selon une ligne du registre (la balise n'est plus qu'une annotation). Pas de `debut`, pas de
# « au plus une dimension ≠ neutre », pas d'ordre entre expériences : un même amical peut servir E1, E5, E2, E3 et E4 ; l'effet
# d'une dimension est séparé des autres à l'analyse (pipelines/etudes/amicaux_tous.py). Gardé : la dimension de l'expérience doit
# être lisible au niveau du match (E1 : agressivité uniforme sur nos cinq ; E5 : une seule zone ; E3 : Primary aux 4 quarts ou à
# aucun), et chaque amical porte sa version du moteur (groupe()) : deux versions ne sont jamais dans le même effectif ; un amical
# de version non prouvée (version_incertaine) a son propre groupe. Seule fonction lue par la porte matchengine
# (pipelines/avancement.py) et par la ligne d'état du que-faire (pipelines/aujourdhui.py).

def _groupe_amical(jour):
    """Groupe de moteur de l'amical ; « vA ou vB amical (non prouvé) » dans une fenêtre incertaine (lue dans le YAML, 28/12)."""
    import etude_evenements_basketvibe as ev  # import tardif : pandas n'est chargé qu'ici
    if not ev.version_incertaine("friendly", jour):
        return ev.groupe("friendly", jour)
    j = str(jour)[:10]
    suivante = next(v for deb, v, inc in ev.versions()["amical"] if inc and inc <= j < deb)
    return f"{ev.groupe('friendly', jour).split()[0]} ou {suivante} amical (non prouvé)"


def ordre_versions(lignes: list) -> list:
    """Groupes présents dans les lignes comptées, dans l'ordre des versions."""
    return sorted({l["version"] for l in lignes if l.get("version")}, key=lambda g: (int(g.split()[0][1:]), " ou " in g))


def niveaux_joues(a: dict, file: list, neutre: dict) -> list:
    """[(id, niveau)] servis par le réglage joué `a` (ligne de gold.bv_amical_reglage)."""
    v = valeurs(a)
    res = []
    for e in file:
        joue, zones = e.get("joue") or {}, e.get("zone") or {}
        cles = {k for j in joue.values() for k in (j or {})}
        if zones:
            niv = next((n for n, z in zones.items() if z == v["zone"]), None)
            if niv:
                res.append((e["id"], str(niv)))
        elif "agress_cran" in cles:
            if v["agress"] is not None:
                niv = next((n for n, j in joue.items() if int(j.get("agress_cran", -1)) == int(v["agress"])), None)
                res.append((e["id"], str(niv) if niv else f"cran {int(v['agress'])}"))
        elif "tir_cran4_min" in cles:
            mini = min(int(j["tir_cran4_min"]) for j in joue.values() if "tir_cran4_min" in j)
            ref = next((n for n in e.get("niveaux") or {} if n not in joue), None)
            if v["tir"] >= mini:
                res.append((e["id"], next(str(n) for n, j in joue.items() if "tir_cran4_min" in j)))
            elif ref and v["tir"] <= int(neutre["tir_cran4_max"]):
                res.append((e["id"], str(ref)))
        elif "primary_quarts_min" in cles:
            mini = min(int(j["primary_quarts_min"]) for j in joue.values() if "primary_quarts_min" in j)
            ref = next((n for n in e.get("niveaux") or {} if n not in joue), None)
            if v["primary"] >= mini:
                res.append((e["id"], next(str(n) for n, j in joue.items() if "primary_quarts_min" in j)))
            elif ref and v["primary"] <= int(neutre["primary_quarts_max"]):
                res.append((e["id"], str(ref)))
        else:  # E4 : réglage habituel, tout amical joué sert
            res.append((e["id"], str((e.get("ordre") or ["habituel"])[0])))
    return res


def compter(amicaux: list, conf: dict) -> list:
    """Compteur unique : une ligne par amical joué avec ses réglages en base, [{'fixture_id', 'jour', 'opponent', 'version',
    'comptes': [(id, niveau)]}], triée par jour. `amicaux` = lignes de gold.bv_amical_reglage."""
    res = []
    for a in sorted(amicaux or [], key=lambda x: str(x["match_day"])):
        jour = dt.date.fromisoformat(str(a["match_day"])[:10])
        res.append({"fixture_id": str(a["fixture_id"]), "jour": jour, "opponent": a.get("opponent"), "version": _groupe_amical(jour),
                    "comptes": niveaux_joues(a, conf["experiences"], conf["neutre"])})
    return res


def effectifs(lignes: list) -> dict:
    """{id: {version: {niveau: n}}} : effectif de chaque niveau, version par version (jamais deux versions ensemble)."""
    res = {}
    for l in lignes:
        for i, niv in l["comptes"]:
            d = res.setdefault(i, {}).setdefault(l["version"], {})
            d[niv] = d.get(niv, 0) + 1
    return res


def besoin(e: dict) -> dict:
    """{niveau: n} visé par niveau : `amicaux_vises` réparti selon `ordre` (E1 A, B, A, B → A 2, B 2)."""
    ordre, n = e.get("ordre") or [], int(e.get("amicaux_vises") or 0)
    res = {}
    for k in range(n):
        if ordre:
            res[str(ordre[k % len(ordre)])] = res.get(str(ordre[k % len(ordre)]), 0) + 1
    return res


def etat(e: dict, lignes: list, version: str) -> dict:
    """État d'une expérience dans `version` : {'version', 'par_niveau', 'utiles', 'vises', 'manque'} ; utiles = somme, niveau par
    niveau, du compté plafonné au visé ; manque = premier niveau de `ordre` sous son visé (None : expérience complète)."""
    par = effectifs(lignes).get(e["id"], {}).get(version, {})
    b = besoin(e)
    manque = next((str(n) for n in (e.get("ordre") or []) if par.get(str(n), 0) < b.get(str(n), 0)), None)
    return {"version": version, "par_niveau": par, "utiles": sum(min(par.get(n, 0), k) for n, k in b.items()),
            "vises": int(e.get("amicaux_vises") or 0), "manque": manque}


def texte_etat(e: dict, s: dict) -> str:
    """Ligne d'état du que-faire et preuve de la porte : « E1 : 2 vérifiés sur 4 (v6 amical, réglage joué en base : A 5, B 0 ;
    manque B) »."""
    par = ", ".join(f"{n} {s['par_niveau'].get(n, 0)}" for n in sorted(set(besoin(e)) | set(s["par_niveau"])))
    return (f"{e['id']} : {s['utiles']} vérifié{'s' if s['utiles'] > 1 else ''} sur {s['vises']} ({s['version']}, réglage joué en "
            f"base : {par or 'aucun'}" + (f" ; manque {s['manque']}" if s["manque"] else " ; complète") + ")")


def version_amical(jour) -> str:
    """Groupe des amicaux joués `jour` (version en vigueur, ou « non prouvé »)."""
    return _groupe_amical(jour)


# Colonnes de gold.bv_amical_reglage lues par compter() ; même requête pour la porte matchengine et le que-faire.
REQUETE_REGLAGE = ("select fixture_id::text as fixture_id, match_day, opponent, agress_uniforme, agress_cran, zone, "
                   "tir_cran4_joueurs, primary_quarts from gold.bv_amical_reglage")


def etats(amicaux: list, conf: dict, jour) -> dict:
    """Compteur corrigé du jour, SEULE fonction lue par la porte matchengine (avancement.py) et la ligne d'état du que-faire
    (aujourdhui.plan) : {id: {'etat': etat(), 'texte': texte_etat()}} dans la version des amicaux joués `jour`.
    `conf` = YAML d'expériences (clé `experiences`) ou lire_experiences (clé `file`), avec `neutre`."""
    neutre = conf.get("neutre")
    if not neutre:  # experiences construites à la main (tests, anciens appelants) : neutre du YAML
        import yaml
        neutre = (yaml.safe_load(FICHIER_EXPERIENCES.read_text(encoding="utf-8")) or {}).get("neutre") or {}
    c = {"experiences": conf.get("experiences") or conf.get("file") or [], "neutre": neutre}
    lignes = compter(amicaux, c)
    v = version_amical(jour)
    res = {}
    for e in c["experiences"]:
        s = etat(e, lignes, v)
        res[e["id"]] = {"etat": s, "texte": texte_etat(e, s)}
    return res


# ---- Niveau à jouer (15/12, règle N_MAX_A_JOUER, décidée par Claude, déléguée par l'utilisateur) -----------------------------
# SEULE fonction qui choisit l'expérience et le niveau du prochain amical : lue par aujourdhui.test_en_cours (que-faire, fiche
# d'amical, validateur), par revue_hebdo.py et par la ligne « Match Engine » du plan court. Règle et valeurs : YAML d'expériences
# (N_MAX_A_JOUER, n_requis de chaque expérience, étude docs/etudes/2026-12-15-amicaux-tous.md).

def _conf_yaml() -> dict:
    import yaml
    return yaml.safe_load(FICHIER_EXPERIENCES.read_text(encoding="utf-8")) or {}


def n_max_a_jouer(conf: dict):
    """N_MAX_A_JOUER de `conf`, sinon du YAML ; None si absent (aucun filtre)."""
    v = (conf or {}).get("N_MAX_A_JOUER")
    if v is None:
        v = _conf_yaml().get("N_MAX_A_JOUER")
    if v is None:
        return None
    return int(v["valeur"] if isinstance(v, dict) else v)


def _nombre(n: int) -> str:
    return f"{int(n):,}".replace(",", " ")


def texte_requis(e: dict) -> str:
    """« n requis ≈ 352 (v5 amical) », « n requis > 1 000 (v5 amical) » ou « n requis non estimé »."""
    r = e.get("n_requis") or {}
    if r.get("n") is None:
        return "n requis non estimé"
    return f"n requis {'>' if r.get('plus_de') else '≈'} {_nombre(r['n'])} ({r.get('version') or 'version inconnue'})"


def statut(e: dict, s: dict, n_max) -> dict:
    """Statut d'une expérience dans la version de `s` (etat()) : {'statut', 'restant', 'niveau', 'texte'}.
    restant = n_requis − amicaux comptés à ses niveaux dans cette version (None : n requis non estimé).
    statut : non_concluable (restant > n_max), a_conclure (restant ≤ 0 ; sans n requis : visé atteint), servi (`servi_par_la_base`), a_jouer.
    niveau : sans n requis, le manque de `ordre` ; sinon un niveau à 1 match au plus (variance non estimable, ordre puis fichier),
    sinon le niveau le moins joué."""
    niveaux = [str(n) for n in (e.get("niveaux") or {})]
    par = s["par_niveau"]
    r = e.get("n_requis") or {}
    restant = None if r.get("n") is None else int(r["n"]) - sum(par.get(n, 0) for n in niveaux)
    if restant is not None and n_max is not None and restant > n_max:
        st = "non_concluable"
    elif (restant is not None and restant <= 0) or (restant is None and s["manque"] is None):
        st = "a_conclure"
    else:
        st = "a_jouer"
    if restant is None:
        niveau = s["manque"]
    else:
        rang = [str(n) for n in (e.get("ordre") or [])] + niveaux
        peu = sorted((n for n in niveaux if par.get(n, 0) <= 1), key=rang.index)
        niveau = peu[0] if peu else min(niveaux, key=lambda n: (par.get(n, 0), rang.index(n)))
    compte = ", ".join(f"{n} {par.get(n, 0)}" for n in niveaux)
    if st == "a_jouer" and e.get("servi_par_la_base"):  # 28/12 : nos réglages de ligue jouent déjà ce niveau, rien à tester en plus
        st = "servi"
    if st == "non_concluable":
        texte = f"{e['id']} non concluable par amicaux : {texte_requis(e)}"
    elif restant is None:
        texte = f"{e['id']} : {compte} ({s['version']}) ; {texte_requis(e)}"
    else:
        texte = f"{e['id']} : {compte} ({s['version']}) ; {texte_requis(e)}, reste ≈ {max(restant, 0)}"
    return {"statut": st, "restant": restant, "niveau": niveau if st == "a_jouer" else None, "texte": texte}


def choix(amicaux: list, conf: dict, jour) -> dict:
    """Décision du prochain amical (joué `jour`) : {'version', 'etats': etats(), 'statuts': {id: statut()}, 'propose': (id,
    niveau) | None}. `amicaux` = amicaux joués AVANT cet amical. Proposée : statut a_jouer au plus petit restant (sans n requis :
    après les autres, dans l'ordre du fichier) ; None si la file est fermée (`tests_en_pause` du yaml, 28/12)."""
    st = etats(amicaux, conf, jour)
    file = (conf or {}).get("experiences") or (conf or {}).get("file") or []
    nm = n_max_a_jouer(conf)
    statuts = {e["id"]: statut(e, st[e["id"]]["etat"], nm) for e in file}
    cands = [(statuts[e["id"]]["restant"] is None, statuts[e["id"]]["restant"] or 0, i, e["id"])
             for i, e in enumerate(file) if statuts[e["id"]]["statut"] == "a_jouer" and statuts[e["id"]]["niveau"]]
    p = min(cands)[3] if cands and not (conf or {}).get("tests_en_pause") else None
    return {"version": version_amical(jour), "etats": st, "statuts": statuts, "fichier": {e["id"]: e for e in file},
            "propose": (p, statuts[p]["niveau"]) if p else None}


def plan(amicaux: list, controles: set, conf: dict, faits: list) -> list:
    """Lignes à écrire, dans l'ordre des matchs : [{'jour', 'cle', 'id', 'niveau', 'opponent'}]."""
    file, neutre, debut = conf["experiences"], conf["neutre"], conf.get("debut")
    debut = dt.date.fromisoformat(str(debut)) if debut else None
    comptes = {}
    deja = set()
    vus = set()
    for n, f in enumerate(faits):
        c = f.get("cle")
        k = (f["id"], c["nom"].lower(), c["date"]) if c else n  # sans clé : chaque ligne compte (comme avant)
        if k not in vus:  # 15/12 : une ligne répétée (5 fois pour le 18/11) ne compte qu'une fois
            vus.add(k)
            comptes[f["id"]] = comptes.get(f["id"], 0) + 1
        if c:
            deja.add((c["nom"].lower(), c["date"]))
    res = []
    for a in sorted(amicaux, key=lambda x: str(x["match_day"])):
        jour = dt.date.fromisoformat(str(a["match_day"])[:10])
        if (debut and jour < debut) or str(a["fixture_id"]) not in controles:
            continue
        if (str(a["opponent"]).lower(), jour) in deja:
            continue
        e = etiqueter(a, file, neutre, comptes)
        if e:
            comptes[e[0]] = comptes.get(e[0], 0) + 1
            res.append({"jour": jour, "cle": f"{a['opponent']} {jour:%d/%m}", "id": e[0], "niveau": e[1],
                        "opponent": a["opponent"]})
    return res


def ligne(p: dict, quand: str) -> str:
    return (f"- [{quand}] [clé={p['cle']}] Amical joué contre {p['opponent']} ({p['jour']:%d/%m}) "
            f"[expérience={p['id']}:{p['niveau']}] — source : {SOURCE}")


def ecrire(lignes_plan: list, base: Path, quand: str) -> None:
    for p in lignes_plan:
        f = base / f"fait-{p['jour'].isoformat()}.md"
        texte = f.read_text(encoding="utf-8") if f.is_file() else ""
        if f"[clé={p['cle']}]" in texte and "[expérience=" in texte:
            continue
        f.write_text(texte + ("" if not texte or texte.endswith("\n") else "\n") + ligne(p, quand) + "\n", encoding="utf-8")


def charger_sql():
    spec = importlib.util.spec_from_file_location("sqlmod", Path(__file__).resolve().parent / "sql.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.executer


def dicts(r):
    cols, rows = r
    return [r if isinstance(r, dict) else dict(zip(cols, r)) for r in rows]


def main() -> int:
    import yaml
    conf = yaml.safe_load(FICHIER_EXPERIENCES.read_text(encoding="utf-8"))
    executer = charger_sql()
    amicaux = dicts(executer("select fixture_id::text as fixture_id, match_day, opponent, agress_uniforme, agress_cran, "
                             "zone, tir_cran4_joueurs, primary_quarts from gold.bv_amical_reglage"))
    controles = {str(x["fixture_id"]) for x in dicts(executer(
        "select fixture_id from gold.bv_saisie_joueurs where kind = 'amical' group by fixture_id "
        "having bool_and(sauvegarde_match)"))}
    hp = __import__("subprocess").run([sys.executable, "-I", str(RACINE / "pipelines/heure_paris.py")],
                                      capture_output=True, text=True).stdout
    m = re.search(r"(\d{2})/(\d{2})/\d{4} (\d{2}:\d{2})", hp)
    quand = f"déduit le {m.group(1)}/{m.group(2)} {m.group(3)} Paris" if m else "déduit"
    aujourd = dt.date.fromisoformat(f"{hp.split('/')[2][:4]}-{m.group(2)}-{m.group(1)}") if m else dt.date.today()
    faits = (lire_experiences(BASE, aujourd) or {}).get("faits", [])
    p = plan(amicaux, controles, conf, faits)
    for x in p:
        print(f"fait-{x['jour'].isoformat()}.md : {ligne(x, quand)}")
    print(f"{len(p)} amical(s) étiqueté(s)")
    if "--ecrire" in sys.argv:
        ecrire(p, BASE, quand)
    return 0


if __name__ == "__main__":
    sys.exit(main())
