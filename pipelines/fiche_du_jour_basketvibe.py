"""La fiche BasketVibe du jour : une seule page, tous les matchs à préparer, cases à changer en rouge (utilisateur, 30/12 : « crée une même fiche
que pour Hockey Nation avec les couleurs pour chaque compétition et les cases rouges à changer, pour les défenses, les tirs et tout ça »).

  python -I pipelines/fiche_du_jour_basketvibe.py --publiee <url>     note l'adresse de la page publiée

Le passage quotidien écrit outputs/basketvibe/fiche-AAAA-MM-JJ.md et pages/fiche.html ; la session publie la page, toujours à la même adresse.
Parties : à faire, chaque match (composition par quart, consignes par joueur, défense par adversaire), entraînement, exports de la semaine.
Rouge (🔁) = différent de ce que l'écran montrait à la dernière capture du match ; sans capture (un amical n'en demande jamais), différent du
dernier match enregistré du même genre ; en défense, différent de Normal (3) et Middle (3). La page dit à quoi elle compare.
Moteur de page : fiche_html_teamsoccer.page, le même que SixZero et Team Soccer. Test : pipelines/test_fiche_du_jour_basketvibe.py.
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fiche_html_basketvibe as fhb  # noqa: E402
import fiche_html_teamsoccer as moteur  # noqa: E402
import forme  # noqa: E402
import validateur as va  # noqa: E402

BASE = fhb.BASE
HORIZON = dt.timedelta(days=3)  # choisi par Claude : au-delà, l'effectif aura changé
JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
DEFAUT = {fhb.FOCUS: "3", "Zone": "Middle (3)"}
POSTES = ("PG", "SG", "SF", "PF", "C")
SECTIONS = {"À faire": "À faire", "À décider avec toi": "À décider avec toi"}
DESCRIPTION = ("Fiche de saisie pour un jeu de gestion de basket : composition par quart-temps, consignes par joueur, défense par adversaire, "
               "entraînement et exports de la semaine en tableaux, cases à changer en rouge.")


def quand(d: dt.datetime, maintenant: dt.datetime) -> str:
    n = (d.date() - maintenant.date()).days
    return {0: "aujourd'hui", 1: "demain"}.get(n, f"{JOURS[d.weekday()]} {d:%d/%m}") + f" {d:%H:%M}"


def _saisie_par_defaut(genre: str, jour: dt.date, executer) -> dict | None:
    """Le dernier match enregistré du même genre avant ce jour : {joueurs, adversaires: {}, libelle}."""
    cols, rows = executer("select match_day, opponent, joueur, " + ", ".join([*fhb.QUARTS.values(), *fhb.REGLAGES.values()])
                          + f" from gold.bv_saisie_joueurs where kind = '{genre}' and sauvegarde_match and match_day = (select max(match_day) from "
                          f"gold.bv_saisie_matchs where kind = '{genre}' and saved and match_day < '{jour.isoformat()}') order by ordre")
    js = [dict(zip(cols, r)) for r in rows]
    if not js:
        return None
    js = [x for x in js if x["opponent"] == js[0]["opponent"]]
    j = str(js[0]["match_day"])[:10]
    nom = {"amical": "dernier amical", "coupe": "dernier match de coupe"}.get(genre, "dernier match de ligue")
    return {"libelle": f"ton {nom} enregistré ({js[0]['opponent']}, {j[8:10]}/{j[5:7]})", "adversaires": {},
            "joueurs": {x["joueur"]: {**{k: x[v] for k, v in fhb.QUARTS.items()}, **{k: x[v] for k, v in fhb.REGLAGES.items()}} for x in js}}


def reference(texte: str, jour: dt.date, executer) -> dict | None:
    """À quoi comparer la fiche : l'écran du match à sa dernière capture, sinon le dernier match enregistré du même genre, sinon rien."""
    s = fhb.lire_saisie(texte, jour, executer)
    if s:
        x = s["export"]
        return dict(s, libelle=f"l'écran de ce match, capturé le {x[8:10]}/{x[5:7]} à {x[11:16]}")
    genre, jjmm, _ = fhb.identite(texte)
    return _saisie_par_defaut(genre, fhb.date_match(jjmm, jour), executer)


def _tableau(entete, lignes) -> list:
    return ["| " + " | ".join(entete) + " |", "|" + "---|" * len(entete), *("| " + " | ".join(l) + " |" for l in lignes), ""]


def but(texte: str) -> str:
    """Ce que la fiche cherche, en clair, d'après sa ligne « Adversaire : … — … »."""
    m = re.search(r"^Adversaire : .*?\) — (.+)$", texte, re.M)
    t = re.sub(r"\s*\([^()]*\)", "", m.group(1)) if m else ""
    t = re.sub(r"\btest E\d+ (?:niveau \w+ : |en )", lambda x: "test : " if x.group(0).endswith(": ") else "test en ", t)
    return t[:1].upper() + t[1:]


def match(texte: str, coup_envoi: dt.datetime, verrou: dt.datetime | None, maintenant: dt.datetime, ref: dict | None) -> list:
    """Les lignes de la fiche pour un match."""
    f = va.lire_fiche(texte, fhb.ECRANS)
    genre, _, adv = fhb.identite(texte)
    if not all(f[k] for k in fhb.ECRANS):
        raise ValueError(f"tableau absent de la fiche {adv}")
    saisie = ref or {"joueurs": {}, "adversaires": {}}

    def case(ecran, ligne, c):
        v = ligne[c]
        if ecran == "e3" and ligne["Adversaire"] not in saisie["adversaires"]:
            return v + (" 🔁" if DEFAUT.get(c, v) != v else "")
        if ecran != "e3" and not saisie["joueurs"]:
            return v + " ⬜"
        return v + (" 🔁" if fhb._differe(ecran, ligne, c, saisie) else "")
    lieu = re.search(r"^Verrou : .*?(à domicile|à l'extérieur)", texte, re.M)
    L = [f"## {adv} ({genre}, {quand(coup_envoi, maintenant)}" + (f", {lieu.group(1)}" if lieu else "") + ")", ""]
    L += [f"**À saisir et sauvegarder avant {verrou:%H:%M}.** {but(texte)}".rstrip() + ".", ""] if verrou else []
    L += [(f"Rouge : différent de {ref['libelle']}." if ref else "Cases blanches : je n'ai rien à comparer, vérifie tout.")
          + (" Si l'écran s'ouvre vide, saisis tout." if ref and "enregistré" in ref["libelle"] else ""), "", "**Composition**", ""]
    quart = next(iter(f["e1"][0]))
    L += _tableau(["Quart", *POSTES], [[l[quart], *(case("e1", l, p) for p in POSTES)] for l in f["e1"]])
    regl = [c for c in f["e2"][0] if c in fhb.REGLAGES]
    L += ["**Consignes par joueur** (de 1 à 5)", ""]
    # 01/01 (« mets tous les joueurs même s'ils jouent pas ») : tout l'effectif, dans l'ordre ; à 0 minute, rien en rouge (sans effet)
    joue = lambda l: l["Min"] != "0" or l["Prol."] != "—"  # noqa: E731
    L += _tableau(["Joueur", "Poste", "Minutes", *regl], [[l["Joueur"], l["Poste"], l["Min"], *(case("e2", l, c) if joue(l) else l[c] for c in regl)]
                                                          for l in f["e2"]])
    if genre == "amical" and all(re.match(r"\d+(?:er|e) ", l["Adversaire"]) for l in f["e3"]):
        L += ["**Défense** : leurs joueurs dans l'ordre de ta liste, à chaque poste", ""]
    else:
        L += ["**Défense, un adversaire par ligne**", ""]
    L += _tableau(["Adversaire", "Poste", "Focus défensif", "Zone"], [[l["Adversaire"], l["Poste"], case("e3", l, fhb.FOCUS), case("e3", l, "Zone")] for l in f["e3"]])
    return L


def actions(reponse: str) -> list:
    """Les tableaux « À faire » et « À décider » de la réponse finale, sans les liens (la fiche est la page)."""
    L = []
    for titre in SECTIONS:
        m = re.search(rf"^### {re.escape(titre)}\n+((?:\|[^\n]*\n?)+)", reponse, re.M)
        if m:
            t = re.sub(r"\s*(?:—|·|;)?\s*\(?\[[^\]]*\]\([^)]*\)\)?", "", m.group(1)).strip()
            L += [f"## {titre}", "", *t.splitlines(), ""]
    return L


def entrainement(base, maintenant: dt.datetime) -> list:
    """Le tableau de saisie du dernier rapport (dimanche), changements en rouge ; rien s'il a plus de 7 jours."""
    fs = sorted((Path(base) / "briefs").glob("????-??-??-entrainement.md"))
    if not fs or (maintenant.date() - dt.date.fromisoformat(fs[-1].name[:10])).days > 7:
        return []
    t = next(((c, l) for c, l in forme.tableaux(fs[-1].read_text(encoding="utf-8")) if c[:4] == ["poste", "joueur", "principale", "secondaire"]), None)
    if not t:
        return []
    lignes, n = [], 0
    for l in t[1]:
        change = len(l) > 4 and not forme.norm(l[4]).startswith("garder")
        n += change
        lignes.append([l[1], l[0], *(x + (" 🔁" if change else "") for x in l[2:4])])
    dim = maintenant.date() + dt.timedelta(days=(6 - maintenant.weekday()) % 7)
    return ["## Entraînement", "", (f"{n} à changer, à sauvegarder avant dimanche {dim:%d/%m} 04:00." if n else "Rien à changer jusqu'à dimanche."), "",
            *_tableau(["Joueur", "Poste", "Principal", "Secondaire"], lignes)]


def exports(calendrier: str) -> list:
    """Le calendrier de la semaine écrit par calendrier_basketvibe : ce que je demanderai, jour par jour."""
    t = next(((c, l) for c, l in forme.tableaux(calendrier) if c[:2] == ["jour", "matchs"]), None)
    if not t:
        return []
    fixe = re.search(r"^Chaque jour[^:]*: (.+)$", calendrier, re.M)
    lignes = [[l[0], l[1].replace(" ; ", "<br>"), "<br>".join(x for c in l[2:5] if c != "—" for x in c.split(" ; ")) or "—"] for l in t[1]]
    return ["## Exports de la semaine", "", *([f"Chaque jour : {fixe.group(1)}", ""] if fixe else []), *_tableau(["Jour", "Matchs", "Ce que je te demanderai"], lignes)]


COULEURS = "Couleurs : vert = ligue, bleu = coupe, jaune = amical. En rouge : à changer dans le jeu."


def construire(etats, maintenant: dt.datetime, reponse: str, calendrier: str = "", base=BASE, ref=None, suivi=()) -> str:
    """La fiche entière. `ref(texte)` rend la référence d'un match ; une lecture en échec ne cache jamais le match. `suivi` : transferts,
    académie, personnel, finances et Match Engine (fiche_suivi_basketvibe.sections)."""
    L = [f"# BasketVibe — fiche du {maintenant:%d/%m %H:%M}", "", COULEURS, "", *actions(reponse)]
    vus = set()
    for e in sorted((e for e in etats or [] if e.get("type") == "match" and e.get("fiche")), key=lambda e: e.get("echeance") or dt.datetime.max):
        f, ce, verrou = Path(base) / e["fiche"], e.get("coup_envoi"), e.get("echeance")
        if e["fiche"] in vus or not f.is_file() or not verrou or not maintenant < verrou <= maintenant + HORIZON:
            continue
        vus.add(e["fiche"])
        texte = f.read_text(encoding="utf-8")
        try:
            r = ref(texte) if ref else None
        except (Exception, SystemExit):  # noqa: BLE001 — base muette : cases blanches, jamais un match en moins
            r = None
        lignes = match(texte, ce or verrou + dt.timedelta(minutes=15), verrou, maintenant, r)
        if e.get("declaree"):  # 30/12 : saisie déclarée faite, la compo reste consultable, sans rouge
            lignes = ["**Saisie déclarée faite.**" if l.startswith("**À saisir") else l.replace(" 🔁", "")
                      for l in lignes if not l.startswith(("Rouge : ", "Cases blanches"))]
        L += lignes
    return "\n".join([*L, *entrainement(base, maintenant), *suivi, *exports(calendrier)]).rstrip() + "\n"


def classe(titre: str) -> str | None:
    return next((c for c in ("amical", "coupe", "ligue") if f"({c}," in titre), None)


NOMS_ONGLETS = {"Finances et sponsor": "Finances et infra", "Match Engine": "Moteur du jeu", "Exports de la semaine": "Exports"}
CSS_ONGLETS = ("nav{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0}nav a{padding:4px 10px;border:1px solid var(--line);border-radius:4px;"
               "background:var(--card);color:inherit;text-decoration:none}h2{scroll-margin-top:8px}")


def rendre_page(texte: str) -> tuple:
    """Le rendu commun, puis une barre d'onglets en haut comme la fiche Hockey Nation (30/12) : un par partie."""
    brut, n = moteur.page(texte, "Fiche BasketVibe", DESCRIPTION, classe=classe, css=CSS_ONGLETS)
    tete, *parts = brut.split("<h2")
    fin = "\n</main></body></html>\n"
    if not parts:
        return brut, n
    parts[-1] = parts[-1].removesuffix(fin)
    menu, sections = [], []
    for i, part in enumerate(parts):
        titre = re.sub(r"<[^>]+>", "", part.split(">", 1)[1].split("</h2>")[0]).split(" (")[0]
        menu.append(f'<a href="#p{i}">{NOMS_ONGLETS.get(titre, titre)}</a>')
        sections.append(f'<section id="p{i}"><h2{part}</section>')
    return tete + "<nav>" + "".join(menu) + "</nav>\n" + "\n".join(sections) + fin, n


def ecrire(texte: str, maintenant: dt.datetime, base=BASE) -> tuple:
    """Écrit la fiche et la page : (chemin de la fiche, lien à citer ou None, consigne de publication ou None). L'adresse est toujours la même : dès
    qu'elle est connue, le lien est cité et la session publie avant de répondre."""
    f = Path(base) / f"fiche-{maintenant.date().isoformat()}.md"
    f.write_text(texte, encoding="utf-8")
    lien, consigne = moteur.ecrire(texte, base, rendre_page, "fiche_du_jour_basketvibe.py")
    return f, lien, consigne


def lien_du_jour(jour: dt.date, base=BASE) -> str | None:
    """Le lien de la page si elle montre la fiche de ce jour, sinon None."""
    f, r = Path(base) / f"fiche-{jour.isoformat()}.md", Path(base) / moteur.REGISTRE
    if not f.is_file() or not r.is_file():
        return None
    p = json.loads(r.read_text(encoding="utf-8"))
    return f"[page à cases rouges]({p['url']})" if p.get("empreinte") == moteur.empreinte(f.read_text(encoding="utf-8")) else None


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--publiee":
        sys.stdout.reconfigure(encoding="utf-8")
        lien = moteur.publiee(sys.argv[2], BASE)
        import passage_quotidien
        from heure_paris import paris
        ok, msg = passage_quotidien.commit_push([f"outputs/basketvibe/{moteur.REGISTRE}"], paris().date())
        print(f"Ajoute cette ligne à la fin de la réponse si le lien n'y est pas : {lien}\ngit : {msg}")
        sys.exit(0 if ok else 1)
    else:
        sys.exit(__doc__)
