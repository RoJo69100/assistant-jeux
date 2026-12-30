"""Tests de la porte de fraîcheur (pipelines/fraicheur.py, 30/11) : export frais, périmé, absent ; Étape 0 ; agents refusés ;
fatigue « inconnue » ; écran Adversaires « tous les joueurs » accepté. Sans réseau ni base.
Lancer : python -I pipelines/test_fraicheur.py   (code 1 si un cas se trompe)
"""
import datetime as dt
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import amical_auto  # noqa: E402
amical_auto.actif = lambda: True  # 18/12 (étape 2) : ce test affirme le comportement d'avant, amical_auto vrai ; le mode faux est dans test_amical_auto
import composition  # noqa: E402
import etat_jour as ej  # noqa: E402
import fraicheur as fr  # noqa: E402

MAINT = dt.datetime(2026, 11, 30, 11, 20)  # lundi ; dernier dimanche 04:00 = 29/11 04:00
ECHECS = []


def ok(nom, cond):
    print(("OK   " if cond else "FAUX ") + nom)
    if not cond:
        ECHECS.append(nom)


def etat(**ages):
    """ages : écran -> heures (None = absent de la vue)."""
    lignes = [[e, None if h is None else (MAINT - dt.timedelta(hours=h)).isoformat()] for e, h in ages.items()]
    return ["ecran", "dernier_paris"], lignes


FRAIS = {fr.ROSTER: 2, fr.MARCHE: 2, fr.ENCHERES: 2, fr.FINANCES: 2, fr.ENTRAINEMENT: 2}
COLS_M = ["fixture_id", "competition_kind", "day", "opponent", "played", "coup_envoi_paris", "apercu_paris", "page_paris"]
J12 = ["j12", "ligue", "2026-11-28", "Chara legends", True, "2026-11-28T20:00:00", "2026-11-28T10:00:00", "2026-11-28T22:30:00"]
J13 = ["j13", "ligue", "2026-11-30", "Eindhoven Wizards", False, "2026-11-30T20:00:00", "2026-11-30T10:39:00", None]
AMI = ["a1", "amical", "2026-12-01", "Cordoba Knicks", False, "2026-12-01T08:00:00", None, None]


def donnees(ages=None, matchs=(J12, J13, AMI)):
    return {"gold.bv_exports_state": etat(**(FRAIS if ages is None else ages)), "etat_match": (COLS_M, [list(m) for m in matchs])}


# 1. Tout frais : porte ouverte
ok("tout frais -> aucune ligne", fr.verifier(donnees(), MAINT) == [])
ok("dernier dimanche 04:00", fr.dernier_dimanche_4h(MAINT) == dt.datetime(2026, 11, 29, 4))

# 2. Roster périmé (72 h, 27/11) : fiche de ligue fermée ; amical ouvert (< 72 h ? 72 n'est pas < 72 -> fermé)
m = fr.verifier(donnees(dict(FRAIS, **{fr.ROSTER: 72})), MAINT)
ok("Roster 72 h -> tactique_ligue fermée", "tactique_ligue" in fr.portes_fermees(m))
ok("Roster 72 h -> tactique_amical fermée (seuil < 72 h)", "tactique_amical" in fr.portes_fermees(m))
m = fr.verifier(donnees(dict(FRAIS, **{fr.ROSTER: 30})), MAINT)
ok("Roster 30 h -> ligue fermée, amical ouvert", fr.portes_fermees(m) == {"tactique_ligue"})
# Roster de moins de 24 h mais antérieur au dimanche 04:00 (lundi 03:00 -> 8 h avant ; ici dimanche 03:00 = 32 h, donc test à 23 h le lundi)
lundi = dt.datetime(2026, 11, 30, 3, 30)
ages = dict(FRAIS)
d = donnees(ages)
d["gold.bv_exports_state"][1][0][1] = dt.datetime(2026, 11, 29, 3, 0).isoformat()  # Roster dimanche 03:00, avant le traitement
ok("Roster < 24 h mais avant dimanche 04:00 -> ligue fermée", "tactique_ligue" in fr.portes_fermees(fr.verifier(d, lundi)))

# 3. Roster absent
m = fr.verifier(donnees({k: v for k, v in FRAIS.items() if k != fr.ROSTER}), MAINT)
ok("Roster absent -> « jamais exporté »", any(x["ecran"] == fr.ROSTER and x["age"] == "jamais exporté" for x in m))

# 4. Page du J12 absente
j12 = list(J12)
j12[7] = None
m = fr.verifier(donnees(matchs=(j12, J13, AMI)), MAINT)
ok("page J12 absente -> ligue fermée", any("Chara legends" in x["quoi"] for x in m) and fr.portes_fermees(m) == {"tactique_ligue"})

# 4 bis. 21/12 (décision de l'utilisateur) : la page du dernier match de ligue = box par quart (period-box) OU aperçu d'après-match
# (aperçu capturé à coup d'envoi + durée du match ou après). Le site ne sert plus period-box depuis le 16/12 (Wrzos Zmigrod du 19/12).
def porte_page(apercu, page):
    j = list(J12)
    j[6], j[7] = apercu, page
    return [x for x in fr.verifier(donnees(matchs=(j, J13, AMI)), MAINT) if x["ecran"] == "page du match de ligue j12"]


ok("box par quart absent + aperçu d'après-match -> porte ouverte", porte_page("2026-11-28T22:30:00", None) == [])
ok("aperçu d'après-match pile à coup d'envoi + durée -> porte ouverte", porte_page("2026-11-28T22:00:00", None) == [])
ok("aperçu d'avant le match seul -> porte fermée", len(porte_page("2026-11-28T10:00:00", None)) == 1)
ok("aperçu pendant le match seul -> porte fermée", len(porte_page("2026-11-28T21:00:00", None)) == 1)
ok("ni aperçu ni box -> porte fermée", len(porte_page(None, None)) == 1)
ok("box par quart présent -> porte ouverte comme avant", porte_page("2026-11-28T10:00:00", "2026-11-28T22:30:00") == [])


# 4 ter. 21/12 15:24 (utilisateur) : un aperçu dont le contenu dit « match terminé » (kind = finished, colonne apercu_fini_paris)
# ouvre la porte quelle que soit son heure de capture ; « coup d'envoi + 2 h » reste le second critère.
def porte_fini(apercu, fini):
    j = list(J12) + [fini]
    j[6], j[7] = apercu, None
    d = {"gold.bv_exports_state": etat(**FRAIS), "etat_match": (COLS_M + ["apercu_fini_paris"], [j, J13 + [None], AMI + [None]])}
    return [x for x in fr.verifier(d, MAINT) if x["ecran"] == "page du match de ligue j12"]


ok("aperçu « terminé » capturé avant coup d'envoi + 2 h -> porte ouverte", porte_fini("2026-11-28T21:45:00", "2026-11-28T21:45:00") == [])
ok("aperçu non terminé capturé avant le match -> porte fermée", len(porte_fini("2026-11-28T10:00:00", None)) == 1)
ok("aucun aperçu -> porte fermée", len(porte_fini(None, None)) == 1)

# 5. Aperçu de l'adversaire : pris la veille du match ou le jour même, il est bon (30/12, « fiche périmée ? je l'ai faite hier »)
j13 = list(J13)
j13[6] = "2026-11-29T09:00:00"
m = fr.verifier(donnees(matchs=(J12, j13, AMI)), MAINT)
ok("aperçu pris la veille (26 h) -> ligue ouverte", not any("aperçu" in x["quoi"] for x in m))
j13[6] = "2026-11-28T23:00:00"
m = fr.verifier(donnees(matchs=(J12, j13, AMI)), MAINT)
ok("aperçu pris l'avant-veille -> ligue fermée", any("aperçu" in x["quoi"] for x in m) and "tactique_ligue" in fr.portes_fermees(m))

# 6. Sans match de ligue ni amical : seules transferts et entraînement comptent
m = fr.verifier(donnees(dict(FRAIS, **{fr.ROSTER: 200}), matchs=()), MAINT)
ok("pas de match -> Roster vieux sans effet", m == [])

# 7. Transferts et entraînement
m = fr.verifier(donnees(dict(FRAIS, **{fr.MARCHE: 67, fr.ENCHERES: None})), MAINT)
ok("Marché 67 h -> transferts fermée ; Mes enchères absente sans effet", fr.portes_fermees(m) == {"transferts"} and len(m) == 1)
m = fr.verifier(donnees(dict(FRAIS, **{fr.ENTRAINEMENT: 73})), MAINT)
ok("Entraînement du 27/11 -> entrainement fermée", fr.portes_fermees(m) == {"entrainement"})
m = fr.verifier(donnees(dict(FRAIS, **{fr.ENTRAINEMENT: 20})), MAINT)
ok("Entraînement de dimanche 15:20 -> ouverte", m == [])

# 8. Étape 0 : en-tête, une ligne par export (fusion), seuils affichés
m = fr.verifier(donnees(dict(FRAIS, **{fr.ROSTER: 72, fr.MARCHE: 67})), MAINT)
t = fr.etape0(m)
ok("Étape 0 en tête", t.startswith("## Étape 0 : exports à faire avant tout"))
ok("Roster une seule ligne (ligue + amical fusionnés)", t.count("la page Équipe (Roster") == 1)
ok("seuils affichés", all(n in t for _, n, _ in fr.SEUILS) and "dernier dimanche 04:00" in t)
ok("âge écrit", "export de 72 h" in t)

# 9. Consignes filtrées et agents refusés
c = fr.filtrer_consignes(["lance l'agent tactique (aperçu)", "python -I pipelines/evaluer_decisions.py", "python pipelines/dossier.py basketvibe vente"],
                         {"tactique_ligue", "transferts"})
ok("consignes : agent tactique et dossier retirés", c == ["python -I pipelines/evaluer_decisions.py"])
cfg = {"agents": [{"type": "match", "genre": "ligue", "prochain": "fiche", "agent": "tactique", "sortie": "briefs/{jour}-tactique-x.md"}],
       "agents_plafond": 3, "agents_hors_plafond": ["tactique"]}
with tempfile.TemporaryDirectory() as tmp:
    ag = Path(tmp) / "agents"
    ag.mkdir()
    (ag / "tactique.md").write_text("x", encoding="utf-8")
    etats = [{"action": True, "type": "match", "genre": "ligue", "prochain": "fiche", "id": "j13", "evenement": "J13", "consigne": "fiche"}]
    m = fr.verifier(donnees(dict(FRAIS, **{fr.ROSTER: 72})), MAINT)
    r = ej.agents_a_lancer(etats, cfg, Path(tmp), MAINT.date(), ag, manquants=m)
    ok("agent tactique refusé (Roster périmé)", r[0]["statut"] == "refus" and "exports périmés" in r[0]["raison"])
    r = ej.agents_a_lancer(etats, cfg, Path(tmp), MAINT.date(), ag, manquants=[])
    ok("agent tactique lancé (porte ouverte)", r[0]["statut"] == "a_lancer")

# 10. Fatigue : Roster périmé -> « inconnue », aucun chiffre
j = [{"nom": "Bonnet", "minutes": 24, "q": ["SG"]}]
ok_joue = ej._joue({"nom": "Bonnet", "minutes": 24})
infos = ej.infos_fatigue([{"nom": "Bonnet", "minutes": 24}], {"Bonnet": (20.35, "2026-11-27")}, 20, dt.date(2026, 11, 30), inconnue=True)
ok("fatigue inconnue sans chiffre", len(infos) == 1 and "inconnue" in infos[0] and "13,5" not in infos[0] and "≈" not in infos[0])
infos = ej.infos_fatigue([{"nom": "Bonnet", "minutes": 24}], {"Bonnet": (20.35, "2026-11-27")}, 20, dt.date(2026, 11, 30))
ok("Roster frais : estimation gardée", len(infos) == 1 and "≈" in infos[0])
ok("roster_frais faux à 72 h", not fr.roster_frais(donnees(dict(FRAIS, **{fr.ROSTER: 72})), MAINT))

# 11. Écran Adversaires « tous les joueurs » accepté
FICHE = ("| Joueur | Poste | Q1 | Q2 | Q3 | Q4 | Prol. | Min | Off. focus | Rôle | Tir | Agress. |\n|---|---|---|---|---|---|---|---|---|---|---|---|\n"
         "| Baron | PG | PG | PG | — | PG | — | 36 | 3 | 3 | 3 | 3 |\n\n"
         "| Adversaire | Poste | Focus défensif (1-5) | Zone |\n|---|---|---|---|\n"
         "| Tous les joueurs de Cordoba Knicks (noms inconnus) | tous | 3 | Perimeter (1) |\n")
f = composition.lire_fiche(FICHE)
ok("« tous les joueurs » accepté", f is not None and f[1] == [["Tous les joueurs de Cordoba Knicks (noms inconnus)", "tous", 3, "Perimeter"]])
NOMME = FICHE + "\n| Adversaire | Poste | Focus | Zone |\n|---|---|---|---|\n| Roze | PG | 4 | Rim (3) |\n"
f = composition.lire_fiche(NOMME)
ok("joueurs nommés prioritaires sur « tous »", f is not None and f[1] == [["Roze", "PG", 4, "Rim"]])

# 13. 30/11 20:21 : match de ligue en cours (coup d'envoi 20:00) → sa page n'est pas encore demandée (durée du match 2 h)
j13_page = list(J13)
m = fr.verifier(donnees(matchs=(J12, j13_page, AMI)), dt.datetime(2026, 11, 30, 20, 21))
ok("match en cours : pas de « page du match » demandée", not [x for x in m if x["ecran"].startswith("page du match")])
m = fr.verifier(donnees(matchs=(J12, j13_page, AMI)), dt.datetime(2026, 11, 30, 22, 5))
ok("match fini (+2 h) sans page : page demandée", [x for x in m if x["ecran"] == "page du match de ligue j13"])

# 12. 30/11 19:43 : lecture de gold.bv_exports_state en échec (base indisponible) → jamais « jamais exporté »
d = donnees()
d["gold.bv_exports_state"] = None
m = fr.verifier(d, MAINT)
ok("lecture en échec : aucune ligne « jamais exporté »", m and all("jamais exporté" not in x["age"] for x in m))
ok("lecture en échec : « lecture impossible » et portes fermées", all("lecture impossible" in x["age"] for x in m if x["ecran"] in
   (fr.ROSTER, fr.MARCHE, fr.FINANCES, fr.ENTRAINEMENT)) and {"transferts", "entrainement"} <= fr.portes_fermees(m))

print(f"\n{len(ECHECS)} échec(s)")
sys.exit(1 if ECHECS else 0)
