"""Test de pipelines/table_transferts.py (28/12/2026) : tableau Transferts du plan et verdict de la police. Sans base.
  python -I pipelines/test_table_transferts.py   (code 1 si un cas se trompe)
Données : le cas réel du 28/12 (Stefan Đurić refusé par la police « en l'état », page du joueur à exporter ; Jin-woo Tan à acheter ;
écartés au gain d'ajustement variable ; un joueur à vendre)."""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forme  # noqa: E402
import table_transferts as tt  # noqa: E402

MAINT = dt.datetime(2026, 12, 28, 11, 20)
SEUIL = 250_000
POLICE = """## achat — Stefan Đurić — 11:05

- Verdict : police partielle : manque page du joueur Stefan Đurić (profil et enchère). Dossier incomplet.
- Appels : 7 ; durée : environ 1 min.
- Décision : ne pas acheter Stefan Đurić en l'état (aucune enchère). Exporter sa page aujourd'hui (profil et enchère), puis relancer la décision ; fin 29/12 03:47.

| variable | valeur | source |
|---|---|---|
| Joueur | SG, 29 ans | core.market_listing |
"""


def d(nom, decision, poste="SG", age=26, note=55.0, prix=300_000, fin=None, plafond=None, raison=None, gain=None):
    return {"nom": nom, "poste": poste, "age": age, "note": note, "prix": prix, "fin": fin or dt.datetime(2026, 12, 29, 3, 47),
            "decision": decision, "plafond": plafond, "motif": None, "raison": raison, "gain_fit": gain}


def decisions():
    ds = [dict(d("Jin-woo Tan", "acheter", "SF", 29, 58.6, 900_000, dt.datetime(2026, 12, 29, 16, 47), 954_444, gain=3.5), motif="amélioration"),
          d("Stefan Đurić", "ignorer", "SG", 29, 58.9, 310_000, plafond=910_000, raison="police : ne pan acheter", gain=2.0),
          d("Petit Prix", "acheter", "PG", 24, 57.0, 100_000, dt.datetime(2026, 12, 28, 18, 0), 150_000, gain=1.6)]
    gains = [0.9, 0.8, 0.7, 0.6, 0.5, 0.4, None, 0.3, -1.0]
    ds += [d(f"Écarté {i}", "ignorer", note=50 + i, raison=f"gain d'ajustement {g} < 1,0 sur notre cinq réel (il en faut 1,0) ; pas une revente (règle du 03/12)"
             if g is not None else "gain d'ajustement inconnu", gain=g) for i, g in enumerate(gains)]
    return {"inconnu": None, "decisions": {str(i): x for i, x in enumerate(ds)}}


VENTES = {"vendre": [{"nom": "Vieux Remplaçant", "poste": "C", "age": 30, "prix": 400_000, "police": True}], "gardes": [], "n": 12}


def lignes_du_tableau(t):
    return [l for l in t if l.startswith("| ") and not l.startswith("| Priorité")]


def cellules(l):
    return [c.strip() for c in l.strip("|").split("|")]


def cas():
    sortie, rangs = tt.table(decisions(), VENTES, POLICE, MAINT, SEUIL)
    en_tete = next(l for l in sortie if l.startswith("| Priorité"))
    yield "colonnes : Priorité … Verdict, dans l'ordre demandé", cellules(en_tete) == [
        "Priorité", "Joueur", "Poste", "Âge", "Note", "Prix actuel", "Enchère max", "Fin", "Gain dans notre cinq", "Verdict"]
    rows = [cellules(l) for l in lignes_du_tableau(sortie)]
    yield "chaque ligne a 10 cellules, pastille carrée + mot", all(len(r) == 10 and r[0] in forme.PASTILLES for r in rows), rows[:2]
    noms = [r[1] for r in rows]
    yield "ordre : achats d'abord (par fin), puis le refus de la police, puis les ventes, puis les écartés", \
        noms[:5] == ["Petit Prix", "Jin-woo Tan", "Stefan Đurić", "Vieux Remplaçant", "Écarté 0"], noms
    ecartes = [r for r in rows if r[0] == "🟩 SUIVI"]
    yield "écartés : exactement 5, aux plus gros gains d'abord, la raison en quelques mots", \
        [r[1] for r in ecartes] == [f"Écarté {i}" for i in range(5)] and all(r[9].startswith("écarté : gain d'ajustement") for r in ecartes) \
        and all(len(r[9]) <= 90 for r in ecartes) and "règle du 03/12" not in " ".join(r[9] for r in ecartes), [r[9] for r in ecartes]
    yield "les autres : un simple nombre, sans noms (9 écartés − 5 = 4)", "Autres annonces examinées, écartées : 4" in sortie \
        and not any("Écarté 5" in l or "Écarté 8" in l for l in sortie), sortie[-2:]
    r = next(r for r in rows if r[1] == "Stefan Đurić")
    yield "police « ne pas acheter » : aucune enchère proposée (Enchère max « — »)", r[6] == "—" and "910" not in " ".join(r), r
    yield "police « ne pas acheter » : verdict affiché et seulement la page à exporter", \
        "Police : ne pas acheter" in r[9] and "en l'état" in r[9] and "exporte sa page aujourd'hui (profil et enchère)" in r[9] \
        and "aucune enchère" in r[9], r[9]
    yield "police : un seul chiffre d'enchère jamais sur le refusé (la ligne de décision ne remonte pas)", \
        sum("Stefan Đurić" in l for l in sortie) == 1, [l for l in sortie if "Stefan" in l]
    tan = next(r for r in rows if r[1] == "Jin-woo Tan")
    yield "achat au-dessus de 250 000 sans police : « police d'abord », enchère max, fin datée du lendemain",\
        tan[6] == "954 444" and "police d'abord" in tan[9] and tan[7] == "29/12 16:47" and tan[8] == "+3,5", tan
    yield "le motif est dit : améliorer le cinq, signer le jeune, revente", tan[9].startswith("améliorer le cinq ;") and any(
        cellules(l)[9].startswith("signer le jeune ;") for l in lignes_du_tableau(tt.table({"inconnu": None, "decisions": {"1": dict(
            d("Jeune Test", "acheter", "PG", 17, 40.0, 30_000, plafond=100_000), motif="jeune")}}, None, "", MAINT, SEUIL)[0])), tan
    pp = next(r for r in rows if r[1] == "Petit Prix")
    yield "achat sous le seuil : proposé, fin du jour = heure seule", pp[7] == "18:00" and pp[6] == "150 000" and "police d'abord" not in pp[9], pp
    yield "aucune enchère sans accord : chaque achat le dit", all("accord écrit" in r[9] for r in rows if r[1] in ("Tan", "Petit Prix", "Jin-woo Tan")), rows
    v = next(r for r in rows if r[1] == "Vieux Remplaçant")
    yield "vente : proposée avec prix attendu, police d'abord, accord écrit", v[6] == "—" and "400 000" in v[9] and "police d'abord" in v[9] \
        and "accord écrit" in v[9], v
    yield "forme.py : aucune faute sur le tableau", forme.fautes_tableaux("\n".join(sortie)) == [], forme.fautes_tableaux("\n".join(sortie))
    yield "rangs de la réponse finale : un par ligne du tableau", len(rangs) == len(rows) and rangs[0][1] == "Petit Prix"
    # Marché inconnu ou absent : l'appelant garde l'ancienne ligne
    yield "achats absents ou inconnus : rien (ancienne ligne gardée)", tt.table(None, None, "", MAINT, SEUIL) == ([], []) \
        and tt.table({"inconnu": "inconnu : export de 9 h"}, None, "", MAINT, SEUIL) == ([], [])
    # sans police : le même joueur reste proposé, avec « police d'abord »
    s2, _ = tt.table(decisions(), None, "", MAINT, SEUIL)
    r2 = [cellules(l) for l in lignes_du_tableau(s2)]
    yield "sans police, Đurić (décision « ignorer ») n'est pas proposé à l'enchère", all(r[6] == "—" for r in r2 if r[1] == "Stefan Đurić") \
        and all(r[0] == "🟩 SUIVI" for r in r2 if r[1] == "Stefan Đurić"), r2
    # verdict_police : cas
    v = tt.verdict_police(POLICE, "Stefan Đurić")
    yield "verdict_police : refus d'achat, texte court sans le nom, page à exporter", v["refus"] == "acheter" and v["verdict"] == "ne pas acheter en l'état" \
        and v["export"] == "exporte sa page aujourd'hui (profil et enchère)", v
    yield "verdict_police : joueur absent → None", tt.verdict_police(POLICE, "Quelqu'un") is None
    acc = "## achat — Marc Test — 10:00\n\n- Décision : acheter Marc Test, enchère max 400 000 ; fin 29/12.\n"
    va = tt.verdict_police(acc, "Marc Test")
    yield "verdict_police : accord → pas de refus, pas d'export", va["refus"] is None and va["export"] is None and va["verdict"].startswith("acheter"), va
    deux = POLICE + "\n## achat — Stefan Đurić — 15:00\n\n- Décision : acheter Stefan Đurić, enchère max 700 000 ; fin 29/12.\n"
    yield "verdict_police : le dernier verdict du joueur l'emporte", tt.verdict_police(deux, "Stefan Đurić")["refus"] is None
    vente = "## vente — Vieux Remplaçant — 12:00\n\n- Décision : ne pas vendre Vieux Remplaçant (rotation).\n"
    s3, _ = tt.table(decisions(), VENTES, vente, MAINT, SEUIL)
    r3 = [cellules(l) for l in lignes_du_tableau(s3)]
    yield "police « ne pas vendre » : la vente n'est plus proposée, le verdict est affiché", \
        sum(r[1] == "Vieux Remplaçant" for r in r3) == 1 and "ne pas vendre" in next(r[9] for r in r3 if r[1] == "Vieux Remplaçant"), r3
    # test du potentiel
    t4 = decisions()
    t4["decisions"]["x"] = d("Jeune Test", "tester", "PG", 17, 40.0, 30_000, dt.datetime(2026, 12, 28, 17, 10), 445_880, gain=None)
    s4, _ = tt.table(t4, None, "", MAINT, SEUIL)
    j = next(cellules(l) for l in lignes_du_tableau(s4) if "Jeune Test" in l)
    yield "tester le potentiel : ligne proposée avec accord écrit, jamais « acheter »", j[9].startswith("tester le potentiel") and "accord écrit" in j[9], j
    # rien à montrer
    s5, r5 = tt.table({"inconnu": None, "decisions": {}}, None, "", MAINT, SEUIL)
    yield "aucune annonce : une ligne, pas de tableau vide", s5 == ["Transferts : 0 annonce du Marché examinée ; aucun achat"] and r5 == [], s5


def cas_renforts():
    """28/12 (utilisateur : « tu dois connaître les meilleurs joueurs et ceux qui amélioreraient notre équipe ») : gains réels du Marché du 28/12."""
    h = lambda *x: dt.datetime(2026, 12, *x)  # noqa: E731
    ds = [d("Norkus", "ignorer", "C", 27, 60.3, 2_000_000, h(28, 16, 20), raison="prix 2 000 000 au-dessus de l'enchère max ; x", gain=7.1),
          d("Liepiņš", "ignorer", "SF", 27, 62.4, 2_800_000, h(28, 11, 0), raison="prix", gain=7.8),
          d("Chester", "ignorer", "SG", 27, 59.0, 1_950_000, h(28, 21, 0), raison="prix", gain=4.1),
          d("Ochoa", "ignorer", "C", 27, 56.9, 2_800_000, h(28, 18, 0), raison="prix", gain=3.8),
          d("Marchetti", "ignorer", "SF", 27, 57.0, 900_000, h(28, 18, 0), raison="prix", gain=3.2),
          d("González", "ignorer", "PF", 29, 56.3, 750_000, h(28, 18, 25), raison="prix", gain=2.9)]
    lignes, rangs = tt.table({"inconnu": None, "decisions": {str(i): x for i, x in enumerate(ds)}}, None, "", MAINT, SEUIL)
    r = [x for x in rangs if x[1] == tt.RENFORTS]
    yield "renforts : les 3 plus gros gains encore en vente, avec poste, note, gain, prix, fin et raison", len(r) == 1 and r[0][0] == "🟩 SUIVI" \
        and r[0][2].startswith("Norkus C 60,3, +7,1 dans notre cinq, 2 000 000 (fin 16:20), prix 2 000 000 au-dessus de l'enchère max ; Chester SG") \
        and "Ochoa" in r[0][2] and "Marchetti" not in r[0][2], r
    yield "renforts : vente finie ou gain sous 3 = pas nommé", "Liepiņš" not in r[0][2] and "González" not in r[0][2], r
    yield "renforts : aucun gain de 3 = pas de ligne", not any(x[1] == tt.RENFORTS for x in tt.table(decisions(), None, "", MAINT, SEUIL)[1])


def main() -> int:
    ko = 0
    for nom, ok, *detail in [*cas(), *cas_renforts()]:
        print(("OK   " if ok else "ECHEC"), nom, *([] if ok else detail))
        ko += not ok
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
