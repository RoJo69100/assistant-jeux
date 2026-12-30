"""Tests de pipelines/juger_conseils_basketvibe.py (29/12, « on devrait tous les juger ») : sans base, sans écriture dans outputs/.

  python -I pipelines/test_juger_conseils_basketvibe.py   (code 1 si un cas se trompe)
"""
import contextlib
import io
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import juger_conseils_basketvibe as jc  # noqa: E402
import passage_quotidien as pq  # noqa: E402

SAISIE, EFFET = {"type": "e"}, {"type": "a"}
OUI, NON, VIDE = "x = 1 (attendu = 1) : oui", "x = 2 (attendu = 1) : non", "x : donnée manquante (attendu = 1)"


def test_issue_separe_saisie_et_effet():
    assert jc.issue([SAISIE], [OUI]) == "non mesuré"  # réglage bien saisi : « conforme » hier, jamais « juste »
    assert jc.issue([SAISIE, EFFET], [OUI, OUI]) == "juste"
    assert jc.issue([SAISIE, EFFET], [OUI, NON]) == "faux"
    assert jc.issue([SAISIE, EFFET], [NON, OUI]) == "pas suivi"  # effet lu sur un autre réglage : ne prouve rien
    assert jc.issue([SAISIE, EFFET], [VIDE, OUI]) == jc.issue([SAISIE, EFFET], [OUI, VIDE]) == "non mesuré"
    assert jc.issue("à écrire", ["critère à écrire"]) == jc.issue([SAISIE, EFFET], [OUI]) == "non mesuré"


def test_bilan_en_mots():
    conseils = [{"id": f"C-{i}", "critere": c} for i, c in enumerate([[EFFET], [EFFET], [EFFET], [SAISIE], [SAISIE]])]
    v = {"C-0": ("conforme", [OUI]), "C-1": ("conforme", [OUI]), "C-2": ("non conforme", [NON]), "C-3": ("non conforme", [NON]), "C-4": ("conforme", [OUI])}
    assert jc.bilan(v, conseils) == "2 justes, 1 faux, 1 pas suivi, 1 sans effet mesuré"
    assert jc.bilan({}, conseils) == ""


def _conseil(jour, adversaire="Adv", competition="amical"):
    return {"id": f"C-{jour}-{competition}", "statut": "ouvert", "critere": [EFFET], "match": {"jour": jour, "adversaire": adversaire, "competition": competition}}


def _juger(conseils, en_base, maximum, rates=(), jour="2026-12-29"):
    """juger_tout sans base ; en_base : {jour: [(competition, adversaire)]} ; rates : jours dont la lecture du match échoue."""
    lus, ecrits = [], {}
    avant = (jc.cs.charger, jc.cs.appliquer, jc.rm.lire_donnees, jc.rm.verdicts)

    def lire(d, a):
        if d.isoformat() in rates:
            raise LookupError("match illisible")
        lus.append((d.isoformat(), a))
        return d.isoformat(), a
    jc.cs.charger = lambda *a: conseils
    jc.cs.appliquer = lambda v, d, *a: ecrits.update(v)
    jc.rm.lire_donnees = lire
    jc.rm.verdicts = lambda d: {c["id"]: ("conforme", [OUI]) for c in conseils if (c["match"]["jour"], c["match"]["adversaire"]) == d}
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            v, echecs = jc.juger_tout(lambda q: (["competition", "opponent"], next((m for j, m in en_base.items() if j in q), [])), jour, matchs_max=maximum)
    finally:
        jc.cs.charger, jc.cs.appliquer, jc.rm.lire_donnees, jc.rm.verdicts = avant
    assert v == ecrits
    return [j for j, _ in lus], v, echecs


AMICAL = [("friendly", "Adv")]


def test_les_amicaux_en_retard_sont_juges_les_plus_vieux_d_abord():
    jours = ["2026-12-24", "2026-12-04", "2026-12-16", "2026-12-20", "2026-12-30"]
    conseils, base = [_conseil(j) for j in jours], {j: AMICAL for j in jours}
    lus, v, _ = _juger(conseils, base, 3)
    assert lus == ["2026-12-04", "2026-12-16", "2026-12-20"] and len(v) == 3
    assert _juger(conseils, base, None)[0] == ["2026-12-04", "2026-12-16", "2026-12-20", "2026-12-24"]  # le match du lendemain attend


def test_un_vieux_match_absent_ne_bloque_pas_la_file():
    # cas réel du 21/11 : l'amical n'est pas en base, mais un match de ligue du même jour y est → il n'est ni lu, ni compté
    conseils = [_conseil("2026-11-21"), _conseil("2026-12-20"), _conseil("2026-12-24")]
    lus, v, _ = _juger(conseils, {"2026-11-21": [("league", "Ligue FC")], "2026-12-24": AMICAL}, 1)
    assert lus == ["2026-12-24"]
    assert v["C-2026-11-21-amical"][0] == "non testé" and "jamais exportée" in v["C-2026-11-21-amical"][1][0]
    assert "C-2026-12-20-amical" not in v  # neuf jours : la page peut encore arriver


def test_un_match_illisible_ne_bloque_pas_la_file():
    conseils = [_conseil("2026-12-20"), _conseil("2026-12-24")]
    lus, v, echecs = _juger(conseils, {"2026-12-20": AMICAL, "2026-12-24": AMICAL}, 1, rates=("2026-12-20",))
    assert lus == ["2026-12-24"] and list(v) == ["C-2026-12-24-amical"] and len(echecs) == 1


def test_le_passage_le_dit_et_ne_tombe_jamais():
    rend = lambda code, out: lambda cmd, **k: subprocess.CompletedProcess(cmd, code, out, "")  # noqa: E731
    vus = []
    r = pq.conseils_juges(lambda cmd, **k: vus.append((cmd, k)) or subprocess.CompletedProcess(cmd, 0, "jugé x\nBILAN 2 justes, 1 faux\n", ""))
    assert r == ["conseils jugés : 2 justes, 1 faux"] and vus[0][0][-1] == "--passage" and vus[0][1]["timeout"] <= 180
    assert pq.conseils_juges(rend(0, "0 conformes / 0 non conformes / 0 non testés\n")) == []
    assert pq.conseils_juges(rend(3, "base injoignable\n")) == ["jugement des conseils interrompu (base injoignable)"]
    assert pq.conseils_juges(rend(0, "BILAN 1 juste\néchec : 2026-12-20 Adv : illisible\n")) == ["conseils jugés : 1 juste", "1 match de conseils non lu en base"]

    def trop_long(cmd, **k):
        raise subprocess.TimeoutExpired(cmd, 180)
    assert pq.conseils_juges(trop_long) == ["jugement des conseils interrompu (TimeoutExpired)"]
    source = Path(pq.__file__).read_text(encoding="utf-8")
    assert "fond.submit(conseils_juges)" in source and "appris=juges + [" in source  # lancé et dit dans la réponse finale


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ko = 0
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_")]
    for nom, f in tests:
        try:
            f()
            print("OK   ", nom)
        except Exception as x:  # noqa: BLE001
            ko += 1
            print("ECHEC", nom, type(x).__name__, str(x)[:300])
    print(f"{len(tests) - ko}/{len(tests)}")
    sys.exit(1 if ko else 0)
