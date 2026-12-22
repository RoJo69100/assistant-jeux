"""Grille des rôles PRO Hockey Nation : profil et endurance par ligne et unité, face au lineup saisi en jeu (règle du 22/12).

Usage : python -I pipelines/roles_hockeynation.py  (écrit outputs/hockeynation/briefs/AAAA-MM-JJ-roles.md). Lecture seule.
Seuils d'endurance : Discord talonflame1 04/04/2026 (L1 7+, L2 6+, D1 8+, D2 6+, G1 7+, tolérance 1).
Profils de ligne et cumul d'unités : hypothèses, à valider.
"""
import datetime as dt
import importlib.util
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("s", RACINE / "pipelines" / "sql.py")
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)

# (rôle, lignes du lineup, postes, profil cherché, endurance minimale sourcée)
ROLES = [
    ("Attaque 1", ("L1",), ("LW", "C", "RW"), "SHO, PAS, SKA (centre : FOF)", 7),
    ("Attaque 2", ("L2",), ("LW", "C", "RW"), "SHO, PAS, SKA (centre : FOF)", 6),
    ("Attaque 3", ("L3",), ("LW", "C", "RW"), "SHO ou PAS, et DEF", None),
    ("Attaque 4", ("L4",), ("LW", "C", "RW"), "DEF, CHK (RW4 : DEF d'abord)", None),
    ("Défense 1", ("L1",), ("LD", "RD"), "DEF, CHK, SKA", 8),
    ("Défense 2", ("L2",), ("LD", "RD"), "DEF, CHK, SKA", 6),
    ("Défense 3", ("L3",), ("LD", "RD"), "DEF, CHK", None),
    ("Gardien titulaire", ("G",), ("titulaire",), "REF, POS", 7),
    ("Power play 1 et 2", ("PP1", "PP2"), None, "SHO, PAS, spéciale powerplay-specialist", None),
    ("Infériorité", ("PK4-1", "PK4-2", "PK3-1", "PK3-2"), None, "DEF, CHK, spéciale penalty-killer", None),
    ("4 contre 4", ("4V4-1", "4V4-2"), None, "SKA, PAS, DEF", None),
    ("Gardien retiré", ("EXT",), None, "SHO, PAS", None),
]
SPECIALES = ("PP", "PK", "4V4", "EXT")


def lire_fiche(texte):
    """[(ligne, case, joueur)] de la colonne « dans le jeu aujourd'hui » de la fiche tactique."""
    cases = []
    for l in texte.split("\n## ")[0].splitlines():
        c = [x.strip() for x in l.strip().strip("|").split("|")]
        if len(c) >= 3 and c[0].split(" ")[0].startswith(("G", "L1", "L2", "L3", "L4", "PP", "PK", "4V4", "EXT")) \
                and c[0].count(" ") == 1:
            ligne, case = c[0].split(" ")
            cases.append((ligne, case, c[1]))
    return cases


def main():
    jour = dt.date.today().isoformat()
    fiche = RACINE / "outputs" / "hockeynation" / "briefs" / f"{jour}-tactique-pro.md"
    end = dict(s.executer("select joueur, endurance from gold.hn_tactique_effectif_poste")[1])
    lineup = [(l, c, j, end[j]) for l, c, j in lire_fiche(fiche.read_text(encoding="utf-8"))]
    unites = {}
    for ligne, _, joueur, _ in lineup:
        if ligne.startswith(SPECIALES):
            unites[joueur] = unites.get(joueur, 0) + 1
    md = [f"# Hockey Nation : rôles PRO ({jour})", "",
          "Endurance minimale : Discord (talonflame1, 04/04), tolérée à 1 près. Profils : hypothèses à valider. "
          "« Unités » = nombre d'unités spéciales du joueur.", "",
          "| Rôle | Profil cherché | END min | En place (END, unités) | À corriger |", "|---|---|---|---|---|"]
    for role, lignes, postes, profil, mini in ROLES:
        pris = [(slot, j, int(e), unites.get(j, 0)) for l, slot, j, e in lineup
                if l in lignes and (postes is None or slot in postes)]
        court = []
        for slot, j, e, n in pris:
            if mini and e < mini - 1:
                court.append(f"{j} : END {e}")
            elif n >= 2 and e <= 4:
                court.append(f"{j} : END {e} pour {n} unités")
        en_place = ", ".join(dict.fromkeys(f"{j} ({e}, {n})" for _, j, e, n in pris))
        md.append(f"| {role} | {profil} | {mini or '—'} | {en_place} | {' ; '.join(dict.fromkeys(court)) or '—'} |")
    sortie = RACINE / "outputs" / "hockeynation" / "briefs" / f"{jour}-roles.md"
    sortie.write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
