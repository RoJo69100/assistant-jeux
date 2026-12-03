"""Porte de fraîcheur du plan BasketVibe (30/11, consigne de l'utilisateur).

Le passage du 30/11 a lancé deux agents tactiques sur la forme et la fatigue du 27/11, sans Roster ni page du J12.
Avant de lancer un agent ou de proposer un achat ou une vente, chaque export dont il dépend doit être assez récent ;
sinon le plan s'arrête à « Étape 0 : exports à faire avant tout » (chaque export, son âge, pourquoi) : aucune fiche,
aucun achat ni vente, aucun agent qui en dépend.

Seuils (SEUILS, affichés dans le plan) :
- tactique_ligue : Roster capturé après le dernier dimanche 04:00 et il y a moins de 24 h ; page du dernier match de ligue
  joué présente en base ; aperçu de l'adversaire de moins de 24 h (seulement si un match de ligue ou de coupe est à jouer
  aujourd'hui ou demain) ;
- tactique_amical : Roster de moins de 72 h (seulement si un amical est à jouer aujourd'hui ou demain) ;
- transferts (police, achat, vente) : Marché et Finances de moins de 24 h (Mes enchères retirée le 30/11) ;
- entrainement : page Entraînement postérieure au dernier dimanche 04:00.

Fonctions pures : `donnees` = {nom de requête: (colonnes, lignes)} lu par aujourdhui.lire_tout (gold.bv_exports_state,
etat_match) ; `maintenant` = heure de Paris sans fuseau.
"""
import datetime as dt

ROSTER = "Équipe (aperçu, joueurs)"
DUREE_MATCH = dt.timedelta(hours=2)  # basketvibe.yaml matchs.duree_match_h : page d'un match demandée après coup d'envoi + 2 h
MARCHE = "Marché (enchères)"
ENCHERES = "Mes enchères"
FINANCES = "Finances"
ENTRAINEMENT = "Entraînement"
LIBELLES = {ROSTER: "la page Équipe (Roster : forme, fatigue, effectif)", MARCHE: "le Marché (toutes les pages)",
            ENCHERES: "la page Mes enchères", FINANCES: "la page Finances", ENTRAINEMENT: "la page Entraînement"}

SEUILS = [
    ("tactique_ligue", "fiche tactique de ligue", "Roster capturé après le dernier dimanche 04:00 et il y a moins de 24 h ; "
     "page du dernier match de ligue joué présente en base ; aperçu de l'adversaire de moins de 24 h"),
    ("tactique_amical", "fiche tactique d'amical", "Roster de moins de 72 h"),
    ("transferts", "police, achat, vente", "Marché de moins de 6 h, Finances de moins de 24 h"),
    ("entrainement", "entraînement", "page Entraînement postérieure au dernier dimanche 04:00"),
]
NOMS = {k: n for k, n, _ in SEUILS}
MARCHE_MAX_H = 6  # 01/12 et 02/12, consigne de l'utilisateur : Marché périmé après 6 h (aujourdhui.MARCHE_FRAIS_H)

# 02/12 : porte « transferts » seule fermée → le plan reste (composition, entraînement…) sans aucune ligne d'achat, de vente
# ni d'enchère ; l'Étape 0 « exporte le Marché » passe en tête.
_ACHAT_VENTE = ("Acheter", "Enchère", "Qui acheter", "Qui vendre", "Vendre ", "Mets ", "offres du Marché", "à valider par écrit")


def etape0_transferts(manquants) -> str:
    t = ["## Étape 0 : exporte le Marché", "",
         "Aucun achat, aucune vente ni enchère tant que ces exports manquent ; le reste du plan suit.", "",
         "| Priorité | Catégorie | Action |", "|---|---|---|"]
    t += [f"| 🟥 URGENT | Export | {m['quoi']} — {m['age']} — pourquoi : {m['pourquoi']} |" for m in manquants]
    return "\n".join(t) + "\n"


def sans_transferts(texte) -> str:
    """Retire du plan tout achat, vente ou enchère : lignes Transferts de l'état, demandes d'export du Marché (déjà en Étape 0),
    corps du bloc 4 remplacé par une ligne, et toute autre ligne qui propose un achat ou une vente."""
    sortie, dans_b4 = [], False
    for l in texte.splitlines():
        if l.startswith("## Bloc "):
            dans_b4 = l.startswith("## Bloc 4 — ")
            sortie += [l, "", "aucune ligne d'achat ni de vente : le Marché est trop ancien (Étape 0 en tête)", ""] if dans_b4 else [l]
            continue
        if dans_b4:
            continue
        cellules = [c.strip() for c in l.split("|")] if l.startswith("|") else []
        if len(cellules) > 3 and (cellules[2] == "Transferts" or (cellules[2] == "Export" and "Marché" in cellules[3])):
            continue
        corps = l.lstrip("-*| ").lstrip()
        if any(corps.startswith(m) for m in _ACHAT_VENTE):
            continue
        sortie.append(l)
    return "\n".join(sortie).rstrip() + "\n"


def _rows(donnees, nom):
    d = donnees.get(nom)
    if not d or d == "rejeu":
        return []
    cols, lignes = d
    return [dict(zip(cols, l)) for l in lignes]


def _dt(v):
    if v in (None, ""):
        return None
    return v if isinstance(v, dt.datetime) else dt.datetime.fromisoformat(str(v)[:19])


def _date(v):
    if v in (None, ""):
        return None
    return v if isinstance(v, dt.date) and not isinstance(v, dt.datetime) else dt.date.fromisoformat(str(v)[:10])


def dernier_dimanche_4h(maintenant):
    """Dernier dimanche 04:00 (heure de Paris) au plus tard égal à `maintenant` (traitement de l'entraînement)."""
    d = maintenant.date() - dt.timedelta(days=(maintenant.weekday() - 6) % 7)
    t = dt.datetime.combine(d, dt.time(4))
    return t if t <= maintenant else t - dt.timedelta(days=7)


def _captures(donnees):
    return {r["ecran"]: _dt(r.get("dernier_paris")) for r in _rows(donnees, "gold.bv_exports_state")}


def _age(vu, maintenant):
    return None if vu is None else (maintenant - vu).total_seconds() / 3600


def roster_frais(donnees, maintenant) -> bool:
    """Roster capturé après le dernier dimanche 04:00 et il y a moins de 24 h (seuil de la fiche de ligue ; sert aussi à la fatigue)."""
    vu = _captures(donnees).get(ROSTER)
    return vu is not None and vu > dernier_dimanche_4h(maintenant) and _age(vu, maintenant) < 24


def _a_jouer(donnees, maintenant, genres):
    jour = maintenant.date()
    return [r for r in _rows(donnees, "etat_match") if r.get("competition_kind") in genres and not r.get("played")
            and _date(r.get("day")) is not None and jour <= _date(r["day"]) <= jour + dt.timedelta(days=1)]


def verifier(donnees, maintenant) -> list:
    """Exports trop vieux, absents ou manquants : [{porte, ecran, quoi, age, pourquoi}] ; vide = la porte est ouverte."""
    vus, res = _captures(donnees), []
    illisible = "gold.bv_exports_state" in donnees and donnees["gold.bv_exports_state"] is None  # 30/11 : lecture en échec, pas « jamais »

    def trop_vieux(porte, ecran, pourquoi, max_h=None, apres=None):
        vu = vus.get(ecran)
        age = _age(vu, maintenant)
        if vu is None or (max_h is not None and age >= max_h) or (apres is not None and vu <= apres):
            quand = ("lecture impossible (base indisponible), relance le plan" if illisible and vu is None else
                     "jamais exporté" if vu is None else f"export de {int(age)} h (capture du {vu:%d/%m %H:%M})")
            res.append({"porte": porte, "ecran": ecran, "quoi": f"exporte {LIBELLES.get(ecran, ecran)}", "pourquoi": pourquoi,
                        "age": quand})

    dim = dernier_dimanche_4h(maintenant)
    officiels = _a_jouer(donnees, maintenant, ("ligue", "coupe"))
    if officiels:
        p = "tactique_ligue"
        trop_vieux(p, ROSTER, "fiche de ligue : forme et fatigue du jour (Roster après le dimanche 04:00 et de moins de 24 h)", 24, dim)
        joues = [r for r in _rows(donnees, "etat_match") if r.get("competition_kind") == "ligue" and _dt(r.get("coup_envoi_paris"))
                 and _dt(r["coup_envoi_paris"]) + DUREE_MATCH <= maintenant]  # 30/11 : un match en cours n'a pas encore de page
        if joues:
            d = max(joues, key=lambda r: _dt(r["coup_envoi_paris"]))
            page, ce = _dt(d.get("page_paris")), _dt(d["coup_envoi_paris"])
            if page is None or page < ce:
                res.append({"porte": p, "ecran": f"page du match de ligue {d['fixture_id']}",
                            "quoi": f"exporte la page du match de ligue contre {d['opponent']} ({_date(d['day']):%d/%m})",
                            "age": "absente de la base", "pourquoi": "fiche de ligue : minutes et fatigue du dernier match de ligue joué"})
        for r in officiels:
            vu = _dt(r.get("apercu_paris"))
            age = _age(vu, maintenant)
            if vu is None or age >= 24:
                res.append({"porte": p, "ecran": f"aperçu {r['fixture_id']}",
                            "quoi": f"exporte l'aperçu du match contre {r['opponent']} ({_date(r['day']):%d/%m})",
                            "age": "jamais exporté" if vu is None else f"export de {int(age)} h (capture du {vu:%d/%m %H:%M})",
                            "pourquoi": "fiche de ligue : joueurs adverses du jour"})
    if _a_jouer(donnees, maintenant, ("amical",)):
        trop_vieux("tactique_amical", ROSTER, "fiche d'amical : forme et fatigue (Roster de moins de 72 h)", 72)
    # 30/11 11:59 : Mes enchères retirée (« oublie Mes enchères » — page vide sans enchère ouverte)
    trop_vieux("transferts", MARCHE, f"achat, vente, enchère : prix du Marché de moins de {MARCHE_MAX_H} h", MARCHE_MAX_H)  # 02/12
    trop_vieux("transferts", FINANCES, "police, achat, vente : trésorerie de moins de 24 h", 24)
    trop_vieux("entrainement", ENTRAINEMENT, "entraînement : traitement du dimanche 04:00 non lu", None, dim)
    return res


def portes_fermees(manquants) -> set:
    return {m["porte"] for m in manquants}


def porte_agent(agent, genre=None):
    """Porte dont dépend un agent (None : aucune). La coupe suit la ligue."""
    if agent == "tactique":
        return "tactique_amical" if genre == "amical" else "tactique_ligue"
    if agent in ("transferts", "police"):
        return "transferts"
    if agent in ("entrainement", "rapport_entrainement"):  # 03/12 (1d-ii) : le script remplace l agent
        return "entrainement"
    return None


def raison(manquants, porte) -> str:
    quoi = [f"{m['quoi']} ({m['age']})" for m in manquants if m["porte"] == porte]
    return f"exports périmés ({NOMS.get(porte, porte)}) : " + " ; ".join(quoi)


def etape0(manquants) -> str:
    """Tête du plan quand la porte est fermée : une ligne par export (fusionnée si plusieurs portes le demandent), puis les seuils."""
    lignes, vus = [], {}
    for m in manquants:
        if m["ecran"] in vus:
            vus[m["ecran"]]["pourquoi"].append(m["pourquoi"])
            continue
        vus[m["ecran"]] = dict(m, pourquoi=[m["pourquoi"]])
        lignes.append(vus[m["ecran"]])
    t = ["## Étape 0 : exports à faire avant tout", "",
         "Aucune fiche, aucun achat ni vente, aucun agent qui en dépend tant que ces exports manquent.", "",
         "| Priorité | Catégorie | Action |", "|---|---|---|"]
    t += [f"| 🟥 URGENT | Export | {m['quoi']} — {m['age']} — pourquoi : {' ; '.join(m['pourquoi'])} |" for m in lignes]
    t += ["", "**Seuils de fraîcheur**", ""] + [f"- {n} : {s}" for _, n, s in SEUILS]
    return "\n".join(t) + "\n"


# Consignes de session d'un agent qui dépend d'une porte : retirées quand la porte est fermée.
MOTS_PORTE = {"tactique_ligue": ("agent tactique", "fiche_ligue_basketvibe.py"), "tactique_amical": ("agent tactique", "fiche_amical_basketvibe.py"),
              "transferts": ("agent transferts", "agent police", "dossier.py"), "entrainement": ("agent entraînement", "agent entrainement")}


def filtrer_consignes(consignes, fermees) -> list:
    mots = [m for p in fermees for m in MOTS_PORTE.get(p, ())]
    return [c for c in consignes if not any(m in c.lower() for m in mots)]
