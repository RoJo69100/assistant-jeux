"""Vente d'après la rotation (22/12/2026, règle de l'utilisateur, docs/regles-utilisateur.md) : deux joueurs par poste suffisent.

  python -I pipelines/vente_rotation.py        rotation du jour et ventes proposées (lecture seule)
Le code remplit 10 places : le meilleur cinq (somme de l'ajustement au poste, gold.bv_slot_fit), puis le meilleur deuxième cinq avec les
autres ; un joueur prend une seule place, à n'importe quel poste. Celui qui reste dehors est « à vendre » ; un achat ou un jeune monté de
l'académie change l'effectif, donc le sortant, au calcul suivant. Gardés : 16-18 ans à talent estimé ≥ `talent_garde`
(gold.bv_potential_estimate) ou inconnu ; joueur déjà en vente ; et l'effectif reste à `disponibles_min` joueurs disponibles.
Seuils : yaml offres.vente_rotation. Proposition seulement : aucune vente sans accord écrit (règle 2), police au-dessus de 250 000.
"""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import heure_paris  # noqa: E402  (28/12 : date de Paris, jamais celle du shell)

POSTES = ("PG", "SG", "SF", "PF", "C")


def cinq(fits: dict, pids) -> dict:
    """{poste: pid} de somme d'ajustement maximale (un joueur par poste) ; {} si moins de cinq joueurs placés. Égalité : ordre des pid."""
    best = {0: (0.0, ())}
    for pid in sorted(pids):
        nv = dict(best)
        for masque, (s, choix) in best.items():
            for i, p in enumerate(POSTES):
                f = fits.get((pid, p))
                if f is None or masque >> i & 1:
                    continue
                m = masque | 1 << i
                if m not in nv or s + f > nv[m][0] + 1e-9:
                    nv[m] = (s + f, choix + ((p, pid),))
        best = nv
    return dict(best[31][1]) if 31 in best else {}


def rotation(fits: dict, pids) -> tuple:
    """(titulaires {poste: pid}, remplaçants {poste: pid}, [pid dehors]) ; moins de 10 joueurs placés : personne dehors."""
    t = cinq(fits, pids)
    reste = [p for p in pids if p not in t.values()]
    r = cinq(fits, reste) if t else {}
    return t, r, ([p for p in reste if p not in r.values()] if r else [])


def decider(fits: dict, joueurs: list, V: dict, police: str = "") -> dict:
    """joueurs : [{pid, nom, poste, age, talent, en_vente, disponible}] → {titulaires, remplacants, vendre: [joueur], gardes: [(joueur, raison)]}."""
    par = {j["pid"]: j for j in joueurs}
    t, r, dehors = rotation(fits, [p for p in par if any((p, s) in fits for s in POSTES)])
    vendre, gardes = [], []
    dispo = sum(bool(j.get("disponible", True)) for j in joueurs)
    # le moins utile d'abord : plus faible meilleur ajustement
    for pid in sorted(dehors, key=lambda p: (max(fits.get((p, s), 0) for s in POSTES), p)):
        j = par[pid]
        age, tal = j.get("age"), j.get("talent")
        if j.get("en_vente"):
            raison = "déjà en vente"
        elif age is None:
            raison = "âge inconnu"
        elif V["jeune_age_min"] <= int(age) <= V["jeune_age_max"] and (tal is None or tal >= V["talent_garde"]):
            raison = f"{int(age)} ans, talent " + ("inconnu" if tal is None else f"{int(tal)}")
        elif f"ne pas vendre {j['nom'].lower()}" in police.lower():
            raison = "« ne pas vendre » de la police"
        elif dispo - 1 < V["disponibles_min"] and j.get("disponible", True):
            raison = f"il ne resterait que {dispo - 1} joueurs disponibles"
        else:
            vendre.append(j)
            dispo -= bool(j.get("disponible", True))
            continue
        gardes.append((j, raison))
    return {"titulaires": {p: par[x]["nom"] for p, x in t.items()}, "remplacants": {p: par[x]["nom"] for p, x in r.items()},
            "vendre": vendre, "gardes": gardes, "n": len(joueurs)}


def bonus_matchs(lignes: list) -> dict:
    """22/12 : {pid: points ajoutés à l'ajustement} par les matchs joués, même calcul et mêmes bornes que la fiche de ligue
    (fiche_ligue_basketvibe.bonus_matchs, yaml fiche_ligue.matchs_joues) ; {} sans donnée."""
    import fiche_ligue_basketvibe as fl
    js = [{"nom": str(r["player_id"]), "historique": [{"min": float(r["minutes"]), "eval": float(r["evaluation"] or 0)}]} for r in lignes if r.get("minutes")]
    return fl.bonus_matchs({"joueurs": js}, fl.charger_config()) if js else {}


def depuis_donnees(donnees: dict, S=None) -> dict:
    """decider() sur les requêtes du plan (slot_fit, vendre, talents, blessures) ; {"inconnu": raison} si une lecture manque ;
    chaque vente porte `prix` (prix attendu) et `police` (police d'abord)."""
    import aujourdhui as auj
    import etat_jour as ej
    V = ej.charger_offres()["vente_rotation"]
    manque = [n for n in ("slot_fit", "vendre", "talents") if (donnees or {}).get(n) in (None, "rejeu")]
    if manque:
        return {"inconnu": "effectif ou talents non lus"}
    bonus = bonus_matchs(ej._rows(donnees, "matchs_60j"))
    fits = {k: v[1] + bonus.get(k[0], 0) for k, v in ej.fits_au_poste(donnees).items()}
    talents = {str(r["player_id"]): float(r["potential_est"]) for r in ej._rows(donnees, "talents") if r.get("potential_est") is not None}
    blesses = {str(r["player_id"]) for r in ej._rows(donnees, "blessures_match") if auj.vrai(r.get("indisponible"))}
    joueurs = [{"pid": str(r["player_id"]), "nom": r["name"], "poste": r["position"], "age": r.get("age"), "talent": talents.get(str(r["player_id"])),
                "en_vente": auj.vrai(r.get("on_transfer_list")), "disponible": str(r["player_id"]) not in blesses} for r in ej._rows(donnees, "vendre")]
    pol = f"{(S or {}).get('police', '')}\n{(S or {}).get('refus_police', '')}"
    d = decider(fits, joueurs, V, pol)
    for j in d["vendre"]:
        j["prix"] = auj.prix_attendu(donnees, j["nom"])
        j["police"] = auj.police_d_abord(j["nom"], j["prix"], (S or {}).get("police", ""))
    return d


def texte(d: dict) -> str:
    """Fin de la ligne Transferts du plan court."""
    if d.get("inconnu"):
        return f"ventes : non évalué — {d['inconnu']}"
    f = lambda x: "inconnu" if x is None else f"{x:,.0f}".replace(",", " ")  # noqa: E731
    if d["vendre"]:
        return "ventes : " + " ; ".join(f"vends {j['nom']} ({j['poste']}, {int(j['age'])} ans), hors des 10 places de la rotation, prix attendu {f(j['prix'])}"
                                       + (" — police d'abord" if j["police"] else "") + ", avec ton accord écrit" for j in d["vendre"])
    g = " ; ".join(f"{j['nom']} hors rotation mais gardé ({r})" for j, r in d["gardes"])
    return "ventes : aucune — " + (g or f"{d['n']} joueurs, tous dans la rotation (2 par poste)")


def main() -> int:
    import etat_jour as ej
    import aujourdhui as auj
    import sql as sqlmod
    q = {"slot_fit": ej.REQUETES["slot_fit"], "talents": ej.REQUETES["talents"], "blessures_match": ej.REQUETES["blessures_match"],
         "matchs_60j": ej.REQUETES["matchs_60j"],
         "vendre": auj.REQUETES["vendre"], "prix_cases": auj.REQUETES["prix_cases"]}
    d = depuis_donnees({k: sqlmod.executer(v) for k, v in q.items()})
    for p in POSTES if d.get("titulaires") else ():
        print(f"{p} : {d['titulaires'][p]} / {d['remplacants'].get(p, '—')}")
    print(f"{heure_paris.aujourdhui():%d/%m} {texte(d)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
