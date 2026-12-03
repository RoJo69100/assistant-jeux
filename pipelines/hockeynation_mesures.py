"""Hockey Nation : mesures des conseils exécutables (moteur unique, étape 1 du 03/12/2026).

Cycle commun : pipelines/conseils.py ; clé `conseils` de docs/attentes/jeux/hockeynation.yaml.
Les deux tests ouverts d'aujourdhui_hockeynation.py (TESTS, retirés le 03/12) deviennent deux conseils, critères et seuils repris
tels quels de leurs sources :
  - plan de jeu à shift length court (TESTS["plan"] : depuis le 2026-10-29, 10 matchs de ligue PRO) ; réglage lu dans Lineups
    (match_engine_etat.reglage_fixe) ; verdict = match_engine_etat.test_shift (arrêts court contre normal, intervalles de Wilson
    séparés) ; décision du 29/10 (docs/fiches/hockeynation/resume.md, plan de jeu).
  - jeu de puissance (TESTS["pp_pk"] : depuis le 2026-11-02, 5 matchs de ligue PRO, « date de la décision de PP1/PP2 »,
    journal-aujourdhui H4c) = C-059 de outputs/hockeynation/learnings.md (02/11) : PP1 LW Hakkarainen ; « échec si PP < 20 % ET
    < 1 tir par minute de PP sur 5 matchs de ligue ». La partie infériorité (PK) du test n'a aucun seuil écrit : pas de critère.

Données d'un match (donnees_du_match) : {"match": ligne de match PRO, "releves": exports Lineups A PRO [{captured_at, shift,
pp1_lw}], "serie": matchs PRO (même colonnes que match_engine_etat.Q_PRO_MATCHS + ppn, ppgn)}.

  python -I pipelines/hockeynation_mesures.py --initialiser     écrit les deux conseils dans outputs/hockeynation/conseils.yaml
"""
import datetime as dt
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import conseils as co  # noqa: E402
import match_engine_etat as me  # noqa: E402

PARIS = ZoneInfo("Europe/Paris")
ENTETE = ("# Conseils exécutables Hockey Nation — écrits par pipelines/hockeynation_mesures.py, jugés par pipelines/conseils.py.\n"
          "# Mesures : pipelines/hockeynation_mesures.py. learnings.md garde l'historique, sans réécriture.\n")
SOURCE = "reprise des TESTS d'aujourdhui_hockeynation.py (03/12/2026)"


def jour_paris(x) -> dt.date:
    return me._dt(x).astimezone(PARIS).date()


# ---- Les deux conseils (critères et seuils de leurs sources, sans ajout) -----------------------------------------------------

CONSEILS_INITIAUX = [
    {"match": {"competition": "ligue", "equipe": "PRO", "jour": "2026-10-29"},
     "reglage": "Plan de jeu PRO (lineup A) : shift length court",
     "echeance": {"matchs": 10, "depuis": "2026-10-29", "game_type": "League", "equipe": "PRO"},
     "sources": ["aujourdhui_hockeynation.TESTS['plan'] : « plan de jeu à shift length court : 10 matchs de ligue », depuis le 2026-10-29",
                 "match_engine_etat.test_shift : verdict arrêts court contre normal (v_ecart, Wilson)",
                 "docs/fiches/hockeynation/resume.md, plan de jeu (shift length short 35-40 s)"],
     "critere": [
         {"type": "reglage", "mesure": "shiftLength de la lineup A PRO, fixé et prouvé (deux exports Lineups l'encadrent)",
          "vue": "silver.hn_api /team/:id/lineups (match_engine_etat.reglage_fixe)", "comparaison": "=", "seuil": 0,
          "fenetre": "match", "champ": "shift"},
         {"type": "verdict_shift", "mesure": "test_shift : arrêts en court contre normal", "vue": "match_engine_etat.test_shift",
          "comparaison": "=", "seuil": "réussi", "fenetre": "10 matchs de ligue PRO depuis le 2026-10-29", "depuis": "2026-10-29",
          "requis": 10}]},
    {"match": {"competition": "ligue", "equipe": "PRO", "jour": "2026-11-02"},
     "reglage": "PP1 LW : Hakkarainen (à la place de Bélanger, Bélanger en PP2 LW) — C-059",
     "echeance": {"matchs": 5, "depuis": "2026-11-02", "game_type": "League", "equipe": "PRO"},
     "sources": ["aujourdhui_hockeynation.TESTS['pp_pk'] : « réglages jeu de puissance et infériorité : 5 matchs de ligue », depuis le 2026-11-02",
                 "outputs/hockeynation/learnings.md C-059 (02/11) : échec si PP < 20 % ET < 1 tir par minute de PP sur 5 matchs de ligue",
                 "docs/refonte-v3/journal-aujourdhui.md H4c : date de la décision de PP1/PP2",
                 "partie infériorité (PK) : aucun seuil écrit, pas de critère machine"],
     "hors_critere": ["infériorité (PK) : sans seuil écrit"],
     "critere": [
         {"type": "reglage", "mesure": "PP1 LW de la lineup A PRO, fixé et prouvé (nom de famille)",
          "vue": "silver.hn_api /team/:id/lineups (match_engine_etat.reglage_fixe)", "comparaison": "=", "seuil": "Hakkarainen",
          "fenetre": "match", "champ": "pp1_lw"},
         {"type": "pp_fenetre", "mesure": "PP % (buts en supériorité / supériorités) ; sous 20 % : tirs par minute de PP (non lus)",
          "vue": "silver.hn_game_detail (teams.stats.ppAttempts, summary.scoring strength PP)", "comparaison": ">=", "seuil": 20,
          "fenetre": "5 matchs de ligue PRO depuis le 2026-11-02", "depuis": "2026-11-02", "matchs": 5}]},
]


# ---- Mesures -----------------------------------------------------------------------------------------------------------------

def _releves(d, champ):
    return [(r["captured_at"], r[champ]) for r in d.get("releves") or [] if r.get(champ) is not None]


def _ligue_depuis(d, depuis, jusqua):
    """Matchs de ligue PRO de la série, du jour `depuis` (Paris) au coup d'envoi `jusqua` compris, dans l'ordre."""
    t, j0 = me._dt(jusqua), dt.date.fromisoformat(str(depuis))
    return sorted((m for m in d.get("serie") or [] if m.get("game_type") == "League" and jour_paris(m["scheduled_at"]) >= j0
                   and me._dt(m["scheduled_at"]) <= t), key=lambda m: me._dt(m["scheduled_at"]))


def mesurer(k: dict, d: dict):
    """(valeur, libellé) d'un critère Hockey Nation sur les données d'un match ; valeur None = donnée manquante."""
    m, t = d.get("match") or {}, k["type"]
    if t == "reglage":
        v = me.reglage_fixe(m["scheduled_at"], _releves(d, k["champ"]))
        if k["champ"] == "pp1_lw" and v is not None:
            v = str(v).split()[-1]
        return v, f"{k['mesure']} au match du {jour_paris(m['scheduled_at']):%d/%m}"
    if t == "verdict_shift":
        ligue = _ligue_depuis(d, k["depuis"], m["scheduled_at"])
        lib = f"verdict du test shift court ({len(ligue)}/{k['requis']} matchs de ligue depuis le {k['depuis']})"
        if len(ligue) < k["requis"]:
            return None, lib
        serie = [x for x in d.get("serie") or [] if me._dt(x["scheduled_at"]) <= me._dt(m["scheduled_at"])]
        verdict = next((l for l in me.test_shift(_releves(d, "shift"), serie, k["requis"]) if l.startswith("Verdict : ")), "")
        mot = verdict[len("Verdict : "):].split(" ", 1)[0].rstrip(":")
        if "aucun match fixé et prouvé" in verdict:  # 03/12 : aucun match d'un des deux réglages encadré par deux exports
            return None, (lib + " : comparaison impossible, court contre normal : aucun match en « normal » encadré par deux "
                          "exports Lineups")
        return ({"réussi": "réussi", "échoué": "échoué"}.get(mot)), lib + " : " + verdict[len("Verdict : "):].split(" ;")[0]
    if t == "pp_fenetre":
        ligue = _ligue_depuis(d, k["depuis"], m["scheduled_at"])[:k["matchs"]]
        lib = f"PP sur les {k['matchs']} premiers matchs de ligue PRO depuis le {k['depuis']} ({len(ligue)} joués)"
        if len(ligue) < k["matchs"] or any(x.get("ppn") is None for x in ligue):
            return None, lib
        buts, sup = sum(int(x["ppgn"]) for x in ligue), sum(int(x["ppn"]) for x in ligue)
        pp = round(100.0 * buts / sup, 1) if sup else None
        if pp is None or pp < float(k["seuil"]):  # échec seulement si aussi < 1 tir par minute de PP : donnée non lue
            return None, f"{lib} : {buts}/{sup} ; tirs par minute de PP non lus"
        return pp, f"{lib} : {buts}/{sup}"
    return None, f"type de critère inconnu « {t} »"


# ---- Jugement sur la fenêtre (03/12 : conseils.juger_fenetre) -------------------------------------------------------------

DEFINITIFS = ("verdict_shift",)  # fenêtre finie sans match « normal » prouvé : la comparaison ne sera jamais possible


def jour(m) -> dt.date:
    return jour_paris(m["scheduled_at"])


def fenetre(c: dict, d: dict) -> list:
    """Matchs de la fenêtre du conseil (échéance : `matchs` premiers matchs `game_type` depuis `depuis`) joués au plus tard
    au match de d."""
    e = c["echeance"]
    t, j0 = me._dt((d.get("match") or {})["scheduled_at"]), dt.date.fromisoformat(str(e["depuis"]))
    tous = sorted((m for m in d.get("serie") or [] if m.get("game_type") == e["game_type"] and m.get("my_result")
                   and jour_paris(m["scheduled_at"]) >= j0), key=lambda m: me._dt(m["scheduled_at"]))[:int(e["matchs"])]
    return [m for m in tous if me._dt(m["scheduled_at"]) <= t]


def _norme(k, v):
    return str(v).split()[-1] if k["champ"] == "pp1_lw" and v is not None else v


def changement(k: dict, d: dict, fen: list):
    """Jour (Paris) du premier export Lineups pris entre le premier et le dernier match de la fenêtre qui montre un réglage
    différent du seuil, après un export au seuil ; None sinon."""
    t1, tn, vu = me._dt(fen[0]["scheduled_at"]), me._dt(fen[-1]["scheduled_at"]), False
    for quand, v in sorted(_releves(d, k["champ"]), key=lambda r: me._dt(r[0])):
        if me._dt(quand) > tn:
            break
        egal = str(_norme(k, v)) == str(k["seuil"])
        if not egal and vu and me._dt(quand) > t1:
            return jour_paris(quand)
        vu = vu or egal
    return None


def resumer(k: dict, d: dict):
    """Texte court de la mesure PP de la fenêtre (verdict « non testé » d'un réglage partiellement prouvé)."""
    if k["type"] != "pp_fenetre":
        return None
    ligue = _ligue_depuis(d, k["depuis"], d["match"]["scheduled_at"])[:k["matchs"]]
    if len(ligue) < k["matchs"] or any(x.get("ppn") is None for x in ligue):
        return None
    buts, sup = sum(int(x["ppgn"]) for x in ligue), sum(int(x["ppn"]) for x in ligue)
    if not sup:
        return None
    return f"PP {100.0 * buts / sup:.1f} % ({buts} sur {sup}) pour un seuil de {float(k['seuil']):g} %".replace(".", ",")


def nuancer(k: dict, d: dict, tient):
    """PP conforme mais à la limite ou sur un échantillon dont l'IC95 (Wilson) contient le seuil."""
    if k["type"] != "pp_fenetre" or tient is not True:
        return None
    ligue = _ligue_depuis(d, k["depuis"], d["match"]["scheduled_at"])[:k["matchs"]]
    buts, sup = sum(int(x["ppgn"]) for x in ligue), sum(int(x["ppn"]) for x in ligue)
    pp, s = round(100.0 * buts / sup, 1), float(k["seuil"])
    lo, hi = me.wilson(buts, sup)
    petit = lo * 100 <= s <= hi * 100
    st, pt = f"{s:g}".replace(".", ","), f"{pp:.1f}".replace(".", ",")
    if pp == s:
        return f"conforme, limite : {pt} % pour un seuil de {st} %" + (", échantillon trop petit pour conclure" if petit else "")
    return f"échantillon trop petit pour conclure (IC95 {100 * lo:.1f}–{100 * hi:.1f} %)".replace(".", ",") if petit else None


# ---- Lecture de la base (lecture seule) --------------------------------------------------------------------------------------

Q_SERIE = me.Q_PRO_MATCHS.replace(
    " as xp\n",
    " as xp,\n (d.teams->(case when g.home_is_mine then 'home' else 'away' end)->'stats'->>'ppAttempts')::int as ppn,\n"
    " (select count(*) from jsonb_array_elements(d.summary->'scoring') s where s->>'strength'='PP'"
    " and s->>'teamId'=d.teams->(case when g.home_is_mine then 'home' else 'away' end)->>'id')::int as ppgn\n")
Q_RELEVES = """
select a.captured_at, (a.body->0->'gameplan'->>'shiftLength')::int as shift, p.name as pp1_lw from silver.hn_api a
left join silver.hn_players p on p.player_id::text = a.body->0->'lines'->'PP1'->>'LW'
where a.route = '/team/:id/lineups' and a.endpoint like '%/50cf5f9e-4fb2-4469-9f57-e291fe5ce3cd/%' and a.body->0->>'id' = 'A'
 and a.body->0->'gameplan' ? 'shiftLength' order by 1"""


def lire_base(executer=None) -> dict:
    """{serie, releves} lus en base (une requête à la fois) : même forme que la fixture."""
    if executer is None:
        import sql as sqlmod
        executer = sqlmod.executer
    out = {}
    for nom, q in (("serie", Q_SERIE + " order by g.scheduled_at"), ("releves", Q_RELEVES)):
        cols, lignes = executer(q)
        out[nom] = [dict(zip(cols, l)) for l in lignes]
    return out


def donnees_du_match(fixture: dict, game_id: str) -> dict:
    """Données d'un match tirées d'une fixture {serie, releves} (jeu d'essai ou lecture de la base)."""
    m = next(x for x in fixture["serie"] if x["game_id"] == game_id)
    return {"match": m, "releves": fixture["releves"], "serie": fixture["serie"]}


def a_echeance(conseils: list, jeux: list) -> list:
    """Conseils ouverts dont l'échéance en matchs est atteinte : [(id, réglage, matchs joués, depuis)].
    jeux : lignes du plan (equipe, game_type, my_result, scheduled_at)."""
    out = []
    for c in conseils:
        e = c.get("echeance")
        if c.get("statut") != "ouvert" or not isinstance(e, dict):
            continue
        j0 = dt.date.fromisoformat(str(e["depuis"]))
        vus = [j for j in jeux if j.get("equipe") == e["equipe"] and j.get("game_type") == e["game_type"] and j.get("my_result")
               and jour_paris(j["scheduled_at"]) >= j0]
        if len(vus) >= int(e["matchs"]):
            out.append((c["id"], c["reglage"], len(vus), e["depuis"]))
    return out


def initialiser(date: str, cfg=None) -> list:
    cfg = cfg or co.config("hockeynation")
    return co.enregistrer(CONSEILS_INITIAUX, date, SOURCE, cfg["fichier"], cfg["journal"], ENTETE)


RAISON_PREUVE = ("règle du 03/12 : « conforme » ou « non conforme » exige le réglage prouvé sur tous les matchs de la fenêtre "
                 "(critère « fixé et prouvé ») ; Hakkarainen n'est prouvé en PP1 que sur 2 des 5 matchs, aucun export Lineups "
                 "n'encadre les 3 autres")

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--corriger" in sys.argv:  # 03/12 : rejuge un conseil déjà jugé (python -I … --corriger C-064)
        from heure_paris import paris
        cfg, base = co.config("hockeynation"), lire_base()
        dernier = max(base["serie"], key=lambda m: me._dt(m["scheduled_at"]))
        ids = set(sys.argv[sys.argv.index("--corriger") + 1:])
        print(co.corriger(cfg["fichier"], ids, {**base, "match": dernier}, sys.modules[__name__], paris().strftime("%Y-%m-%d"),
                          RAISON_PREUVE, ENTETE))
        sys.exit(0)
    if "--juger" in sys.argv:  # 03/12 : juge les conseils ouverts dont la fenêtre est finie au dernier match PRO joué en base
        from heure_paris import paris
        cfg, base = co.config("hockeynation"), lire_base()
        dernier = max(base["serie"], key=lambda m: me._dt(m["scheduled_at"]))
        print(co.juger_echeances(cfg["fichier"], {**base, "match": dernier}, sys.modules[__name__], paris().strftime("%Y-%m-%d"), ENTETE))
        sys.exit(0)
    if "--initialiser" in sys.argv:
        from heure_paris import paris
        print("conseils Hockey Nation :", ", ".join(initialiser(paris().strftime("%Y-%m-%d"))))
        sys.exit(0)
    print(__doc__)
    sys.exit(2)
