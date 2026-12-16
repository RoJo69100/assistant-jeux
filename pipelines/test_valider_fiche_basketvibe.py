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
    # Benyo 02/12 : fiche du 30/11 au niveau B (agressivité 5), le code donne A ; remplacée par celle du 01/12 (niveau A)
    "2026-11-30-tactique-amical-benyo-fighters-02-12": ["agressivite_niveau", "fiche_remplacee", "test_amical"],
    "2026-11-30-tactique-amical": [],
    "2026-11-30-tactique-povoa-riptide-02-12": [],
    "2026-11-30-tactique": ["forme"],  # prose « Mis à jour le 30/11 15:25 … » dans À saisir
    # Hannover 03/12 : fiche de 22:02 en test de zone niveau C (Rim × 14), le code donne le test d'agressivité niveau A
    "2026-12-01-tactique-amical-hannover-03-12": ["test_amical"] + ["zone_test"] * 14,
    "2026-12-01-tactique-amical-hannover-gamblers-03-12": ["fiche_remplacee"],
    "2026-12-01-tactique-amical": [],
    "2026-12-01-tactique-povoa-riptide-02-12": [],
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
    court = base
    yield "fiche complète Póvoa 01/12 (47 lignes avant ---) : valide", ecarts(LIGUE, court) == []
    eind = (FIX / "2026-11-30-tactique.md").read_text(encoding="utf-8")
    eind = "\n".join("" if l.startswith("Mis à jour le 30/11 15:25") else l for l in eind.splitlines())  # prose retirée, ligne gardée vide
    tete = eind.split("\n---\n")[0].splitlines()
    yield "fiche complète de 52 lignes avant --- (tableaux compris) : forme conforme", len(tete) == 52 and v.qfb.controle_forme_fiche(eind) == []
    prose = base.replace("\n## À saisir", "\n" + "\n".join(f"Note {i}." for i in range(25)) + "\n## À saisir", 1)
    yield "25 lignes de prose avant --- : refusée (forme, bloquante)", any(
        x["regle"] == "forme" and "hors tableaux" in str(x["trouve"]) and x["bloquante"] for x in ecarts(LIGUE, prose))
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
    yield "zone Rim sur un tireur à 3 pts : plus aucun écart (seuil sans source supprimé le 02/12)", not any("Bucci" in x["case"] for x in e)
    am = "2026-12-01-tactique-amical"
    yield "test déclaré ≠ test du code : test_amical", "test_amical" in regles(ecarts(am, test_attendu={"id": "E1", "niveau": "B"}))
    yield "test déclaré = test du code : aucun écart de test", "test_amical" not in regles(ecarts(am))
    autre = [{"fichier": "x.md", "titre": "Amical contre Benyo Fighters (02/12)", "horodatage": "2026-12-09T10:00", "test": ["E5", "A"]}]
    yield "fiche plus récente du même match, autre test : fiche_remplacee", "fiche_remplacee" in regles(ecarts(am, autres_fiches=autre))
    yield "fiche plus récente du même match, même test : pas remplacée", \
        "fiche_remplacee" not in regles(ecarts(am, autres_fiches=[dict(autre[0], test=["E1", "A"])]))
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
        "agressivite_uniforme_si_test")) and "zone_rim_part3_max" not in R
    yield "20 lignes hors tableaux : même valeur dans le YAML et dans que_faire_blocs", R["lignes_max_avant_separateur"]["valeur"] == v.qfb.TETE_MAX == 20
    statuts = R["regles_ecarts"]
    marques = ("M§", "IC 95", "décision de l'utilisateur")
    sans = [k for k, s in statuts.items() if s["bloquante"] and not any(m in (s.get("source") or "") for m in marques)]
    yield f"toute règle bloquante a une source manuel / étude avec intervalle / décision de l'utilisateur ({sans or 'ok'})", sans == []
    import re as _re
    code = (ICI / "valider_fiche_basketvibe.py").read_text(encoding="utf-8")
    produites = set(_re.findall(r'ecart\("([a-z_]+)"', code))
    yield f"chaque écart produit a son statut dans le YAML ({sorted(produites - set(statuts)) or 'ok'})", produites <= set(statuts)
    yield "règle informative : affichée, non bloquante", all(not x["bloquante"] for x in ecarts(
        LIGUE, court, height_eff={j["nom"]: {s: 80.0 for s in R["emplacements"]} for j in d["joueurs"]}) if x["regle"] == "taille_emplacement")
    yield "fixtures sérialisables, sans base : 10 fiches et 10 jeux de données", \
        len(list(FIX.glob("*.md"))) == 10 and len(list(FIX.glob("*.json"))) == 10
    yield from cas_jour_fiche(base)


def cas_jour_fiche(base):
    """16/12 : une fiche régénérée le lendemain sous le même nom (Águias, nom du 15/12, « généré le 2026-12-16 ») est jugée
    avec le jour du commentaire « généré le », pas celui du nom ; sans commentaire, repli sur le nom du fichier."""
    import tempfile
    dossier = Path(tempfile.mkdtemp()) / "briefs"
    dossier.mkdir()
    sans_base = lambda sql: ([], [])  # noqa: E731
    lignes = base.splitlines()
    avec = dossier / "2026-12-15-tactique-aguias-do-guadiana-16-12.md"
    avec.write_text("\n".join(lignes[:3] + ["<!-- généré le 2026-12-16 11:16 Paris ; effectif capturé 16/12 09:52 ; "
                                           "aperçu adverse 16/12 09:51 -->"] + lignes[3:]) + "\n", encoding="utf-8")
    d = v.lire_donnees(avec, executer=sans_base, horodatage=lambda p: "")
    yield "nom du 15/12, commentaire « généré le 2026-12-16 » : jour 16/12", (d["jour_fiche"], d["avant"]) == ("2026-12-16", "2026-12-17")
    sans = dossier / "2026-12-14-tactique-x-15-12.md"
    sans.write_text(base, encoding="utf-8")
    d = v.lire_donnees(sans, executer=sans_base, horodatage=lambda p: "")
    yield "sans commentaire « généré le » : jour lu dans le nom (14/12)", d["jour_fiche"] == "2026-12-14"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    jeux = list(cas_fiches_reelles()) + list(cas_synthetiques())
    echecs = sum(not ok for _, ok in jeux)
    for nom, ok in jeux:
        print(("OK " if ok else "ECHEC "), nom)
    print(f"{len(jeux) - echecs}/{len(jeux)}")
    sys.exit(1 if echecs else 0)
