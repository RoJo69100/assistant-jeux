"""Contrôle de la couverture des captures (migration gold 077 : gold.couverture_captures, gold.derniere_capture, gold.bv_captures_manquantes).

Lancer : python -I pipelines/test_couverture_captures.py   (code 1 si un contrôle échoue)
Partie A (hors ligne, toujours) : les lignes du plan BasketVibe et Hockey Nation à partir de données figées.
Partie B (base réelle) : déplacée le 02/12 dans pipelines/controles_donnees/test_couverture_captures_base.py (lancée à part).
"""
import datetime as dt
import sys
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent
sys.path.insert(0, str(DOSSIER))
import aujourdhui_hockeynation as hn  # noqa: E402
import test_aujourdhui as ta  # noqa: E402

auj = ta.auj


def main() -> int:
    echecs = 0

    def controle(nom, ok, detail=""):
        nonlocal echecs
        echecs += 0 if ok else 1
        print(f"{'ok ' if ok else 'ÉCHEC'} {nom}{' : ' + detail if detail else ''}")

    # --- A. plan BasketVibe ---
    d = ta.figees()
    d["gold.derniere_capture"] = (["ligne"], [("Dernière capture il y a 2 h",)])
    d["gold.bv_captures_manquantes"] = (["kind", "ref", "libelle", "day", "manque", "age_j"], [
        ("match", "m1", "Opper Cards", dt.date(2026, 11, 10), "box, quarts, play-by-play", None),
        ("club", "kk-bedex", "KK Bedex", None, "effectif", 9.5),
        ("club", "autre", "Autre club", None, "effectif", 8.0),
    ])
    p = auj.plan(d, {}, ta.JOUR, ta.SOIR)
    controle("BV : « Dernière capture il y a X h » dans les autres points", "Dernière capture il y a 2 h" in p["infos"], str(p["infos"][:2]))
    controle("BV : match sans box/quarts/play-by-play réclamé",
             any("Opper Cards (10/11) : box, quarts, play-by-play manquent" in e for e in p["exports"]), str(p["exports"][:3]))
    # 09/12 (consigne de l'utilisateur, « jamais une demande d'export sans preuve du besoin ») : remplace la ligne groupée
    # « Effectif de N club(s) adverse(s) vieux de plus de 7 jours » des exports. Un club vieux n'est un export que s'il est
    # l'adversaire d'un match des 48 h ET que la porte de fraîcheur de ce match est fermée ; sinon une info sans export.
    controle("BV : clubs vieux sans match des 48 h = info, aucun export",
             not any("club" in e.lower() and "7 jours" in e for e in p["exports"])
             and any(i.startswith("2 effectifs de clubs de plus de 7 jours, aucune fiche ne les attend") for i in p["infos"]),
             str(p["exports"][:4]) + " | " + str(p["infos"][:4]))
    em_cols = ["fixture_id", "competition_kind", "day", "opponent", "home", "played", "my_result", "coup_envoi_paris",
               "verrou_paris", "apercu_paris", "page_paris", "sauvegarde", "saisie_export_paris", "joueurs_saisis"]
    amical = ("f1", "amical", dt.date(2026, 11, 7), "KK Bedex", True, False, None, dt.datetime(2026, 11, 7, 8, 0),
              None, None, None, None, None, None)
    d2 = dict(d, etat_match=(em_cols, [amical]))  # Roster jamais exporté dans les données figées : porte d'amical fermée
    p2 = auj.plan(d2, {}, ta.JOUR, ta.SOIR)
    controle("BV : adversaire des 48 h, porte fermée = export nommé",
             any(e.startswith("Effectif de KK Bedex") and "07/11" in e for e in p2["exports"])
             and not any("Autre club" in e for e in p2["exports"])
             and any(i.startswith("1 effectif de club de plus de 7 jours, aucune fiche ne l'attend") for i in p2["infos"]),
             str(p2["exports"][:4]) + " | " + str(p2["infos"][:4]))
    es_cols, es_rows = d["gold.bv_exports_state"]
    frais = [tuple(list(r[:3]) + [ta.SOIR - dt.timedelta(hours=1)] + list(r[4:])) if r[1] == "Équipe (aperçu, joueurs)" else r
             for r in es_rows]
    d3 = dict(d2, **{"gold.bv_exports_state": (es_cols, frais)})
    p3 = auj.plan(d3, {}, ta.JOUR, ta.SOIR)
    controle("BV : adversaire des 48 h, porte ouverte = aucun export",
             not any("KK Bedex" in e for e in p3["exports"])
             and any(i.startswith("2 effectifs de clubs de plus de 7 jours") for i in p3["infos"]),
             str(p3["exports"][:4]) + " | " + str(p3["infos"][:4]))
    loin = amical[:2] + (dt.date(2026, 11, 9),) + amical[3:7] + (dt.datetime(2026, 11, 9, 8, 0),) + amical[8:]
    p4 = auj.plan(dict(d, etat_match=(em_cols, [loin])), {}, ta.JOUR, ta.SOIR)
    controle("BV : adversaire au-delà de 48 h = aucun export", not any("KK Bedex" in e for e in p4["exports"]), str(p4["exports"][:4]))
    p0 = auj.plan(ta.figees(), {}, ta.JOUR, ta.SOIR)
    controle("BV : sans les vues, aucune ligne ajoutée", not any("Dernière capture" in i for i in p0["infos"]) and not any("manquent" in e for e in p0["exports"]))
    controle("BV : requêtes déclarées", "gold.derniere_capture" in auj.REQUETES and "gold.bv_captures_manquantes" in auj.REQUETES)
    d["gold.base_taille"] = (["ligne"], [("Base : 287 Mo sur 500 (plan gratuit), croissance ~1,7 Mo/jour sur 7 jours",)])
    pb = auj.plan(d, {}, ta.JOUR, ta.SOIR)
    controle("BV : ligne « Base : X Mo sur 500 » dans les autres points",
             any(i.startswith("Base : 287 Mo sur 500") for i in pb["infos"]), str(pb["infos"][:3]))
    controle("BV : sans la vue base, aucune ligne Base", not any(i.startswith("Base :") for i in p0["infos"]))
    controle("BV : requête base_taille déclarée", "gold.base_taille" in auj.REQUETES)

    # --- A. plan Hockey Nation ---
    donnees = ta.charger() if hasattr(ta, "charger") else None
    import test_aujourdhui_hockeynation as th  # noqa: E402
    dn = th.charger()
    cols, rows = dn["divers"]
    dn["divers"] = (cols, rows + [("capture", {"game": "hockeynation", "ligne": "Dernière capture il y a 195 h"})])
    r = hn.plan_du_jour(dn, th.JOUR, th.FAIT, th.LEARNINGS, th.DEPUIS)
    controle("HN : « Dernière capture il y a X h » en tête du temps 1", "Dernière capture il y a 195 h" in r["temps1"].splitlines()[:4], r["temps1"].splitlines()[:3].__str__())
    r0 = hn.plan_du_jour(th.charger(), th.JOUR, th.FAIT, th.LEARNINGS, th.DEPUIS)
    controle("HN : sans la vue, aucune ligne ajoutée", "Dernière capture" not in r0["temps1"])

    print(f"\n{'TOUT VERT' if not echecs else str(echecs) + ' ÉCHEC(S)'}")
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())
