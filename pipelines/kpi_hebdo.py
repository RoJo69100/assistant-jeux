"""KPI hebdomadaires BasketVibe → outputs/basketvibe/kpi-hebdo.md (code seul : ni modèle ni agent, base en lecture seule).

Une ligne par lundi : rang en ligue, force, trésorerie ; variation par rapport au lundi d'avant.
Définition de la force : PS moyen (core.player_daily.rating) des 7 joueurs qui ont le plus de minutes sur les 4 derniers matchs
de ligue joués avant le lundi (même requête que le plan du lundi : aujourdhui.MESURE_SQL) ; moins de 7 joueurs lus = « illisible ».
Trésorerie : solde (core.finance_daily.balance) et capacité d'investissement (solde − reserve_periodes × charges).
Lancer : python -I pipelines/kpi_hebdo.py [nb_semaines=5]
"""
import importlib.util
import sys
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent
RACINE = DOSSIER.parent
SORTIE = RACINE / "outputs" / "basketvibe" / "kpi-hebdo.md"
SEMAINES = 5
DEFINITION = ("Force = PS moyen des 7 joueurs les plus utilisés sur les 4 derniers matchs de ligue avant le lundi "
              "(core.player_daily, silver.bv_match_player_stats) ; trésorerie = solde et capacité d'investissement "
              "(solde − reserve_periodes × charges) ; chaque valeur vient de la dernière capture ≤ lundi.")


def _charger(nom):
    spec = importlib.util.spec_from_file_location(nom, DOSSIER / f"{nom}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[nom] = mod
    spec.loader.exec_module(mod)
    return mod


def _num(v):
    return None if v in (None, "") else float(v)


def _milliers(v):
    return f"{round(v):,}".replace(",", " ").replace("-", "−")


def _decimal(v):
    return f"{v:.1f}".replace(".", ",").replace("-", "−")


def _delta(a, b, fmt):
    if a is None or b is None:
        return "?"
    d = a - b
    return f"{'+' if d >= 0 else '−'}{fmt(abs(d))}"


def _cellule(a, b, fmt):
    return "illisible" if a is None else f"{fmt(a)} ({_delta(a, b, fmt)})"


def _cellule_rang(a, b):
    """Rang : places gagnées ▲ / perdues ▼ (règle de l'utilisateur du 18/11), jamais +1 / −1."""
    if a is None:
        return "illisible"
    if b is None:
        return f"{int(a)} (?)"
    d = int(b) - int(a)
    return f"{int(a)} ({'=' if d == 0 else ('▲' if d > 0 else '▼') + str(abs(d))})"


def calculer(colonnes, lignes):
    """(colonnes, lignes) de MESURE_SQL → liste de dicts, du lundi le plus récent au plus ancien, variation incluse.
    La dernière ligne (lundi le plus ancien) ne sert que de référence à la précédente."""
    brut = sorted((dict(zip(colonnes, l)) for l in lignes), key=lambda x: str(x["lundi"]), reverse=True)
    out = []
    for i, c in enumerate(brut[:-1] if len(brut) > 1 else brut):
        p = brut[i + 1] if i + 1 < len(brut) else {}
        force = _num(c.get("force_moy")) if c.get("n") == 7 else None
        force_p = _num(p.get("force_moy")) if p.get("n") == 7 else None
        out.append({
            "lundi": str(c["lundi"])[:10],
            "rang": _cellule_rang(_num(c.get("rank")), _num(p.get("rank"))),
            "force": _cellule(force, force_p, _decimal),
            "capacite": _cellule(_num(c.get("capacite_invest")), _num(p.get("capacite_invest")), _milliers),
            "solde": _cellule(_num(c.get("solde")), _num(p.get("solde")), _milliers),
        })
    return out


def rendre(semaines, genere):
    lignes = [f"# BasketVibe — KPI hebdomadaires (généré le {genere})", "", DEFINITION, "",
              "| Lundi | Rang | Force | Capacité d'invest. | Solde |", "|---|---|---|---|---|"]
    for s in semaines:
        j = s["lundi"]
        lignes.append(f"| {j[8:10]}/{j[5:7]} | {s['rang']} | {s['force']} | {s['capacite']} | {s['solde']} |")
    return "\n".join(lignes) + "\n"


def main(n=SEMAINES):
    auj = _charger("aujourdhui")
    sql = auj.charger_sql()
    colonnes, lignes = sql.executer(auj.MESURE_SQL.format(n=n))  # n + 1 lundis : le plus ancien sert de référence
    texte = rendre(calculer(colonnes, lignes), auj.dt.datetime.now(auj.dt.timezone(auj.dt.timedelta(hours=1))).strftime("%d/%m/%Y"))
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(texte, encoding="utf-8")
    return texte


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(main(int(sys.argv[1]) if len(sys.argv) > 1 else SEMAINES))
