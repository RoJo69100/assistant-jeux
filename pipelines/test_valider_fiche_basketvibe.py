"""Tests du validateur de fiche tactique BasketVibe (02/12) : python -I pipelines/test_valider_fiche_basketvibe.py

Sans base : fixtures figées dans pipelines/jeu_essai/valider_fiche/ (10 dernières fiches du 29/11 au 02/12, données lues par
lire_donnees à l'heure du dernier commit de chaque fiche) et fiches synthétiques. Règles : bloc `tactique` du YAML du jeu.
"""
import json
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import valider_fiche_basketvibe as v  # noqa: E402

FIX = ICI / "jeu_essai" / "valider_fiche"
R = v.charger_regles()

# Écarts attendus sur les fiches réelles (contrôlés à la main le 02/12 ; voir la réponse de la session).
ATTENDU = {
    "2026-11-29-tactique-amical-real-clube-garca-e-laco-30-11": [],
    "2026-11-30-tactique-amical-benyo-fighters-02-12": [],
    "2026-11-30-tactique-amical": [],
    "2026-11-30-tactique-povoa-riptide-02-12": ["nombre_lignes"],
    "2026-11-30-tactique": ["nombre_lignes"],
    "2026-12-01-tactique-amical-hannover-03-12": ["nombre_lignes"],
    "2026-12-01-tactique-amical-hannover-gamblers-03-12": [],
    "2026-12-01-tactique-amical": ["nombre_lignes"],
    "2026-12-01-tactique-povoa-riptide-02-12": ["nombre_lignes"],
    "2026-12-02-tactique-amical-juve-caserta-fidenza-04-12": [],
}


def ecarts(nom, texte=None, **remplace):
    d = json.loads((FIX / f"{nom}.json").read_text(encoding="utf-8"))
    d.update(remplace)
    return v.verifier(texte if texte is not None else (FIX / f"{nom}.md").read_text(encoding="utf-8"), v.completer_test(d, R), R)


def cas_fiches_reelles():
    for nom, att in ATTENDU.items():
        e = ecarts(nom)
        yield f"rejeu {nom} : {att or 'aucun écart'}", sorted(x["regle"] for x in e) == att


LIGUE = "2026-12-01-tactique-povoa-riptide-02-12"


def cas_synthetiques():
    base = (FIX / f"{LIGUE}.md").read_text(encoding="utf-8")
    regles = lambda e: {x["regle"] for x in e}  # noqa: E731
    court = base.split("\n---\n")[0]
    court = "\n".join(court.splitlines()[:38]) + "\n---\n## Annexe — pourquoi\n" + base.split("\n---\n", 1)[1]
    yield "fiche réduite à 38 lignes : valide", ecarts(LIGUE, court) == []
    t = court.replace("| Q1 | Richard | Bonnet | Legrand | Fournier | Lefebvre |", "| Q1 | Richard | Richard | Legrand | Fournier | Lefebvre |", 1)
    yield "doublon dans un quart : cinq_par_quart et poste_ecran", {"cinq_par_quart", "poste_ecran"} <= regles(ecarts(LIGUE, t))
    t = court.replace("| Richard | PG | PG | — | PG | PG | PG | 36 |", "| Richard | PG | PG | — | PG | PG | PG | 24 |", 1)
    yield "Min incohérent avec les quarts : minutes_quarts", "minutes_quarts" in regles(ecarts(LIGUE, t))
    d = json.loads((FIX / f"{LIGUE}.json").read_text(encoding="utf-8"))
    js = [dict(j, blesse_jusqu_au="2026-12-09") if j["nom"] == "Bonnet" else j for j in d["joueurs"]]
    yield "blessé avec des minutes : blesse", "blesse" in regles(ecarts(LIGUE, court, joueurs=js))
    js = [dict(j, fatigue=30.0, jour_releve="2026-12-02") if j["nom"] == "Richard" else j for j in d["joueurs"]]
    e = ecarts(LIGUE, court, joueurs=js)
    yield "fatigue estimée > 22 avec 36 min : fatigue", any(x["regle"] == "fatigue" and "Richard" in x["case"] for x in e)
    js = [dict(j, fatigue=21.0, jour_releve="2026-12-02") if j["nom"] == "Richard" else j for j in d["joueurs"]]
    yield "fatigue de 20 à 22 : aucun écart (règle du 25/11)", "fatigue" not in regles(ecarts(LIGUE, court, joueurs=js))
    yield "amical : aucun contrôle de fatigue", "fatigue" not in regles(ecarts(LIGUE, court, joueurs=[dict(j, fatigue=40.0) for j in d["joueurs"]], genre="amical"))
    adv = [{"nom": n, "poste": p, "part_tirs": s, "part_3pts": t3} for n, p, s, t3 in [
        ("Freitas", "PG", 25.0, 30.0), ("Mendes", "PG", 5.0, 10.0), ("Monteiro", "SG", 20.0, 50.0), ("Castro", "SF", 10.0, 0.0),
        ("Fonseca", "SF", 5.0, 0.0), ("Bucci", "PF", 10.0, 45.0), ("Moura", "PF", 5.0, 0.0), ("Ramos", "PF", 5.0, 0.0),
        ("Almeida", "C", 5.0, 0.0), ("Henriques", "C", 5.0, 0.0), ("Machado", "C", 5.0, 0.0)]]
    e = ecarts(LIGUE, court, adversaires=adv)
    yield "Light sur un des deux plus gros volumes : light_gros_volume", any(x["regle"] == "light_gros_volume" and "Freitas" in x["case"] for x in e)
    yield "Rim sur un tireur à 3 pts (≥ 40 %) : zone_tireur_3pts", any(x["regle"] == "zone_tireur_3pts" and "Bucci" in x["case"] for x in e)
    t = court.replace("| Mendes | PG | 3 |", "| Mendes | PG | 4 |", 1)
    yield "deux focus Intense : focus_intense_max", "focus_intense_max" in regles(ecarts(LIGUE, t))
    t = court.replace("| Freitas | PG | 2 | Perimeter (1) |\n| Mendes | PG | 3 | Perimeter (1) |", "| Mendes | PG | 3 | Perimeter (1) |\n| Freitas | PG | 2 | Perimeter (1) |")
    yield "adversaires hors ordre de l'écran : ordre_adversaires", "ordre_adversaires" in regles(ecarts(LIGUE, t, adversaires=adv))
    yield "adversaire de l'aperçu absent de la fiche : apercu_adverse + nombre_lignes", \
        {"apercu_adverse", "nombre_lignes"} <= regles(ecarts(LIGUE, court, adversaires=adv + [{"nom": "Zé", "poste": "C"}]))
    ordre = d["joueurs"][:]
    ordre[0], ordre[1] = ordre[1], ordre[0]
    yield "joueurs hors ordre de l'écran : ordre_joueurs", "ordre_joueurs" in regles(ecarts(LIGUE, court, joueurs=ordre))
    test = {"id": "E1", "niveau": "A"}
    t = court.replace("| Baron | PG | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |", "| Baron | PG | — | — | — | — | — | 0 | 3 | 3 | 3 | 1 |", 1)
    yield "test E1 : agressivité non uniforme", "agressivite_uniforme" in regles(ecarts(LIGUE, t, test=dict(test), genre="amical"))
    yield "test E1 niveau A : zone et focus constants (Perimeter, 3)", {"zone_test", "focus_test"} <= regles(ecarts(LIGUE, court, test=dict(test), genre="amical"))
    yield "hors test : agressivité libre", "agressivite_uniforme" not in regles(ecarts(LIGUE, t))
    t = court.replace("| Q2 | Bonnet | Bourdon | Legrand | Lefebvre | Bernard |", "| Q2 | Richard | Bourdon | Legrand | Lefebvre | Bernard |", 1)
    yield "48 min à l écran 1 : minutes_max", "minutes_max" in regles(ecarts(LIGUE, t))
    yield "fiche sans écran : forme", regles(ecarts(LIGUE, "J14 : X (02/12)\n")) == {"forme"}
    yield "aucun seuil dans le code : règles lues du YAML avec leur source", all("source" in R[k] for k in (
        "minutes_max", "minutes_total", "lignes_max_avant_separateur", "height_eff_min", "fatigue", "focus_intense_max", "light",
        "agressivite_uniforme_si_test", "zone_rim_part3_max"))
    yield "fixtures sérialisables, sans base : 10 fiches et 10 jeux de données", \
        len(list(FIX.glob("*.md"))) == 10 and len(list(FIX.glob("*.json"))) == 10


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    jeux = list(cas_fiches_reelles()) + list(cas_synthetiques())
    echecs = sum(not ok for _, ok in jeux)
    for nom, ok in jeux:
        print(("OK " if ok else "ECHEC "), nom)
    print(f"{len(jeux) - echecs}/{len(jeux)}")
    sys.exit(1 if echecs else 0)
