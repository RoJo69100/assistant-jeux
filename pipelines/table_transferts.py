"""Tableau Transferts du plan court et verdict de la police (28/12/2026, consigne de l'utilisateur).

« Transferts dans le plan : un tableau au lieu des lignes. Colonnes : Priorité, Joueur, Poste, Âge, Note, Prix actuel, Enchère max, Fin,
Gain dans notre cinq, Verdict. Les achats et les ventes d'abord, puis les 5 meilleurs écartés avec la raison en quelques mots. Les
autres : un simple nombre. Aucune enchère sans mon accord. » ; « Transferts : affiche le verdict de la police. "Ne pas acheter" = pas
d'enchère proposée, seulement la page à exporter. »

Fonctions pures : aucune lecture de base ni de fichier ; `police` = texte de outputs/basketvibe/police-<jour>.md (casse d'origine).
Lu par plan_court.construire. Test : python -I pipelines/test_table_transferts.py
"""
import datetime as dt
import re

COLONNES = ["Priorité", "Joueur", "Poste", "Âge", "Note", "Prix actuel", "Enchère max", "Fin", "Gain dans notre cinq", "Verdict"]
N_ECARTES = 5
RENFORTS = "Meilleurs renforts du Marché"  # 28/12 (utilisateur) : les joueurs qui améliorent le plus notre cinq, nommés même trop chers
N_RENFORTS, GAIN_RENFORT = 3, 3.0  # seuil fixé par Claude : +3 dans notre cinq
ACHAT = ("acheter", "enchère", "décidé")
LIBELLES = {"jeune": "signer le jeune", "amélioration": "améliorer le cinq", "revente": "revente"}  # motif de la décision d'achat
SECTION = re.compile(r"^## (achat|vente) — (.+?) — (\d\d:\d\d)\s*$", re.M)
REFUS = re.compile(r"\bne pas (acheter|vendre)\b", re.I)
EXPORT = re.compile(r"\bexport(?:er|e)\b(.*?)(?:, puis\b|;|\. |\.$|$)", re.I)


def _fr(x) -> str:
    return "—" if x in (None, "") else f"{int(round(float(x))):,}".replace(",", " ")


def _virg(x, signe=False) -> str:
    if x in (None, ""):
        return "—"
    s = f"{float(x):+.1f}" if signe else f"{float(x):.1f}"
    return s.replace(".", ",").replace("-", "−")


def _quand(fin, maintenant) -> str:
    if fin is None:
        return "inconnue"
    return f"{fin:%H:%M}" if maintenant is not None and fin.date() == maintenant.date() else f"{fin:%d/%m %H:%M}"


def _cel(t) -> str:
    return str(t).replace("|", "/").replace("\n", " ").strip()


def raison_courte(raison, n=70) -> str:
    """Raison d'un écart en quelques mots : première clause, sans parenthèse, coupée à n caractères."""
    r = re.split(r" ; | \(", str(raison or "écarté").strip())[0].strip()
    return r if len(r) <= n else r[:n - 1].rstrip() + "…"


def sections_police(police: str) -> list:
    """[(type, nom, corps)] des sections « ## achat — Nom — HH:MM » de la trace police, dans l'ordre du fichier."""
    ms = list(SECTION.finditer(police or ""))
    return [(m.group(1), m.group(2).strip(), police[m.end(): ms[i + 1].start() if i + 1 < len(ms) else len(police)])
            for i, m in enumerate(ms)]


def verdict_police(police: str, nom: str):
    """Dernier verdict de la police sur `nom` : {"refus": "acheter"/"vendre" ou None, "verdict": texte court, "export": « exporte … » ou
    None} ; None si aucune section ne nomme le joueur. Lit la ligne « Décision : » de la section (« ne pas acheter X en l'état (…).
    Exporter sa page aujourd'hui (profil et enchère), puis relancer… »)."""
    sec = [s for s in sections_police(police) if s[1].lower() == str(nom).lower()]
    if not sec:
        return None
    corps = sec[-1][2]
    ligne = next((l for l in corps.splitlines() if re.match(r"\s*-?\s*(?:\*\*)?décision", l, re.I)), "")
    decision = re.sub(r"^\s*-?\s*(?:\*\*)?décision\s*(?:\*\*)?\s*:\s*", "", ligne, flags=re.I).strip()
    m = REFUS.search(decision)
    court = re.split(r"[(;.]", decision)[0].strip() if decision else "verdict non écrit"
    court = re.sub(re.escape(str(nom)), "", court, flags=re.I).replace("  ", " ").strip(" ,:")
    e = EXPORT.search(decision)
    return {"refus": m.group(1).lower() if m else None, "verdict": court or "verdict non écrit",
            "export": ("exporte" + e.group(1).rstrip()) if e else None}


def _ligne(*c) -> str:
    return "| " + " | ".join(_cel(x) for x in c) + " |"


def ligne_renforts(ecartes, maintenant):
    """« Nom poste note, +gain dans notre cinq, prix (fin) : raison » pour les `N_RENFORTS` plus gros gains d'au moins GAIN_RENFORT dont la
    vente court encore ; None sans aucun. Ils sont écartés (prix, police…) : dits pour qu'il décide, jamais proposés à l'enchère."""
    v = [x for x in ecartes if x.get("gain_fit") is not None and float(x["gain_fit"]) >= GAIN_RENFORT and not (x.get("fin") and maintenant and x["fin"] <= maintenant)]
    return " ; ".join(f"{x['nom']} {x.get('poste') or ''} {_virg(x.get('note'))}, {_virg(x['gain_fit'], signe=True)} dans notre cinq, {_fr(x.get('prix'))}"
                      f" (fin {_quand(x.get('fin'), maintenant)}), {raison_courte(x.get('raison') or 'écarté', 60)}" for x in v[:N_RENFORTS]) or None


def table(achats, ventes, police: str, maintenant, seuil: float, n_ecartes: int = N_ECARTES):
    """(lignes, rangs) : le tableau Transferts (titre « Transferts : … », en-tête, lignes, ligne du nombre des autres) et la liste des
    rangs de la réponse finale [(priorité, joueur, texte)] ; ([], []) si `achats` est absent ou inconnu (l'appelant garde l'ancienne ligne).
    Ordre : achats et tests (par fin), refus de la police, ventes, puis les `n_ecartes` écartés au plus gros gain dans notre cinq, puis
    « N autres annonces examinées ». Jamais d'enchère sur « ne pas acheter » : Enchère max « — » et la page à exporter."""
    if not isinstance(achats, dict) or achats.get("inconnu"):
        return [], []
    ds = list((achats.get("decisions") or {}).values())
    refus = {}
    for typ, nom, _ in sections_police(police):
        v = verdict_police(police, nom)
        if v and v["refus"]:
            refus[nom.lower()] = (nom, v)
    lignes, rangs, deja = [], [], set()

    def ajoute(prio, x, enchere, verdict, nom=None):
        lignes.append(_ligne(prio, nom or x.get("nom"), x.get("poste") or "—", "—" if x.get("age") is None else int(float(x["age"])),
                             _virg(x.get("note")), _fr(x.get("prix")), enchere, _quand(x.get("fin"), maintenant) if x.get("fin") else "—",
                             _virg(x.get("gain_fit"), signe=True), verdict))
        rangs.append((prio, nom or x.get("nom"), verdict))
        deja.add(str(nom or x.get("nom")).lower())

    prio = "🟧 IMPORTANT"
    retenus = sorted((x for x in ds if x.get("decision") in ACHAT + ("tester",) and str(x.get("nom")).lower() not in refus),
                     key=lambda x: (x.get("fin") is None, x.get("fin") or dt.datetime.max, str(x.get("nom"))))
    for x in retenus:
        pl = x.get("plafond")
        ok = verdict_police(police, x["nom"])
        label = LIBELLES.get(x.get("motif"), "acheter") if x.get("decision") != "tester" else "tester le potentiel"
        if ok and not ok["refus"]:
            v = f"{label} ; Police : {ok['verdict']}"
        elif pl is not None and float(pl) > seuil:
            v = f"{label} ; police d'abord (dossier.py puis agent police)"
        else:
            v = label
        v += " ; enchère seulement avec ton accord écrit" if x.get("decision") != "tester" else " ; test seulement avec ton accord écrit"
        ajoute(prio, x, _fr(pl), v)
    for cle, (nom, v) in refus.items():
        x = next((d for d in ds if str(d.get("nom")).lower() == cle), {"nom": nom})
        texte = f"Police : {v['verdict']}"
        ajoute(prio, x, "—", texte + (f" ; aucune enchère ; {v['export']}" if v["refus"] == "acheter" and v["export"] else
                                      " ; aucune enchère" if v["refus"] == "acheter" else (f" ; {v['export']}" if v["export"] else "")), nom=nom)
    for j in ((ventes or {}).get("vendre") or []) if isinstance(ventes, dict) and not ventes.get("inconnu") else []:
        if str(j.get("nom")).lower() in refus:
            continue
        x = {"nom": j["nom"], "poste": j.get("poste"), "age": j.get("age"), "note": j.get("note"), "prix": None, "fin": None, "gain_fit": None}
        v = f"vendre : hors des 10 places de la rotation, prix attendu {_fr(j.get('prix'))}" + (" ; police d'abord" if j.get("police") else "") \
            + " ; seulement avec ton accord écrit"
        ajoute(prio, x, "—", v)
    ecartes = [x for x in ds if str(x.get("nom")).lower() not in deja and x.get("decision") not in ACHAT + ("tester",)]
    ecartes.sort(key=lambda x: (x.get("gain_fit") is None, -(float(x["gain_fit"]) if x.get("gain_fit") is not None else 0.0),
                                -(float(x["note"]) if x.get("note") is not None else 0.0), str(x.get("nom"))))
    for x in ecartes[:n_ecartes]:
        ajoute("🟩 SUIVI", x, "—", "écarté : " + raison_courte(x.get("raison") or x.get("decision")))
    if texte := ligne_renforts(ecartes, maintenant):
        rangs.append(("🟩 SUIVI", RENFORTS, texte))
    reste = len(ecartes) - min(len(ecartes), n_ecartes)
    sortie = [f"Transferts : {len(ds)} annonce{'s' if len(ds) > 1 else ''} du Marché examinée{'s' if len(ds) > 1 else ''}"
              + (f" ; {len(retenus)} à acheter ou tester" if retenus else " ; aucun achat") + (f" ; {len(refus)} refus de la police" if refus else "")]
    if lignes:
        sortie += ["", "| " + " | ".join(COLONNES) + " |", "|" + "---|" * len(COLONNES)] + lignes
    sortie += [""] + [f"Autres annonces examinées, écartées : {reste}"] if reste else []
    return sortie, rangs
