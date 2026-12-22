"""Compositions de la saison suivante, 4 équipes, et contrôle des règles d'intersaison Hockey Nation (22/12).

Usage : python -I pipelines/intersaison_hockeynation.py [saison]   (décisions : outputs/hockeynation/intersaison-s<saison>.json)
Écrit outputs/hockeynation/briefs/AAAA-MM-JJ-compos-s<saison>.md ; code 1 si une règle est violée. Lecture seule en base.
Règles : 20 par équipe (4 C, 4 LW, 4 RW, 3 LD, 3 RD, 2 G) ; à 21 ans on quitte l'U21 (Farm sinon sortie), à 17 ans l'U17 ;
seul un ELC redescend ; aucune montée FRM cette saison (« monte_plus_tard ») ; un FRM ne se libère
qu'à 25 ans (un contrat Farm signé avant engage jusque-là) ; « a_verifier » = mouvement non sûr ; joueur écarté par les talents (draft_score_hockeynation.ecarte) refusé à l'import.
"""
import datetime as dt
import importlib.util
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
EQUIPES = ("PRO", "FRM", "U21", "U17")
QUOTA = {"C": 4, "LW": 4, "RW": 4, "LD": 3, "RD": 3, "G": 2}
AGE_SORTIE = {"U21": 21, "U17": 17}  # âge en base à partir duquel le joueur quitte l'équipe à la nouvelle saison


def _module(nom):
    spec = importlib.util.spec_from_file_location(nom, RACINE / "pipelines" / f"{nom}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


LEGENDE = "🟦 future star (22 ans au plus) · 🟪 star en devenir (23 à 25 ans), toutes deux à potentiel max 90 ou plus · 🟩 à sa place · 🟥 comble un trou, remplaçable (potentiel max sous 65)"


def couleur(age, pot_max):
    """Repère des tableaux (demande utilisateur du 22/12 ; seuils fixés par Claude, à valider)."""
    if pot_max is None:
        return "⬜"
    if age <= 25 and pot_max >= 90:
        return "🟦" if age <= 22 else "🟪"
    return "🟥" if pot_max < 65 else "🟩"


def trouver(joueurs, nom):
    """Joueur désigné par son nom de famille (ou nom complet) ; None si absent ou ambigu."""
    pris = [j for j in joueurs if j["nom"] == nom or j["nom"].endswith(" " + nom)]
    return pris[0] if len(pris) == 1 else None


def erreurs(joueurs, d):
    out = []
    for cle in ("partent", "monte_pro", "monte_plus_tard", "vers_u21", "farm", "liberes", "a_verifier"):
        for nom in d[cle]:
            j = trouver(joueurs, nom)
            if j is None:
                out.append(f"{cle} : {nom} introuvable ou ambigu")
            elif cle == "monte_pro" and j["equipe"] == "FRM":
                out.append(f"{nom} : un FRM ne monte que la saison prochaine (monte_plus_tard)")
            elif cle == "liberes" and j["equipe"] == "FRM" and j["age"] < 25:
                out.append(f"{nom} : un FRM ne se libère qu'à 25 ans")
            elif cle == "vers_u21" and (not j["elc"] or j["age"] >= AGE_SORTIE["U21"]):
                out.append(f"{nom} ne peut pas redescendre (ELC et 20 ans au plus)")
    return out


def destination(j, d, joueurs):
    """Équipe de la saison suivante, ou None (sortie)."""
    def est(cle):
        return any(trouver(joueurs, n) is j for n in d[cle])
    if est("partent") or est("liberes"):
        return None
    if est("monte_pro") or est("monte_plus_tard"):
        return "PRO"
    if est("vers_u21"):
        return "U21"
    if est("farm"):
        return "FRM"
    if j["equipe"] == "U17" and j.get("nde") and j["age"] >= AGE_SORTIE["U17"]:
        return "U21"  # non draftable : monte d'office
    if j["age"] >= AGE_SORTIE.get(j["equipe"], 99):
        return None
    return j["equipe"]


def composer(joueurs, d):
    res = {e: {"postes": {p: [] for p in QUOTA}, "sorties": [], "surplus": []} for e in EQUIPES}
    pools = {e: [] for e in EQUIPES}
    for j in joueurs:
        e = destination(j, d, joueurs)
        if e is None:
            res[j["equipe"]]["sorties"].append(j["nom"])
        else:
            pools[e].append(j)
    for e in EQUIPES:
        postes = res[e]["postes"]
        # postes uniques d'abord ; un double poste va là où il reste le plus de places
        for j in sorted(pools[e], key=lambda x: (len(x["postes"]), -x["note"], x["nom"])):
            libres = [p for p in j["postes"] if len(postes[p]) < QUOTA[p]]
            if libres:
                p = max(libres, key=lambda p: (QUOTA[p] - len(postes[p]), p == j["poste"]))
                postes[p].append(j)
            else:
                res[e]["surplus"].append(j["nom"])
        res[e]["vides"] = {p: n - len(postes[p]) for p, n in QUOTA.items()}
        for p in QUOTA:
            postes[p].sort(key=lambda x: (-x["note"], x["nom"]))
    return res


def trous_evitables(res, joueurs, d):
    """Une place FRM vide alors qu'un U21 sortant de 21 ans au même poste peut être signé Farm (lineup rentrée > potentiel)."""
    out = []
    for p, n in res["FRM"]["vides"].items():
        noms = [j["nom"] for j in joueurs if j["nom"] in res["U21"]["sorties"] and j["age"] == 21 and p in j["postes"]]
        if n and noms:
            out.append(f"FRM {p} vide évitable : signer en Farm {noms[0]}")
    return out


SEUILS = {"age_depart_pro": 30, "note_montee": 50, "pot_farm": 80, "age_liberation": 25, "pot_liberation": 60}


def proposer(joueurs, signes=()):
    """Décisions d'effectif proposées, sans choix à la main : mêmes données, même résultat.
    Seuils tirés des choix de l'utilisateur du 22/12 (SEUILS), à valider."""
    familles = [j["nom"].split(" ", 1)[-1] for j in joueurs]

    def court(j):
        f = j["nom"].split(" ", 1)[-1]
        return f if trouver(joueurs, f) is j and familles.count(f) == 1 else j["nom"]

    d = {k: [] for k in ("partent", "monte_pro", "monte_plus_tard", "a_verifier", "vers_u21", "farm", "liberes")}
    pot = lambda j: j.get("pot_max") or 0
    partants = [j for j in joueurs if j["equipe"] == "PRO" and j.get("fin_de_contrat") and j["age"] >= SEUILS["age_depart_pro"]]
    d["partent"] = sorted(court(j) for j in partants)
    reste = [j for j in joueurs if j["equipe"] == "PRO" and j not in partants]
    vide = {**d, "partent": []}
    trous = lambda pool: sum(composer(pool, vide)["PRO"]["vides"].values())
    # trou PRO : le meilleur potentiel (note >= 50) qui le bouche, U21 (monte maintenant) ou FRM (la saison d'après) ;
    # un postulant à double poste compte pour le trou qu'il bouche réellement
    cand = sorted((j for j in joueurs if j["equipe"] in ("FRM", "U21") and j["note"] >= SEUILS["note_montee"]),
                  key=lambda j: (-pot(j), -j["note"], j["nom"]))
    for j in cand:
        essai = {**j, "equipe": "PRO", "age": 0}
        if trous(reste + [essai]) < trous(reste):
            reste.append(essai)
            d["monte_pro" if j["equipe"] == "U21" else "monte_plus_tard"].append(court(j))
    d["vers_u21"] = sorted(court(j) for j in joueurs if j["equipe"] == "FRM" and j["elc"] and j["age"] <= 20)
    d["a_verifier"] = list(d["vers_u21"])
    d["liberes"] = sorted(court(j) for j in joueurs if j["equipe"] == "FRM" and j["age"] == SEUILS["age_liberation"]
                          and pot(j) < SEUILS["pot_liberation"])
    sortants = [j for j in joueurs if j["equipe"] == "U21" and j["age"] == AGE_SORTIE["U21"] and court(j) not in d["monte_pro"]]
    d["farm"] = [court(j) for j in sortants if court(j) in signes or pot(j) >= SEUILS["pot_farm"]]
    # trous FRM restants : un U21 sortant au poste vaut mieux qu'une place vide
    for p, n in composer(joueurs, d)["FRM"]["vides"].items():
        cand = sorted((j for j in sortants if p in j["postes"] and court(j) not in d["farm"]), key=lambda j: (-j["note"], j["nom"]))
        d["farm"] += [court(j) for j in cand[:n]]
    d["farm"].sort()
    return d


def lire():
    s = _module("sql")
    q = """select name, team_level, age, main_position, positions::text, rating, elc, talent_strongest::text, talent_weakest,
    (expiring and next_contract_to is null) as fin
    from (select distinct on (player_id) * from silver.hn_players where player_id::text not in
    (select player_id::text from silver.hn_players_gone) order by player_id, as_of desc) q"""
    lignes = s.executer(f"select * from ({q}) t")[1]
    mien = "select distinct name from silver.hn_draft_class where from_my_u17 and season=(select max(season) from silver.hn_draft_class)"
    draftables = {n for n, in s.executer(f"select * from ({mien}) t")[1]}
    assert draftables, "classe de draft illisible : non draftables inconnus"
    pots = dict(s.executer("select * from (select name, pot_max from gold.hn_player_potential) t")[1])
    liste = lambda v: json.loads(v) if isinstance(v, str) else (v or [])
    return [{"nom": n, "equipe": e, "age": int(a), "poste": p, "postes": liste(ps) or [p], "note": int(r or 0),
             "elc": str(elc).lower() in ("t", "true"), "forts": liste(f), "faible": w, "fin_de_contrat": str(fin).lower() in ("t", "true"), "nde": e == "U17" and n not in draftables,
             "pot_max": int(pots[n]) if pots.get(n) not in (None, "") else None}
            for n, e, a, p, ps, r, elc, f, w, fin in lignes]


def import_draft(nom):
    """Motif de refus du joueur d'import choisi, ou None."""
    s = _module("sql")
    q = """with x as (select body from silver.hn_api where route='/draft-center/import-draft' order by captured_at desc limit 1)
    select p->'player'->>'lastname' as n, p->'player'->'positions'->>0 as poste, (p->'player'->'talents')::text as tal
    from x, jsonb_array_elements(x.body->'players') p"""
    d = _module("draft_score_hockeynation")
    for n, poste, tal in s.executer(f"select * from ({q}) t")[1]:
        if n == nom:
            tal = json.loads(tal) if isinstance(tal, str) else (tal or {})
            return None if poste == "G" else d.ecarte(poste, tal.get("strongest"), tal.get("weakest"))
    return "absent de la liste d'import"


def main():
    saison = int(sys.argv[1]) if len(sys.argv) > 1 else 28
    d = json.loads((RACINE / "outputs" / "hockeynation" / f"intersaison-s{saison}.json").read_text(encoding="utf-8"))
    joueurs = lire()
    ko = erreurs(joueurs, d)
    motif = import_draft(d["import"])
    if motif:
        ko.append(f"import {d['import']} : {motif}")
    res = composer(joueurs, d)
    ko += trous_evitables(res, joueurs, d)
    jour = dt.date.today().isoformat()
    md = [f"# Hockey Nation : compositions S{saison} ({jour})", "",
          "20 par équipe (4 C, 4 LW, 4 RW, 3 LD, 3 RD, 2 G). VIDE = à combler (draft, nouveaux U17, échange). "
          "Classement par note.", "", LEGENDE, ""]
    for e in EQUIPES:
        md += [f"## {e}", "", "| Poste | 1 | 2 | 3 | 4 |", "|---|---|---|---|---|"]
        for p, n in QUOTA.items():
            cases = [f"{couleur(x['age'], x['pot_max'])} {x['nom']} ({x['note']})" for x in res[e]["postes"][p]] + ["**VIDE**"] * res[e]["vides"][p]
            md.append(f"| {p} | " + " | ".join(cases + [""] * (4 - n)) + " |")
        md += ["", f"En trop (à échanger) : {', '.join(res[e]['surplus']) or '—'}.",
               f"Sortent : {', '.join(res[e]['sorties']) or '—'}.", ""]
    md += [f"Import : {d['import']}.", "",
           f"Montée l'an prochain (rien à faire aujourd'hui) : {', '.join(d['monte_plus_tard'])}. "
           f"À vérifier l'an prochain : {', '.join(d['a_verifier'])}.", ""]
    (RACINE / "outputs" / "hockeynation" / "briefs" / f"{jour}-compos-s{saison}.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    for k in ko:
        print("RÈGLE VIOLÉE :", k)
    raise SystemExit(1 if ko else 0)


if __name__ == "__main__":
    main()
