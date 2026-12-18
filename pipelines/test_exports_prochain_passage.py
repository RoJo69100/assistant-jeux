"""18/12/2026 (étape 1 du plan, « fermer la boucle des exports ») : le plan dit quels exports refaire AVANT le prochain passage, sinon
la porte de fraîcheur serait fermée à son heure (Marché de 30 h puis 49 h les 17 et 18/12, ligne Transferts « non évalué »).
Une seule fonction (fraicheur.ligne_exports_prochain_passage), lue par le plan court et par le plan détaillé ; l'heure du passage et
l'avance de la demande viennent de docs/attentes/passages.yaml (les yaml temporaires ci-dessous ne sont que des fixtures).
  python -I pipelines/test_exports_prochain_passage.py   (code 1 si un cas se trompe ; sans base)
"""
import datetime as dt
import sys
import tempfile
from pathlib import Path

import yaml

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import aujourdhui as auj  # noqa: E402
import fraicheur  # noqa: E402
import plan_court as pc  # noqa: E402
import test_etat_jour as tej  # noqa: E402

PREFIXE = "À exporter avant "
S = {"analyste": dt.date(2026, 11, 10), "cles": [], "cibles": [], "police": ""}
MAINT = dt.datetime(2026, 12, 18, 22, 30)  # vendredi soir : le prochain passage est demain, quelle que soit l'heure du fichier réel
JOUR = MAINT.date()
COLS_ETAT = ["ordre", "ecran", "pour_quoi", "dernier_paris", "age_h", "statut"]


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%S")


def match(fid, genre, jour, adversaire, apercu=None, coup_envoi=None):
    """Ligne de la vue etat_match (colonnes de test_etat_jour.COLS_EM) : match à jouer."""
    return (fid, genre, jour, adversaire, True, False, None, coup_envoi or f"{jour}T20:00:00", f"{jour}T19:45:00", apercu, None, None, None, None)


def donnees(marche=2.0, finances=1.0, roster="2026-12-17T20:00:00", entrainement="2026-12-14T10:00:00", matchs=()):
    """Exports vus à MAINT : Marché et Finances d'il y a `marche` et `finances` heures, Roster et Entraînement datés."""
    def vu(ecran, ordre, h):
        t = MAINT - dt.timedelta(hours=h)
        return (ordre, ecran, "x", iso(t), h, "🟩 à jour")
    d = tej.donnees(**{"gold.bv_exports_state": (COLS_ETAT, [vu(fraicheur.MARCHE, 1, marche), vu(fraicheur.FINANCES, 2, finances),
                                                                (3, fraicheur.ENTRAINEMENT, "x", entrainement, 0, "🟩 à jour")]),
                       "roster_capture": (["dernier_paris"], [(roster,)]), "etat_match": (tej.COLS_EM, list(matchs))})
    return d


def yaml_passages(tmp, heure, demande_avant_min, jours="tous", actif=True):
    """Fichier passages.yaml de fixture : un seul passage, les autres clés comme le vrai fichier."""
    chemin = Path(tmp) / f"passages-{heure.replace(':', '')}-{demande_avant_min}-{jours}-{actif}.yaml"
    chemin.write_text(yaml.safe_dump({"avant_min": 15, "apres_min": 35, "demande_avant_min": demande_avant_min,
                                      "passages": [{"nom": "essai", "heure": heure, "jours": jours, "actif": actif}]}), encoding="utf-8")
    return chemin


def attendu_du_vrai_fichier():
    """(heure du passage, heure d'avant-passage) relues indépendamment dans docs/attentes/passages.yaml."""
    conf = yaml.safe_load((ICI.parent / "docs" / "attentes" / "passages.yaml").read_text(encoding="utf-8"))
    p = next(x for x in conf["passages"] if x["actif"])
    h = dt.datetime.combine(dt.date(2026, 1, 1), dt.time.fromisoformat(p["heure"]))
    return f"{h:%H:%M}", f"{h - dt.timedelta(minutes=conf['demande_avant_min']):%H:%M}"


def liste(ligne):
    """Exports de la ligne (après « ) : »), séparés par « ; »."""
    return [x for x in ligne.partition(") : ")[2].split(" ; ") if x]


def cas_contenu():
    ligne = fraicheur.ligne_exports_prochain_passage(donnees(), MAINT)
    items = liste(ligne)
    yield f"Marché exporté il y a 2 h : listé, en premier ({ligne})", items and "Marché" in items[0]
    yield "Finances d'il y a 1 h (13 h au passage, seuil de 24 h) : pas listée", not any("Finances" in x for x in items)
    yield "Finances d'il y a 14 h (26 h au passage) : listée en second",         any("Finances" in x for x in liste(fraicheur.ligne_exports_prochain_passage(donnees(finances=14.0), MAINT)))
    yield "Entraînement du 14/12 (après le dimanche 04:00 du 13/12) : pas listé", not any("Entraînement" in x for x in items)
    yield "Roster d'hier sans match à jouer : pas listé (porte non évaluée)", not any("Roster" in x for x in items)
    frais = fraicheur.ligne_exports_prochain_passage(donnees(marche=-30.0, finances=-30.0), MAINT)
    yield f"exports en avance sur le passage (Marché et Finances postérieurs) : aucun ({frais})", frais.endswith(" : aucun")
    ligue = donnees(finances=14.0, matchs=[match("f9", "ligue", "2026-12-19", "Adv X", apercu="2026-12-17T20:00:00")])
    items = liste(fraicheur.ligne_exports_prochain_passage(ligue, MAINT))
    yield "Roster d'hier + match de ligue demain : Roster listé", any("Roster" in x for x in items)
    yield "aperçu d'hier (38 h au passage) du match de ligue demain : aperçu listé avec l'adversaire", \
        any("aperçu" in x and "Adv X" in x for x in items)
    yield "l'ordre est Marché, Finances, Roster, aperçu", [next(i for i, k in enumerate(("Marché", "Finances", "Roster", "aperçu"))
                                                                if k in x) for x in items] == [0, 1, 2, 3]
    amical = donnees(matchs=[match("f8", "amical", "2026-12-19", "Adv Y")])
    yield "amical demain, Roster d'hier (moins de 72 h au passage) : Roster pas listé", \
        not any("Roster" in x for x in liste(fraicheur.ligne_exports_prochain_passage(amical, MAINT)))
    vieux = donnees(roster="2026-12-15T09:00:00", matchs=[match("f8", "amical", "2026-12-19", "Adv Y")])
    yield "amical demain, Roster du 15/12 (plus de 72 h au passage) : Roster listé", \
        any("Roster" in x for x in liste(fraicheur.ligne_exports_prochain_passage(vieux, MAINT)))
    joue = donnees(matchs=[match("f7", "ligue", "2026-12-18", "Adv Z", coup_envoi="2026-12-18T20:00:00")])
    ligne = fraicheur.ligne_exports_prochain_passage(joue, MAINT)
    yield f"page du match de ligue d'aujourd'hui absente : jamais listée (état inconnu aujourd'hui) ({ligne[-80:]})", "page du match" not in ligne


def cas_limite():
    ms = [match(f"f{i}", "ligue", "2026-12-19", f"Adv {i}", apercu="2026-12-17T08:00:00") for i in (1, 2)]
    d = donnees(finances=14.0, entrainement="2026-12-10T10:00:00", matchs=ms)
    items = liste(fraicheur.ligne_exports_prochain_passage(d, MAINT))
    yield f"6 exports à refaire : 4 listés par défaut ({len(items)})", len(items) == 4
    yield "les 4 premiers selon l'ordre : Marché, Finances, Roster, premier aperçu ; Entraînement coupé", \
        len(items) == 4 and "Marché" in items[0] and "Finances" in items[1] and "Roster" in items[2] and "aperçu" in items[3] \
        and not any("Entraînement" in x for x in items)
    yield "limite = paramètre nommé", len(liste(fraicheur.ligne_exports_prochain_passage(d, MAINT, max_exports=2))) == 2
    yield "la limite par défaut vaut 4", fraicheur.EXPORTS_PROCHAIN_PASSAGE_MAX == 4
    tous = liste(fraicheur.ligne_exports_prochain_passage(d, MAINT, max_exports=9))
    yield f"avec une limite de 9 : 6 exports, Entraînement en dernier ({len(tous)})", len(tous) == 6 and "Entraînement" in tous[-1]


def cas_heure():
    with tempfile.TemporaryDirectory() as tmp:
        y45 = yaml_passages(tmp, "09:15", 45)
        ligne = fraicheur.ligne_exports_prochain_passage(donnees(), dt.datetime(2026, 12, 18, 9, 0), chemin=y45)
        yield f"demande_avant_min lu dans le fichier (45 min avant 09:15 = 08:30) : {ligne[:70]}", \
            ligne.startswith(PREFIXE + "08:30 le 18/12 (prochain passage 09:15) : ")
        y30 = yaml_passages(tmp, "09:15", 30)
        yield "même fichier à 30 min : 08:45", fraicheur.ligne_exports_prochain_passage(donnees(), dt.datetime(2026, 12, 18, 9, 0),
                                                                                      chemin=y30).startswith(PREFIXE + "08:45 le 18/12")
        apres = fraicheur.ligne_exports_prochain_passage(donnees(), dt.datetime(2026, 12, 18, 9, 16), chemin=y45)
        yield f"plan écrit après l'heure du passage : demain ({apres[:60]})", apres.startswith(PREFIXE + "08:30 le 19/12 (prochain passage 09:15)")
        egal = fraicheur.ligne_exports_prochain_passage(donnees(), dt.datetime(2026, 12, 18, 9, 15), chemin=y45)
        yield "plan écrit à l'heure exacte : le passage est en cours, le prochain est demain", " le 19/12 " in egal
        lundi = yaml_passages(tmp, "09:15", 45, jours=["lundi"])
        yield "passage du lundi seulement, plan du vendredi : lundi 21/12", \
            " le 21/12 " in fraicheur.ligne_exports_prochain_passage(donnees(), MAINT, chemin=lundi)
        inactif = yaml_passages(tmp, "09:15", 45, actif=False)
        sans = fraicheur.ligne_exports_prochain_passage(donnees(), MAINT, chemin=inactif)
        yield f"aucun passage actif : « non calculé », jamais de silence ({sans})", "non calculé (LookupError)" in sans
    reel = attendu_du_vrai_fichier()
    ligne = fraicheur.ligne_exports_prochain_passage(donnees(), MAINT)
    yield f"vrai fichier : heures relues de passages.yaml ({ligne[:75]})", \
        ligne.startswith(PREFIXE + reel[1] + " le 19/12 (prochain passage " + reel[0] + ") : ")


def cas_dimanche():
    """Entraînement : page postérieure au dernier dimanche 04:00 du passage (frontière 04:00 : « postérieure », jamais égale)."""
    with tempfile.TemporaryDirectory() as tmp:
        y = yaml_passages(tmp, "11:00", 30)
        dimanche = dt.datetime(2026, 12, 20, 10, 0)
        for capture, listee in (("2026-12-20T03:59:00", True), ("2026-12-20T04:00:00", True), ("2026-12-20T04:01:00", False)):
            d = donnees(marche=-30.0, finances=-30.0, entrainement=capture)
            items = liste(fraicheur.ligne_exports_prochain_passage(d, dimanche, chemin=y))
            yield f"passage du dimanche, page Entraînement du {capture[8:10]}/12 à {capture[11:16]} : " \
                  f"{'listée' if listee else 'pas listée'}", any("Entraînement" in x for x in items) == listee


def plans(d, avant=None):
    """(plan court, plan détaillé) sur les mêmes données."""
    res = {"actions": [], "exports": [], "garder": [], "infos": [], "capacite": None}
    court = pc.construire(res, d, JOUR, MAINT, None, S=S, police="", base="/nonexistent")
    detail, instantane = auj.rendre_jour(res, d, {}, JOUR, MAINT, S, etudes=[], base="/nonexistent")
    return court, detail, instantane


def dernier(texte):
    return [l for l in texte.splitlines() if l.strip()][-1]


def cas_plans():
    d = donnees(finances=14.0, matchs=[match("f9", "ligue", "2026-12-19", "Adv X", apercu="2026-12-17T20:00:00")])
    court, detail, instantane = plans(d)
    voulu = fraicheur.ligne_exports_prochain_passage(d, MAINT)
    yield f"plan court : la ligne est la dernière ligne de contenu ({dernier(court)[:80]})", dernier(court) == voulu
    avant_session = detail.partition(auj.SEPARATEUR)[0]
    yield "plan détaillé : la ligne est la dernière ligne de contenu (avant les consignes de session)", dernier(avant_session) == voulu
    yield "instantané du plan détaillé : même dernière ligne", dernier(instantane) == voulu
    yield "une seule fonction : même texte dans les deux plans", dernier(court) == dernier(avant_session)
    # le reste est inchangé : avec la fonction neutralisée, les plans sont les mêmes moins la dernière ligne et la ligne vide qui la précède
    vraie = fraicheur.ligne_exports_prochain_passage
    fraicheur.ligne_exports_prochain_passage = lambda *a, **k: ""
    try:
        sans = plans(d)
    finally:
        fraicheur.ligne_exports_prochain_passage = vraie
    yield "plan court : reste identique, ligne ajoutée seulement", court == sans[0].rstrip("\n") + "\n\n" + voulu + "\n" \
        or court.rstrip("\n").removesuffix(voulu).rstrip("\n") == sans[0].rstrip("\n")
    yield "plan détaillé : reste identique, ligne ajoutée seulement", \
        instantane.rstrip("\n").removesuffix(voulu).rstrip("\n") == sans[2].rstrip("\n")
    yield "plan court : une seule ligne « À exporter avant »", sum(l.startswith(PREFIXE) for l in court.splitlines()) == 1
    yield "plan détaillé : une seule ligne « À exporter avant »", sum(l.startswith(PREFIXE) for l in detail.splitlines()) == 1


def cas_erreur():
    vraie = fraicheur.verifier

    def casse(donnees_, maintenant):
        if maintenant > MAINT:  # seul l'appel du calcul du prochain passage échoue : le reste du plan est calculé normalement
            raise ValueError("panne injectée")
        return vraie(donnees_, maintenant)

    d = donnees()
    fraicheur.verifier = casse
    try:
        ligne = fraicheur.ligne_exports_prochain_passage(d, MAINT)
        court, detail, _ = plans(d)
    finally:
        fraicheur.verifier = vraie
    reel = attendu_du_vrai_fichier()
    yield f"erreur injectée : « non calculé (ValueError) » avec l'heure ({ligne})", ligne == f"{PREFIXE}{reel[1]} : non calculé (ValueError)"
    yield "erreur injectée : le plan court est écrit, la ligne d'erreur est la dernière", court.startswith("# BasketVibe") \
        and dernier(court) == ligne and "Décisions :" in court
    yield "erreur injectée : le plan détaillé est écrit, la ligne d'erreur est la dernière", \
        dernier(detail.partition(auj.SEPARATEUR)[0]) == ligne and ("Bloc 4" in detail or "Étape 0" in detail)
    with tempfile.TemporaryDirectory() as tmp:
        ligne = fraicheur.ligne_exports_prochain_passage(d, MAINT, chemin=Path(tmp) / "absent.yaml")
    yield f"passages.yaml illisible : l'heure est inconnue, la ligne le dit ({ligne})", \
        ligne == PREFIXE + "le prochain passage : non calculé (FileNotFoundError)"
    ligne = fraicheur.ligne_exports_prochain_passage({}, MAINT)
    yield f"aucune donnée lue : pas de liste inventée ({ligne})", "non calculé" in ligne and "ExportsIllisibles" in ligne
    illisible = dict(d, **{"gold.bv_exports_state": None})
    ligne = fraicheur.ligne_exports_prochain_passage(illisible, MAINT)
    yield f"vue des exports en échec : « non calculé », jamais « jamais exporté » ({ligne})", "non calculé (ExportsIllisibles)" in ligne


def main():
    echecs = 0
    for cas in (cas_contenu, cas_limite, cas_heure, cas_dimanche, cas_plans, cas_erreur):
        try:
            for nom, ok in cas():
                print(("OK  " if ok else "ECHEC  ") + nom)
                echecs += not ok
        except Exception as x:  # noqa: BLE001 - un cas qui plante est un cas en échec, jamais un test muet
            print(f"ECHEC  {cas.__name__} : {type(x).__name__} {str(x)[:150]}")
            echecs += 1
    print("tests : " + ("tous verts" if not echecs else f"{echecs} en échec"))
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())
