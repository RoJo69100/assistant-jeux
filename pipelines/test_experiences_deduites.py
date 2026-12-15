"""Test de experiences_deduites.py (logique seule, sans base).

Lancer : python -I pipelines/test_experiences_deduites.py   (code 1 si un cas se trompe)
"""
import datetime as dt
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aujourdhui_sources import FICHIER_EXPERIENCES  # noqa: E402
from experiences_deduites import plan  # noqa: E402

CONF = yaml.safe_load(FICHIER_EXPERIENCES.read_text(encoding="utf-8"))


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
    ex = lire_experiences(Path(__file__).resolve().parent.parent / "outputs/basketvibe", dt.date(2026, 12, 15))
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
    yield from cas_coherence()


def cas_coherence():
    """Point 5 (15/12) : porte matchengine et ligne d'état du que-faire lisent le même compteur (experiences_deduites.etats)."""
    import aujourdhui as auj
    import avancement as av
    from aujourdhui_sources import lire_experiences
    from experiences_deduites import etats
    jour = dt.date(2026, 12, 15)
    ex = lire_experiences(Path(__file__).resolve().parent.parent / "outputs/basketvibe", jour)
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
    # 15/12 (« Brancher test_en_cours ») : le niveau proposé est le « manque » du même compteur, pas l'alternance du registre
    am = {"match": "Test BC", "date": dt.date(2026, 12, 16)}
    t = auj.test_en_cours(ex, am, reels())
    yield "test_en_cours au 16/12 : E1 niveau B (v6 : A 5, B 0), comme la ligne d'état", \
        t is not None and (t[0]["id"], t[1], t[2]) == ("E1", "B", False) and "manque B" in st["E1"]["texte"]
    yield "que-faire : la ligne du test propose le niveau B de E1", bool(ligne) and "test E1 niveau B" in ligne[0][2] + ligne[0][3]
    deux_b = reels() + [{**reels()[-1], "fixture_id": f"b{i}", "match_day": f"2026-12-0{6 + i}", "agress_cran": 4} for i in range(2)]
    t2 = auj.test_en_cours(ex, am, deux_b)
    yield "test_en_cours : E1 complète en v6 (A 5, B 2) → E5 niveau C (A 1, B 3, C 0)", t2 is not None and (t2[0]["id"], t2[1]) == ("E5", "C")
    t3 = auj.test_en_cours(ex, {"match": "Test BC", "date": dt.date(2026, 12, 7)}, deux_b)
    yield "test_en_cours au 07/12 : seuls les amicaux v6 d'avant comptent (B 1 le 06/12, A 0) → E1 niveau A", \
        t3 is not None and (t3[0]["id"], t3[1]) == ("E1", "A")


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
