"""Test de pipelines/calcul_reglages_basketvibe.py (28/12/2026) : réglages calculés sur nos vrais tirs du 28/12, relevé, zones, test de défense.
  python -I pipelines/test_calcul_reglages_basketvibe.py   (code 1 si un cas se trompe)"""
import datetime as dt
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calcul_reglages_basketvibe as cr  # noqa: E402
import fiche_ligue_basketvibe as fl  # noqa: E402
import reglages_ligue_basketvibe as rg  # noqa: E402

CFG = fl.charger_config()
RELEVE = cr.ETUDES / "mesures-tactique-2026-12-28.md"
# joueur, poste, tirs à 2, points par tir à 2, tirs à 3, points par tir à 3 (relevé du 28/12), preset (Off. focus, Rôle, Tir, Agress.)
TIRS = """Boyer PG 427 1.15 183 0.93 2 2 3 3
Bernard C 696 1.00 120 0.68 2 2 1 3
Legrand PF 752 1.20 149 0.74 3 3 1 3
Fournier C 354 0.98 101 1.16 2 2 1 3
Lefebvre PF 571 1.20 112 1.02 4 4 1 3
Gimenez SF 290 1.25 185 1.14 3 3 3 3
Bonnet SG 229 1.23 432 1.12 5 5 5 3
Richard PG 111 1.26 56 0.59 1 1 3 3
Bourdon SF 148 0.99 112 1.18 3 3 3 3"""
QUARTS = {"Q1": "Richard Bonnet Gimenez Lefebvre Fournier", "Q2": "Boyer Bourdon Gimenez Legrand Bernard",
          "Q3": "Richard Bonnet Bourdon Lefebvre Fournier", "Q4": "Boyer Bonnet Gimenez Legrand Bernard"}
CINQ = {q: dict(zip(("PG", "SG", "SF", "PF", "C"), v.split())) for q, v in QUARTS.items()}


def donnees(tirs=TIRS, **k):
    js, reg = [], {}
    for l in tirs.splitlines():
        n, p, t2, p2, t3, p3, *r = l.split()
        t2, t3 = float(t2), float(t3)
        js.append({"nom": n, "poste": p, "deux": 60, "trois": 50, "adresse": {"r2": t2 * float(p2) / 2, "t2": t2, "r3": t3 * float(p3) / 3, "t3": t3}})
        reg[n] = tuple(map(int, r))
    return {"joueurs": js, **k}, reg


def cas():
    d, reg = donnees()
    r, faits = cr.ajuster(d, CFG, CINQ, reg)
    par = {(f["nom"], f["reglage"]): f for f in faits}
    yield "Tir : baissé pour ceux qui rapportent plus à 2 points qu'à 3 (Bonnet, Gimenez, Boyer), sûr à 90 %", \
        {n for n, k in par if k == "Tir"} == {"Bonnet", "Gimenez", "Boyer"} and all(f["sur"] >= 0.9 for f in faits), faits
    yield "Tir : Richard tire trop peu pour que ça compte (moins de 0,2 point par match) : preset gardé", r["Richard"] == reg["Richard"], r
    yield "Rôle : Gimenez monte (3 → 5), Bernard et Fournier descendent (2 → 1), Off. focus inchangé", \
        {(n, f["avant"], f["apres"]) for (n, k), f in par.items() if k == "Rôle"} == {("Gimenez", 3, 5), ("Bernard", 2, 1), ("Fournier", 2, 1)} and not any(k == "Off. focus" for _, k in par), faits
    yield "Tir : deux crans au plus à la fois (Bonnet 5 → 3, jamais 1 d'un coup)", r["Bonnet"][2] == 3 and all(abs(f["apres"] - f["avant"]) <= 2 for f in faits), r
    yield "Tir : rien ne change quand l'écart n'est pas sûr (Bourdon, Fournier : meilleurs à 3, trop peu de tirs)", r["Bourdon"] == reg["Bourdon"] and r["Fournier"][2] == reg["Fournier"][2], r
    yield "Agress. : jamais touchée", all(r[n][3] == reg[n][3] for n in reg)
    C, Q = CFG["fiche"]["calcul"], CFG["tactique"]["quarts"]
    E = {j["nom"]: cr.attendu(j, C) for j in d["joueurs"]}
    gain = cr.points(CINQ, Q, r, E, C) - cr.points(CINQ, Q, reg, E, C)
    yield "les points attendus montent, et la somme des gains est celle de la ligne de tête", 0.5 < gain < 6 and abs(gain - sum(f["gain"] for f in faits)) < 1e-6, gain
    yield "ligne de tête : qui, de combien à combien, pour combien de points", "Tir : Bonnet 5 → 3" in cr.phrase(faits) and "points par match attendus" in cr.phrase(faits), cr.phrase(faits)
    a = cr.annexe(d, CFG, CINQ, r, faits)
    yield "annexe : une ligne par joueur aligné, avec ses tirs", len([l for l in a if l.startswith("- ") and " à 3 (" in l]) == 9 and any("Bourdon" in l and "preset gardé" in l for l in a), a
    # total de l'équipe constant : monter le Rôle de tout le monde ne crée aucun point
    haut = {n: (v[0], 3, *v[2:]) for n, v in reg.items()}
    plus = {n: (3, 3, *v[2:]) for n, v in reg.items()}
    yield "un tir de plus pour l'un = un de moins pour les autres", abs(cr.points(CINQ, Q, {n: (5, 5, *v[2:]) for n, v in reg.items()}, E, C) - cr.points(CINQ, Q, plus, E, C)) < 1e-6, haut
    yield "leurre et relais : Off. focus et Rôle figés", cr.ajuster(d, CFG, CINQ, reg, fige=set(reg))[0]["Gimenez"][:2] == reg["Gimenez"][:2]
    sans = {"joueurs": [dict(j, adresse=None) for j in d["joueurs"]]}
    yield "sans tirs en base : preset tel quel, aucune annexe", cr.ajuster(sans, CFG, CINQ, reg) == (reg, []) and cr.annexe(sans, CFG, CINQ, reg, []) == []
    pf, regpf = donnees(TIRS.replace("Legrand PF 752 1.20 149 0.74 3 3 1 3", "Legrand PF 752 0.80 900 1.40 3 3 1 3"))
    yield "un intérieur ne dépasse jamais son plafond de Tir", cr.ajuster(pf, CFG, CINQ, regpf)[0]["Legrand"][2] == rg.plafond_tir({"poste": "PF", "deux": 60, "trois": 50}, CFG["fiche"]["reglages"])
    fort, regf = donnees(TIRS.replace("Gimenez SF 290 1.25 185 1.14", "Gimenez SF 900 1.60 10 1.00"))
    yield "Rôle ou Off. focus : monte pour un joueur nettement au-dessus des autres", any(f["nom"] == "Gimenez" and f["reglage"] in ("Rôle", "Off. focus") and f["apres"] > f["avant"]
                                                                                 for f in cr.ajuster(fort, CFG, CINQ, regf)[1])


def cas_fiche():
    """De bout en bout : la fiche de ligue écrite change les réglages, le dit en tête, l'explique en annexe, et le validateur l'accepte."""
    import que_faire_blocs as qfb
    import test_preset_ligue_basketvibe as tp
    import valider_fiche_basketvibe as vf
    d = tp.donnees()
    tirs = {j["nom"]: j["adresse"] for j in donnees()[0]["joueurs"]}
    for j in d["joueurs"]:
        j["adresse"] = tirs.get(j["nom"]) or {}
    code, txt = fl.generer(d, CFG)
    ecran = vf.va.lire_fiche(txt, vf.ECRANS)["ecran2"]
    l = {x["Joueur"]: (x["Off. focus"], x["Rôle"], x["Tir"], x["Agress."]) for x in ecran}
    tete = txt.split("## À saisir")[0]
    yield "fiche de ligue : les réglages calculés sont dans l'écran 2", code == 0 and l["Bonnet"] == ("5", "5", "3", "3") and l["Gimenez"][1:3] == ("5", "1") and l["Boyer"][2] == "1", l
    yield "fiche de ligue : la ligne de tête dit ce qui change et combien ça rapporte", "Bonnet 5 → 3" in tete and "points par match attendus" in tete, tete
    yield "fiche de ligue : l'annexe explique chaque joueur", "### Off. focus, Rôle et Tir : calcul sur nos tirs" in txt and "Bourdon : " in txt.split("calcul sur nos tirs")[1]
    yield "fiche de ligue : forme conforme", qfb.controle_forme_fiche(txt) == [], qfb.controle_forme_fiche(txt)
    ko = [e["regle"] for e in vf.verifier(txt, tp.donnees_validateur(d), tp.REGLES) if e["bloquante"]]
    yield "fiche de ligue : validateur sans écart bloquant", ko == [], ko


def cas_releve():
    e = cr.effets_mesures(RELEVE.parent)
    yield "relevé : effets d'un cran lus dans le dernier fichier de mesures", e["role"] > 1 and e["focus"] > 0 and set(e["zones"]) == {"Perimeter", "Rim"}, e
    with tempfile.TemporaryDirectory() as t:
        yield "aucun relevé : valeurs du yaml", cr.effets_mesures(t) == {}
        (Path(t) / "mesures-tactique-2026-12-28.md").write_text(RELEVE.read_text(encoding="utf-8"), encoding="utf-8")
        (Path(t) / "mesures-tactique-2026-12-29.md").write_text("en échec", encoding="utf-8")
        e = cr.effets_mesures(t)
        yield "dernier relevé en échec : le précédent sert", e["jour"] == "2026-12-28" and (e["role"], e["focus"]) == (2.70, 1.32) and e["zones"]["Rim"] == (-3.4, 11.0), e
    Z = CFG["fiche"]["reglages"]["zone"]
    z = cr.regle_zone(Z, e)
    yield "zones : bascules recalculées (33 % et 17 %), au lieu de 40 % et 10 %", z["seuils"]["perimeter"] == 0.333 and z["seuils"]["rim"] == 0.171 and Z["seuils"]["perimeter"] == 0.40, z["seuils"]
    yield "zones : un adversaire à 36 % de tirs à 3 passe en Perimeter, un à 12 % en Rim", (rg.zone((100, 36), z), rg.zone((100, 12), z), rg.zone((100, 25), z)) == ("Perimeter", "Rim", "Middle")
    yield "zones : effet du mauvais signe ou relevé absent = seuils du yaml", cr.regle_zone(Z, {}) is Z and cr.regle_zone(Z, {"jour": "2026-12-28", "zones": {"Perimeter": (-1, 2), "Rim": (-3, 9)}}) is Z
    t = RELEVE.read_text(encoding="utf-8")
    neuf = t.replace("points par tir | +0.09 [-0.01 ; +0.17]", "points par tir | +0.09 [+0.01 ; +0.17] *")
    yield "appris : ce que le nouveau relevé établit, et rien quand il ne dit rien de neuf", cr.appris(t, neuf) == ["points par tir, un cran de Rôle : établi (+0,09 [+0,01 ; +0,17])"] and cr.appris(t, t) == [], cr.appris(t, neuf)


APERCU = [{"nom": n, "poste": p} for p, v in (("PG", "Miranda Sanz"), ("SG", "Alfaro Delgado Quintana"), ("SF", "Acevedo Suárez"), ("PF", "Núñez Torres"), ("C", "Alcántara Arce Avila"))
          for n in v.split()]


def cas_defense():
    z = cr.zones_alternees(APERCU, ["Perimeter", "Rim"], dt.date(2026, 12, 29))
    poste = {a["nom"]: a["poste"] for a in APERCU}
    yield "test de défense : tous les adversaires ont une zone, moitié-moitié", len(z) == 12 and sorted(z.values()).count("Rim") == 6, z
    yield "test de défense : les deux zones à chaque poste", all(len({x for n, x in z.items() if poste[n] == p}) == 2 for p in poste.values()), z
    yield "test de défense : export dans un autre ordre, mêmes zones (fiche déjà saisie)", cr.zones_alternees(APERCU[::-1], ["Perimeter", "Rim"], dt.date(2026, 12, 29)) == z
    yield "test de défense : le lendemain, les zones s'échangent", all(x != z[n] for n, x in cr.zones_alternees(APERCU, ["Perimeter", "Rim"], dt.date(2026, 12, 30)).items())


def main() -> int:
    ko = n = 0
    for nom, ok, *detail in [*cas(), *cas_fiche(), *cas_releve(), *cas_defense()]:
        print(("OK   " if ok else "ECHEC"), nom, *([] if ok else detail))
        n, ko = n + 1, ko + (not ok)
    print(f"{n - ko}/{n}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
