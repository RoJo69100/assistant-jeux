"""Tests du rapport de match Hockey Nation (moteur unique, étape 3 du 03/12/2026).

- parité : les lignes du rapport de 2 matchs PRO figés (défaite du 03/11 contre Deadwood Doom, victoire du 05/11 contre Oudega
  Hûnekop Flyers ; jeu_essai/hockeynation/2026-11-06) sont mot pour mot celles du bloc 3 du plan figé avant le déplacement
  (jeu_essai/hockeynation/rapports/bloc3-2026-11-06.md) ; écarts listés un par un avec leur cause ;
- un fichier par match PRO joué, jamais réécrit ; les conseils sont jugés à la fin de leur fenêtre (cycle commun).
Lancer : python -I pipelines/test_rapport_match_hockeynation.py
"""
import datetime as dt
import json
import sys
import tempfile
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import conseils as co  # noqa: E402
import hockeynation_mesures as hm  # noqa: E402
import rapport  # noqa: E402
import rapport_match_hockeynation as rmh  # noqa: E402
import test_aujourdhui_hockeynation as tah  # noqa: E402

BLOC3 = (ICI / "jeu_essai" / "hockeynation" / "rapports" / "bloc3-2026-11-06.md").read_text(encoding="utf-8")
FIX = json.loads((ICI / "jeu_essai" / "hockeynation" / "conseils" / "pro-2026-12-03.json").read_text(encoding="utf-8"))
# Écarts du rapport au bloc 3, un par un, avec leur cause (aucun dans les lignes du match)
ECARTS = {
    "# Rapport de match PRO": "titre : un fichier par match",
    "Chiffres calculés par": "provenance des chiffres (règle : aucun chiffre écrit par un modèle)",
    "## 1. Résultat et mérite": "titre de section du squelette commun (résultat)",
    "## 2. Facteurs contre les moyennes": "section du squelette commun ; vide : aucune clé rapport_match.facteurs dans hockeynation.yaml",
    "Non calculés": "même cause",
    "## 3. Conseils jugés": "jugement des conseils après le match (cycle commun, partie 1)",
    "- aucun conseil": "aucune fenêtre de conseil ne se termine à ce match",
}


def par_match():
    pm = {}
    tah.hn.bloc_matchs(tah.charger(), tah.JOUR, dt.date(2026, 11, 1), dt.date(2026, 10, 25), pm)
    return pm


def parite():
    pm = par_match()
    choisis = {x["ligne"][1]: x for x in pm.values() if x["equipe"] == "PRO"}
    deux = [choisis[k] for k in choisis if "Deadwood Doom" in k or "Oudega" in k]
    yield "2 matchs PRO figés trouvés (défaite Deadwood Doom, victoire Oudega)", len(deux) == 2
    lignes_bloc = set(BLOC3.splitlines())
    for x in deux:
        code, texte = rapport.generer(x, {}, rmh)
        lignes = [l for l in texte.splitlines() if l.strip()]
        table = [l for l in lignes if l.startswith("|")]
        autres = [l for l in lignes if not l.startswith("|")]
        yield f"{x['ligne'][1]} : lignes du match identiques au bloc 3 ({len(table)} lignes de tableau)", code == 0 and all(
            l in lignes_bloc for l in table) and len(table) == (6 if x["defaite"] else 3)
        inexpliques = [l for l in autres if not any(l.startswith(k) for k in ECARTS)]
        yield f"{x['ligne'][1]} : chaque écart au bloc 3 a sa cause listée ({inexpliques or 'ok'})", inexpliques == []
    yield "rapport non PRO refusé", rapport.generer(dict(deux[0], equipe="FRM"), {}, rmh)[0] == rapport.IMPOSSIBLE
    yield "doublons supprimés : juge_match, regles_du_match, moyennes ne sont plus dans le plan", not any(
        n in vars(tah.hn) for n in ("juge_match", "regles_du_match", "moyennes"))


def fichiers():
    pm = par_match()
    with tempfile.TemporaryDirectory() as t:
        ecrits = rmh.ecrire(pm, Path(t), juger_conseils=False)
        pro = [x for x in pm.values() if x["equipe"] == "PRO"]
        yield f"un fichier par match PRO joué ({len(ecrits)} pour {len(pro)})", len(ecrits) == len(pro) and all(
            f.name.startswith("2026-11-0") and "-pro-" in f.name for f in ecrits)
        yield "second passage : aucun fichier réécrit", rmh.ecrire(pm, Path(t), juger_conseils=False) == []
        # match PRO du 08/11 (fin de la fenêtre de C-064) : les conseils sont jugés après ce match
        m = next(s for s in FIX["serie"] if s["game_id"] == FIX["rejoues"][0])
        f = Path(t) / "c.yaml"
        co.ecrire([dict(c, statut="ouvert", detail=[], verdict=None) for c in co.charger(co.config("hockeynation")["fichier"])], f, hm.ENTETE)
        x = {m["game_id"]: {"equipe": "PRO", "jour": "2026-11-08", "scheduled_at": m["scheduled_at"], "defaite": None,
                            "ligne": ("PRO", "match n° 9 du 2026-11-08 contre Essai", "Victoire", "mérité, sur 39 matchs", "aucune règle concernée")}}
        e = rmh.ecrire(x, Path(t), base={"serie": FIX["serie"], "releves": FIX["releves"]}, fichier_conseils=f, date="2026-11-08")
        texte = e[0].read_text(encoding="utf-8") if e else ""
        # 15/12 : règle du 03/12 (conseils.py) — « conforme » exige le réglage prouvé sur tous les matchs ; C-064 l'est sur 2 des 5
        yield "match PRO du 08/11 : C-064 jugé non testé (réglage prouvé sur 2 des 5 matchs), C-063 reste ouvert (6/10)", \
            "- C-064 : non testé" in texte \
            and "C-063" not in texte and co.charger(f)[0]["statut"] == "ouvert"


def score_du_detail():
    """30/12 : match de tournoi joué mais score vide dans la liste des matchs : le plan plantait ; le score vient alors de la page du match."""
    q = rmh.me.Q_MATCHS
    yield "score lu sur la page du match quand la liste ne l a pas", all(f"d.result->>'{c}Score'" in q for c in ("home", "away"))


def main():
    ok = ko = 0
    for gen in (parite, fichiers, score_du_detail):
        for nom, res in gen():
            ok, ko = ok + bool(res), ko + (not res)
            print(("OK  " if res else "ÉCHEC ") + nom)
    print(f"{ok}/{ok + ko}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
