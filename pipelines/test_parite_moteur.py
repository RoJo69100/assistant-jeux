"""Parité du moteur unique, étape 2 (03/12/2026) : sorties figées AVANT le déplacement de la porte de fraîcheur et de la
lecture communes (docs/etudes/2026-12-03-moteur-unique.md, section 4, étape 2), comparées après chaque déplacement.

- plan BasketVibe (aujourdhui.rendre et rendre_jour sur les données figées de test_aujourdhui.py) : identique octet pour octet ;
- porte de fraîcheur BasketVibe (fraicheur.verifier, etape0, etape0_transferts, SEUILS) sur 10 cas : identique ;
- Hockey Nation : exports à faire (bloc_exports) sur chaque registre outputs/hockeynation/fait-*.md existant, exports
  périmés de la tactique PRO (porte_tactique d'avant le 03/12) sur 6 cas, temps 1 et temps 2 sans Étape 0 : identiques.
Sans réseau ni base. Figer (une seule fois, avant le déplacement) : python -I pipelines/test_parite_moteur.py --figer
Lancer : python -I pipelines/test_parite_moteur.py   (code 1 si une sortie diffère)
09/12 : bv_plan_figees et bv_plan_figees_sans_fait refigées seules (règle « Un seul calcul du prix d'achat, lu partout »,
docs/regles-utilisateur.md, 2026-12-09) : seules les lignes de transferts changent (la ligne « Enchère maximale 120 000 sur
Martin » de gold.bv_market_bargains disparaît, la demi-ligne Garder « transferts » dit la décision du moteur unique) ; les
autres sorties restent celles du 03/12.
10/12 : les deux mêmes refigées (règle « vente remplaçable à valider », docs/regles-utilisateur.md, 2026-12-10) : seule la ligne
Garder change (« effectif, vente remplaçable : règle non écrite — à valider … » ajoutée) ; les 7 autres sorties identiques.
21/12 : bv_fraicheur et bv_rendre_jour_porte_fermee refigées seules (règle du 21/12, docs/regles-utilisateur.md : page du dernier
match de ligue joué = box par quart OU aperçu d'après-match) : seule la légende « fiche tactique de ligue » des seuils change ;
les 7 autres sorties restent celles d'avant.
22/12 : bv_plan_figees et bv_plan_figees_sans_fait refigées (règle de vente du 22/12, docs/regles-utilisateur.md) : seule la demi-ligne
« vente remplaçable » de la ligne Garder change ; les 7 autres sorties identiques.
23/12 : les trois sorties hn_temps refigées (tâche scouts fusionnée dans le plan, docs/regles-utilisateur.md) : colonne
« Suivante » au temps 1, tableau « Cibles des scouts » au temps 2 ; les 6 autres sorties identiques.
"""
import datetime as dt
import importlib.util
import json
import re
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import amical_auto  # noqa: E402
amical_auto.actif = lambda: True  # 18/12 (étape 2) : ce test affirme le comportement d'avant, amical_auto vrai ; le mode faux est dans test_amical_auto
FIGE = ICI / "jeu_essai" / "parite"
RACINE = ICI.parent


def _module(nom):
    spec = importlib.util.spec_from_file_location(nom, ICI / f"{nom}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ---- BasketVibe ------------------------------------------------------------------------------------------------------------

def basketvibe():
    ta = _module("test_aujourdhui")
    auj, out = ta.auj, {}
    out["bv_plan_figees"] = ta.texte(ta.figees(), fait=ta.FAIT, sources=ta.sources_essai())
    out["bv_plan_figees_sans_fait"] = ta.texte(ta.figees())
    res = {"actions": [(None, 1, "Composition J5 contre Naked Spartans : lance l'agent tactique (aperçu du 10/11 en base)", "", "s")],
           "exports": [], "garder": [], "infos": [], "capacite": None}
    jour, maint = dt.date(2026, 11, 10), dt.datetime(2026, 11, 10, 15, 50)
    # 18/12 : la ligne « À exporter pour le plan de … » (dernière ligne, test_exports_prochain_passage.py) n'est pas figée : elle dépend de passages.yaml
    sans_ligne = [re.sub(r"\n(?:À exporter pour|Aucun export à refaire|Exports à refaire pour)[^\n]*\n", "", t) for t in auj.rendre_jour(res, {}, {}, jour, maint, {}, etudes=[], base=ta.ESSAI)]
    out["bv_rendre_jour_porte_fermee"] = "\n=====\n".join(sans_ligne)
    import fraicheur as fr
    tf = {}
    maint = dt.datetime(2026, 11, 30, 11, 20)

    def etat(**ages):
        return ["ecran", "dernier_paris"], [[e, None if h is None else (maint - dt.timedelta(hours=h)).isoformat()] for e, h in ages.items()]
    frais = {fr.ROSTER: 2, fr.MARCHE: 2, fr.ENCHERES: 2, fr.FINANCES: 2, fr.ENTRAINEMENT: 2}
    cols = ["fixture_id", "competition_kind", "day", "opponent", "played", "coup_envoi_paris", "apercu_paris", "page_paris"]
    j12 = ["j12", "ligue", "2026-11-28", "Chara legends", True, "2026-11-28T20:00:00", "2026-11-28T10:00:00", "2026-11-28T22:30:00"]
    j13 = ["j13", "ligue", "2026-11-30", "Eindhoven Wizards", False, "2026-11-30T20:00:00", "2026-11-30T10:39:00", None]
    ami = ["a1", "amical", "2026-12-01", "Cordoba Knicks", False, "2026-12-01T08:00:00", None, None]
    j12_sans_page = j12[:7] + [None]
    j13_sans_apercu = j13[:6] + [None, None]
    cas = {
        "frais": (frais, (j12, j13, ami)),
        "roster_30": (dict(frais, **{fr.ROSTER: 30}), (j12, j13, ami)),
        "roster_72": (dict(frais, **{fr.ROSTER: 72}), (j12, j13, ami)),
        "roster_71_amical_seul": (dict(frais, **{fr.ROSTER: 71}), (ami,)),
        "roster_absent": ({k: v for k, v in frais.items() if k != fr.ROSTER}, (j12, j13, ami)),
        "marche_6": (dict(frais, **{fr.MARCHE: 6}), (j12, j13, ami)),
        "marche_5_finances_24": (dict(frais, **{fr.MARCHE: 5, fr.FINANCES: 24}), (j12, j13, ami)),
        "entrainement_avant_dimanche": (dict(frais, **{fr.ENTRAINEMENT: 40}), (j12, j13, ami)),
        "page_et_apercu_absents": (frais, (j12_sans_page, j13_sans_apercu)),
        "tout_absent": ({}, (j12, j13, ami)),
    }
    for nom, (ages, matchs) in cas.items():
        d = {"gold.bv_exports_state": etat(**ages), "etat_match": (cols, [list(m) for m in matchs])}
        m = fr.verifier(d, maint)
        tf[nom] = "\n".join([repr(m), sorted(fr.portes_fermees(m)).__repr__(), fr.etape0(m), fr.etape0_transferts(m),
                             fr.raison(m, "tactique_ligue"), fr.raison(m, "transferts")])
    m = fr.verifier({"gold.bv_exports_state": None, "etat_match": (cols, [j13])}, maint)
    tf["illisible"] = repr(m) + "\n" + fr.etape0(m)
    out["bv_fraicheur"] = "\n\n#####\n".join(f"[{k}]\n{v}" for k, v in tf.items()) + "\n" + repr(
        [fr.SEUILS, fr.NOMS, fr.MARCHE_MAX_H, fr.DUREE_MATCH, fr.LIBELLES, fr.dernier_dimanche_4h(maint),
         [fr.porte_agent(a, g) for a, g in (("tactique", "amical"), ("tactique", "ligue"), ("police", None), ("entrainement", None))]])
    return out


# ---- Hockey Nation ---------------------------------------------------------------------------------------------------------

def hockeynation():
    th = _module("test_aujourdhui_hockeynation")
    hn, out = th.hn, {}
    import fraicheur  # 03/12 : porte_tactique supprimée, remplacée par fraicheur.perimes (mêmes sorties attendues)
    porte = getattr(hn, "porte_tactique", None) or (lambda d: fraicheur.perimes(
        "hockeynation", "tactique_pro", hn.divers(d, "export"), lisible=bool(d.get("divers"))))

    def vieillir(ecran, age, statut="🟧 à refaire"):
        def f(l):
            for r in l:
                if r["k"] == "export":
                    e = json.loads(r["v"])
                    if e["ecran"].startswith(ecran):
                        e["age_h"], e["statut"] = age, statut
                        r["v"] = json.dumps(e, ensure_ascii=False)
        return f
    variantes = {"frais": th.avec_match_pro(th.charger()), "roster_30": th.modifier(th.avec_match_pro(th.charger()), "divers", vieillir("Roster", 30)),
                 "roster_24": th.modifier(th.avec_match_pro(th.charger()), "divers", vieillir("Roster", 24, "🟩 à jour")),
                 "lineups_82": th.modifier(th.avec_match_pro(th.charger()), "divers", vieillir("Lineups PRO", 82)),
                 "scouting_25": th.modifier(th.avec_match_pro(th.charger()), "divers", vieillir("Scouting staff", 25, "🟩 à jour")),
                 "illisible": dict(th.avec_match_pro(th.charger()), divers=None)}
    sans_lineups = th.avec_match_pro(th.charger())
    th.modifier(sans_lineups, "divers", lambda l: l.remove(next(r for r in l if r["k"] == "export" and "Lineups PRO" in r["v"])))
    variantes["lineups_absent"] = sans_lineups
    out["hn_porte"] = "\n".join(f"[{k}] {porte(d)!r}" for k, d in variantes.items())
    reels = sorted((RACINE / "outputs" / "hockeynation").glob("fait-*.md"))
    registres = [f for f in reels if f.name <= "fait-2026-12-02.md"] + [th.ESSAI / "fait-2026-11-06.md"]  # bornés au figeage
    lignes = []
    for f in registres:
        fait = f.read_text(encoding="utf-8").lower().replace("’", "'").splitlines()
        for k, d in variantes.items():
            jeux = hn.lignes(d, "jeux")
            lignes.append(f"[{f.name} / {k}] {hn.bloc_exports(d, fait, th.JOUR, jeux)!r}")
    out["hn_bloc_exports"] = "\n".join(lignes)
    with th.nations(True):  # 30/12 : sorties figées avant l'interrupteur `nations.ouvert`, et qui ne doivent pas en dépendre
        out["hn_temps1_frais"] = th.plan(th.avec_match_pro(th.charger()))["temps1"]
        out["hn_temps1_roster_30"] = th.plan(variantes["roster_30"])["temps1"]
        out["hn_temps2_frais"] = th.plan(th.avec_match_pro(th.charger()))["temps2"]
    return out


def sorties():
    return {**basketvibe(), **hockeynation()}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    s = sorties()
    if "--figer" in sys.argv:
        FIGE.mkdir(parents=True, exist_ok=True)
        for k, v in s.items():
            (FIGE / f"{k}.txt").write_text(v, encoding="utf-8")
        print(f"figé : {len(s)} sorties dans {FIGE.relative_to(RACINE)}")
        return 0
    ko = 0
    for k, v in s.items():
        f = FIGE / f"{k}.txt"
        same = f.exists() and f.read_text(encoding="utf-8") == v
        ko += not same
        print(("OK  " if same else "ÉCHEC ") + f"{k} identique à la sortie figée")
        if not same and f.exists():
            a, b = f.read_text(encoding="utf-8").splitlines(), v.splitlines()
            diff = next((i for i in range(max(len(a), len(b))) if (a[i:i + 1] != b[i:i + 1])), None)
            print(f"   ligne {diff}: figé {a[diff:diff + 1]!r}\n   obtenu {b[diff:diff + 1]!r}")
    print(f"{len(s) - ko}/{len(s)}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.exit(main())
