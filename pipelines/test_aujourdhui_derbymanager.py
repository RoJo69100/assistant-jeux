"""Que faire Derby Manager : un cas par règle, sans base (données de jeu_essai/derbymanager.py).

  python -I pipelines/test_aujourdhui_derbymanager.py   (code 1 si un cas se trompe)

Une remarque de l'utilisateur sur Derby Manager = un cas ajouté ici dans le même commit.
"""
import contextlib
import copy
import datetime as dt
import io
import re
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
sys.path.insert(0, str(ICI / "jeu_essai"))
import aujourdhui_derbymanager as dm  # noqa: E402
import derbymanager as essai  # noqa: E402
import forme  # noqa: E402
import forme_commune  # noqa: E402

PARIS = ZoneInfo("Europe/Paris")
MAINTENANT = dt.datetime(2026, 12, 31, 17, 0, tzinfo=PARIS)


def donnees():
    return essai.vues(MAINTENANT)


def plan(d=None, maintenant=MAINTENANT, fait="", erreurs=None):
    p = dm.construire(d if d is not None else donnees(), maintenant, fait, erreurs)
    p["rendu"] = dm.rendre(p, maintenant, "lien" if p["fiche"] else None)
    return p


def texte(p, categorie=None):
    return " | ".join(a for _, c, a in p["lignes"] if categorie is None or c == categorie)


def tableau(p, titre):
    """Lignes de tableau de la section « ## titre… » (ou du bloc qui suit « titre »)."""
    bloc = next((b for b in re.split(r"(?m)^## ", p["fiche"])[1:] if b.startswith(titre)), "")
    return [[c.strip() for c in l.strip("|").split("|")] for l in bloc.splitlines() if l.startswith("|")]


def xi(p):
    return {l[0]: l[2] for l in tableau(p, "Match") if l[0] in dm.ORDRE_POSTES}


def test_un_seul_club():
    """u 31/12 : « Queen of the South (547) seulement »."""
    p = plan()
    tout = (p["rendu"] + p["fiche"]).lower()
    assert "marmande" not in tout and "queen of the south" in tout
    assert "marmande" not in (ICI / "aujourdhui_derbymanager.py").read_text(encoding="utf-8").lower()


def test_forme_commune():
    p = plan()
    assert forme_commune.fautes(p["rendu"]) == [] and forme.fautes_de(p["rendu"], "derbymanager") == [], forme.fautes_de(p["rendu"], "derbymanager")
    assert forme.fautes_de(p["fiche"], "derbymanager") == [], forme.fautes_de(p["fiche"], "derbymanager")


def test_compo_saisie_entiere():
    p = plan()
    cases = xi(p)
    assert len(cases) == 11 and list(cases) == sorted(cases, key=dm.ORDRE_POSTES.index), cases
    for mot in ("Remplaçants", "Set pieces", "Réglages", "Entraînement – groupes", "Entraînement – intensité"):
        assert mot in p["fiche"], mot
    assert "avant 12:00 le 01/01" in texte(p, "Composition"), texte(p, "Composition")   # match de demain préparé aujourd'hui


def test_repos_sous_80_pour_cent_et_cases_rouges():
    p = plan()
    cases = xi(p)
    assert cases["GK"] == "Gardien Deux 🔁" and "Fatigue" not in " ".join(cases.values()), cases   # 70 % et 60 % au repos
    assert cases["DL"] == "Gauche" and cases["DR"] == "Droite", cases   # ceux qui gardent leur case ne sont pas en rouge
    banc = [l for l in tableau(p, "Match") if re.match(r"S\d$", l[0])]
    assert len(banc) == 5 and banc[0][1].startswith("Gardien Un") and banc[0][2].startswith("EMR"), banc


def test_cote_du_poste():
    d = donnees()
    for j in d["joueurs"]:
        j["slot"] = None
        if j["name"] == "Axe Un":
            j["poste_jeu"] = "DLC"
        if j["name"] == "Axe Deux":
            j["poste_jeu"] = "DLRC"
    d["joueurs"] = [j for j in d["joueurs"] if j["name"] != "Droite"]
    next(j for j in d["joueurs"] if j["name"] == "Fatigue")["condition"] = 99
    cases = {k: v.replace(" 🔁", "") for k, v in xi(plan(d)).items()}
    assert cases["DL"] == "Gauche" and cases["DR"] == "Axe Deux", cases


def test_blesse_hors_de_la_compo():
    d = donnees()
    next(j for j in d["joueurs"] if j["name"] == "Gauche")["blessure"] = "Injured for 3 matches"
    p = plan(d)
    assert "Gauche" not in " ".join(xi(p).values()).replace("Mil Gauche", "") and "Absents : Gauche" in p["fiche"]


def test_contrats():
    p = plan()
    assert "prolonge Mil Axe (3 j), Mil Meneur (5 j)" in texte(p, "Transferts") and "page contrat" in texte(p, "Transferts")
    d = donnees()
    next(j for j in d["joueurs"] if j["name"] == "Mil Axe")["rang_ligne"] = 7   # hors du noyau : proposé, jamais décidé seul
    d["joueurs"] += [dict(d["joueurs"][-1], name=f"Reste {i}", rang_ligne=3 + i) for i in range(6)]
    p = plan(d)
    assert "je propose de laisser finir Mil Axe" in texte(p) and "garder ou non" in texte(p), texte(p)
    assert "À décider avec toi" in p["rendu"]


def test_pas_d_achat_sans_finances():
    p = plan()
    assert "rien à acheter tant que Finances n'est pas exporté" in texte(p, "Transferts") and "| Cible |" in p["fiche"]
    d = donnees()
    d["finances"] = [{"money": 20000000, "capacite_invest": 20000000, "marge_salaire_jour": 50000}]
    assert "8 800 000 frais compris" in texte(plan(d)) and "à toi de dire oui" in texte(plan(d))
    d["finances"][0]["capacite_invest"] = 1000000
    assert "aucune cible n'entre" in texte(plan(d))


def test_entrainement_egalite_garde_le_reglage():
    p = plan()
    groupes = {l[0]: l[2] for l in tableau(p, "Entraînement – groupes")[2:]}
    assert groupes == {"Defenders": "Aerial", "Midfielders": "Tackling 🔁"}, groupes


def test_exports_seulement_ce_qui_manque():
    p = plan()
    e = texte(p, "Export")
    assert "Finances" in e and "School" in e and "Rapport des matchs" in e and "Équipe" not in e and "Marché" not in e, e
    d = donnees()
    d["exports"][0]["derniere"] = essai.utc(MAINTENANT - dt.timedelta(hours=30))
    p = plan(d)
    assert p["fiche"] is None and "j'attends les exports" in texte(p, "Question"), texte(p)


def test_declare_egale_fait():
    fait = "- [17:00] queen of the south : composition saisie ; entraînement réglé"
    p = plan(fait=fait)
    assert "rien — composition" in texte(p, "Composition") and "rien — déjà réglé" in texte(p, "Entraînement"), texte(p)


def test_saisie_declaree_a_l_heure_utc_et_prolongation_declaree():
    """u 31/12 : « j'ai fait la compo, les exports et j'ai prolongé Forrest » : rien de tout ça n'est redemandé, ni en rouge."""
    d = donnees()
    d["matchs"].append(essai.match(MAINTENANT.replace(hour=12), "Partick", "D", 0, 0))   # match joué aujourd'hui à 12 h
    fait = "- [15:00 utc] queen of the south : composition saisie\n- [15:00 utc] queen of the south : mil axe prolongé (contrat fait)"
    p = plan(d, fait=fait)
    assert "rien — composition" in texte(p, "Composition"), texte(p, "Composition")
    assert "Mil Axe" not in texte(p, "Transferts") and "Mil Meneur (5 j)" in texte(p, "Transferts"), texte(p, "Transferts")
    assert not any("🔁" in c for l in tableau(p, "Match") for c in l)


def test_saisie_declaree_la_veille():
    """u 31/12 au soir « j'ai fait la compo […] et j'ai prolongé Forrest » : le lendemain matin, rien n'est redemandé."""
    demain = essai.utc(MAINTENANT + dt.timedelta(days=1))[:10]
    jour = dt.date.fromisoformat(demain)
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        (base / "fait-2026-12-31.md").write_text(
            f"- [22:10 UTC] [clé=Aberdeen {jour:%d/%m}] Queen of the South : composition saisie\n"
            "- [22:10 UTC] Queen of the South : Mil Axe prolongé (contrat fait)\n", encoding="utf-8")
        anciens = dm.registres_anciens(base, MAINTENANT + dt.timedelta(days=1))
    p = dm.construire(donnees(), MAINTENANT + dt.timedelta(hours=16), "", None, anciens)
    assert "rien — composition" in texte(p, "Composition"), texte(p, "Composition")
    assert "Mil Axe" not in texte(p, "Transferts"), texte(p, "Transferts")


def test_lecture_en_echec_ne_decide_rien():
    p = plan(erreurs={"joueurs": "x"})
    assert p["fiche"] is None and "Lecture de la base incomplète" in texte(p)


def test_commande_ecrit_les_fichiers():
    d = donnees()

    def executer(requete):
        nom = next(n for n, q in dm.REQUETES.items() if q == requete)
        return ["v"], [(copy.deepcopy(x),) for x in d[nom]]

    out = io.StringIO()
    out.reconfigure = lambda **_: None
    with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        base = Path(tmp)
        code = dm.main(["--jour", "2026-12-31", "--heure", "17:00"], executer=executer, base=base)
        ecrits = sorted(f.name for f in base.rglob("*") if f.is_file())
    assert code == 0 and ecrits == ["fiche-2026-12-31.md", "fiche.html", "que-faire-2026-12-31.md"], (code, ecrits, out.getvalue()[:300])


def test_calendrier_des_exports_dans_la_fiche():
    assert "## Exports de la semaine" in plan()["fiche"]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ko = 0
    for nom, f in list(globals().items()):
        if nom.startswith("test_"):
            try:
                f()
                print("OK   ", nom)
            except Exception as x:  # noqa: BLE001
                ko += 1
                print("ECHEC", nom, ":", type(x).__name__, str(x)[:600])
    sys.exit(1 if ko else 0)
