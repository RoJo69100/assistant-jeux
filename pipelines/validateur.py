"""Validateur commun de fiche (moteur unique, étape 3 du 03/12/2026 : docs/etudes/2026-12-03-moteur-unique.md, section 4).

Déplacé, pas réécrit :
- lecture des tableaux d'une fiche (cellules, tableau, lire_fiche, col, entier) : depuis valider_fiche_basketvibe.py ;
- statut bloquant / informatif d'un écart (statuer) : depuis la fin de valider_fiche_basketvibe.verifier ;
- écart à la saisie du jeu (contrainte egal_reference) : depuis fiche_tactique_hockeynation.controle.

valider(tableau, contraintes, reference=None) : écarts {regle, case, trouve, attendu, source, bloquante} d'un tableau (liste de
lignes dict) contre les contraintes du jeu (clé `fiche.contraintes` de docs/attentes/jeux/<jeu>.yaml). Chaque contrainte porte
sa `source` ; une contrainte SANS source est informative (jamais bloquante), quelle que soit sa clé `bloquante`.
Types : plage (colonnes entières entre min et max), distinct (une valeur au plus une fois par groupe), non_vide, egal_reference.
"""
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


# ---- Lecture de la fiche (texte → tableaux) --------------------------------------------------------------------------------

def echapper(texte) -> str:
    """Valeur prête pour une cellule de tableau Markdown : « | » → « \\| » (18/12 : nom d'adversaire « NEC | Ascendant »)."""
    return str(texte).replace("|", "\\|")


def cellules(ligne: str) -> list:
    """Cellules d'une ligne de tableau ; « \\| » est une barre dans la cellule, pas un séparateur (inverse de echapper)."""
    s = ligne.strip()
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") and not s.endswith("\\|") else s
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", s)]


def tableau(lignes: list, titre: str) -> list:
    """Lignes (dict colonne → valeur) du premier tableau qui suit le titre `### Écran n`."""
    debut = next((i for i, l in enumerate(lignes) if l.startswith("###") and titre.lower() in l.lower()), None)
    if debut is None:
        return []
    corps = []
    for l in lignes[debut + 1:]:
        if l.startswith("#") or l.strip() == "---":
            break
        if l.strip().startswith("|"):
            corps.append(cellules(l))
        elif corps:
            break
    if len(corps) < 2:
        return []
    entete = corps[0]
    return [dict(zip(entete, c)) for c in corps[2:]]


def lire_fiche(texte: str, ecrans: dict) -> dict:
    """{titre, lignes_avant_separateur, <clé>: tableau du titre, texte} ; ecrans {clé: titre} (BasketVibe : Écran 1 à 3)."""
    lignes = texte.splitlines()
    avant = []
    for l in lignes:
        if l.strip() == "---":
            break
        avant.append(l)
    titre = lignes[0].strip() if lignes else ""
    out = {"titre": titre, "lignes_avant_separateur": len(avant)}  # même compte que que_faire_blocs.controle_forme_fiche
    out.update({k: tableau(lignes, t) for k, t in ecrans.items()})
    out["texte"] = texte
    return out


def col(ligne: dict, *noms):
    for n in noms:
        for k, v in ligne.items():
            if k.lower().startswith(n.lower()):
                return v
    return None


def entier(v):
    m = re.match(r"\s*(\d+)", v or "")
    return int(m.group(1)) if m else None


# ---- Contraintes ---------------------------------------------------------------------------------------------------------

def contraintes(jeu: str, racine=RACINE) -> list:
    """Clé `fiche.contraintes` de docs/attentes/jeux/<jeu>.yaml ([] si absente)."""
    import yaml
    cfg = yaml.safe_load((Path(racine) / "docs" / "attentes" / "jeux" / f"{jeu}.yaml").read_text(encoding="utf-8")) or {}
    return list((cfg.get("fiche") or {}).get("contraintes") or [])


def bloquante(k: dict) -> bool:
    """Une contrainte sans source écrite n'est jamais bloquante."""
    return bool(k.get("source")) and bool(k.get("bloquante", True))


def _ignoree(v, k) -> bool:
    v = (v or "").strip()
    return not v or v in ("—", "-") or any(v.startswith(x) for x in k.get("ignorer") or [])


def valider(tableau_: list, contraintes_: list, reference=None) -> list:
    """Écarts du tableau contre les contraintes. reference : {clé de ligne: valeur} (egal_reference : saisie du jeu)."""
    ecarts = []

    def ecart(k, case, trouve, attendu):
        ecarts.append({"regle": k["regle"], "case": case, "trouve": trouve, "attendu": attendu, "source": k.get("source"),
                       "bloquante": bloquante(k)})

    for k in contraintes_:
        lignes = [l for l in tableau_ if not k.get("filtre") or re.search(k["filtre"], str(l.get(k.get("filtre_champ", "case"), "")))]
        t = k["type"]
        if t == "plage":  # depuis valider_fiche_basketvibe.verifier (Écran 2 : Off, Rôle, Tir, Agress de 1 à 5)
            for l in lignes:
                nom = (col(l, k["cle"]) or "").strip()
                for c in k["colonnes"]:
                    v = entier(col(l, c))
                    if v is None or not k["min"] <= v <= k["max"]:
                        ecart(k, f"{k['case']} {nom} {c}", col(l, c), k.get("attendu") or f"{k['min']} à {k['max']}")
        elif t == "distinct":
            vus = {}
            for l in lignes:
                v = l.get(k["champ"])
                if _ignoree(v, k):
                    continue
                g = l.get(k["par"])
                if v in vus.get(g, {}):
                    ecart(k, f"{vus[g][v]} et {l['case']}", f"{v} deux fois en {g}", k.get("attendu") or f"une seule fois par {k['par']}")
                vus.setdefault(g, {}).setdefault(v, l["case"])
        elif t == "non_vide":
            for l in lignes:
                v = (l.get(k["champ"]) or "").strip()
                if not v or any(v.startswith(x) for x in k.get("motifs") or []):
                    ecart(k, l["case"], v or "vide", k.get("attendu") or "un joueur")
        elif t == "egal_reference":  # depuis fiche_tactique_hockeynation.controle (saisie du jeu contre la fiche)
            if reference is None:
                continue
            for l in lignes:
                v = l.get(k["champ"])
                if any(str(v).startswith(x) for x in k.get("ignorer") or []):
                    continue
                r = reference.get(l["cle"])
                if r != v:
                    ecart(k, l["case"], r or "vide", v)
        else:
            raise ValueError(f"type de contrainte inconnu : {t}")
    return ecarts


def statuer(ecarts: list, regles_ecarts: dict) -> list:
    """Statut bloquant de chaque écart d'après regles_ecarts {regle: {bloquante, source}} (défaut : bloquante)."""
    return [dict(e, bloquante=bool((regles_ecarts.get(e["regle"]) or {}).get("bloquante", True))) for e in ecarts]


def bloquants(ecarts: list) -> list:
    return [e for e in ecarts if e.get("bloquante")]
