"""Plan court BasketVibe (04/12/2026) : 40 lignes au plus, que des décisions ; le détail va dans plan-detail-<jour>.md.

python -I pipelines/aujourdhui.py basketvibe          -> plan court
python -I pipelines/aujourdhui.py basketvibe --detail -> plan détaillé + bloc de session
"""
import datetime as dt
import re
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
RACINE = ICI.parent
SORTIE = RACINE / "outputs" / "basketvibe"
LIGNES_MAX = 40
DECISION = re.compile(r"Enchère (?:sur|maximale)|Vendre |Mets .+ en vente|Acheter |tester|Tester|[Ss]igner|[Ii]gnorer|revente", re.I)
CHEMINS = {"detail": "plan-detail-{jour}.md", "session": "session-{jour}.md"}


def ligne_prochain_match(m, jour) -> str:
    genre = "ligue" if str(m.get("kind", "")).lower() in ("league", "ligue") else str(m.get("kind", "match"))
    manche = f" J{m['manche']}" if m.get("manche") not in (None, "") and genre == "ligue" else ""
    quand = "aujourd'hui" if m["jour"] == jour else f"le {m['jour']:%d/%m}"
    heure = f" {m['coup_envoi']:%H:%M}" if m.get("coup_envoi") else ""  # 16/12 : heure du calendrier quand elle est connue
    sans_preset = " (preset adverse non exporté)" if m.get("sans_apercu") else ""
    return f"Prochain match : {genre}{manche} {quand}{heure} contre {m['adv']}{sans_preset}"


def matchs_a_venir(donnees, maintenant, heures=None) -> list:
    """16/12 (point 3) : LA lecture du calendrier du plan court — matchs non joués de gold.bv_etat_match (requête etat_match de
    etat_jour) dont le coup d'envoi (sinon le jour à 23:59) n'est pas passé, dans les `heures` à venir si donné, par coup d'envoi.
    Lue par matchs_24h, fiches_24h et ligne_prochain. Le 16/12, « Prochain match » lisait les aperçus (requête en échec) et disait
    « inconnu » alors que « Matchs des 24 h » listait la ligue Águias 16/12 20:00."""
    import fraicheur as fr
    out = []
    for r in _rows(donnees, "etat_match"):
        if r.get("played"):
            continue
        d, ce = fr._date(r.get("day")), fr._dt(r.get("coup_envoi_paris"))
        quand = ce or (dt.datetime.combine(d, dt.time(23, 59)) if d else None)
        if quand is None or quand < maintenant or (heures is not None and quand > maintenant + dt.timedelta(hours=heures)):
            continue
        out.append({"kind": r.get("competition_kind"), "adv": r.get("opponent"), "jour": d, "coup_envoi": ce, "quand": quand,
                    "apercu": fr._dt(r.get("apercu_paris")), "fixture_id": r.get("fixture_id")})
    return sorted(out, key=lambda m: (m["quand"], str(m["adv"])))


def _ligne_prochain_ancienne(donnees, jour, maintenant):
    """Ancienne lecture (aperçus de que_faire_blocs), gardée comme repli du garde-fou du passage."""
    try:
        import que_faire_blocs as qfb
        ms = qfb._matchs_ligue_coupe(donnees, jour, maintenant)
    except Exception:  # noqa: BLE001
        ms = []
    return (ligne_prochain_match(ms[0], jour), ms[0]) if ms else ("Prochain match : inconnu (aperçu adverse absent de la base)", None)


def prochain(donnees, jour, maintenant):
    """(ligne « Prochain match : … », match ou None). Ligue ou coupe d'abord, sinon le prochain match du calendrier ; « inconnu »
    seulement si le calendrier n'a aucun match à venir ; calendrier non lu : ancienne lecture. Erreur : ancienne lecture + 🟥."""
    try:
        if (donnees or {}).get("etat_match") in (None, "rejeu"):
            return _ligne_prochain_ancienne(donnees, jour, maintenant)
        tous = matchs_a_venir(donnees, maintenant)
        ms = [m for m in tous if m["kind"] in ("ligue", "coupe")] or tous
        if not ms:
            return "Prochain match : inconnu (aucun match à venir au calendrier)", None
        m = dict(ms[0])
        m["manche"] = next((r.get("round_no") for r in _rows(donnees, "apercus_matchs")
                            if str(r.get("fixture_id")) == str(m["fixture_id"])), None)
        m["sans_apercu"] = m["kind"] in ("ligue", "coupe") and m["apercu"] is None
        return ligne_prochain_match(m, jour), m
    except Exception as x:  # noqa: BLE001 — garde-fou du passage : ancienne ligne, dite en rouge
        l, m = _ligne_prochain_ancienne(donnees, jour, maintenant)
        return f"{l} — 🟥 calendrier non relu ({type(x).__name__}) : vérifie la page des matchs", m


def ligne_prochain(donnees, jour, maintenant) -> str:
    return prochain(donnees, jour, maintenant)[0]


def fiche_du_match(m, jour):
    """(chemin relatif de la fiche si elle existe, commande du générateur sinon)."""
    import etat_jour as ej
    genre = "ligue" if str(m.get("kind", "")).lower() in ("league", "ligue") else str(m.get("kind", "amical"))
    cle = ej._cle_fichier({"type": "match", "adversaire": m["adv"], "jour": m["jour"]})
    trouves = sorted(SORTIE.rglob(f"*{cle}*.md")) if SORTIE.exists() else []
    if trouves:
        return trouves[-1].relative_to(RACINE).as_posix(), None
    return None, ej.commande_fiche_match(genre, m["adv"], m["jour"])


GENRES = ("ligue", "coupe", "amical")
# 22/12 (utilisateur : « je ne génère rien, moi ») : le plan ne donne jamais de commande de fiche à l'utilisateur
FICHE_A_VENIR = "pas encore écrite — le passage la génère la veille ou le jour du match, rien à faire pour toi"


def _rows(donnees, nom):
    d = (donnees or {}).get(nom)
    if not d or d == "rejeu":
        return []
    cols, lignes = d
    return [dict(zip(cols, l)) for l in lignes]


def pages_manquantes(donnees, maintenant) -> list:
    """09/12 : [(genre, jour, adversaire, ce qui manque)] des matchs joués (14 derniers jours) sans page d'après-match en base,
    ligue puis coupe puis amical, du plus ancien au plus récent ; ne bloque jamais une fiche.
    Deux sources, réunies : gold.bv_captures_manquantes (box, quarts, play-by-play) et gold.bv_etat_match (page_paris absente ou
    antérieure au coup d'envoi). Le 08/12, la vue gold.bv_captures_manquantes pouvait dépasser le délai : sa lecture en échec
    laissait la liste vide sans le dire (aujourdhui.py, bloc 4 bis) ; gold.bv_etat_match, lu à chaque plan, sert de filet."""
    import fraicheur as fr
    out, vus = {}, set()
    for r in _rows(donnees, "gold.bv_captures_manquantes"):
        if r.get("kind") != "match":
            continue
        g = r.get("competition_kind") or "?"
        d = fr._date(r.get("day"))
        out[(str(r.get("libelle")), d)] = (g, d, r.get("libelle"), r.get("manque"))
    for r in _rows(donnees, "etat_match"):
        d, ce, page = fr._date(r.get("day")), fr._dt(r.get("coup_envoi_paris")), fr._dt(r.get("page_paris"))
        if not r.get("played") or d is None or d < maintenant.date() - dt.timedelta(days=14):
            continue
        if ce is not None and ce + fr.DUREE_MATCH > maintenant:
            continue
        if page is None or (ce is not None and page < ce):
            cle = (str(r.get("opponent")), d)
            if cle not in out:
                out[cle] = (r.get("competition_kind"), d, r.get("opponent"), PAGE_ENTIERE if page is None else PAGE_AVANT)
    rang = {g: i for i, g in enumerate(GENRES)}
    return sorted(out.values(), key=lambda x: (rang.get(x[0], 9), x[1] or dt.date.min, str(x[2])))


PAGE_ENTIERE, PAGE_AVANT = "page d'après-match", "page d'après-match (exportée avant le coup d'envoi)"


def phrase_page(donnees, genre, d, adv, quoi, conseils=None) -> str:
    """15/12 (utilisateur : « je ne comprends pas pourquoi ces pages manquent ni si je dois les exporter ») : une phrase par page —
    laquelle, pourquoi elle manque, à quoi elle sert, obligatoire ou non. Lecteurs : ligue et coupe → rapport de match du code
    (passage_quotidien.rapports_match, page_paris requise) puis analyste ; amical → aujourdhui.lecteurs_page_amical (porte de la
    fiche d'amical si dernier amical joué, sinon conseil ouvert sur ce match, sinon rien). Aucun nom de vue ni d'erreur."""
    import aujourdhui as auj
    entiere = quoi == PAGE_ENTIERE or "box" in str(quoi)  # la vue des captures dit « box, quarts, play-by-play » d'une page absente
    pourquoi = ("jamais exportée après le match" if entiere else
                "exportée avant le coup d'envoi, sans le résultat" if quoi == PAGE_AVANT else f"exportée sans {quoi}")
    debut = f"- {genre} {d:%d/%m} {adv} : page {pourquoi}"
    if genre in ("ligue", "coupe"):
        return f"{debut} ; elle sert au rapport de match et à l'analyse d'une défaite — obligatoire, exporte-la"
    manque = quoi if quoi not in (PAGE_ENTIERE, PAGE_AVANT) else "quarts"  # page absente : ses quarts manquent aussi
    besoin, lecteur = auj.lecteurs_page_amical(donnees, {"manque": manque, "day": d, "libelle": adv}, conseils)
    if besoin == "besoin":
        return f"{debut} ; elle sert à la fiche du prochain amical (dernier amical joué) — obligatoire, exporte-la"
    ids = re.findall(r"C-\d+", str(lecteur or ""))
    if ids:
        return f"{debut} ; elle sert à juger le conseil {', '.join(ids)} — facultative"
    return f"{debut} ; rien ne la lit aujourd'hui — facultative, aucun export à faire"


def lignes_pages_manquantes(donnees, maintenant, conseils=None) -> list:
    """Section du plan court : une phrase par page (phrase_page). 15/12 : vue des captures en échec → « liste peut-être
    incomplète » en clair (la liste vient alors de gold.bv_etat_match seul), jamais le nom de la vue ni le délai."""
    partielle = (donnees or {}).get("gold.bv_captures_manquantes", ()) is None
    L = ["Pages de match manquantes (n'empêchent aucune fiche)" + (", liste peut-être incomplète aujourd'hui" if partielle else "") + " :"]
    pm = pages_manquantes(donnees, maintenant)
    L += [phrase_page(donnees, g, d, adv, quoi, conseils) for g, d, adv, quoi in pm] or ["- aucune"]
    return L


def _perimee(fiche, m, donnees, maintenant):
    """Raison de fiche_perimee.perimee (même règle que le plan détaillé : effectif, match joué depuis, aperçu adverse) pour la fiche
    du match `m` ; verrou = coup d'envoi ; test du jour non relu ici (INCONNU). Erreur de lecture : None (lien conservé)."""
    import fiche_perimee as fp
    import fraicheur as fr
    ce = m.get("coup_envoi")
    if ce is None:
        return None
    try:
        texte = (RACINE / fiche).read_text(encoding="utf-8")
        cap = max((fr._dt(x.get("dernier_paris")) for x in _rows(donnees, "roster_capture") if x.get("dernier_paris")), default=None)
        matchs = [{"genre": x.get("competition_kind"), "adversaire": x.get("opponent"), "coup_envoi": fr._dt(x.get("coup_envoi_paris")),
                   "joue": bool(x.get("played"))} for x in _rows(donnees, "etat_match") if x.get("fixture_id") != m.get("fixture_id")]
        genre = "ligue" if str(m["kind"]).lower() in ("league", "ligue") else str(m["kind"])
        adv = any(str(x.get("fixture_id")) == str(m.get("fixture_id")) for x in _rows(donnees, "adversaires_connus"))
        return fp.perimee(texte, genre, maintenant, ce, roster_capture=cap, matchs=matchs, apercu_base=m.get("apercu"),
                          adversaires=adv)
    except Exception:  # noqa: BLE001
        return None


RESULTAT = {"W": "victoire", "L": "défaite", "D": "nul"}


def _fiche_jouee(genre, adversaire, d, jour):
    import etat_jour as ej
    return ej.lire_fiche(SORTIE, jour, {"adversaire": adversaire, "genre": genre, "jour": d})


def ligne_reglages(joues, fiche) -> str:
    """25/12 (utilisateur) : réglages joués (page du match) contre la fiche, joueurs entrés en jeu seulement."""
    import etat_jour as ej
    import liens
    if not joues:
        return "réglages joués : inconnus (page du match non exportée)"
    if not fiche or not fiche.get("joueurs"):
        return "pas de fiche pour ce match, réglages non comparés"
    ecarts, communs = {}, {}
    for j in joues:
        if not float(j.get("min") or 0) > 0:
            continue
        f = next((x for x in fiche["joueurs"] if ej._meme(x["nom"], j["name"])), None)
        if f is None:
            continue
        for cle, libelle in ej.CHAMPS_ECRAN[1:]:  # les minutes jouées dépendent des fautes : non comparées
            if f.get(cle) is not None and j.get(cle) is not None and int(j[cle]) != int(f[cle]):
                ecarts.setdefault(f["nom"], []).append((libelle, int(j[cle]), int(f[cle])))
    compares = [j for j in joues if float(j.get("min") or 0) > 0 and any(ej._meme(x["nom"], j["name"]) for x in fiche["joueurs"])]
    agr = [[e for e in v if e[0] == "agressivité"] for v in ecarts.values()]
    if len(compares) > 1 and len(agr) == len(compares) and all(agr) and len({a[0] for a in agr}) == 1:
        communs = agr[0][0]
        ecarts = {k: [e for e in v if e != communs] for k, v in ecarts.items()}
    parts = [f"{nom} " + ", ".join(f"{l} {a} (fiche {b})" for l, a, b in v) for nom, v in ecarts.items() if v]
    if communs:
        parts.append(f"{communs[0]} {communs[1]} (fiche {communs[2]}) pour tous")
    lien = liens.md(f"outputs/basketvibe/{fiche['fichier']}")
    return (f"réglages joués ≠ fiche {lien} : " + " ; ".join(parts)) if parts else f"réglages joués = fiche {lien}"


def analyse_courte(texte: str) -> str:
    """Une ligne tirée du rapport du code (rapport_match_basketvibe.py) : facteur clé, quart, point faible, joueurs, conseils."""
    part = []
    cle = re.search(r"Facteur principal[^\n]*?\*\*(.+?)\*\* \(([^ )]+)", texte)
    q = re.search(r"quart décisif[^\n]*?\*\*(Q\d [^*]+)\*\*", texte)
    if cle:
        e = float(cle[2].replace("−", "-").replace(",", "."))
        perdu = "Écart au diff. moyen des défaites" in texte
        if (e < 0) if perdu else (e > 0):
            tete = f"clé {cle[1]} {cle[2]}"
        else:  # 28/12 : l'écart le plus grand va à l'envers du résultat, aucun facteur ne l'explique
            tete = f"aucun facteur {'sous nos défaites' if perdu else 'au-dessus de nos victoires'}"
        part.append(tete + (f", quart {q[1]}" if q else ""))
    ecarts = [(float(e.replace("−", "-").replace(",", ".")), nom, e)
              for nom, e in re.findall(r"^\| ([^|]+?) \|(?:[^|\n]*\|){5} ([+−-][\d,]+) \|$", texte, re.M)]
    if ecarts and min(ecarts)[0] < 0:
        _, nom, e = min(ecarts)
        part.append(f"point faible {nom} {e} sous nos victoires")
    top = re.search(r"- Meilleurs : (\S+)", texte)
    bas = re.search(r"- Plus faible : (\S+)", texte)
    if top and bas:
        part.append(f"meilleur {top[1]}, plus faible {bas[1]}")
    v = re.findall(r"^- \*\*C-\d+\*\* : \*\*(conforme|non conforme)\*\*", texte, re.M)
    if v:
        n = v.count("conforme")
        part.append(f"conseils {n} conforme{'s' if n > 1 else ''} sur {len(v)}")
    return "analyse : " + " ; ".join(part) if part else "analyse : 🟥 rapport illisible"


def _rapport(adv, d):
    """Texte du rapport de match du code ; None s'il n'est pas écrit."""
    import fiche_amical_basketvibe as fa
    import passage_quotidien as pq
    f = pq.rapport_de(fa.cle_de(adv, d))
    return f.read_text(encoding="utf-8") if f else None


def bloc_matchs(donnees, jour, maintenant, fiche_de=_fiche_jouee, rapport_de=_rapport) -> list:
    """25/12 (utilisateur : « qu'est ce qu'il y avait aujourd'hui ? ») : tête du plan court — match officiel encore à jouer
    aujourd'hui, puis matchs joués depuis 24 h (officiels d'abord) avec leur résultat ; rien : aucune ligne."""
    import fraicheur as fr
    scores = {str(r.get("fixture_id")): r for r in _rows(donnees, "scores_joues")}
    venir, joues = [], []
    for r in _rows(donnees, "etat_match"):
        genre, ce, d = r.get("competition_kind"), fr._dt(r.get("coup_envoi_paris")), fr._date(r.get("day"))
        if ce is None or d is None:
            continue
        if not r.get("played"):
            if genre in ("ligue", "coupe") and d == jour and ce > maintenant:
                venir.append((ce, f"- à jouer aujourd'hui : {genre} {ce:%H:%M} {r['opponent']}"))
            continue
        if not maintenant - dt.timedelta(hours=24) <= ce <= maintenant:
            continue
        res = RESULTAT.get(str(r.get("my_result")), "résultat inconnu")
        s = scores.get(str(r.get("fixture_id")))
        score = f" {s['my_pts']}-{s['opp_pts']}" if s and s.get("my_pts") is not None else ""
        ligne = f"- {genre} {d:%d/%m} {r['opponent']} : {res}{score}"
        siens = [x for x in _rows(donnees, "reglages_joues") if str(x.get("fixture_id")) == str(r.get("fixture_id"))]
        try:
            ligne += " — " + ligne_reglages(siens, fiche_de(genre, r["opponent"], d, jour) if siens else None)
        except Exception as x:  # noqa: BLE001 — jamais de silence
            ligne += f" — réglages non comparés ({type(x).__name__})"
        if genre in ("ligue", "coupe", "amical"):  # 28/12 (utilisateur) : l'analyse se dit d'elle-même, amicaux compris
            texte = rapport_de(r["opponent"], d)
            ligne += "\n  " + (analyse_courte(texte) if texte else
                              "analyse : 🟥 rapport non généré" if r.get("page_paris") else
                              "analyse : impossible, exporte la page du match")
        joues.append(((genre == "amical", ce), ligne))
    lignes = [l for _, l in sorted(venir)] + [l for _, l in sorted(joues)]
    return ["Match du jour :"] + lignes[:4] if lignes else []


def matchs_24h(donnees, jour, maintenant) -> list:
    """09/12 : une ligne par match (ligue, coupe, amical) des 24 h à venir : sa fiche, sinon la porte qui la bloque, sinon la
    commande du générateur."""
    import amical_auto
    import fraicheur as fr
    manq = fr.verifier(donnees, maintenant) if donnees else []
    L = []
    # 29/12 : jusqu'à demain soir (le 29 à 11:30, la ligue du 30 à 20:00 manquait avec une fenêtre de 24 h)
    for m in matchs_a_venir(donnees, maintenant, heures=(_fin_de_demain(maintenant) - maintenant).total_seconds() / 3600):
        g, d, ce = m["kind"], m["jour"], m["coup_envoi"]
        porte = "tactique_amical" if g == "amical" else "tactique_ligue"
        fiche, cmd = fiche_du_match(m, jour)
        bloque = fr.raison(manq, porte) if fr.porte_agent("tactique", g) in fr.portes_fermees(manq) else None
        h = f"{ce:%d/%m %H:%M}" if ce else f"{d:%d/%m}"
        import liens
        per = _perimee(fiche, m, donnees, maintenant) if fiche else None  # 17/12 : jamais le lien d'une fiche périmée
        if per and g == "amical" and not amical_auto.actif():  # 18/12 (étape 2, G4) : une ancienne fiche d'amical périmée n'est pas à régénérer
            import etat_jour as ej
            L.append(f"- {g} {h} {m['adv']} : pas de fiche automatique (l'ancienne est périmée) — sur demande : "
                     f"{ej.commande_fiche_match(g, m['adv'], m['jour'])}")
            continue
        if per:
            L.append(f"- {g} {h} {m['adv']} : fiche périmée ({per}) — à régénérer, ne pas la saisir")
            continue
        sur_demande = g == "amical" and not fiche and not amical_auto.actif()  # 18/12 (étape 2) : amical listé, jamais bloqué ni « à générer »
        L.append(f"- {g} {h} {m['adv']} : " + (f"fiche {liens.md(fiche)}" if fiche else
                                                        f"pas de fiche automatique — sur demande : {cmd}" if sur_demande else
                                                        f"bloquée — {bloque}" if bloque else FICHE_A_VENIR))
    return ["Matchs d’aujourd’hui et de demain :"] + (L or ["- aucun"])


TRANSFERT = re.compile(r"Enchère (?:sur|maximale)|Vendre |Mets .+ en vente|Acheter |revente|amélioration : |jeune : ", re.I)
# 09/12 (utilisateur, « un seul moteur pour les transferts ») : les achats du plan court viennent seulement de
# que_faire_blocs.lignes_transferts_du_jour (res["transferts"]) ; l'ancien bloc d'achat et les affaires n'y entrent plus.
ACHATS_HORS_MOTEUR = ("gold.bv_position_summary", "gold.bv_market_bargains")
FIN = re.compile(r" ; fin (\d\d/\d\d \d\d:\d\d|inconnue)")


def court_transfert(t: str) -> str:
    """Ligne courte d'une offre de lignes_transferts_du_jour : « type : nom (poste, âge, note), enchère max X, à P (export) », la fin,
    et « police d'abord » si la ligne la porte. Le cumul de la police (alerte_police) lit le plafond de etat_jour.decisions_achat."""
    if not t.startswith(("amélioration : ", "revente : ", "jeune : ")):
        return t
    fin = FIN.search(t)
    return (t.split(" ; ")[0] + (f", fin {fin.group(1)}" if fin else "")
            + (" — police d'abord : dossier.py puis agent police" if "police d'abord" in t else ""))
SOMME = re.compile(r"(?<![\d\-/:.,])(\d{1,3}(?:[  ]\d{3})+)(?![\d\-/:])")
POLICE_NOM = re.compile(r"^## (?:achat|vente) — (.+?) — ", re.M)
ECONOMIE = re.compile(r"économie [\d  ]+ par semaine")
VENTE_NOM = re.compile(r"^(?:Vendre (.+?) :|Mets (.+?) en vente)")


def fiches_24h(donnees, jour, maintenant) -> list:
    """[(coup d'envoi, texte de la fiche)] des matchs non joués des 24 h dont la fiche existe (mêmes matchs que matchs_24h)."""
    out = []
    for m in matchs_a_venir(donnees, maintenant, heures=24):  # 16/12 : même lecture que matchs_24h et « Prochain match »
        fiche, _ = fiche_du_match(m, jour)
        if fiche:
            out.append((m["quand"], (RACINE / fiche).read_text(encoding="utf-8")))
    return out


def joue_dans_fiche(nom, fiches, jour):
    """09/12 (utilisateur) : « joue ce soir (fiche) » si `nom` (nom de famille, comme dans la fiche) a des minutes dans la ligne
    « Min : … » d'une fiche des 24 h ; un autre jour : « joue le JJ/MM HH:MM (fiche) ». None sinon."""
    nom_f = str(nom).split()[-1].lower()
    for quand, texte in sorted(fiches, key=lambda f: f[0]):
        ligne = next((l for l in texte.splitlines() if "Min :" in l), "")
        for groupe in ligne.split("Min :", 1)[-1].split(" ; "):
            noms, _, minutes = groupe.strip().rpartition(" ")
            if minutes.isdigit() and int(minutes) > 0 and nom_f in [n.strip().lower() for n in noms.split(",")]:
                if quand.date() == jour:
                    return "joue ce soir (fiche)" if quand.hour >= 12 else f"joue aujourd'hui à {quand:%H:%M} (fiche)"
                return f"joue le {quand:%d/%m %H:%M} (fiche)"
    return None


REMPLACANT = re.compile(r"remplaçant (.+?) au poste")


def fatigue_dans_fiche(nom, fiches, jour):
    """09/12 (utilisateur) : fatigue du remplaçant au match des 24 h, lue dans la première fiche (« - Bonnet : fatigue estimée 25,9 → »),
    avec l'exclusion de la fiche (« - Exclus : Bonnet (fatigue estimée 25.9 > 22) ») ; aucune fiche ou nom absent : « inconnue »."""
    nom_f = str(nom).split()[-1]
    for quand, texte in sorted(fiches, key=lambda f: f[0]):
        m = re.search(rf"^- {re.escape(nom_f)} : fatigue estimée ([\d,.]+)", texte, re.M)
        if m is None:
            continue
        moment = ("ce soir" if quand.hour >= 12 else f"à {quand:%H:%M}") if quand.date() == jour else f"le {quand:%d/%m %H:%M}"
        ex = re.search(rf"^- Exclus :.*?\b{re.escape(nom_f)} \(fatigue estimée [\d.,]+ (> [\d.,]+)\)", texte, re.M)
        return f"{nom_f} : fatigue estimée {m.group(1)} {moment} (fiche" + (f" ; exclu du match, fatigue {ex.group(1)})" if ex else ")")
    return f"fatigue de {nom_f} ce soir inconnue (" + ("absente de la fiche des 24 h)" if fiches else "aucune fiche des 24 h)")


MOTEUR = ("amélioration : ", "revente : ", "jeune : ")  # lignes d'achat du moteur unique (court_transfert)


def alerte_police(decisions, police: str, achats=None):
    """09/12 (règle du jeu) : tout transfert cumulé au-dessus de police.SEUIL_GROS_MONTANT exige `dossier.py` puis l'agent police avant
    toute action. Transferts du jour non nommés par la trace police du jour (`police-<jour>.md`) : ligne « police d'abord », ou cumul
    au-dessus du seuil → ligne 🟥 ; sinon None. 09/12 (utilisateur, « un seul calcul du prix d'achat ») : le montant d'un achat est
    le plafond de etat_jour.decisions_achat (`achats`, décision « acheter »), jamais une somme relue dans le texte ; les autres
    lignes (ventes, mises en vente) gardent le plus gros montant de leur texte (les joueurs d'une même ligne sont des alternatives).
    Aucun montant (vente « police d'abord » seule) : « vente sans montant », jamais « cumul 0 »."""
    from police import SEUIL_GROS_MONTANT
    seuil = SEUIL_GROS_MONTANT["basketvibe"]
    noms = [n.strip().lower() for n in POLICE_NOM.findall(str(police or "").lower())]

    def nomme(t):
        return any(n and n in str(t).lower() for n in noms)
    ouverts = [t for t in decisions if TRANSFERT.search(t) and not t.startswith(MOTEUR) and not nomme(t)]
    d_abord = [t for t in ouverts if "police d'abord" in t]
    # une économie de salaire (« économie 23 174 par semaine ») n'est pas une somme de transfert
    cumul = sum(max((int(re.sub(r"\D", "", s)) for s in SOMME.findall(ECONOMIE.sub("", t))), default=0)
                for t in ouverts if t not in d_abord)
    a_ouverts = [d for d in ((achats or {}).get("decisions") or {}).values()
                 if d.get("decision") == "acheter" and d.get("plafond") is not None and not nomme(d.get("nom"))]
    cumul += sum(int(round(float(d["plafond"]))) for d in a_ouverts)
    if not d_abord and cumul <= seuil:
        return None
    f = lambda x: f"{int(x):,}".replace(",", " ")  # noqa: E731
    if cumul:
        somme = f"cumul {f(cumul)}" + (f" (+ {len(d_abord)} « police d'abord » sans montant affiché)" if d_abord else "")
    else:
        ventes = all(VENTE_NOM.match(t) for t in d_abord)
        somme = (("vente" if ventes else "transfert") + " sans montant") if len(d_abord) == 1 \
            else f"{len(d_abord)} " + ("ventes" if ventes else "transferts") + " sans montant"
    return (f"🟥 Transferts : {len(ouverts) + len(a_ouverts)} transfert(s) sans police du jour, {somme}"
            + f", seuil {f(seuil)} — aucune action avant `python -I pipelines/dossier.py basketvibe achat` (ou `vente`) puis l'agent police")


INCONNU_CLAIR = {"annonces_actives": "les annonces du Marché n'ont pas pu être lues aujourd'hui, aucune annonce jugée",
                 "capacité": "la capacité d'investissement n'a pas pu être lue (page Finances), aucun plafond d'achat",
                 "rotation": "les minutes de ligue n'ont pas pu être lues, titulaires inconnus, aucune annonce jugée"}


ACHAT = ("acheter", "enchère", "décidé")
TESTER = "tester"


def actions_transferts(res) -> list:
    """16/12 (point 2) : LA liste des actions du Marché du jour — décisions de res["achats"] (etat_jour.decisions_achat, moteur
    unique) au verdict acheter, enchère, décidé ou tester —, triées par fin d'enchère. Lue par ligne_transferts (compte et détail)
    et par la section Décisions de construire (toute action absente du texte y reçoit sa ligne). Le 16/12, la ligne disait « rien »
    alors que Décisions portait « Kwiatkowski : tester » (la ligne ne comptait que acheter, enchère, décidé)."""
    a = (res or {}).get("achats") or {}
    if a.get("inconnu"):
        return []
    d = [x for x in (a.get("decisions") or {}).values() if x.get("decision") in ACHAT + (TESTER,)]
    return sorted(d, key=lambda x: (x.get("fin") is None, x.get("fin") or dt.datetime.max, str(x.get("nom"))))


def _quand(fin, maintenant) -> str:
    if maintenant is not None and fin.date() == maintenant.date():
        return f"{fin:%H:%M}"
    return f"{fin:%d/%m %H:%M}"


def texte_tester(x, maintenant=None, o=None) -> str:
    """« Nom (18 ans), jusqu'à 17:10, si le prix reste sous 312 116 (plafond 445 880) » ; seuil = offres.jeunes.marche_part_plafond
    × plafond (la règle de jeunes_d_abord.fenetre_jeune) ; fin absente → « heure de fin inconnue » ; fin passée → « trop tard »."""
    import etat_jour as ej
    o = o or ej.charger_offres()
    age = f" ({int(float(x['age']))} ans)" if x.get("age") is not None else ""
    fin = x.get("fin")
    if fin is None:
        quand = "heure de fin inconnue"
    elif maintenant is not None and fin <= maintenant:
        return f"{x['nom']}{age}, trop tard (fin {_quand(fin, maintenant)})"
    else:
        quand = f"jusqu'à {_quand(fin, maintenant)}"
    p = x.get("plafond")
    if p is None:
        return f"{x['nom']}{age}, {quand}, seuil de prix inconnu (plafond inconnu)"
    seuil = float(o["jeunes"]["marche_part_plafond"]) * float(p)
    return f"{x['nom']}{age}, {quand}, si le prix reste sous {_fr(seuil)} (plafond {_fr(p)})"


def ligne_transferts(res, maintenant=None) -> str:
    """15/12 (utilisateur : « Décisions : aucune » sans rien montrer du marché) : UNE ligne Transferts, toujours, avec la preuve de ce
    qui a été examiné. Source unique : res["achats"] (etat_jour.decisions_achat, le moteur des achats, règle N51) — « non évalué »
    avec sa raison en clair, sinon le nombre d'annonces examinées, les achats (détaillés sous Décisions) et les motifs comptés.
    16/12 (point 2) : actions = actions_transferts (acheter, enchère, décidé ET tester) ; « 1 à tester — Nom (âge), jusqu'à HH:MM, si
    le prix reste sous S (plafond P) ; N annonces examinées ». Erreur du nouveau calcul : ancienne ligne + mention 🟥.
    Ventes : aucune ligne tant que la règle « vente remplaçable » n'est pas validée (règle de l'utilisateur du 10/12)."""
    import etat_jour as ej
    a = (res or {}).get("achats")
    ventes = " ; ventes : aucune proposée, règle « vente remplaçable » à valider par toi" if ej.ventes_a_valider() else ""
    if (res or {}).get("ventes_rotation"):  # 22/12 (utilisateur) : deux joueurs par poste, le sortant est à vendre
        import vente_rotation as vr
        ventes = " ; " + vr.texte(res["ventes_rotation"])
    if not a:
        return "Transferts : non évalué — le moteur des achats n'a rien rendu aujourd'hui" + ventes
    if a.get("inconnu"):
        brut = str(a["inconnu"]).removeprefix("inconnu : ")
        clair = next((v for k, v in INCONNU_CLAIR.items() if k in brut), brut)
        if "périmé" in brut:
            clair = f"Marché {brut.split(', à refaire')[0].replace('export de', 'exporté il y a')}, périmé dès 6 h : exporte le Marché"
        return f"Transferts : non évalué — {clair}" + ventes
    d = list((a.get("decisions") or {}).values())
    rouge = ""
    try:
        acts = actions_transferts(res)
        achats = [x for x in acts if x.get("decision") in ACHAT]
        testes = [texte_tester(x, maintenant) for x in acts if x.get("decision") == TESTER]
    except Exception as x:  # noqa: BLE001 — repli : ancienne ligne (acheter, enchère, décidé), dite en rouge
        achats, testes = [x for x in d if x.get("decision") in ACHAT], []
        rouge = f" — 🟥 annonces à tester non calculées ({type(x).__name__}) : relis la section Décisions"
    motifs = {}
    for x in d:
        if x not in achats and x.get("decision") != TESTER:
            r = str(x.get("raison") or x.get("decision") or "?").split(" (")[0]
            motifs[r] = motifs.get(r, 0) + 1
    top = " ; ".join(f"{n} × {r}" for r, n in sorted(motifs.items(), key=lambda m: -m[1])[:3])
    if testes:
        parts = ([f"{len(achats)} à acheter (Décisions)"] if achats else []) \
            + [f"{len(testes)} à tester — " + " ; ".join(testes)]
        return (f"Transferts : " + " ; ".join(parts) + f" ; {len(d)} annonces examinées"
                + (f" ; autres : {top}" if top else "") + ventes + rouge)
    if achats:
        return f"Transferts : {len(d)} annonces du Marché examinées — {len(achats)} à acheter (Décisions)" \
               + (f" ; autres : {top}" if top else "") + ventes + rouge
    if not d:
        return "Transferts : rien — aucune annonce ouverte dans le dernier export du Marché" + ventes + rouge
    return f"Transferts : rien — {len(d)} annonces du Marché examinées, aucune ne passe la barre ({top})" + ventes + rouge


def _fr(x) -> str:
    return f"{int(round(float(x))):,}".replace(",", " ")


def ligne_sponsor(donnees, maintenant) -> str:
    """22/12 : « Sponsor : … » tant que le jeu dit qu'un choix est en attente ; vide sinon ; une lecture en échec est dite."""
    import sponsor_basketvibe as sp
    try:
        return sp.texte(sp.etat(donnees or {}, maintenant))
    except Exception as x:  # noqa: BLE001
        return f"Sponsor : non évalué — {type(x).__name__}"


def ligne_finances(res, donnees) -> str:
    """15/12 (utilisateur : aucune ligne Finances au que-faire du 15/12) : UNE ligne, toujours. Décisions : celles de aujourdhui.plan
    (réduction de charges sous 0, solde projeté sous une semaine de salaires, capacité ; aucune règle nouvelle ici) ; sans action,
    la preuve de ce qui a été examiné : résultat hebdomadaire estimé, solde projeté de fin de saison, capacité restante."""
    res = res or {}
    acts = [a[2] for a in res.get("actions", []) if str(a[2]).startswith(("Finances", "Réduis le poste"))
            or ("finance" in str(a[4]).lower() and not str(a[2]).startswith("il me manque"))]
    if acts:
        return "Finances : " + " ; ".join(t.removeprefix("Finances : ") for t in acts)
    fh = next(iter(_rows(donnees, "gold.bv_finance_health")), None)
    if fh is None or fh.get("weekly_result_est") is None:
        return "Finances : non évalué — les finances n'ont pas pu être lues aujourd'hui (export de la page Finances)"
    r = float(fh["weekly_result_est"])
    preuve = [f"résultat hebdomadaire estimé {'+' if r >= 0 else ''}{_fr(r)} (réduction de charges proposée seulement sous 0)"]
    p = next(iter(_rows(donnees, "gold.bv_finance_projection")), None)
    if p and p.get("balance_end_projected") is not None:
        fin = str(p.get("season_end") or "")
        quand = f" au {fin[8:10]}/{fin[5:7]}" if len(fin) >= 10 else ""
        seuil = f" (alerte sous une semaine de salaires, {_fr(fh['weekly_salaries'])})" if fh.get("weekly_salaries") is not None else ""
        preuve.append(f"solde projeté{quand} {_fr(p['balance_end_projected'])}{seuil}")
    if res.get("capacite") is not None:
        preuve.append(f"capacité d'investissement restante {_fr(res['capacite'])}")
    return "Finances : rien — " + ", ".join(preuve)


def dernier_traitement(maintenant) -> dt.datetime:
    """Dernier dimanche 04:00 (Paris) atteint : traitement de l'entraînement (yaml evenements.entrainement.quand)."""
    d = maintenant.date() - dt.timedelta(days=(maintenant.weekday() - 6) % 7)
    q = dt.datetime.combine(d, dt.time(4, 0))
    return q if q <= maintenant else q - dt.timedelta(days=7)


def ligne_entrainement(donnees, jour, maintenant, base=None) -> str:
    """15/12 (utilisateur : aucune ligne Entraînement, « ça fait longtemps qu'il aurait dû réagir ») : UNE ligne, toujours. Décision :
    celle du rapport d'entraînement du code de la semaine (rapport_entrainement_basketvibe.py, verdict lu par
    etat_jour.verdict_entrainement, aucune règle nouvelle ici) ; sans rapport, « non évalué » et ce qui manque (page ou rapport)."""
    import etat_jour as ej
    base = Path(base) if base else SORTIE
    q = dernier_traitement(maintenant)
    f = ej.fiche_entrainement(base, jour, q.date())
    if f:
        import liens
        v = f.get("verdict") or "rapport sans verdict lisible"
        chemin, date = base / f["fichier"], dt.date.fromisoformat(Path(f["fichier"]).name[:10])
        lien = liens.md(chemin.relative_to(RACINE).as_posix()) if chemin.is_relative_to(RACINE) else f["fichier"]
        return f"Entraînement : {v} (rapport du {date:%d/%m} : {lien})"
    page = next((r.get("dernier_paris") for r in _rows(donnees, "gold.bv_exports_state") if r.get("ecran") == "Entraînement"), None)
    import fraicheur as fr
    page = fr._dt(page)
    if page is None or page < q:
        quand = f"{page:%d/%m %H:%M}" if page else "jamais"
        return f"Entraînement : non évalué — page Entraînement exportée {'le ' if page else ''}{quand}, avant le traitement du {q:%d/%m %H:%M} : exporte la page Entraînement"
    return (f"Entraînement : non évalué — page exportée le {page:%d/%m %H:%M} mais aucun rapport depuis le traitement du {q:%d/%m %H:%M} : "
            f"rapport à générer — python -I pipelines/rapport_entrainement_basketvibe.py")


JEUNES_MAX = 8
TROP_TOT = re.compile(r"^(.+?) \((?:[A-Z]{1,2}, )?\d+ ans\) : (?:ignorer|ne pas tester) — (.+?)(?:, (plafond .+?)(?: \(.+\))?)?$")
JEUNE_ECARTE = re.compile(r" : (?:ignorer|ne pas tester) — ")  # 21/12 : « ne pas tester » = prospect non testé
JEUNE_DECIDE = re.compile(r" : (?:tester|signer)\b")  # 10/12 : ligne de jeune qui est une décision (pas « ignorer »)



def lignes_jeunes_court(lignes, n=JEUNES_MAX) -> list:
    """09/12 (règle du 04/12 : une place par jeune, avec son plafond) : au plus `n` lignes ; au-delà, les ignorés restants sont
    regroupés en une ligne « Autres jeunes ignorés : Nom (raison, plafond X) ; … » (le plan du 09/12 coupait à 8 et perdait
    Aguinaldo, Gajić, Brambilla)."""
    lignes = list(lignes)
    if len(lignes) <= n:
        return [f"- {t}" for t in lignes]
    garder = [t for t in lignes if not JEUNE_ECARTE.search(t)]
    ignores = [t for t in lignes if JEUNE_ECARTE.search(t)]
    seuls = ignores[:max(0, n - 1 - len(garder))]
    reste = ignores[len(seuls):]
    courts = []
    for t in reste:
        m = TROP_TOT.match(t)
        if m is None:
            courts.append(JEUNE_ECARTE.split(t)[0])
            continue
        raison = m.group(2).replace("trop tôt, test à partir de ", "trop tôt, dès ")
        if m.group(3) is None and " ; " in raison:  # prospect d'académie : la dernière clause dit le test (« test : decent »)
            raison = raison.rsplit(" ; ", 1)[1]
        courts.append(f"{m.group(1)} ({raison}" + (f", {m.group(3)})" if m.group(3) else ")"))
    return [f"- {t}" for t in garder + seuls] + [f"- Autres jeunes ignorés ({len(reste)}) : " + " ; ".join(courts)]


CONFIG_JEU = RACINE / "docs" / "attentes" / "jeux" / "basketvibe.yaml"
MOTEUR_VERSIONS = RACINE / "docs" / "attentes" / "moteur-versions.yaml"


def _date_fr(d) -> str:
    d = d if isinstance(d, dt.date) else dt.date.fromisoformat(str(d)[:10])
    return f"{d:%d/%m}"


def regles_appliquees(fiches, regles) -> list:
    """(a) [(règle, détail)] des règles de `match_engine_regles` appliquées dans au moins une fiche du jour (texte des fiches)."""
    out = []
    for r in regles:
        if r["controle"] == "min_max":
            ok = False
            for _, t in fiches:
                ligne = next((l for l in t.splitlines() if "Min :" in l), "")
                mins = [int(x) for x in re.findall(r"\b(\d+)\b", ligne.split("Min :", 1)[-1])]
                ok = ok or bool(mins) and max(mins) <= int(r["valeur"])
            if ok:
                out.append((r, r["texte"]))
        elif r["controle"] == "intense":
            noms = []
            for _, t in fiches:
                m = re.search(r"^- \[ \] Intense \(4\) : (.+?)(?: seul)? ;", t, re.M)
                noms += [n.split(" (")[0].strip() for n in m.group(1).split(", ")] if m else []
            if noms:
                out.append((r, f"{r['texte']} sur {', '.join(dict.fromkeys(noms))}"))
    return out


LIGNE_ME_EN_PAUSE = "Match Engine : tests d'amical en pause — fiche sur demande"


def compteurs_amicaux(m) -> str:
    """E1 à E5 : « amicaux (prochain amical JJ/MM, version, comptés/requis par niveau) — E1 … → test … », lus dans m = res["moteur"]
    (experiences_deduites.choix → etats, aucun recomptage ici). Partagée par la ligne du plan court (amical_auto vrai) et par le bloc 6 du
    plan détaillé (18/12 : amical_auto faux, information seule)."""
    import math

    ch = m["choix"]
    import experiences_deduites as xd
    parts = []
    for i, s in ch["statuts"].items():
        et = ch["etats"][i]["etat"]
        e = ch["fichier"][i]
        req = e.get("n_requis") or {}
        niveaux = [str(n) for n in (e.get("niveaux") or {})]
        if req.get("n") is not None:
            par = f"{'>' if req.get('plus_de') else ''}{math.ceil(int(req['n']) / 2)}"
            cpt = ", ".join(f"{n} {et['par_niveau'].get(n, 0)}/{par}" for n in niveaux)
        else:
            b_ = xd.besoin(e)
            cpt = ", ".join(f"{n} {et['par_niveau'].get(n, 0)}/{b_.get(n, 0)}" for n in niveaux)
        if s["statut"] == "non_concluable":
            cpt += f" (non concluable par amicaux : {xd.texte_requis(e)})"
        elif req.get("n") is None:
            cpt += " (n requis non estimé)"
        elif s["statut"] == "a_conclure":
            cpt += " (n requis atteint : à conclure)"
        elif s["statut"] == "servi":  # 28/12
            cpt += " (joué par nos réglages de ligue)"
        parts.append(f"{i} {cpt}")
    p = ch["propose"]
    b = (f"amicaux (prochain amical {_date_fr(m['jour_amical'])}, {ch['version']}, comptés/requis par niveau) — "
         + " ; ".join(parts) + (f" → test {p[0]} niveau {p[1]}" if p else " → aucun test"))
    return b


def ligne_match_engine(res, fiches, jour) -> str:
    """15/12 (point 3) : UNE ligne « Match Engine ». (a) règles d'étude appliquées dans les fiches du jour (chiffre, IC, date de
    l'étude) ; (b) E1 à E5 : comptés / requis par niveau dans la version du prochain amical, lus dans res["moteur"]
    (experiences_deduites.choix → etats, aucun recomptage ici), « non concluable par amicaux » ; (c) dates des études et version
    du moteur de nos matchs de ligue (moteur-versions.yaml)."""
    import amical_auto
    import yaml
    regles = (yaml.safe_load(CONFIG_JEU.read_text(encoding="utf-8")) or {}).get("match_engine_regles") or []
    app = regles_appliquees(fiches or [], regles)
    a = ", ".join(f"{d} ({r['chiffre']} {r['ic']}, étude du {_date_fr(r['etude'])})" for r, d in app) \
        if app else ("aucune fiche du jour" if not fiches else "aucune règle d'étude appliquée")
    m = (res or {}).get("moteur")
    if not m:
        etudes = sorted({str(r["etude"]) for r, _ in app})
    else:
        ch = m["choix"]
        etudes = sorted({str(r["etude"]) for r, _ in app} | {str((x.get("n_requis") or {}).get("etude"))
                                                          for x in ch["fichier"].values() if (x.get("n_requis") or {}).get("etude")})
    import etude_evenements_basketvibe as ev
    v_ligue = ev.groupe("ligue", jour)
    conf_v = yaml.safe_load(MOTEUR_VERSIONS.read_text(encoding="utf-8")) or {}
    num = (v_ligue or "").split(" ")[0]
    vl = next((v for v in conf_v.get("ligue") or [] if str(v["version"]) == num), None)
    preuve = (f", début {_date_fr(vl['debut'])}" + ("" if vl.get("prouvee") else " non prouvé")) if vl else ""
    c = (f"chiffres des études du {', '.join(_date_fr(d) for d in etudes)}" if etudes else "aucune étude citée") \
        + f" ; nos matchs de ligue : {v_ligue or 'version inconnue'} (moteur-versions.yaml{preuve})"
    import conseils_basketvibe as cs  # 22/12 (utilisateur) : bilan des prévisions de fiche, réglage par réglage
    import previsions_basketvibe as pv
    try:
        c += " ; " + pv.ligne_bilan(cs.charger())
    except Exception:  # noqa: BLE001 - conseils.yaml illisible : la ligne reste, sans bilan
        c += " ; prévisions : conseils.yaml illisible"
    if not amical_auto.actif():  # 18/12 (étape 2, G3) : seule la partie amical est remplacée ; la partie ligue (c) reste celle de main
        return f"{LIGNE_ME_EN_PAUSE} · {c}"  # (les compteurs E1 à E5 restent dans le plan détaillé, bloc 6, sans jamais bloquer)
    b = compteurs_amicaux(m) if m else "expériences amicales : fichier d'expériences illisible"  # 18/12 : calculé seulement en mode vrai
    return f"Match Engine : fiches du jour — {a} · {b} · {c}"


def exports_matchs_joues(donnees, maintenant, portes=(), heures: int = 48) -> list:
    """29/12 (utilisateur : « pk tu m'as pas demander le match de barcelona ??? ») : un match fini depuis moins de `heures` sans page
    d'après-match est demandé dans la liste des exports, amical compris, même si la base ne le sait pas encore joué."""
    import fraicheur as fr
    res = []
    for r in _rows(donnees, "etat_match"):
        ce, page, adv = fr._dt(r.get("coup_envoi_paris")), fr._dt(r.get("page_paris")), str(r.get("opponent"))
        genre = r.get("competition_kind")
        if ce is None or not maintenant - dt.timedelta(hours=heures) <= ce + fr.DUREE_MATCH <= maintenant:
            continue
        if page is not None and page >= ce:
            continue
        if any(adv in p and "page du match" in p for p in portes):  # déjà demandée par une porte de fraîcheur
            continue
        nom = "l'amical" if genre == "amical" else f"le match de {genre}"
        res.append(f"la page du match : {nom} contre {adv} ({ce:%d/%m %H:%M}), tous les onglets, tactique comprise — résultat et analyse")
    return res


def _fin_de_demain(maintenant) -> dt.datetime:
    """29/12 : ce qui se prépare aujourd'hui va jusqu'au dernier match de demain."""
    return dt.datetime.combine(maintenant.date() + dt.timedelta(days=1), dt.time(23, 59))


def exports_adversaires_amicaux(donnees, maintenant) -> list:
    """29/12 (utilisateur : « l'amical tu fais plus les tests de la défense ?? ») : le test de défense a besoin des noms adverses, lus
    sur la page de l'amical ; un amical d'aujourd'hui ou de demain sans eux est demandé avant la saisie, jamais perdu en silence."""
    if (donnees or {}).get("adversaires_connus") is None:
        return []
    connus = {str(r.get("fixture_id")) for r in _rows(donnees, "adversaires_connus")}
    return [f"la page de l'amical contre {m['adv']} ({m['quand']:%d/%m %H:%M}), onglet tactique, avant de saisir — sans la liste "
            "des adversaires, pas de test de défense"
            for m in matchs_a_venir(donnees, maintenant)
            if m["kind"] == "amical" and m["quand"] <= _fin_de_demain(maintenant) and str(m["fixture_id"]) not in connus]


def fusionner_apercus(portes: list, autres: list) -> tuple:
    """29/12 (utilisateur : « oui corrige ») : trois moteurs demandaient le même aperçu sous trois phrases. Une seule ligne par match (date
    JJ/MM) : celle qui ferme une porte d'abord, complétée par le preset à faire et l'échéance quand une autre ligne les donne."""
    vus = {}
    for i, x in enumerate(portes + autres):
        m = re.search(r"aper[çc]u .*?(\d\d/\d\d)", x)
        if m:
            vus.setdefault(m[1], []).append(i)
    tous, retirer = portes + autres, set()
    for idx in vus.values():
        garde, reste = idx[0], [tous[i] for i in idx[1:]]
        if any("preset de l'adversaire" in r for r in reste) and "preset de l'adversaire" not in tous[garde]:
            tous[garde] += " — fais d'abord le preset de l'adversaire"
        ech = next((e[0] for r in reste if (e := re.search(r"échéance \d\d/\d\d \d\d:\d\d", r))), None)
        if ech and "échéance" not in tous[garde]:
            tous[garde] += f" ({ech})"
        retirer.update(idx[1:])
    n = len(portes)
    return ([x for i, x in enumerate(tous) if i < n and i not in retirer],
            [x for i, x in enumerate(tous) if i >= n and i not in retirer])


def liste_exports(res, donnees, jour, maintenant, base=None, S=None) -> tuple:
    """(exports qui ferment une porte du plan, autres exports) : source unique du plan court et de l'étape « exports d'abord »."""
    import fraicheur  # 04/12 : mêmes portes que les générateurs de fiche (fraicheur.verifier), puis les exports propres au plan
    portes = fraicheur.lignes_exports(fraicheur.verifier(donnees, maintenant)) if donnees else []
    exports = list(portes)
    exports += [e for e in (res.get("exports") or []) if not any(e.split(" : ")[0][:40] in x for x in exports)]
    if donnees:  # 17/12 : une seule liste d'exports pour les deux plans, sans coupe (que_faire_blocs.exports_etat : Académie du jeudi, classements, onglets, matchs de ligue…)
        import que_faire_blocs as qfb
        try:
            cle = lambda e: re.split(r" [—:] ", e)[0][:40]  # noqa: E731
            exports += [e for e in qfb.exports_etat(donnees, S or {}, base or qfb.BASE, jour, maintenant, res.get("capacite"))
                        if not any(cle(e) in x for x in exports)]
        except Exception as x:  # noqa: BLE001
            exports.append(f"liste d'exports du plan détaillé non relue ({type(x).__name__})")
    joues = exports_matchs_joues(donnees, maintenant, portes) if donnees else []
    adverses = exports_adversaires_amicaux(donnees, maintenant) if donnees else []
    return fusionner_apercus(joues + adverses + portes, exports[len(portes):])


def tableau_transferts(res, jour, maintenant, avec_police=True) -> tuple:
    """28/12 (utilisateur) : (lignes du tableau Transferts, rangs) de table_transferts.table avec la trace police du jour (casse d'origine) ;
    ([], []) si le moteur des achats n'a rien rendu ou une lecture échoue : l'ancienne ligne Transferts reste alors. `avec_police` faux :
    appelant sans trace police (construire(police="") des tests)."""
    try:
        import table_transferts as tt
        from police import SEUIL_GROS_MONTANT
        f = SORTIE / f"police-{jour.isoformat()}.md"
        return tt.table((res or {}).get("achats"), (res or {}).get("ventes_rotation"),
                        f.read_text(encoding="utf-8") if avec_police and f.is_file() else "",
                        maintenant, SEUIL_GROS_MONTANT["basketvibe"])
    except Exception:  # noqa: BLE001 — repli : ancienne ligne
        return [], []


def construire(res, donnees, jour, maintenant, detail=None, lignes_jeunes=None, police=None, fiches=None, base=None, S=None) -> str:
    import liens
    if lignes_jeunes is None:  # 10/12 (utilisateur, « une seule liste ») : la liste calculée par aujourdhui.plan
        lignes_jeunes = res.get("jeunes") or []
    L = [f"# BasketVibe — {jour:%d/%m} {maintenant:%H:%M}", ""]
    import suivi_fiches  # 26/12 : matchs officiels comptés selon que la fiche a été suivie, peu suivie ou absente
    tete = bloc_matchs(donnees, jour, maintenant) if donnees else []
    if donnees and (suivi := suivi_fiches.ligne(donnees, _fiche_jouee)):
        tete = tete + [suivi]
    if tete:
        L += tete + [""]
    if police is None:
        import aujourdhui_sources as src
        police = src.lire_police(SORTIE, jour)
    import fraicheur
    portes, autres = liste_exports(res, donnees, jour, maintenant, base, S)
    exports = portes + autres
    # 15/12 : plus de coupe à 6 — le 11/12 et le 13/12, la page Personnel (206 h puis 254 h, seuil 168 h) était le 7e export et disparaissait
    L.append("Exports à faire : " + (" ; ".join(exports) if exports else "aucun"))
    L.append("")
    if donnees:  # 09/12 : pages de match manquantes, puis matchs des 24 h avec leur fiche ou leur porte
        L += lignes_pages_manquantes(donnees, maintenant)[:9] + [""] + matchs_24h(donnees, jour, maintenant)[:6] + [""]
    decisions = [a for a in res.get("actions", []) if DECISION.search(f"{a[2]} {a[3] or ''}") and not a[2].startswith("Académie, rapport")
                 and a[4] not in ACHATS_HORS_MOTEUR]
    decisions += [(None, 2, court_transfert(t), "", "etat_jour") for t in res.get("transferts") or []]
    rouge = alerte_police([a[2] for a in decisions], police, res.get("achats"))
    if rouge:
        L += [rouge, ""]
    tab, rangs = tableau_transferts(res, jour, maintenant, avec_police=bool(police))  # 28/12 (utilisateur) : un tableau, verdict de la police
    if tab:  # les lignes de transfert (achats, ventes, jeunes) sont dans le tableau, jamais deux fois
        decisions = [a for a in decisions if not (VENTE_NOM.match(a[2]) or a[2].startswith(MOTEUR))]  # lignes du moteur unique : dans le tableau
    L.append("Décisions :")
    if fiches is None:
        fiches = fiches_24h(donnees, jour, maintenant) if donnees else []
    for limite, _, action, det, _src in sorted(decisions, key=lambda a: (a[0] is None, a[0] or dt.datetime.max, a[1]))[:10]:
        v = VENTE_NOM.match(action)  # 09/12 : un vendu qui joue dans une fiche des 24 h le dit
        joue = joue_dans_fiche(v.group(1) or v.group(2), fiches, jour) if v else None
        action = f"{action} — {joue}" if joue else action
        rp = REMPLACANT.search(action) if v else None  # 09/12 : fatigue du remplaçant au match des 24 h (fiche)
        action = f"{action} ; {fatigue_dans_fiche(rp.group(1), fiches, jour)}" if rp else action
        # 09/12 : une échéance d'un autre jour est datée (Gentile « 12:51 » finissait le 10/12)
        quand = (f"{limite:%H:%M}" if limite.date() == jour else f"{limite:%d/%m %H:%M}") if limite else None
        L.append(f"- {quand} {action}" if quand else f"- {action}")
    textes = " ".join(a[2] for a in decisions)
    if tab:  # 28/12 : les jeunes du Marché sont des lignes du tableau (ou des écartés comptés) ; restent les jeunes à tester ou à signer hors tableau
        noms_tab = {nom for _, nom, _ in rangs}
        jeunes = lignes_jeunes_court([t for t in lignes_jeunes if t.split(" (")[0] not in textes and t.split(" (")[0] not in noms_tab
                                      and JEUNE_DECIDE.search(t)])
    else:
        jeunes = lignes_jeunes_court([t for t in lignes_jeunes if t.split(" (")[0] not in textes])
    manquantes = []
    try:  # 16/12 (point 2)
        if tab:
            raise StopIteration  # 28/12 : les actions du Marché sont dans le tableau Transferts : toute action de actions_transferts (même liste que la ligne Transferts) a sa ligne sous Décisions
        deja = " ".join(L) + " " + " ".join(jeunes)
        manquantes = [f"- {x['nom']}" + (f" ({int(float(x['age']))} ans)" if x.get("age") is not None else "")
                      + f" : {x['decision']} — {texte_tester(x, maintenant).split(', ', 1)[-1]}"
                      for x in actions_transferts(res) if str(x.get("nom")) not in deja]
    except StopIteration:
        manquantes = []
    except Exception as x:  # noqa: BLE001
        manquantes = [f"- 🟥 actions du Marché non relues ({type(x).__name__}) : la ligne Transferts peut en compter d'autres"]
    # 10/12 (utilisateur) : un jeune à tester ou à signer est une décision ; « aucune » seulement s'il n'y a ni décision ni jeune
    if not decisions and not manquantes and not any(JEUNE_DECIDE.search(t) for t in jeunes):
        L.append("- voir le tableau Transferts ci-dessous" if tab and any(r[0] != "🟩 SUIVI" for r in rangs) else "- aucune")
    L += manquantes
    L += jeunes
    L.append("")
    if tab:  # 28/12 (utilisateur) : tableau Transferts (achats et ventes, 5 écartés, le nombre des autres) ; ventes : la ligne de la rotation
        L += tab
        if not (res.get("ventes_rotation") or {}).get("vendre"):
            import vente_rotation as vr
            L.append(vr.texte(res["ventes_rotation"]) if res.get("ventes_rotation") else "ventes : non évaluées")
    else:
        L.append(ligne_transferts(res, maintenant))  # 15/12 (utilisateur) : une ligne par domaine, même rien à faire, avec la preuve
    if sp := ligne_sponsor(donnees, maintenant):  # 22/12 (utilisateur) : jamais de saison sans contrat choisi
        L.append(sp)
    L.append(ligne_finances(res, donnees))
    L.append(ligne_entrainement(donnees, jour, maintenant, base))
    try:  # 15/12 (point 3) : une ligne Match Engine, toujours ; une lecture en échec est dite, jamais tue
        L.append(ligne_match_engine(res, fiches, jour))
    except Exception as x:  # noqa: BLE001
        L.append(f"Match Engine : non évalué — {type(x).__name__} : {str(x)[:120]}")
    L.append("")
    ligne, m = prochain(donnees, jour, maintenant)  # 16/12 (point 3) : calendrier, même source que « Matchs des 24 h »
    L.append(ligne)
    if m:
        try:
            fiche, cmd = fiche_du_match(m, jour)
            L.append(f"Fiche : {liens.md(fiche)}" if fiche else f"Fiche : {FICHE_A_VENIR}")
        except Exception as x:  # noqa: BLE001
            L.append(f"Fiche : 🟥 non relue ({type(x).__name__})")
    # 18/12 (étape 1) : la routine de 10:40 copie « de # BasketVibe — à Détail : », LIGNES_MAX lignes au plus (docs/routine-quotidienne.md) :
    # le pied (ligne vide, exports à refaire avant le prochain passage, et si le détail existe ligne vide + « Détail : ») est réservé,
    # c'est le corps qui est coupé. Même fonction que le plan détaillé (aujourdhui.rendre_jour).
    pied = ["", fraicheur.ligne_exports_prochain_passage(donnees, maintenant)]
    if detail:
        pied += ["", f"Détail : {liens.md(detail)} (option --detail)"]
    place = LIGNES_MAX - len(pied)
    corps = L[:place]
    while len(L) > place and corps and not corps[-1]:  # corps coupé : pas de ligne vide qui double celle du pied
        corps.pop()
    return "\n".join(corps + pied) + "\n"


def ecrire(jour, rendu, session):
    """Écrit plan-detail-<jour>.md et session-<jour>.md ; renvoie le chemin relatif du détail."""
    SORTIE.mkdir(parents=True, exist_ok=True)
    d = SORTIE / CHEMINS["detail"].format(jour=jour.isoformat())
    d.write_text(rendu, encoding="utf-8")
    if session:
        (SORTIE / CHEMINS["session"].format(jour=jour.isoformat())).write_text(session, encoding="utf-8")
    return d.relative_to(RACINE).as_posix()
