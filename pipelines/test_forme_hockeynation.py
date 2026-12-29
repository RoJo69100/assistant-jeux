"""29/12 : le que-faire Hockey Nation a la forme commune à tous les jeux et ne perd rien.  python -I pipelines/test_forme_hockeynation.py"""
import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import forme_commune as fc  # noqa: E402
import forme_hockeynation as fh  # noqa: E402

M = dt.datetime(2026, 12, 29, 15, 45)
VRAI = Path(__file__).resolve().parent / "jeu_essai" / "hockeynation" / "que-faire-2026-12-29.md"  # copie du plan réel du 29/12
TITRES_REMPLACES = ("Que faire — Hockey Nation", "À saisir aujourd'hui", "Décisions : à toi", "Début de saison", "Prochain match :", "À exporter pour demain :")


def norme(x):
    return re.sub(r"[^\wÀ-ÿ]+", "", x).lower()


def perdus(source, rendu) -> list:
    """Cellules et lignes de la source absentes du rendu."""
    r = norme(rendu)
    morceaux = [re.sub(r"^#+ ", "", c.strip()) for l in source.splitlines() for c in (l.strip("|").split("|") if l.startswith("|") else [l])]
    return [c for c in morceaux if len(norme(c)) > 3 and norme(c)[:40] not in r and not c.startswith(TITRES_REMPLACES)]


def partie(t, titre):
    return t.split(f"## {titre}")[1].split("\n## ")[0]


def cas():
    s = VRAI.read_text(encoding="utf-8")
    t = fh.rendre(s, M)
    yield "sept parties, même forme que les autres jeux", fc.fautes(t) == [], fc.fautes(t)
    yield "rien n'est perdu", perdus(s, t) == [], perdus(s, t)
    yield "exports : même tableau, avec le dernier relevé", "| Free Agent Center | onglet de tes offres, et les places libres (dernier relevé 28/12 22:54) | **20:00** |" in t, partie(t, fc.EXPORTS)
    f = partie(t, fc.FAIRE)
    yield "lineup à moins de 24 h : 🟥, avec sa page, et les cases dessous", re.search(r"\| 🟥 URGENT \| Composition \| Huaraz Lamas contre Miami Lightning.*claude\.ai/artifact", f) \
        and "| L3 LW | Paulina Tillmann | Nina Stepanova |" in f, f[:600]
    yield "la lineup sans changement est en bas", "PRO contre Forest Hills Rangers" in partie(t, fc.RIEN) and "Forest Hills" not in f, f[:400]
    d = partie(t, fc.DECIDER)
    yield "offres, coachs, prolongations et joueurs en trop sont à décider", all(x in d for x in ("Agents libres : 5 offres", "Coachs (relevé", "Prolongations (relevé", "Offres refusées", "En trop en PRO")), d[:900]
    yield "les 7 jours de Huaraz sont dans « Derniers matchs »", "3 V, 4 D sur 7 jours" in partie(t, fc.MATCHS), partie(t, fc.MATCHS)[:300]
    yield "demain : les deux prochains matchs", "**30/12 01:15** : Huaraz Lamas" in partie(t, fc.DEMAIN) and "**03/01 17:15** : PRO" in partie(t, fc.DEMAIN), partie(t, fc.DEMAIN)
    e = fh.exports_seuls(s, M)
    yield "étape 1 : les exports seuls", "Free Agent Center" in e and "Coachs" not in e and "Réponds « fait »" in e, e
    neuf = s.replace("### Prolongations", "### Bloc jamais vu\n\nUne ligne neuve.\n\n### Recruteurs : la meilleure équipe\n\nGarde les six.\n\n### Trio L3/L4 : 2 matchs sur 5\n\nPas encore jugé.\n\n### Prolongations", 1)
    t = fh.rendre(neuf, M)
    yield "un bloc inconnu reste visible ; recruteurs à décider, trio dans l'apprentissage", perdus(neuf, t) == [] and "Garde les six." in partie(t, fc.DECIDER) \
        and "Pas encore jugé." in partie(t, fc.ETUDE) and "Rien de neuf mesuré" not in t, partie(t, fc.ETUDE)
    bloc = "### Huaraz Lamas : échange L3/L4\n\n🟧 Échange L3/L4 décidé le 29/12, pas encore saisi : trios. [Lineup](https://x)\nÀ saisir avant le 31/12 18:00.\n\n---\n"
    t = fh.rendre(s.replace("---\n", bloc, 1), M)
    yield "l'échange décidé : une action, une seule pastille", "| 🟧 IMPORTANT | Composition | Échange L3/L4 décidé le 29/12, pas encore saisi" in t and "À saisir avant le 31/12 18:00." in partie(t, fc.FAIRE), partie(t, fc.FAIRE)[:900]
    t = fh.rendre(s.replace("---\n", bloc.replace("pas encore saisi", "2 matchs sur 5 avant le jugement"), 1), M)
    yield "une fois saisi : dans ce que j'apprends", "2 matchs sur 5" in partie(t, fc.ETUDE) and "échange L3/L4 :" not in partie(t, fc.FAIRE), partie(t, fc.ETUDE)
    yield "base muette : le message passe tel quel", fh.rendre("# Que faire — Hockey Nation\n\n🟥 Plan non fiable", M).startswith("# Que faire — Hockey Nation\n\n🟥 Plan non fiable"), ""
    yield "urgence au passage d'année", fh._urgence("PRO — avant 03/01 16:15", M) == "🟧 IMPORTANT" and fh._urgence("PRO — avant 03/01 16:15", dt.datetime(2027, 1, 2, 20, 0)) == "🟥 URGENT", ""


def main() -> int:
    ko = n = 0
    for nom, ok, detail in cas():
        n, ko = n + 1, ko + (not ok)
        print("OK   " if ok else "ECHEC", nom, "" if ok else f": {str(detail)[:900]}")
    print(f"{n - ko}/{n}")
    return 1 if ko else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
