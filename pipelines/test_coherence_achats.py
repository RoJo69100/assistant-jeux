"""Un seul calcul du prix d'achat (09/12, consigne de l'utilisateur) : le plan court, le détail (table « Qui acheter ») et le passage
quotidien (candidats de la police) donnent la même décision et le même plafond pour chaque annonce. Données réelles figées du
09/12 15:14 (pipelines/jeu_essai/2026-12-09/marche.json, Marché réduit à 5 annonces) : Saxena (1 499 999, capacité 1 513 977,
gain d'ajustement −0,70), Daukantas (800 000, −5,10), Gentile (150 000 ; gold.bv_market_bargains lui donnait 959 500, règle du
12/11), Estrada (16 ans, fin 16:53 : testable) et Babii (17 ans, fin le 11/12 : trop tôt). Police du jour vide : les candidats
sont ceux que le passage enverrait à la police.

  python -I pipelines/test_coherence_achats.py
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import aujourdhui as auj  # noqa: E402
import etat_jour as ej  # noqa: E402
import jeunes_d_abord as jd  # noqa: E402
import passage_quotidien as pq  # noqa: E402
import plan_court as pc  # noqa: E402

JOUR, MAINTENANT = dt.date(2026, 12, 9), dt.datetime(2026, 12, 9, 15, 20)
NOMS = ("Mohit Saxena", "Ernestas Daukantas", "Alessandro Gentile", "Fernando Estrada", "Volodymyr Babii")
S = {"cibles": [], "police": "", "refus_police": "", "analyste": None, "tactique": [], "cles": [], "experiences": {}}
SEUIL = 250000


def _val(v):
    if isinstance(v, dict) and "__dt__" in v:
        x = dt.datetime.fromisoformat(v["__dt__"])
        return x.date() if v.get("date") else x
    return v


def charger(chemin=ICI / "jeu_essai" / "2026-12-09" / "marche.json"):
    brut = json.loads(Path(chemin).read_text(encoding="utf-8"))
    return {k: (v if v is None or v == "rejeu" else (v["cols"], [[_val(x) for x in r] for r in v["rows"]])) for k, v in brut.items()}


def montant(t):
    return float(re.sub(r"\D", "", t)) if t and re.search(r"\d", t) else None


def du_court(texte, nom):
    """(décision, plafond) d'un joueur dans le plan court ; absent ou « ignorer » = ignorer."""
    for l in texte.splitlines():
        if nom not in l:
            continue
        if l.startswith("| "):  # 28/12 : tableau Transferts (Priorité | Joueur | … | Enchère max | … | Verdict)
            c = [x.strip() for x in l.strip().strip("|").split("|")]
            if len(c) == 10 and c[1] == nom:
                if c[0].startswith("🟩") or "Police : ne pas" in c[9]:
                    return "ignorer", None
                return ("tester" if c[9].startswith("tester") else "acheter"), montant(c[6])
            continue
        m = re.search(re.escape(nom) + r"[^;]*?, enchère max ([\d  ]+)", l)
        if re.search(r"(amélioration|revente|jeune) : " + re.escape(nom), l) and m:
            return "acheter", montant(m.group(1))
        seg = l.split(nom, 1)[1].split(" ; ")[0]
        if re.match(r"[^:]*: signer", seg):
            p = re.search(r"(?:plafond|max) ([\d  ]+)", seg)
            return "acheter", montant(p.group(1)) if p else None
        if re.match(r"[^:]*: tester", seg):
            p = re.search(r"plafond ([\d  ]+)", seg)
            return "tester", montant(p.group(1)) if p else None
    return "ignorer", None


def du_detail(texte, nom):
    """(décision, plafond) d'un joueur dans la table « Qui acheter » du détail ; None s'il n'y est pas."""
    lignes = texte.splitlines()
    i = next((k for k, l in enumerate(lignes) if l.startswith("**Qui acheter")), None)
    if i is None:
        return None
    entete = next(l for l in lignes[i:] if l.startswith("| Nom"))
    cols = [c.strip() for c in entete.strip("|").split("|")]
    for l in lignes[i:]:
        if l.startswith(f"| {nom} |"):
            cel = [c.strip() for c in l.strip("|").split("|")]
            dec = cel[-1].lower()
            d = "acheter" if dec.startswith(("oui", "acheter")) else "tester" if dec.startswith("tester") else "ignorer"
            return d, montant(cel[cols.index("Plafond")]) if d != "ignorer" else None
        if l.strip() == "" and lignes.index(l) > i + 2:
            break
    return None


def sorties(d):
    res = auj.plan(d, {}, JOUR, MAINTENANT, "", S)
    court = pc.construire(res, d, JOUR, MAINTENANT, None, jd.lignes_du_jour(ej.charger_offres(), res.get("capacite")), police="", fiches=[])
    detail, _ = auj.rendre_jour(res, d, {}, JOUR, MAINTENANT, S, fait="")
    _, cands = pq.passage_police((d, {}, 0, ""), JOUR, MAINTENANT, S, "", refus="test : rien n'est lancé")
    return court, detail, {c["nom"]: c["max"] for c in cands}


def test_meme_decision_et_meme_plafond_partout():
    d = charger()
    court, detail, police = sorties(d)
    ecarts = []
    for nom in NOMS:
        c, t = du_court(court, nom), du_detail(detail, nom)
        if t is not None and (c[0] != t[0] or (c[0] != "ignorer" and c[1] != t[1])):
            ecarts.append(f"{nom} : plan court {c}, détail {t}")
        attendu = c[0] == "acheter" and c[1] is not None and c[1] > SEUIL
        if attendu != (nom in police) or (attendu and police[nom] != c[1]):
            ecarts.append(f"{nom} : plan court {c}, police {police.get(nom)}")
    assert not ecarts, "\n".join(ecarts)


def test_chaque_annonce_des_24_h_est_dans_le_detail():
    d = charger()
    _, detail, _ = sorties(d)
    fins = {r["name"]: dt.datetime.fromisoformat(str(r["ends_paris"])[:19]) for r in auj.lignes_de(d, "annonces_actives")}
    manquent = [n for n in NOMS if fins[n] <= MAINTENANT + dt.timedelta(hours=24) and du_detail(detail, n) is None]
    assert not manquent, manquent


def test_saxena_daukantas_ignores_estrada_teste_babii_trop_tot():
    d = charger()
    court, detail, police = sorties(d)
    assert du_court(court, "Mohit Saxena")[0] == "ignorer" and du_detail(detail, "Mohit Saxena")[0] == "ignorer"
    assert du_court(court, "Ernestas Daukantas")[0] == "ignorer" and "Ernestas Daukantas" not in police
    # 10/12 (utilisateur, test perdu s'il ne vaut pas le coup) : plafond 14 625 − prix 2 750 < 125 000 → ignorer
    assert du_court(court, "Fernando Estrada")[0] == "ignorer"
    # 10/12 : 26 375 − 150 000 < 125 000 → test non rentable, jugé avant la fenêtre ; fin dans plus de 24 h → aucune ligne (règle du 04/12)
    # 28/12 : le tableau Transferts peut le nommer, seulement écarté (🟩 SUIVI)
    assert du_court(court, "Volodymyr Babii")[0] == "ignorer" and all(l.startswith("| 🟩 SUIVI") for l in court.splitlines() if "Volodymyr Babii" in l)


def test_refus_de_la_police_partout_dans_le_detail():
    """Base réelle du 09/12 16:19 : la police de 10:55 dit « ne pas acheter Alessandro Gentile » ; la table « Qui acheter » disait
    ignorer mais la section « Offres et ventes du jour » du même détail proposait « revente : Alessandro Gentile … 378 494 »."""
    d = charger()
    s = dict(S, refus_police="ne pas acheter alessandro gentile")
    res = auj.plan(d, {}, JOUR, MAINTENANT, "", s)
    detail, _ = auj.rendre_jour(res, d, {}, JOUR, MAINTENANT, s, fait="")
    assert du_detail(detail, "Alessandro Gentile")[0] == "ignorer"
    assert not [l for l in detail.splitlines() if "revente : Alessandro Gentile" in l], "Gentile encore proposé dans le détail"


def test_marche_de_6_h_aucune_decision_d_achat():
    """Base réelle du 09/12 16:27 : Marché de 6 h, l'Étape 0 du détail disait « aucune ligne d'achat ni de vente : le Marché est trop
    ancien » (porte transferts : périmé dès 6 h, règles du 01/12 et du 02/12) mais le plan court disait encore « Fernando Estrada :
    tester » (le moteur ne périmait le Marché qu'au-delà de 6 h). Même seuil partout : ≥ 6 h = inconnu, aucune décision."""
    d = charger()
    cols, rows = d["gold.bv_exports_state"]
    i, j = cols.index("ecran"), cols.index("age_h")
    d["gold.bv_exports_state"] = (cols, [r[:j] + [6] + r[j + 1:] if r[i] == "Marché (enchères)" else r for r in rows])
    res = auj.plan(d, {}, JOUR, MAINTENANT, "", S)
    assert res["achats"]["inconnu"] and not res["achats"]["decisions"], res["achats"]["inconnu"]
    court = sorties(d)[0]
    assert du_court(court, "Fernando Estrada")[0] == "ignorer", [l for l in court.splitlines() if "Estrada" in l]


def test_alerte_rouge_lit_le_plafond_du_moteur():
    """La ligne 🟥 du plan court compte le plafond de etat_jour.decisions_achat, jamais une somme relue dans le texte."""
    d = charger()
    res = auj.plan(d, {}, JOUR, MAINTENANT, "", S)
    g = next(x for x in res["achats"]["decisions"].values() if x["nom"] == "Alessandro Gentile")
    ligne = "revente : Alessandro Gentile (PG, 25 ans, note 55,4), enchère max 999 999, à 150 000 (export du Marché de 5 h)"
    rouge = pc.alerte_police([ligne], "", res["achats"])
    assert rouge is not None and f"cumul {int(g['plafond']):,}".replace(",", " ") in rouge and "999 999" not in rouge, rouge
    court = sorties(d)[0]
    l = next((x for x in court.splitlines() if x.startswith("🟥 Transferts")), "")
    assert "cumul 378 494" in l, l


def _avec_test_estrada(d, bucket, etoiles):
    """Base réelle du 09/12 16:52 : Estrada testé (40 000) ; l'API rend potential_bucket « decent » et 3 étoiles, l'écran « Solid »."""
    d = dict(d)
    d["tests_marche"] = (["player_id", "potentiel", "etoiles"],
                         [r + [None] for r in d["tests_marche"][1]] + [["c3040183-6ed4-4c69-ad5f-0961f1d026be", bucket, etoiles]])
    return d


def test_jeune_teste_solid_sous_le_plafond_se_mise():
    """Règle de l'utilisateur du 09/12 : jeune du marché testé Solid (3 étoiles), prix sous son plafond : se mise ; Decent/Fair : ignorer.
    Le moteur lisait « decent » sans les étoiles et ignorait Estrada (Solid, 2 750)."""
    assert "potential_stars" in ej.REQUETES["tests_marche"]
    solid = _avec_test_estrada(charger(), "decent", "3")
    res = auj.plan(solid, {}, JOUR, MAINTENANT, "", S)
    e = next(x for x in res["achats"]["decisions"].values() if x["nom"] == "Fernando Estrada")
    assert e["decision"] == "acheter" and e["plafond"] and e["plafond"] >= 2750, e
    c = du_court(sorties(solid)[0], "Fernando Estrada")
    assert c == ("acheter", e["plafond"]), c
    fair = _avec_test_estrada(charger(), "decent", "2")
    e2 = next(x for x in auj.plan(fair, {}, JOUR, MAINTENANT, "", S)["achats"]["decisions"].values() if x["nom"] == "Fernando Estrada")
    assert e2["decision"] == "ignorer", e2


def test_aucun_code_hors_etat_jour_ne_lit_bid_ceiling_resale():
    fautifs = [f.name for f in ICI.glob("*.py") if not f.name.startswith("test_") and f.name != "etat_jour.py"
               and "bid_ceiling_resale" in f.read_text(encoding="utf-8")]
    assert not fautifs, fautifs


if __name__ == "__main__":
    n = 0
    for nom, f in list(globals().items()):
        if nom.startswith("test_") and callable(f):
            try:
                f()
                print("OK ", nom)
            except AssertionError as e:
                n += 1
                print("ÉCHEC", nom, ":", str(e)[:1500])
    print(f"{n} échec(s)")
    sys.exit(1 if n else 0)
