"""Fiche de début de saison Hockey Nation : les 4 équipes en couleurs et la projection N+1, N+2, N+3 (28/12, utilisateur).

Usage : python -I pipelines/projection_hockeynation.py <saison> [--effectif fichier.json]
Sans --effectif, l'effectif vient de la base (intersaison_hockeynation.lire). Lecture seule. Un fichier d'effectif peut porter `remarques`
({équipe: phrase}) : ce qu'il ne contient pas.
Écrit outputs/hockeynation/briefs/AAAA-MM-JJ-projection-s<saison>.md et outputs/hockeynation/projection-s<saison>.html (page à publier).
Règles de calcul : docs/attentes/jeux/hockeynation.yaml, bloc `projection`. Une note future = note + progression moyenne mesurée par âge,
jamais au-dessus du potentiel max. Un joueur de 30 ans ou plus ne compte que la saison couverte par son contrat (« on reconstruit »).
Un U17 qui passe à 18 ans est « à drafter » : il compte en U21 avec cette mention.
"""
import datetime as dt
import html
import importlib.util
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
HN = RACINE / "outputs" / "hockeynation"
AGE_MAX = {"U17": 17, "U21": 21}  # âge pendant la saison


def _module(nom):
    spec = importlib.util.spec_from_file_location(nom, RACINE / "pipelines" / f"{nom}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


inter = _module("intersaison_hockeynation")
QUOTA, EQUIPES = inter.QUOTA, inter.EQUIPES


def reglages():
    import yaml
    y = yaml.safe_load((RACINE / "docs" / "attentes" / "jeux" / "hockeynation.yaml").read_text(encoding="utf-8"))
    return y["projection"]


def croissance(age, R):
    """Points de note gagnés pendant une saison à cet âge ; 0 après la dernière tranche."""
    return next((float(g) for age_max, g in R["croissance"] if age <= age_max), 0.0)


def note_future(j, n, R):
    if j["note"] is None:
        return None
    note = float(j["note"])
    for k in range(n):
        note += croissance(j["age"] + k, R)
    plafond = j.get("pot_max")
    return min(note, max(plafond, j["note"])) if plafond is not None else note


def trop_faible(j, R):
    """Joueur PRO en fin de contrat dont le potentiel max reste sous la note des remplaçants : on ne le prolonge pas (Carpentier, 28/12)."""
    return bool(j["equipe"] == "PRO" and j.get("fin_de_contrat") and j.get("pot_max") is not None and j["pot_max"] < R["niveau_pro"]["fond"])


def a_n(j, n, R):
    """Le joueur dans n saisons (copie), ou None s'il ne compte plus."""
    age = j["age"] + n
    if n and age >= R["age_depart"] and (n > 1 or j.get("fin_de_contrat")):
        return None
    if n and trop_faible(j, R):
        return None
    drafter = j["equipe"] == "U17" and age > AGE_MAX["U17"]
    return {**j, "age": age, "note": note_future(j, n, R), "a_drafter": drafter}


def repartir(pool, quota=QUOTA):
    """Postes d'un groupe de joueurs : la somme des notes des places tenues est la plus haute possible, puis tri par note.
    Une note inconnue compte 1 (la place est tenue). Rend (postes, reste)."""
    valeur = lambda j: j["note"] if j["note"] is not None else 1.0
    ordre = sorted(pool, key=lambda j: (-valeur(j), j["nom"]))
    choix = {id(j): (j["poste"] if j["poste"] in j["postes"] else j["postes"][0]) for j in ordre}

    def total():
        notes = {p: [] for p in quota}
        for j in ordre:
            notes[choix[id(j)]].append(valeur(j))
        return sum(sum(v[:quota[p]]) for p, v in notes.items())

    mieux = total()
    bouge = True
    while bouge:
        bouge = False
        for j in ordre:
            for p in j["postes"]:
                avant = choix[id(j)]
                if p == avant or p not in quota:
                    continue
                choix[id(j)] = p
                if (t := total()) > mieux + 1e-9:
                    mieux, bouge = t, True
                else:
                    choix[id(j)] = avant
    postes = {p: [j for j in ordre if choix[id(j)] == p] for p in quota}
    reste = [j for p in quota for j in postes[p][quota[p]:]]
    return {p: v[:quota[p]] for p, v in postes.items()}, reste


def annee(joueurs, n, R):
    """Les 4 équipes dans n saisons. n = 0 : équipes réelles. Ensuite : les meilleurs en PRO (18 ans et plus),
    puis FRM à partir de 22 ans, U21 de 18 à 21 ans, U17 jusqu'à 17 ans."""
    pool = [x for j in joueurs if (x := a_n(j, n, R)) is not None]
    res = {}
    if n == 0:
        res["en_plus"] = {}
        for e in EQUIPES:
            res[e], res["en_plus"][e] = repartir([j for j in pool if j["equipe"] == e])
        return res
    adultes = [j for j in pool if j["age"] > AGE_MAX["U17"]]
    pour_pro = lambda j: j["note"] is not None and not j["a_drafter"] and (j["age"] < R["age_depart"] or j["equipe"] == "PRO")  # noqa: E731 — ni vétéran du FRM, ni U17 pas encore drafté
    res["PRO"], reste = repartir([j for j in adultes if pour_pro(j)])
    reste += [j for j in adultes if not pour_pro(j)]
    res["FRM"], _ = repartir([j for j in reste if j["age"] > AGE_MAX["U21"]])
    res["U21"], _ = repartir([j for j in reste if j["age"] <= AGE_MAX["U21"]])
    res["U17"], _ = repartir([j for j in pool if j["age"] <= AGE_MAX["U17"]])
    return res


def niveau(p, rang, R):
    """Note attendue en PRO à cette place (rang à partir de 0)."""
    return R["niveau_pro"]["titulaire" if rang < (1 if p == "G" else 2) else "fond"]


def manques(postes, R):
    """{poste: [points manquants par place, None = personne]} pour une équipe PRO ; 0 = au niveau."""
    out = {}
    for p, q in QUOTA.items():
        ligne = []
        for r in range(q):
            j = postes[p][r] if r < len(postes[p]) else None
            ligne.append(None if j is None or j["note"] is None else max(0, round(niveau(p, r, R) - j["note"])))
        out[p] = ligne
    return out


def moyenne(postes):
    notes = [j["note"] for v in postes.values() for j in v if j["note"] is not None]
    return sum(notes) / len(notes) if notes else 0.0


def note_a_acheter(age, R, saisons=None):
    """Note qu'un joueur de cet âge doit avoir aujourd'hui pour être titulaire PRO dans `saisons` saisons."""
    gain = sum(croissance(age + k, R) for k in range(R["saisons"] if saisons is None else saisons))
    return int(-(-(R["niveau_pro"]["titulaire"] - gain) // 1))


def besoins(annees, R):
    """[(poste, places sous le niveau par saison, première saison qui manque)] trié : le plus de places qui manquent dans 3 ans d'abord."""
    out = []
    for p in QUOTA:
        par_an = [sum(1 for x in manques(a["PRO"], R)[p] if x is None or x > 0) for a in annees]
        out.append((p, par_an))
    return sorted(out, key=lambda x: (-x[1][-1] / QUOTA[x[0]], -sum(x[1]), list(QUOTA).index(x[0])))


def faibles(postes, p, R):
    """Joueurs PRO du poste sous la note visée, avec les points qui manquent, puis les places sans personne ; « assez forts » si rien."""
    m = manques(postes, R)[p]
    noms = [f"{court(j)} {fmt(j['note'])} (il manque {x})" for j, x in zip(postes[p], m) if x]
    vide = QUOTA[p] - len(postes[p])
    return ", ".join(noms + ([f"{vide} place{'s' if vide > 1 else ''} sans joueur"] if vide else [])) or "assez forts"


def effectif_complet(annees):
    """Phrase sur l'effectif PRO d'aujourd'hui : complet, ou combien de places n'ont personne."""
    vide = sum(q - len(annees[0]["PRO"][p]) for p, q in QUOTA.items())
    return ("L'équipe PRO est complète aujourd'hui : chaque place a son joueur." if not vide else
            f"Il manque {vide} joueur{'s' if vide > 1 else ''} en PRO aujourd'hui.")


def phrase_en_trop(annees):
    """Joueurs PRO sans place aujourd'hui, nommés (Stampfli et Dosymkhanov absents de la fiche du 28/12) ; vide sinon."""
    v = sorted(annees[0]["en_plus"]["PRO"], key=lambda j: (-(j["note"] or 0), j["nom"]))
    noms = ", ".join(f"{court(j)} ({j['poste']}, {fmt(j['note'])})" for j in v)
    return f"En trop en PRO, sans place dans les 20 : {noms}." if v else ""


def note_visee(R):
    return (f"Note visée en PRO : {R['niveau_pro']['titulaire']} pour les deux premiers de chaque poste (le premier gardien), "
            f"{R['niveau_pro']['fond']} pour les suivants.")


def a_prolonger(joueurs, R):
    """Joueurs PRO dont le contrat finit cette saison : (comptés après, donc à prolonger ; partants à l'âge de départ)."""
    fins = sorted((j for j in joueurs if j["equipe"] == "PRO" and j.get("fin_de_contrat")), key=lambda j: (-(j["note"] or 0), j["nom"]))
    fins = [j for j in fins if not trop_faible(j, R)]
    return [j for j in fins if j["age"] + 1 < R["age_depart"]], [j for j in fins if j["age"] + 1 >= R["age_depart"]]


def a_garder(annees, joueurs, R):
    """[(partant, celui qui le remplacerait ou None)] : partants de 30 ans ou plus à garder un an, parce que leur remplaçant de la saison
    suivante est sous la note des remplaçants (28/12, utilisateur : « si on a pas des jeunes qui font l'affaire, on les garde »)."""
    out = []
    for p, q in QUOTA.items():
        places = list(annees[1]["PRO"][p]) + [None] * (q - len(annees[1]["PRO"][p]))
        for v in [j for j in a_prolonger(joueurs, R)[1] if j["poste"] == p and j["note"] is not None]:
            k = min(range(q), key=lambda i: -1 if places[i] is None else places[i]["note"])
            x = places[k]
            if x is None or (x["note"] < R["niveau_pro"]["fond"] and v["note"] > x["note"]):
                out.append((v, x))
                places[k] = v
    return out


def vides(annees, equipe):
    return {p: [q - len(a[equipe][p]) for a in annees] for p, q in QUOTA.items()}


POSTES_FR = {"C": "centre", "LW": "ailier gauche", "RW": "ailier droit", "LD": "défenseur gauche", "RD": "défenseur droit", "G": "gardien"}


def categorie(j):
    if j["age"] >= 30:
        return "vieux"
    return {"🟦": "future", "🟪": "devenir", "🟩": "place", "🟥": "bouche", "⬜": "inconnu"}[inter.couleur(j["age"], j.get("pot_max"))]


EMOJI = {"future": "🟦", "devenir": "🟪", "place": "🟩", "bouche": "🟥", "inconnu": "⬜", "vieux": "⬛"}
LEGENDE = [("future", "future star (22 ans au plus, potentiel max 90 ou plus)"), ("devenir", "star en devenir (23 à 25 ans, potentiel max 90 ou plus)"),
           ("place", "bon joueur, à sa place"), ("bouche", "remplaçable (potentiel max sous 65)"), ("vieux", "30 ans ou plus"),
           ("inconnu", "potentiel pas encore lu")]


def court(j):
    return j["nom"].split(" ", 1)[-1]


def fmt(note):
    return "note pas lue" if note is None else f"{note:.0f}"


def saisons(saison, R):
    return [f"S{saison + n}" for n in range(R["saisons"] + 1)]


def phrase_contrats(joueurs, saison, R, annees=None):
    reste, part = a_prolonger(joueurs, R)
    nom = lambda v: ", ".join(f"{court(j)} ({fmt(j['note'])})" for j in v)  # noqa: E731
    out = []
    if reste:
        out.append(f"La projection suppose que tu prolonges, avant la fin de S{saison} : {nom(reste)}.")
    if part:
        out.append(f"Elle les fait partir en fin de contrat, parce qu'ils auront {R['age_depart']} ans ou plus : {nom(part)}.")
    garder = a_garder(annees, joueurs, R) if annees else []
    if garder:
        out.append("À garder un an de plus, faute de jeune prêt : " + ", ".join(
            f"{court(v)} ({fmt(v['note'])}, sinon {court(x) + ' ' + fmt(x['note']) if x else 'personne'})" for v, x in garder) + ".")
    faible = [j for j in joueurs if trop_faible(j, R)]
    if faible:
        out.append(f"À ne pas prolonger, potentiel max sous {R['niveau_pro']['fond']} : {nom(faible)}.")
    return " ".join(out)


def a_faire(annees, saison, joueurs, R):
    """Une phrase par poste où au moins la moitié des places PRO manquent dans 3 ans : depuis quand, qui est le mieux placé chez nous, qui chercher."""
    S, out = saisons(saison, R), []
    partants = a_prolonger(joueurs, R)[1]
    for p, par_an in besoins(annees, R):
        if par_an[-1] * 2 < QUOTA[p]:
            continue
        debut = S[next(k for k, x in enumerate(par_an) if x)]
        nos = [j for j in annees[-1]["PRO"][p] if j["note"] is not None][:1]
        chez_nous = f" Le mieux placé chez nous : {court(nos[0])}, {fmt(nos[0]['note'])} en {S[-1]}." if nos else " Personne chez nous."
        parti = [j for j in partants if j["poste"] == p]
        prolonge = f" {' et '.join(court(j) for j in parti)} {'finissent' if len(parti) > 1 else 'finit'} son contrat en S{saison}.".replace("finissent son", "finissent leur") if parti else ""
        ages = ", ".join(f"{note_a_acheter(a, R)} à {a} ans" for a in (18, 20, 22, 24))
        n = par_an[-1]
        out.append(f"{POSTES_FR[p].capitalize()} : il faudra {n} joueur{'s' if n > 1 else ''} plus fort{'s' if n > 1 else ''} en {S[-1]} ; trop juste dès {debut}."
                   f"{chez_nous}{prolonge} À chercher : note d'au moins {ages}, potentiel max au-dessus de {R['niveau_pro']['titulaire']}.")
    return out


def rendre_md(annees, saison, jour, R, joueurs=(), remarques=None):
    S = saisons(saison, R)
    md = [f"# Hockey Nation : fiche de saison S{saison} et projection jusqu'à {S[-1]} ({jour:%d/%m/%Y})", "",
          " · ".join(f"{EMOJI[c]} {t}" for c, t in LEGENDE), "",
          *([c, ""] if (c := phrase_contrats(joueurs, saison, R, annees)) else []),
          f"{effectif_complet(annees)} {note_visee(R)} « −4 » = il manque 4 points au joueur.", "",
          "## Équipe PRO", "", "| Place | " + " | ".join(S) + " |", "|---|" + "---|" * len(S)]
    M = [manques(a["PRO"], R) for a in annees]
    for p, q in QUOTA.items():
        for r in range(q):
            cases = []
            for a, m in zip(annees, M):
                j = a["PRO"][p][r] if r < len(a["PRO"][p]) else None
                cases.append("**TROU**" if j is None else f"{EMOJI[categorie(j)]} {court(j)} {fmt(j['note'])}" + (f" (−{m[p][r]})" if m[p][r] else ""))
            md.append(f"| {p}{r + 1} | " + " | ".join(cases) + " |")
    md += ["", x] if (x := phrase_en_trop(annees)) else []
    md += ["", "Moyenne des 20 : " + " · ".join(f"{s} {moyenne(a['PRO']):.1f}".replace(".", ",") for s, a in zip(S, annees)) + ".", "",
           "## Postes PRO à renforcer", "", "Les joueurs sont là, mais leur note est sous la note visée ; entre parenthèses, les points qui manquent.", "", "| Poste | " + " | ".join(S) + " |", "|---|" + "---|" * len(S)]
    md += [f"| {p} | " + " | ".join(faibles(a["PRO"], p, R) for a in annees) + " |" for p, _ in besoins(annees, R)]
    md += ["", "## À chercher", ""] + [f"- {x}" for x in a_faire(annees, saison, joueurs, R)]
    md += ["", "Pour être titulaire PRO en " + S[-1] + ", un joueur acheté aujourd'hui doit avoir : "
           + ", ".join(f"{note_a_acheter(a, R)} à {a} ans" for a in (19, 21, 23, 25)) + " (et un potentiel max au-dessus de "
           + f"{R['niveau_pro']['titulaire']}).", ""]
    for e in ("FRM", "U21", "U17"):
        md += [f"## {e} aujourd'hui", "", "| Poste | 1 | 2 | 3 | 4 |", "|---|---|---|---|---|"]
        for p, q in QUOTA.items():
            v = annees[0][e][p]
            cases = [f"{EMOJI[categorie(j)]} {court(j)} {fmt(j['note'])}" for j in v] + ["**TROU**"] * (q - len(v)) + [""] * (4 - q)
            md.append(f"| {p} | " + " | ".join(cases) + " |")
        if annees[0]["en_plus"][e]:
            md += ["", "En plus : " + ", ".join(f"{EMOJI[categorie(j)]} {court(j)} {j['poste']} {fmt(j['note'])}" for j in annees[0]["en_plus"][e]) + "."]
        md += ["", remarques[e]] if remarques and remarques.get(e) else []
        md.append("")
    return "\n".join(md)


CSS = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#0c1420);--ink:light-dark(#101820,#eef3f8);--mut:light-dark(#4d5a66,#a3b1bf);--line:light-dark(#c9d3dc,#2c3a4a);
--band:light-dark(#0b3d78,#0f3158);--red:light-dark(#c4122f,#ff6b78);
--future:light-dark(#bcdcff,#164a86);--devenir:light-dark(#e0ccff,#51358a);--place:light-dark(#c9ecd0,#1d5a33);--bouche:light-dark(#ffd2c9,#7a2c20);--vieux:light-dark(#dfe3e7,#3b4651);--inconnu:light-dark(#f4f6f8,#1a2531)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.5 Barlow,system-ui,sans-serif;overflow-x:clip}
h1,h2,th,.n{font-family:"Barlow Condensed",Barlow,system-ui,sans-serif}
h1{font-size:clamp(32px,5vw,50px);line-height:1.05;margin:0 0 12px;text-wrap:balance}h2{font-size:28px;line-height:1.1;margin:0 0 10px}
p{max-width:70ch;margin:0 0 14px}
.band{padding:clamp(24px,4vw,48px) max(16px,4vw)}.band>*{max-width:1240px;margin-inline:auto}
.top{background:var(--band);color:#fff;border-bottom:8px solid var(--red)}
.an{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-top:22px}
.an div{border-top:2px solid #ffffff66;padding-top:8px;font-size:15px}.an b{display:block;font:700 clamp(28px,5vw,46px)/1 "Barlow Condensed",sans-serif}
.scroll{overflow-x:auto}table{border-collapse:separate;border-spacing:3px;width:100%;font-size:15px}
.pro{min-width:660px}.eq{min-width:600px}
th{text-align:left;font-size:18px;padding:4px 8px}td{padding:6px 9px;border-radius:4px;vertical-align:top}
td.name{font-weight:600;background:var(--bg)}tr.deb td{border-top:0}tr.deb>*{padding-top:12px}
.n{font-weight:700;font-size:19px;float:right;margin-left:8px}small{display:block;font-size:13px;color:var(--ink)}
.sous{color:var(--red);font-weight:700}
.future{background:var(--future)}.devenir{background:var(--devenir)}.place{background:var(--place)}.bouche{background:var(--bouche)}.vieux{background:var(--vieux)}
.inconnu{background:var(--inconnu)}.trou{border:2px dashed var(--red);color:var(--red);font-weight:700}
.leg{display:flex;flex-wrap:wrap;gap:6px;margin:0 auto 16px;padding:0;list-style:none;font-size:14px}.leg li{padding:4px 9px;border-radius:4px}
.eqs{display:grid;gap:30px}ul.faits{padding-left:20px}ul.faits li{max-width:80ch;margin-bottom:10px}table{table-layout:fixed}td.name,th:first-child{width:92px}.ages{max-width:420px}
@media(max-width:600px){.scroll .name{position:sticky;inset-inline-start:0}.an{grid-template-columns:repeat(2,minmax(0,1fr))}}
"""


def case_html(j, manque=0, grand=False):
    if j is None:
        return '<td class="trou">trou</td>'
    sous = f'<small class="sous">il manque {manque}</small>' if manque else ""
    bas = f"{j['age']} ans" + (" · à drafter" if j.get("a_drafter") else "")
    bas += " · note pas lue" if j["note"] is None else ""
    note = "" if j["note"] is None else f'<span class="n">{fmt(j["note"])}</span>'
    return f'<td class="{categorie(j)}">{note}{html.escape(court(j))}<small>{bas}</small>{sous}</td>'


def rendre_html(annees, saison, jour, R, joueurs=(), remarques=None):
    notes = a_faire(annees, saison, joueurs, R)
    S = saisons(saison, R)
    M = [manques(a["PRO"], R) for a in annees]
    sous = [sum(1 for v in m.values() for x in v if x is None or x > 0) for m in M]
    e = html.escape
    leg = '<ul class="leg">' + "".join(f'<li class="{c}">{e(t)}</li>' for c, t in LEGENDE) + '<li class="trou">trou : personne</li></ul>'
    lignes = []
    for p, q in QUOTA.items():
        for r in range(q):
            cases = "".join(case_html(a["PRO"][p][r] if r < len(a["PRO"][p]) else None, m[p][r] or 0) for a, m in zip(annees, M))
            lignes.append(f'<tr{" class=deb" if r == 0 else ""}><td class="name">{p}{r + 1}</td>{cases}</tr>')
    tete = "".join(f"<th>{s}{' (maintenant)' if k == 0 else f' (N+{k})'}</th>" for k, s in enumerate(S))
    bes = "".join(f'<tr><td class="name">{p} <small>{POSTES_FR[p]}</small></td>' + "".join(
        f'<td class="{"bouche" if x * 2 >= QUOTA[p] else "place" if not x else "inconnu"}">{e(faibles(a["PRO"], p, R)).replace("), ", ")<br>")}</td>' for x, a in zip(v, annees)) + "</tr>"
        for p, v in besoins(annees, R))
    ages = "".join(f'<tr><td class="name">{a} ans</td><td class="inconnu"><b>{note_a_acheter(a, R)}</b> ou plus</td></tr>' for a in (18, 19, 20, 21, 22, 23, 24, 25))
    eqs = []
    for eq in ("FRM", "U21", "U17"):
        t = "".join(f'<tr><td class="name">{p}</td>' + "".join(case_html(annees[0][eq][p][r] if r < len(annees[0][eq][p]) else None)
                    for r in range(q)) + "<td></td>" * (4 - q) + "</tr>" for p, q in QUOTA.items())
        v = vides(annees, eq)
        suite = "" if eq == "U17" else "<p>Places vides sans rien faire" + (", en comptant les U17 à drafter" if eq == "U21" else "") + " : " + " ; ".join(
            f"{S[k]} : " + (", ".join(f"{x[k]} {p}" for p, x in v.items() if x[k]) or "aucune") for k in range(1, len(S))) + ".</p>"
        plus = annees[0]["en_plus"][eq]
        plus = "<p>En plus : " + e(", ".join(f"{court(j)} ({j['poste']}, {fmt(j['note'])})" for j in plus)) + ".</p>" if plus else ""
        plus += f"<p>{e(remarques[eq])}</p>" if remarques and remarques.get(eq) else ""
        eqs.append(f'<section><h2>{eq} aujourd\'hui</h2><div class="scroll"><table class="eq">{t}</table></div>{plus}{suite}</section>')
    faire = "<h2>À chercher</h2><ul class=\"faits\">" + "".join(f"<li>{e(x)}</li>" for x in notes) + "</ul>" if notes else ""
    niv = R["niveau_pro"]
    g = R["croissance"]
    tranches = ", ".join(f"+{str(x).replace('.', ',')} jusqu'à {a} ans" for a, x in g)
    an = "".join(f"<div>{s}<b>{str(round(moyenne(a['PRO']), 1)).replace('.', ',')}</b>{x} joueurs à renforcer</div>" for s, a, x in zip(S, annees, sous))
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>Projection PRO S{saison} à {S[-1]}</title>
<meta name="claude:search" content="Fiche de début de saison d'un club de hockey en ligne : les quatre équipes en couleurs par joueur et la projection de l'équipe première sur trois saisons, avec les postes à renforcer et l'âge et la note à viser pour recruter.">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700&family=Barlow:wght@400;600;700&display=swap">
<style>{CSS}</style></head><body>
<header class="band top"><h1>Sans recrue, l'équipe PRO passe de {str(round(moyenne(annees[0]['PRO']), 1)).replace('.', ',')} à {str(round(moyenne(annees[-1]['PRO']), 1)).replace('.', ',')} de moyenne en {S[-1]}</h1>
<p>Note moyenne des 20 joueurs PRO, saison par saison, avec les seuls joueurs que nous avons aujourd'hui.</p><div class="an">{an}</div></header>
<section class="band"><h2>L'équipe PRO, place par place</h2><p>{e(phrase_contrats(joueurs, saison, R, annees))}</p>{leg}<div class="scroll"><table class="pro"><tr><th></th>{tete}</tr>{''.join(lignes)}</table></div><p>{e(phrase_en_trop(annees))}</p></section>
<section class="band"><h2>Postes à renforcer</h2><p>{e(effectif_complet(annees))} Ici, les joueurs dont la note est sous la note visée, et les points qui leur manquent. {e(note_visee(R))}</p>
<div class="scroll"><table class="eq"><tr><th></th>{tete}</tr>{bes}</table></div></section>
<section class="band">{faire}<h2 style="margin-top:28px">Qui acheter pour {S[-1]}</h2><p>Note minimale aujourd'hui, selon l'âge, pour être titulaire PRO en {S[-1]}. Il faut aussi un potentiel max au-dessus de {niv['titulaire']}.</p>
<div><table class="ages">{ages}</table></div></section>
<section class="band"><div class="eqs">{''.join(eqs)}</div></section>
<footer class="band"><p>Calcul du {jour:%d/%m/%Y}. Progression par saison mesurée sur 83 de nos joueurs entre le 25/10 et le 22/12 : {tranches}, 0 ensuite ; jamais au-dessus du potentiel max.
C'est une moyenne : un joueur peut faire 0 comme +7. Les joueurs de 30 ans ou plus sortent à la fin de leur contrat.</p></footer>
</body></html>
"""


EN_BASE = "Effectif lu en base"  # ligne de la fiche écrite depuis la base ; sans elle, la fiche vient d'une liste et doit être refaite


def effectif_base():
    """L'effectif des 4 équipes lu en base ; une note absente reste inconnue (jamais 0) ; un joueur en route compte dans son équipe d'arrivée."""
    s = _module("sql")
    vers = {n: e for n, e in s.executer(Q_EN_ROUTE)[1] if e in EQUIPES}
    vus = {n: str(v) for n, v in s.executer(Q_VU_ROSTER)[1]}
    f = HN / "mouvements-declares.json"
    dits = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    vers.update(declares(dits, vus))
    joueurs = recrues(inter.lire(), dits)
    sous = {n for n, in s.executer(Q_SOUS_CONTRAT)[1]}
    return [{**j, "contrat": j["nom"] in sous} for j in arrivees([{**j, "note": j["note"] or None} for j in joueurs], vers)]


# 30/12 (Hirano, Hrdlička) : seul un joueur sous contrat actif peut monter
Q_SOUS_CONTRAT = """select distinct (p->>'firstname') || ' ' || (p->>'lastname') from (select distinct on (endpoint) body from silver.hn_api
 where route = '/team/:id/roster' and body->>'own' = 'true' order by endpoint, captured_at desc) r, jsonb_array_elements(r.body->'players') p,
 jsonb_array_elements(coalesce(p->'contracts', '[]'::jsonb)) c where (c->>'active')::boolean"""


def en_mouvement(executer):
    """[(nom, équipe d'où il part, équipe d'arrivée)] des joueurs que le jeu montre en route entre deux de nos équipes."""
    niveaux = {n: e for n, e in executer("select name, team_level from silver.hn_players")[1]}
    return [(n, niveaux[n], v) for n, v in executer(Q_EN_ROUTE)[1] if niveaux.get(n) and niveaux[n] != v]


# dernier relevé de chaque joueur (sa page ou un de nos rosters) : l'équipe vers laquelle il est en route, s'il y en a une
Q_EN_ROUTE = """select y.nom, q.niveau from (select distinct on (id) id, nom, vers from (
 select body->>'id' as id, (body->>'firstname') || ' ' || (body->>'lastname') as nom, body->'onTheWayTo'->>'id' as vers, captured_at
 from silver.hn_api where route = '/player/:id' and captured_at > now() - interval '4 days'
 union all select e->>'id', (e->>'firstname') || ' ' || (e->>'lastname'), e->'onTheWayTo'->>'id', captured_at
 from silver.hn_api, jsonb_array_elements(body->'players') e where route = '/team/:id/roster' and body->>'own' = 'true'
 and captured_at > now() - interval '4 days') x order by id, captured_at desc) y
 join (select distinct team_id::text as tid, team_level as niveau from silver.hn_players) q on q.tid = y.vers"""


# dernier relevé d'un de nos rosters où figure chaque joueur (UTC)
Q_VU_ROSTER = """select nom, to_char(max(captured_at) at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI') as vu from (
 select (e->>'firstname') || ' ' || (e->>'lastname') as nom, captured_at from silver.hn_api, jsonb_array_elements(body->'players') e
 where route = '/team/:id/roster' and body->>'own' = 'true' and captured_at > now() - interval '30 days') x group by nom"""


def declares(mouvements, vus):
    """{nom: équipe} des mouvements dits par l'utilisateur ([{nom, equipe, depuis (UTC)}]) ; un roster relevé après la déclaration l'emporte."""
    return {m["nom"]: m["equipe"] for m in mouvements if vus.get(m["nom"], "") < m["depuis"]}


def partis():
    """Noms des joueurs déclarés partis (équipe null dans mouvements-declares.json)."""
    f = HN / "mouvements-declares.json"
    return [m["nom"] for m in (json.loads(f.read_text(encoding="utf-8")) if f.exists() else []) if not m["equipe"]]


def recrues(joueurs, mouvements):
    """31/12 : le joueur reçu dans un échange validé, tant que la base ne le montre pas chez nous (champ « joueur » de la déclaration)."""
    connus = {j["nom"] for j in joueurs}
    return joueurs + [{**m["joueur"], "nom": m["nom"], "equipe": m["equipe"], "recu": True} for m in mouvements if m.get("joueur") and m["nom"] not in connus]


def arrivees(joueurs, vers):
    """Les joueurs, chacun dans son équipe d'arrivée ; vers : {nom: équipe}."""
    return [{**j, "equipe": vers.get(j["nom"], j["equipe"])} for j in joueurs if vers.get(j["nom"], j["equipe"])]  # équipe None : parti


def ecrire(saison, jour, joueurs, remarques=None, base=True, dossier=HN):
    """Écrit la fiche (md) et la page (html) ; rend leurs deux chemins."""
    R = reglages()
    annees = [annee(joueurs, n, R) for n in range(R["saisons"] + 1)]
    md, page = Path(dossier) / "briefs" / f"{jour.isoformat()}-projection-s{saison}.md", Path(dossier) / f"projection-s{saison}.html"
    md.parent.mkdir(parents=True, exist_ok=True)
    pied = f"\n{EN_BASE} le {jour:%d/%m/%Y}.\n" if base else "\n"
    md.write_text(rendre_md(annees, saison, jour, R, joueurs, remarques) + pied, encoding="utf-8", newline="\n")
    page.write_text(rendre_html(annees, saison, jour, R, joueurs, remarques), encoding="utf-8", newline="\n")
    return md, page


def main():
    args = sys.argv[1:]
    saison, remarques = int(args[0]), None
    if "--effectif" in args:
        d = json.loads(Path(args[args.index("--effectif") + 1]).read_text(encoding="utf-8"))
        joueurs, remarques = d["joueurs"], d.get("remarques")
    else:
        joueurs = effectif_base()
    jour = dt.date.today()
    ecrire(saison, jour, joueurs, remarques, base="--effectif" not in args)
    print(f"Fiche : outputs/hockeynation/briefs/{jour.isoformat()}-projection-s{saison}.md")
    print(f"Page : outputs/hockeynation/projection-s{saison}.html")


if __name__ == "__main__":
    main()
