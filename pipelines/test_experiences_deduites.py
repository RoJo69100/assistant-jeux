"""Test de experiences_deduites.py (logique seule, sans base).

Lancer : python -I pipelines/test_experiences_deduites.py   (code 1 si un cas se trompe)
"""
import datetime as dt
import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import amical_auto  # noqa: E402
amical_auto.actif = lambda: True  # 18/12 (étape 2) : ce test affirme le comportement d'avant, amical_auto vrai ; le mode faux est dans test_amical_auto
from aujourdhui_sources import FICHIER_EXPERIENCES  # noqa: E402
from experiences_deduites import plan  # noqa: E402

CONF = yaml.safe_load(FICHIER_EXPERIENCES.read_text(encoding="utf-8"))
# 28/12 : le vrai YAML marque E3 `servi_par_la_base` (nos réglages de ligue la jouent déjà). Les cas de ce fichier testent la mécanique de
# choix sans cette marque ; cas_test_par_dessus_nos_reglages lit le vrai YAML.
for _e in CONF["experiences"]:
    _e.pop("servi_par_la_base", None)
import aujourdhui_sources as _src  # noqa: E402

lire_reel = _src.lire_experiences


def _lire_rouverte(*a, **k):
    ex = lire_reel(*a, **k)
    if ex:
        ex["file"] = [{c: v for c, v in e.items() if c != "servi_par_la_base"} for e in ex["file"]]
    return ex


_src.lire_experiences = _lire_rouverte
# 16/12 : registre figé au 15/12 avant 15:42 (lignes [expérience=…] de outputs/basketvibe/fait-*.md : E1 3). Le registre réel
# bouge à chaque passage (Cordoba 01/12 ajouté le 15/12 15:42 : E1 4) et ne fait plus échouer ce test.
REGISTRE = Path(__file__).resolve().parent / "jeu_essai" / "experiences_deduites" / "registre-2026-12-15"


def am(fid, jour, agress=2, zone="Perimeter", tir=0, primary=0, uniforme=True, opp="Adv"):
    return {"fixture_id": fid, "match_day": jour, "opponent": f"{opp}{fid}", "agress_uniforme": uniforme,
            "agress_cran": agress if uniforme else None, "zone": zone, "tir_cran4_joueurs": tir, "primary_quarts": primary}


def etiq(amicaux, controles=None, faits=()):
    controles = {a["fixture_id"] for a in amicaux} if controles is None else controles
    return [(p["id"], p["niveau"]) for p in plan(amicaux, controles, CONF, list(faits))]


CAS = [
    ("deux réglages modifiés (agressivité 4 + zone Middle) = aucune ligne",
     etiq([am("a", "2026-11-12", agress=4, zone="Middle")]), []),
    ("deux réglages modifiés (tir 2 + Primary 4) = aucune ligne",
     etiq([am("a", "2026-11-12", tir=2, primary=4)]), []),
    ("tout neutre, E1 en cours = E1:A", etiq([am("a", "2026-11-12")]), [("E1", "A")]),
    ("seule l'agressivité à 4 = E1:B", etiq([am("a", "2026-11-12", agress=4)]), [("E1", "B")]),
    ("seule la zone Rim = E5:C", etiq([am("a", "2026-11-12", zone="Rim")]), [("E5", "C")]),
    ("seuls 2 tireurs au cran 4 = E2:A", etiq([am("a", "2026-11-12", tir=2)]), [("E2", "A")]),
    ("agressivité non uniforme = aucune ligne", etiq([am("a", "2026-11-12", uniforme=False)]), []),
    ("écran sauvegardé non contrôlé = aucune ligne", etiq([am("a", "2026-11-12")], controles=set()), []),
    ("amical avant debut (09/11) = aucune ligne", etiq([am("a", "2026-11-09")]), []),
    ("déjà au registre (même clé) = aucune ligne",
     etiq([am("a", "2026-11-12")], faits=[{"id": "E1", "niveau": "A",
                                           "cle": {"nom": "Adva", "date": dt.date(2026, 11, 12)}}]), []),
    ("E1 terminée (4 faits) : tout neutre = E5:A",
     etiq([am("a", "2026-11-12")], faits=[{"id": "E1", "niveau": "A", "cle": None}] * 4), [("E5", "A")]),
    ("15/12 : la même ligne répétée 5 fois au registre compte une fois (E1 pas finie) : tout neutre = E1:A",
     etiq([am("a", "2026-11-28")], faits=[{"id": "E1", "niveau": "A", "cle": {"nom": "X", "date": dt.date(2026, 11, 18)}}] * 5
          + [{"id": "E1", "niveau": "A", "cle": {"nom": "Y", "date": dt.date(2026, 11, 14)}}]), [("E1", "A")]),
]

# 15/12 (point 3) : compteur unique sur les 39 amicaux réels du point 1 (docs/etudes/2026-12-15-amicaux-tous.md)
REELS = [  # gold.bv_amical_reglage lu le 15/12 : jour, adversaire, agressivité uniforme, cran, zone, tireurs cran 4, quarts Primary
    ("2026-10-24", 'キャットフードが大好きです。', True, 0, "Middle", 1, 0), ("2026-10-25", 'Aquile La Spezia', True, 2, "Middle", 1, 0),
    ("2026-10-26", 'Debrecen Ravens', True, 2, "Middle", 0, 0), ("2026-10-29", 'BC Statyba Telsiai', False, None, "Middle", 1, 0),
    ("2026-10-30", 'Istanbul Cobras', False, None, "Perimeter", 1, 0), ("2026-10-31", 'BC Calije', False, None, "Rim", 1, 0),
    ("2026-11-01", 'Granada Sentinel', False, None, "Perimeter", 1, 0), ("2026-11-02", 'Galit sa gobyerno', False, None, "Middle", 1, 0),
    ("2026-11-03", 'NY Lighters', True, 0, "Perimeter", 0, 0), ("2026-11-04", 'baker street', False, None, "Middle", 2, 1),
    ("2026-11-05", '|HAVEX|', True, 0, "Perimeter", 1, 0), ("2026-11-06", 'The Bombers', False, None, "Middle", 2, 1),
    ("2026-11-07", 'Knight Jays', True, 0, "Perimeter", 0, 0), ("2026-11-08", 'New York City Cyclones', True, 0, "Perimeter", 0, 0),
    ("2026-11-09", 'Garden City', True, 0, "Perimeter", 1, 0), ("2026-11-11", 'Launceston Ligers', False, None, "Middle", 2, 1),
    ("2026-11-12", 'San Junipero Bytes', False, None, "Middle", 2, 1), ("2026-11-13", 'Hapoel Nehamia(Galil)', False, None, "Middle", 2, 1),
    ("2026-11-14", 'Artificial Instinct', True, 2, "Perimeter", 1, 0), ("2026-11-15", 'Hapoel Nehamia(Galil)', False, None, "Middle", 2, 1),
    ("2026-11-16", 'Hapoel Nehamia(Galil)', False, None, "Middle", 2, 1), ("2026-11-17", 'Union Heidelberg', False, None, "Middle", 2, 1),
    ("2026-11-18", 'Union Heidelberg', True, 2, "Perimeter", 0, 0), ("2026-11-19", 'BG Bangers', True, 2, "Middle", 0, 0),
    ("2026-11-20", 'FuzzyTeam', True, 4, "Perimeter", 0, 0), ("2026-11-22", 'Milano Jazz', True, 2, "Middle", 0, 0),
    ("2026-11-23", 'CB Pilaristas', True, 2, "Middle", 0, 0), ("2026-11-28", 'Saile C.B.', True, 2, "Perimeter", 0, 0),
    ("2026-11-29", 'LA TreePlanter', True, 2, "Perimeter", 0, 0), ("2026-11-30", 'Real Clube Garça e Laço', True, 2, "Middle", 0, 0),
    ("2026-12-01", 'Cordoba Knicks', True, 2, "Perimeter", 0, 0), ("2026-12-02", 'Benyo Fighters', True, 2, "Perimeter", 0, 0),
    ("2026-12-03", 'Hannover Gamblers', True, 2, "mixte", 0, 0), ("2026-12-04", 'Juve Caserta Fidenza', True, 2, "Perimeter", 0, 0),
    ("2026-12-10", 'ZDANES BC', True, 2, "mixte", 0, 0), ("2026-12-11", 'Haifa Suns', True, 2, "Perimeter", 0, 0),
    ("2026-12-13", 'MairenaBasket', True, 2, "Middle", 0, 0), ("2026-12-14", 'Olympiacos bc', True, 2, "Middle", 0, 0),
    ("2026-12-15", 'Paris LBoys', True, 2, "Middle", 0, 0),
]
V4, V5, V6, INC = "v4 amical", "v5 amical", "v6 amical", "v5 ou v6 amical (non prouvé)"
APRES = {  # attendu, compté à la main sur le tableau du point 1
    "E1": {V4: {"cran 0": 1, "A": 2}, V5: {"cran 0": 5, "A": 6, "B": 1}, INC: {"A": 6}, V6: {"A": 5}},
    "E5": {V4: {"B": 3}, V5: {"A": 11, "B": 13, "C": 1}, INC: {"A": 4, "B": 1}, V6: {"A": 1, "B": 3}},
    "E2": {V4: {"B": 3}, V5: {"A": 8, "B": 17}, INC: {"B": 6}, V6: {"B": 5}},
    "E3": {V4: {"B": 3}, V5: {"B": 17}, INC: {"B": 6}, V6: {"B": 5}},
    "E4": {V4: {"habituel": 3}, V5: {"habituel": 25}, INC: {"habituel": 6}, V6: {"habituel": 5}},
}


def reels():
    return [{"fixture_id": f"r{i}", "match_day": j, "opponent": o, "agress_uniforme": u, "agress_cran": c, "zone": z,
             "tir_cran4_joueurs": t, "primary_quarts": p} for i, (j, o, u, c, z, t, p) in enumerate(REELS)]


def cas_compteur():
    import aujourdhui as auj
    from aujourdhui_sources import lire_experiences
    from experiences_deduites import compter, effectifs, etat, texte_etat
    ex = lire_experiences(REGISTRE, dt.date(2026, 12, 15))
    avant = {k: v["verifies"] for k, v in auj.verifier(ex, reels()).items()}
    yield "avant (registre × réglage, aujourdhui.verifier) : E1 3, les autres 0", avant == {"E1": 3, "E5": 0, "E2": 0, "E3": 0, "E4": 0}
    lignes = compter(reels(), CONF)
    eff = effectifs(lignes)
    for i, attendu in APRES.items():
        yield f"après {i} par version et niveau = {attendu}", eff.get(i) == attendu
    yield "après : jamais deux versions dans un effectif (4 groupes distincts, v5/v6 incertain à part)", \
        {l["version"] for l in lignes} == {V4, V5, V6, INC}
    yield "après : 39 amicaux servent E4 (tous), 26 servent E1 (agressivité uniforme)", \
        sum(sum(v.values()) for v in eff["E4"].values()) == 39 and sum(sum(v.values()) for v in eff["E1"].values()) == 26
    e1 = CONF["experiences"][0]
    s = etat(e1, lignes, V6)
    yield "état E1 en v6 : A 5, B 0 → 2 utiles sur 4, manque B", (s["utiles"], s["manque"]) == (2, "B")
    yield "texte d'état : « E1 : 2 vérifiés sur 4 (v6 amical, réglage joué en base : A 5, B 0 ; manque B) »", \
        texte_etat(e1, s) == "E1 : 2 vérifiés sur 4 (v6 amical, réglage joué en base : A 5, B 0 ; manque B)"
    s5 = etat(e1, lignes, V5)
    yield "état E1 en v5 : A 6, B 1, cran 0 5 → 3 utiles, manque B", (s5["utiles"], s5["manque"]) == (3, "B")
    yield "agressivité non uniforme : ne sert pas E1", not any(i == "E1" for i, _ in compter([reels()[3]], CONF)[0]["comptes"])
    yield "zone mixte : ne sert pas E5", not any(i == "E5" for i, _ in compter([reels()[32]], CONF)[0]["comptes"])
    yield from cas_test_par_dessus_nos_reglages()
    yield from cas_coherence()


def cas_test_par_dessus_nos_reglages():
    """28/12 (utilisateur : « traiter ces données et en faire quelque chose ») : la file est ouverte ; E3 niveau A est joué par nos réglages de
    ligue, jamais proposé ; le test du prochain amical est E2 niveau A. Une clé `tests_en_pause` fermerait la file."""
    import aujourdhui as auj
    from experiences_deduites import choix
    jour, am = dt.date(2026, 12, 28), {"match": "Barcelona Jaguars", "date": dt.date(2026, 12, 29)}
    ex = lire_reel(REGISTRE, jour)
    c = choix(reels(), ex, am["date"])
    yield "vrai YAML : file ouverte, test proposé E2 niveau A", not ex.get("tests_en_pause") and c["propose"] == ("E2", "A")
    yield "vrai YAML : E3 jouée par nos réglages, comptée, jamais proposée", c["statuts"]["E3"]["statut"] == "servi" and c["statuts"]["E3"]["niveau"] is None \
        and c["statuts"]["E3"]["texte"].startswith("E3 : A 0, B 0 (v7 amical)")  # v7 : le compte repart, sans mêler v6
    t = auj.test_en_cours(ex, am, reels())
    yield "vrai YAML : test_en_cours = E2 niveau A (fiche, que-faire, validateur)", t is not None and (t[0]["id"], t[1]) == ("E2", "A")
    ferme = {**ex, "tests_en_pause": {"depuis": "2026-12-28"}}
    yield "clé tests_en_pause : file fermée, statuts toujours calculés", choix(reels(), ferme, am["date"])["propose"] is None \
        and auj.test_en_cours(ferme, am, reels()) is None


def cas_coherence():
    """Point 5 (15/12) : porte matchengine et ligne d'état du que-faire lisent le même compteur (experiences_deduites.etats)."""
    import aujourdhui as auj
    import avancement as av
    from aujourdhui_sources import lire_experiences
    from experiences_deduites import etats
    jour = dt.date(2026, 12, 15)
    ex = lire_experiences(REGISTRE, jour)
    yield "lire_experiences porte le neutre du YAML", ex.get("neutre") == CONF["neutre"]
    st = etats(reels(), CONF, jour)
    yield "etats : même résultat depuis le YAML et depuis lire_experiences", st == etats(reels(), ex, jour)
    yield "etats E1 au 15/12 (v6) : « E1 : 2 vérifiés sur 4 (v6 amical, réglage joué en base : A 5, B 0 ; manque B) »", \
        st["E1"]["texte"] == "E1 : 2 vérifiés sur 4 (v6 amical, réglage joué en base : A 5, B 0 ; manque B)"
    ok, preuve = av.porte_matchengine({}, [e["id"] for e in CONF["experiences"]], etats=st)
    yield "porte : chaque ligne d'état du compteur est dans sa preuve", all(s["texte"] in preuve for s in st.values()) and not ok
    # que-faire : la ligne du test d'un amical du 15/12 porte la même ligne d'état que la porte
    cols = ["day", "competition_kind", "opponent", "coup_envoi_paris", "verrou_paris"]
    donnees = {"calendrier": (cols, [("2026-12-16", "amical", "Test BC", "2026-12-16T08:00:00", "2026-12-16T07:45:00")]),
               "amical_reglage": (list(reels()[0]), [tuple(r.values()) for r in reels()])}
    ligne = [a for a in auj.plan(donnees, {}, jour, dt.datetime(2026, 12, 15, 12, 0), "", {"experiences": ex})["actions"]
             if "Test BC" in a[2]]
    yield "que-faire : la ligne du test porte la ligne d'état de la porte pour son expérience", \
        len(ligne) == 1 and any(s["texte"] in ligne[0][3] for s in st.values())
    yield "que-faire : plus de « déclaré non vérifié » (la balise n'est qu'une annotation)", \
        bool(ligne) and "déclaré" not in ligne[0][3]
    yield from cas_choix()


def _plan_amical(jour, adversaire, jour_match, amicaux):
    """Rejeu de aujourdhui.plan (sans base, sans fichier écrit) : lignes d'action de l'amical `adversaire` de `jour_match`."""
    import aujourdhui as auj
    from aujourdhui_sources import lire_experiences
    ex = lire_experiences(REGISTRE, jour)
    cols = ["day", "competition_kind", "opponent", "coup_envoi_paris", "verrou_paris"]
    d = jour_match.isoformat()
    donnees = {"calendrier": (cols, [(d, "amical", adversaire, f"{d}T08:00:00", f"{d}T07:45:00")]),
               "amical_reglage": (list(amicaux[0]), [tuple(r.values()) for r in amicaux])}
    res = auj.plan(donnees, {}, jour, dt.datetime.combine(jour, dt.time(16, 45)), "", {"experiences": ex})
    return [a for a in res["actions"] if adversaire in a[2]], res


def cas_choix():
    """Point 1 (15/12, règle N_MAX_A_JOUER décidée par Claude, déléguée par l'utilisateur) : une expérience dont le n requis restant
    dépasse N_MAX_A_JOUER n'est jamais proposée ; parmi les autres, le plus petit n requis restant dans la version du prochain
    amical ; variance non estimable (un niveau à 1 match au plus) : le niveau manquant. Base du 15/12 = REELS."""
    import aujourdhui as auj
    from aujourdhui_sources import lire_experiences
    from experiences_deduites import choix
    jour = dt.date(2026, 12, 15)
    ex = lire_experiences(REGISTRE, jour)
    nm = CONF.get("N_MAX_A_JOUER") or {}
    yield "YAML : N_MAX_A_JOUER = 60, avec raison et date", nm.get("valeur") == 60 and bool(nm.get("raison")) \
        and str(nm.get("date")) == "2026-12-15"
    c = choix(reels(), ex, dt.date(2026, 12, 16))
    s = c["statuts"]
    yield "choix au 16/12 (v6 amical) : E1 non concluable, texte « non concluable par amicaux : n requis ≈ 352 (v5 amical) »", \
        s["E1"]["statut"] == "non_concluable" and "non concluable par amicaux : n requis ≈ 352 (v5 amical)" in s["E1"]["texte"]
    yield "choix au 16/12 : E5 non concluable (plus de 1 000)", \
        s["E5"]["statut"] == "non_concluable" and "n requis > 1 000 (v5 amical)" in s["E5"]["texte"]
    yield "choix au 16/12 : restants E2 26 (31 − B 5), E3 23 (28 − B 5) dans la version v6 amical", \
        (s["E2"]["restant"], s["E3"]["restant"], c["version"]) == (26, 23, "v6 amical")
    yield "choix au 16/12 : E3 niveau A (plus petit restant ; A à 0 match, variance non estimable)", c["propose"] == ("E3", "A")
    am16 = {"match": "New York Nobles", "date": dt.date(2026, 12, 16)}
    t = auj.test_en_cours(ex, am16, reels())
    yield "test_en_cours (que-faire, fiche, validateur) au 16/12 : E3 niveau A, pas E1", \
        t is not None and (t[0]["id"], t[1], t[2]) == ("E3", "A", False)
    ligne, _ = _plan_amical(jour, "New York Nobles", dt.date(2026, 12, 16), reels())
    txt = " ".join(ligne[0][2:4]) if ligne else ""
    yield "rejeu du plan du 15/12 : la ligne de l'amical du 16/12 propose test E3 niveau A, jamais E1 niveau B", \
        len(ligne) == 1 and "test E3 niveau A" in txt and "test E1" not in txt
    # 16/12 simulé : l'amical contre New York Nobles joué comme proposé (Primary aux 4 quarts, le reste neutre, zone Middle)
    j16 = reels() + [{"fixture_id": "s16", "match_day": "2026-12-16", "opponent": "New York Nobles", "agress_uniforme": True,
                      "agress_cran": 2, "zone": "Middle", "tir_cran4_joueurs": 0, "primary_quarts": 4}]
    ligne17, _ = _plan_amical(dt.date(2026, 12, 16), "Benyo Fighters", dt.date(2026, 12, 17), j16)
    txt17 = " ".join(ligne17[0][2:4]) if ligne17 else ""
    yield "rejeu du plan du 16/12 simulé : l'amical du 17/12 propose test E3 niveau A (A 1 : variance non estimable), pas E1", \
        len(ligne17) == 1 and "test E3 niveau A" in txt17 and "test E1" not in txt17
    # variance estimable : A 2 en v6 → le niveau le moins joué (A 2 < B 5)
    a2 = j16 + [{**j16[-1], "fixture_id": "s17", "match_day": "2026-12-17"}]
    yield "A 2, B 5 en v6 : E3 niveau A (le moins joué)", choix(a2, ex, dt.date(2026, 12, 18))["propose"] == ("E3", "A")
    a7 = a2 + [{**j16[-1], "fixture_id": f"t{i}", "match_day": "2026-12-17"} for i in range(5)]
    c7 = choix(a7, ex, dt.date(2026, 12, 18))
    yield "A 7, B 5 en v6 : E3 niveau B (le moins joué), restant 16", (c7["propose"], c7["statuts"]["E3"]["restant"]) == (("E3", "B"), 16)
    fini = a7 + [{**reels()[-1], "fixture_id": f"n{i}", "match_day": "2026-12-17"} for i in range(16)]
    cf = choix(fini, ex, dt.date(2026, 12, 18))
    yield "E3 à 28 en v6 (A 7, B 21) : à conclure, plus proposée ; E2 (restant 31 − 28 = 3) proposée niveau A", \
        cf["statuts"]["E3"]["statut"] == "a_conclure" and cf["propose"] == ("E2", "A")
    # un fait déclaré E1 sur cet amical ne fait pas proposer E1 (non concluable)
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "fait-2026-12-15.md").write_text("- [x] [clé=New York Nobles 16/12] [expérience=E1:A]\n", encoding="utf-8")
        exf = lire_experiences(Path(tmp), jour)
        tf = auj.test_en_cours(exf, am16, reels())
        yield "fait E1:A déclaré pour l'amical : E1 non concluable, ignoré → E3 niveau A", \
            tf is not None and (tf[0]["id"], tf[1]) == ("E3", "A")
    # Une seule fonction : la fiche d'amical lit test_en_cours (donc choix) ; le validateur aussi (aujourdhui.test_en_cours)
    import inspect

    import fiche_amical_basketvibe as fa
    import valider_fiche_basketvibe as vf
    yield "une seule fonction : la fiche et le validateur appellent aujourdhui.test_en_cours, qui appelle experiences_deduites.choix", \
        "auj.test_en_cours(" in inspect.getsource(fa.test_du_match) and "auj.test_en_cours(" in inspect.getsource(vf) \
        and "xd.choix(" in inspect.getsource(auj.test_en_cours)


def main() -> int:
    ko = [(n, g, a) for n, g, a in CAS if g != a]
    for n, ok in cas_compteur():
        if not ok:
            ko.append((n, False, True))
    n_tot = len(CAS) + len(list(cas_compteur()))
    for n, g, a in ko:
        print(f"KO {n} : obtenu {g}, attendu {a}")
    print(f"{n_tot - len(ko)}/{n_tot}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.exit(main())
