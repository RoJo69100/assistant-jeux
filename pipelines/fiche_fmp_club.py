"""Fiche FMP, le club entier (u 30/12 : « tous les joueurs, tous les jeunes, tous les scouts », stade, finances, calendrier).

Sections ajoutées à la fiche par pipelines/fiche_fmp.py. Chaque chiffre vient de la dernière page capturée de l'écran ; ce qui
n'a pas été reçu est listé, jamais inventé. Test : pipelines/test_fiche_fmp_club.py.
"""
import datetime as dt
import json
import re

JOURS = ("Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim")
NOMS_JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
# (club, id, équipe U23, id U23)
CLUBS = (("Chomelix Cows", 9054, "Chomelix Calf", 11567), ("Ben Ahmed Donkey", 10380, "Ben Ahmed Filly", 11486))
ORDRE = ("GK", "DL", "DC", "DR", "DML", "DMC", "DMR", "ML", "MC", "MR", "OML", "OMC", "OMR", "FC")
# 4-4-2 choisi pour l'équipe sans page Composition : (poste, postes préférés acceptés, dans l'ordre)
FORMATION = (("GK", ("GK",)), ("DL", ("DL",)), ("DC", ("DC",)), ("DC", ("DC",)), ("DR", ("DR",)),
             ("ML", ("ML", "DML", "OML")), ("MC", ("MC", "DMC", "OMC")), ("MC", ("MC", "DMC", "OMC")),
             ("MR", ("MR", "DMR", "OMR")), ("FC", ("FC",)), ("FC", ("FC",)))
ATTENDUS = (("joueurs", "joueurs"), ("scouts", "scouts"), ("stade", "stade"), ("structures", "infrastructures"),
            ("finances", "finances"))


def _nb(x) -> str:
    return f"{int(round(x)):,}".replace(",", " ")


def effectif(nom: str, joueurs: list) -> list:
    infos = sorted((p["info"] for p in joueurs),
                   key=lambda i: (ORDRE.index(i["fp"]) if i["fp"] in ORDRE else 99, -(i.get("rating") or 0)))
    out = [f"## {nom} — effectif ({len(infos)} joueurs)", "", "| Poste | Joueur | Âge | Note | IQ |", "|---|---|---|---|---|"]
    for i in infos:
        blesse = " (blessé)" if i.get("injuried") else ""
        out.append(f"| {i['fp']} | {i['name']}{blesse} | {i.get('years')}.{int(i.get('months') or 0):02d} | {i.get('rating')} | {_nb(i.get('qi') or 0)} |")
    return out + [""]


def onze_sans_forme(infos: list) -> list:
    """[(poste, nom, note)] : meilleure note au poste préféré, sans blessé ; un poste sans candidat reste vide."""
    libres = sorted((i for i in infos if not i.get("injuried")), key=lambda i: -(i.get("rating") or 0))
    out = []
    for poste, acceptes in FORMATION:
        i = next((x for a in acceptes for x in libres if x["fp"] == a), None)
        if i:
            libres.remove(i)
            out.append((poste, i["name"], i.get("rating")))
    return out


def section_sans_forme(nom: str, joueurs: list) -> list:
    out = [f"## {nom} — onze proposé (sans la forme : sa page Composition n'est pas reçue)", "",
           "4-4-2 de mon choix, meilleure note au poste préféré.", "", "| Poste | Joueur | Note |", "|---|---|---|"]
    return out + [f"| {p} | {n} | {r} |" for p, n, r in onze_sans_forme([p["info"] for p in joueurs])] + [""]


def scouts(nom: str, liste: list) -> list:
    out = [f"## {nom} — scouts ({len(liste)})", "",
           "| Scout | Âge | Phy | Psy | Blo | Déf | Mil | Att | Salaire |", "|---|---|---|---|---|---|---|---|---|"]
    for s in sorted(liste, key=lambda s: s["name"]):
        notes = " | ".join(str(s.get(k)) for k in ("phy", "psy", "blo", "def", "mid", "att"))
        out.append(f"| {s['name']} | {(s.get('age') or {}).get('years')} | {notes} | {_nb(s.get('wage') or 0)} |")
    return out + [""]


def stade(nom: str, d: dict, supporters: dict = None) -> list:
    s = d.get("stadium") or {}
    places, abonnes, debout = s.get("stands") or {}, s.get("seasTkts") or {}, d.get("standingPlacePrice") or 0
    out = [f"## {nom} — stade", "", "| Tribune | Places | Abonnés | Billet |", "|---|---|---|---|"]
    for cle, libelle, fois in (("sta", "Debout", 1), ("std", "Assises", 2), ("cov", "Couvertes", 4), ("vip", "VIP", 12)):
        out.append(f"| {libelle} | {_nb(places.get(cle, 0))} | {_nb(abonnes.get(cle, 0))} | {_nb(debout * fois)} |")
    out.append(f"| Total | {_nb(places.get('tot', 0))} | {_nb(abonnes.get('tot', 0))} | — |")
    if supporters:
        out += ["", f"Supporters : {_nb(supporters.get('count', 0))}, humeur {supporters.get('mood')}."]
    return out + [""]


def structures(nom: str, d: dict) -> list:
    noms = (("marketing", "Merchandising", "Marketing"), ("other", "Nourriture & boissons", "FoodAndBeverage"),
            ("training", "Entraînement", "Training"), ("academy", "Académie", "Academy"), ("medical", "Centre médical", "Medical"),
            ("physio", "Kinésithérapie", "Physio"))
    niveaux, detail = d.get("structures") or {}, d.get("structuresData") or {}
    out = [f"## {nom} — infrastructures", "", "| Bâtiment | Niveau | Entretien / semaine | Niveau suivant |", "|---|---|---|---|"]
    for cle, libelle, donnee in noms:
        x = detail.get(f"#{donnee}") or detail.get(donnee) or {}
        out.append(f"| {libelle} | {niveaux.get(cle, '?')} | {_nb(x.get('maintainCost', 0))} | {'max' if niveaux.get(cle) == 15 else _nb(x.get('levelCostNext', 0))} |")
    return out + [""]


def finances(nom: str, d: dict) -> list:
    sem, avant = d.get("week") or {}, d.get("lastWeek") or {}
    out = [f"## {nom} — finances", "", "| Poste | Cette semaine | Semaine passée |", "|---|---|---|"]
    for cle, libelle in (("tic", "Billetterie"), ("spo", "Sponsors"), ("tlv", "Télévision"), ("mar", "Merchandising"), ("pri", "Primes"),
                         ("oth", "Autres"), ("tra", "Transferts"), ("wag", "Salaires"), ("mai", "Entretien"), ("bui", "Construction"),
                         ("cas", "Caisse")):
        out.append(f"| {libelle} | {_nb(sem.get(cle, 0))} | {_nb(avant.get(cle, 0))} |")
    return out + [""]


def calendrier(rythme: list, manuelles: list, aujourdhui: dt.date) -> list:
    out = ["## Calendrier des 7 jours", "", "| Jour | Heure (Paris) | Quoi |", "|---|---|---|"]
    for k in range(7):
        d = aujourdhui + dt.timedelta(days=k)
        jour = [t for t in rythme if t["jour"] in ("tous", NOMS_JOURS[d.weekday()])
                and str(t.get("du") or "0000") <= d.isoformat() <= str(t.get("au") or "9999")]
        jour += [t for t in manuelles if str(t.get("jour")) == d.isoformat()]
        for t in sorted(jour, key=lambda t: str(t["heure"])):
            out.append(f"| {JOURS[d.weekday()]} {d:%d/%m} | {t['heure']} | {t['quoi']} |")
    return out + [""]


def dater(lignes: list, le: str) -> list:
    """Ajoute la date du relevé au titre : une page ancienne ne passe jamais pour du jour."""
    return [f"{lignes[0]} — relevé du {le[8:10]}/{le[5:7]}"] + lignes[1:] if le else lignes


def manques(clubs: dict, compos: set, aujourdhui: dt.date = None) -> list:
    """clubs = {nom: données lues} ; compos = noms des équipes dont la page Composition est reçue."""
    out = ["## Ce qui me manque", "", "| Équipe | Pas reçu ou ancien |", "|---|---|"]
    for nom, d in clubs.items():
        absent = ([] if nom in compos else ["composition"]) + [libelle for cle, libelle in ATTENDUS if not d.get(cle)]
        for cle, libelle in ATTENDUS:
            le = (d.get("dates") or {}).get(cle)
            if le and aujourdhui and le < aujourdhui.isoformat():
                absent.append(f"{libelle} (ancien : {le[8:10]}/{le[5:7]})")
        if absent:
            out.append(f"| {nom} | {', '.join(absent)} |")
    for _, _, u23, _ in CLUBS:
        if u23 not in compos:
            out.append(f"| {u23} | composition (formes et notes par poste) |")
    out += ["| Saison 18 | calendrier du championnat, pas encore publié |", ""]
    return out


def lire_academie(texte: str) -> list:
    """Jeunes proposés par l'académie (page Académie) : note de l'académie, âge, poste."""
    t = "|".join(x for x in (" ".join(l.split()) for l in texte.splitlines()) if x)
    motif = r"Evaluation par l'Académie\|([\d.]+)\|?/25\|Engager\|Virer\|([^|]+)\|Age ([\d.]+)\|FPf ([A-Z]+)\|QI (\d+)"
    return [{"note": float(n), "nom": nom, "age": age, "poste": poste, "qi": int(qi)} for n, nom, age, poste, qi in re.findall(motif, t)]


def lire_scouts(texte: str) -> list:
    """Scouts de la page Académie, avec leur disponibilité du moment."""
    t = "|".join(x for x in (" ".join(l.split()) for l in texte.splitlines()) if x)
    motif = (r"Virer\|([^|]+)\|Age (\d+)\.\d+\|Salaire [^|\d]*([\d,]+)x Semaine\|Statut ([^|]+)\|Phy Psy Blo Déf Mil Att\|"
             r"(\d+) (\d+) (\d+) (\d+) (\d+) (\d+)")
    out = []
    for nom, age, salaire, statut, *notes in re.findall(motif, t):
        s = {"name": nom, "age": {"years": int(age)}, "wage": int(salaire.replace(",", "")), "libre": "Actuellement disponible" in statut}
        s.update({k: int(x) / 10 for k, x in zip(("phy", "psy", "blo", "def", "mid", "att"), notes)})
        out.append(s)
    return out


ENGAGER = 15  # note de l'académie à partir de laquelle je propose d'engager (seuil choisi)


def academie_section(nom: str, jeunes: list) -> list:
    if jeunes is None:
        return [f"## {nom} — académie", "", "Page Académie reçue mais non lue : envoie-moi une capture d'écran des jeunes proposés.", ""]
    if not jeunes:
        return [f"## {nom} — académie", "", "Aucun jeune proposé.", ""]
    out = [f"## {nom} — académie ({len(jeunes)} jeunes proposés)", "",
           "| Jeune | Âge | Poste | Note académie /25 | Proposition |", "|---|---|---|---|---|"]
    for j in sorted(jeunes, key=lambda j: -j["note"]):
        out.append(f"| {j['nom']} | {j['age']} | {j['poste']} | {j['note']} | {'🔁 engager' if j['note'] >= ENGAGER else 'ne pas engager'} |")
    return out + ["", "Le bouton « Envoyer » un scout n'est pas sur la page Académie : on scoute depuis la fiche, une fois le jeune engagé.", ""]


def lire(club: int, u23: int) -> dict:
    """Dernière capture de chaque écran pour un club ; une clé absente = page jamais reçue."""
    import sql  # noqa: PLC0415

    def corps(page: str, motif: str):
        _, v = sql.executer("select id::text, captured_at::date::text as le from bronze.raw_pages where game='fmp' "
                            f"and page_type='{page}' and payload->>'body' ~ '{motif}' order by captured_at desc limit 1")
        if not v:
            return None, None
        _, x = sql.executer(f"select bronze.payload_at({int(v[0][0])}, array['body']::text[]) as valeur")
        x = x[0][0]
        return (json.loads(x) if isinstance(x, str) else x), v[0][1]

    out = {"dates": {}}
    p, le = corps("team_players", f'^\\{{"gkList".*"teamID": ?{club},')
    if p:
        out["dates"]["joueurs"] = le
        tous = p["gkList"] + p["plList"]
        out["joueurs"] = [x for x in tous if x["info"]["teamID"] == club]
        out["jeunes"] = [x for x in tous if x["info"]["teamID"] == u23]
    a, le = corps("team_academy", f'"teamId": ?{club},')
    if a:
        out["dates"]["scouts"] = le
        out["scouts"], out["academie"] = a.get("scouts") or [], a.get("players") or []
    nom = next((n for n, m, _, _ in CLUBS if m == club), None)
    _, v = sql.executer("select id::text, captured_at::date::text as le from bronze.raw_pages where game='fmp' and page_type='team_academy' "
                        f"and payload->>'text' like '%{nom}%' and payload->>'text' like '%Niveau actuel%' order by captured_at desc limit 1")
    if v:
        _, x = sql.executer(f"select bronze.payload_at({int(v[0][0])}, array['text']::text[]) as valeur")
        page = x[0][0]
        lus = lire_academie(page)
        # un bouton « Engager » sans jeune lu = page mal lue, jamais « 0 jeune » (30/12)
        out["recrues"] = lus if lus or not re.search(r"(?m)^\s*Engager\s*$", page) else None
        out["dates"]["academie"] = v[0][1]
        maxi = re.search(r"engager jusqu'à (\d+) scout", page)
        out["scouts_max"] = int(maxi.group(1)) if maxi else None
        vus = lire_scouts(page)
        if vus:
            out["scouts"], out["dates"]["scouts"] = vus, v[0][1]

    for cle, page, motif in (("stade", "economy_stadium", f'^\\{{"teamID": ?{club},'),
                             ("structures", "economy_structures", f'"#Under23": ?{u23}'),
                             ("finances", "economy_economy", f'^\\{{"id": ?{club},'),
                             ("supporters", "economy_supporters", f'^\\{{"id": ?{club},')):
        x, le = corps(page, motif)
        if x:
            out["dates"][cle] = le
            out[cle] = x.get("supporters") if cle == "supporters" else x
    return out


def sections(clubs: dict, compos: set, rythme: list, manuelles: list, aujourdhui: dt.date) -> list:
    out = calendrier(rythme, manuelles, aujourdhui)
    for nom, _, u23, _ in CLUBS:
        d = clubs.get(nom) or {}
        if d.get("jeunes") and u23 not in compos:
            out += section_sans_forme(u23, d["jeunes"])
    for nom, _, u23, _ in CLUBS:
        d = clubs.get(nom) or {}
        le = d.get("dates") or {}
        if d.get("joueurs"):
            out += dater(effectif(nom, d["joueurs"]), le.get("joueurs"))
        if d.get("jeunes"):
            out += dater(effectif(u23, d["jeunes"]), le.get("joueurs"))
        if "recrues" in d:
            out += dater(academie_section(nom, d["recrues"]), le.get("academie"))
        if d.get("scouts"):
            out += dater(scouts(nom, d["scouts"]), le.get("scouts"))
        if d.get("stade"):
            out += dater(stade(nom, d["stade"], d.get("supporters")), le.get("stade"))
        if d.get("structures"):
            out += dater(structures(nom, d["structures"]), le.get("structures"))
        if d.get("finances"):
            out += dater(finances(nom, d["finances"]), le.get("finances"))
    return out + manques(clubs, compos, aujourdhui)
