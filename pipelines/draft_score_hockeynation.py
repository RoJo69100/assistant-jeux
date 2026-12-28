"""Classement des cibles de draft Hockey Nation (consigne du 22/12).

Usage : python -I pipelines/draft_score_hockeynation.py [--gardien]
Score sur 100 = 30 potentiel + 50 stats U17 + 20 besoin au poste (« plus de stats », utilisateur, 22/12).
- potentiel : rang centile du milieu (pot_min, pot_max plafonné à 100) de gold.hn_potential ; inconnu = 0,30.
- stats : rang centile des points par match, attaquants et défenseurs classés à part.
- besoin : moins nous avons de joueurs de 27 ans ou moins avec pot_max >= 75 au poste, plus il est haut.
Gardiens écartés (Kovalev, Lauper, Sluka, Signer). Le club d'origine du joueur ne compte pas.
Talents (règle utilisateur du 22/12) : écarté si le talent faible est DEF (défenseur) ou SHO/PAS (attaquant), ou si
aucun des 2 talents forts n'est une compétence clé du poste (clés : skill hockeynation-joueurs, hypothèse). Talents non vus = gardé, signalé, classé après les talents vérifiés.
Aucune limite de rang (utilisateur, 22/12) : une seule liste ordonnée, les conformes à gros potentiel en tête. Lecture seule.
"""
import importlib.util
import json
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location("s", Path(__file__).resolve().parent / "sql.py")
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)

GROS = 90  # potentiel max à partir duquel un joueur conforme passe devant, quel que soit son rang (seuil à valider)
POSTES = ("LW", "C", "RW", "LD", "RD")
CLES = {"LW": {"SHO", "PAS", "SKA"}, "RW": {"SHO", "PAS", "SKA"}, "C": {"SHO", "PAS", "SKA", "FOF"},
        "LD": {"DEF", "CHK", "SKA"}, "RD": {"DEF", "CHK", "SKA"}}


def ecarte(poste, forts, faible):
    """Motif d'élimination, ou None. Talents inconnus : None."""
    if not forts or not faible:
        return None
    if faible in ({"DEF"} if poste in ("LD", "RD") else {"SHO", "PAS"}):
        return f"faible {faible}"
    if not CLES[poste] & set(forts):
        return "aucun talent fort clé"
    return None

MES_CHOIX = """select league_id::text, overall_rank from silver.hn_draft_picks
where day=(select max(day) from silver.hn_draft_picks) order by 1, 2"""
CLASSE = """with c as (select * from silver.hn_draft_class where season=(select max(season) from silver.hn_draft_class) and endpoint ilike '%@LIGUE%'
  and day=(select max(day) from silver.hn_draft_class where season=(select max(season) from silver.hn_draft_class) and endpoint ilike '%@LIGUE%')),
st as (select player_id, sum((e->>'played')::int) gp, sum((e->>'points')::int) pts from c, jsonb_array_elements(c.stats) e group by 1)
select c.draft_rank, c.name, c.main_position, round(st.pts::numeric/nullif(st.gp,0),2) as ppm, p.pot_min, p.pot_max, c.talents
from c left join st using (player_id)
left join lateral gold.hn_potential(c.skills, c.talents, c.rating) p on c.rating is not null and c.talents is not null
where c.main_position <> 'G' order by c.draft_rank, c.name"""
GARDIENS = """select draft_rank, name, talents->>'weakest' as faible from silver.hn_draft_class
where season=(select max(season) from silver.hn_draft_class) and main_position='G' and endpoint ilike '%@LIGUE%'
  and day=(select max(day) from silver.hn_draft_class where endpoint ilike '%@LIGUE%') order by draft_rank, name"""
IMPORT = """with x as (select body from silver.hn_api where route='/draft-center/import-draft' order by captured_at desc limit 1)
select p->>'lastname' as nom, p->'positions'->>0 as poste, (p->>'rating')::int as note,
  (p->'talents'->'strongest')::text as forts, p->'talents'->>'weakest' as faible
from x, jsonb_array_elements(x.body->'players') e, lateral (select e->'player' as p) z order by 1"""
EFFECTIF = "select poste, count(*) as n from gold.hn_player_potential where age <= 27 and pot_max >= 75 group by 1"


def pot_max(l):
    return int(l[5].split("-")[1]) if "-" in l[5] else 0


def ordre(lignes):
    """Conformes seulement : gros potentiel d'abord, puis talents vus, puis score. Le rang ne limite rien."""
    return sorted((l for l in lignes if not l[7]), key=lambda l: (pot_max(l) >= GROS, l[6] != "non vus", l[0]), reverse=True)


def par_choix(ordonnes, choix, premier=None):
    """3 cibles par choix (règles utilisateur du 22/12). Premier de nos choix : une « chance » classée avant et deux
    4 à 30 rangs après. Ensuite : classés au moins au numéro du choix (30 rangs de plus au maximum jusqu'au n° 28),
    les remplaçants du choix précédent d'abord, puis l'ordre de `ordre`. Ni les joueurs du premier choix ni une
    ancienne cible 1 ne reviennent."""
    premier = choix[0] if premier is None else premier
    res, exclus, avant = {}, set(), []

    def libres(bas, haut, deja):
        return [l for l in ordonnes if l[2] not in exclus and l not in deja and bas <= l[1] <= haut]

    for c in choix:
        bas = c + 4 if c == premier else c
        haut = c + 30 if c <= 28 else 999
        ids = libres(0, c + 3, [])[:1] if c == premier else []
        ids += [l for l in avant if l[2] not in exclus and bas <= l[1] <= haut]
        ids += libres(bas, haut, ids)[:max(0, 3 - len(ids))]
        ids += libres(bas, 999, ids)[:max(0, 3 - len(ids))]
        res[c] = ids[:3]
        exclus |= {l[2] for l in (res[c] if c == premier else res[c][:1])}
        avant = res[c][1:]
    return res


def verifier(draft):
    """Contrôle d'une liste retenue {numéro: ["Nom POSTE (rang)", …]} ; rend les règles violées."""
    out = []
    lignes = sorted(((int(n), c) for n, c in draft.items()))
    unes = [c[0] for _, c in lignes]
    if len(set(unes)) != len(unes):
        out.append("un même joueur est cible 1 de deux choix")
    manque = {"LD", "RD", "G"} - {c.split()[-2] for c in unes}
    if manque:
        out.append(f"poste sans cible 1 : {', '.join(sorted(manque))}")
    for n, c in lignes[1:]:
        if int(c[0].split("(")[1][:-1]) < n - 5:
            out.append(f"choix {n} : cible 1 classée trop haut, sans doute déjà prise")
    avant = set()
    for n, c in lignes:
        paires = {(x, y) for i, x in enumerate(c) for y in c[i + 1:] if x.split()[-2] != "G"}
        out += [f"choix {n} : ordre contraire à un autre choix entre {x} et {y}" for x, y in paires if (y, x) in avant]
        avant |= paires
    return out


def centile(v, serie):
    return sum(x <= v for x in serie) / len(serie)


def famille(nom):
    return nom.split(" ", 1)[-1]


def lignes_de(joueurs, nb):
    """(score, rang, nom, poste, pts/match, potentiel, talents, motif d'élimination) pour chaque joueur de champ."""
    besoin = besoins(nb)
    milieu = lambda j: (j[4] + min(j[5], 100)) / 2 if j[4] is not None else None
    pots = [milieu(j) for j in joueurs if milieu(j) is not None]
    stats = {g: [float(j[3]) for j in joueurs if j[3] is not None and (j[2] in ("LD", "RD")) == g] for g in (True, False)}
    out = []
    for j in joueurs:
        rang, nom, poste, ppm = j[:4]
        sp = centile(milieu(j), pots) if milieu(j) is not None else 0.30
        ss = centile(float(ppm), stats[poste in ("LD", "RD")]) if ppm is not None else 0.0
        score = round(30 * sp + 50 * ss + 20 * besoin.get(poste, 0.0))
        pot = f"{j[4]}-{min(j[5], 100)}" if j[4] is not None else "inconnu"
        tal = json.loads(j[6]) if isinstance(j[6], str) else (j[6] or {})
        forts, faible = tal.get("strongest"), tal.get("weakest")
        txt = f"{'+'.join(forts)} / -{faible}" if forts else "non vus"
        out.append((score, rang, nom, poste, ppm, pot, txt, ecarte(poste, forts, faible)))
    return out


def besoins(nb):
    hi, lo = max(nb.get(p, 0) for p in POSTES), min(nb.get(p, 0) for p in POSTES)
    return {p: (hi - nb.get(p, 0)) / (hi - lo) if hi > lo else 0.5 for p in POSTES}


def proposer(donnees, trou_gardien):
    """Liste de pré-instructions {numéro: ["Nom POSTE (rang)", …]} ; mêmes données, même liste."""
    premier = min(min(c) for c in donnees["choix"].values())
    res = {}
    for ligue, choix in donnees["choix"].items():
        lignes = lignes_de(donnees["classes"][ligue], donnees["effectif"])
        for c, ls in par_choix(ordre(lignes), tuple(sorted(choix)), premier).items():
            res[str(c)] = [f"{famille(l[2])} {l[3]} ({l[1]})" for l in ls]
    if trou_gardien and res:
        ligue, choix = max(donnees["choix"].items(), key=lambda x: len(x[1]))
        dernier = max(choix)
        for rang, nom, faible in donnees["gardiens"].get(ligue, []):
            if rang >= dernier + 4 and faible != "REF":
                res[str(dernier)] = [f"{famille(nom)} G ({rang})"] + res[str(dernier)][:2]
                break
    return {n: res[n] for n in sorted(res, key=int)}


def proposer_import(donnees):
    """Joueur de champ conforme au poste le plus en manque, puis la meilleure note ; gardien à défaut."""
    besoin = besoins(donnees["effectif"])
    ok = [(nom, poste, note) for nom, poste, note, forts, faible in donnees["import"]
          if poste == "G" or not ecarte(poste, forts, faible)]
    ok.sort(key=lambda x: (x[1] != "G", besoin.get(x[1], 0.0), x[2], x[0]), reverse=True)
    return ok[0][0] if ok else ""


def lire():
    """Entrées de la base (même forme que le jeu d'essai pipelines/jeu_essai/hn_draft_s27.json)."""
    q = lambda sql: s.executer(f"select * from ({sql}) t")[1]
    choix = {}
    for ligue, rang in q(MES_CHOIX):
        rangs = choix.setdefault(ligue, [])
        if rang is not None:  # 28/12 : début de saison, le numéro du choix n'est pas encore connu
            rangs.append(int(rang))
    assert choix, "aucun choix de draft en base : exporte la page Draft picks"
    donnees = {"choix": choix, "classes": {}, "gardiens": {}, "import": [],
               "effectif": {p: int(n) for p, n in s.executer(EFFECTIF)[1]}}
    for ligue in choix:
        donnees["classes"][ligue] = [[int(j[0]), j[1], j[2], None if j[3] is None else float(j[3]),
                                      None if j[4] is None else int(j[4]), None if j[5] is None else int(j[5]),
                                      json.loads(j[6]) if isinstance(j[6], str) else j[6]]
                                     for j in s.executer(CLASSE.replace("@LIGUE", ligue))[1]]
        donnees["gardiens"][ligue] = [[int(r), n, f] for r, n, f in q(GARDIENS.replace("@LIGUE", ligue))]
    for nom, poste, note, forts, faible in q(IMPORT):
        forts = json.loads(forts) if isinstance(forts, str) else forts
        donnees["import"].append([nom, poste, int(note or 0), forts, faible])
    return donnees


def main():
    donnees = lire()
    print("Effectif <= 27 ans, pot_max >= 75 :", " ".join(f"{p}={donnees['effectif'].get(p, 0)}" for p in POSTES))
    for n, cibles in proposer(donnees, "--gardien" in sys.argv).items():
        print(f"choix {n} :", " ; ".join(cibles))
    print("Import :", proposer_import(donnees))
    for ligue in donnees["choix"]:
        lignes = lignes_de(donnees["classes"][ligue], donnees["effectif"])
        print(f"--- ligue {ligue[:8]} : classement des conformes")
        for i, l in enumerate(ordre(lignes)[:30], 1):
            print(f"{i:2} | score {l[0]} | rang {l[1]} | {l[2]} {l[3]} | {l[4]} pt/m | pot {l[5]} | talents {l[6]}")
        for l in sorted((l for l in lignes if l[7] and pot_max(l) >= GROS), key=pot_max, reverse=True):
            print(f"  gros potentiel écarté : {l[2]} {l[3]} rang {l[1]} pot {l[5]} ({l[7]})")


if __name__ == "__main__":
    main()
