"""Classement des cibles de draft Hockey Nation (consigne du 22/12).

Usage : python -I pipelines/draft_score_hockeynation.py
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
from pathlib import Path

spec = importlib.util.spec_from_file_location("s", Path(__file__).resolve().parent / "sql.py")
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)

LIGUE, SAISON = "a40e48a8", 27
GROS = 90  # potentiel max à partir duquel un joueur conforme passe devant, quel que soit son rang (seuil à valider)
CHOIX = (8, 28, 48, 68, 88)  # nos choix dans la ligue a40e48a8 (le 32 est dans une autre ligue)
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

CLASSE = f"""with c as (select * from silver.hn_draft_class where season={SAISON} and endpoint ilike '%{LIGUE}%'
  and day=(select max(day) from silver.hn_draft_class where season={SAISON} and endpoint ilike '%{LIGUE}%')),
st as (select player_id, sum((e->>'played')::int) gp, sum((e->>'points')::int) pts from c, jsonb_array_elements(c.stats) e group by 1)
select c.draft_rank, c.name, c.main_position, round(st.pts::numeric/nullif(st.gp,0),2) as ppm, p.pot_min, p.pot_max, c.talents
from c left join st using (player_id)
left join lateral gold.hn_potential(c.skills, c.talents, c.rating) p on c.rating is not null and c.talents is not null
where c.main_position <> 'G' order by c.draft_rank"""
EFFECTIF = "select poste, count(*) as n from gold.hn_player_potential where age <= 27 and pot_max >= 75 group by 1"


def pot_max(l):
    return int(l[5].split("-")[1]) if "-" in l[5] else 0


def ordre(lignes):
    """Conformes seulement : gros potentiel d'abord, puis talents vus, puis score. Le rang ne limite rien."""
    return sorted((l for l in lignes if not l[7]), key=lambda l: (pot_max(l) >= GROS, l[6] != "non vus", l[0]), reverse=True)


def par_choix(ordonnes, choix):
    """3 cibles par choix, dont une « filet » classée 4 à 12 rangs après le choix (les mieux classés peuvent être partis).
    Les autres : chaque joueur va au choix le plus tardif qu'il peut attendre (rang + 5)."""
    res = {c: [] for c in choix}
    filets = {}
    for c in choix:
        f = next((l for l in ordonnes if c + 4 <= l[1] <= c + 12 and l not in filets.values()), None)
        if f:
            filets[c] = f
    for l in ordonnes:
        libres = [c for c in choix if len(res[c]) + (c in filets) < 3]
        if not libres:
            break
        if l in filets.values():
            continue
        ok = [c for c in libres if c <= l[1] + 5]
        if ok or choix[0] in libres:  # un joueur trop bien classé pour un choix tardif sera parti : ignoré
            res[max(ok) if ok else choix[0]].append(l)
    for c, f in filets.items():
        res[c].append(f)
    return res


def centile(v, serie):
    return sum(x <= v for x in serie) / len(serie)


def main():
    joueurs = s.executer(CLASSE)[1]
    nb = {p: n for p, n in s.executer(EFFECTIF)[1]}
    hi, lo = max(nb.get(p, 0) for p in POSTES), min(nb.get(p, 0) for p in POSTES)
    besoin = {p: (hi - nb.get(p, 0)) / (hi - lo) if hi > lo else 0.5 for p in POSTES}
    milieu = lambda j: (j[4] + min(j[5], 100)) / 2 if j[4] is not None else None
    pots = [milieu(j) for j in joueurs if milieu(j) is not None]
    stats = {g: [float(j[3]) for j in joueurs if j[3] is not None and (j[2] in ("LD", "RD")) == g] for g in (True, False)}
    lignes = []
    for j in joueurs:
        rang, nom, poste, ppm = j[:4]
        sp = centile(milieu(j), pots) if milieu(j) is not None else 0.30
        ss = centile(float(ppm), stats[poste in ("LD", "RD")]) if ppm is not None else 0.0
        score = round(30 * sp + 50 * ss + 20 * besoin.get(poste, 0.0))
        pot = f"{j[4]}-{min(j[5], 100)}" if j[4] is not None else "inconnu"
        tal = json.loads(j[6]) if isinstance(j[6], str) else (j[6] or {})
        forts, faible = tal.get("strongest"), tal.get("weakest")
        txt = f"{'+'.join(forts)} / -{faible}" if forts else "non vus"
        lignes.append((score, rang, nom, poste, ppm, pot, txt, ecarte(poste, forts, faible)))
    print("Effectif <= 27 ans, pot_max >= 75 :", " ".join(f"{p}={nb.get(p, 0)}" for p in POSTES))
    for c, ls in par_choix(ordre(lignes), CHOIX).items():
        print(f"choix {c} :", " ; ".join(f"{l[2]} {l[3]} (rang {l[1]})" for l in ls))
    print("Liste de pré-instructions, sans limite de rang :")
    for i, l in enumerate(ordre(lignes)[:30], 1):
        print(f"{i:2} | score {l[0]} | rang {l[1]} | {l[2]} {l[3]} | {l[4]} pt/m | pot {l[5]} | talents {l[6]}")
    for l in sorted((l for l in lignes if l[7] and pot_max(l) >= GROS), key=pot_max, reverse=True):
        print(f"  gros potentiel écarté : {l[2]} {l[3]} rang {l[1]} pot {l[5]} ({l[7]})")


if __name__ == "__main__":
    main()
