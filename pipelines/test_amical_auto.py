"""18/12/2026 (plan d'action, étape 2) : l'amical sort du chemin critique. Clé amical_auto de docs/attentes/jeux/basketvibe.yaml
(défaut faux), lue par UN accesseur (amical_auto.actif) ; faux : aucune fiche d'amical automatique, aucun export, aucune porte, aucune
ligne rouge ni « obligatoire » à cause d'un amical ; vrai : comportement de main ; ligue et coupe identiques dans les deux modes.
  python -I pipelines/test_amical_auto.py   (code 1 si un cas se trompe ; sans base)
"""
import contextlib
import datetime as dt
import re
import sys
import tempfile
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import amical_auto as aa  # noqa: E402
ACCESSEUR_REEL = aa.actif  # test_etat_jour (importé plus bas) remplace aa.actif par un lambda : on garde le vrai accesseur
import aujourdhui as auj  # noqa: E402
import etat_jour as ej  # noqa: E402
import fraicheur as fr  # noqa: E402
import passage_quotidien as pq  # noqa: E402
import plan_court as pc  # noqa: E402
import que_faire_blocs as qfb  # noqa: E402
import aujourdhui_sources as src  # noqa: E402
import experiences_deduites as xd  # noqa: E402
import test_aujourdhui as taj  # noqa: E402
import test_etat_jour as tej  # noqa: E402
import test_que_faire_blocs as tqfb  # noqa: E402
aa.actif = ACCESSEUR_REEL  # le vrai accesseur est testé par cas_accesseur ; mode() le remplace cas par cas

MAINT = dt.datetime(2026, 11, 17, 18, 0)
JOUR = MAINT.date()
S = {"analyste": dt.date(2026, 11, 10), "cles": [], "cibles": [], "police": ""}


@contextlib.contextmanager
def mode(valeur):
    """Force amical_auto pour un cas : tous les consommateurs appellent amical_auto.actif()."""
    ancien = aa.actif
    aa.actif = lambda: valeur
    try:
        yield
    finally:
        aa.actif = ancien


def ligne_em(fid, genre, jour, adv, coup_envoi, verrou):
    return (fid, genre, jour, adv, True, False, None, coup_envoi, verrou, None, None, None, None, None)


def donnees_amical_demain(roster_frais=True):
    """Amical demain 08:00 (verrou 07:45), ligue demain 17:30 (dans les 24 h, aperçu exporté), coupe après-demain. Roster frais ou jamais
    exporté : sans Roster, seule la porte de l'amical dépend du mode."""
    d = tej.donnees(**({"roster_capture": (["dernier_paris"], [("2026-11-17T12:00:00",)])} if roster_frais else {}))
    d["etat_match"] = (tej.COLS_EM, [
        ligne_em("f2", "amical", "2026-11-18", "Adv B", "2026-11-18T08:00:00", "2026-11-18T07:45:00"),
        ligne_em("f1", "ligue", "2026-11-18", "Adv A", "2026-11-18T17:30:00", "2026-11-18T17:15:00")[:9] + ("2026-11-17T12:00:00",) + (None,) * 4,
        ligne_em("f5", "coupe", "2026-11-19", "Adv E", "2026-11-19T20:00:00", "2026-11-19T19:45:00")])
    return d


def portes(manquants):
    return sorted({m["porte"] for m in manquants})


def cas_accesseur():
    yield "la clé amical_auto est dans basketvibe.yaml et vaut vrai (réactivé par l'utilisateur le 22/12)", \
        re.search(r"^amical_auto: true\b", (ICI.parent / "docs/attentes/jeux/basketvibe.yaml").read_text(encoding="utf-8"), re.M) is not None
    yield "l'accesseur lit le yaml : vrai", aa.actif() is True
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "b.yaml"
        f.write_text("amical_auto: true\n", encoding="utf-8")
        ancien, aa.CONFIG = aa.CONFIG, f
        aa.actif.cache_clear()
        vrai = aa.actif()
        f.write_text("autre: 1\n", encoding="utf-8")
        aa.actif.cache_clear()
        absent = aa.actif()
        aa.CONFIG = ancien
        aa.actif.cache_clear()
    yield "clé à vrai : vrai ; clé absente : faux", vrai is True and absent is False
    # 18/12 (étape 2, G7) : un yaml illisible ne fait jamais tomber le plan : faux (le défaut), sans exception
    illisibles = {"fichier absent": None, "YAML invalide": "amical_auto: [true\n  : :", "racine en liste": "- amical_auto: true\n",
                  "racine en texte": "amical_auto", "fichier vide": "", "octets invalides": b"\xff\xfe\x00amical_auto: true",
                  "valeur « true » entre guillemets": "amical_auto: 'true'\n"}
    for nom, contenu in illisibles.items():
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "b.yaml"
            if isinstance(contenu, bytes):
                f.write_bytes(contenu)
            elif contenu is not None:
                f.write_text(contenu, encoding="utf-8")
            ancien, aa.CONFIG = aa.CONFIG, f
            aa.actif.cache_clear()
            try:
                r = aa.actif()
            except Exception as x:  # noqa: BLE001
                r = f"exception {type(x).__name__}"
            finally:
                aa.CONFIG = ancien
                aa.actif.cache_clear()
        yield f"yaml illisible ({nom}) : faux, sans exception", r is False, r
    sources = [p.name for p in ICI.glob("*.py") if not p.name.startswith("test_") and "amical_auto" in p.read_text(encoding="utf-8")
               and "amical_auto: " in p.read_text(encoding="utf-8")]
    yield "une seule lecture de la clé : aucun autre module ne lit « amical_auto: »", sources == [], sources


def cas_portes_fraicheur():
    d = donnees_amical_demain(roster_frais=False)
    with mode(True):
        vrai = fr.verifier(d, MAINT)
    with mode(False):
        faux = fr.verifier(d, MAINT)
    yield "vrai : le Roster est exigé pour l'amical (porte tactique_amical, comme main)", "tactique_amical" in portes(vrai), portes(vrai)
    yield "faux : aucune porte tactique_amical, aucun export demandé à cause de l'amical", "tactique_amical" not in portes(faux), portes(faux)
    yield "ligue et coupe : mêmes manquants dans les deux modes", [m for m in vrai if m["porte"] != "tactique_amical"] == faux
    yield "faux : « Exports à faire » ne cite plus la fiche d'amical", not any("amical" in x for x in fr.lignes_exports(faux)), fr.lignes_exports(faux)
    nom_amical = fr.NOMS["tactique_amical"]
    with mode(True):
        legende_vrai = fr.etape0(vrai)
    with mode(False):
        legende_faux = fr.etape0(vrai)
    yield "vrai : la légende « Seuils de fraîcheur » cite le seuil de la fiche d'amical (comme main)", \
        f"- {nom_amical} : " in legende_vrai.split("Seuils de fraîcheur")[1], legende_vrai
    yield "faux : la légende ne cite plus le seuil de la fiche d'amical, les autres seuils restent", \
        nom_amical not in legende_faux.split("Seuils de fraîcheur")[1] and "Roster de moins de 72 h" not in legende_faux.split("Seuils de fraîcheur")[1] \
        and all(f"- {n} : " in legende_faux for k, n, _ in fr.SEUILS if k != "tactique_amical"), legende_faux


def cas_agents():
    d = donnees_amical_demain()
    with tempfile.TemporaryDirectory() as tmp:
        with mode(True):
            vrai = ej.agents_a_lancer(ej.lignes(ej.construire(d, S, tmp, JOUR, MAINT, tej.CFG), tej.CFG, MAINT), tej.CFG, tmp, JOUR)
        with mode(False):
            etats = ej.lignes(ej.construire(d, S, tmp, JOUR, MAINT, tej.CFG), tej.CFG, MAINT)
            faux = ej.agents_a_lancer(etats, tej.CFG, tmp, JOUR)
            rangs, consignes = qfb.rangs_etat(d, S, tmp, JOUR, MAINT)
    genre = lambda l, g: [e for e in l if e.get("genre") == g]  # noqa: E731
    yield "vrai : l'agent tactique de l'amical est prévu (comme main)", len(genre(vrai, "amical")) == 1, [(e["genre"], e["statut"]) for e in vrai]
    yield "faux : aucun agent tactique d'amical prévu (ni lancé, ni non lancé)", genre(faux, "amical") == [], faux
    yield "ligue et coupe : mêmes agents prévus dans les deux modes", genre(vrai, "ligue") == genre(faux, "ligue") and len(genre(faux, "ligue")) == 1,         [(e["genre"], e["statut"]) for e in faux]
    yield "faux : tous les autres agents sont inchangés", [e for e in vrai if e.get("genre") != "amical"] == faux
    yield "faux : aucune rangée ni consigne de session ne demande la fiche de l'amical",         not any("Adv B" in t or "fiche_amical" in t for _, _, t in rangs) and not any("fiche_amical" in c for c in consignes), (rangs, consignes)


def cas_calendrier():
    d = tej.donnees()
    d["calendrier"] = (["day", "competition_kind", "opponent"], [])
    with mode(True):
        vrai = ej.calendrier_a_refaire(d, MAINT)
    with mode(False):
        faux = ej.calendrier_a_refaire(d, MAINT)
    yield "vrai : aucun amical connu pour demain → ligne « exporte le calendrier »", len(vrai) == 1
    yield "faux : pas d'export du calendrier à cause d'un amical", faux == []


def cas_passage():
    appels = []
    with mode(False):
        t = pq.etiqueter_experiences(executer=lambda *a, **k: appels.append("xd"))
        e = pq.etude_match_engine({}, JOUR, "", passer=lambda *a: appels.append("me") or ["x"])
    yield "faux : ni étiquetage des expériences ni étude Match Engine dans le passage", appels == [], appels
    yield "faux : chacune dit qu'elle est en pause", "en pause" in t and e and "en pause" in e[0], (t, e)
    with mode(True):
        pq.etiqueter_experiences(executer=lambda *a, **k: appels.append("xd") or type("R", (), {"returncode": 0, "stdout": "ok", "stderr": ""})())
        pq.etude_match_engine({}, JOUR, "", passer=lambda *a: appels.append("me") or ["x"])
    yield "vrai : étiquetage et étude tournent comme sur main", appels == ["xd", "me"], appels
    yield "le générateur d'amical reste exécutable à la demande (fonction et script présents)", \
        callable(pq.generer_amical) and (ICI / "fiche_amical_basketvibe.py").is_file()


def cas_pages_manquantes():
    d = {"etat_match": (tej.COLS_EM, [])}
    r = {"manque": "quarts", "day": dt.date(2026, 11, 16), "libelle": "Adv B"}
    with mode(True):
        vrai = auj.lecteurs_page_amical(d, r, [])
        phrase_vrai = pc.phrase_page(d, "amical", dt.date(2026, 11, 16), "Adv B", "quarts", [])
    with mode(False):
        faux = auj.lecteurs_page_amical(d, r, [])
        phrase_faux = pc.phrase_page(d, "amical", dt.date(2026, 11, 16), "Adv B", "quarts", [])
        ligue = pc.phrase_page(d, "ligue", dt.date(2026, 11, 16), "Adv A", "quarts", [])
    yield "vrai : la page du dernier amical joué est « besoin » (obligatoire, comme main)", vrai[0] == "besoin" and "obligatoire" in phrase_vrai
    yield "faux : la page d'amical reste proposée, facultative, sans le mot « obligatoire »", \
        faux == (None, None) and "facultative" in phrase_faux and "obligatoire" not in phrase_faux, phrase_faux
    yield "la page d'un match de ligue reste obligatoire dans les deux modes", "obligatoire" in ligue, ligue


def cas_matchs_24h():
    d = donnees_amical_demain()
    with mode(True):
        vrai = pc.matchs_24h(d, JOUR, MAINT)
    with mode(False):
        faux = pc.matchs_24h(d, JOUR, MAINT)
    am_v = next(l for l in vrai if " amical " in l)
    am_f = next(l for l in faux if " amical " in l)
    cmd = "python -I pipelines/fiche_amical_basketvibe.py 2026-11-18 adv-b-18-11"
    # 22/12 (utilisateur : « je ne génère rien, moi ») : plus de commande donnée à l'utilisateur
    yield "vrai : fiche pas encore écrite, sans commande", am_v == f"- amical 18/11 08:00 Adv B : {pc.FICHE_A_VENIR}" and "python" not in am_v, am_v
    yield "faux : ligne neutre, l'amical reste listé avec la commande à la demande", \
        am_f == f"- amical 18/11 08:00 Adv B : pas de fiche automatique — sur demande : {cmd}", am_f
    yield "ligue : lignes identiques dans les deux modes", [l for l in vrai if " ligue " in l] == [l for l in faux if " ligue " in l] \
        and any(" ligue " in l for l in faux)


@contextlib.contextmanager
def ancienne_fiche(perimee):
    """Une fiche existe déjà pour chaque match ; plan_court._perimee dit `perimee` (None : à jour)."""
    f_ancien, p_ancien = pc.fiche_du_match, pc._perimee
    pc.fiche_du_match = lambda m, jour: ("outputs/basketvibe/briefs/ancienne.md", None)
    pc._perimee = lambda fiche, m, donnees, maintenant: perimee
    try:
        yield
    finally:
        pc.fiche_du_match, pc._perimee = f_ancien, p_ancien


def cas_matchs_24h_fiche_perimee():
    d = donnees_amical_demain()
    cmd = "python -I pipelines/fiche_amical_basketvibe.py 2026-11-18 adv-b-18-11"
    with ancienne_fiche("Roster plus récent"):
        with mode(False):
            faux = pc.matchs_24h(d, JOUR, MAINT)
        with mode(True):
            vrai = pc.matchs_24h(d, JOUR, MAINT)
    with ancienne_fiche(None):
        with mode(False):
            a_jour = pc.matchs_24h(d, JOUR, MAINT)
    am = lambda l: next(x for x in l if " amical " in x)  # noqa: E731
    yield "faux, ancienne fiche périmée : « pas de fiche automatique (l'ancienne est périmée) — sur demande : <commande> »", \
        am(faux) == f"- amical 18/11 08:00 Adv B : pas de fiche automatique (l'ancienne est périmée) — sur demande : {cmd}", am(faux)
    yield "faux : jamais « à régénérer » pour un amical", not any("régénérer" in x for x in faux if " amical " in x), faux
    yield "faux, ancienne fiche à jour : le lien reste", am(a_jour).startswith("- amical 18/11 08:00 Adv B : fiche ") and "ancienne.md" in am(a_jour), a_jour
    yield "vrai : « fiche périmée — à régénérer » comme main", "fiche périmée (Roster plus récent) — à régénérer, ne pas la saisir" in am(vrai), am(vrai)
    yield "ligue périmée : « à régénérer » dans les deux modes", [x for x in faux if " ligue " in x] == [x for x in vrai if " ligue " in x] \
        and any("à régénérer" in x for x in faux if " ligue " in x), faux


def plan_detaille(valeur, perimee=None, vieux=False, tactique=True, etat_match=True):
    """aujourdhui.plan du soir du 06/11 (jeu de test_aujourdhui), amical demain 07:45 : brief tactique-amical (`tactique`), calendrier
    (`etat_match`), fiche jugée périmée (`perimee` : raison ou None)."""
    d = taj.figees()
    if etat_match:
        d["etat_match"] = (tej.COLS_EM, [ligne_em("fK", "amical", (taj.JOUR + dt.timedelta(days=1)).isoformat(), "Knight Jays",
                                                  "2026-11-07T08:00:00", "2026-11-07T07:45:00")])
    brief = [{"type": "amical", "match": "Knight Jays", "manche": None, "lieu": "domicile", "date": taj.JOUR + dt.timedelta(days=1),
              "verrou": "07:45", "preuves": [], "fichier": "briefs/2026-11-06-tactique-amical-knight-jays-07-11.md", "age": 0,
              "vieux": vieux}] if tactique else []
    ancien = pc._perimee
    pc._perimee = lambda fiche, m, donnees, maintenant: perimee
    try:
        with mode(valeur):
            return auj.plan(d, {}, taj.JOUR, taj.SOIR, "", {"tactique": brief})
    finally:
        pc._perimee = ancien


def lignes_amical(p):
    return [a for a in p["actions"] if "Knight Jays" in a[2] or "preset amical" in a[2] or "amical" in a[2].lower()]


def cas_restes_amical_plan_detaille():
    vrai = plan_detaille(True)
    faux_ajour = plan_detaille(False)
    faux_perimee = plan_detaille(False, perimee="Roster plus récent")
    faux_vieux = plan_detaille(False, vieux=True)
    sans_brief_vrai = plan_detaille(True, tactique=False)
    sans_brief_faux = plan_detaille(False, tactique=False)
    yield "vrai : « Amical contre Knight Jays : saisis la tactique maintenant » priorité 1 (comme main)", \
        any(a[1] == 1 and "Amical contre Knight Jays" in a[2] and "saisis la tactique maintenant" in a[2] for a in vrai["actions"]), vrai["actions"]
    yield "faux : aucune action d'amical avec un brief d'amical à jour", lignes_amical(faux_ajour) == [], lignes_amical(faux_ajour)
    yield "faux, fiche à jour : « fiche d'amical déjà écrite : saisie facultative » dans les autres points, jamais une action", \
        any("Knight Jays" in i and "fiche d'amical déjà écrite : saisie facultative" in i for i in faux_ajour["infos"]), faux_ajour["infos"]
    yield "faux, fiche périmée : rien (ni action ni ligne d'information)", \
        lignes_amical(faux_perimee) == [] and not any("Knight Jays" in i for i in faux_perimee["infos"]), (faux_perimee["actions"], faux_perimee["infos"])
    yield "faux, brief vieux : rien", lignes_amical(faux_vieux) == [] and not any("Knight Jays" in i for i in faux_vieux["infos"])
    yield "vrai : « Avant 07:45 : preset amical » est une action de l'agenda (comme main)", \
        any("preset amical" in a[2] for a in sans_brief_vrai["actions"]), sans_brief_vrai["actions"]
    yield "faux : « Avant 07:45 : preset amical » est ignorée", not any("preset amical" in a[2] for a in sans_brief_faux["actions"]), sans_brief_faux["actions"]
    yield "faux : aucune action rouge (priorité 1) à cause de l'amical", not any(a[1] == 1 and "mical" in a[2] for a in faux_ajour["actions"] + sans_brief_faux["actions"])
    yield "la ligue du soir est identique dans les deux modes", [a for a in vrai["actions"] if "Póvoa" in a[2]] == [a for a in faux_ajour["actions"] if "Póvoa" in a[2]]


def cas_page_amical_joue_etat_jour():
    apres = dt.datetime(2026, 11, 18, 22, 0)
    ev = tej.match(genre="amical", adversaire="Adv B", joue=True, page_at=None, fiche=tej.FICHE, ecran=tej.ECRAN)
    with mode(True):
        vrai = ej.etat_evenement(ev, tej.CFG, apres)
    with mode(False):
        faux = ej.etat_evenement(ev, tej.CFG, apres)
        ligue = ej.etat_evenement(tej.match(genre="ligue", joue=True, page_at=None, fiche=tej.FICHE, ecran=tej.ECRAN), tej.CFG, apres)
    yield "vrai : « exporte la page du match amical contre Adv B » est une action (comme main)", \
        vrai["prochain"] == "joue" and vrai["action"] and vrai["consigne"].startswith("exporte la page du match amical contre Adv B"), vrai
    yield "faux : la page de l'amical est facultative, aucune action, aucun export", \
        faux["prochain"] == "joue" and not faux["action"] and "facultative" in faux["consigne"] and "exporte" not in faux["consigne"], faux
    yield "faux : aucune rangée d'export pour cet amical", ej.exports([faux]) == [] and ej.exports([vrai]) != [], faux
    yield "la page d'un match de ligue reste une action dans le mode faux", ligue["action"] and ligue["consigne"].startswith("exporte la page du match de ligue"), ligue


def cas_ligne_match_engine():
    with mode(False):
        faux = pc.ligne_match_engine({"moteur": None}, [], JOUR)
    with mode(True):
        l = pc.ligne_match_engine({"moteur": None}, [], JOUR)
    ligue_main = l.rsplit(" · ", 1)[1]  # partie ligue produite par main (mode vrai = main), sans amical : « chiffres des études… ; nos matchs de ligue : … »
    yield "faux : commence par la phrase courte « tests d'amical en pause — fiche sur demande »", \
        faux.startswith("Match Engine : tests d'amical en pause — fiche sur demande"), faux
    yield "faux, ligue seule : la partie ligue est celle de main, caractère par caractère (R2 : sans amical, aucune différence)", \
        faux == f"Match Engine : tests d'amical en pause — fiche sur demande · {ligue_main}" and "nos matchs de ligue : " in faux, (faux, ligue_main)
    yield "faux : UNE seule ligne", "\n" not in faux
    yield "vrai : la ligne détaillée de main", l.startswith("Match Engine : fiches du jour — "), l


def cas_ligne_match_engine_faux_sans_compteurs():
    """H2 (18/12) : en mode faux, la ligne n'appelle pas compteurs_amicaux (calcul inutile, risque d'exception) ; la sortie ne change pas."""
    moteur = {"moteur": {"choix": {"fichier": {}}}}
    ancien = pc.compteurs_amicaux

    def leve(_m):
        raise RuntimeError("compteurs_amicaux appelé en mode faux")

    try:
        pc.compteurs_amicaux = lambda _m: "compteurs"
        with mode(False):
            attendu = pc.ligne_match_engine(moteur, [], JOUR)
        pc.compteurs_amicaux = leve
        with mode(False):
            try:
                faux = pc.ligne_match_engine(moteur, [], JOUR)
            except RuntimeError as x:
                faux = f"exception : {x}"
        with mode(True):
            try:
                vrai = pc.ligne_match_engine(moteur, [], JOUR)
            except RuntimeError:
                vrai = None
    finally:
        pc.compteurs_amicaux = ancien
    yield "faux : un compteurs_amicaux qui lève ne fait pas tomber la ligne, sortie identique", faux == attendu and "compteurs" not in faux, faux
    yield "vrai : la ligne appelle toujours compteurs_amicaux (l'exception remonte)", vrai is None


def cas_plan_court_complet():
    d = donnees_amical_demain()
    with mode(True):
        vrai = pc.construire({"actions": []}, d, JOUR, MAINT, S=S, police="", base="/nonexistent")
    with mode(False):
        faux = pc.construire({"actions": []}, d, JOUR, MAINT, S=S, police="", base="/nonexistent")
    yield "faux : le plan court ne contient ni « obligatoire » ni export causés par l'amical", \
        "tactique_amical" not in faux and not any("amical" in l and "obligatoire" in l for l in faux.splitlines())
    yield "faux : la ligne Match Engine est la ligne courte", "Match Engine : tests d'amical en pause — fiche sur demande" in faux
    yield "vrai et faux ne diffèrent que par l'amical (exports, Match Engine, matchs des 24 h)", \
        [l for l in vrai.splitlines() if "amical" not in l.lower() and "Match Engine" not in l and "Roster" not in l and "Équipe" not in l] \
        == [l for l in faux.splitlines() if "amical" not in l.lower() and "Match Engine" not in l and "Roster" not in l and "Équipe" not in l]


def cas_bloc_2_et_exports():
    d = donnees_amical_demain()
    d["calendrier"] = (["day", "competition_kind", "opponent", "coup_envoi_paris", "verrou_paris"],
                       [("2026-11-18", "amical", "Adv B", "2026-11-18T08:00:00", "2026-11-18T07:45:00")])
    with tempfile.TemporaryDirectory() as tmp:
        with mode(True):
            lv, cv = qfb.bloc_2(d, S, JOUR, MAINT, tmp)
        with mode(False):
            lf, cf = qfb.bloc_2(d, S, JOUR, MAINT, tmp)
    yield "vrai : consigne de session « générer la fiche de l'amical » (comme main)", any("générer la fiche de l'amical" in c for c in cv), cv
    yield "faux : aucune consigne de session pour l'amical, la commande est dite « sur demande »", \
        cf == [] and any("sur demande" in l and "fiche_amical_basketvibe.py" in l for l in lf), (lf, cf)
    yield "les écrans d'amical restent déclarés (code exécutable à la demande)", len(auj.ECRANS_AMICAL) == 2


def cas_ecrans_amical_exports():
    """Le filtre ECRANS_AMICAL d'aujourdhui.plan : liste et tactique d'amical jamais exportés, amical à l'agenda de demain."""
    d = taj.figees()
    d["gold.bv_exports_state"] = (["ordre", "ecran", "pour_quoi", "dernier_paris", "age_h", "statut"],
                                  [(3, auj.ECRANS_AMICAL[0], "amicaux", None, None, "🟥 jamais"), (4, auj.ECRANS_AMICAL[1], "tactique", None, None, "🟥 jamais"),
                                   (13, "Personnel", "staff", None, None, "🟥 jamais")])
    with mode(True):
        vrai = auj.plan(d, {}, taj.JOUR, taj.SOIR, "", {})["exports"]
    with mode(False):
        faux = auj.plan(d, {}, taj.JOUR, taj.SOIR, "", {})["exports"]
    yield "vrai : « Amicaux (liste) » et « Amical : tactique du match » sont des exports (amical à l'agenda, comme main)", \
        all(any(e.startswith(nom) for e in vrai) for nom in auj.ECRANS_AMICAL), vrai
    yield "faux : aucun des deux écrans d'amical n'est un export", not any(e.startswith(nom) for e in faux for nom in auj.ECRANS_AMICAL), faux
    yield "faux : les autres exports restent (Personnel)", any(e.startswith("Personnel") for e in faux) and [e for e in vrai if e.startswith("Personnel")] \
        == [e for e in faux if e.startswith("Personnel")], faux


def cas_bloc_6_information():
    with tempfile.TemporaryDirectory() as tmp:
        exp = src.lire_experiences(tmp, JOUR)
        moteur = {"jour_amical": JOUR + dt.timedelta(days=1), "choix": xd.choix([], exp, JOUR + dt.timedelta(days=1))}
        with mode(True):
            lv, _ = qfb.bloc_6(tqfb.donnees_t5(), [], JOUR, exp, "", moteur=moteur)
        with mode(False):
            lf, _ = qfb.bloc_6(tqfb.donnees_t5(), [], JOUR, exp, "", moteur=moteur)
    info = [l for l in lf if l.startswith("Tests d'amical en pause (information, aucun blocage) : ")]
    yield "faux : le bloc 6 porte UNE ligne « Tests d'amical en pause (information, aucun blocage) : » avec les compteurs", \
        len(info) == 1 and "amicaux (prochain amical " in info[0] and "E1 " in info[0], lf
    yield "faux : la ligne d'information est la dernière, jamais une action ni « obligatoire »", \
        lf[-1] == info[0] and "obligatoire" not in info[0] and "exporte" not in info[0], lf
    yield "vrai : aucune ligne « Tests d'amical en pause »", not any("Tests d'amical en pause" in l for l in lv), lv


CAS = [cas_accesseur, cas_portes_fraicheur, cas_agents, cas_calendrier, cas_passage, cas_pages_manquantes, cas_matchs_24h, cas_matchs_24h_fiche_perimee,
       cas_restes_amical_plan_detaille, cas_page_amical_joue_etat_jour, cas_ligne_match_engine, cas_ligne_match_engine_faux_sans_compteurs, cas_plan_court_complet, cas_bloc_2_et_exports,
       cas_ecrans_amical_exports, cas_bloc_6_information]


def main():
    ok = ko = 0
    for cas in CAS:
        try:
            for r in cas():
                nom, vrai = r[0], r[1]
                if vrai:
                    ok += 1
                else:
                    ko += 1
                    print(f"ÉCHEC {nom} {r[2] if len(r) > 2 else ''}"[:600])
        except Exception as x:  # noqa: BLE001
            ko += 1
            print(f"ÉCHEC {cas.__name__} : {type(x).__name__} {x}"[:600])
    print(f"{ok}/{ok + ko}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.exit(main())
