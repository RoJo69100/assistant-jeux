"""État calculé par événement (P2 du plan v4 du 13/11) : le « que faire » sort de l'état de CHAQUE événement, chaque jour.

Événements : matchs (ligue, coupe, amical), rapport d'académie, traitement d'entraînement, fins d'enchères. Leurs types et
leurs états viennent de la config du jeu (docs/attentes/jeux/<jeu>.yaml, section `etat_jour`) ; ce module n'écrit aucun nom
de joueur, de match ou d'adversaire : chaque consigne est un gabarit par état, rempli avec les champs de l'événement.

Chaque événement des 48 h, et chaque match joué non analysé, reçoit exactement UNE ligne : la prochaine transition manquante
(échéance, consigne exacte, âge des données). Fonctions pures ; la lecture de la base est isolée dans `lire_evenements`.
"""
import datetime as dt
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))  # python -I n'ajoute pas le dossier du script
import config_yaml  # noqa: E402
import heure_paris  # noqa: E402  (28/12 : date de Paris, jamais celle du shell)
import amical_auto  # noqa: E402  (18/12 : interrupteur de l'amical)
import fraicheur  # noqa: E402  (30/11 : porte de fraîcheur)
import prospective  # noqa: E402  (21/12 : jeunes de l'académie et du marché)
RACINE = ICI.parent
CONFIG = RACINE / "docs" / "attentes" / "jeux"


def charger_config(jeu: str = "basketvibe", chemin=None) -> dict:
    """Section `etat_jour` de docs/attentes/jeux/<jeu>.yaml."""
    import yaml
    texte = Path(chemin or CONFIG / f"{jeu}.yaml").read_text(encoding="utf-8")
    return yaml.safe_load(texte)["etat_jour"]


LIEN_FICHE = "https://github.com/RoJo69100/assistant-jeux/blob/main/"  # 25/11 : toujours main (liens.MAIN), jamais la branche de travail


def lien_fiche(fichier) -> str:
    """« chemin — lien » d'une fiche (`briefs/<nom>` relatif à outputs/basketvibe, ou nom seul) : toute action « selon la fiche » ou
    « corrige la fiche » le cite (17/11)."""
    chemin = f"outputs/basketvibe/briefs/{Path(str(fichier)).name}"
    return f"[{chemin}]({LIEN_FICHE}{chemin})"  # 25/11 : lien markdown complet sur main (liens.md)


def _avec_fiche(texte, fiche) -> str:
    return f"{texte} ({lien_fiche(fiche['fichier'])})" if fiche and fiche.get("fichier") else texte


def _jj(d) -> str:
    return f"{d:%d/%m}" if d else "date inconnue"


def _hh(t) -> str:
    return f"{t:%H:%M}" if t else "heure inconnue"


# ---- Matchs : un prédicat « état atteint » et un gabarit « prochaine transition » par état ------------------------------
# Gabarit : (échéance, consigne, action). Une ligne sans action est une attente (rien à faire avant l'échéance).

def _match_ok(ev, etat, maintenant, cfg) -> bool:
    if etat == "calendrier":
        return ev.get("jour") is not None
    if etat == "apercu":
        return ev.get("apercu_at") is not None and ev.get("adv_connus") is not False  # phase A : joueurs adverses vus (preset fait)
    if etat == "fiche":
        return bool(ev.get("fiche")) and ev["fiche"].get("ok", True) and not ev["fiche"].get("defauts") \
            and not ev["fiche"].get("perimee")  # 16/12 (point 1) : fiche périmée (fiche_perimee.perimee) = à régénérer
    if etat == "ecran":
        return bool(ev.get("ecran")) and ev["ecran"].get("sauvegarde") is True and not ev["ecran"].get("defauts")
    if etat == "verrou":
        return ev.get("verrou") is not None and maintenant >= ev["verrou"]
    if etat == "joue":
        return bool(ev.get("joue")) and ev.get("page_at") is not None
    if etat == "analyse":
        return ev.get("resultat") not in cfg["matchs"][ev["genre"]].get("analyse_si", []) or bool(ev.get("analyse"))
    if etat == "juge":
        return not ev.get("juge_requis") or bool(ev.get("juge"))
    raise ValueError(f"état de match inconnu : {etat}")


def _match_gabarit(ev, etat, maintenant, cfg):
    libelle = cfg["matchs"][ev["genre"]].get("libelle", f"match de {ev['genre']}")
    quoi = f"{libelle} contre {ev['adversaire']} ({_jj(ev.get('jour'))})"
    if etat == "calendrier":
        return None, f"ouvre la page des matchs : le {quoi} n'a pas de date en base", True
    if etat == "apercu":
        etape = f"fais le preset de l'adversaire (pour voir ses joueurs) puis exporte l'aperçu du {quoi}"  # aucun nom de preset en dur
        if ev.get("apercu_at") is not None and ev.get("adv_connus") is False:
            return ev.get("verrou"), f"preset de l'adversaire à faire : ses joueurs ne sont pas connus ; {etape}", True
        return ev.get("verrou"), etape, True
    if etat == "fiche":
        defauts = (ev.get("fiche") or {}).get("defauts")
        if (ev.get("fiche") or {}).get("perimee"):  # 16/12 (point 1) : régénérée à la même place (corrige aussi ses défauts)
            return ev.get("verrou"), (f"fiche du {quoi} périmée ({ev['fiche']['perimee']}) : régénère-la à la même place : "
                                      f"{_commande_ev(ev)} --sortie outputs/basketvibe/{ev['fiche']['fichier']}"), True
        if defauts:
            return ev.get("verrou"), _avec_fiche(f"corrige la fiche du {quoi} : " + " ; ".join(d["correction"] for d in defauts), ev.get("fiche")), True
        return ev.get("verrou"), f"génère la fiche du {quoi} : {_commande_ev(ev)}", True
    if etat == "ecran":
        defauts = (ev.get("ecran") or {}).get("defauts")
        if defauts:
            return ev.get("verrou"), _avec_fiche(f"corrige l'écran du {quoi} puis sauvegarde : " + " ; ".join(d["correction"] for d in defauts), ev.get("fiche")), True
        if not (ev.get("fiche") or {}).get("fichier"):
            return ev.get("verrou"), f"saisis et sauvegarde l'écran du {quoi} : fiche introuvable dans briefs/ ({_commande_ev(ev)})", True
        if cfg["matchs"][ev["genre"]].get("export_ecran_avant_verrou"):  # 24/11 : sans export de la page, la saisie n'est jamais contrôlée
            return ev.get("verrou"), _avec_fiche(
                f"saisis et sauvegarde l'écran du {quoi} selon la fiche, puis exporte la page du match sauvegardé avant le verrou "
                f"{_hh(ev.get('verrou'))} (sans export, la saisie n'est pas contrôlée)", ev["fiche"]), True
        return ev.get("verrou"), _avec_fiche(f"saisis et sauvegarde l'écran du {quoi} selon la fiche", ev["fiche"]), True
    if etat == "verrou":
        return ev.get("verrou"), f"rien avant le verrou {_hh(ev.get('verrou'))} : écran du {quoi} sauvegardé", False
    if etat == "joue":
        fini = ev.get("coup_envoi") is not None and maintenant >= ev["coup_envoi"] + dt.timedelta(hours=cfg.get("duree_match_h", 2))
        if not ev.get("joue") and not fini:
            return ev.get("coup_envoi"),f"rien avant la fin du {quoi} (coup d'envoi {_hh(ev.get('coup_envoi'))})", False
        if ev["genre"] == "amical" and not amical_auto.actif():  # 18/12 (étape 2, G5) : rien ne lit la page d'un amical, aucun export demandé
            return None, f"page du {quoi} : facultative, aucun export demandé", False
        return None, f"exporte la page du {quoi}", True
    if etat == "analyse":
        return None, f"lance l'agent analyste : défaite, {quoi}", True
    if etat == "juge":
        return None, f"juge les décisions à mesurer après le {quoi} : python -I pipelines/evaluer_decisions.py", True
    raise ValueError(f"état de match inconnu : {etat}")


# ---- Événements hors match ----------------------------------------------------------------------------------------------

def _autre_ok(ev, etat, maintenant, cfg) -> bool:
    t = ev["type"]
    if t in ("academie", "entrainement") and etat in ("rapport_attendu", "traitement_attendu"):
        return maintenant >= ev["quand"]
    if t == "academie" and etat == "rapport_exporte":
        return ev.get("rapport_at") is not None and ev["rapport_at"] >= ev["quand"]
    if t == "academie" and etat == "teste":  # 18/11 : plus aucun prospect au verdict « tester » (tests lus sur la dernière capture)
        return ev.get("tests") == 0
    if t == "academie" and etat == "decide":
        return bool(ev.get("decide"))
    if t == "entrainement" and etat == "page_exportee":
        return ev.get("page_at") is not None and ev["page_at"] >= ev["quand"]
    if t == "entrainement" and etat == "saisi":
        return bool(ev.get("saisi"))
    if t == "enchere" and etat == "police":
        return not ev.get("gros") or bool(ev.get("police"))
    if t == "enchere" and etat == "fin":
        return ev.get("fin") is not None and maintenant >= ev["fin"]
    if t == "enchere" and etat == "resultat":
        return bool(ev.get("resultat"))
    raise ValueError(f"état inconnu : {t} / {etat}")


def aligner_avis(avis: str, verdicts: list) -> str:
    """09/12 (utilisateur) : l'avis de l'agent académie (segments « Nom ; … » séparés par « | ») est antérieur aux tests ; un
    prospect testé (capture ou test déclaré au registre, _tests_academie) remplace son segment par « Nom (poste) ; test X ; verdict »
    (Aubert : « inconnu ; … TESTER » du 03/12 alors que son test Decent du 04/12 était déclaré)."""
    out = []
    for seg in avis.split(" | "):
        v = next((x for x in verdicts if x.get("nom") and (seg.startswith(x["nom"]) or seg.startswith(str(x["nom"]).split()[-1]))), None)
        out.append(f"{v['nom']} ({v['poste']}) ; test {v['potentiel']} ; {v['verdict']}" if v and v.get("potentiel") else seg)
    return " | ".join(out)


def _autre_gabarit(ev, etat, maintenant, cfg):
    t = ev["type"]
    if etat == "rapport_attendu":
        return ev["quand"], f"rien avant le rapport du scout ({_jj(ev['quand'])} {_hh(ev['quand'])})", False
    if etat == "rapport_exporte":
        return None, f"exporte la page Académie (rapport du {_jj(ev['quand'])})", True
    if etat == "teste":
        n = ev.get("tests")
        if n:  # 17/11 : tests attendus chiffrés (verdict « tester » de aujourdhui.verdict_prospect, coût de la config)
            cout = f"{n * cfg['evenements']['academie']['cout_test']:,}".replace(",", " ")
            base_l = f"décision attendue : tester {n} prospect{'s' if n > 1 else ''} ({cout}), rapport du {_jj(ev['quand'])}"
            f = ev.get("fiche") or {}  # 22/11 : après l'agent académie, la ligne reprend son verdict prospect par prospect
            f = dict(f, verdict=aligner_avis(f["verdict"], ev.get("verdicts") or [])) if f.get("verdict") else f
            return None, _avec_fiche(base_l + (f" — {f['verdict']}" if f.get("verdict") else ""), f), True
        return None, f"décide pour chaque prospect du rapport du {_jj(ev['quand'])} : tester, signer ou ignorer", True
    if etat == "decide":
        v = ev.get("verdicts") or []
        if v:  # 18/11 : tests lus, verdict de la règle de signature de l'utilisateur (17/11)
            signer = [x["nom"] for x in v if x["verdict"] == "signer"]
            quoi = f"signe {', '.join(signer)}" if signer else "aucun prospect à signer"
            return None, (f"testé (capture du {_jj(ev.get('capture'))}), rapport du {_jj(ev['quand'])} : "
                          + " ; ".join(f"{x['nom']} ({x['poste']}, {x['potentiel']}) : {x['verdict']}" for x in v) + f" — {quoi}"
                          + " (règle de l'utilisateur du 26/11)"), True
        return None, f"décide pour chaque prospect du rapport du {_jj(ev['quand'])} : tester, signer ou ignorer", True
    if etat == "traitement_attendu":
        return ev["quand"], f"rien avant le traitement de l'entraînement ({_jj(ev['quand'])} {_hh(ev['quand'])})", False
    if etat == "page_exportee":
        return None, f"exporte la page Entraînement (traitement du {_jj(ev['quand'])})", True
    if etat == "saisi":
        if not (ev.get("fiche") or {}).get("fichier"):
            return None, "saisis et sauvegarde l'entraînement de la semaine : aucune fiche d'entraînement de la semaine dans briefs/ (agent entrainement)", True
        v = ev["fiche"].get("verdict")  # 22/11 : après l'agent, la ligne reprend son verdict
        if v and "rien à ressaisir" in v.lower():  # 30/11 : réglages déjà en place, ce n'est plus une action
            return None, _avec_fiche("entraînement de la semaine : rien à ressaisir, réglages identiques à la fiche", ev["fiche"]), False
        return None, _avec_fiche(f"saisis et sauvegarde l'entraînement de la semaine : {v}" if v
                                 else "saisis et sauvegarde l'entraînement de la semaine selon la fiche", ev["fiche"]), True
    if t == "enchere" and etat == "police":
        return ev.get("fin"), f"police d'abord pour l'enchère sur {ev['nom']} : python pipelines/dossier.py basketvibe achat", True
    if t == "enchere" and etat == "fin":
        if ev.get("max") and ev.get("fiche"):  # 30/11 : décision du brief Transferts du jour, l'enchère reste à poser
            return ev.get("fin"), _avec_fiche(f"pose l'enchère maximale {_m(float(ev['max']))} sur {ev['nom']} si ce n'est pas fait "
                                              f"(fin {_jj(ev.get('fin'))} {_hh(ev.get('fin'))})", ev["fiche"]), True
        return ev.get("fin"), f"rien avant la fin de l'enchère sur {ev['nom']} ({_jj(ev.get('fin'))} {_hh(ev.get('fin'))})", False
    if t == "enchere" and etat == "resultat":
        return None, f"lis le résultat de l'enchère sur {ev['nom']} : ouvre Mes enchères", True
    raise ValueError(f"état inconnu : {t} / {etat}")


def _nom(ev) -> str:
    t = ev["type"]
    if t == "match":
        return f"{ev['genre']} contre {ev['adversaire']}, {_jj(ev.get('jour'))}"
    if t == "academie":
        return f"rapport d'académie du {_jj(ev['quand'])}"
    if t == "entrainement":
        return f"traitement de l'entraînement du {_jj(ev['quand'])}"
    return f"enchère sur {ev['nom']}"


def etats_de(ev, cfg) -> list:
    return cfg["matchs"][ev["genre"]]["etats"] if ev["type"] == "match" else cfg["evenements"][ev["type"]]["etats"]


def etat_evenement(ev, cfg, maintenant) -> dict:
    """UNE ligne : dernier état atteint, prochaine transition manquante (None = tout est fait), échéance, consigne, âge des
    données (h), priorité (1-3, dégradée d'un cran si la donnée a plus de `donnee_perimee_h`), action (faux = attente).
    Match dont le verrou est passé : les états d'avant le verrou non atteints sont « ratés » et ne bloquent plus la suite."""
    etats = etats_de(ev, cfg)
    ok = _match_ok if ev["type"] == "match" else _autre_ok
    gabarit = _match_gabarit if ev["type"] == "match" else _autre_gabarit
    verrou_passe = ev["type"] == "match" and "verrou" in etats and ok(ev, "verrou", maintenant, cfg)
    atteint, prochain, rates = None, None, []
    for e in etats:
        if ok(ev, e, maintenant, cfg):
            atteint = e
            continue
        if verrou_passe and etats.index(e) < etats.index("verrou"):
            rates.append(e)
            continue
        prochain = e
        break
    echeance, consigne, action = gabarit(ev, prochain, maintenant, cfg) if prochain else (None, "rien à faire", False)
    if ev["type"] == "match" and ev["genre"] == "amical" and prochain == "fiche" and not amical_auto.actif():
        # 18/12 (étape 2) : la fiche d'un amical n'est plus une action (ni agent à lancer, ni rangée du plan, ni consigne de session) ;
        # elle se génère sur demande. Source unique : agents_a_lancer et le plan lisent `action`.
        echeance, consigne, action = None, "rien à faire (fiche d'amical sur demande)", False
    age = round((maintenant - ev["maj_at"]).total_seconds() / 3600, 1) if ev.get("maj_at") else None
    prio = 3 if not action else 1 if echeance is not None and echeance - maintenant <= dt.timedelta(hours=cfg["urgent_h"]) else 2
    if age is not None and age > cfg["donnee_perimee_h"]:
        prio = min(3, prio + 1)
    if ev["type"] == "match" and prochain == "joue" and action:  # 19/11 : export de la page d'un match joué
        if ev["genre"] == "ligue":  # 🟧 au minimum, 🟥 plus de 24 h après le match
            ce = ev.get("coup_envoi")
            prio = 1 if ce is not None and maintenant - ce > dt.timedelta(hours=24 + cfg.get("duree_match_h", 2)) else min(prio, 2)
        elif ev["genre"] == "amical":  # sous l'export d'un match de ligue
            prio = 3
    defauts = [] if ev["type"] != "match" else (ev.get("fiche") or {}).get("defauts", []) + (ev.get("ecran") or {}).get("defauts", [])
    if ev["type"] == "match" and ev["genre"] == "amical" and action and not defauts:  # 24/11 : 🟥 = ligue, coupe ou erreur réelle
        prio = max(prio, 2)
    if ev["type"] == "match" and prochain == "ecran" and action and cfg["matchs"][ev["genre"]].get("export_ecran_avant_verrou"):
        prio = 1  # 24/11 : ligue et coupe, après la fiche : saisie puis export de la page avant le verrou, jamais dégradée
    return {"id": ev.get("id"), "type": ev["type"], "evenement": _nom(ev), "etat": atteint, "prochain": prochain, "rates": rates,
            "echeance": echeance, "consigne": consigne, "age_h": age, "priorite": prio, "action": action, "defauts": defauts,
            "infos": [] if ev["type"] != "match" else (ev.get("fiche") or {}).get("infos", []),
            "genre": ev.get("genre"), "fiche": (ev.get("fiche") or {}).get("fichier"), "cle": _cle_fichier(ev), "titre": _titre(ev), "test": ev.get("test"),
            # 16/12 (point 1) : fiche périmée (raison), contrôle en échec (erreur), effectif écrit dans la fiche (en-tête « refaite »)
            "perimee": (ev.get("fiche") or {}).get("perimee"), "perimee_erreur": (ev.get("fiche") or {}).get("perimee_erreur"),
            "effectif_fiche": (ev.get("fiche") or {}).get("effectif"),
            "arrivee": ev.get("maj_at") or ev.get("rapport_at") or ev.get("page_at")}  # 22/11 : arrivée du prérequis (passage de relance)


def test_attendu(experiences, r, joues=()):
    """(expérience, niveau, déjà saisi) de aujourdhui.test_en_cours pour l'amical `r` (ligne de gold.bv_etat_match) ; None sans
    expérience. Lu par texte_test_fiche et par le contrôle « fiche périmée » (d) (16/12)."""
    import aujourdhui as auj
    return auj.test_en_cours(experiences, {"match": r["opponent"], "date": _date(r["day"])}, joues) if experiences else None


def fiche_perimee(fiche, r, rows_match, donnees, S, maintenant, ev, base, cfg) -> None:
    """16/12 (point 1) : pose fiche["perimee"] (raison ou None) par fiche_perimee.perimee, seule règle ; une exception laisse la
    fiche non périmée (ancien comportement) et pose fiche["perimee_erreur"], écrite en rouge par passage_quotidien.a_saisir."""
    import fiche_perimee as fp
    try:
        texte = (Path(base) / fiche["fichier"]).read_text(encoding="utf-8")
        cap = None
        if donnees.get("roster_capture") not in (None, "rejeu"):
            cap = max((_dt(x.get("dernier_paris")) for x in _rows(donnees, "roster_capture") if x.get("dernier_paris")), default=None)
        matchs = [{"genre": x["competition_kind"], "adversaire": x["opponent"], "coup_envoi": _dt(x["coup_envoi_paris"]),
                   "joue": bool(x["played"])} for x in rows_match if x["fixture_id"] != r["fixture_id"]]
        attendu = fp.INCONNU
        if ev["genre"] == "amical" and S.get("experiences"):
            t = test_attendu(S["experiences"], r, _rows(donnees, "amical_reglage"))
            attendu = (t[0]["id"], t[1]) if t else None
        e = fp.entete(texte)
        fiche["effectif"] = e["effectif_txt"] if e else None
        fiche["perimee"] = fp.perimee(texte, ev["genre"], maintenant, ev.get("verrou"), roster_capture=cap, matchs=matchs,
                                      apercu_base=ev.get("apercu_at"), test_attendu=attendu,
                                      adversaires=any(str(x.get("fixture_id")) == str(r["fixture_id"])
                                                      for x in _rows(donnees, "adversaires_connus")),
                                      duree=dt.timedelta(hours=cfg.get("duree_match_h", 2)))
    except Exception as x:  # noqa: BLE001 — le passage de 10:40 ne tombe jamais sur ce contrôle
        fiche["perimee"] = None
        fiche["perimee_erreur"] = f"{type(x).__name__} : {str(x)[:120]}"


def texte_test_fiche(experiences, r, joues=()) -> str:
    """18/11 : test de la file d'expériences pour la fiche de cet amical (niveau alterné, aujourdhui.test_en_cours), à porter
    tel quel dans la fiche ; « » si aucune expérience en cours."""
    import aujourdhui as auj
    t = test_attendu(experiences, r, joues)
    if not t:
        return ""
    return (f"réglage de test à écrire dans la fiche : {auj.texte_test(t[0], t[1])} ; tout le reste au réglage neutre de "
            "docs/attentes/experiences-amicales-basketvibe.yaml (un seul test)")


def _slug(s) -> str:
    import re
    import unicodedata
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


GENERATEURS_FICHE = {"amical": "fiche_amical_basketvibe.py", "ligue": "fiche_ligue_basketvibe.py", "coupe": "fiche_ligue_basketvibe.py"}


def commande_fiche(genre, jour, cle) -> str:
    """03/12 : commande du générateur de fiche (agent tactique archivé) : amical → fiche_amical, ligue et coupe → fiche_ligue."""
    j = jour.isoformat() if hasattr(jour, "isoformat") else str(jour)
    return f"python -I pipelines/{GENERATEURS_FICHE.get(genre, GENERATEURS_FICHE['ligue'])} {j[:10]} {cle}"


def commande_fiche_match(genre, adversaire, jour) -> str:
    """Commande du générateur pour un match (clé de fichier = _cle_fichier : adversaire en slug puis jj-mm)."""
    return commande_fiche(genre, jour, _cle_fichier({"type": "match", "adversaire": adversaire, "jour": jour}))


def _commande_ev(ev) -> str:
    return commande_fiche(ev.get("genre"), ev.get("jour"), _cle_fichier(ev))


def _cle_fichier(ev) -> str:
    """Morceau de nom de fichier propre à l'événement (P3) : adversaire ou objet, puis date (jj-mm)."""
    d = ev.get("jour") or ev.get("quand") or ev.get("fin")
    return "-".join(x for x in (_slug(ev.get("adversaire") or ev.get("nom") or ev["type"]), f"{d:%d-%m}" if d else "") if x)


def _titre(ev) -> str:
    """Première ligne attendue d'une fiche de match (contrat de que_faire_blocs.contrat_brief) ; nom de l'événement sinon."""
    if ev["type"] == "match":
        return f"{ev['genre'].capitalize()} contre {ev['adversaire']} ({_jj(ev.get('jour'))})"
    return _nom(ev)


def _repere(ev):
    """Date et heure qui situent l'événement : coup d'envoi (ou jour) d'un match, heure prévue ou fin d'enchère sinon."""
    if ev["type"] == "match":
        return ev.get("coup_envoi") or (dt.datetime.combine(ev["jour"], dt.time()) if ev.get("jour") else None)
    return ev.get("quand") or ev.get("fin")


def dans_horizon(ev, cfg, maintenant) -> bool:
    """À venir dans `horizon_h`, ou passé de moins de `jours_non_analyses` jours avec une transition encore manquante
    (match joué non analysé, rapport non décidé, enchère au résultat non lu). Sans repère (calendrier inconnu) : oui."""
    r = _repere(ev)
    if r is None:
        return True
    if r > maintenant + dt.timedelta(hours=cfg["horizon_h"]):
        return False
    if r >= maintenant:
        return True
    # passé : un match garde sa ligne `jours_non_analyses` jours, un autre événement `horizon_h` heures, tant qu'il reste une transition
    jours = cfg["jours_non_analyses"] if ev["type"] == "match" else cfg["evenements"].get(ev["type"], {}).get("jours_decision")
    recul = dt.timedelta(days=jours) if jours else dt.timedelta(hours=cfg["horizon_h"])  # 17/11 : un rapport d'académie non décidé reste 7 jours
    return r >= maintenant - recul and etat_evenement(ev, cfg, maintenant)["prochain"] is not None


def lignes(evenements, cfg, maintenant) -> list:
    """Une ligne par événement retenu (`dans_horizon`), dans l'ordre : action d'abord, puis priorité, puis échéance."""
    res = [etat_evenement(ev, cfg, maintenant) for ev in evenements if dans_horizon(ev, cfg, maintenant)]
    return sorted(res, key=lambda l: (not l["action"], l["priorite"], l["echeance"] or dt.datetime.max))


# ---- P2.3 : contrôles fiche contre réalité (fonctions pures) ; un défaut = {"texte": "❌ …", "correction": "…"} ---------

CHAMPS_ECRAN = (("minutes", "minutes"), ("off", "focus offensif"), ("role", "rôle"), ("tir", "tir"), ("agress", "agressivité"))


def _meme(court: str, complet: str) -> bool:
    """Nom de la fiche (souvent le nom de famille) contre nom complet en base : égal, ou fin du nom complet après une espace."""
    c, n = str(court).strip().lower(), str(complet).strip().lower()
    return c == n or n.endswith(" " + c)


def _virg(x) -> str:
    return (f"{float(x):g}").replace(".", ",")


def _joue(j) -> bool:
    return int(j.get("minutes") or 0) > 0


def controle_blessures(joueurs, blessures, jour_match) -> list:
    """Joueur de la fiche qui joue alors qu'il est blessé à la date du match (date de retour postérieure au jour du match)."""
    res = []
    for j in joueurs:
        for nom, retour in blessures.items():
            if _joue(j) and _meme(j["nom"], nom) and retour is not None and retour > jour_match:
                res.append({"texte": f"❌ {j['nom']} blessé jusqu'au {_jj(retour)}, indisponible le {_jj(jour_match)}",
                            "correction": f"mets {j['nom']} à 0 min et redistribue ses {j['minutes']} min"})
    return res


def controle_minutes(joueurs, maximum) -> list:
    return [{"texte": f"❌ {j['nom']} à {j['minutes']} min (maximum {maximum})", "correction": f"ramène {j['nom']} à {maximum} min"}
            for j in joueurs if int(j.get("minutes") or 0) > maximum]


FATIGUE_SIGNAL = 22  # défaut ; valeur lue : etat_jour.fatigue_signal de <jeu>.yaml (règle de l'utilisateur du 25/11)


def fatigue_au_coup_envoi(f, nuits) -> float:
    """Récupération de chaque nuit = 0,5 + 10 % de la fatigue actuelle [basketvibe-joueurs, 06-fatigue, M§5.6]."""
    f = float(f)
    for _ in range(max(0, int(nuits))):
        f = max(0.0, f - (0.5 + 0.1 * f))
    return f


def _fatigue_estimee(valeur, coup_envoi):
    """(relevé, jour du relevé, nuits, estimée) ; `valeur` = fatigue seule ou (fatigue, jour du relevé)."""
    f, jour = (valeur if isinstance(valeur, (tuple, list)) else (valeur, None))
    if f is None:
        return None
    jour = _date(jour) if jour is not None else None
    ce = coup_envoi.date() if isinstance(coup_envoi, dt.datetime) else coup_envoi
    nuits = (ce - jour).days if jour is not None and ce is not None else 0
    return float(f), jour, nuits, fatigue_au_coup_envoi(f, nuits)


def _origine(f, jour, nuits, est) -> str:
    rel = f"relevé {_virg(round(f, 2))}" + (f" le {_jj(jour)}" if jour else "")
    return f"{rel}, ≈ {_virg(round(est, 1))} au coup d'envoi ({nuits} nuit{'s' if nuits > 1 else ''} de récupération)"


def controle_fatigue(joueurs, fatigue, seuil, coup_envoi=None, signal=FATIGUE_SIGNAL) -> list:
    """Joueur qui joue dont la fatigue ESTIMÉE au coup d'envoi dépasse `signal` (22). La pénalité est fixée au coup d'envoi :
    réduire ses minutes ne la change pas, la correction est de le remplacer. `seuil` (zone verte, 20) ne sert qu'aux infos."""
    res = []
    for j in joueurs:
        for nom, v in fatigue.items():
            e = _fatigue_estimee(v, coup_envoi) if _joue(j) and _meme(j["nom"], nom) else None
            if e and e[3] > float(signal):
                res.append({"texte": f"❌ {j['nom']} fatigue {_origine(*e)}, au-dessus de {_virg(signal)}",
                            "correction": f"remplace {j['nom']} dans le cinq par un joueur reposé (pénalité fixée au coup d'envoi : "
                                          f"réduire ses minutes ne la change pas)"})
    return res


def infos_fatigue(joueurs, fatigue, seuil, coup_envoi=None, signal=FATIGUE_SIGNAL, inconnue=False) -> list:
    """🟩 info : relevé au-dessus de la zone verte (`seuil`) mais fatigue estimée au coup d'envoi ≤ `signal` : rien à changer.
    30/11 : `inconnue` (Roster périmé, minutes jouées depuis le relevé non comptées) -> « fatigue inconnue », jamais un chiffre."""
    res = []
    for j in joueurs:
        for nom, v in fatigue.items():
            e = _fatigue_estimee(v, coup_envoi) if _joue(j) and _meme(j["nom"], nom) else None
            if e and inconnue:
                if seuil is not None and e[0] > float(seuil):
                    res.append(f"🟩 info : {j['nom']} fatigue inconnue au coup d'envoi (Roster du {_jj(e[1]) if e[1] else '?'} "
                               f"périmé : minutes jouées depuis non comptées) : exporte le Roster")
                continue
            if e and seuil is not None and e[0] > float(seuil) and e[3] <= float(signal):
                res.append(f"🟩 info : {j['nom']} fatigue {_origine(*e)} : rien à changer (signalée au-dessus de {_virg(signal)})")
    return res


def controle_ecran(fiche, ecran) -> list:
    """Ligue et coupe : chaque réglage de l'écran sauvegardé contre la fiche, joueur par joueur."""
    res = []
    for j in fiche:
        e = next((x for x in ecran if _meme(j["nom"], x["nom"]) or _meme(x["nom"], j["nom"])), None)
        if e is None:
            if _joue(j):
                res.append({"texte": f"❌ {j['nom']} absent de l'écran", "correction": f"ajoute {j['nom']} à {j['minutes']} min"})
            continue
        for cle, libelle in CHAMPS_ECRAN:
            if j.get(cle) is not None and e.get(cle) is not None and str(e[cle]) != str(j[cle]):
                res.append({"texte": f"❌ écran : {j['nom']} {libelle} {e[cle]} (fiche {j[cle]})",
                            "correction": f"mets {libelle} de {j['nom']} à {j[cle]}"})
    return res


def controle_e1(joueurs, valeur) -> list:
    """Amical, test E1 : même agressivité pour tous les joueurs qui jouent ; `valeur` = celle du test (None : la plus fréquente)."""
    jouent = [j for j in joueurs if _joue(j)]
    vals = [j["agress"] for j in jouent]
    if not vals or len(set(vals)) == 1 and (valeur is None or vals[0] == valeur):
        return []
    cible = valeur if valeur is not None else max(set(vals), key=vals.count)
    ecarts = [j["nom"] for j in jouent if j["agress"] != cible]
    return [{"texte": f"❌ E1 non uniforme : {', '.join(ecarts)} hors de l'agressivité {cible}",
             "correction": f"mets l'agressivité {cible} à tous les joueurs qui jouent"}]


def controle_adversaire(fiche_adversaire, adversaire, commande=None) -> list:
    if not fiche_adversaire or _meme(fiche_adversaire, adversaire) or _meme(adversaire, fiche_adversaire):
        return []
    return [{"texte": f"❌ adversaire changé : fiche contre {fiche_adversaire}, match contre {adversaire}",
             "correction": f"régénère la fiche du match contre {adversaire}" + (f" : {commande}" if commande else "")}]


def appliquer_controles(ev, reel, cfg) -> dict:
    """Copie du match avec fiche["defauts"] (blessure, minutes, fatigue, adversaire) et ecran["defauts"] (écran contre fiche en
    ligue et coupe, E1 uniforme en amical) ; `reel` = {"blessures": {nom: retour}, "fatigue": {nom: valeur}, "seuil_fatigue": x}."""
    if ev["type"] != "match":
        return ev
    ev = dict(ev)
    regle = cfg["matchs"][ev["genre"]]
    fiche = dict(ev["fiche"]) if ev.get("fiche") else None
    if fiche:
        fj = fiche.get("joueurs", [])
        fiche["defauts"] = controle_adversaire(fiche.get("adversaire"), ev["adversaire"], _commande_ev(ev)) \
            + (controle_blessures(fj, reel.get("blessures", {}), ev["jour"]) if ev.get("jour") else []) \
            + ([] if fiche.get("preset") and ev["genre"] != "ligue" else controle_minutes(fj, cfg["minutes_max"])) \
            + (controle_fatigue(fj, reel.get("fatigue", {}), reel["seuil_fatigue"], ev.get("coup_envoi") or ev.get("jour"),
                                cfg.get("fatigue_signal", FATIGUE_SIGNAL))
               if regle.get("controle_fatigue") and reel.get("seuil_fatigue") is not None
               and not reel.get("fatigue_inconnue") and not fiche.get("preset") else [])  # 24/11 : jamais en amical (coût ≈ 1/10, M§1.2) ; 30/11 : Roster périmé
        fiche["infos"] = (infos_fatigue(fj, reel.get("fatigue", {}), reel["seuil_fatigue"], ev.get("coup_envoi") or ev.get("jour"),
                                        cfg.get("fatigue_signal", FATIGUE_SIGNAL), inconnue=bool(reel.get("fatigue_inconnue")))
                          if regle.get("controle_fatigue") and reel.get("seuil_fatigue") is not None else [])  # 25/11
        ev["fiche"] = fiche
    if ev.get("ecran") and ev["ecran"].get("joueurs") and ev["ecran"].get("sauvegarde"):  # 24/11 : écran pas sauvegardé = valeurs du jeu, pas une saisie
        ecran = dict(ev["ecran"])
        if regle.get("e1_uniforme"):
            ecran["defauts"] = controle_e1(ecran["joueurs"], (fiche or {}).get("agress_test"))
        elif regle.get("ecran_contre_fiche") and fiche and fiche.get("joueurs"):
            ecran["defauts"] = controle_ecran(fiche["joueurs"], ecran["joueurs"])
        ev["ecran"] = ecran
    return ev


# P2.2 : états dont la transition est un export (la capture passive de la page fait passer l'état)
ETATS_EXPORT = ("apercu", "joue", "rapport_exporte", "page_exportee")


def exports(ls) -> list:
    """Exports à demander : seulement les lignes dont la prochaine transition est un export (action, état d'ETATS_EXPORT).
    La consigne nomme l'événement ; dès que la base voit la capture, l'état est atteint et la ligne n'est plus un export.
    Un match pas encore joué n'en demande aucun (« joue » sans action) ; un amical n'a pas d'aperçu."""
    return [l for l in ls if l["action"] and l["prochain"] in ETATS_EXPORT]


def exports_periodiques(donnees, cfg, maintenant, enchere_proposee=False) -> list:
    """Paramètre enchere_proposee (19/11) : une de nos enchères est ouverte ou une ligne d'enchère est proposée (condition « si: enchere »).
    Exports périodiques de la config (`exports_periodiques`, décision de l'utilisateur du 17/11) : une ligne par écran dont l'export a
    plus de `perime_h` heures, avec l'âge de l'export ; dès que la base voit la capture, la ligne disparaît. Âge lu dans
    gold.bv_exports_state (règles core.export_rule) ou, sans écran dédié, dans la dernière page de `page_type` (bronze.raw_pages)."""
    etat = {r["ecran"]: r for r in _rows(donnees, "gold.bv_exports_state")}
    pages = {r["page_type"]: _dt(r["derniere_paris"]) for r in _rows(donnees, "pages_periodiques")}
    pages["transfers_global-history"] = next((_dt(r["derniere_paris"]) for r in _rows(donnees, "historique_global")), None)
    classements = {str(r["league_id"]): _dt(r["derniere_paris"]) for r in _rows(donnees, "classements")}
    journee = derniere_journee(donnees, maintenant)
    res = []
    for p in cfg.get("exports_periodiques", []):
        if p.get("si") == "enchere" and not enchere_proposee:
            continue  # 19/11 : Mes enchères seulement avec une enchère ouverte ou proposée
        if p["source"] == "exports_state":
            age = (etat.get(p["ecran"]) or {}).get("age_h")
            age = None if age in (None, "") else float(age)
        else:
            vu = classements.get(str(p["league_id"])) if p["source"] == "classement" else pages.get(p["page_type"])
            age = None if vu is None else (maintenant - vu).total_seconds() / 3600
        if p["source"] == "classement":  # 19/11 : à refaire après chaque journée (capture antérieure au dernier coup d'envoi de ligue)
            if age is not None and (journee is None or vu >= journee):
                continue
        elif age is not None and age <= p["perime_h"]:
            continue
        quoi = "jamais exporté" if age is None else f"export de {int(age)} h"
        res.append({"id": f"export-{p['ecran']}", "type": "export_periodique", "evenement": p["ecran"], "ecran": p["ecran"], "etat": None,
                    "prochain": "export_periodique", "rates": [], "echeance": None, "consigne": f"exporte {p['libelle']} — {quoi}", "age_h": None,
                    "priorite": 2, "action": True, "defauts": []})
    return res


def age_calendrier(donnees):
    """Âge en heures (entier) de la dernière capture de la page Amicaux (gold.bv_exports_state) ; None si jamais exportée."""
    age = next((r.get("age_h") for r in _rows(donnees, "gold.bv_exports_state") if r.get("ecran") == "Amicaux (liste)"), None)
    return None if age in (None, "") else int(float(age))


def amical_connu(donnees, jour) -> bool:
    """Un amical est-il au calendrier en base à cette date ?"""
    return any(r.get("competition_kind") == "amical" and _date(r.get("day")) == jour for r in _rows(donnees, "calendrier"))


def texte_calendrier_inconnu(donnees) -> str:
    h = age_calendrier(donnees)
    return "inconnu : calendrier jamais exporté, à refaire" if h is None else f"inconnu : calendrier de {h} h, à refaire"


def calendrier_a_refaire(donnees, maintenant) -> list:
    """22/11 : aucun amical connu pour demain -> une ligne d'export « exporte le calendrier » (jamais « aucun amical programmé »).
    18/12 (étape 2) : amical_auto faux, aucun export à cause d'un amical."""
    if not amical_auto.actif() or amical_connu(donnees, maintenant.date() + dt.timedelta(days=1)):
        return []
    h = age_calendrier(donnees)
    quoi = "jamais exporté" if h is None else f"export de {h} h"
    return [{"id": "export-calendrier", "type": "export_periodique", "evenement": "Calendrier", "ecran": "Amicaux (liste)", "etat": None,
             "prochain": "export_periodique", "rates": [], "echeance": None, "age_h": None, "priorite": 2, "action": True, "defauts": [],
             "consigne": f"exporte le calendrier (page Amicaux) : aucun amical connu pour demain — {quoi}"}]


def derniere_journee(donnees, maintenant):
    """Coup d'envoi (heure de Paris) du dernier match de ligue déjà commencé, lu dans gold.bv_etat_match ; None sans match."""
    envois = [_dt(r["coup_envoi_paris"]) for r in _rows(donnees, "etat_match") if r.get("competition_kind") == "ligue"]
    passes = [e for e in envois if e is not None and e <= maintenant]
    return max(passes) if passes else None


ETUDES = RACINE / "docs" / "etudes"


def etude_b1(dossier=None):
    """19/11 : (date, n 5×48, n rotation) de la ligne « B1 » (colonne « 29 / 95 ») de la dernière étude Match Engine de docs/etudes/
    qui l'a ; None si aucune."""
    import re
    for f in sorted(Path(dossier or ETUDES).glob("20*.md"), reverse=True):
        for ligne in f.read_text(encoding="utf-8").splitlines():
            if ligne.startswith("| B1"):
                m = re.search(r"\|\s*(\d+)\s*/\s*(\d+)\s*\|", ligne)
                if m:
                    return f.name[:10], int(m.group(1)), int(m.group(2))
    return None


def texte_b1(b1, objectif) -> str:
    """« B1 (étude du JJ/MM) : 5×48 : 29 sur 150 ; rotation : 95 sur 150 » ; effectifs illisibles sinon."""
    if b1 is None:
        return f"effectifs B1 de l'étude illisibles (docs/etudes/), objectif ~{objectif} par sous-ensemble"
    d, a, r = b1
    return f"B1 (étude du {d[8:10]}/{d[5:7]}) : 5×48 : {a} sur {objectif} ; rotation : {r} sur {objectif}"


def matchs_ligue(donnees, cfg, maintenant, base=None, etudes=None) -> list:
    """19/11 (consigne de l'utilisateur) : une ligne 🟩 « exporte les N matchs de la ligue joués hier et pas encore en base » (N plafonné,
    du plus ancien au plus récent) ; la liste des liens est écrite dans <base>/<dossier>/ligue-<date des matchs>.md. Un match est en base
    si ses onglets Details (preview « finished ») et Play-by-play (ou, avant le 16/12, period-box) sont capturés. [] si tout est en base."""
    reg = cfg.get("matchs_ligue")
    if not reg:
        return []
    hier = maintenant.date() - dt.timedelta(days=1)
    deja = {str(r["fixture_id"]) for r in _rows(donnees, "matchs_adversaire_manquants")}  # 29/12 : demandés pour l'adversaire, pas deux fois
    manque = sorted((r for r in _rows(donnees, "matchs_ligue") if _date(r["match_day"]) == hier and not r["is_mine"] and not r["en_base"]
                     and str(r["fixture_id"]) not in deja),
                    key=lambda r: (str(r.get("kickoff") or ""), str(r["fixture_id"])))[:int(reg["plafond_jour"])]
    if not manque:
        return []
    jour = maintenant.date()  # 19/11 : fichier nommé par le jour du passage
    rel = f"outputs/basketvibe/{reg['dossier']}/ligue-{jour:%Y-%m-%d}.md"
    if base is not None:
        f = Path(base) / reg["dossier"] / f"ligue-{jour:%Y-%m-%d}.md"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(f"# Matchs de ma ligue du {hier:%d/%m/%Y} à exporter (ouvre chaque page de match, rien d'autre)\n\n"
                     + "".join(f"{i}. {r['home_team']} – {r['away_team']} : https://www.basketvibe.com/match/{r['fixture_id']}\n"
                               for i, r in enumerate(manque, 1)), encoding="utf-8")
    consigne = (f"exporte les {len(manque)} matchs de la ligue joués hier et pas encore en base (ouvre chaque page, rien d'autre ; "
                f"liste : {rel}) — sert à l'étude du Match Engine : {texte_b1(etude_b1(etudes), reg['objectif_etude'])}")
    return [{"id": f"export-ligue-{hier}", "type": "export_periodique", "evenement": "Matchs de la ligue", "ecran": "Matchs de la ligue",
             "etat": None, "prochain": "export_periodique", "rates": [], "echeance": None, "consigne": consigne, "age_h": None,
             "priorite": 3, "action": True, "defauts": []}]


def _adversaire_manquants(donnees, cfg, maintenant, base) -> list:
    """29/12 (utilisateur : « tu devrais pas demander l'historique des matchs de wrzos pour que tu me fasse une superbe fiche tactique ? ») :
    par match officiel des `jours_avant` prochains jours, les matchs récents de l'adversaire absents de la base, avec la liste des liens dans
    <base>/<dossier>/adversaire-<jour du passage>.md."""
    reg, jour, par = cfg["matchs_adversaire"], maintenant.date(), {}
    for r in _rows(donnees, "matchs_adversaire_manquants"):
        d = _date(r["day"])
        if jour <= d <= jour + dt.timedelta(days=int(reg["jours_avant"])):
            par.setdefault((r["opponent"], d), []).append(r)
    if not par:
        return []
    dossier = (cfg.get("matchs_ligue") or {}).get("dossier", "exports-a-faire")
    rel = f"outputs/basketvibe/{dossier}/adversaire-{jour:%Y-%m-%d}.md"
    texte, res = [], []
    for (adv, d), ms in par.items():
        texte.append(f"# Matchs récents de {adv} à exporter (ouvre chaque page de match) — pour la fiche du {d:%d/%m}\n\n" + "".join(
            f"{i}. {_date(m['match_day']):%d/%m} {m['home_team']} – {m['away_team']} : https://www.basketvibe.com/match/{m['fixture_id']}\n"
            for i, m in enumerate(ms, 1)))
        res.append({"id": f"export-adversaire-{adv}", "type": "export_periodique", "evenement": "Matchs de l'adversaire",
                    "ecran": "Matchs de l'adversaire", "etat": None, "prochain": "export_periodique", "rates": [], "echeance": None, "age_h": None,
                    "priorite": 2, "action": True, "defauts": [],
                    "consigne": f"exporte les {len(ms)} derniers matchs de ligue de {adv} pas encore en base, notre adversaire du {d:%d/%m} "
                                f"(ouvre chaque page de match ; liste : {rel}) — sert à la fiche tactique"})
    if base is not None:
        f = Path(base) / dossier / f"adversaire-{jour:%Y-%m-%d}.md"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("\n".join(texte), encoding="utf-8")
    return res


def matchs_adversaire(donnees, cfg, maintenant, base=None) -> list:
    """28/12 (utilisateur : « si tu n'as pas les données, demande-moi, je les exporte, et au final on a la meilleure fiche possible ») : une ligne
    par match officiel des `jours_avant` prochains jours dont l'adversaire a moins de `matchs_min` matchs de ligue en base (seuil de
    l'indice de neutralisation, fiche_ligue.anticipation). La ligne disparaît dès que la base a assez de matchs."""
    reg = cfg.get("matchs_adversaire")
    if not reg:
        return []
    import neutralisation_basketvibe as nb
    A, jour = nb.charger_config(), maintenant.date()
    # 01/01 (utilisateur : « pas besoin de faire Nothing Toulouse, on a même pas joué Itatttt ») : le prochain match officiel seulement
    cles = ("matchs_adversaire", "matchs_adversaire_manquants")
    prochain = min((d for k in cles for r in _rows(donnees, k) if (d := _date(r["day"])) >= jour), default=None)
    donnees = {**donnees, **{k: (donnees[k][0], [x for x, r in zip(donnees[k][1], _rows(donnees, k)) if _date(r["day"]) == prochain])
                             for k in cles if _rows(donnees, k)}}
    res = _adversaire_manquants(donnees, cfg, maintenant, base)
    listes = {x["id"] for x in res}  # la liste des liens remplace la demande générale
    for r in _rows(donnees, "matchs_adversaire"):
        d, n = _date(r["day"]), int(r["n"] or 0)
        if f"export-adversaire-{r['opponent']}" in listes or n >= A["matchs_min"] or not jour <= d <= jour + dt.timedelta(days=int(reg["jours_avant"])):
            continue
        res.append({"id": f"export-adversaire-{r['opponent']}", "type": "export_periodique", "evenement": "Matchs de l'adversaire",
                    "ecran": "Matchs de l'adversaire", "etat": None, "prochain": "export_periodique", "rates": [], "echeance": None, "age_h": None,
                    "priorite": 2, "action": True, "defauts": [],
                    "consigne": f"exporte les {A['matchs_vises'] - n} derniers matchs de ligue de {r['opponent']}, notre adversaire du {d:%d/%m} (page du club, "
                                f"calendrier, rapport de chaque match, onglet Details) — {n} en base, il en faut {A['matchs_min']} au moins pour voir "
                                "s'il vise le meilleur marqueur d'en face et qui tire le plus chez lui"})
    return res


# ---- Phase A (17/11) : offres et ventes du jour, seuils lus dans la section `offres` du yaml -------------------------------

MARCHE = "Marché (enchères)"


def _lire_config(jeu: str, chemin=None) -> dict:
    """docs/attentes/jeux/<jeu>.yaml, relu des centaines de fois par plan : voir config_yaml."""
    return config_yaml.lire(chemin or CONFIG / f"{jeu}.yaml")


def charger_offres(jeu: str = "basketvibe", chemin=None) -> dict:
    """Section `offres` de docs/attentes/jeux/<jeu>.yaml (seuils de l'utilisateur) et `domaines.transferts.minimum_effectif`."""
    y = _lire_config(jeu, chemin)
    return dict(y["offres"], minimum_effectif=y["domaines"]["transferts"]["minimum_effectif"],
                cout_test=y["etat_jour"]["evenements"]["academie"]["cout_test"])


def charger_personnel(jeu: str = "basketvibe", chemin=None) -> dict:
    """Section `personnel_propose` du yaml (règle proposée, à valider) ; {} si absente."""
    return _lire_config(jeu, chemin).get("personnel_propose") or {}


def texte_personnel(p: dict, actuel=()) -> str:
    """Règle `personnel_propose` décidée le 17/11 : « personnel : <action> (<±coût> par semaine) : <raison chiffrée> » si
    gold.bv_personnel_status (`actuel`) s'en écarte ; "" si conforme ou sans règle (un rôle absent du relevé n'est pas un écart)."""
    emb = {forme_role(r["role"]): r for r in actuel}
    actions, raisons, delta = [], [], 0
    for r in p.get("roles") or []:
        a = emb.get(forme_role(r["role"]))
        if a is None or a.get("hired") is None:
            continue
        ecart = int(r["garder"]) - int(float(a["hired"]))
        if ecart == 0:
            continue
        actions.append(f"{'embauche' if ecart > 0 else 'licencie'} {abs(ecart)} {r['role']} ({int(float(a['hired']))} → {r['garder']})")
        raisons.append(f"{r['role']} : {r['raison']}")
        delta += ecart * int(r["cout_unitaire"])
    if not actions:
        return ""
    signe = "+" if delta > 0 else ("−" if delta < 0 else "±")
    return f"personnel : {', '.join(actions)} ({signe}{_m(abs(delta))} par semaine) : {' ; '.join(raisons)}"


def forme_role(x) -> str:
    import unicodedata
    return unicodedata.normalize("NFKD", str(x)).encode("ascii", "ignore").decode().lower().strip()


def requete_rotation(n: int) -> str:
    """Minutes de chaque joueur de l'effectif sur les 4 derniers matchs de ligue, lues dans gold.bv_sell_candidates (18/11 : la
    jointure sur gold.bv_match_player_lines dépasse le délai, la rotation revenait vide et toute offre tombait en « revente »).
    min_moy = league_min_last4 (moyenne sur ses lignes de match), matchs_joues = 1 s'il a joué. La vue fixe N = 4 : `n` doit valoir 4."""
    assert int(n) == 4, "gold.bv_sell_candidates porte les 4 derniers matchs de ligue : matchs_rotation doit valoir 4"
    return ("select player_id, name, position, ps, league_min_last4 as min_moy, "
            "case when league_min_last4 > 0 then 1 else 0 end as matchs_joues from gold.bv_sell_candidates")


def _f(v):
    return None if v in (None, "") else float(v)


def enchere_max(case, capacite, salaire, revente_marge=None):
    """Enchère maximale d'une offre (02/12, règle de l'utilisateur) : médiane de la case (comparables de même âge, L-029), jamais
    au-dessus ; la capacité ne borne plus le plafond, elle vérifie la somme des plafonds (ligne offres-priorite).
    Revente : médiane / revente_marge, au-delà la marge de revente disparaît. Capacité = capacite_invest
    (gold.finance_health) moins les enchères déjà décidées, jamais le solde. Capacité ou salaire inconnus : None (pas d'offre)."""
    if capacite is None or salaire is None:
        return None
    return float(case["median"]) if revente_marge is None else float(case["median"]) / float(revente_marge)


def plafond_renfort(x, case, gain, capacite, o):
    """28/12 (utilisateur : « oui ok jusqu'à 1 680 000 ») : enchère max `x` (médiane) relevée à la vente comparable la plus chère pour un joueur qui ajoute
    au moins renfort_majeur.gain_min à notre cinq ; jamais au-dessus de renfort_majeur.max ni de la capacité. Seulement sur des ventes de note
    voisine (case_cinq) : dans une tranche de 5 points, la plus chère peut être celle d'un bien meilleur joueur."""
    R = o.get("renfort_majeur")
    if x is None or not R or not case.get("fenetre") or gain is None or float(gain) < float(R["gain_min"]):
        return x
    haut = _f(case.get("maxi")) or _f(case.get("p75")) or x
    return max(x, min(haut, float(R["max"]), float(capacite)))


def revente_nette(case, salaire, o) -> float:
    """Ce que rapporte la revente à la médiane de la case : médiane × (1 − taxe_vente) − salaire × revente_semaines."""
    return float(case["median"]) * (1 - float(o.get("taxe_vente", 0.05))) - float(salaire) * float(o.get("revente_semaines", 1))


def plafond_revente(case, capacite, salaire, o):
    """Enchère max d'un achat pour revente (25/11) : revente nette / revente_marge (marge nette ≥ revente_marge − 1 du prix payé),
    bornée par capacité − salaire. None si capacité ou salaire inconnus."""
    if capacite is None or salaire is None:
        return None
    return min(revente_nette(case, salaire, o) / float(o["revente_marge"]), float(capacite) - float(salaire))


SLOTS_CINQ = ("PG", "SG", "SF", "PF", "C")


def gain_cinq_reel(fits, ages, slot, fit_c, jeune_max):
    """22/12 (utilisateur) : (gain, pid de l'adulte qui sort, son poste) de la recrue à `slot` : meilleur cinq de TOUT l'effectif avec elle, les
    jeunes titulaires (≤ jeune_max ans) gardés, moins le meilleur cinq actuel. fits {(pid, poste): (nom, ajustement, poste naturel)}.
    None si l'effectif n'a pas de cinq complet (rejeux partiels)."""
    import vente_rotation as vr
    F = {k: v[1] for k, v in fits.items()}
    base = vr.cinq(F, {p for p, _ in F})
    if not base:
        return None
    proteges = {p for p in base.values() if ages.get(p) is not None and ages[p] <= jeune_max}
    G = {(p, s): x + (1000 if p in proteges else 0) for (p, s), x in F.items()}
    G[("recrue", slot)] = float(fit_c)
    avec = vr.cinq(G, {p for p, _ in G})
    if "recrue" not in avec.values():
        return 0.0, None, None
    gain = sum(float(fit_c) if p == "recrue" else F[(p, s)] for s, p in avec.items()) - sum(F[(p, s)] for s, p in base.items())
    sorti = next(((p, s) for s, p in base.items() if p not in avec.values()), (None, None))
    return gain, sorti[0], sorti[1]


def _meilleur_cinq(joueurs, fits, impose=None):
    """(somme des ajustements, {slot: pid}) de la meilleure affectation des `joueurs` (pids) aux 5 emplacements ;
    impose = (slot, ajustement) : emplacement déjà tenu par la recrue."""
    import itertools
    slots = [s for s in SLOTS_CINQ if not impose or s != impose[0]]
    best = (-1.0, {})
    k = min(len(slots), len(joueurs))
    for choix in itertools.combinations(joueurs, k):
        for places in itertools.permutations(slots, k):
            tot = sum(fits.get((p, s), (None, 0.0))[1] for p, s in zip(choix, places))
            if tot > best[0]:
                best = (tot, dict(zip(places, choix)))
    return (best[0] + (impose[1] if impose else 0.0)), best[1]


def gain_cinq(cinq, fits, slot, fit_c):
    """25/11 : « il entre dans le cinq » = gain de la meilleure affectation du cinq avec la recrue à `slot` sur celle du cinq
    actuel (gold.bv_slot_fit). (gain, titulaire remplacé au slot dans le cinq actuel, son ajustement, joueur sorti du cinq)."""
    base, aff = _meilleur_cinq(list(cinq), fits)
    avec, aff2 = _meilleur_cinq(list(cinq), fits, (slot, fit_c))
    occupant = aff.get(slot)
    sorti = next((p for p in cinq if p not in aff2.values()), None)
    return avec - base, occupant, fits.get((occupant, slot), (None, None))[1] if occupant else None, sorti


def motif_achat(o, gain_fit=None, age=None, potentiel=None, prix=None, case=None, salaire=None, capacite=None):
    """Règle de l'utilisateur du 25/11 : un achat n'est proposé que pour
    (a) « amélioration » : il entre dans le cinq, ajustement au poste ≥ celui de notre TITULAIRE + gain_ajustement_min ;
    (b) « jeune » : jeune_age_min–jeune_age_max ans, test de potentiel connu High (on le monte) ;
    (c) « revente » : prix actuel ≤ plafond_revente (marge nette après taxe de vente et salaire ≥ revente_marge − 1).
    Le gain sur notre n°2 du poste (« gain de banc ») n'est jamais un motif. Renvoie le type ou None."""
    if gain_fit is not None and gain_fit >= float(o.get("gain_ajustement_min", 1.0)):
        return "amélioration"
    if age is not None and int(o["jeune_age_min"]) <= int(age) <= int(o["jeune_age_max"]) and potentiel == "high":
        return "jeune"
    if "revente" in o.get("motif_achat", ["revente"]) and case is not None and int(float(case["n"])) >= int(o["case_min_ventes"]) and prix is not None:
        x = plafond_revente(case, capacite, salaire, o)
        if x is not None and x > 0 and float(prix) <= x:
            return "revente"
    return None


# ---- 03/12 (utilisateur) : revente rétablie sous conditions ; seuils dans offres.revente du yaml (fixés par Claude) ----------------
def tranche_revente(age) -> str:
    """Tranches d'âge des comparables de revente (03/12) : 16-17 / 18 / 19-21 / 22-25 / 26-29 / 30+."""
    a = int(float(age))
    return "16-17" if a <= 17 else "18" if a == 18 else "19-21" if a <= 21 else "22-25" if a <= 25 else "26-29" if a <= 29 else "30+"


def percentile(valeurs, q: float) -> float:
    """percentile_cont de Postgres (interpolation linéaire) sur une liste non vide."""
    v = sorted(float(x) for x in valeurs)
    k = (len(v) - 1) * q
    i = int(k)
    return v[i] if i + 1 >= len(v) else v[i] + (v[i + 1] - v[i]) * (k - i)


def cases_revente(donnees) -> dict:
    """{(poste, tranche_revente): [(note, prix), …]} des ventes à au moins une enchère des revente.jours derniers jours
    (requête prix_cases_revente, une ligne par vente depuis le 03/12)."""
    res = {}
    for r in _rows(donnees, "prix_cases_revente"):
        if _f(r.get("ps")) is not None and _f(r.get("fee")) is not None:
            res.setdefault((r["position"], r["age_band"]), []).append((float(r["ps"]), float(r["fee"])))
    return res


def fenetre_revente(ventes, ps, fenetres, min_n):
    """(fenêtre, ventes retenues) : plus petite fenêtre de `fenetres` dont les ventes à note ± fenêtre sont au moins `min_n` ;
    (None, ventes de la plus grande fenêtre) sinon. 03/12 : mesure du 1.1 (docs/etudes/2026-12-03-revente-verdicts.md)."""
    garde = []
    for f in sorted(float(x) for x in fenetres):
        garde = [v for v in ventes if abs(v[0] - float(ps)) <= f + 1e-9]
        if len(garde) >= int(min_n):
            return f, garde
    return None, garde


def candidat_revente(r, o, cases, salaire, prix):
    """Une annonce passe-t-elle les conditions de revente du 03/12 ? None sinon.
    Prix de revente = p25 des comparables (même poste, même tranche_revente, note à ± revente.ps_fenetre : plus petite fenêtre qui
    garde revente.min_ventes ventes ; plus de palier de 5 points depuis la mesure du 03/12) ;
    revente nette = p25 × (1 − taxe_vente) − salaire × revente.semaines_salaire ; enchère max = revente nette / revente.marge_enchere ;
    marge à l'enchère max ≥ revente.marge_min ; prix relu ≤ enchère max. Salaire ou prix inconnus : None."""
    import aujourdhui as auj
    rv = o["revente"]
    if salaire is None or prix is None or float(prix) <= auj.PRIX_NON_SIGNIFICATIF:
        return None
    f, ventes = fenetre_revente(cases.get((r["position"], tranche_revente(r["age"])), []), r["ps"], rv["ps_fenetre"], rv["min_ventes"])
    if f is None:
        return None
    prix_v = [v[1] for v in ventes]
    case = {"n": len(prix_v), "median": percentile(prix_v, 0.5), "p75": percentile(prix_v, 0.75), "mini": min(prix_v), "maxi": max(prix_v)}
    p25 = percentile(prix_v, 0.25)
    net = p25 * (1 - float(o.get("taxe_vente", 0.05))) - float(salaire) * float(rv["semaines_salaire"])
    x = net / float(rv["marge_enchere"])
    if net - x < float(rv["marge_min"]) or float(prix) > x:
        return None
    return {"type": "revente", "nom": r["name"], "poste": r["position"], "age": int(float(r["age"])), "note": float(r["ps"]),
            "prix": float(prix), "p25": p25, "mediane": float(case["median"]), "p75": float(case["p75"]), "n_case": int(float(case["n"])),
            "tranche": tranche_revente(r["age"]), "mini": _f(case.get("mini")), "maxi": _f(case.get("maxi")), "salaire": float(salaire),
            "revente_nette": net, "max": x, "marge_au_max": net - x, "marge_au_prix": net - float(prix), "gain": net - x, "fenetre": f}


def arret_revente(donnees, o):
    """Arrêt automatique (03/12) : marge nette cumulée des revente.arret_dernieres dernières reventes du club < 0
    (gold.bv_transfer_history.resale_net_margin = prix × 0,95 − prix payé, salaire non déduit). Texte de l'arrêt, ou None
    (moins de N reventes connues : pas d'arrêt)."""
    n = int(o["revente"]["arret_dernieres"])
    ls = [r for r in _rows(donnees, "reventes_recentes") if _f(r.get("resale_net_margin")) is not None][:n]
    if len(ls) < n:
        return None
    tot = sum(float(r["resale_net_margin"]) for r in ls)
    return None if tot >= 0 else f"revente arrêtée : marge nette cumulée des {n} dernières reventes {_m(tot)} < 0 (gold.bv_transfer_history)"


def choisir_revente(cands, o, capacite, autres, donnees, maintenant=None, cinq=()) -> dict:
    """La revente ne prend que la capacité restante après amélioration et jeune (somme de leurs enchères max). Capital de revente
    (stock invendu au prix payé : achats adultes du club depuis revente.depuis, pas revendus, hors cinq ; requête revente_stock)
    ≤ revente.part_capacite × capacité ; revente.positions_max positions à la fois ; revente.nouvelles_par_jour nouvelle par jour.
    L'enchère max est bornée par le budget restant, la marge revérifiée. {"offres": [au plus 1], "bloque": raison ou None}."""
    rv = o["revente"]
    arret = arret_revente(donnees, o)
    if arret:
        return {"offres": [], "bloque": arret}
    stock = [s for s in _rows(donnees, "revente_stock") if str(s.get("player_id")) not in {str(c) for c in cinq}]
    jour = (maintenant or heure_paris.paris().replace(tzinfo=None)).date()
    if len(stock) >= int(rv["positions_max"]):
        return {"offres": [], "bloque": f"revente : {len(stock)} positions ouvertes (au plus {rv['positions_max']})"}
    if sum(1 for s in stock if str(s.get("sold_on"))[:10] == jour.isoformat()) >= int(rv["nouvelles_par_jour"]):
        return {"offres": [], "bloque": f"revente : déjà {rv['nouvelles_par_jour']} achat de revente aujourd'hui"}
    engage = sum(float(s.get("fee") or 0) for s in stock)
    reste = float(capacite) - sum(float(x["max"]) for x in autres)
    budget = min(reste, float(rv["part_capacite"]) * float(capacite) - engage)
    res = []
    for c in sorted(cands, key=lambda c: -c["marge_au_max"]):
        x = min(c["max"], budget)
        if c["revente_nette"] - x < float(rv["marge_min"]) or c["prix"] > x:
            continue
        fin = c.get("fin")
        res.append(dict(c, max=x, marge_au_max=c["revente_nette"] - x, gain=c["revente_nette"] - x, budget=budget, engage=engage,
                        remise=(fin.date() if fin else jour) + dt.timedelta(days=int(rv["remise_en_vente_jours"]))))
        if len(res) >= int(rv["nouvelles_par_jour"]):
            break
    bloque = None if res else (f"revente : aucune annonce ne tient dans le budget de revente {_m(max(budget, 0))} "
                               f"avec une marge ≥ {_m(float(rv['marge_min']))}")
    return {"offres": res, "bloque": bloque}


def cases_poste(donnees) -> dict:
    """19/11 (règle de la police du 17/11) : case de prix = (poste, palier de note de 5, tranche d'âge), ventes à au moins une enchère
    (requête prix_cases_poste) ; {(poste, palier, tranche): ligne}."""
    return {(r["position"], int(float(r["ps_band"])), r["age_band"]): r for r in _rows(donnees, "prix_cases_poste")}


def case_du_poste(cases, poste, ps, age):
    import que_faire_blocs as qfb
    return cases.get((poste, qfb.palier_note(ps), qfb.tranche_age(age)))


def ventes_cinq(donnees) -> dict:
    """{(poste, tranche d'âge): [(note, prix, jour de vente)]} (requête ventes_cinq, 28/12)."""
    import que_faire_blocs as qfb
    res = {}
    for r in _rows(donnees, "ventes_cinq"):
        if _f(r.get("ps")) is not None and _f(r.get("fee")) is not None and r.get("age") is not None:
            res.setdefault((r["position"], qfb.tranche_age(r["age"])), []).append((float(r["ps"]), float(r["fee"]), _date(r["sold_on"])))
    return res


def case_cinq(ventes, cases, r, o, jour):
    """28/12 : prix de référence d'un joueur qui entre dans le cinq = ventes de note voisine (même poste, même tranche d'âge, note ± fenêtre),
    au lieu du palier de 5 points (un 59,9 était comparé aux 55-59, un 60,0 aux 60-64). Ordre : ventes des `jours` derniers jours, plus petite
    fenêtre à ventes_min ventes ; puis toutes les ventes ; puis la plus grande fenêtre à case_min_ventes ventes ; sinon case_du_poste."""
    import que_faire_blocs as qfb
    P = o.get("prix_cinq")
    toutes = ventes.get((r["position"], qfb.tranche_age(r["age"])), []) if P and r.get("age") is not None else []
    recentes = [v for v in toutes if v[2] >= jour - dt.timedelta(days=int(P["jours"]))] if toutes else []
    for lot, mini in ((recentes, int(P["ventes_min"])), (toutes, int(P["ventes_min"])), (toutes, int(o["case_min_ventes"]))) if toutes else ():
        f, garde = fenetre_revente(lot, r["ps"], P["ps_fenetre"], mini)
        if f is not None:
            prix = [v[1] for v in garde]
            return {"n": len(prix), "p25": percentile(prix, 0.25), "median": percentile(prix, 0.5), "p75": percentile(prix, 0.75),
                    "mini": min(prix), "maxi": max(prix), "fenetre": f}
    return case_du_poste(cases, r["position"], r["ps"], r["age"])


def fits_au_poste(donnees) -> dict:
    """{(player_id, poste): (nom, ajustement, poste du joueur)} de gold.bv_slot_fit (requête slot_fit)."""
    return {(str(r["player_id"]), r["slot"]): (r["name"], float(r["fit"]), r.get("position")) for r in _rows(donnees, "slot_fit") if _f(r.get("fit")) is not None}


def _plafond_test(cases, r, capacite, sal, o):
    """Plafond d'enchère du candidat au test (médiane de sa case) ; None si case trop petite ou salaire inconnu."""
    c = case_du_poste(cases, r["position"], r["ps"], r["age"])
    return enchere_max(c, capacite, sal) if c is not None and int(float(c["n"])) >= int(o["case_min_ventes"]) else None


SOURCE_P75 = "p75 des ventes"


def test_rentable(o, plafond, prix):
    """10/12 (utilisateur : « chaque test coûte 25 000 et cet argent est perdu ; tester seulement si le jeune vaut le coup ») :
    (vrai, None) si plafond − prix ≥ offres.jeunes.test_gain_multiple × cout_test ; sinon (faux, raison de l'« ignorer »).
    Multiple supposé (offres.jeunes.test_gain_statut). Appelé par offres_du_jour seul (moteur unique de decisions_achat)."""
    k = float(o["jeunes"]["test_gain_multiple"])
    seuil = k * float(o["cout_test"])
    if plafond is None or prix is None:
        return False, f"test non rentable : plafond inconnu, gain du test non calculable (seuil {_m(seuil)})"
    gain = float(plafond) - float(prix)
    if gain >= seuil:
        return True, None
    return False, (f"test non rentable : plafond {_m(float(plafond))} − prix {_m(float(prix))} = {_m(gain)} < {_m(seuil)} "
                   f"({k:g} × {_m(float(o['cout_test']))}, multiple supposé)")


def charger_prospective(chemin=None) -> dict:
    """Bloc `prospective` du yaml (règles de l'utilisateur du 21/12)."""
    import yaml
    return yaml.safe_load(Path(chemin or CONFIG / "basketvibe.yaml").read_text(encoding="utf-8"))["prospective"]


def prospective_de(donnees, ligne, potentiel, cfg):
    """prospective.evaluer avec les données du plan ; None si une donnée manque (les autres règles décident seules)."""
    talents = {str(r["player_id"]): int(float(r["potential_est"])) for r in _rows(donnees, "talents") if _f(r.get("potential_est")) is not None}
    return prospective.evaluer(_rows(donnees, "ps_poids"), _rows(donnees, "effectif_competences"), ligne, potentiel, cfg, talents)


def test_academie_rentable(p, donnees, o=None):
    """10/12 (utilisateur, extension à l'académie) : test_rentable d'un prospect d'académie, prix 0 (signature sans prix d'achat),
    plafond = celui d'un jeune du marché de même poste, âge et note estimée (ps_mid du rapport), plafond_jeune ; capacité sans les
    enchères ouvertes. Seul appelé par aujourdhui.academie (lignes du jour) et _tests_academie (état de l'événement)."""
    o = charger_offres() if o is None else o
    cfg = charger_prospective()
    if _f(p.get("age")) is not None and float(p["age"]) > int(cfg["academie_age_max"]):  # 21/12 (utilisateur) : « 17 âge maximum »
        return False, f"{int(float(p['age']))} ans, maximum {cfg['academie_age_max']}"
    j = prospective_de(donnees, p, "high", cfg)
    if j is not None and not j["garder"]:  # 21/12 : même High, il ne remplace personne : le test ne peut pas changer la décision
        return False, "même High, il ne vaut pas le coup, " + prospective.texte(j)
    cap = capacite_restante(donnees, {}, None)
    plafond = plafond_jeune({"position": p.get("position"), "age": p.get("age"), "ps": _f(p.get("ps_mid"))}, o,
                            cases_revente(donnees), cap, cases_poste(donnees))[0]
    return test_rentable(o, plafond, 0)
SOURCE_MEDIANE = "médiane de référence"


def plafond_jeune(r, o, cases, capacite, cases_ref=None):
    """(plafond, source) d'enchère d'un jeune du marché (04/12, utilisateur) : p75 des ventes comparables clôturées (même poste, même tranche
    d'âge, note ± offres.revente.ps_fenetre, comme la revente ; cases = cases_revente) ; sans assez de ventes comparables
    (revente.min_ventes), repli sur la médiane de référence du marché (même poste, même tranche d'âge : cases_ref = cases_poste, au moins
    case_min_ventes ventes). Toujours plafonné à offres.jeune.part_capacite × capacité. (None, None) si aucune référence ou capacité
    inconnue. 09/12 : déplacé de jeunes_d_abord (un seul calcul du prix d'achat, dans etat_jour)."""
    if capacite is None or r.get("ps") is None or r.get("age") is None:
        return None, None
    cap = float(o["jeune"]["part_capacite"]) * float(capacite)
    rv = o["revente"]
    f, ventes = fenetre_revente(cases.get((r["position"], tranche_revente(r["age"])), []), r["ps"], rv["ps_fenetre"], rv["min_ventes"])
    if f is not None:
        return min(percentile([v[1] for v in ventes], float(o["jeune"]["percentile"])), cap), SOURCE_P75
    case = case_du_poste(cases_ref, r["position"], r["ps"], r["age"]) if cases_ref else None
    if case is not None and int(float(case["n"])) >= int(o["case_min_ventes"]):
        return min(float(case["median"]), cap), SOURCE_MEDIANE
    return None, None


def offres_du_jour(donnees, o, capacite, maintenant=None, exclus=(), refus="") -> dict:
    """{"inconnu": texte ou None, "offres": [...], "tests": [...]} ; règle de l'utilisateur du 18/11 (titulaires de tout âge,
    remplaçants de 16 à 18 ans à fort potentiel) :
    - « amélioration » : note > celle de notre titulaire au poste (le joueur du poste qui a le plus de minutes sur les 4 derniers
      matchs de ligue), quel que soit l'âge ;
    - pas titulaire : jamais d'enchère, sauf « jeune » (jeune_age_min–jeune_age_max ans, test de potentiel connu = High) ;
    - pas titulaire, 16-18 ans, aucun test connu, taille dans la plage du poste (règle de signature d'académie) : « tester le
      potentiel » (cout_test), tests_par_jour au plus et tests_budget au total, meilleure note d'abord. Test connu : jamais retesté.
    Enchère max X (enchere_max) ; ligne supprimée si le prix relu (dernier export, gold.bv_market_candidates) dépasse X. Triées par
    gain attendu (médiane − prix). Marché périmé ou capacité illisible : « inconnu ». La revente (prix ≤ p25) ne donne plus de ligne
    d'enchère (18/11). `exclus` : noms déjà décidés (leur plafond est déjà retiré de la capacité).
    09/12 (utilisateur, « un seul calcul du prix d'achat ») : "decisions" = {auction_id: {nom, decision (acheter / tester / ignorer /
    décidé), plafond, motif (jeune, revente, amélioration), raison, prix, fin, gain_fit}} pour CHAQUE annonce ; le plan court, la table
    « Qui acheter » du détail, les candidats de la police et la ligne 🟥 la lisent (decisions_achat), aucun autre calcul."""
    import aujourdhui as auj
    dec = {}

    def note(r, decision, raison, plafond=None, motif=None, gain=None):
        dec[r["auction_id"]] = {"nom": r["name"], "poste": r.get("position"), "age": _f(r.get("age")), "note": _f(r.get("ps")),
                                "prix": _f(r.get("price_now")), "fin": _dt(r.get("ends_paris")), "decision": decision,
                                "plafond": plafond, "motif": motif, "raison": raison, "gain_fit": gain}

    import fraicheur as fr_
    import jeunes_d_abord as jd_
    jd_.ETAT.update(offres=[], tests=[], ignores=[])  # 09/12 : un « inconnu » ne laisse pas les jeunes d'un appel précédent
    # 09/12 : même seuil que la porte transferts de l'Étape 0 (fraicheur.depasse : Marché périmé dès 6 h, règles du 01/12 et du
    # 02/12) ; inconnu_si_perime (> 6 h) laissait « tester Estrada » au plan court quand le détail disait « Marché trop ancien »
    age_m = auj.age_export_h(donnees, MARCHE, maintenant)
    seuil_m = fr_.porte("basketvibe", "transferts")["marche"]
    perime = (f"inconnu : âge de l'export {MARCHE} illisible, à refaire" if age_m is None else
              f"inconnu : export de {int(age_m)} h, à refaire (Marché périmé dès {seuil_m['max_h']:g} h)" if fr_.depasse(age_m, seuil_m)
              else None)
    if perime is not None:
        return {"inconnu": perime, "offres": [], "tests": [], "decisions": {}}
    if capacite is None:
        return {"inconnu": "inconnu : capacité d'investissement illisible (capacite_invest de gold.finance_health)", "offres": [], "tests": [],
                "decisions": {}}
    if donnees.get("rotation") is None:  # 18/11 : sans rotation, aucun titulaire connu
        return {"inconnu": "inconnu : rotation illisible (minutes de ligue), offres non classées", "offres": [], "tests": [], "decisions": {}}
    if "annonces_actives" in donnees and donnees["annonces_actives"] is None:  # 09/12 : requête lue en échec = inconnu, aucun montant
        return {"inconnu": "inconnu : annonces_actives illisible, aucun plafond d'achat", "offres": [], "tests": [], "decisions": {}}
    projection = None  # 29/12 (utilisateur) : solde projeté de fin de saison, lu avant toute enchère
    if "gold.bv_finance_projection" in donnees:
        if donnees["gold.bv_finance_projection"] is None:
            return {"inconnu": "inconnu : solde projeté illisible (gold.bv_finance_projection), aucun plafond d'achat", "offres": [],
                    "tests": [], "decisions": {}}
        projection = next((x for x in _rows(donnees, "gold.bv_finance_projection") if _f(x.get("balance_end_projected")) is not None), None)
    exclus ={str(x).lower() for x in exclus}
    age_export = auj.age_export_h(donnees, MARCHE, maintenant)
    cases = cases_poste(donnees)
    rev = cases_revente(donnees)
    v_cinq = ventes_cinq(donnees)  # 28/12 : ventes de note voisine pour les joueurs qui entrent dans le cinq
    import jeunes_d_abord as jd0  # 04/12 : fenêtre des 3 h, fin sous 24 h
    fits = fits_au_poste(donnees)
    gain_min = float(o.get("gain_ajustement_min", 1.0))
    titulaires = {}  # 18/11 : titulaire du poste = le plus de minutes de ligue (min_moy) parmi ceux qui ont joué
    for r in _rows(donnees, "rotation"):
        if int(float(r["matchs_joues"] or 0)) > 0 and r.get("ps") is not None:
            t = titulaires.get(r["position"])
            if t is None or float(r["min_moy"] or 0) > float(t["min_moy"] or 0):
                titulaires[r["position"]] = r
    testes = {str(r["player_id"]): potentiel_marche(r) for r in _rows(donnees, "tests_marche")
              if r.get("player_id") and r.get("potentiel")}
    jeune = lambda a: int(o["jeune_age_min"]) <= a <= int(o["jeune_age_max"])  # noqa: E731
    rot_jouee = sorted([r for r in _rows(donnees, "rotation") if int(float(r["matchs_joues"] or 0)) > 0],
                       key=lambda r: (-float(r["min_moy"] or 0), -float(r.get("ps") or 0)))  # égalité de minutes : la meilleure note
    cinq = [str(r["player_id"]) for r in rot_jouee[:5]] if "slot_fit" in donnees and len(rot_jouee) >= 5 else []
    vues, res, a_tester, reventes, hors = set(), [], [], [], []
    AC = o.get("achat_cinq")  # 22/12 (utilisateur) : gain sur le cinq réel, un adulte sort ; ages du relevé d'effectif
    ages_nous = {str(x["player_id"]): int(float(x["age"])) for x in _rows(donnees, "vendre") if x.get("player_id") and _f(x.get("age")) is not None}
    cfg_p = charger_prospective()
    for r in _rows(donnees, "annonces_actives"):
        if r["auction_id"] in vues:
            continue
        if None in (_f(r.get("price_now")), _f(r.get("ps")), _f(r.get("age"))):
            note(r, "ignorer", "prix, note ou âge inconnu")
            continue
        if str(r["name"]).lower() in exclus:
            note(r, "décidé", "enchère déjà décidée (plafond de la décision)")
            continue
        if f"ne pas acheter {str(r['name']).lower()}" in str(refus).lower():
            note(r, "ignorer", "police : ne pas acheter")
            continue  # 19/11 : « ne pas acheter » d'une police des 14 derniers jours
        vues.add(r["auction_id"])
        age, prix, sal = int(float(r["age"])), float(r["price_now"]), _f(r.get("est_weekly_salary"))
        # 19/11 : amélioration = ajustement au poste (gold.bv_slot_fit), jamais la note brute ; gain ≥ gain_ajustement_min sur notre titulaire
        poste = r.get("best_slot") or r["position"]
        f = titulaires.get(poste)
        fit_t = fits.get((str(f["player_id"]), poste)) if f is not None else None
        fit_c = _f(r.get("best_fit"))
        gain_fit = None if fit_t is None or fit_c is None else fit_c - fit_t[1]
        if cinq and fit_c is not None and poste in SLOTS_CINQ:
            # 25/11 : comparé au CINQ réel (5 joueurs aux plus de minutes, meilleure affectation aux emplacements), pas au joueur
            # du poste naturel : un C naturel qui joue PF n'est pas notre titulaire au C.
            gain_fit, occ, occ_fit, _ = gain_cinq(cinq, fits, poste, fit_c)
            f = next((x for x in rot_jouee if str(x["player_id"]) == occ), f)
            fit_t = (f["name"], occ_fit, f.get("position")) if f is not None and occ_fit is not None else fit_t
        # 02/12 (utilisateur) : battre le MEILLEUR de l'effectif au poste (gold.bv_slot_fit), pas le titulaire ni via un glissement du cinq
        meilleur = max(((pid, v) for (pid, s), v in fits.items() if s == poste), key=lambda x: x[1][1], default=None)
        if meilleur is not None and fit_c is not None and gain_fit is not None:
            direct = fit_c - meilleur[1][1]
            if direct < gain_fit:
                gain_fit, fit_t = direct, meilleur[1]
                f = {"player_id": meilleur[0], "name": meilleur[1][0], "ps": next(
                    (x["ps"] for x in _rows(donnees, "rotation") if str(x["player_id"]) == meilleur[0]), meilleur[1][1])}
        reel = gain_cinq_reel(fits, ages_nous, poste, fit_c - prospective.perte_ps(age), int(AC["jeune_age_max"])) \
            if AC and ages_nous and fit_c is not None and poste in SLOTS_CINQ else None
        seuil_g = gain_min
        if reel is not None:
            gain_fit, seuil_g = reel[0] + prospective.perte_ps(age), float(AC["gain_min"])  # déclin retiré juste après
            if reel[1] is not None:
                nom_s, fit_s, pos_s = fits[(reel[1], reel[2])]
                fit_t = (nom_s, fit_s, pos_s)
                f = next((x for x in _rows(donnees, "rotation") if str(x["player_id"]) == reel[1] and x.get("ps") is not None),
                         {"player_id": reel[1], "name": nom_s, "ps": fit_s})
        if gain_fit is not None:  # 21/12 (utilisateur) : vieux = effet direct moins le déclin de la saison (dès 31 ans)
            gain_fit -= prospective.perte_ps(age)
        titulaire = gain_fit is not None and gain_fit >= seuil_g
        if "slot_fit" not in donnees:  # appelant sans la requête slot_fit (anciens rejeux) : note brute, comme avant le 19/11
            f = titulaires.get(r["position"])
            titulaire, gain_fit = f is not None and float(r["ps"]) > float(f["ps"]), None
        pot = testes.get(str(r.get("player_id") or ""))
        PJ = plafond_jeune(r, o, rev, capacite, cases) if jeune(age) else (None, None)  # 04/12 : p75 des ventes, sinon médiane de référence
        g = None if gain_fit is None else round(gain_fit, 2)
        pas_cinq = (f"gain d'ajustement {_virg(gain_fit)} < {_virg(seuil_g)} sur notre meilleur au {poste}" if gain_fit is not None
                    else "gain d'ajustement inconnu")
        if reel is not None:
            pas_cinq = f"{_virg(round(gain_fit, 1))} sur notre cinq réel (il en faut {_virg(seuil_g)})"
        pj_ = None  # 21/12 (utilisateur) : prospective, même méthode que l'académie ; dès age_bascule + 1, effet direct seul
        if not titulaire and age <= int(cfg_p["age_bascule"]):
            pj_ = prospective_de(donnees, r, pot or ("high" if jeune(age) else int(cfg_p["potentiel_inconnu"])), cfg_p)
            if pj_ is not None and not jeune(age):
                pas_cinq += " ; prospective (potentiel inconnu, supposé) " + prospective.texte(pj_)
        if not titulaire and not jeune(age):
            # 25/11 : remplaçant adulte = jamais un « gain de banc » ; seulement une revente à prix très bas (motif_achat, cas c)
            if o.get("revente") and "revente" in o.get("motif_achat", []):  # 03/12 (utilisateur) : revente rétablie sous conditions
                c = candidat_revente(r, o, cases_revente(donnees), sal, prix)
                if c is not None:
                    reventes.append(dict(c, fin=_dt(r.get("ends_paris")), capacite=float(capacite), age_export_h=age_export,
                                         aid=r["auction_id"], gain_fit=g))
                    note(r, "ignorer", "revente : budget ou marge insuffisants (règle du 03/12)", motif="revente", gain=g)
                else:
                    note(r, "ignorer", pas_cinq + " ; pas une revente (règle du 03/12)", gain=g)
                continue
            case = case_du_poste(cases, r["position"], r["ps"], r["age"])
            if prix > auj.PRIX_NON_SIGNIFICATIF and motif_achat(o, None, age, None, prix, case, sal, capacite) == "revente":  # prix 0 = inconnu (18/11)
                x = plafond_revente(case, capacite, sal, o)
                med = float(case["median"])
                net = revente_nette(case, sal, o)
                res.append({"type": "revente", "nom": r["name"], "poste": r["position"], "age": age, "note": float(r["ps"]), "prix": prix,
                            "mediane": med, "p25": float(case["p25"]), "p75": float(case["p75"]), "n_case": int(float(case["n"])),
                            "fin": _dt(r.get("ends_paris")), "mini": _f(case.get("mini")), "maxi": _f(case.get("maxi")),
                            "gain": med - prix, "capacite": float(capacite), "salaire": sal, "age_export_h": age_export, "max": x,
                            "revente_nette": net, "marge_au_max": net - x, "marge_au_prix": net - prix, "aid": r["auction_id"], "gain_fit": g})
            note(r, "ignorer", pas_cinq + " ; pas une revente", gain=g)
            continue  # remplaçant adulte : jamais d'enchère hors revente (règles du 18/11 et du 25/11)
        if not titulaire and jeune(age) and pot in (None, "high", "solid") and pj_ is not None and not pj_["garder"]:
            raison = ("ne pas tester : même High, il ne vaut pas le coup, " if pot is None else "il ne vaut pas le coup, ") + prospective.texte(pj_)
            if jd0.finit_sous_24h(_dt(r.get("ends_paris")), maintenant):
                hors.append({"nom": r["name"], "age": age, "verdict": "ignorer", "plafond": PJ[0], "source_plafond": PJ[1], "raison": raison})
            note(r, "ignorer", raison, PJ[0], "jeune", g)
            continue
        if not titulaire and pot is None:
            profil_ok = r.get("height_cm") is not None and r["position"] in auj.PLAGE_TAILLE and auj.verdict_prospect(
                {"position": r["position"], "age": age, "height_cm": r["height_cm"]})[0] == "tester"
            rentable, pas_rentable = test_rentable(o, PJ[0], prix) if jeune(age) else (True, None)
            if prix <= float(capacite) - (sal or 0) and profil_ok and not rentable:  # 10/12 (utilisateur) : test perdu s'il ne vaut pas le coup
                if jd0.finit_sous_24h(_dt(r.get("ends_paris")), maintenant):
                    hors.append({"nom": r["name"], "age": age, "verdict": "ignorer", "plafond": PJ[0], "source_plafond": PJ[1], "raison": pas_rentable})
                note(r, "ignorer", pas_rentable, PJ[0], "jeune", g)
            elif prix <= float(capacite) - (sal or 0) and profil_ok:
                a_tester.append({"type": "tester", "nom": r["name"], "poste": r["position"], "age": age, "note": float(r["ps"]),
                                 "taille": int(float(r["height_cm"])), "prix": prix, "fin": _dt(r.get("ends_paris")),
                                 "cout": float(o["cout_test"]), "age_export_h": age_export,
                                 "tsp_max": _f(r.get("tsp_max")) or float(r["ps"]), "besoin": _f(r.get("besoin_poste")) or 0.0,
                                 "plafond": PJ[0], "source_plafond": PJ[1], "aid": r["auction_id"]})
                note(r, "ignorer", "test : limite du jour", PJ[0], "jeune", g)  # remplacé par « tester » s'il est retenu
            elif jeune(age):  # 04/12 : une ligne par jeune de 16 à 18 ans, même ignoré
                taille_ok = r.get("height_cm") is not None and r["position"] in auj.PLAGE_TAILLE and auj.verdict_prospect(
                    {"position": r["position"], "age": age, "height_cm": r["height_cm"]})[0] == "tester"
                raison = "prix au-dessus de la capacité" if taille_ok else "taille hors plage du poste ou inconnue"
                if jd0.finit_sous_24h(_dt(r.get("ends_paris")), maintenant):
                    hors.append({"nom": r["name"], "age": age, "verdict": "ignorer", "plafond": PJ[0], "source_plafond": PJ[1], "raison": raison})
                note(r, "ignorer", raison, PJ[0], "jeune", g)
            else:
                note(r, "ignorer", pas_cinq, gain=g)
            continue
        if not titulaire and pot not in ("high", "solid"):  # 09/12 (utilisateur) : Solid se mise comme High ; Decent/Fair : ignorer
            if jd0.finit_sous_24h(_dt(r.get("ends_paris")), maintenant):
                hors.append({"nom": r["name"], "age": age, "verdict": "ignorer", "plafond": PJ[0], "source_plafond": PJ[1],
                             "raison": f"test {pot} connu, ni enchère ni nouveau test"})
            note(r, "ignorer", f"test {pot} connu, ni enchère ni nouveau test", PJ[0], "jeune", g)
            continue  # test connu Low / Decent : ni enchère ni nouveau test
        if not titulaire:  # 04/12 : jeune High du marché = plafond du code (p75 comparables), pas la médiane de la case
            pj = PJ[0]
            if pj is None or prix > pj:
                raison = "prix de référence inconnu" if pj is None else "prix au-dessus du plafond"
                if jd0.finit_sous_24h(_dt(r.get("ends_paris")), maintenant):
                    hors.append({"nom": r["name"], "age": age, "verdict": "ignorer", "plafond": pj, "source_plafond": PJ[1], "raison": raison})
                note(r, "ignorer", raison, pj, "jeune", g)
                continue
            res.append({"type": "jeune", "nom": r["name"], "poste": r["position"], "age": age, "note": float(r["ps"]), "prix": prix,
                        "fin": _dt(r.get("ends_paris")), "gain": pj - prix, "capacite": float(capacite), "salaire": sal,
                        "age_export_h": age_export, "potentiel": pot, "max": pj, "source_plafond": PJ[1], "aid": r["auction_id"], "gain_fit": g})
            continue
        case = case_cinq(v_cinq, cases, r, o, (maintenant or heure_paris.paris()).date()) if titulaire else case_du_poste(cases, r["position"], r["ps"], r["age"])
        if case is None or int(float(case["n"])) < int(o["case_min_ventes"]):
            note(r, "ignorer", f"prix inconnu : moins de {o['case_min_ventes']} ventes au poste", gain=g)
            continue  # 19/11 : moins de case_min_ventes ventes au poste = prix inconnu, aucune ligne
        med = float(case["median"])
        base = {"nom": r["name"], "poste": r["position"], "age": age, "note": float(r["ps"]), "prix": prix, "mediane": med,
                "p25": float(case["p25"]), "p75": float(case["p75"]), "n_case": int(float(case["n"])), "fin": _dt(r.get("ends_paris")),
                "mini": _f(case.get("mini")), "maxi": _f(case.get("maxi")),
                "gain": med - prix, "capacite": float(capacite), "salaire": sal, "age_export_h": age_export}
        x = enchere_max(case, capacite, sal)
        if titulaire:
            x = plafond_renfort(x, case, gain_fit, capacite, o)
        if x is None or prix > x:  # prix relu au-dessus de l'enchère max : ligne supprimée
            ref = f"{base['n_case']} ventes de même poste et de note voisine" if case.get("fenetre") else "de la tranche"
            note(r, "ignorer", f"prix au-dessus de l'enchère max ({'médiane' if x is None or x <= med else 'relevée pour un renfort, au-dessus de la médiane'} {'des ' if case.get('fenetre') else ''}{ref})", x, "amélioration" if titulaire else "jeune", g)
            continue
        if titulaire:
            res.append(dict(base, type="amélioration", faible=f["name"], faible_note=float(f["ps"]), max=x, slot=poste, fit=fit_c,
                            faible_fit=fit_t and fit_t[1], gain_fit=gain_fit, cinq_reel=reel is not None, aid=r["auction_id"],
                            cout_point=x / gain_fit if gain_fit else None))
        else:
            res.append(dict(base, type="jeune", potentiel=pot, max=x, aid=r["auction_id"], gain_fit=g))
    import jeunes_d_abord as jd  # 04/12 : jeunes d'abord (fenêtre 3 h / 70 %, TSP max puis besoin de poste)
    tests, ignores = jd.choisir_tests(a_tester, o, capacite, maintenant, jd.ETAT["academie"])
    rv = choisir_revente(reventes, o, capacite, res, donnees, maintenant, cinq) if reventes else {"offres": [], "bloque": None}
    # 09/12 : max_offres appliqué ici (avant : par chaque lecteur), pour que toutes les sorties lisent la même liste
    offres = jd.trier_offres(sorted(res, key=lambda x: -x["gain"]) + rv["offres"], o, capacite)[:int(o.get("max_offres", 99))]
    ignores = ignores + hors
    refus_solde = {}  # 29/12 (utilisateur) : solde projeté négatif, enchères cumulées comprises = aucune enchère proposée
    if projection is not None:
        reste, gardees, fin = _f(projection["balance_end_projected"]), [], str(projection.get("season_end") or "")
        quand = f" au {fin[8:10]}/{fin[5:7]}" if len(fin) >= 10 else ""
        for x in offres:
            apres = reste - float(x.get("max") or 0)
            if apres < 0:
                refus_solde[x["aid"]] = f"solde projeté{quand} négatif avec cette enchère ({auj.montant(apres)}) : aucune enchère"
                continue
            reste = apres
            gardees.append(x)
        offres = gardees
    jd.ETAT.update(offres=offres, tests=tests, ignores=ignores)
    gardes = {x.get("aid") for x in offres}
    a = o.get("amelioration", {})
    def rangee(x):
        return {"auction_id": x.get("aid"), "name": x["nom"], "position": x.get("poste"), "age": x.get("age"), "ps": x.get("note"),
                "price_now": x.get("prix"), "ends_paris": x.get("fin")}
    for x in res + rv["offres"]:
        if x.get("aid") in gardes:
            continue
        r_ = rangee(x)
        pourquoi = (f"amélioration : {a.get('par_jour', 1)} par jour au plus, ou plafond > {float(a.get('part_capacite', 0.25)):.0%} de la capacité"
                    if x["type"] == "amélioration" else f"au-delà de {o.get('max_offres')} offres par jour")
        note(r_, "ignorer", refus_solde.get(x.get("aid"), pourquoi), x.get("max"), x["type"], x.get("gain_fit"))
    for x in reventes:
        if x.get("aid") not in gardes and rv.get("bloque"):
            dec[x["aid"]]["raison"] = rv["bloque"]
    for x in offres + tests:
        if x.get("aid") not in dec:
            note(rangee(x), "ignorer", None)
    for x in offres:
        dec[x["aid"]].update(decision="acheter", plafond=None if x.get("max") is None else round(float(x["max"])), motif=x["type"], raison=None)
        if dec[x["aid"]].get("gain_fit") is None and x.get("gain_fit") is not None:  # 28/12 : « Gain dans notre cinq » du tableau Transferts
            dec[x["aid"]]["gain_fit"] = round(float(x["gain_fit"]), 2)
    for t in tests:
        dec[t["aid"]].update(decision="tester", plafond=None if t.get("plafond") is None else round(float(t["plafond"])), motif="jeune", raison=None)
    for i in ignores:  # fenêtre des 3 h, prix > 70 % du plafond, limite de tests : la raison dite au plan court
        aid = next((k for k, v in dec.items() if v["nom"] == i["nom"] and v["decision"] == "ignorer"), None)
        if aid is not None and i.get("raison"):
            dec[aid]["raison"] = i["raison"]
    return {"inconnu": None, "offres": offres, "tests": tests, "revente_bloquee": rv["bloque"],
            "decisions": dec}


def capacite_restante(donnees, S, maintenant):
    """Capacité (18/11, règle de l'utilisateur) : capacite_invest de gold.finance_health moins les enchères décidées encore ouvertes,
    jamais le solde ; None si illisible. 09/12 : un seul calcul, lu par le plan et la police du passage quotidien."""
    import aujourdhui as auj
    cap = next((r.get("capacite_invest") for r in auj.lignes_de(donnees, "gold.finance_health")), None)
    if cap in (None, ""):
        return None
    ouvertes = [c for c in (S or {}).get("cibles", []) if c.get("fin") is None or c["fin"] > maintenant]
    return float(cap) - sum(float(c["max"]) for c in ouvertes)


def potentiel_marche(r) -> str:
    """09/12 : potentiel d'un test du marché. L'API rend potential_bucket « decent » pour Solid (3 étoiles) comme pour Fair (2 étoiles) ;
    les étoiles tranchent : 4 et plus = high, 3 = solid, sinon le bucket (decent, low)."""
    b = str(r.get("potentiel") or "").strip().lower()
    e = _f(r.get("etoiles"))
    if b == "high" or (e is not None and e >= 4):
        return "high"
    return "solid" if e == 3 else b


def decisions_achat(donnees, capacite, S=None, maintenant=None, o=None) -> dict:
    """09/12 (utilisateur) : LA décision d'achat de chaque annonce du Marché (offres_du_jour), avec les mêmes décidés et refus de police
    que le plan : {"inconnu": texte ou None, "decisions": {auction_id: {...}}}. Lue par le plan court (lignes Transferts, ligne 🟥), la
    table « Qui acheter » du détail et les candidats de la police du passage quotidien."""
    S = S or {}
    of = offres_du_jour(donnees, o or charger_offres(), capacite, maintenant, [c["nom"] for c in S.get("cibles", [])], S.get("refus_police", ""))
    return {"inconnu": of["inconnu"], "decisions": of.get("decisions", {})}


VENTES_A_VALIDER = "vente remplaçable : règle non écrite — à valider ; les ventes suivent la rotation à 2 joueurs par poste (ligne Transferts)"


def ventes_a_valider(o=None) -> bool:
    """10/12 (utilisateur) : garde unique des ventes « remplaçables » (aujourdhui.vendre_remplacable, ventes_du_jour, table « Qui
    vendre »). Vrai tant que offres.vente_remplacable du yaml ne vaut pas « validee » : aucune ligne de vente nulle part."""
    o = charger_offres() if o is None else o
    return str(o.get("vente_remplacable", "a_valider")).strip().lower() != "validee"


def ventes_du_jour(donnees, o, tolerance, police="", bilan=None) -> list:
    """Joueurs à vendre pour profit : hors rotation (moyenne ≤ minutes_hors_rotation sur les matchs_rotation derniers matchs de
    ligue), écart de force avec son remplaçant ≤ tolérance du bloc 4, prix attendu = médiane de sa case (case ≥ case_min_ventes
    ventes) ; prix payé connu (gold.bv_transfer_history, bought_by_me) : profit ≥ vente_marge_profit, sinon « prix d'achat
    inconnu, profit non calculé » et la vente reste proposée ; jamais « ne pas vendre <nom> » de la police du jour, jamais déjà en vente ; l'effectif reste
    ≥ minimum_effectif. Triés par prix attendu décroissant."""
    import aujourdhui as auj
    import que_faire_blocs as qfb
    bilan = {} if bilan is None else bilan
    compte = lambda r: bilan.__setitem__(r, bilan.get(r, 0) + 1)  # noqa: E731
    if tolerance is None:
        bilan["tolérance du bloc 4 non lue"] = 0
        return []
    cases = cases_poste(donnees)
    fits = fits_au_poste(donnees)
    rot = {str(r["player_id"]): r for r in _rows(donnees, "rotation")}
    titulaires = {}  # même règle que les offres : le plus de minutes de ligue au poste
    for r in rot.values():
        if int(float(r.get("matchs_joues") or 0)) > 0:
            t = titulaires.get(r["position"])
            if t is None or float(r["min_moy"] or 0) > float(t["min_moy"] or 0):
                titulaires[r["position"]] = r
    testes = {str(r["player_id"]): str(r["potentiel"]).strip().lower() for r in _rows(donnees, "tests_marche")
              if r.get("player_id") and r.get("potentiel")}
    joueurs = _rows(donnees, "vendre")
    achats = {str(r["player_id"]): float(r["fee"]) for r in _rows(donnees, "prix_achat") if _f(r.get("fee")) and float(r["fee"]) > 0}
    res = []
    bilan["_n"] = len(joueurs)
    for j in joueurs:
        pid, poste, m = str(j["player_id"]), j["position"], rot.get(str(j["player_id"]))
        # 19/11 : remplaçant pris au même poste, par l'ajustement au poste (gold.bv_slot_fit), jamais la note brute
        autres = [(nf[1], nf[0]) for (p, s), nf in fits.items() if s == poste and p != pid and nf[2] == poste]
        moi = fits.get((pid, poste))
        r = {} if moi is None or not autres else {"replacement_name": max(autres)[1], "gap": moi[1] - max(autres)[0]}
        if "slot_fit" not in donnees:  # appelant sans la requête slot_fit (anciens rejeux) : gold.bv_sell_replacement
            r = next((x for x in _rows(donnees, "gold.bv_sell_replacement") if str(x["player_id"]) == pid), {})
        if auj.vrai(j.get("on_transfer_list")):
            compte("déjà en vente")
            continue
        if m is None:
            compte("minutes de ligue absentes")
            continue
        if float(m["min_moy"]) > float(o["minutes_hors_rotation"]):
            compte("en rotation")
            continue
        if r.get("gap") is None or float(r["gap"]) > float(tolerance):
            compte("remplaçant trop faible ou absent")
            continue
        if f"ne pas vendre {str(j['name']).lower()}" in str(police).lower():
            compte("« ne pas vendre » de la police")
            continue
        age = int(float(j["age"]))  # règle 14 (19/11) : 16-18 ans non titulaire vendu seulement si test connu Low ou Decent
        if int(o["jeune_age_min"]) <= age <= int(o["jeune_age_max"]) and (titulaires.get(poste) or {}).get("player_id") != j["player_id"] \
                and testes.get(pid) not in ("low", "decent"):
            compte("jeune de 16 à 18 ans sans test Low ou Decent")
            continue
        case = case_du_poste(cases, poste, j["ps"], j["age"])
        if case is None or int(float(case["n"])) < int(o["case_min_ventes"]):
            compte(f"prix inconnu (moins de {o['case_min_ventes']} ventes à au moins une enchère au poste)")
            continue
        prix = float(case["median"])  # prix attendu = médiane de la case
        paye = achats.get(str(j["player_id"]))
        profit = None if paye is None else (prix - paye) / paye
        if profit is not None and profit < float(o["vente_marge_profit"]):
            compte("profit insuffisant")
            continue
        res.append({"type": "vente", "nom": j["name"], "poste": j["position"], "age": int(float(j["age"])), "note": float(j["ps"]),
                    "prix": prix, "mediane": prix, "salaire": _f(j.get("salary")), "n_case": int(float(case["n"])), "min_moy": float(m["min_moy"]),
                    "mini": _f(case.get("mini")), "maxi": _f(case.get("maxi")),
                    "remplacant": r.get("replacement_name"), "ecart": float(r["gap"]), "tolerance": float(tolerance), "gain": prix,
                    "prix_achat": paye, "profit": profit})
    places = max(0, len(joueurs) - int(o["minimum_effectif"]))
    if res and not places:
        bilan["minimum d'effectif atteint"] = len(res)
    return sorted(res, key=lambda x: -x["gain"])[:places]


def _m(x) -> str:
    return f"{x:,.0f}".replace(",", " ")


def _virg1(v) -> str:
    return f"{float(v):.1f}".replace(".", ",")


def _fourchette(x) -> str:
    """19/11 : « , fourchette min à max » des ventes comparables du poste ; vide si inconnue."""
    return "" if x.get("mini") is None or x.get("maxi") is None else f", fourchette {_m(x['mini'])} à {_m(x['maxi'])}"


def texte_transfert(x, o) -> str:
    """Ligne d'une offre ou d'une vente : nom, poste, âge, note, prix, médiane de la case, type, fin, seuils du yaml, règle 2, police."""
    from police import SEUIL_GROS_MONTANT
    qui = f"{x['nom']} ({x['poste']}, {x['age']} ans, note {_virg(x['note'])})"
    if x["type"] == "vente":
        t = (f"vente : {qui}, prix attendu {_m(x['prix'])}, médiane du poste {_m(x['mediane'])}{_fourchette(x)} "
             f"({x['n_case']} ventes à au moins une enchère ≥ {o['case_min_ventes']}) ; "
             f"{_virg(x['min_moy'])} min en moyenne sur {o['matchs_rotation']} matchs de ligue (≤ {_virg(o['minutes_hors_rotation'])}), "
             f"écart avec {x['remplacant']} {_virg(x['ecart'])} (tolérance {_virg(x['tolerance'])}) ; "
             + ("prix d'achat inconnu, profit non calculé" if x.get("prix_achat") is None else
                f"profit {x['profit'] * 100:.0f} % sur le prix payé {_m(x['prix_achat'])} (≥ {o['vente_marge_profit'] * 100:.0f} %)")
             + " ; fin : annonce à créer" + (f' ; libère {_m(x["salaire"])} de salaire hebdomadaire' if x.get("salaire") is not None else ""))
    else:
        if x["type"] == "amélioration" and x.get("gain_fit") is None:
            seuil = (f"note > {_virg(x['faible_note'])} de {x['faible']} (notre titulaire au poste, le plus de minutes sur {o['matchs_rotation']} matchs de ligue ; ajustement au poste non lu) ; "
                     f"max = médiane de la tranche {_m(x['mediane'])} (même âge, jamais au-dessus) ; capacité {_m(x['capacite'])} : vérifie la somme des plafonds")
        elif x["type"] == "amélioration" and x.get("cinq_reel"):  # 22/12 (utilisateur)
            seuil = (f"{_virg1(x['gain_fit'])} sur la somme de notre cinq (≥ {_virg1(o['achat_cinq']['gain_min'])}), {x['faible']} sort du cinq ; "
                     f"max = médiane de la tranche {_m(x['mediane'])} (jamais au-dessus) ; capacité {_m(x['capacite'])}, une semaine de charges gardée")
        elif x["type"] == "amélioration":
            seuil = (f"ajustement {x['slot']} {_virg(x['fit'])} contre {_virg(x['faible_fit'])} pour {x['faible']} (notre titulaire au poste, le plus "
                     f"de minutes sur {o['matchs_rotation']} matchs de ligue), gain {_virg1(x['gain_fit'])} (≥ {_virg1(o.get('gain_ajustement_min', 1.0))}), "
                     f"coût par point gagné {_m(x['cout_point'])} (enchère max / gain) ; max = médiane de la tranche {_m(x['mediane'])} (même âge, jamais au-dessus) ; capacité {_m(x['capacite'])} : vérifie la somme des plafonds")
        elif x["type"] == "jeune":
            pot = {"solid": "Solid", "high": "High"}.get(str(x.get("potentiel") or ""), "High")  # 09/12 : Solid se mise aussi
            ref = (f"max = médiane de la tranche {_m(x['mediane'])} (même âge, jamais au-dessus)" if x.get("mediane") is not None
                   else f"max = plafond du jeune {_m(x['max'])} ({x.get('source_plafond') or 'comparables'})")  # 04/12 : plafond_jeune, sans médiane
            seuil = (f"remplaçant {o['jeune_age_min']}-{o['jeune_age_max']} ans, test de potentiel connu {pot} ; "
                     f"{ref} ; capacité {_m(x['capacite'])} : vérifie la somme des plafonds")
        elif x.get("remise") is not None:  # 03/12 : revente rétablie sous conditions
            rv = o["revente"]
            seuil = (f"REVENTE (n'entre pas dans le cinq), marge {_m(x['marge_au_max'])} à l'enchère max (≥ {_m(float(rv['marge_min']))}) : "
                     f"revente nette {_m(x['revente_nette'])} = p25 {_m(x['p25'])} ({x['n_case']} ventes {x['poste']} {x['tranche']} ans, "
                     f"note {_virg(x['note'])} ± {_virg(x['fenetre']) if x.get('fenetre') is not None else '?'}, sur "
                     f"{rv['jours']} j, ≥ {rv['min_ventes']}) × {_virg(1 - float(o.get('taxe_vente', 0.05)))} − salaire {_m(x['salaire'])} × "
                     f"{rv['semaines_salaire']} sem. ; max = min(revente nette / {_virg(rv['marge_enchere'])}, budget de revente {_m(x['budget'])}) ; "
                     f"si gagnée : remettre en vente le {x['remise']:%d/%m}")
        elif x.get("revente_nette") is not None:  # 25/11 : revente étiquetée, marge après taxe et salaire
            seuil = (f"REVENTE (n'entre pas dans le cinq) : revente nette {_m(x['revente_nette'])} = médiane {_m(x['mediane'])} × "
                     f"{_virg(1 - float(o.get('taxe_vente', 0.05)))} − salaire {_m(x['salaire'])} × {_virg(o.get('revente_semaines', 1))} sem. ; "
                     f"marge {_m(x['marge_au_max'])} à l'enchère max, {_m(x['marge_au_prix'])} au prix actuel ; "
                     f"max = min(revente nette / {_virg(o['revente_marge'])}, capacité {_m(x['capacite'])} − salaire {_m(x['salaire'])})")
        else:
            seuil = (f"case de {x['n_case']} ventes (≥ {o['case_min_ventes']}), prix ≤ p25 {_m(x['p25'])}, médiane ≥ {_virg(o['revente_marge'])} × prix ; "
                     f"max = min(médiane / {_virg(o['revente_marge'])}, capacité {_m(x['capacite'])} − salaire {_m(x['salaire'])})")
        fin = f"{x['fin']:%d/%m %H:%M}" if x.get("fin") else "inconnue"
        import aujourdhui as auj
        age = x.get("age_export_h")
        age = f"export du Marché de {age:.0f} h" if age is not None else "âge de l'export du Marché illisible"
        prix = (f"prix inconnu (aucune enchère, {age})" if x["prix"] <= auj.PRIX_NON_SIGNIFICATIF  # 18/11 : « à 0 » = inconnu
                else f"à {_m(x['prix'])} ({age})")
        med = f" ; médiane du poste {_m(x['mediane'])}{_fourchette(x)}" if x.get("mediane") is not None else ""  # jeune : plafond_jeune, sans médiane
        t = f"{x['type']} : {qui}, enchère max {_m(x['max'])}, {prix}{med} ; {seuil} ; fin {fin}"
    t += " — proposition seulement (règle 2)"
    if max(x["prix"], x.get("max") or 0) > SEUIL_GROS_MONTANT["basketvibe"]:
        t += " — police d'abord : dossier.py puis agent police"
    return t


def texte_test_marche(x, o) -> str:
    """18/11 : « tester le potentiel (25 000) » d'un 16-18 ans du Marché sans test connu ; seul High justifie une enchère."""
    fin = f"{x['fin']:%d/%m %H:%M}" if x.get("fin") else "inconnue"
    return (f"pas d'enchère avant le test ; Police : ne pas acheter — tester le potentiel ({_m(x['cout'])}) : {x['nom']} ({x['poste']}, {x['age']} ans, {x['taille']} cm, note {_virg(x['note'])}), "
            f"fin {fin} ; taille dans la plage du poste (règle de signature d'académie) ; seul « High » justifie une enchère "
            f"(au plus {o['tests_par_jour']} test{'s' if int(o['tests_par_jour']) > 1 else ''} et {_m(float(o['tests_budget']))} par jour) — proposition seulement (règle 2)")


def texte_aucune_vente(bilan) -> str:
    """« Ventes : aucune à proposer (N joueurs évalués, raison) » ; raisons triées par nombre de joueurs écartés."""
    n = bilan.get("_n", 0)
    raisons = sorted(((k, v) for k, v in bilan.items() if k != "_n"), key=lambda x: -x[1])
    r = " ; ".join(k if not v else f"{k} : {v}" for k, v in raisons) or "aucun joueur dans l'effectif lu"
    return f"Ventes : aucune à proposer ({n} joueur{'s' if n > 1 else ''} évalué{'s' if n > 1 else ''}, {r})"


def _refus_achat(refus) -> list:
    """Noms des « ne pas acheter <nom> » (verdicts police valides) ; liste vide sans verdict."""
    import re
    noms = []
    for m in re.findall(r"ne pas acheter ([^\n;]+)", str(refus).lower()):
        m = re.split(r"\s+à\s+\d|[*:()—]", m)[0].strip(" .,")  # 24/11 : jamais de « ** », de prix ou de motif dans le nom
        noms.append(" ".join(w if w in PARTICULES else w.capitalize() for w in m.split()))
    return [n for n in noms if n]


PARTICULES = ("de", "du", "des", "da", "dos", "van", "von", "der", "la", "le", "di")


def texte_aucun_achat(noms, base=None) -> str:
    """23/11 : quand la police refuse toutes les offres, jamais le silence — la ligne nomme les refusés et cite le fichier police."""
    police = sorted((Path(base) if base else RACINE / "outputs" / "basketvibe").glob("police-*.md"))
    lien = f" — {lien_fiche_police(police[-1].name)}" if police else ""
    return f"Achats : aucun recommandé (police : {', '.join(noms)} → ne pas acheter){lien}"


def lien_brief_transferts(jour, base=None) -> str:
    """30/11 : lien du brief Transferts du jour (`briefs/<jour>-transferts.md`) ; chaîne vide s'il n'existe pas."""
    nom = f"{jour.isoformat()}-transferts.md"
    return lien_fiche(nom) if ((Path(base) if base else RACINE / "outputs" / "basketvibe") / "briefs" / nom).exists() else ""


def lien_fiche_police(nom) -> str:
    chemin = f"outputs/basketvibe/{nom}"
    return f"[{chemin}]({LIEN_FICHE}{chemin})"  # 25/11 : lien markdown complet sur main (liens.md)


def lignes_transferts(donnees, capacite, tolerance, police="", maintenant=None, o=None, exclus=(), refus="") -> list:
    """Lignes « Transferts » de l'état par événement : `max_offres` offres et `max_ventes` ventes au plus, triées par gain attendu ;
    Marché périmé : une ligne « inconnu » à la place des offres. Le bloc 4 lit ces mêmes lignes. `refus` : verdicts « ne pas vendre /
    ne pas acheter » des polices des 14 derniers jours (aujourdhui_sources.lire_refus_police)."""
    o = o or charger_offres()
    of = offres_du_jour(donnees, o, capacite, maintenant, exclus, refus)
    bilan = {}
    ventes = [] if ventes_a_valider(o) else ventes_du_jour(donnees, o, tolerance, f"{police}\n{refus}", bilan)[:int(o["max_ventes"])]
    choix = of["offres"][:int(o["max_offres"])] + ventes
    ligne = lambda i, prochain, consigne: {"id": i, "type": "transfert", "evenement": "transferts", "etat": None, "prochain": prochain,
                                           "rates": [], "echeance": None, "consigne": consigne, "age_h": None, "priorite": 2,
                                           "action": True, "defauts": []}
    res = [ligne("offres-inconnu", "offre", f"offres du Marché : {of['inconnu']}")] if of["inconnu"] else []
    if of.get("revente_bloquee"):  # 03/12 : jamais de silence sur une revente bloquée (arrêt, positions, budget)
        res.append(dict(ligne("revente-bloquee", "offre", of["revente_bloquee"]), action=False, priorite=3))
    offres = sorted(of["offres"][:int(o["max_offres"])], key=lambda x: -x["gain"])
    somme = sum(x["max"] for x in offres if x["type"] != "revente")  # 03/12 : la revente ne prend que la capacité restante
    if capacite is not None and offres and somme > float(capacite):  # 18/11 : plafonds additionnés > capacité (02/12 : dès une offre)
        cumul, tient = 0.0, []
        for x in (y for y in offres if y["type"] != "revente"):
            if cumul + x["max"] <= float(capacite):
                cumul += x["max"]
                tient.append(x["nom"])
        ordre = ", ".join(f"{i}. {x['nom']} (max {_m(x['max'])})" for i, x in enumerate((y for y in offres if y["type"] != "revente"), 1))
        res.append(dict(ligne("offres-priorite", "offre",
                              f"priorité : plafonds additionnés {_m(somme)} > capacité {_m(float(capacite))} ; enchéris dans cet ordre "
                              f"(gain attendu) : {ordre} ; tiennent ensemble à leur plafond : {', '.join(tient) or 'aucune'} ; "
                              "chaque enchère gagnée retire son prix de la capacité et baisse les plafonds suivants"), priorite=1))
    noms_refus = _refus_achat(refus)
    if not of["offres"] and not of["inconnu"] and noms_refus and not exclus:  # 23/11 ; 30/11 : pas si une cible est décidée
        res.append(dict(ligne("achats-aucun", "offre", texte_aucun_achat(noms_refus)), action=False, priorite=3))
    if not ventes:  # 18/11 : jamais de silence sur les ventes ; 30/11 : avec le brief Transferts du jour qui en donne les raisons
        jour = (maintenant or heure_paris.paris().replace(tzinfo=None)).date()
        lien = lien_brief_transferts(jour)
        texte = VENTES_A_VALIDER if ventes_a_valider(o) else texte_aucune_vente(bilan) + (f" — raisons : {lien}" if lien else "")
        res.append(dict(ligne("ventes-a-valider" if ventes_a_valider(o) else "ventes-aucune", "vente", texte), action=False, priorite=3))
    return res + [ligne(f"{x['type']}-{x['nom']}", x["type"] if x["type"] == "vente" else "offre", texte_transfert(x, o))
                  for x in sorted(choix, key=lambda x: -x["gain"])] \
        + [ligne(f"tester-{x['nom']}", "offre", texte_test_marche(x, o)) for x in of.get("tests", [])]


class _Champs(dict):
    def __missing__(self, k):
        return "{" + k + "}"


def agents_a_lancer(etats, cfg=None, base=None, jour=None, dossier_agents=None, manquants=()) -> list:
    """P3 (17/11) : agents à lancer pour les états du jour, lus dans la table `agents` de la config (état → agent → sortie).
    Une ligne d'état (action vraie) prend la première ligne de table dont chaque clé type / genre / prochain lui est égale.
    Agent null : rien. Résultat, une entrée par lancement prévu : {agent, id, evenement, sortie (relative à `base`), consigne,
    avant, statut, raison} ; statut « a_lancer », « deja_fait » (sortie présente et non vide : pas de relance) ou « refus »
    (agent absent de .claude/agents, plafond d'agents d'analyse du passage atteint), avec sa raison."""
    cfg = cfg or charger_config()
    base = Path(base) if base else RACINE / "outputs" / "basketvibe"
    if jour is None:
        from heure_paris import paris
        jour = paris().date()
    dossier_agents = Path(dossier_agents) if dossier_agents else RACINE / ".claude" / "agents"
    hors = set(cfg.get("agents_hors_plafond", []))
    plafond, n, res = cfg.get("agents_plafond"), 0, []
    for l in etats:
        if not l.get("action"):
            continue
        r = next((r for r in cfg.get("agents", []) if all(l.get(k) == r[k] for k in ("type", "genre", "prochain") if k in r)), None)
        if not r or not r.get("agent"):
            continue
        champs = _Champs(l, jour=jour.isoformat())
        sortie = r["sortie"].format_map(champs)
        perimee = r["agent"] == "tactique" and l.get("perimee") and l.get("fiche")  # 16/12 (point 1) : régénérée à la même place
        if perimee:
            sortie = l["fiche"]
        # 02/12 (étape 1b) : type, genre et clé portés par l'entrée (passage_quotidien : validation des fiches, amical par le code)
        e = {"agent": r["agent"], "id": l.get("id"), "type": l.get("type"), "genre": l.get("genre"), "cle": l.get("cle"),
             "evenement": l.get("evenement"), "sortie": sortie,
             "consigne": " ; ".join(x for x in (l.get("consigne"), l.get("test"), r.get("consigne", "").format_map(champs)) if x),
             "avant": r.get("avant"), "statut": "a_lancer", "raison": None}
        if perimee:
            e.update(perimee=l["perimee"], effectif_avant=l.get("effectif_fiche"))
        f = base / sortie
        brief_a = dernier_brief_academie(base) if r["agent"] == "academie" else None
        if brief_a and l.get("arrivee") is not None and brief_a[0] >= l["arrivee"].date():  # 22/11 : rapport plus récent que le dernier brief ?
            e.update(statut="deja_fait", sortie=f"briefs/{brief_a[1]}",  # 25/11 : cite le fichier existant, jamais la sortie du jour
                     raison=f"brief académie du {brief_a[0]:%d/%m} postérieur au rapport ({brief_a[1]})")
        elif not perimee and f.is_file() and f.stat().st_size > 0:  # 16/12 : la fiche périmée présente est celle à remplacer
            e.update(statut="deja_fait", raison=f"sortie déjà présente ({sortie})")
        elif r["agent"] == "rapport_entrainement" and l.get("fiche"):  # 15/12 : un rapport par traitement, pas un par jour (jours_decision 7)
            e.update(statut="deja_fait", sortie=l["fiche"], raison=f"rapport de la semaine déjà écrit ({l['fiche']})")
        elif fraicheur.porte_agent(r["agent"], l.get("genre")) in fraicheur.portes_fermees(manquants):  # 30/11 : porte de fraîcheur
            e.update(statut="refus", raison=fraicheur.raison(manquants, fraicheur.porte_agent(r["agent"], l.get("genre"))))
        elif r["agent"] not in cfg.get("agents_par_le_code", []) and not (dossier_agents / f"{r['agent']}.md").is_file():
            # 03/12 (étape 1d-ii) : fiches (tactique) et rapport d'entraînement générés par le code, sans fichier d'agent
            e.update(statut="refus", raison=f"agent {r['agent']} absent de .claude/agents")
        elif r["agent"] not in hors and plafond is not None and n >= plafond:
            e.update(statut="refus", raison=f"plafond de {plafond} agents d'analyse par passage atteint")
        elif r["agent"] not in hors:
            n += 1
        res.append(e)
    return res


def sans_ligne(evenements, ls, cfg, maintenant) -> list:
    """Complétude : événements retenus qui n'ont pas de ligne dans `ls` (doit être vide)."""
    ids = {l["id"] for l in ls}
    return [ev for ev in evenements if dans_horizon(ev, cfg, maintenant) and ev.get("id") not in ids]


# ---- P2.4 : la lecture (vues gold de sql/gold/085_bv_etat_jour.sql) et la construction des événements ------------------
# Lues avec les autres requêtes de aujourdhui.py (même lecteur, mêmes erreurs « vue illisible ») ; les clés « prospects »,
# « gold.bv_exports_state », « a_evaluer » et « transferts_recents » viennent de aujourdhui.REQUETES.
REQUETES = {
    # 21/12 : apercu_fini_paris = dernier aperçu dont le contenu dit « match terminé » (kind = finished), pour la seule porte
    # tactique_ligue (fraicheur.verifier) ; lu ici, sans migration de gold.bv_etat_match.
    "etat_match": "select e.fixture_id, e.competition_kind, e.day, e.opponent, e.home, e.played, e.my_result, e.coup_envoi_paris, "
                  "e.verrou_paris, e.apercu_paris, e.page_paris, e.sauvegarde, e.saisie_export_paris, e.joueurs_saisis, "
                  "f.apercu_fini_paris from gold.bv_etat_match e left join (select substring(endpoint from '/([0-9a-f-]{36})/preview$') "
                  "as fixture_id, max(captured_at at time zone 'Europe/Paris') as apercu_fini_paris from silver.bv_api "
                  "where endpoint ~ '^/(fixtures|cup-fixtures)/[0-9a-f-]{36}/preview$' and body->>'kind' = 'finished' group by 1) f "
                  "on f.fixture_id = e.fixture_id::text order by e.day, e.coup_envoi_paris",
    "blessures_match": "select player_id, name, injury_return_on, fixture_id, competition_kind, day, indisponible from gold.bv_blessures_match",
    "ecran_joueurs": "select fixture_id, joueur, minutes, off_focus, role, tir, agress from gold.bv_saisie_joueurs "
                     "where match_day >= (now() at time zone 'Europe/Paris')::date - 1",
    "adversaires_connus": "select fixture_id, count(*) as n from gold.bv_saisie_adversaires "
                          "where match_day >= (now() at time zone 'Europe/Paris')::date - 1 and fixture_id is not null group by fixture_id",
    "fatigue_roster": "select name, fatigue, day from gold.bv_roster_now",
    "scores_joues": "select fixture_id, my_pts, opp_pts from gold.bv_match_report "
                    "where match_day >= (now() at time zone 'Europe/Paris')::date - 1",
    # paliers de la page du match : 0 à 4 en base, 1 à 5 à l'écran
    "reglages_joues": "select fixture_id, name, min, offensive_focus_tier + 1 as off, role_tier + 1 as role, shot_tier + 1 as tir, "
                      "defense_tier + 1 as agress from gold.bv_match_player_lines "
                      "where match_day >= (now() at time zone 'Europe/Paris')::date - 1",
    "seuil_fatigue": "select seuil_bas from core.alert_rule where game = 'basketvibe' and rule_id = 'fatigue' and actif",
    "historique_global": "select max(captured_at at time zone 'Europe/Paris') as derniere_paris from bronze.raw_pages "
                         "where page_type = 'transfers_global-history'",
}
REQUETES["prix_achat"] = ("select distinct on (player_id) player_id, fee from gold.bv_transfer_history "
                          "where bought_by_me and fee is not null order by player_id, sold_on desc")  # prix payé pour nos joueurs achetés
# 19/11 : âge des exports périodiques par page_type (onglets de la ligue), du classement par ligue, et matchs de ma ligue des 3 derniers
# jours avec l'état de leurs onglets Details (preview « finished ») et Play-by-play (22/12 : les quarts en sont recalculés, sql/silver/058).
_FIX_LIGUE = "source_url ~ '/leagues/[0-9a-f-]{36}/seasons/[0-9a-f-]{36}/fixtures$'"
_MOI = ("(select payload->'body'->>'club_id' from bronze.raw_pages where game = 'basketvibe' and source = 'api' "
        "and source_url ~ '/api/v1/auth/me$' order by captured_at desc limit 1)")
_EN_BASE = ("(select fixture_id::text as fid from silver.bv_fixture_api group by 1 "  # 29/12 : plus de relecture de bronze (14 s)
            "having bool_or(part = 'preview' and body->>'kind' = 'finished') and bool_or(part in ('period-box', 'play-by-play')))")
# 19/11 (règle de la police du 17/11) : case de prix par poste, ventes à au moins une enchère (prix > prix de départ ou bids > 0 vu
# au Marché), avec la fourchette min–max ; ajustement de chaque joueur à chaque poste.
import sponsor_basketvibe as _sponsor  # noqa: E402  (22/12 : choix du sponsor de saison)
REQUETES.update(_sponsor.REQUETES)
REQUETES["prix_cases_poste"] = (
    "select t.position, t.ps_band, t.age_band, count(*) as n, percentile_cont(0.25) within group (order by t.fee) as p25, "
    "percentile_cont(0.5) within group (order by t.fee) as median, percentile_cont(0.75) within group (order by t.fee) as p75, "
    "min(t.fee) as mini, max(t.fee) as maxi from gold.bv_transfer_history t where t.fee > 0 and t.position is not null "
    "and t.ps_band is not null and (t.fee > t.starting_price or exists (select 1 from core.market_listing l where l.game = 'basketvibe' "
    "and l.listing_id = t.auction_id::text and l.bids > 0)) group by 1, 2, 3")
# 22/12 : talent estimé (1-10) de nos joueurs, dernière semaine d'entraînement (vente_rotation.py)
REQUETES["talents"] = ("select distinct on (player_id) player_id, potential_est from gold.bv_potential_estimate "
                       "where potential_est is not null order by player_id, week desc")
# 22/12 : minutes et évaluation de nos joueurs sur 60 jours, tous matchs (vente_rotation : même départage que la fiche de ligue)
REQUETES["matchs_60j"] = ("select s.player_id, sum(s.min) as minutes, sum(s.eval) as evaluation from silver.bv_match_player_stats s "
                          "join silver.bv_matches m on m.fixture_id = s.fixture_id where s.is_mine and s.period = 0 and s.min >= 10 "
                          "and m.status = 'finished' and m.match_day >= (now() at time zone 'Europe/Paris')::date - 60 group by s.player_id")
REQUETES["slot_fit"] = "select player_id, name, position, slot, fit from gold.bv_slot_fit"
# 03/12 : comparables de revente = ventes à au moins une enchère des 30 derniers jours (offres.revente.jours), tranches 16-17/18/19-21/22-25/26-29/30+ ;
# une ligne par vente (note), la fenêtre de note revente.ps_fenetre est appliquée en Python (candidat_revente)
# 28/12 : ventes à au moins une enchère des joueurs notés 50 ou plus (niveau de notre cinq), une ligne par vente ; fenêtre de note en Python (case_cinq)
REQUETES["ventes_cinq"] = (
    "select t.position, t.ps, t.age, t.fee, t.sold_on from gold.bv_transfer_history t where t.fee > 0 and t.position is not null "
    "and t.ps >= 50 and t.age is not null and (t.fee > t.starting_price or exists (select 1 from core.market_listing l "
    "where l.game = 'basketvibe' and l.listing_id = t.auction_id::text and l.bids > 0))")
REQUETES["prix_cases_revente"] = (
    "select t.position, t.ps, case when t.age <= 17 then '16-17' when t.age = 18 then '18' when t.age <= 21 then '19-21' "
    "when t.age <= 25 then '22-25' when t.age <= 29 then '26-29' else '30+' end as age_band, t.fee from gold.bv_transfer_history t "
    "where t.fee > 0 and t.position is not null and t.ps is not null and t.sold_on >= (now() at time zone 'Europe/Paris')::date - 30 "
    "and (t.fee > t.starting_price or exists (select 1 from core.market_listing l where l.game = 'basketvibe' "
    "and l.listing_id = t.auction_id::text and l.bids > 0))")
# 03/12 : stock de revente = achats adultes du club depuis la reprise de la revente, pas encore revendus (cinq retiré en Python).
# Aucune colonne « motif d'achat » : un achat adulte hors cinq depuis le 03/12 compte comme revente (borne prudente).
def sql_revente_stock(depuis) -> str:
    """Requête du stock de revente à partir de `depuis` (offres.revente.depuis du yaml, 03/12)."""
    d = dt.date.fromisoformat(str(depuis)[:10])
    return ("select h.player_id, h.name, h.sold_on, h.fee from gold.bv_transfer_history h where h.bought_by_me "
            f"and h.sold_on >= date '{d.isoformat()}' "
            "and h.age > 18 and not exists (select 1 from gold.bv_transfer_history v where v.player_id = h.player_id and v.sold_by_me "
            "and v.sold_on >= h.sold_on)")


REQUETES["revente_stock"] = sql_revente_stock(charger_offres()["revente"]["depuis"])
REQUETES["reventes_recentes"] = ("select sold_on, name, resale_net_margin from gold.bv_transfer_history where sold_by_me and is_resale "
                                 "order by sold_on desc limit 5")
REQUETES["pages_periodiques"] = (
    "select page_type, max(captured_at at time zone 'Europe/Paris') as derniere_paris from bronze.raw_pages "
    "where game = 'basketvibe' and page_type in ('standings_teams', 'standings_players', 'standings_injuries') group by page_type")
REQUETES["classements"] = (
    "select substring(source_url from '/leagues/([0-9a-f-]{36})/') as league_id, max(captured_at at time zone 'Europe/Paris') as derniere_paris "
    "from bronze.raw_pages where game = 'basketvibe' and source = 'api' "
    "and source_url ~ '/leagues/[0-9a-f-]{36}/seasons/[0-9a-f-]{36}/standings$' group by 1")
REQUETES["matchs_ligue"] = (
    "select distinct on (f->>'id') f->>'id' as fixture_id, (f->>'match_day')::date as match_day, f->>'kickoff_time' as kickoff, "
    "jsonb_path_query_first(p.payload->'body'->'team_labels', '$[*] ? (@.team_id == $t).team_name', jsonb_build_object('t', f->>'home_team_id')) #>> '{}' as home_team, "
    "jsonb_path_query_first(p.payload->'body'->'team_labels', '$[*] ? (@.team_id == $t).team_name', jsonb_build_object('t', f->>'away_team_id')) #>> '{}' as away_team, "
    f"{_MOI} in (f->>'home_team_id', f->>'away_team_id') as is_mine, b.fid is not null as en_base "
    f"from bronze.raw_pages p cross join lateral jsonb_array_elements(p.payload->'body'->'fixtures') f left join {_EN_BASE} b on b.fid = f->>'id' "
    f"where p.game = 'basketvibe' and p.source = 'api' and p.{_FIX_LIGUE} "
    "and exists (select 1 from jsonb_array_elements(p.payload->'body'->'fixtures') g "
    f"where {_MOI} in (g->>'home_team_id', g->>'away_team_id')) "
    "and (f->>'match_day')::date >= (now() at time zone 'Europe/Paris')::date - 3 "
    "and (f->>'match_day')::date < (now() at time zone 'Europe/Paris')::date order by f->>'id', p.captured_at desc")
# 28/12 : matchs de ligue en base (90 jours) de chaque adversaire officiel à venir ; silver.bv_matches = une ligne par rapport de match capturé
REQUETES["matchs_adversaire"] = (
    "select e.opponent, e.day, count(m.fixture_id) as n from gold.bv_etat_match e left join silver.bv_matches m on m.competition = 'league' "
    "and m.status = 'finished' and e.opponent in (m.home_team, m.away_team) and m.match_day >= e.day - 90 and m.match_day < e.day "
    "where e.competition_kind in ('ligue', 'coupe') and not coalesce(e.played, false) "
    "and e.day between (now() at time zone 'Europe/Paris')::date and (now() at time zone 'Europe/Paris')::date + 7 group by e.opponent, e.day order by e.day")
# 29/12 : parmi les `derniers` matchs (rencontres connues) de chaque adversaire officiel à venir, ceux qui n'ont aucune feuille en base
REQUETES["matchs_adversaire_manquants"] = (
    "select opponent, day, fixture_id, match_day, home_team, away_team from ("
    "select e.opponent, e.day, x.fixture_id, x.match_day, x.home_team, x.away_team, "
    "row_number() over (partition by e.opponent, e.day order by x.match_day desc) as rang "
    "from gold.bv_etat_match e join silver.bv_fixtures x on e.opponent in (x.home_team, x.away_team) "
    "and x.match_day < least(e.day, (now() at time zone 'Europe/Paris')::date) "
    "where e.competition_kind in ('ligue', 'coupe') and not coalesce(e.played, false) "
    "and e.day between (now() at time zone 'Europe/Paris')::date and (now() at time zone 'Europe/Paris')::date + 7) f "
    "where rang <= 10 and not exists (select 1 from silver.bv_match_player_stats p where p.fixture_id = f.fixture_id) "
    "order by day, opponent, match_day desc")
REQUETES["matchs_en_base"] = (
    f"select count(*) as n from {_EN_BASE} b where b.fid in (select f->>'id' from bronze.raw_pages p "
    f"cross join lateral jsonb_array_elements(p.payload->'body'->'fixtures') f where p.game = 'basketvibe' and p.source = 'api' and p.{_FIX_LIGUE})")
REQUETES["rotation"] = requete_rotation(charger_offres()["matchs_rotation"])  # phase A : N lu dans le yaml
# 18/11 : test de potentiel connu d'un joueur (Low / Decent / High), lu sur sa page profil (season-profile ou transfer-auction de
# l'API), dernière capture ; aucune vue silver ne le porte. 12 ms mesuré le 18/11.
REQUETES["tests_marche"] = (
    "select distinct on (right(p.page_url, 36)) right(p.page_url, 36) as player_id, "
    "jsonb_path_query_first(p.payload, 'lax $.body.**.potential_bucket') #>> '{}' as potentiel, "
    "jsonb_path_query_first(p.payload, 'lax $.body.**.potential_stars') #>> '{}' as etoiles "
    "from bronze.raw_pages p where p.game = 'basketvibe' and p.page_type = 'player' "
    "and p.source_url ~ '/players/[0-9a-f-]{36}/(season-profile|transfer-auction)' "
    "and jsonb_path_exists(p.payload, 'lax $.body.**.potential_bucket ? (@ != null)') "
    "order by right(p.page_url, 36), p.captured_at desc")
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


def _rows(donnees, nom) -> list:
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


def _entier(v):
    import re
    m = re.match(r"\s*(\d+)", str(v or ""))
    return int(m.group(1)) if m else None


def occurrences(quand: str, maintenant) -> list:
    """« jeudi 09:00 » → [dernière occurrence passée, suivante] (heure de Paris)."""
    jour, heure = quand.split()
    h = dt.time.fromisoformat(heure)
    d = maintenant.date() - dt.timedelta(days=(maintenant.weekday() - JOURS.index(jour)) % 7)
    prec = dt.datetime.combine(d, h)
    if prec > maintenant:
        prec -= dt.timedelta(days=7)
    return [prec, prec + dt.timedelta(days=7)]


def _cle(S, mot, depuis) -> bool:
    """Déclaration au registre (`[clé=<mot>]`, skill deja-fait) datée d'au moins `depuis`."""
    import unicodedata
    n = lambda s: unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return any(n(c["nom"]).startswith(mot) and c["jour"] >= depuis for c in S.get("cles", []))


def lire_fiche(base, jour, ev):
    """Fiche du match : brief tactique le plus récent (≤ `jour`) qui nomme l'adversaire et, s'il porte une date, celle du match."""
    import re
    import composition as comp
    b = comp.brief_pour(base, jour, ev["adversaire"], ev["genre"] == "amical")
    if not b:
        return None
    _, f, texte = b
    titre = texte.splitlines()[0] if texte else ""
    d = re.search(r"\b(\d{2})/(\d{2})\b", titre)
    if d and ev.get("jour") and (int(d.group(1)), int(d.group(2))) != (ev["jour"].day, ev["jour"].month):
        return None  # fiche d'un autre match contre le même adversaire
    lue = comp.lire_fiche(texte)
    fiche = {"ok": lue is not None, "adversaire": comp.adversaire_du_titre(titre), "fichier": f"briefs/{Path(f).name}", "joueurs": []}
    for c in (lue[0] if lue else []):  # joueur, poste, q1, q2, q3, q4, prol, min, off, role, tir, agress
        fiche["joueurs"].append({"nom": c[0], "minutes": _entier(c[7]) or 0, "off": _entier(c[8]), "role": _entier(c[9]),
                                 "tir": _entier(c[10]), "agress": _entier(c[11])})
    agr = {j["agress"] for j in fiche["joueurs"] if j["minutes"] > 0}
    fiche["agress_test"] = agr.pop() if len(agr) == 1 else None
    fiche["preset"] = "<!-- base : preset" in texte  # 26/12 : preset_ligue_basketvibe.MARQUE
    return fiche


def fiche_entrainement(base, jour, depuis):
    """Fiche d'entraînement la plus récente (`briefs/AAAA-MM-JJ-entrainement*.md`) datée entre `depuis` et `jour` ; None sinon."""
    import re
    trouves = []
    for f in (Path(base) / "briefs").glob("*-entrainement*.md"):
        m = re.match(r"(\d{4}-\d{2}-\d{2})-entrainement", f.name)
        if m and depuis <= dt.date.fromisoformat(m.group(1)) <= jour and f.stat().st_size > 0:
            trouves.append((m.group(1), f.name))
    if not trouves:
        return None
    v = verdict_entrainement(Path(base) / "briefs" / max(trouves)[1])
    return {"fichier": f"briefs/{max(trouves)[1]}", **({"verdict": v} if v else {})}


def dernier_brief_academie(base):
    """(date, nom) du brief académie le plus récent (briefs/AAAA-MM-JJ-academie*.md non vide) ; None sinon."""
    import re
    trouves = []
    for f in (Path(base) / "briefs").glob("*-academie*.md"):
        m = re.match(r"(\d{4}-\d{2}-\d{2})-academie", f.name)
        if m and f.stat().st_size > 0:
            trouves.append((dt.date.fromisoformat(m.group(1)), f.name))
    return max(trouves) if trouves else None


def fiche_academie(base, rapport_at):
    """22/11 : brief académie postérieur ou égal au rapport (même jour ou après) ; {fichier, verdict} avec le verdict prospect par prospect
    (lignes de tableau de la section « ## Verdict par prospect »), None si aucun brief n'est plus récent que le rapport."""
    import re
    d = dernier_brief_academie(base)
    if d is None or rapport_at is None or d[0] < rapport_at.date():
        return None
    texte = (Path(base) / "briefs" / d[1]).read_text(encoding="utf-8")
    m = re.search(r"^## Verdict par prospect[^\n]*\n(.*?)(?=^## |\Z)", texte, re.M | re.S)
    lignes = [re.sub(r"\s*\|\s*", " ; ", l.strip().strip("|")).strip(" ;") for l in (m.group(1).splitlines() if m else [])
              if l.startswith("|") and not re.match(r"\|[\s:|-]+\|?$", l.strip()) and not l.lower().startswith("| prospect")]
    return {"fichier": f"briefs/{d[1]}", **({"verdict": " | ".join(lignes)} if lignes else {})}


def verdict_entrainement(fichier):
    """22/11 : verdict de l'agent entraînement, lu dans le titre de la section « ## 1. Fiche de saisie … : <verdict> » du brief.
    « AUCUN CHANGEMENT » -> « aucun changement : vérifie l'écran » ; sinon les lignes de tableau de la section qui portent « → »
    (ancien → nouveau réglage), à défaut le texte du titre ; None si la section est absente."""
    import re
    try:
        texte = Path(fichier).read_text(encoding="utf-8")
    except OSError:
        return None
    m = re.search(r"^## 1\..*?:\s*(.+?)\s*$(.*?)(?=^## |\Z)", texte, re.M | re.S)
    if not m:
        return None
    if m.group(1).strip().lower().startswith("aucun changement"):
        return "aucun changement : vérifie l'écran"
    lignes = [re.sub(r"\s*\|\s*", " ; ", l.strip().strip("|")).strip(" ;") for l in m.group(2).splitlines() if l.startswith("|") and "→" in l]
    return "changements à saisir : " + (" | ".join(lignes) if lignes else m.group(1).strip())


MANQUE_SIGNATURE = ("ignorer (PS au poste non mesurable : exporte l'Équipe et la page Académie)")  # jamais « à juger »


def _tests_academie(donnees, declares=None):
    """(n, verdicts, capture) : n = prospects du rapport encore au verdict « tester » (None si une taille ou un poste manque) ;
    verdicts des prospects testés, lus sur la dernière capture de la page Académie (requête « tests_academie », max(captured_at)) :
    règle de signature de l'utilisateur du 17/11 (potentiel énorme, meilleures caractéristiques du poste, bonne taille).
    Potentiel autre que high : ignorer. High et taille juste : la mesure des compétences au poste manque, elle est nommée."""
    import aujourdhui as auj
    declares = declares or {}  # 09/12 : « test académie : <nom> = … » des registres (aujourdhui.tests_declares_depuis)
    pros = _rows(donnees, "prospects")
    if not pros or any(p.get("position") not in auj.PLAGE_TAILLE or p.get("height_cm") in (None, "") for p in pros):
        return None, [], None
    tests = {str(r["slot"]): r for r in _rows(donnees, "tests_academie") if r.get("teste") and r.get("potentiel")}
    capture = max((_dt(r["capture_paris"]) for r in _rows(donnees, "tests_academie") if r.get("capture_paris")), default=None)
    poids = _rows(donnees, "ps_poids")
    postes = {r["position"]: (float(r["ps_min"]), float(r["ps_max"])) for r in _rows(donnees, "ps_poste")}
    n, verdicts = 0, []
    # 30/11 : un seul prospect se signe par rapport, les autres disparaissent (skill basketvibe-academie 01) : un prospect du rapport
    # déjà dans l'effectif = rapport consommé, plus aucun verdict ni test (verdict « signé »).
    effectif = [str(r.get("name") or "").lower() for r in _rows(donnees, "fatigue_roster")]
    signes = [p for p in pros if p.get("name") and any(e.endswith(str(p["name"]).lower().split()[-1]) for e in effectif)]
    if signes:
        return 0, [{"nom": p["name"], "poste": p["position"], "potentiel": "", "verdict": "signé"} for p in signes], capture
    for p in pros:
        t = tests.get(str(p["slot"]))
        if t is None and declares.get(str(p.get("name")).lower()):
            t = {"potentiel": declares[str(p["name"]).lower()], "brackets": None}
        f = auj.ps_fourchette_test(auj._json(t.get("brackets")), p["position"], poids) if t else None
        pot = potentiel_marche(t) if t else None  # 31/12 : « decent » à 3 étoiles = Solid, comme le plan
        verdict = auj.verdict_prospect(dict(p, test_potentiel=pot,
                                            ps_test_bas=f[0] if f else None, ps_test_haut=f[1] if f else None), postes.get(p["position"]))[0]
        if verdict == "à juger" and (solide := auj.juger_solid(p, tests, donnees)):
            verdict = solide[0]
        if t is None:
            n += verdict == "tester" and test_academie_rentable(p, donnees)[0]  # 10/12 : test non rentable = ignorer
            continue
        verdicts.append({"nom": p["name"], "poste": p["position"], "potentiel": pot,
                         "verdict": "à juger (Solid : signer s'il a de très bonnes compétences, règle du 26/11)" if verdict == "à juger"
                         else verdict})
    return n, verdicts, capture


def construire(donnees, S, base, jour, maintenant, cfg) -> list:
    """Événements du jour depuis les lignes lues (`donnees`, format de aujourdhui.lignes_de), les sources (S : analyste, cles,
    cibles, police) et les briefs de `base` ; les contrôles fiche contre réalité sont appliqués à chaque match."""
    from police import SEUIL_GROS_MONTANT
    S = S or {}
    evs = []
    ecran = {}
    for r in _rows(donnees, "ecran_joueurs"):
        ecran.setdefault(r["fixture_id"], []).append({"nom": r["joueur"], "minutes": _entier(r["minutes"]) or 0, "off": _entier(r["off_focus"]),
                                                      "role": _entier(r["role"]), "tir": _entier(r["tir"]), "agress": _entier(r["agress"])})
    blessures = {}
    for r in _rows(donnees, "blessures_match"):
        blessures.setdefault(r["fixture_id"], {})[r["name"]] = _date(r["injury_return_on"])
    seuil = next((r["seuil_bas"] for r in _rows(donnees, "seuil_fatigue")), None)
    fatigue = {r["name"]: (r["fatigue"], r.get("day")) for r in _rows(donnees, "fatigue_roster")}  # 25/11 : jour du relevé
    a_evaluer = sum(int(r["n"]) for r in _rows(donnees, "a_evaluer"))
    matchs = _rows(donnees, "etat_match")
    officiels = [r for r in matchs if r["played"] and r["competition_kind"] != "amical"]
    dernier = max(officiels, key=lambda r: (str(r["day"]), str(r["coup_envoi_paris"] or "")))["fixture_id"] if officiels else None
    connus = None if donnees.get("adversaires_connus") in (None, "rejeu") else {str(r["fixture_id"]) for r in _rows(donnees, "adversaires_connus")}
    for r in matchs:
        genre, d = r["competition_kind"], _date(r["day"])
        regle = cfg["matchs"].get(genre)
        if regle is None:
            continue
        defaut = lambda cle: dt.datetime.combine(d, dt.time.fromisoformat(regle[cle])) if d and regle.get(cle) else None
        ce = _dt(r["coup_envoi_paris"]) or defaut("coup_envoi_defaut")
        page = _dt(r["page_paris"])
        dates = [x for x in (_dt(r["apercu_paris"]), _dt(r["saisie_export_paris"]), page) if x]
        ev = {"type": "match", "genre": genre, "id": r["fixture_id"], "adversaire": r["opponent"], "jour": d, "coup_envoi": ce,
              "verrou": _dt(r["verrou_paris"]) or defaut("verrou_defaut"), "joue": bool(r["played"]), "resultat": r["my_result"],
              "apercu_at": _dt(r["apercu_paris"]), "page_at": page if page and (ce is None or page >= ce) else None,
              "ecran": ({"sauvegarde": bool(r["sauvegarde"]), "joueurs": ecran.get(r["fixture_id"], [])} if r["sauvegarde"] is not None else None),
              "analyse": S.get("analyste") is not None and d is not None and S["analyste"] >= d,
              "adv_connus": None if connus is None else str(r["fixture_id"]) in connus,
              "juge_requis": r["fixture_id"] == dernier,
              "juge": a_evaluer == 0 or (S.get("brief_match") is not None and d is not None and S["brief_match"] >= d),  # 30/11
              "maj_at": max(dates) if dates else None}
        ev["fiche"] = lire_fiche(base, jour, ev) if d and d >= jour else None
        if ev["fiche"] and ev["fiche"].get("fichier"):  # 16/12 (point 1) : fiche périmée → repasse à lancer (fiche_perimee.perimee)
            fiche_perimee(ev["fiche"], r, matchs, donnees, S, maintenant, ev, base, cfg)
        if genre == "amical" and d and d >= jour:
            ev["test"] = texte_test_fiche(S.get("experiences"), r, _rows(donnees, "amical_reglage")) or None
        evs.append(appliquer_controles(ev, {"blessures": blessures.get(r["fixture_id"], {}), "fatigue": fatigue, "seuil_fatigue": seuil,
                                            "fatigue_inconnue": not fraicheur.roster_frais(donnees, maintenant)}, cfg))
    rapport = max((_dt(r["rapport_paris"]) for r in _rows(donnees, "prospects")), default=None)
    page_entr = next((_dt(r["dernier_paris"]) for r in _rows(donnees, "gold.bv_exports_state") if r["ecran"] == "Entraînement"), None)
    for t, c in cfg["evenements"].items():
        if t == "enchere":
            continue
        for q in occurrences(c["quand"], maintenant):
            ev = {"type": t, "id": f"{t}-{q:%Y-%m-%d}", "quand": q, "maj_at": None}
            if t == "academie":
                n, verdicts, capture = _tests_academie(donnees, __import__("aujourdhui").tests_declares_depuis(jour, base))
                ev.update(rapport_at=rapport, decide=_cle(S, "academie", q.date()) or any(v["verdict"] == "signé" for v in verdicts),
                          tests=n, verdicts=verdicts, capture=capture,
                          fiche=fiche_academie(base, rapport))
            else:
                ev.update(page_at=page_entr, saisi=_cle(S, "entrainement", q.date()), fiche=fiche_entrainement(base, jour, q.date()))
            evs.append(ev)
    vendus = {str(r["name"]).lower() for r in _rows(donnees, "transferts_recents")}
    for c in S.get("cibles", []):
        evs.append({"type": "enchere", "id": f"enchere-{c['nom']}", "nom": c["nom"], "fin": c.get("fin"), "max": c.get("max"),
                    "fiche": {"fichier": c["fichier"]} if c.get("fichier") else None,
                    "gros": c.get("max") is not None and float(c["max"]) > SEUIL_GROS_MONTANT["basketvibe"],
                    "police": c["nom"].lower() in str(S.get("police", "")).lower(), "resultat": c["nom"].lower() in vendus, "maj_at": None})
    return evs
