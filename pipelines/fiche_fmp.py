"""Fiche FMP des deux équipes : meilleur onze et banc, cases à changer en rouge (u 30/12 : « très ressemblant aux autres »).

  python -I pipelines/fiche_fmp.py                      écrit outputs/fmp/fiche-AAAA-MM-JJ.md et la page
  python -I pipelines/fiche_fmp.py --publiee <url>      note l'adresse de la page publiée

Source : la dernière page Composition capturée de chaque équipe (note par poste et forme de chaque joueur).
Note utile = note au poste × (1 + 2 % par point de forme d'écart à 20) : le manuel (Topic 12) donne (note, forme)
(20, 20) équivalent à (22,1 ; 15), soit environ 2 % de note par point de forme. La formation saisie est gardée.
Test : pipelines/test_fiche_fmp.py.
"""
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_fmp_club as club  # noqa: E402
import fiche_fmp_jeunes as suivi  # noqa: E402
import fiche_fmp_joueur as joueurs  # noqa: E402
import fiche_html_teamsoccer as commun  # noqa: E402
import jeux_lite  # noqa: E402

BASE = Path(__file__).resolve().parent.parent / "outputs" / "fmp"
EQUIPES = {"9054": "Chomelix Cows", "11567": "Chomelix Calf", "10380": "Ben Ahmed Donkey", "11486": "Ben Ahmed Filly"}
PAYS = {9054: "fr", 11567: "fr", 10380: "ma", 11486: "ma"}  # pays du club : France Ligue 3, Maroc Botola
DESCRIPTION = "Fiche de saisie pour un jeu de gestion de football : composition et banc en tableaux, cases à changer en rouge."
# code de poste du jeu : ligne (4 D, 8 MD, 16 M, 32 MO, 64 A) + côté (1 gauche, 2 droite)
POSTES = {0: "GK", 4: "DC", 5: "DL", 6: "DR", 8: "DMC", 9: "DML", 10: "DMR", 16: "MC", 17: "ML", 18: "MR",
          32: "OMC", 33: "OML", 34: "OMR", 64: "FC"}
AILES = {4: "D", 8: "DM", 16: "M", 32: "OM"}  # place de banc « les deux côtés » (côté 3)
GARDE = 1.0  # à un point près, le titulaire en place reste (aucun changement pour rien)


def _nom(i: dict) -> str:
    return f"{str(i.get('name') or '?')[0]}.{i.get('lastName') or ''}"


def _joueurs(compo: dict) -> list:
    return [p.get("info", p) for cle in ("field", "reserves", "tribune") for p in compo.get(cle) or []]


def note(i: dict, poste: str) -> float:
    return (i.get("allRatings") or {}).get(poste, 0) * (1 + 0.02 * (float(i.get("form") or 20) - 20))


def _affecter(postes: list, joueurs: list, actuels: list) -> list:
    """Un joueur par poste, somme des notes utiles maximale (programmation dynamique sur les postes remplis)."""
    meilleur = {0: (0.0, ())}
    for i in joueurs:
        for masque, (total, choix) in list(meilleur.items()):
            for k, poste in enumerate(postes):
                if masque >> k & 1:
                    continue
                t = total + note(i, poste) + (GARDE if actuels[k] == i["id"] else 0)
                m = masque | 1 << k
                if m not in meilleur or t > meilleur[m][0]:
                    meilleur[m] = (t, choix + ((k, i),))
    plein = max(meilleur, key=lambda m: (bin(m).count("1"), meilleur[m][0]))
    par_poste = dict(meilleur[plein][1])
    return [par_poste.get(k) for k in range(len(postes))]


def _place(code: int) -> tuple:
    """Place de banc (code - 128) : (libellé, postes acceptés)."""
    r = code - 128
    if r in POSTES:
        return POSTES[r], [POSTES[r]]
    ligne = r & ~3
    if r & 3 == 3 and ligne in AILES:
        return f"{AILES[ligne]} aile", [f"{AILES[ligne]}L", f"{AILES[ligne]}R"]
    return f"place {code}", []


def composer(compo: dict) -> dict:
    """{onze, banc, alertes, pays} : meilleur onze sur la formation saisie, puis le banc place par place."""
    titulaires = sorted((p.get("info", p) for p in compo.get("field") or []), key=lambda i: i.get("position", 0))
    valides = [i for i in _joueurs(compo) if not i.get("injuried")]
    postes = [POSTES.get(i.get("position"), "MC") for i in titulaires]
    choix = _affecter(postes, valides, [i["id"] for i in titulaires])
    onze = [{"poste": p, "nom": _nom(i), "id": i["id"], "note": i["allRatings"].get(p, 0), "forme": i.get("form"),
             "change": i["id"] != avant["id"], "avant": _nom(avant)}
            for p, avant, i in zip(postes, titulaires, choix) if i]
    pris = {l["id"] for l in onze}
    banc = []
    reserves = sorted((p.get("info", p) for p in compo.get("reserves") or []), key=lambda i: i.get("position", 0))
    for avant in reserves:
        libelle, acceptes = _place(avant.get("position", 0))
        libres = [i for i in valides if i["id"] not in pris]
        if not libres or not acceptes:
            continue
        valeur = lambda i: max(note(i, p) for p in acceptes) + (GARDE if i["id"] == avant["id"] else 0)  # noqa: E731, B023
        i = max(libres, key=valeur)
        pris.add(i["id"])
        banc.append({"poste": libelle, "nom": _nom(i), "id": i["id"], "note": max(i["allRatings"].get(p, 0) for p in acceptes),
                     "forme": i.get("form"), "change": i["id"] != avant["id"], "avant": _nom(avant)})
    noms = {i["id"]: _nom(i) for i in _joueurs(compo)}
    terrain, assis = {l["id"] for l in onze}, {l["id"] for l in banc}
    alertes = []
    for cle, libelle in (("captn", "capitaine"), ("pkick", "tireur de penalty"), ("dkick", "tireur de coup franc direct"),
                         ("ckick", "tireur de corner")):
        premier = ((compo.get("rorders") or {}).get(cle) or {}).get("0")
        if premier and premier not in terrain:
            alertes.append(f"{libelle} n° 1 hors du onze : {noms.get(premier, premier)}")
    for o in compo.get("corders") or []:
        x = o.get("order") or {}
        if x.get("idin") and x.get("idout") and (x["idout"] not in terrain or x["idin"] not in assis):
            alertes.append(f"remplacement programmé à revoir : {noms.get(x['idin'], '?')} pour {noms.get(x['idout'], '?')}")
    ids = terrain | assis
    pays = sum(1 for i in _joueurs(compo) if i["id"] in ids and i.get("nationCode") == PAYS.get(int(compo.get("teamID") or 9054)))
    return {"onze": onze, "banc": banc, "alertes": alertes, "pays": pays}


def kine(compo: dict) -> list:
    """Les trois formes les plus basses sous 16 (le centre de kinésithérapie ne traite que sous 16)."""
    bas = sorted((float(i["form"]), _nom(i)) for i in _joueurs(compo) if float(i.get("form") or 99) < 16)
    return [(n, f) for f, n in bas[:3]]


def _table(titre: str, lignes: list) -> list:
    out = [f"## {titre}", "", "| Poste | Joueur | Note | Forme | À la place de |", "|---|---|---|---|---|"]
    for l in lignes:
        nom = f"{l['nom']} 🔁" if l["change"] else l["nom"]
        out.append(f"| {l['poste']} | {nom} | {l['note']} | {l['forme']} | {l['avant'] if l['change'] else '—'} |")
    return out + [""]


ONGLETS = (("du jour", "Jeunes à suivre"), ("jeunes à suivre", "Jeunes à suivre"), ("onze", "Compos"), ("banc", "Compos"), ("effectif", "Effectifs"), ("académie", "Académie et scouts"), ("scouts", "Académie et scouts"),
           ("potentiel", "Potentiel"), ("talents", "Potentiel"), ("entraînement", "Entraînement"), ("infrastructures", "Infrastructures"),
           ("stade", "Stade"), ("finances", "Finances"), ("contrôle", "Contrôle"))


def onglet(titre: str) -> tuple:
    """(rang, nom d'onglet) d'un titre de section : à faire, tout Chomelix, puis tout Ben Ahmed, calendrier, manques."""
    if titre.startswith("À faire"):
        return (0, 0), "À faire"
    if titre.startswith("Calendrier"):
        return (3, 0), "Calendrier"
    if titre.startswith("Ce qui me manque"):
        return (4, 0), "Manques"
    club_ = 2 if "Ben Ahmed" in titre else 1
    suite = titre.split("—", 1)[-1]
    for i, (mot, nom) in enumerate(ONGLETS):
        if mot in suite:
            return (club_, next(k for k, (_, n) in enumerate(ONGLETS) if n == nom)), "Ben Ahmed" if club_ == 2 else nom
    return (club_, len(ONGLETS)), "Ben Ahmed" if club_ == 2 else "Autre"


def ordonner(texte: str) -> str:
    tete, *blocs = texte.rstrip("\n").split("\n## ")
    blocs = sorted((b.rstrip("\n") for b in blocs), key=lambda b: onglet(b.split("\n", 1)[0])[0])
    return tete.rstrip("\n") + "".join(f"\n\n## {b}" for b in blocs) + "\n"


def fiche(equipes: dict, heure: str, suite: list = (), en_plus: list = ()) -> str:
    """equipes : {nom: (composition, date de la capture) ou None} ; suite : sections du club entier."""
    a_faire, corps = [], []
    for nom, donnees in equipes.items():
        if not donnees:
            a_faire.append(("🟥 URGENT", "Export", f"{nom} : ouvre la page Composition (userscript actif), aucune composition en base"))
            continue
        compo, le = donnees
        c = composer(compo)
        n = sum(l["change"] for l in c["onze"] + c["banc"])
        jour = f"{le[8:10]}/{le[5:7]}"
        if jour != heure[:5]:
            a_faire.append(("🟥 URGENT", "Export", f"{nom} : rouvre la page Composition, le relevé date du {jour}"))
        a_faire.append(("🟧 IMPORTANT", "Composition",
                        f"{nom} : {n} cases à changer, puis Enregistrer" if n else f"{nom} : rien à changer"))
        k = kine(compo)
        if k:
            a_faire.append(("🟧 IMPORTANT", "Entraînement", f"{nom} : kiné, place " + ", ".join(f"{x} (forme {v})" for x, v in k)))
        corps += _table(f"{nom} — onze (relevé du {jour})", c["onze"]) + _table(f"{nom} — banc", c["banc"])
        corps += [f"Joueurs du pays sur le terrain et le banc : {c['pays']}.", ""] + [f"- {a}" for a in c["alertes"]] + [""]
    tete = [f"# FMP — fiche du {heure} (Chomelix Cows et Ben Ahmed Donkey)", "",
            "En rouge sur la page (🔁 ici) : les cases à changer.", "", "## À faire", "",
            "| Priorité | Catégorie | Action |", "|---|---|---|"]
    a_faire += list(en_plus)
    a_faire.sort(key=lambda l: ("Ben Ahmed" in l[2], l[0] != "🟥 URGENT"))
    return ordonner("\n".join(tete + [f"| {p} | {c} | {a} |" for p, c, a in a_faire] + [""] + corps + list(suite)) + "\n")


CSS = ("nav{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0;position:sticky;top:0;background:var(--bg);padding:8px 0}"
       "nav a{padding:4px 10px;border:1px solid var(--line);border-radius:4px;background:var(--card);color:inherit;text-decoration:none}"
       "h2{scroll-margin-top:96px}")


def page(texte: str) -> tuple:
    """Rendu commun, plus les onglets en haut comme la fiche Hockey Nation (30/12)."""
    brut, n = commun.page(texte, "Fiche FMP", DESCRIPTION, css=CSS)
    tete, *parts = brut.split("<h2")
    menu, morceaux = {}, []
    for i, part in enumerate(parts):
        titre = part.split(">", 1)[1].split("</h2>")[0]
        menu.setdefault(onglet(titre)[1], f"p{i}")
        morceaux.append(f'<h2 id="p{i}"{part}')
    nav = "<nav>" + "".join(f'<a href="#{i}">{nom}</a>' for nom, i in menu.items()) + "</nav>\n"
    return tete + nav + "".join(morceaux), n


def actions_jeunes(clubs: dict, liste: list, scouts: dict) -> list:
    """Lignes « À faire » : engager les jeunes de l'académie bien notés."""
    out = []
    for groupe, equipes in joueurs.GROUPES:
        bons = [j["nom"] for j in (clubs.get(equipes[0]) or {}).get("recrues") or [] if j["note"] >= club.ENGAGER]
        s = scouts.get(groupe) or []
        if bons and s:
            premiers = joueurs._court(max(s, key=lambda x: x[c])["name"] for c in ("blo", "psy"))
            out.append(("🟧 IMPORTANT", "Académie/Draft", f"{equipes[0]} : engager {', '.join(bons)}, puis envoyer {premiers} sur chacun"))
    return out


def lire_compos() -> dict:
    """Dernière page Composition capturée de chaque équipe."""
    import sql  # noqa: PLC0415
    _, lignes = sql.executer(
        "select max(id)::text as id, coalesce(payload->>'body','')::json->>'teamID' as equipe from bronze.raw_pages "
        "where game='fmp' and page_type='team_lineup' and payload->>'body' like '{\"field\"%' group by 2")
    ids = {str(e): int(i) for i, e in lignes}
    out = {}
    for equipe, nom in EQUIPES.items():
        if equipe not in ids:
            out[nom] = None
            continue
        _, v = sql.executer(f"select bronze.payload_at({ids[equipe]}, array['body']::text[]) as valeur")
        _, d = sql.executer(f"select captured_at::date::text as le from bronze.raw_pages where id={ids[equipe]}")
        corps = v[0][0]
        out[nom] = (json.loads(corps) if isinstance(corps, str) else corps, d[0][0])
    return out


def lire_entrainement() -> list:
    """[(données, ordre affiché, heure de Paris)] des pages Entraînement, la plus récente d'abord."""
    import fiche_fmp_vue as vue  # noqa: PLC0415
    import sql  # noqa: PLC0415

    def derniers(motif: str, cle: str, n: int) -> list:
        _, ids = sql.executer("select id::text as id, to_char(captured_at at time zone 'Europe/Paris', 'DD/MM HH24:MI') as le "
                              f"from bronze.raw_pages where game='fmp' and page_type='team_training' and payload->>'{cle}' like '%{motif}%' "
                              f"order by captured_at desc limit {n}")
        return [(sql.executer(f"select bronze.payload_at({int(i)}, array['{cle}']::text[]) as valeur")[1][0][0], le) for i, le in ids]

    pages = [(json.loads(c) if isinstance(c, str) else c, le) for c, le in derniers('"gkList"', "body", 8)]
    ordres = [vue.ordre_entrainement(t) for t, _ in derniers("Planning", "text", 8)]
    return pages, ordres


def fiche_club(rang: int, compos: dict, entrainements: tuple, jour: dt.date, calendrier: list, heure: str) -> str:
    """Texte de la fiche d'un club de fiche_fmp_club.CLUBS."""
    import fiche_fmp_vue as vue  # noqa: PLC0415
    nom, principale, nom_u23, u23 = club.CLUBS[rang]
    pages, ordres = entrainements
    train = vue.choisir_entrainement([p for p, _ in pages], principale)
    le = next(quand for p, quand in pages if p is train)
    recues = {equipe: compos[n] for equipe, n in ((principale, nom), (u23, nom_u23)) if compos.get(n)}
    releves = ", ".join([f"entraînement {le}"] + [f"composition {vue.NOMS_EQUIPES[e]} {d[8:10]}/{d[5:7]}" for e, (_, d) in recues.items()])
    donnees = {"club_nom": nom.rsplit(" ", 1)[0], "equipes": (principale, u23), "compos": {e: c for e, (c, _) in recues.items()},
               "train": train, "ordre": vue.choisir_ordre(ordres, {p["fullName"] for p in train["gkList"] + train["plList"]}),
               "fiches": {j["nom"]: j for j in joueurs.lire((nom, nom_u23))}, "club": club.lire(principale, u23),
               "jour": jour.isoformat(), "calendrier": calendrier, "releves": releves}
    return vue.fiche(donnees, heure)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) == 3 and sys.argv[1] == "--publiee":
        print(commun.publiee(sys.argv[2], BASE))
        return
    from zoneinfo import ZoneInfo  # noqa: PLC0415

    texte, lien, consigne = construire(dt.datetime.now(ZoneInfo("Europe/Paris")))
    print(texte)
    print(lien or consigne)


def construire(maintenant) -> tuple:
    """(texte de la fiche des deux clubs, lien à citer, consigne de publication) ; écrit la fiche et sa page."""
    import fiche_fmp_vue as vue  # noqa: PLC0415
    jour = maintenant.date()
    compos = lire_compos()
    reg = jeux_lite.charger(jeux_lite.REGISTRE)
    rythme = next(j for j in reg["jeux"] if j["slug"] == "fmp")["rythme"]
    manuelles = [t for d in (jour, jour + dt.timedelta(days=6))
                 for t in jeux_lite.lire_semaine(jeux_lite.RACINE / "data" / "manual" / "semaine" / f"{jeux_lite.semaine_de(d)}.yaml")
                 if t.get("jeu") == "fmp"]
    manuelles = list({(t["jour"], str(t["heure"]), t["quoi"]): t for t in manuelles}.values())
    entrainements = lire_entrainement()
    calendrier = club.calendrier(rythme, manuelles, jour)  # commun aux deux clubs, une fois à la fin
    texte = "".join(fiche_club(k, compos, entrainements, jour, calendrier if k == len(club.CLUBS) - 1 else [], f"{maintenant:%d/%m %H:%M}")
                    for k in range(len(club.CLUBS)))
    BASE.mkdir(parents=True, exist_ok=True)
    (BASE / f"fiche-{maintenant:%Y-%m-%d}.md").write_text(texte, encoding="utf-8")
    lien, consigne = commun.ecrire(texte, BASE, vue.page, "fiche_fmp.py")
    return texte, lien, consigne


if __name__ == "__main__":
    main()
