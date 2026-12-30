"""Ce que la grande fiche BasketVibe dit en plus des matchs et de l'entraînement (utilisateur, 30/12 : « avec toutes les trucs qu'on a à
configurer : académie, transferts, personnel, infra, tactique, étude défense, le calendrier […] les informations du ME, travailles-tu sur un ME ?
des choses à faire, comment ça avance »). Tout vient du calcul du passage, rien n'est recalculé ni inventé ; une partie illisible le dit et ne
fait jamais tomber la page. Test : pipelines/test_fiche_du_jour_basketvibe.py.
"""
import datetime as dt
import json
import math
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
ETUDES = RACINE / "docs" / "etudes"
JOUR_ACADEMIE = 3  # jeudi (le rapport hebdomadaire)


def _tableau(entete, lignes) -> list:
    return ["| " + " | ".join(entete) + " |", "|" + "---|" * len(entete), *("| " + " | ".join(str(c).replace("|", "/") for c in l) + " |" for l in lignes), ""]


def _sans_lien(t) -> str:
    return re.sub(r"\s*\(?\[[^\]]*\]\([^)]*\)\)?", "", str(t)).strip()


def _fr(x) -> str:
    return "?" if x is None else f"{float(x):,.0f}".replace(",", " ")


def _quand(fin, maintenant) -> str:
    if not fin:
        return "fin inconnue"
    return f"fin {fin:%H:%M}" if fin.date() == maintenant.date() else f"fin {fin:%d/%m %H:%M}"


# ---- Transferts ----------------------------------------------------------------------------------------------------------

def motif_court(raison) -> str:
    """La raison d'un « ignorer », rangée en quatre familles dites en clair."""
    r = str(raison or "").lower()
    if "ne pas tester" in r:
        return "jeunes qui n'entreraient pas dans notre cinq"
    if "sur notre cinq" in r:
        return "n'améliorent pas assez notre cinq"
    if "au-dessus" in r or "capacité" in r:
        return "trop chers"
    return "autre raison"


def transferts(res, police: str, maintenant, ventes_texte: str = "", recents=()) -> list:
    from police import SEUIL_GROS_MONTANT
    from table_transferts import ACHAT, verdict_police
    L = ["## Transferts", ""]
    a = (res or {}).get("achats") or {}
    if not a or a.get("inconnu"):
        return L + [f"⬜ Marché non évalué : {a.get('inconnu') or 'le calcul des achats n’a rien rendu'}. Exporte le Marché puis dis « fait ».", ""]
    ds = list((a.get("decisions") or {}).values())
    retenus = [x for x in ds if x.get("decision") in ACHAT + ("tester",)]
    lignes = []
    for x in sorted(retenus, key=lambda x: (x.get("fin") is None, x.get("fin") or dt.datetime.max, str(x.get("nom")))):
        v = verdict_police(police, x["nom"])
        if v and v["refus"]:
            continue
        cher = x.get("plafond") is not None and float(x["plafond"]) > SEUIL_GROS_MONTANT["basketvibe"]
        if x.get("decision") == "tester":
            quoi = "à tester (potentiel), avec ton accord"
        elif v or not cher:
            quoi = f"à acheter, {_fr(x.get('plafond'))} au plus, avec ton accord"
        else:
            quoi = f"pas encore vérifié : n'enchéris pas (ce serait {_fr(x.get('plafond'))} au plus)"
        gain = x.get("gain_fit")
        lignes.append([x["nom"], x.get("poste") or "—", _quand(x.get("fin"), maintenant), "—" if gain is None else f"{float(gain):+.1f}".replace(".", ","), quoi])
    motifs = {}
    for x in ds:
        if x not in retenus:
            m = motif_court(x.get("raison"))
            motifs[m] = motifs.get(m, 0) + 1
    detail = " ; ".join(f"{n} {m}" for m, n in sorted(motifs.items(), key=lambda t: -t[1]))
    L += [f"{len(ds)} annonces du Marché examinées" + (f" : {detail}." if detail else "."), ""]
    L += _tableau(["Joueur", "Poste", "Enchère", "Gain dans notre cinq", "Où ça en est"], lignes) if lignes else ["Aucun joueur à acheter aujourd'hui.", ""]
    if ventes_texte:
        L += [ventes_texte[:1].upper() + ventes_texte[1:].rstrip(".") + ".", ""]
    mouvements = [f"{'acheté' if r.get('achete') else 'vendu'} {r['name']} ({str(r.get('settled_at'))[8:10]}/{str(r.get('settled_at'))[5:7]})"
                  for r in recents if r.get("achete") or r.get("vendu")]
    if mouvements:
        L += [f"Ces 6 derniers jours : {', '.join(mouvements)}.", ""]
    return L


# ---- Académie, personnel, finances ----------------------------------------------------------------------------------------

def academie(res, maintenant) -> list:
    actions = [_sans_lien(a[2]) for a in (res or {}).get("actions", []) if str(a[2]).startswith("Académie")]
    jours = (JOUR_ACADEMIE - maintenant.weekday()) % 7
    if jours == 0 and maintenant.hour >= 9:
        jours = 7
    prochain = maintenant.date() + dt.timedelta(days=jours)
    return ["## Académie", "", *([f"- {re.sub(r'^Académie, ', '', a)[:1].upper()}{re.sub(r'^Académie, ', '', a)[1:]}" for a in actions]
                                 or ["Rien à faire à l'académie aujourd'hui."]), "",
            f"Prochain rapport à lire : jeudi {prochain:%d/%m} (limite 09:00).", ""]


def personnel(releve, regle: dict) -> list:
    from etat_jour import forme_role
    embauches = {forme_role(r["role"]): r for r in releve}
    lignes = []
    for r in regle.get("roles") or []:
        a = embauches.get(forme_role(r["role"]))
        if a is None or a.get("hired") is None:
            continue
        a_la, conseil = int(float(a["hired"])), int(r["garder"])
        lignes.append([r["role"], a_la, f"{conseil} 🔁" if conseil != a_la else conseil, _fr(r.get("cout_unitaire"))])
    if not lignes:
        return ["## Personnel", "", "⬜ Page Personnel pas lue : à exporter une fois par semaine.", ""]
    return ["## Personnel", "", *_tableau(["Rôle", "En poste", "Conseillé", "Coût d'un par semaine"], lignes),
            "En rouge : à embaucher ou licencier. Sinon rien à changer.", ""]


def argent(res, donnees, maintenant) -> list:
    """Les lignes Sponsor et Finances du plan court, prises à leur source : le texte court peut les couper quand le tableau Transferts est long."""
    import plan_court as pc
    lignes = [_sans_lien(l) for l in (pc.ligne_sponsor(donnees, maintenant), pc.ligne_finances(res or {}, donnees)) if l]
    return ["## Finances et sponsor", "", *([f"- {l}" for l in lignes] or ["Rien à signaler."]), "",
            "Infrastructure : aucune page de ce type dans les exports ; quand le jeu l'ajoute, exporte-la une fois et je l'ajoute ici.", ""]


# ---- Match Engine --------------------------------------------------------------------------------------------------------

def acquis(texte: str, n: int = 8) -> list:
    """Les effets confirmés d'une étude « X → points/36, poste : +2,6 par +10 pts » en lignes de tableau."""
    mesures = {"pts": "points", "passes": "passes", "rebonds": "rebonds"}
    res = []
    for m in re.finditer(r"^- (?P<quoi>[^→\n]+?) → (?P<m>pts|passes|rebonds)/36, (?P<poste>[^:\n]+?) : (?P<v>[+−-][\d,]+)", texte, re.M):
        res.append([m["quoi"], m["poste"], f"{m['v']} {mesures[m['m']]} par 36 minutes"])
    return res[:n]


def moteur(res, rendu: str, etat: dict, etude: str) -> list:
    """« travailles-tu sur un ME ? comment ça avance ? » : ce qui est mesuré, les tests en cours sur les amicaux, ce qu'il me faut."""
    L = ["## Match Engine (le moteur du jeu)", ""]
    groupe = etat.get("groupe_ligue")
    jour = str(etat.get("date") or "")
    base = re.search(r"^matchs ajoutés : .*?· (\d+) en base", rendu or "", re.M)
    L += ["Oui, j'y travaille à chaque plan." + (f" Dernière étude : {jour[8:10]}/{jour[5:7]}." if jour else "")
          + (f" {base[1]} matchs en base." if base else ""), ""]
    lignes = acquis(etude)
    if lignes:
        L += ["**Ce qui est sûr** (mesuré sur nos matchs et ceux des autres clubs) :", ""]
        L += _tableau(["+10 points de", "Au poste", "Donne en plus"], lignes)
        if groupe and str(groupe).startswith("v5"):
            L += ["Ces chiffres viennent de l'ancien moteur (v5) ; le jeu est passé au v6 : à revérifier quand des matchs de ligue v6 seront en base.", ""]
    m = (res or {}).get("moteur")
    if m:
        ch = m["choix"]
        tests = []
        for i, s in ch["statuts"].items():
            e = ch["fichier"][i]
            faits = sum((ch["etats"][i]["etat"].get("par_niveau") or {}).values())
            req = e.get("n_requis") or {}
            faut = f"plus de {req['n']}" if req.get("plus_de") else str(req["n"]) if req.get("n") is not None else str(e.get("amicaux_vises") or "?")
            if s["statut"] == "non_concluable":
                avance = "trop long pour les amicaux : je ne le pousse plus"
            elif s["statut"] == "a_conclure":
                avance = "assez de matchs : à conclure"
            else:
                avance = "en cours"
            tests.append([i, str(e.get("reglage") or ""), f"{faits} sur {faut}", avance])
        if tests:
            L += ["**Tests sur les amicaux**", ""]
            L += _tableau(["Test", "Ce qu'on mesure", "Matchs comptés", "Où ça en est"], tests)
        p = ch.get("propose")
        if p:
            L += [f"Prochain test, à l'amical du {m['jour_amical']:%d/%m} : {p[0]}, {ch['fichier'][p[0]]['niveaux'][p[1]]}.", ""]
    besoins = []
    for l in (rendu or "").splitlines():
        x = re.match(r"^Pour comprendre le Match Engine, j'ai besoin de : (.+)$", l)
        if x:
            besoins.append(x[1].split(", parce que")[0])
    if besoins:
        L += ["**Ce qu'il me faut de toi**", "", *[f"- {b[:1].upper()}{b[1:]}" for b in besoins], ""]
    return L


def etat_moteur(base=ETUDES) -> tuple:
    """(état du déclencheur, texte de la dernière étude du moteur BasketVibe) ; ({}, "") sans fichier."""
    f = Path(base) / "match-engine-etat.json"
    etat = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    etudes = sorted(Path(base).glob("????-??-??-match-engine.md"))
    return etat, etudes[-1].read_text(encoding="utf-8") if etudes else ""


# ---- Assemblage ----------------------------------------------------------------------------------------------------------

def sections(res, donnees, rendu: str, jour: dt.date, maintenant: dt.datetime, sortie, etudes=ETUDES) -> list:
    """Toutes les parties ; chacune en échec est dite, les autres restent."""
    import aujourdhui as auj
    import etat_jour as ej
    import vente_rotation as vr

    def lire(nom):
        return auj.lignes_de(donnees or {}, nom)

    def _transferts():
        f = Path(sortie) / f"police-{jour.isoformat()}.md"
        ventes = vr.texte(res["ventes_rotation"]) if (res or {}).get("ventes_rotation") else ""
        return transferts(res, f.read_text(encoding="utf-8") if f.is_file() else "", maintenant, ventes, lire("transferts_recents"))

    L = []
    for titre, partie in (("Transferts", _transferts), ("Académie", lambda: academie(res, maintenant)),
                          ("Personnel", lambda: personnel(lire("gold.bv_personnel_status"), ej.charger_personnel())),
                          ("Finances et sponsor", lambda: argent(res, donnees, maintenant)),
                          ("Match Engine", lambda: moteur(res, rendu, *etat_moteur(etudes)))):
        try:
            L += partie()
        except (Exception, SystemExit) as e:  # noqa: BLE001 — une partie ratée ne cache jamais les autres
            L += [f"## {titre}", "", f"🟥 Partie non calculée ({type(e).__name__} : {str(e)[:100]}).", ""]
    return L
