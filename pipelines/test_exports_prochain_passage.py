"""18/12/2026 (étape 1 du plan, « fermer la boucle des exports ») : le plan dit quels exports refaire AVANT le prochain passage, sinon
la porte de fraîcheur serait fermée à son heure (Marché de 30 h puis 49 h les 17 et 18/12, ligne Transferts « non évalué »).
Une seule fonction (fraicheur.ligne_exports_prochain_passage), lue par le plan court et par le plan détaillé ; l'heure du passage et
l'avance de la demande viennent de docs/attentes/passages.yaml (les yaml temporaires ci-dessous ne sont que des fixtures).
La ligne dit aussi À PARTIR DE QUAND un export est utile (instant du passage − seuil d'âge de sa porte) : un Marché exporté ce soir
serait périmé à 10:40 demain. Contrat de la routine de 10:40 : le plan court va de « # BasketVibe — » à « Détail : », 40 lignes au plus ;
la ligne est AVANT « Détail : », qui reste la dernière ligne.
  python -I pipelines/test_exports_prochain_passage.py   (code 1 si un cas se trompe ; sans base)
"""
import datetime as dt
import re
import sys
import tempfile
from pathlib import Path

import yaml

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import amical_auto  # noqa: E402
amical_auto.actif = lambda: True  # 18/12 (étape 2) : ce test affirme le comportement d'avant, amical_auto vrai ; le mode faux est dans test_amical_auto
import aujourdhui as auj  # noqa: E402
import fraicheur  # noqa: E402
import plan_court as pc  # noqa: E402
import test_etat_jour as tej  # noqa: E402

PREFIXE = "À exporter pour le plan de "
J = r"(?:aujourd'hui|demain|le \d\d/\d\d)"
GROUPE = re.compile(rf"^(?:avant {J} \d\d:\d\d : |{J} entre \d\d:\d\d et \d\d:\d\d : |entre {J} \d\d:\d\d et {J} \d\d:\d\d : )")
S = {"analyste": dt.date(2026, 11, 10), "cles": [], "cibles": [], "police": ""}
MAINT = dt.datetime(2026, 12, 18, 22, 30)  # vendredi soir : le prochain passage est demain, quelle que soit l'heure du fichier réel
JOUR = MAINT.date()
COLS_ETAT = ["ordre", "ecran", "pour_quoi", "dernier_paris", "age_h", "statut"]
DETAIL = "outputs/basketvibe/aujourdhui-2026-12-18.md"


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%S")


def match(fid, genre, jour, adversaire, apercu=None, coup_envoi=None):
    """Ligne de la vue etat_match (colonnes de test_etat_jour.COLS_EM) : match à jouer."""
    return (fid, genre, jour, adversaire, True, False, None, coup_envoi or f"{jour}T20:00:00", f"{jour}T19:45:00", apercu, None, None, None, None)


def donnees(marche=2.0, finances=1.0, roster="2026-12-17T20:00:00", entrainement="2026-12-14T10:00:00", matchs=(), ref=MAINT):
    """Exports vus à `ref` (MAINT par défaut) : Marché et Finances d'il y a `marche` et `finances` heures, Roster et Entraînement datés."""
    def vu(ecran, ordre, h):
        t = ref - dt.timedelta(hours=h)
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


# 28/12 : le vrai passages.yaml donne désormais le passage de 00:01 en liste seule ; ces cas (fenêtres horaires du 18/12) tournent sur un
# fichier de fixture « passage de 10:40, demande 30 min avant » posé comme fichier par défaut de fraicheur ; le vrai fichier est testé à part
# (cas_liste_seule). Fixture écrite dans un dossier temporaire supprimé à la sortie.
import atexit  # noqa: E402
import shutil  # noqa: E402
_TMP = tempfile.mkdtemp()
atexit.register(shutil.rmtree, _TMP, ignore_errors=True)
VRAI_PASSAGES = fraicheur.PASSAGES
fraicheur.PASSAGES = yaml_passages(_TMP, "10:40", 30)


def attendu_du_vrai_fichier():
    """(heure du passage, heure d'avant-passage) relues indépendamment dans le fichier de passages par défaut de fraicheur (fixture 10:40)."""
    conf = yaml.safe_load(Path(fraicheur.PASSAGES).read_text(encoding="utf-8"))
    p = next(x for x in conf["passages"] if x["actif"])
    h = dt.datetime.combine(dt.date(2026, 1, 1), dt.time.fromisoformat(p["heure"]))
    return f"{h:%H:%M}", f"{h - dt.timedelta(minutes=conf['demande_avant_min']):%H:%M}"


def liste(ligne):
    """Exports de la ligne (après « ) : »), séparés par « ; », sans l'en-tête de groupe (« avant … : », « … entre … et … : ») ni le « (+N autre(s) … ) »."""
    corps = re.sub(r" \(\+\d+ autre\(s\) : voir le plan détaillé\)$", "", ligne.partition(") : ")[2])
    return [GROUPE.sub("", x) for x in corps.split(" ; ") if x]


def erreur(type_):
    return f"Exports à refaire pour le prochain passage : calcul impossible ({type_}) — voir « Exports à faire » plus haut."


def cas_contenu():
    ligne = fraicheur.ligne_exports_prochain_passage(donnees(), MAINT)
    items = liste(ligne)
    yield f"Marché exporté il y a 2 h : listé, en premier ({ligne})", items and "Marché" in items[0]
    yield "Finances d'après le dimanche 04:00 : pas listée", not any("Finances" in x for x in items)
    yield "Finances d'avant le dimanche 04:00 : listée en second",         any("Finances" in x for x in liste(fraicheur.ligne_exports_prochain_passage(donnees(finances=150.0), MAINT)))
    yield "Entraînement du 14/12 (après le dimanche 04:00 du 13/12) : pas listé", not any("Entraînement" in x for x in items)
    yield "Roster d'hier sans match à jouer : pas listé (porte non évaluée)", not any("Roster" in x for x in items)
    ligue = donnees(finances=150.0, matchs=[match("f9", "ligue", "2026-12-19", "Adv X", apercu="2026-12-17T20:00:00")])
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


def cas_texte():
    """F3 : à partir de quand un export est utile (instant du passage − seuil d'âge de sa porte), en mots (demain, aujourd'hui, le JJ/MM)."""
    passage, avant = attendu_du_vrai_fichier()
    debut = (dt.datetime.combine(JOUR + dt.timedelta(days=1), dt.time.fromisoformat(passage))
             - dt.timedelta(hours=fraicheur.MARCHE_MAX_H)).strftime("%H:%M")
    d = donnees(finances=150.0, matchs=[match("f9", "ligue", "2026-12-19", "Adv X", apercu="2026-12-17T20:00:00")])
    ligne = fraicheur.ligne_exports_prochain_passage(d, MAINT)
    voulu = (f"À exporter pour le plan de demain ({passage}) : demain entre {debut} et {avant} : le Marché (toutes les pages) ; "
             f"avant demain {avant} : la page Finances ; la page Équipe (Roster : forme, fatigue, effectif) ; l'aperçu du match contre Adv X (19/12)")
    yield f"texte attendu au mot près ({ligne[:90]}…)", ligne == voulu
    yield "Marché exporté ce soir : « entre » (périmé à 10:40 demain), jamais « avant » seul", f"entre {debut} et {avant} : le Marché" in ligne
    matin = dt.datetime(2026, 12, 19, 5, 0)
    ligne = fraicheur.ligne_exports_prochain_passage(donnees(marche=5.0, ref=matin), matin)
    yield f"plan de 05:00, passage du jour, début utile (04:40) déjà passé : « avant aujourd'hui » ({ligne})", \
        ligne == f"À exporter pour le plan d'aujourd'hui ({passage}) : avant aujourd'hui {avant} : le Marché (toutes les pages)"
    with tempfile.TemporaryDirectory() as tmp:
        lundi = yaml_passages(tmp, "09:15", 45, jours=["lundi"])
        ligne = fraicheur.ligne_exports_prochain_passage(donnees(), MAINT, chemin=lundi)
        yield f"passage du lundi : « le 21/12 », plan du 21/12 ({ligne[:95]})", \
            ligne.startswith("À exporter pour le plan du 21/12 (09:15) : le 21/12 entre 03:15 et 08:30 : le Marché")
    ligne = fraicheur.ligne_exports_prochain_passage(donnees(marche=-30.0, finances=-30.0), MAINT)
    yield f"cas vide ({ligne})", ligne == f"Aucun export à refaire avant demain {avant} (plan de demain {passage})."
    ligne = fraicheur.ligne_exports_prochain_passage(donnees(marche=-30.0, finances=-30.0, entrainement="2026-12-10T10:00:00"), MAINT)
    yield f"Entraînement (sans seuil d'âge) : « avant », jamais « entre » ({ligne})", ligne.endswith(f"avant demain {avant} : la page Entraînement") \
        and " entre " not in ligne


def cas_demande():
    """F4 : le prochain passage est le premier dont l'heure limite (heure − demande_avant_min) est encore dans le futur."""
    passage, avant = attendu_du_vrai_fichier()
    limite = dt.datetime.combine(JOUR, dt.time.fromisoformat(avant))
    for minutes, mot in ((-1, "d'aujourd'hui"), (0, "de demain"), (10, "de demain")):
        m = limite + dt.timedelta(minutes=minutes)
        ligne = fraicheur.ligne_exports_prochain_passage(donnees(ref=m), m)
        yield f"plan écrit à {m:%H:%M} (limite {avant}) : plan {mot} ({ligne[:70]})", f"plan {mot}" in ligne


def cas_limite():
    ms = [match(f"f{i}", "ligue", "2026-12-19", f"Adv {i}", apercu="2026-12-17T08:00:00") for i in (1, 2)]
    d = donnees(finances=150.0, entrainement="2026-12-10T10:00:00", matchs=ms)
    ligne = fraicheur.ligne_exports_prochain_passage(d, MAINT)
    items = liste(ligne)
    yield f"6 exports à refaire : 4 listés par défaut ({len(items)})", len(items) == 4
    yield "les 4 premiers selon l'ordre : Marché, Finances, Roster, premier aperçu ; Entraînement coupé", \
        len(items) == 4 and "Marché" in items[0] and "Finances" in items[1] and "Roster" in items[2] and "aperçu" in items[3] \
        and not any("Entraînement" in x for x in items)
    yield "limite = paramètre nommé", len(liste(fraicheur.ligne_exports_prochain_passage(d, MAINT, max_exports=2))) == 2
    yield "la limite par défaut vaut 4", fraicheur.EXPORTS_PROCHAIN_PASSAGE_MAX == 4
    tous = liste(fraicheur.ligne_exports_prochain_passage(d, MAINT, max_exports=9))
    yield f"avec une limite de 9 : 6 exports, Entraînement en dernier ({len(tous)})", len(tous) == 6 and "Entraînement" in tous[-1]
    yield f"6 exports, limite 4 : la coupe est dite ({ligne[-50:]})", ligne.endswith(" (+2 autre(s) : voir le plan détaillé)")
    cinq = fraicheur.ligne_exports_prochain_passage(d, MAINT, max_exports=5)
    yield "limite 5 : « +1 autre(s) »", cinq.endswith(" (+1 autre(s) : voir le plan détaillé)") and len(liste(cinq)) == 5
    sans = fraicheur.ligne_exports_prochain_passage(d, MAINT, max_exports=None)
    yield f"sans limite (plan détaillé) : les 6 exports, aucun « + » ({len(liste(sans))})", len(liste(sans)) == 6 and "(+" not in sans
    neuf = fraicheur.ligne_exports_prochain_passage(d, MAINT, max_exports=9)
    yield "6 exports, limite 9 : aucun « + »", "(+" not in neuf
    for faux in (0, -1):
        try:
            fraicheur.ligne_exports_prochain_passage(d, MAINT, max_exports=faux)
            ok = False
        except ValueError as x:
            ok = "max_exports" in str(x)
        yield f"max_exports={faux} : erreur claire, pas de ligne vide", ok


def cas_heure():
    """Le plan est écrit à 08:00 (avant la limite 08:30 de la demande) : le passage est celui du jour ; juste après la limite : demain."""
    matin = dt.datetime(2026, 12, 18, 8, 0)
    with tempfile.TemporaryDirectory() as tmp:
        y45 = yaml_passages(tmp, "09:15", 45)
        d = donnees(marche=5.0, ref=matin)
        ligne = fraicheur.ligne_exports_prochain_passage(d, matin, chemin=y45)
        yield f"demande_avant_min lu dans le fichier (45 min avant 09:15 = 08:30) : {ligne[:90]}", \
            ligne.startswith("À exporter pour le plan d'aujourd'hui (09:15) : avant aujourd'hui 08:30 : le Marché")
        y30 = yaml_passages(tmp, "09:15", 30)
        yield "même fichier à 30 min : 08:45", "avant aujourd'hui 08:45 :" in fraicheur.ligne_exports_prochain_passage(d, matin, chemin=y30)
        for h, m in ((8, 31), (8, 30), (9, 16)):
            t = dt.datetime(2026, 12, 18, h, m)
            ligne = fraicheur.ligne_exports_prochain_passage(donnees(marche=5.0, ref=t), t, chemin=y45)
            yield f"plan écrit à {t:%H:%M} (limite 08:30 dépassée ou atteinte) : demain ({ligne[:75]})", \
                ligne.startswith("À exporter pour le plan de demain (09:15) : demain entre 03:15 et 08:30 : le Marché")
        lundi = yaml_passages(tmp, "09:15", 45, jours=["lundi"])
        yield "passage du lundi seulement, plan du vendredi : lundi 21/12", \
            " le 21/12 " in fraicheur.ligne_exports_prochain_passage(donnees(), MAINT, chemin=lundi)
        inactif = yaml_passages(tmp, "09:15", 45, actif=False)
        sans = fraicheur.ligne_exports_prochain_passage(donnees(), MAINT, chemin=inactif)
        yield f"aucun passage actif : « calcul impossible », jamais de silence ({sans})", sans == erreur("LookupError")
    passage, avant = attendu_du_vrai_fichier()
    ligne = fraicheur.ligne_exports_prochain_passage(donnees(), MAINT)
    yield f"vrai fichier : heures relues de passages.yaml ({ligne[:75]})", \
        ligne.startswith(f"{PREFIXE}demain ({passage}) : demain entre ") and f" et {avant} : " in ligne
    yield "plage de recherche d'un passage : constante nommée", fraicheur.JOURS_RECHERCHE_PASSAGE >= 8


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


def plans(d, detail=None, lignes_jeunes=None):
    """(plan court, plan détaillé, instantané) sur les mêmes données."""
    res = {"actions": [], "exports": [], "garder": [], "infos": [], "capacite": None}
    court = pc.construire(res, d, JOUR, MAINT, detail, lignes_jeunes=lignes_jeunes, S=S, police="", base="/nonexistent")
    detail_, instantane = auj.rendre_jour(res, d, {}, JOUR, MAINT, S, etudes=[], base="/nonexistent")
    return court, detail_, instantane


def dernier(texte):
    return [l for l in texte.splitlines() if l.strip()][-1]


def sans_ligne(d, **kw):
    """Plans avec la fonction neutralisée (renvoie une ligne vide) : le reste des plans, pour prouver qu'on n'a rien changé d'autre."""
    vraie = fraicheur.ligne_exports_prochain_passage
    fraicheur.ligne_exports_prochain_passage = lambda *a, **k: ""
    try:
        return plans(d, **kw)
    finally:
        fraicheur.ligne_exports_prochain_passage = vraie


def cas_plans():
    d = donnees(finances=150.0, matchs=[match("f9", "ligue", "2026-12-19", "Adv X", apercu="2026-12-17T20:00:00")])
    court, detail, instantane = plans(d)
    voulu = fraicheur.ligne_exports_prochain_passage(d, MAINT)
    yield f"plan court sans lien de détail : la ligne est la dernière ligne de contenu ({dernier(court)[:80]})", dernier(court) == voulu
    avant_session = detail.partition(auj.SEPARATEUR)[0]
    yield "plan détaillé : la ligne est la dernière ligne de contenu (avant les consignes de session)", dernier(avant_session) == voulu
    yield "instantané du plan détaillé : même dernière ligne", dernier(instantane) == voulu
    lignes = avant_session.splitlines()
    i = lignes.index(voulu) if voulu in lignes else -1
    yield "plan détaillé : une ligne VIDE avant la ligne (jamais collée à la dernière puce)", i > 0 and lignes[i - 1] == ""
    yield "plan court : même texte que le plan détaillé (une seule fonction)", dernier(court) == dernier(avant_session)
    sans = sans_ligne(d)
    yield "plan détaillé : reste identique, ligne ajoutée seulement", \
        instantane.rstrip("\n").removesuffix(voulu).rstrip("\n") == sans[2].rstrip("\n")
    yield "plan court : une seule ligne « À exporter pour »", sum(l.startswith(PREFIXE) for l in court.splitlines()) == 1
    yield "plan détaillé : une seule ligne « À exporter pour »", sum(l.startswith(PREFIXE) for l in detail.splitlines()) == 1
    ms = [match(f"f{i}", "ligue", "2026-12-19", f"Adv {i}", apercu="2026-12-17T08:00:00") for i in (1, 2)]
    gros = donnees(finances=150.0, entrainement="2026-12-10T10:00:00", matchs=ms)
    court, detail, _ = plans(gros)
    yield "6 exports : le plan court coupe à 4 et le dit", "(+2 autre(s) : voir le plan détaillé)" in court
    yield "6 exports : le plan détaillé les liste TOUS", len(liste(next(l for l in detail.splitlines() if l.startswith(PREFIXE)))) == 6 \
        and "(+" not in detail


def cas_contrat_routine():
    """F1 : la routine copie « de # BasketVibe — à Détail : », 40 lignes au plus ; la ligne est dedans, avant « Détail : », jamais coupée."""
    d = donnees(finances=150.0, matchs=[match("f9", "ligue", "2026-12-19", "Adv X", apercu="2026-12-17T20:00:00")])
    voulu = fraicheur.ligne_exports_prochain_passage(d, MAINT)
    plein = plans(d, detail=DETAIL, lignes_jeunes=[f"- jeune de test {i}" for i in range(80)])[0].splitlines()
    yield f"plan plein (corps de 80 lignes) : 40 lignes au plus ({len(plein)})", len(plein) <= pc.LIGNES_MAX
    yield f"plan plein : la dernière ligne est « Détail : » ({plein[-1][:40]})", plein[-1].startswith("Détail : ")
    yield "plan plein : avant-dernière ligne non vide = la ligne d'exports, entière", [l for l in plein[:-1] if l.strip()][-1] == voulu
    yield "plan plein : ligne vide entre la ligne d'exports et « Détail : », et avant la ligne d'exports", \
        plein[-2] == "" and plein[-4] == "" and plein[-3] == voulu
    yield "plan plein : un seul « Détail : »", sum(l.startswith("Détail : ") for l in plein) == 1 and plein[0].startswith("# BasketVibe — ")
    court = plans(d, detail=DETAIL)[0].splitlines()
    yield f"plan court sans coupe : ligne vide, ligne d'exports, ligne vide, « Détail : » ({court[-1][:30]})", \
        court[-4:-1] == ["", voulu, ""] and court[-1].startswith("Détail : ")
    vide = sans_ligne(d, detail=DETAIL)[0].splitlines()
    yield "plan court sans coupe : texte identique à la version sans la ligne (moins la ligne et sa ligne vide)", \
        court[:-4] == vide[:-4] and court[-1] == vide[-1] and len(court) == len(vide)
    sans_detail = plans(d)[0].splitlines()
    yield "sans lien de détail : pas de « Détail : », la ligne d'exports est la dernière", sans_detail[-1] == voulu \
        and not any(l.startswith("Détail : ") for l in sans_detail)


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
    yield f"erreur injectée : « calcul impossible (ValueError) » ({ligne})", ligne == erreur("ValueError")
    yield "erreur injectée : le plan court est écrit, la ligne d'erreur est la dernière", court.startswith("# BasketVibe") \
        and dernier(court) == ligne and "Décisions :" in court
    yield "erreur injectée : le plan détaillé est écrit, la ligne d'erreur est la dernière", \
        dernier(detail.partition(auj.SEPARATEUR)[0]) == ligne and ("Bloc 4" in detail or "Étape 0" in detail)
    with tempfile.TemporaryDirectory() as tmp:
        ligne = fraicheur.ligne_exports_prochain_passage(d, MAINT, chemin=Path(tmp) / "absent.yaml")
    yield f"passages.yaml illisible : la ligne le dit ({ligne})", ligne == erreur("FileNotFoundError")
    ligne = fraicheur.ligne_exports_prochain_passage({}, MAINT)
    yield f"aucune donnée lue : pas de liste inventée ({ligne})", ligne == erreur("ExportsIllisibles")
    illisible = dict(d, **{"gold.bv_exports_state": None})
    ligne = fraicheur.ligne_exports_prochain_passage(illisible, MAINT)
    yield f"vue des exports en échec : « calcul impossible », jamais « jamais exporté » ({ligne})", ligne == erreur("ExportsIllisibles")
    absente = {k: v for k, v in d.items() if k != "gold.bv_exports_state"}
    ligne = fraicheur.ligne_exports_prochain_passage(absente, MAINT)
    yield f"clé gold.bv_exports_state ABSENTE des données : « calcul impossible », pas d'exports « jamais faits » ({ligne[:90]})", \
        ligne == erreur("ExportsIllisibles")


def cas_liste_seule():
    """28/12 (utilisateur : « change toutes les copies de 10:40 … textes « À exporter pour demain » ») : le vrai passages.yaml porte le passage de
    00:01 en liste seule ; la ligne ne donne plus de fenêtres horaires (le plan sort à « fait », à n'importe quelle heure) : la liste de
    00:01 donne les exports, le Marché se refait juste avant le « fait » (6 h). Un passage qui n'est pas en liste seule garde les fenêtres."""
    conf = yaml.safe_load(Path(VRAI_PASSAGES).read_text(encoding="utf-8"))
    actifs = [p for p in conf["passages"] if p["actif"]]
    yield "vrai passages.yaml : un seul passage actif, 00:01, liste seule", len(actifs) == 1 and actifs[0]["heure"] == "00:01" and actifs[0].get("liste_seule") is True
    ligne = fraicheur.ligne_exports_prochain_passage(donnees(), MAINT, chemin=VRAI_PASSAGES)
    attendu = ("À exporter pour le plan de demain : la liste des exports de 00:01 te les donne ; le Marché (toutes les pages) se refait "
               "juste avant ton « fait » (périmé après 6 h, vérifié à ton « fait »).")
    yield f"liste seule : la ligne dit la liste de 00:01 et le Marché avant « fait » ({ligne[:90]})", ligne == attendu
    yield "liste seule : aucune fenêtre horaire, aucun « 10:40 », aucun « entre … et … »", \
        "10:40" not in ligne and " entre " not in ligne and "avant demain" not in ligne and "avant aujourd'hui" not in ligne
    ligne = fraicheur.ligne_exports_prochain_passage(donnees(marche=30.0), MAINT, chemin=VRAI_PASSAGES)
    yield "liste seule : même ligne quel que soit l'âge des exports (le Marché est toujours dans la liste)", ligne == attendu
    with tempfile.TemporaryDirectory() as tmp:
        ancien = fraicheur.ligne_exports_prochain_passage(donnees(), MAINT, chemin=yaml_passages(tmp, "10:40", 30))
    yield "sans liste_seule : les fenêtres horaires du 18/12 restent (passage de 10:40)", ancien.startswith(PREFIXE) and "(10:40)" in ancien
    routine = (ICI.parent / "docs" / "routine-quotidienne.md").read_text(encoding="utf-8")
    yield "routine : la ligne « À exporter pour demain » du passage de 00:01 est décrite (liste seule)", "28/12 : passage de 00:01 (liste seule)" in routine


def main():
    echecs = 0
    for cas in (cas_contenu, cas_texte, cas_demande, cas_limite, cas_heure, cas_dimanche, cas_plans, cas_contrat_routine, cas_erreur, cas_liste_seule):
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
