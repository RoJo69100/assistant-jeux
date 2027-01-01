"""Porte de fraîcheur du plan BasketVibe (30/11, consigne de l'utilisateur).

Le passage du 30/11 a lancé deux agents tactiques sur la forme et la fatigue du 27/11, sans Roster ni page du J12.
Avant de lancer un agent ou de proposer un achat ou une vente, chaque export dont il dépend doit être assez récent ;
sinon le plan s'arrête à « Étape 0 : exports à faire avant tout » (chaque export, son âge, pourquoi) : aucune fiche,
aucun achat ni vente, aucun agent qui en dépend.

Seuils (SEUILS, affichés dans le plan) : depuis le 03/12 (moteur unique, étape 2), lus dans la clé `fraicheur` de
docs/attentes/jeux/<jeu>.yaml, chacun avec sa source (porte(jeu, etape)) ; Hockey Nation : perimes, exports_utiles, etape0_porte.
- tactique_ligue : Roster capturé après le dernier dimanche 04:00 et il y a moins de 24 h ; page du dernier match de ligue
  joué présente en base (box par quart OU aperçu d'après-match : contenu « terminé », ou capturé à coup d'envoi + 2 h, 21/12) ; aperçu de l'adversaire de moins de 24 h (seulement si un match de ligue ou de coupe est à jouer
  aujourd'hui ou demain) ;
- tactique_amical : Roster de moins de 72 h (seulement si un amical est à jouer aujourd'hui ou demain, et si amical_auto est vrai : 18/12) ;
- transferts (police, achat, vente) : Marché de moins de 6 h (01/12) et Finances postérieures au dernier dimanche 04:00 (25/12 ; Mes enchères retirée le 30/11) ;
- entrainement : page Entraînement postérieure au dernier dimanche 04:00.

Fonctions pures : `donnees` = {nom de requête: (colonnes, lignes)} lu par aujourdhui.lire_tout (gold.bv_exports_state,
etat_match) ; `maintenant` = heure de Paris sans fuseau.
"""
import datetime as dt
import functools
from pathlib import Path

import amical_auto  # 18/12 : interrupteur de l'amical (module sans autre dépendance)

RACINE = Path(__file__).resolve().parent.parent
JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")


# ---- Seuils lus dans le yaml du jeu (moteur unique, étape 2 du 03/12/2026) -------------------------------------------------------
# Clé `fraicheur` de docs/attentes/jeux/<jeu>.yaml : portes {etape: {nom, texte, exports…}}, chaque seuil avec sa source.

@functools.lru_cache(maxsize=None)
def _yaml(jeu: str, racine=RACINE) -> dict:
    import yaml
    return yaml.safe_load((Path(racine) / "docs" / "attentes" / "jeux" / f"{jeu}.yaml").read_text(encoding="utf-8")) or {}


def config(jeu: str) -> dict:
    """Clé `fraicheur` du yaml du jeu."""
    cfg = _yaml(jeu).get("fraicheur")
    if not cfg or not cfg.get("portes"):
        raise KeyError(f"clé fraicheur.portes absente de docs/attentes/jeux/{jeu}.yaml")
    return cfg


def porte(jeu: str, etape: str) -> dict:
    """Seuils d'une porte (étape) du jeu : {nom, texte, <export>: {max_h, apres_traitement, au_dela, source…}}."""
    return config(jeu)["portes"][etape]


def depasse(age_h, seuil: dict) -> bool:
    """Âge au-delà du seuil : ≥ max_h (BasketVibe) ou > max_h si `au_dela` (Hockey Nation)."""
    return age_h > seuil["max_h"] if seuil.get("au_dela") else age_h >= seuil["max_h"]


def seuil_export(jeu: str, ecran: str) -> dict:
    """16/12 : seuil d'un écran lu dans fraicheur.exports_utiles du yaml (source unique Hockey Nation) ; {} s'il n'y est pas."""
    return next((u for u in config(jeu).get("exports_utiles") or [] if u["ecran"] == ecran), {})


def ecrans_portes(jeu: str) -> set:
    """Écrans cités par une porte du jeu (Hockey Nation : Roster, Lineups PRO)."""
    return {s["ecran"] for p in config(jeu)["portes"].values() for s in p.get("exports") or []}


def perimes(jeu: str, etape: str, etat: list, lisible: bool = True) -> list:
    """[(export, âge, pourquoi)] des exports de la porte trop vieux ou absents ; etat = lignes de la vue des exports du jeu
    {ecran, age_h, dernier_paris} (préfixe d'écran) ; lisible False = vue en échec (délai), jamais « absent ».
    Seuil : celui de l'entrée de la porte, sinon celui de exports_utiles (16/12, source unique Hockey Nation)."""
    out = []
    for s in porte(jeu, etape)["exports"]:
        s = {**seuil_export(jeu, s["ecran"]), **s}
        e = next((v for v in etat if str(v.get("ecran", "")).startswith(s["ecran"])), None)
        if e is None:
            out.append((s["ecran"], "absent de la base" if lisible else "inconnu : état des exports illisible (délai), relance le script",
                        s["pourquoi"]))
        elif depasse(float(e.get("age_h") or 0), s):
            out.append((s["ecran"], f"{e['age_h']} h (relevé du {str(e['dernier_paris'])[:16].replace('T', ' ')})", s["pourquoi"]))
    return out


def avant_parution(releve, regle: dict, maintenant) -> bool:
    """23/12 : l'écran paraît chaque jour à `parution` (heure de Paris) et le relevé est antérieur à la dernière parution."""
    if not maintenant or "parution" not in regle or not releve:
        return False
    parution = dt.datetime.combine(maintenant.date(), dt.time.fromisoformat(regle["parution"]))
    if parution > maintenant:
        parution -= dt.timedelta(days=1)
    return dt.datetime.fromisoformat(str(releve)[:19]) < parution


def exports_utiles(jeu: str, etat: list, a_dit, maintenant=None) -> tuple:
    """([(priorité, action)], [écran]) : exports utiles du jeu au-delà de leur max_h (16/12 : le yaml seul décide, plus la colonne
    statut de la vue ; sans max_h, statut « à refaire »). Écran d'une porte : 🟥 URGENT et jamais exempté par le registre (la base
    fait foi, comme l'Étape 0 du temps 2) ; autre écran : 🟧 IMPORTANT, sauf s'il est déjà dit fait (a_dit(mot), aujourdhui.deja)."""
    actions, a_faire = [], []
    par = {e["ecran"]: e for e in etat}
    portes = ecrans_portes(jeu)
    for u in config(jeu).get("exports_utiles") or []:
        e = next((v for k, v in par.items() if k.startswith(u["ecran"])), None)
        if e is None or u.get("apres_changement") or u.get("demande") is False:  # 26/12 : jamais demandé par le plan  # 23/12 : demandé par le jeu après un changement, jamais à l'âge
            continue
        manque = avant_parution(e.get("dernier_paris"), u, maintenant)  # la base fait foi : le registre n'exempte pas
        if not manque and u["ecran"] not in portes and a_dit(u["mot"]):
            continue
        if manque or (depasse(float(e.get("age_h") or 0), u) if "max_h" in u else "à refaire" in str(e.get("statut", ""))):
            prio = "🟥 URGENT" if u["ecran"] in portes else "🟧 IMPORTANT"
            actions.append((prio, f"Exporte {u['ecran']} (relevé du {str(e['dernier_paris'])[:16].replace('T', ' ')}, {e['age_h']} h)"))
            a_faire.append(u["ecran"])
    ordre = {"🟥 URGENT": 0, "🟧 IMPORTANT": 1}
    rang = sorted(range(len(actions)), key=lambda i: ordre[actions[i][0]])
    return [actions[i] for i in rang], [a_faire[i] for i in rang]


def etape0_porte(jeu: str, etape: str, manquants: list) -> list:
    """Étape 0 au format BasketVibe (Priorité | Catégorie | Action) pour une porte [(export, âge, pourquoi)] : lignes."""
    t = [f"## Étape 0 : exporte {', '.join(m[0] for m in manquants)}", "", "| Priorité | Catégorie | Action |", "|---|---|---|"]
    t += [f"| 🟥 URGENT | Export | exporte {e} — {a} — pourquoi : {p} |" for e, a, p in manquants]
    return t + ["", porte(jeu, etape)["texte"], ""]


_BV = config("basketvibe")
_TRAITEMENT = (JOURS.index(_BV["traitement"]["jour"]), dt.time.fromisoformat(_BV["traitement"]["heure"]))
FENETRE_MATCH = dt.timedelta(days=int(_BV["fenetre_match_jours"]["valeur"]))

ROSTER = "Équipe (aperçu, joueurs)"
DUREE_MATCH = dt.timedelta(hours=_yaml("basketvibe")["etat_jour"]["duree_match_h"])  # page d'un match demandée après coup d'envoi + 2 h
MARCHE = "Marché (enchères)"
ENCHERES = "Mes enchères"
FINANCES = "Finances"
ENTRAINEMENT = "Entraînement"
LIBELLES = {ROSTER: "la page Équipe (Roster : forme, fatigue, effectif)", MARCHE: "le Marché (toutes les pages)",
            ENCHERES: "la page Mes enchères", FINANCES: "la page Finances", ENTRAINEMENT: "la page Entraînement"}

SEUILS = [(k, p["nom"], p["texte"]) for k, p in _BV["portes"].items()]  # 03/12 : basketvibe.yaml fraicheur.portes
NOMS = {k: n for k, n, _ in SEUILS}
_LIGUE, _AMICAL, _TRANSFERTS = _BV["portes"]["tactique_ligue"], _BV["portes"]["tactique_amical"], _BV["portes"]["transferts"]
MARCHE_MAX_H = _TRANSFERTS["marche"]["max_h"]  # 01/12 et 02/12, consigne de l'utilisateur : Marché périmé après 6 h (aujourdhui.MARCHE_FRAIS_H)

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
    jour, heure = _TRAITEMENT  # 03/12 : basketvibe.yaml fraicheur.traitement (dimanche 04:00)
    d = maintenant.date() - dt.timedelta(days=(maintenant.weekday() - jour) % 7)
    t = dt.datetime.combine(d, heure)
    return t if t <= maintenant else t - dt.timedelta(days=7)


def _captures(donnees):
    """{écran: dernière capture}. 04/12 : le Roster est la page Roster DU CLUB (bronze.raw_pages, page_type roster) quand la requête
    `roster_capture` est présente, comme dans le générateur de fiche : la ligne « Équipe (aperçu, joueurs) » de la vue prend aussi
    l'aperçu d'un autre club et rendait le Roster « frais » dans le plan alors que la fiche le refusait."""
    vus = {r["ecran"]: _dt(r.get("dernier_paris")) for r in _rows(donnees, "gold.bv_exports_state")}
    roster = [_dt(r.get("dernier_paris")) for r in _rows(donnees, "roster_capture")]
    if "roster_capture" in donnees and donnees["roster_capture"] != "rejeu":
        vus[ROSTER] = next((x for x in roster if x is not None), None)
    return vus


def _illisibles(donnees) -> set:
    """09/12 : écrans dont la requête de capture a échoué (None) : « lecture impossible », jamais « jamais exporté ». Le 08/12,
    `roster_capture` en erreur (uuid = text) donnait « Roster jamais exporté » alors que l'effectif était capturé."""
    out = {ROSTER} if "roster_capture" in donnees and donnees["roster_capture"] is None else set()
    if "gold.bv_exports_state" in donnees and donnees["gold.bv_exports_state"] is None:
        out |= {ROSTER, MARCHE, FINANCES, ENTRAINEMENT}
    return out


def seuil_h(porte_nom: str, export: str):
    """Seuil en heures d'un export d'une porte (docs/attentes/jeux/basketvibe.yaml, fraicheur.portes) ; None si absent."""
    return (_BV["portes"].get(porte_nom, {}).get(export) or {}).get("max_h")


def seuil_de(manquant):
    """Seuil d'âge en heures de l'export d'un manquant de verifier() (même lecture que lignes_exports) ; None : pas de seuil d'âge."""
    cle = {ROSTER: "roster", MARCHE: "marche", FINANCES: "finances", ENTRAINEMENT: "entrainement"}
    return seuil_h(manquant["porte"], cle.get(manquant["ecran"], "apercu" if str(manquant["ecran"]).startswith("aperçu") else ""))


def lignes_exports(manquants) -> list:
    """Lignes « Exports à faire » du plan court, depuis verifier() (même liste que les portes des fiches) :
    « la page Équipe (Roster …) : export de 39 h (capture du 02/12 23:28), seuil 24 h »."""
    out = []
    for x in manquants:
        h = seuil_de(x)
        out.append(f"{x['quoi'].removeprefix('exporte ')} : {x['age']}" + (f", seuil {h:g} h" if h is not None else ""))
    return out


def _age(vu, maintenant):
    return None if vu is None else (maintenant - vu).total_seconds() / 3600


def roster_frais(donnees, maintenant) -> bool:
    """Roster capturé après le dernier dimanche 04:00 et il y a moins de 24 h (seuil de la fiche de ligue ; sert aussi à la fatigue)."""
    vu = _captures(donnees).get(ROSTER)
    return vu is not None and vu > dernier_dimanche_4h(maintenant) and _age(vu, maintenant) < _LIGUE["roster"]["max_h"]


def _a_jouer(donnees, maintenant, genres):
    jour = maintenant.date()
    return [r for r in _rows(donnees, "etat_match") if r.get("competition_kind") in genres and not r.get("played")
            and _date(r.get("day")) is not None and jour <= _date(r["day"]) <= jour + FENETRE_MATCH]


def verifier(donnees, maintenant) -> list:
    """Exports trop vieux, absents ou manquants : [{porte, ecran, quoi, age, pourquoi}] ; vide = la porte est ouverte."""
    vus, res = _captures(donnees), []
    illisibles = _illisibles(donnees)  # 30/11 : lecture en échec, pas « jamais » ; 09/12 : aussi roster_capture

    def trop_vieux(porte, ecran, pourquoi, max_h=None, apres=None):
        vu = vus.get(ecran)
        age = _age(vu, maintenant)
        if vu is None or (max_h is not None and age >= max_h) or (apres is not None and vu <= apres):
            quand = ("lecture impossible (base indisponible), relance le plan" if ecran in illisibles and vu is None else
                     "jamais exporté" if vu is None else f"export de {int(age)} h (capture du {vu:%d/%m %H:%M})")
            res.append({"porte": porte, "ecran": ecran, "quoi": f"exporte {LIBELLES.get(ecran, ecran)}", "pourquoi": pourquoi,
                        "age": quand})

    dim = dernier_dimanche_4h(maintenant)
    officiels = _a_jouer(donnees, maintenant, ("ligue", "coupe"))
    if officiels:
        p = "tactique_ligue"
        r_l = _LIGUE["roster"]
        trop_vieux(p, ROSTER, f"fiche de ligue : forme et fatigue du jour (Roster après le dimanche 04:00 et de moins de {r_l['max_h']} h)",
                   r_l["max_h"], dim if r_l.get("apres_traitement") else None)
        # 09/12 : un match joué (played) compte même sans heure de coup d'envoi en base (BC KIT du 07/12 était ignoré et la
        # porte demandait la page de Naked Spartans du 05/12) ; 30/11 : un match en cours n'a pas encore de page
        joues = [r for r in _rows(donnees, "etat_match") if r.get("competition_kind") == "ligue" and (
                 r.get("played") or (_dt(r.get("coup_envoi_paris")) and _dt(r["coup_envoi_paris"]) + DUREE_MATCH <= maintenant))]
        if joues:
            d = max(joues, key=lambda r: (_date(r["day"]), _dt(r.get("coup_envoi_paris")) or dt.datetime.min))
            page, ce, apercu = _dt(d.get("page_paris")), _dt(d.get("coup_envoi_paris")), _dt(d.get("apercu_paris"))
            # 21/12 (utilisateur) : box par quart (period-box) OU aperçu d'après-match ; le site ne sert plus period-box depuis le
            # 16/12. Aperçu d'après-match = contenu « match terminé » (kind = finished, apercu_fini_paris, quelle que soit l'heure de
            # capture) OU capturé à coup d'envoi + DUREE_MATCH ou après. Pour cette porte seulement : rapports de match, analyste et
            # pages manquantes (plan_court, passage_quotidien, etat_jour, gold.bv_etat_match.page_paris) exigent toujours period-box.
            box_ok = page is not None and (ce is None or page >= ce)
            apercu_ok = _dt(d.get("apercu_fini_paris")) is not None or (
                apercu is not None and ce is not None and apercu >= ce + DUREE_MATCH)
            if not (box_ok or apercu_ok):
                res.append({"porte": p, "ecran": f"page du match de ligue {d['fixture_id']}",
                            "quoi": f"exporte la page du match de ligue contre {d['opponent']} ({_date(d['day']):%d/%m})",
                            "age": "absente de la base", "pourquoi": "fiche de ligue : minutes et fatigue du dernier match de ligue joué"})
        for r in officiels:
            vu = _dt(r.get("apercu_paris"))
            age = _age(vu, maintenant)
            veille = dt.datetime.combine(_date(r["day"]) - dt.timedelta(days=1), dt.time.min)
            if vu is None or not _LIGUE["apercu"].get("une_fois") and (vu < veille if _LIGUE["apercu"].get("depuis_veille") else depasse(age, _LIGUE["apercu"])):  # 30/12 : pris la veille = bon
                res.append({"porte": p, "ecran": f"aperçu {r['fixture_id']}",
                            "quoi": f"exporte l'aperçu du match contre {r['opponent']} ({_date(r['day']):%d/%m})",
                            "age": "jamais exporté" if vu is None else f"export de {int(age)} h (capture du {vu:%d/%m %H:%M})",
                            "pourquoi": "fiche de ligue : joueurs adverses du jour"})
    if amical_auto.actif() and _a_jouer(donnees, maintenant, ("amical",)):  # 18/12 (étape 2) : sans fiche d'amical automatique, aucun Roster à exiger
        h = _AMICAL["roster"]["max_h"]
        trop_vieux("tactique_amical", ROSTER, f"fiche d'amical : forme et fatigue (Roster de moins de {h} h)", h)
    # 30/11 11:59 : Mes enchères retirée (« oublie Mes enchères » — page vide sans enchère ouverte)
    trop_vieux("transferts", MARCHE, f"achat, vente, enchère : prix du Marché de moins de {MARCHE_MAX_H} h", MARCHE_MAX_H)  # 02/12
    f = _TRANSFERTS["finances"]  # 25/12 : une fois par semaine, après le traitement du dimanche
    trop_vieux("transferts", FINANCES, "police, achat, vente : trésorerie relevée depuis le dimanche 04:00", f.get("max_h"),
               dernier_dimanche_4h(maintenant) if f.get("apres_traitement") else None)
    e = _BV["portes"]["entrainement"]["entrainement"]
    trop_vieux("entrainement", ENTRAINEMENT, "entraînement : traitement du dimanche 04:00 non lu", e.get("max_h"),
               dim if e.get("apres_traitement") else None)
    return res


# ---- Exports à refaire avant le prochain passage (18/12, étape 1 du plan : fermer la boucle des exports) ---------------------------
# Le passage demande « exporte le Marché » après son heure, mais veut un Marché de moins de 6 h au passage SUIVANT : sans cette ligne,
# un plan suivi à la lettre laissait la ligne Transferts « non évalué » (Marché de 30 h puis 49 h, 17 et 18/12).
PASSAGES = RACINE / "docs" / "attentes" / "passages.yaml"  # heure du passage actif et demande_avant_min : source unique
EXPORTS_PROCHAIN_PASSAGE_MAX = 4  # exports listés par le plan court (docs/regles.yaml) ; le plan détaillé les liste tous (max_exports=None)
JOURS_RECHERCHE_PASSAGE = 8  # aujourd'hui + 7 jours : un passage hebdomadaire est toujours trouvé
_ORDRE_PROCHAIN_PASSAGE = (MARCHE, FINANCES, ROSTER, "aperçu", ENTRAINEMENT)


class ExportsIllisibles(RuntimeError):
    """La lecture des exports a échoué : la liste des exports à refaire ne peut pas être calculée."""


def prochain_passage(maintenant, chemin=None) -> tuple:
    """(instant du prochain passage actif, demande_avant_min) lus dans docs/attentes/passages.yaml (heure de Paris, sans fuseau).
    Premier passage dont l'heure LIMITE (heure − demande_avant_min) est encore dans le futur : un plan écrit à 10:20 (limite 10:10) vise
    demain, pas un 10:10 déjà passé ; à la minute de la limite exacte : demain aussi."""
    import yaml
    conf = yaml.safe_load(Path(chemin or PASSAGES).read_text(encoding="utf-8")) or {}
    demande = dt.timedelta(minutes=int(conf["demande_avant_min"]))
    candidats = []
    for p in conf["passages"]:
        if not p.get("actif"):
            continue
        heure = dt.time.fromisoformat(str(p["heure"]))
        for k in range(JOURS_RECHERCHE_PASSAGE):
            jour = maintenant.date() + dt.timedelta(days=k)
            instant = dt.datetime.combine(jour, heure)
            if instant - demande > maintenant and (p["jours"] == "tous" or JOURS[jour.weekday()] in p["jours"]):
                candidats.append(instant)
                break
    if not candidats:
        raise LookupError("aucun passage actif dans passages.yaml")
    return min(candidats), int(conf["demande_avant_min"])


def passage_liste_seule(chemin=None) -> bool:
    """28/12 (utilisateur) : le passage actif de docs/attentes/passages.yaml donne seulement la liste des exports (`liste_seule`) ; le plan
    sort quand l'utilisateur répond « fait », à n'importe quelle heure."""
    import yaml
    conf = yaml.safe_load(Path(chemin or PASSAGES).read_text(encoding="utf-8")) or {}
    return any(p.get("actif") and p.get("liste_seule") for p in conf.get("passages") or [])


def _jour_mot(jour, aujourdhui) -> str:
    """« aujourd'hui », « demain » ou « le 21/12 » : jamais une date nue quand c'est aujourd'hui ou demain."""
    ecart = (jour - aujourdhui).days
    return "aujourd'hui" if ecart == 0 else "demain" if ecart == 1 else f"le {jour:%d/%m}"


def _plan_mot(jour, aujourdhui) -> str:
    """« d'aujourd'hui », « de demain » ou « du 21/12 » : le jour du plan visé, pour « plan … »."""
    ecart = (jour - aujourdhui).days
    return "d'aujourd'hui" if ecart == 0 else "de demain" if ecart == 1 else f"du {jour:%d/%m}"


def _fenetre(debut, avant, aujourdhui) -> str:
    """Quand exporter : « avant demain 10:10 » (déjà utile) ou « demain entre 04:40 et 10:10 » (avant 04:40 l'export serait périmé)."""
    if debut is None:
        return f"avant {_jour_mot(avant.date(), aujourdhui)} {avant:%H:%M}"
    if debut.date() == avant.date():
        return f"{_jour_mot(avant.date(), aujourdhui)} entre {debut:%H:%M} et {avant:%H:%M}"
    return f"entre {_jour_mot(debut.date(), aujourdhui)} {debut:%H:%M} et {_jour_mot(avant.date(), aujourdhui)} {avant:%H:%M}"


def ligne_exports_prochain_passage(donnees, maintenant, chemin=None, max_exports=EXPORTS_PROCHAIN_PASSAGE_MAX) -> str:
    """« À exporter pour le plan de demain (10:40) : demain entre 04:40 et 10:10 : le Marché … ; avant demain 10:10 : la page Finances … » :
    les exports dont la porte de fraîcheur serait fermée à l'instant du prochain passage s'ils ne sont pas refaits, au plus `max_exports`,
    dans l'ordre Marché, Finances, Roster, aperçus de match, Entraînement. Une seule fonction pour le plan court et le plan détaillé.
    Le calcul est verifier(donnees, instant du passage) : aucun seuil recopié. Seules les portes qui dépendent de l'âge d'un export
    ou du dernier dimanche 04:00 comptent ; « page du dernier match de ligue absente » est écartée : l'état de ces matchs au prochain
    passage n'est pas connu aujourd'hui. Heure utile d'un export : instant du passage − seuil d'âge de sa porte (seuil_de) ; si elle est
    postérieure à maintenant, l'export est « entre » cette heure et l'heure limite de la demande (un Marché exporté plus tôt serait
    périmé au passage), sinon « avant » l'heure limite ; sans seuil d'âge (Entraînement, dimanche 04:00) : « avant ».
    Heure d'été : le passage est calculé en heure locale sans fuseau ; la tâche est en heure de Paris depuis le 22/12 ; seul le calcul fait la
    nuit du changement d'heure peut se tromper d'une heure. Jamais de silence : une erreur donne « calcul impossible (<type>) » et le plan est écrit quand même.
    Au-delà de `max_exports` la ligne se termine par « (+N autre(s) : voir le plan détaillé) » ; None : tous les exports, sans « + » ;
    0 ou moins : ValueError (jamais une ligne vide)."""
    if max_exports is not None and max_exports < 1:
        raise ValueError(f"max_exports doit valoir au moins 1 (ou None pour tous les exports) : {max_exports}")
    try:
        instant, demande_avant_min = prochain_passage(maintenant, chemin)
        avant = instant - dt.timedelta(minutes=demande_avant_min)
        aujourdhui = maintenant.date()
        if passage_liste_seule(chemin):  # 28/12 : aucune fenêtre horaire, le plan sort à « fait » ; la liste donne les exports, le Marché y est toujours
            seuil = porte("basketvibe", "transferts")["marche"]["max_h"]
            return (f"À exporter pour le plan {_plan_mot(instant.date(), aujourdhui)} : la liste des exports de {instant:%H:%M} te les donne ; "
                    f"le Marché (toutes les pages) se refait juste avant ton « fait » (périmé après {seuil:g} h, vérifié à ton « fait »).")
        if not donnees:
            raise ExportsIllisibles("aucune donnée lue")
        if "gold.bv_exports_state" not in donnees:  # clé absente (≠ None) : sans elle tout export serait « jamais fait »
            raise ExportsIllisibles("vue des exports absente des données")
        manquants = verifier(donnees, instant)
        if any(str(m["age"]).startswith("lecture impossible") for m in manquants):
            raise ExportsIllisibles("vue des exports illisible")
        rang = lambda m: next((i for i, e in enumerate(_ORDRE_PROCHAIN_PASSAGE) if str(m["ecran"]).startswith(e)), None)  # noqa: E731
        vus, retenus = set(), []
        for m in sorted((m for m in manquants if rang(m) is not None), key=rang):
            if m["ecran"] not in vus:
                vus.add(m["ecran"])
                seuil = seuil_de(m)
                debut = instant - dt.timedelta(hours=seuil) if seuil is not None else None
                retenus.append((m["quoi"].removeprefix("exporte "), _fenetre(debut if debut and debut > maintenant else None, avant, aujourdhui)))
        if not retenus:
            return (f"Aucun export à refaire avant {_jour_mot(avant.date(), aujourdhui)} {avant:%H:%M} "
                    f"(plan {_plan_mot(instant.date(), aujourdhui)} {instant:%H:%M}).")
        groupes = {}
        for texte, fenetre in retenus[:max_exports]:
            groupes.setdefault(fenetre, []).append(texte)
        reste = 0 if max_exports is None else max(0, len(retenus) - max_exports)
        suite = f" (+{reste} autre(s) : voir le plan détaillé)" if reste else ""
        corps = " ; ".join(f"{fenetre} : " + " ; ".join(textes) for fenetre, textes in groupes.items())
        return f"À exporter pour le plan {_plan_mot(instant.date(), aujourdhui)} ({instant:%H:%M}) : {corps}{suite}"
    except Exception as x:  # noqa: BLE001 - jamais de silence : la ligne dit que le calcul a échoué
        return f"Exports à refaire pour le prochain passage : calcul impossible ({type(x).__name__}) — voir « Exports à faire » plus haut."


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
    t += ["", "**Seuils de fraîcheur**", ""] + [f"- {n} : {s}" for k, n, s in SEUILS if k != "tactique_amical" or amical_auto.actif()]  # 18/12 : pas de seuil d'amical sans fiche d'amical
    return "\n".join(t) + "\n"


# Consignes de session d'un agent qui dépend d'une porte : retirées quand la porte est fermée.
MOTS_PORTE = {"tactique_ligue": ("agent tactique", "fiche_ligue_basketvibe.py"), "tactique_amical": ("agent tactique", "fiche_amical_basketvibe.py"),
              "transferts": ("agent transferts", "agent police", "dossier.py"), "entrainement": ("agent entraînement", "agent entrainement")}


def filtrer_consignes(consignes, fermees) -> list:
    mots = [m for p in fermees for m in MOTS_PORTE.get(p, ())]
    return [c for c in consignes if not any(m in c.lower() for m in mots)]
