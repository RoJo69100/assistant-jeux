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
where c.main_position <> 'G' order by c.draft_rank"""
EFFECTIF = "select poste, count(*) as n from gold.hn_player_potential where age <= 27 and pot_max >= 75 group by 1"


def pot_max(l):
    return int(l[5].split("-")[1]) if "-" in l[5] else 0


def ordre(lignes):
    """Conformes seulement : gros potentiel d'abord, puis talents vus, puis score. Le rang ne limite rien."""
    return sorted((l for l in lignes if not l[7]), key=lambda l: (pot_max(l) >= GROS, l[6] != "non vus", l[0]), reverse=True)


def par_choix(ordonnes, choix):
    """Liste par choix, règles utilisateur du 22/12 : cible 1 différente à chaque choix ; même ordre de préférence
    partout (celui de `ordre`) ; un joueur peut revenir en remplaçant ; cibles classées 4 rangs ou plus après le choix
    (30 au plus sur les deux premiers) ; au premier choix, une seule « chance » classée avant."""
    res, unes = {}, set()

    def prendre(bas, haut, n, deja):
        return [i for i, l in enumerate(ordonnes) if i not in unes and i not in deja and bas <= l[1] <= haut][:n]

    for c in choix:
        ids = prendre(0, c + 3, 1, []) if c == choix[0] else []
        ids += prendre(c + 4, c + 30 if c <= 28 else 999, 3 - len(ids), ids)
        ids += prendre(c + 4, 999, 3 - len(ids), ids)
        ids.sort()
        if ids:
            unes.add(ids[0])
        res[c] = [ordonnes[i] for i in ids]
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


def main():
    ligues = {}
    for ligue, rang in s.executer(f"select * from ({MES_CHOIX}) t")[1]:
        ligues.setdefault(ligue, []).append(int(rang))
    assert ligues, "aucun choix de draft en base : exporte la page Draft picks"
    for ligue, choix in sorted(ligues.items(), key=lambda x: -len(x[1])):
        print(f"--- ligue {ligue[:8]}, choix {choix}")
        classer(ligue, tuple(choix))


def classer(ligue, choix):
    joueurs = s.executer(CLASSE.replace("@LIGUE", ligue))[1]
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
    for c, ls in par_choix(ordre(lignes), choix).items():
        print(f"choix {c} :", " ; ".join(f"{l[2]} {l[3]} (rang {l[1]})" for l in ls))
    print("Liste de pré-instructions, sans limite de rang :")
    for i, l in enumerate(ordre(lignes)[:30], 1):
        print(f"{i:2} | score {l[0]} | rang {l[1]} | {l[2]} {l[3]} | {l[4]} pt/m | pot {l[5]} | talents {l[6]}")
    for l in sorted((l for l in lignes if l[7] and pot_max(l) >= GROS), key=pot_max, reverse=True):
        print(f"  gros potentiel écarté : {l[2]} {l[3]} rang {l[1]} pot {l[5]} ({l[7]})")


if __name__ == "__main__":
    main()
