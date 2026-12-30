#!/usr/bin/env python
"""Hardwood : qui est blessé, d'après la page Alerts (30/12, utilisateur : « il faut que tu me demandes les alerts, c'est la qu'il y a
les joueurs blessés »).

Cette page n'avait jamais été vue quand ce fichier a été écrit : sa structure n'est pas supposée. On cherche nos joueurs par leur nom
(ou leur lien /player/<id>) dans les lignes des tableaux, du texte et du HTML, avec des mots de blessure. Au moindre doute (blessure
sans joueur reconnu, lignes qui se contredisent, page vide) la page est dite incomprise et le plan redemande Roster : jamais « aucun
blessé » sans preuve.
"""
import datetime as dt
import html as htmllib
import re

MOIS = {m: i for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"), 1)}
RECORD_JOURS = 23      # plus longue blessure connue (v-joueurs-entrainement.md § 3) : une ligne plus vieille est finie
JOURS_PAR_MATCH = 4    # 43 matchs de novembre à mars dans la date du jeu, arrondi au-dessus
PAGES_ENSEMBLE_H = 2   # plusieurs onglets ouverts dans le même passage

SQL = (r"select page_type, page_url, captured_at, texte, tableaux, code from (select distinct on (page_url) page_type, page_url, "
       r"captured_at, payload->>'text' as texte, payload->'tables' as tableaux, case when page_type ~* 'alert' then "
       r"left(payload->>'html', 300000) end as code from bronze.raw_pages where game = 'hardwood' and source = 'dom' and "
       r"page_type ~* 'alert|^news' and coalesce(payload->>'title', '') !~* '^(Just a moment|Un instant)' "
       r"order by page_url, captured_at desc) p order by captured_at desc limit 4")

BLESSURE = re.compile(r"injur|day[- ]to[- ]day|sidelined|sprain|strain|fractur|concussion|tendon|hernia|hamstring|\bhurt\b|\billness\b|"
                      r"(?<!foul )(?<!fouled )(?<!fouls )\bout (?:for|indefinitely|with|\+?\d)|\bmiss(?:es)? (?:the )?(?:next )?\d", re.I)
REMIS = re.compile(r"recover|no longer (?:injured|out)|not injured|healthy|\bcleared\b|\breturn(?:s|ed|ing)? (?:to|from)\b|\bis back\b", re.I)
AUCUNE = re.compile(r"\bno (?:current |new |other )?injur|injur\w*\s*[:-]?\s*(?:none|no|0)\b", re.I)
DEPART = re.compile(r"\bleft (?:the |your )?(?:team|program)|\bhas left\b|\bquits?\b|transferr|\bdismissed\b|\bineligible\b", re.I)
HORS_EFFECTIF = re.compile(r"coach|staff|assistant|recruit|commit|prospect", re.I)
PHRASE = re.compile(r"\d|\b(?:is|has|was|will|suffered|out)\b", re.I)   # une ligne sans cela est un titre de rubrique
ARRIVEE = re.compile(r"((?:[A-ZÀ-Þ][\w.'’-]+ ){1,3}[A-ZÀ-Þ][\w.'’-]+) (?:has |have )?(?:joined|been added|walked on)\b")
DUREE = re.compile(r"\+\s?(\d{1,2})\b(?!\s*%)|\b(\d{1,2})[\s-]*(?:more )?(day|week|game)s?\b", re.I)
PLUS_JOURS = re.compile(r"[A-Za-zÀ-ÿ.]\s*\+\s?\d{1,2}\b")   # « Jay Adkins +7 », écriture de Roster
UNITES = {"day": (1, "jour"), "week": (7, "semaine"), "game": (JOURS_PAR_MATCH, "match")}


def mois_jour(texte: str):
    """(mois, jour, année ou None) d'une date du jeu : « Sat Nov 7th @ 9:00 am PST », « Nov 14th, 2054 »."""
    m = re.search(r"\b(" + "|".join(MOIS) + r")[a-z]* (\d{1,2})(?:st|nd|rd|th)?(?:, (\d{4}))?", texte or "")
    return (MOIS[m.group(1)], int(m.group(2)), int(m.group(3)) if m.group(3) else None) if m else None


def date_jeu(texte):
    """Date du jeu avec son année (« November 14th, 2054 »), ou None."""
    mj = mois_jour(texte)
    try:
        return dt.date(mj[2], mj[0], mj[1]) if mj and mj[2] else None
    except ValueError:
        return None


def simple(texte) -> str:
    return re.sub(r"[\s|]+", " ", str(texte or "")).strip()


def duree(texte):
    """(jours ou None, « 7 jours » ou vide) d'une blessure."""
    m = DUREE.search(texte)
    if not m:
        return None, ""
    n, unite = (int(m[1]), "day") if m[1] else (int(m[2]), m[3].lower())
    jours, nom = UNITES[unite]
    return n * jours, f"{n} {nom}{'s' if n > 1 else ''}"


class Noms:
    """Nos joueurs sous toutes leurs écritures : « Jay Adkins », « Adkins, Jay », « J. Adkins ». Une écriture à deux sens est ignorée."""

    def __init__(self, roster):
        formes = {}
        for r in roster:
            nom = simple(r.get("name"))
            prenom, _, famille = nom.partition(" ")
            for f in {nom, f"{famille}, {prenom}", f"{prenom[:1]}. {famille}"} if famille else {nom}:
                formes.setdefault(f.lower(), set()).add(nom)
        self.formes = {f: next(iter(n)) for f, n in formes.items() if len(n) == 1 and f}
        self.ids = {str(r["player_id"]): simple(r["name"]) for r in roster if r.get("player_id")}
        self.motif = re.compile(r"(?<!\w)(" + "|".join(re.escape(f) for f in sorted(self.formes, key=len, reverse=True)) + r")(?!\w)",
                                re.I) if self.formes else None

    def dans(self, texte) -> list:
        return list(dict.fromkeys(self.formes[m.lower()] for m in self.motif.findall(texte))) if self.motif else []

    def morceaux(self, texte) -> list:
        """[(joueur, son nom et ce qui suit jusqu'au nom suivant)]."""
        places = list(self.motif.finditer(texte))
        return [(self.formes[m[0].lower()], texte[m.start():n.start() if n else None]) for m, n in zip(places, [*places[1:], None])]


def lignes_texte(page) -> list:
    """Le texte de la page sans le menu du site."""
    t = str(page.get("texte") or "").replace("\xa0", " ")
    t = t.split("HomeNewsTeamMailForumHelpSearch", 1)[-1].split("Colorful Dialog", 1)[0]
    return [x for x in (simple(l) for l in t.splitlines()) if x and not x.startswith("Game Date:")]


def lignes_tableaux(page) -> list:
    return [x for x in (simple(" ".join(str(c or "") for c in rangee)) for tab in page.get("tableaux") or ()
                        for rangee in (tab or {}).get("rows") or ()) if x]


def lignes_html(page, noms) -> list:
    """Blocs du HTML ; un lien /player/<id> vaut le nom du joueur, une bulle (title) vaut du texte."""
    t = re.sub(r"(?is)<(script|style|select|head)\b.*?</\1>", " ", str(page.get("code") or ""))
    bulle = lambda balise: " ".join(re.findall(r'(?i)\btitle="([^"]*)"', balise))  # noqa: E731
    t = re.sub(r'(?is)(<a\b[^>]*href="[^"]*/player/(\d+)[^"]*"[^>]*>)(.*?)</a>',
               lambda m: f" {noms.ids.get(m[2]) or m[3]} {bulle(m[1])} ", t)
    t = re.sub(r'(?is)<[a-z][^>]*\btitle="([^"]*)"[^>]*>', lambda m: f"{m[0]} {m[1]} ", t)
    t = re.sub(r"(?is)<(?:/?(?:tr|li|p|div|h\d|table|ul)|br)\b[^>]*>", "\n", t)
    return [x for x in (simple(htmllib.unescape(re.sub(r"<[^>]*>", " ", l))) for l in t.splitlines()) if x]


def age(ligne, refs):
    """Jours depuis la date écrite dans la ligne, comptés depuis la date du jeu ou la date réelle (la plus proche) ; None sans date."""
    mj = mois_jour(ligne)
    if not mj:
        return None
    ages = []
    for ref in refs:
        for annee in ([mj[2]] if mj[2] else [ref.year, ref.year - 1]):
            try:
                ages.append((ref - dt.date(annee, mj[0], mj[1])).days)
            except ValueError:
                continue
    ages = [a for a in ages if 0 <= a <= 200]
    return min(ages) if ages else None


def pages_du_passage(pages) -> list:
    """Les pages Alerts du dernier passage ; une page News ne compte que si elle porte le titre « Alerts »."""
    bonnes = [p for p in pages or () if re.search("alert", f"{p.get('page_type')} {p.get('page_url')}", re.I)
              or any(re.fullmatch(r"(?:team |your )?alerts?", l, re.I) for l in lignes_texte(p))]
    if not bonnes:
        return []
    heure = lambda p: dt.datetime.fromisoformat(str(p["captured_at"]).replace("Z", "+00:00"))  # noqa: E731
    derniere = max(heure(p) for p in bonnes)
    return [p for p in bonnes if derniere - heure(p) <= dt.timedelta(hours=PAGES_ENSEMBLE_H)]


def lire(pages, roster, jour_match=None) -> dict:
    """{vu, comprise, raison, blesses {nom: durée}, remis {noms}, effectif (phrase ou "")}. `jour_match` : date (dans le jeu) du
    prochain match ; un joueur revenu d'ici là n'est pas blessé."""
    res = {"vu": None, "comprise": False, "raison": "", "blesses": {}, "remis": set(), "effectif": ""}
    pages = pages_du_passage(pages)
    if not pages:
        return res
    res["vu"] = max(str(p["captured_at"]) for p in pages)
    noms, faits, sans_nom, contenu = Noms(roster), {}, [], False
    for page in pages:
        du_jeu = date_jeu((re.search(r"Game Date: ([^\n]+)", str(page.get("texte") or "")) or [None, ""])[1])
        reelle = dt.datetime.fromisoformat(str(page["captured_at"]).replace("Z", "+00:00")).date()
        refs = [x for x in (du_jeu, reelle) if x]
        attente = max((jour_match - du_jeu).days, 0) if jour_match and du_jeu else 0
        entetes = {simple(" ".join(str(c or "") for c in (tab or {}).get("headers") or ())).lower() for tab in page.get("tableaux") or ()}
        lues = lignes_tableaux(page) + lignes_texte(page)
        contenu = contenu or any(len(l.split()) >= 3 for l in lues)
        nommees = []
        for l in dict.fromkeys(lues + lignes_html(page, noms)):
            if any(l.lower() in n for n in nommees):
                continue    # morceau d'une ligne déjà lue (cellule, bloc HTML) : sa date manquerait
            joueurs = noms.dans(l)
            if joueurs:
                nommees.append(l.lower())
            if joueurs and DEPART.search(l):
                res["effectif"] = f"{joueurs[0]} parti"
            m = None if HORS_EFFECTIF.search(l) else ARRIVEE.search(l)
            if m and simple(m[1]) not in noms.ids.values() and not noms.dans(m[1]):
                res["effectif"] = f"{simple(m[1])} arrivé"
            morceaux = noms.morceaux(l) if len(joueurs) > 1 else [(j, l) for j in joueurs]
            if len(joueurs) > 1 and BLESSURE.search(l) and not any(BLESSURE.search(x) or DUREE.search(x) for _, x in morceaux):
                res["raison"] = "plusieurs joueurs sur une ligne de blessure"
            for j, x in morceaux:       # « Howell remplace Adkins (blessé, 7 jours) » : chaque nom avec ce qui le suit
                if REMIS.search(x) or AUCUNE.search(x):
                    faits.setdefault(j, []).append((age(l, refs), False, None, ""))
                elif BLESSURE.search(x) or PLUS_JOURS.search(x) or (len(joueurs) > 1 and BLESSURE.search(l) and DUREE.search(x)):
                    jours, texte = duree(x)
                    a = age(l, refs)
                    fini = (jours if jours is not None else RECORD_JOURS + 1) - (a or 0) <= (attente if jours is not None else 0)
                    faits.setdefault(j, []).append((a, not fini, jours, texte))
        for l in lues:
            if BLESSURE.search(l) and not AUCUNE.search(l) and not REMIS.search(l) and not noms.dans(l) and l.lower() not in entetes \
                    and PHRASE.search(l) and not any(l.lower() in n for n in nommees):
                sans_nom.append(l)
    for j, vus in faits.items():
        plus_recent = min(v[0] or 0 for v in vus)      # une ligne sans date vaut pour aujourd'hui
        vus = [v for v in vus if (v[0] or 0) == plus_recent]
        if len({v[1] for v in vus}) > 1:
            res["raison"] = f"lignes contraires sur {j}"
        elif vus[0][1]:
            res["blesses"][j] = max((v[3] for v in vus), key=len)
        else:
            res["remis"].add(j)
    if not contenu:
        res["raison"] = "page vide"
    elif sans_nom:
        res["raison"] = "une blessure sans joueur reconnu"
    res["comprise"] = not res["raison"]
    return res
