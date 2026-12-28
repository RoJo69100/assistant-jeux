"""Lecteurs de fichiers de `aujourdhui.py` (BasketVibe) : le travail déjà fait dans la journée, sans modèle ni agent.

Chaque fonction lit `base` (= outputs/basketvibe, ou un jeu d'essai de même forme) et rend des dictionnaires ;
aucune n'écrit. Critères L1 à L4 de docs/journal-aujourdhui.md.
  lire_tactique   L1  briefs `<jour>-tactique.md` et `-tactique-amical.md` : match, verrou, tests « Faux si »
  lire_restes     L3  lignes « reste à corriger / à faire » du registre `fait-<jour>.md`, un réglage par couple
  lire_cibles     L2  décisions d'achat ouvertes (learn.decision) + fin d'enchère en base + dossier + police
  lire_conseils   L4  conseils ouverts de conseils.yaml dont la date du critère tombe aujourd'hui ou demain
  lire_cles       R5  lignes du registre `fait-<j>.md` des 7 derniers jours qui portent une clé `[clé=<écran ou match>]`
  lire_experiences 5d file d'expériences amicales (YAML) + lignes `[expérience=<id>:<niveau>]` de tout le registre
  lire_fiche_entrainement 5h fiche de saisie (joueur, principale, secondaire) du dernier brief de l'agent Entraînement
"""
import datetime as dt
import re
from pathlib import Path

BRIEF = re.compile(r"^(\d{4}-\d{2}-\d{2})-tactique(-amical|-coupe)?(?:-[a-z0-9]+)*\.md$")  # R8 : la coupe a son fichier ; 17/11 : suffixe adversaire (deux amicaux le même jour)
GENERE_LE = re.compile(r"<!-- généré le (\d{4}-\d{2}-\d{2}) \d{2}:\d{2} Paris")
SEUIL_VIEUX = 3  # jours : un brief plus ancien pour un match du jour est signalé (skill, étape 3)
JOURS = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]
CLAUSE = re.compile(r"([A-Za-zÉé]+\.?\s?\d)\s+pour\s+(.+?)(?=,\s*[A-Za-zÉé]+\.?\s?\d\s+pour|\s*$)")
CIBLE = re.compile(r"([^\s,;()]+)\s+(PG|SG|SF|PF|C)\s+\(max\s+([\d\s  ]+?)\)")
DATE_JM = re.compile(r"\b(\d{2})/(\d{2})\b")


def _jm(jour: dt.date, j: str, m: str) -> dt.date:
    return dt.date(jour.year, int(m), int(j))


def _nettoie(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"\*\*|`", "", s)).strip()


SUFFIXE_BRIEF = {"ligue": None, "coupe": "-coupe", "amical": "-amical"}


def jour_fiche(fiche, texte=None):
    """Jour d'une fiche : date du commentaire « <!-- généré le AAAA-MM-JJ HH:MM Paris … --> » (une fiche régénérée le lendemain
    garde son nom, 16/12 Águias), sinon date AAAA-MM-JJ en tête du nom du fichier ; None si aucune des deux."""
    fiche = Path(fiche)
    texte = fiche.read_text(encoding="utf-8") if texte is None else texte
    m = GENERE_LE.search(texte) or re.match(r"(\d{4}-\d{2}-\d{2})", fiche.name)
    return dt.date.fromisoformat(m.group(1)) if m else None


def dernier_brief(base, jour: dt.date, genre):
    """(date, chemin) du brief le plus récent du genre demandé (« ligue », « coupe » ou « amical » ; True = amical, False = ligue), daté d'au
    plus `jour` ; None s'il n'y en a pas."""
    genre = "amical" if genre is True else "ligue" if genre is False else genre
    trouves = []
    for f in (Path(base) / "briefs").glob("*.md"):
        m = BRIEF.match(f.name)
        if m and m.group(2) == SUFFIXE_BRIEF[genre] and dt.date.fromisoformat(m.group(1)) <= jour:
            trouves.append((dt.date.fromisoformat(m.group(1)), f))
    return max(trouves, key=lambda x: x[0]) if trouves else None


def preuves(texte: str) -> list[str]:
    """Tests « prouvera que j'avais tort » : puces « Test » de la section Prouvera, puis phrases « Faux si »."""
    res = []
    sec = re.search(r"^#+\s*(?:\d+\.\s*)?Prouvera[^\n]*\n(.*?)(?=^#|\Z)", texte, re.S | re.M)
    if sec:
        for l in sec.group(1).splitlines():
            l = l.strip()
            if l.startswith("- Test") and "voir ci-dessus" not in l:
                res.append(_nettoie(l[2:]))
    for f in re.finditer(r"Faux si.*?(?:\.(?=\s|$))", texte, re.S):
        p = _nettoie(f.group(0))
        if p not in res:
            res.append(p)
    return res


def lire_tactique(base, jour: dt.date) -> list[dict]:
    """Un dict par match à venir : type, match, date, verrou, preuves, fichier, age (jours), vieux."""
    res = []
    for genre in ("ligue", "coupe", "amical"):
        amical = genre == "amical"
        b = dernier_brief(base, jour, genre)
        if not b:
            continue
        date_brief, f = b
        texte = f.read_text(encoding="utf-8")
        titre = texte.splitlines()[0] if texte else ""
        v = re.search(r"verrou (\d{2}:\d{2})", titre) or re.search(r"(\d{2}:\d{2}) \(verrou\)", titre)
        d = DATE_JM.search(titre)
        date = _jm(jour, d.group(1), d.group(2)) if d else None
        if date is None or date < jour:
            continue  # match déjà joué, ou titre sans date : rien ne prouve que c'est ce match (phase 0 : jamais la fiche du match précédent)
        m = re.search(r"contre ([^,]+)", titre) if amical else re.search(r"contre ([^(,]+)", titre) if genre == "coupe" else re.search(r"J\d+ : ([^(,]+)", titre)
        manche = re.search(r"\b(J\d+)\b", titre)
        age = (jour - date_brief).days
        res.append({
            "type": genre, "match": (m.group(1).strip() if m else "match inconnu"),
            "manche": manche.group(1) if manche and not amical else None,
            "lieu": "domicile" if re.search(r"domicile", titre, re.I) else "extérieur" if re.search(r"ext[ée]rieur", titre, re.I) else None,
            "date": date, "verrou": v.group(1) if v else None, "preuves": preuves(texte),
            "fichier": f"briefs/{f.name}", "age": age, "vieux": age > SEUIL_VIEUX,
        })
    return res


def lire_restes(base, jour: dt.date) -> list[dict]:
    """Lignes du registre qui disent « reste à corriger / à faire » : une action, jamais seulement « déjà fait »."""
    f = Path(base) / f"fait-{jour.isoformat()}.md"
    if not f.exists():
        return []
    res = []
    for l in f.read_text(encoding="utf-8").splitlines():
        m = re.search(r"reste à (?:corriger|faire)[^:]*:\s*(.+?)\s*$", l, re.I)
        if not m:
            continue
        reglages = []
        for c in CLAUSE.finditer(m.group(1)):
            for nom in re.split(r",\s*|\s+et\s+", c.group(2).rstrip(". ")):
                reglages.append((c.group(1).strip(), nom.strip()))
        quand = re.search(r"\((\d{2})/(\d{2}) (\d{2}:\d{2})\)", l)
        adv = re.search(r"contre ([^(—]+?)\s*(?:\(|—|$)", l)
        res.append({
            "match": adv.group(1).strip() if adv else None,
            "date": _jm(jour, quand.group(1), quand.group(2)) if quand else None,
            "heure": quand.group(3) if quand else None,
            "reglages": reglages, "texte": m.group(1), "fichier": f.name,
        })
    return res


SAISIE = re.compile(r"\bdu (\d{2})/(\d{2}) contre ([^(—\n]+?)\s*(?:\(|—|$)", re.I)


def lire_saisies(base, jour: dt.date) -> list[dict]:
    """Saisies de match à venir déclarées dans n'importe quel registre `fait-<j>.md` daté d'au plus `jour` (critère PB5) :
    une ligne « saisie … du JJ/MM contre <adversaire> » dont la date est celle d'aujourd'hui ou plus tard."""
    res = []
    for f in sorted(Path(base).glob("fait-*.md")):
        m = re.match(r"^fait-(\d{4}-\d{2}-\d{2})\.md$", f.name)
        if not m or dt.date.fromisoformat(m.group(1)) > jour:
            continue
        for l in f.read_text(encoding="utf-8").splitlines():
            if not re.search(r"\bsaisi", l, re.I) or re.search(r"reste à", l, re.I):
                continue
            s = SAISIE.search(l)
            if not s:
                continue
            date = _jm(jour, s.group(1), s.group(2))
            if date >= jour:
                res.append({"match": s.group(3).strip(), "date": date, "fichier": f.name})
    return res


CLE = re.compile(r"\[clé=([^\]]+)\]", re.I)
CLE_DATE = re.compile(r"^(.*?)\s+(\d{2})/(\d{2})$")
FENETRE_CLES = 7  # jours de registre relus (aujourd'hui compris)


def lire_cles(base, jour: dt.date, fenetre: int = FENETRE_CLES) -> list[dict]:
    """Déclarations structurées (critère R5) : une ligne du registre `fait-<j>.md` porte `[clé=<écran ou match>]`,
    la clé d'un match pouvant finir par sa date (`[clé=Garden City 09/11]`). Les registres des `fenetre` derniers jours
    sont lus ; une ligne « reste à … » n'est jamais une déclaration faite. Rend {nom, date|None, jour, fichier}."""
    res = []
    for f in sorted(Path(base).glob("fait-*.md")):
        m = re.match(r"^fait-(\d{4}-\d{2}-\d{2})\.md$", f.name)
        if not m:
            continue
        j = dt.date.fromisoformat(m.group(1))
        if j > jour or (jour - j).days >= fenetre:
            continue
        for l in f.read_text(encoding="utf-8").splitlines():
            if re.search(r"reste à", l, re.I):
                continue
            for c in CLE.finditer(l):
                nom, date = c.group(1).strip(), None
                d = CLE_DATE.match(nom)
                if d:
                    nom, date = d.group(1).strip(), _jm(jour, d.group(2), d.group(3))
                res.append({"nom": nom, "date": date, "jour": j, "fichier": f.name})
    return res


EXPERIENCE = re.compile(r"\[expérience=([^:\]]+):([^\]]+)\]", re.I)
FICHIER_EXPERIENCES = Path(__file__).resolve().parent.parent / "docs/attentes/experiences-amicales-basketvibe.yaml"


def lire_experiences(base, jour: dt.date, fichier=FICHIER_EXPERIENCES):
    """File d'expériences amicales (étape 5d, H1-H2) : {'file': [expériences du YAML, dans l'ordre], 'faits': [...]}.
    Un fait = une ligne du registre `fait-<j>.md` (tout le registre jusqu'à `jour`, pas 7 jours : H2) qui porte
    `[expérience=<id>:<niveau>]`, avec la clé de match de la même ligne si elle existe ; « reste à » ignorée (R5).
    Fichier de configuration absent ou illisible : None (aucune ligne, H4). `debut` : date du YAML (M4, étape 5g)."""
    try:
        import yaml
        conf = yaml.safe_load(Path(fichier).read_text(encoding="utf-8")) or {}
        file = conf.get("experiences") or []
        debut = conf.get("debut")  # M4 (étape 5g) : aucun amical joué avant cette date ne compte
        debut = dt.date.fromisoformat(str(debut)) if debut else None
    except Exception:  # noqa: BLE001 - absent, illisible ou YAML cassé : le plan continue sans expérience (H4)
        return None
    faits = []
    for f in sorted(Path(base).glob("fait-*.md")):
        m = re.match(r"^fait-(\d{4}-\d{2}-\d{2})\.md$", f.name)
        if not m or dt.date.fromisoformat(m.group(1)) > jour:
            continue
        j = dt.date.fromisoformat(m.group(1))
        for l in f.read_text(encoding="utf-8").splitlines():
            if re.search(r"reste à", l, re.I):
                continue
            for e in EXPERIENCE.finditer(l):
                cle = None
                c = CLE.search(l)
                if c:
                    nom, date = c.group(1).strip(), None
                    d = CLE_DATE.match(nom)
                    if d:
                        nom, date = d.group(1).strip(), _jm(j, d.group(2), d.group(3))
                    cle = {"nom": nom, "date": date, "jour": j, "fichier": f.name}
                faits.append({"id": e.group(1).strip(), "niveau": e.group(2).strip(), "cle": cle, "jour": j, "fichier": f.name})
    # 15/12 : `neutre` du YAML, lu par experiences_deduites.etats (compteur de la ligne d'état et de la porte matchengine)
    return {"file": file, "faits": faits, "debut": debut, "neutre": conf.get("neutre") or {},
            "tests_en_pause": conf.get("tests_en_pause")}  # 28/12 : file fermée (experiences_deduites.choix)


def lire_police(base, jour: dt.date) -> str:
    """Texte (en minuscules) de outputs/<jeu>/police-<jour>.md, trace de l'agent police du jour ; fichier absent : chaîne vide."""
    f = Path(base) / f"police-{jour.isoformat()}.md"
    return f.read_text(encoding="utf-8").lower() if f.is_file() else ""


REFUS = re.compile(r"ne pas (vendre|acheter) ([^;,.()\n]+)")
ACCORD = re.compile(r"(?<!ne pas )\b(vendre|acheter) ([a-zà-ÿ][^;,.()\n]*)")


def lire_refus_police(base, jour: dt.date, jours: int = 14) -> str:
    """19/11 : verdicts « ne pas vendre / ne pas acheter <nom> » des lignes « Décision : » de outputs/<jeu>/police-*.md des `jours`
    derniers jours (jour inclus), encore valides : un verdict contraire plus récent (« Décision : vendre <nom> ») les lève.
    Une ligne « ne pas vendre <nom> » par verdict valide (minuscules) ; chaîne vide sans verdict."""
    etat = {}
    for f in sorted(Path(base).glob("police-*.md")):
        try:
            d = dt.date.fromisoformat(f.stem[len("police-"):])
        except ValueError:
            continue
        if not (jour - dt.timedelta(days=jours) <= d <= jour):
            continue
        for ligne in f.read_text(encoding="utf-8").lower().splitlines():
            if "décision" not in ligne:
                continue
            for verbe, nom in REFUS.findall(ligne):
                etat[(verbe, nom.strip())] = True
            for verbe, nom in ACCORD.findall(ligne.replace("ne pas vendre", "").replace("ne pas acheter", "")):
                if (verbe, nom.strip()) in etat:
                    etat[(verbe, nom.strip())] = False
    return "\n".join(f"ne pas {v} {n}" for (v, n), ok in etat.items() if ok)


def lire_cibles(decisions: list[dict], encheres: list[dict], base, jour: dt.date) -> list[dict]:
    """Une cible par « Nom POSTE (max N) » des décisions d'achat ouvertes ; fin d'enchère lue dans `encheres`."""
    base = Path(base)
    police = (base / f"police-{jour.isoformat()}.md").exists()
    dossier = (base / "dossier" / f"{jour.isoformat()}-achat.md").exists()
    res = []
    for dec in decisions:
        for nom, poste, montant in CIBLE.findall(str(dec.get("label", ""))):
            fin = None
            for e in encheres:
                if nom.lower() in str(e.get("name", "")).lower():
                    fin = dt.datetime.fromisoformat(str(e["fin_paris"])[:19])
            res.append({"nom": nom, "poste": poste, "max": int(re.sub(r"\D", "", montant)), "fin": fin,
                        "decision": dec.get("id"), "police": police, "dossier": dossier,
                        "raison": str(dec.get("hypothesis", ""))})
    # 30/11 : learn.decision n'est plus alimentée depuis le 13/11 ; la fiche du brief Transferts du jour porte la décision d'achat
    # (« Enchère maximale sur <Nom> (POSTE, …) | montant | JJ/MM HH:MM »).
    brief = base / "briefs" / f"{jour.isoformat()}-transferts.md"
    if brief.exists():
        deja = {r["nom"].lower() for r in res}
        for nom, poste, montant, jj, mm, hh, mi in ENCHERE_BRIEF.findall(brief.read_text(encoding="utf-8")):
            nom = nom.strip()
            if nom.lower() in deja or any(nom.lower().endswith(d) for d in deja):
                continue
            annee = jour.year + (1 if int(mm) < jour.month else 0)
            res.append({"nom": nom, "poste": poste, "max": int(re.sub(r"\D", "", montant)),
                        "fin": dt.datetime(annee, int(mm), int(jj), int(hh), int(mi)), "decision": None, "police": police,
                        "dossier": dossier, "raison": "brief Transferts du jour", "fichier": brief.name})
    return res


ENCHERE_BRIEF = re.compile(r"Enchère maximale sur ([^(|]+?)\s*\((PG|SG|SF|PF|C)\b[^|]*\|\s*([\d   ]+?)\s*\|\s*(\d{2})/(\d{2}) (\d{2}):(\d{2})")
MATCH_BRIEF = re.compile(r"^(\d{4}-\d{2}-\d{2})-match\.md$")


def lire_brief_match(base, jour: dt.date):
    """30/11 : date du dernier brief de l'agent match (`briefs/<date>-match.md`) daté d'au plus `jour` ; None sinon. Le brief juge
    les décisions du dernier match (learnings.md), learn.decision n'étant plus alimentée."""
    dates = [dt.date.fromisoformat(m.group(1)) for f in (Path(base) / "briefs").glob("*.md") if (m := MATCH_BRIEF.match(f.name))]
    dates = [d for d in dates if d <= jour]
    return max(dates) if dates else None


ANALYSTE = re.compile(r"^(\d{4}-\d{2}-\d{2})-analys")


def lire_analyste(base, jour: dt.date):
    """A2 : date du dernier brief de l'agent analyste (`briefs/<date>-analys*.md`) daté d'au plus `jour` ; None sinon."""
    dates = [dt.date.fromisoformat(m.group(1)) for f in (Path(base) / "briefs").glob("*.md") if (m := ANALYSTE.match(f.name))]
    dates = [d for d in dates if d <= jour]
    return max(dates) if dates else None




ENTRAINEMENT = re.compile(r"^(\d{4}-\d{2}-\d{2})-entrainement\.md$")
# Libellés de la fiche de l'agent Entraînement → identifiants de la page /club/training (gold.bv_saisie_entrainement)
COMPETENCES = [("passe", "passing"), ("défense", "defense"), ("defense", "defense"), ("dribble", "ball_handling"),
               ("rebond", "rebounding"), ("2 points", "two_point"), ("2pt", "two_point"), ("3 points", "three_point"),
               ("3pt", "three_point"), ("athl", "athleticism"), ("endurance", "stamina")]


def competence(cellule: str):
    """Identifiant de compétence d'une cellule « Passes 54,6 » ; None pour « indifférent » ou un libellé inconnu."""
    c = cellule.strip().lower()
    if c.startswith("indiff"):
        return None
    return next((v for k, v in COMPETENCES if c.startswith(k)), None)


def lire_fiche_entrainement(base, jour: dt.date):
    """N2 (étape 5h) : fiche de saisie du dernier brief `briefs/<date>-entrainement.md` daté d'au plus `jour`.
    Table « | Poste | Joueur … | Principale … | Secondaire … | » : {'date', 'fichier', 'joueurs': {nom: (principale,
    secondaire)}} ; compétence None = « indifférent » (aucun contrôle). Aucun brief : None."""
    trouves = [(dt.date.fromisoformat(m.group(1)), f) for f in (Path(base) / "briefs").glob("*.md")
               if (m := ENTRAINEMENT.match(f.name)) and dt.date.fromisoformat(m.group(1)) <= jour]
    if not trouves:
        return None
    date, f = max(trouves, key=lambda x: x[0])
    joueurs, dans = {}, False
    for l in f.read_text(encoding="utf-8").splitlines():
        c = [x.strip() for x in l.strip().strip("|").split("|")] if l.lstrip().startswith("|") else []
        if len(c) >= 4 and c[0].lower() == "poste" and c[1].lower().startswith("joueur") and c[2].lower().startswith("principale"):
            dans = True
            continue
        if not dans:
            continue
        if not c:
            dans = False
            continue
        if set(c[0]) <= set("-: ") or len(c) < 4:
            continue
        nom = re.sub(r"\s*\(.*", "", _nettoie(c[1]))
        joueurs[nom] = (competence(_nettoie(c[2])), competence(_nettoie(c[3])))
    return {"date": date, "fichier": f"briefs/{f.name}", "joueurs": joueurs}


def lire_conseils(base, jour: dt.date) -> list[dict]:
    """Conseils « ouvert » de conseils.yaml (étape 1d-ii, 03/12 : learnings.md gelé) dont l'échéance tombe aujourd'hui ou demain.
    Échéance = champ `echeance` (entraînement, conseils d'agent) ou, à défaut, jour du match visé."""
    import yaml
    f = Path(base) / "conseils.yaml"
    if not f.exists():
        return []
    res = []
    for c in (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("conseils") or []:
        if c.get("statut") != "ouvert":
            continue
        e = c.get("echeance") or (c.get("match") or {}).get("jour")
        try:
            e = dt.date.fromisoformat(str(e)[:10]) if e else None
        except ValueError:
            continue
        if e and jour <= e <= jour + dt.timedelta(days=1):
            res.append({"id": c["id"], "conseil": _nettoie(str(c.get("reglage") or "")), "echeance": e})
    return res
