"""Jeux lite : registre, état mesuré en base, nouveaux jeux, calendrier de la semaine, contrôle des fiches.

  python -I pipelines/jeux_lite.py etat                     une ligne par jeu (existant, lite) : captures, règles, Discord, fiche, rythme, prochaine action
  python -I pipelines/jeux_lite.py nouveau <slug> --nom "…" --famille … --domaine d1 [--domaine d2]
  python -I pipelines/jeux_lite.py installer                régénère docs/jeux-lite/installer.md depuis le registre
  python -I pipelines/jeux_lite.py generer                  écrit le script des jeux lite au domaine prouvé qui n'en ont pas, build, installer
  python -I pipelines/jeux_lite.py semaine [--jeu slug] [--semaine AAAA-Wnn]
  python -I pipelines/jeux_lite.py ajouter <slug> --jour mardi --heure 20:00 --quoi "…"   (ligne de data/manual/semaine/AAAA-Wnn.yaml)
  python -I pipelines/jeux_lite.py verifier-fiches [--jeu slug]   sections, sources, D#id en base, aucun pseudo ; sortie = écarts
  python -I pipelines/jeux_lite.py volume <slug> | lire-regles <slug> | lire-discord <slug> --salon "…" [--avant-id N] | auteurs <ids>

Registre : docs/jeux-lite/registre.yaml. L'avancement d'un jeu se mesure par requête (bronze.raw_pages,
bronze.discord_messages), jamais par déclaration. Requêtes l'une après l'autre (transport de pipelines/sql.py).
Tests : test_jeux_lite.py.
"""
import argparse
import re
import sys
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parent.parent
REGISTRE = RACINE / "docs" / "jeux-lite" / "registre.yaml"
FAMILLES = {"football", "basket", "hockey", "autres-sports-equipe", "cricket", "sport-individuel", "equipe-courses"}
NIVEAUX = {"complet", "existant", "lite"}
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
REGLES_SQL = "(manual|help|rules|faq|guide|wiki|regle|handbook)"
SOURCE = re.compile(r"\[(M|D|O)\]")
SLUG = re.compile(r"^[a-z][a-z0-9]{1,30}$")
DOMAINE = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$")


# ---------- registre ----------

def charger(chemin: Path = REGISTRE) -> dict:
    return yaml.safe_load(Path(chemin).read_text(encoding="utf-8"))


def confirme(j: dict) -> bool:
    """Domaine prouvé (URL + titre lu) et au moins un domaine : seul cas où un script est généré."""
    p = j.get("domaine_preuve")
    return isinstance(p, dict) and bool(p.get("url")) and bool(p.get("titre")) and bool(j.get("domaines"))


def valider(reg: dict) -> list:
    """Écarts du registre (liste vide = valide)."""
    ecarts, vus, doms = [], set(), {}
    for j in reg.get("jeux") or []:
        s = j.get("slug", "?")
        if not SLUG.match(str(s)):
            ecarts.append(f"{s} : slug invalide")
        if s in vus:
            ecarts.append(f"{s} : slug en double")
        vus.add(s)
        for champ in ("nom", "famille", "niveau", "domaines", "domaine_preuve", "rythme"):
            if champ not in j:
                ecarts.append(f"{s} : champ {champ} absent")
        if j.get("famille") not in FAMILLES:
            ecarts.append(f"{s} : famille inconnue {j.get('famille')!r}")
        if j.get("niveau") not in NIVEAUX:
            ecarts.append(f"{s} : niveau inconnu {j.get('niveau')!r}")
        p = j.get("domaine_preuve")
        if p == "a_confirmer":
            if j.get("domaines"):
                ecarts.append(f"{s} : domaine a_confirmer mais domaines renseignés")
        elif not confirme(j):
            ecarts.append(f"{s} : domaine_preuve sans url/titre ou sans domaine")
        for d in j.get("domaines") or []:
            if not DOMAINE.match(str(d)):
                ecarts.append(f"{s} : domaine invalide {d!r}")
            if d in doms:
                ecarts.append(f"{s} : domaine {d} en double avec {doms[d]}")
            doms[d] = s
        for t in j.get("rythme") or []:
            if not isinstance(t, dict) or t.get("jour") not in JOURS + ["tous"] or not re.match(r"^\d{2}:\d{2}$", str(t.get("heure", ""))) \
                    or not t.get("quoi"):
                ecarts.append(f"{s} : tâche de rythme invalide {t!r}")
    return ecarts


def jeux_etat(reg: dict) -> list:
    return [j for j in reg["jeux"] if j["niveau"] in ("existant", "lite")]


# ---------- état ----------

def prochaine_action(j: dict, e: dict) -> str:
    """e : captures, regles, discord, fiche (bool), rythme (nombre de tâches). Ordre fixé par le plan du 10/12."""
    s = j["slug"]
    if not confirme(j):
        return "donne l'adresse du jeu"
    if e["captures"] == 0:
        return "installe le userscript (docs/jeux-lite/installer.md), configure-le, ouvre 3 pages du jeu"
    if e["regles"] == 0:
        return "ouvre le manuel, la FAQ, le guide"
    if e["discord"] == 0:
        return f"exporte le Discord en .txt dans data/discord/{s}/ puis python pipelines/import_discord.py {s}"
    if not e["fiche"] and (e["discord"] >= 200 or e["regles"] >= 3):
        return f"dis à Claude : fiche {s}"
    if e["rythme"] == 0:
        return "dis-moi ce qu'il y a à faire cette semaine"
    return "montre ta compo ou dis cette semaine"


def fiche(slug: str, racine: Path = RACINE) -> tuple:
    """(présente, nombre de lignes sourcées [M]/[D]/[O]) de docs/fiches/<slug>/resume.md."""
    f = racine / "docs" / "fiches" / slug / "resume.md"
    if not f.is_file():
        return False, 0
    return True, sum(1 for l in f.read_text(encoding="utf-8").splitlines() if SOURCE.search(l))


def lire_base() -> tuple:
    """Deux requêtes, l'une après l'autre. captures {game: (n, dernière date, pages de règles)} ;
    discord {game: (n, du, au, salons)} ; game en minuscules."""
    import sql  # noqa: PLC0415 (pipelines/sql.py, transport HTTPS en session cloud)
    _, lignes = sql.executer(
        "select lower(game) as g, count(*) as n, max(captured_at)::date::text as d, "
        f"count(*) filter (where page_type ~* '{REGLES_SQL}') as r from bronze.raw_pages group by 1")
    captures = {g: (int(n), d, int(r)) for g, n, d, r in lignes}
    _, lignes = sql.executer(
        "select lower(game) as g, count(*) as n, min(posted_at)::date::text as du, max(posted_at)::date::text as au, "
        "count(distinct channel) as s from bronze.discord_messages group by 1")
    discord = {g: (int(n), du, au, int(s)) for g, n, du, au, s in lignes}
    return captures, discord


def lignes_etat(reg: dict, captures: dict, discord: dict, racine: Path = RACINE) -> tuple:
    """(lignes, hors_registre) ; hors_registre = {game: (captures, discord)} des valeurs de la base absentes du registre."""
    captures = {k.lower(): v for k, v in captures.items()}
    discord = {k.lower(): v for k, v in discord.items()}
    lignes = []
    for j in jeux_etat(reg):
        s = j["slug"]
        n, der, r = captures.get(s, (0, None, 0))
        dn, du, au, sal = discord.get(s, (0, None, None, 0))
        present, sourcees = fiche(s, racine)
        e = {"slug": s, "niveau": j["niveau"], "domaine": ", ".join(j["domaines"]) or "a_confirmer", "captures": n, "derniere": der,
             "regles": r, "discord": dn, "du": du, "au": au, "salons": sal, "fiche": present, "sourcees": sourcees,
             "rythme": len(j.get("rythme") or [])}
        e["action"] = prochaine_action(j, e)
        lignes.append(e)
    connus = {j["slug"] for j in reg["jeux"]}
    hors = {g: (captures.get(g, (0,))[0], discord.get(g, (0,))[0]) for g in set(captures) | set(discord) if g not in connus}
    return lignes, hors


def tableau_etat(lignes: list, hors: dict) -> str:
    t = ["| jeu | niveau | domaine | captures (dernière) | pages de règles | Discord (du → au, salons) | fiche (lignes sourcées) | rythme | prochaine action |",
         "|---|---|---|---|---|---|---|---|---|"]
    for e in lignes:
        cap = f"{e['captures']} ({e['derniere']})" if e["captures"] else "0"
        dis = f"{e['discord']} ({e['du']} → {e['au']}, {e['salons']} salons)" if e["discord"] else "0"
        fi = f"oui ({e['sourcees']})" if e["fiche"] else "non"
        t.append(f"| {e['slug']} | {e['niveau']} | {e['domaine']} | {cap} | {e['regles']} | {dis} | {fi} | {e['rythme']} | {e['action']} |")
    t.append("")
    t.append("Valeurs de game en base absentes du registre : " + (
        "; ".join(f"{g} (captures {c}, Discord {d})" for g, (c, d) in sorted(hors.items())) if hors else "aucune"))
    return "\n".join(t)


# ---------- userscripts ----------

JEUX_JS = RACINE / "userscripts" / "jeux"
INSTALLER = RACINE / "docs" / "jeux-lite" / "installer.md"
RAW = "https://raw.githubusercontent.com/RoJo69100/assistant-jeux/main/userscripts/{slug}.user.js"
PALETTE = ["#1971c2", "#c2255c", "#5f3dc4", "#0c8599", "#e67700", "#862e9c", "#d6336c", "#1864ab", "#a61e4d", "#087f5b",
           "#364fc7", "#9c36b5", "#c92a2a", "#0b7285", "#5c940d", "#495057", "#f08c00", "#3b5bdb", "#6741d9", "#2f9e44",
           "#e03131", "#1098ad", "#74b816", "#f76707", "#ae3ec9", "#4263eb", "#37b24d", "#d9480f", "#1c7ed6", "#9775fa"]

GABARIT = """// ==UserScript==
// @name         {nom} → Supabase (export bronze)
// @namespace    assistant-jeux
// @version      1.0.0
// @description  Capture passive de la page ouverte ({nom}) et envoi dans bronze.raw_pages (file persistante, envoi automatique). Aucune requête supplémentaire vers {domaine}.
{matchs}// @run-at       document-start
// @grant        unsafeWindow
// @grant        GM_xmlhttpRequest
// @grant        GM_getValue
// @grant        GM_setValue
// @grant        GM_deleteValue
// @grant        GM_listValues
// @grant        GM_registerMenuCommand
// @connect      supabase.co
// ==/UserScript==

// Jeu lite généré par pipelines/jeux_lite.py nouveau (gabarit tiré de sixzeroleague.js) : routes inconnues, tout est générique.
const REGLES_JEU = /(manual|handbook|guide|faq|help|wiki|rules|regles|règles|tutorial)/i;
const JEU = {{
  game: '{slug}',
  short: '{short}',
  color: '{couleur}',
  secretKeys: /^(access_?token|refresh_?token|provider_?token|provider_?refresh_?token|id_?token|token|jwt|password|passwd|pwd|api_?key|secret|client_?secret|e-?mail|session_?id|csrf.*)$/i,
  skipUrl: /\\/auth\\/v1\\/|\\/auth\\/(refresh|token|login|logout|signin|signup)\\b|\\/login\\b|\\/logout\\b|\\/_next\\/|\\/__nextjs|analytics|sentry|posthog|vercel-insights|google|doubleclick|facebook|hotjar|cloudflare|cdn-cgi/i,
  // Données = page affichée (texte, tables en lignes) ; le HTML n'est gardé que pour les pages de règles,
  // reconnues dans le chemin ET les paramètres (?page=help&subpage=rules) : le noyau ne passe que le chemin à test().
  dom: {{
    auto: true,
    tables: 'rows',
    html: Object.assign(new RegExp(REGLES_JEU.source, 'i'), {{
      test() {{
        const u = (location.pathname || '') + (location.search || '');
        try {{ return REGLES_JEU.test(decodeURIComponent(u)); }} catch (e) {{ return REGLES_JEU.test(u); }}
      }},
    }}),
  }},
  // Type générique tiré du chemin (identifiants remplacés par « id ») et des paramètres page, view, tab, subpage.
  pageType(href, origin) {{
    const u = new URL(href, origin);
    const parts = u.pathname.split('/').filter(Boolean)
      .map((x) => (/^\\d+$|^[0-9a-f-]{{8,}}$/i.test(x) ? 'id' : x.toLowerCase().replace(/\\.(php|aspx?|html?)$/, '')));
    const base = parts.length ? parts.slice(0, 3).join('_') : 'home';
    const q = ['page', 'view', 'tab', 'subpage'].map((k) => u.searchParams.get(k)).filter(Boolean).join('_');
    return (q ? `${{base}}_${{q}}` : base).slice(0, 80);
  }},
}};
"""


def gabarit_js(slug: str, nom: str, domaines: list, short: str, couleur: str) -> str:
    matchs = "".join(f"// @match        *://{d}/*\n// @match        *://*.{d}/*\n" for d in domaines)
    return GABARIT.format(slug=slug, nom=nom, domaine=domaines[0], matchs=matchs, short=short, couleur=couleur)


def marque(fichier: Path) -> tuple:
    """(short, color) d'un userscripts/jeux/<jeu>.js."""
    t = Path(fichier).read_text(encoding="utf-8")
    s, c = re.search(r"short: '([^']*)'", t), re.search(r"color: '([^']*)'", t)
    return (s.group(1) if s else None, c.group(1).lower() if c else None)


def choisir_marque(slug: str, nom: str, pris: set) -> tuple:
    shorts, couleurs = {s for s, _ in pris}, {c for _, c in pris}
    mots = [m for m in re.findall(r"[A-Za-z0-9]+", nom) if m[0].isupper() or m[0].isdigit()]
    candidats = ([(mots[0][0] + mots[1][0]).upper()] if len(mots) >= 2 else []) + [slug[:2].upper()] \
        + [(slug[0] + c).upper() for c in slug[2:]] + [(slug[0] + c).upper() for c in "abcdefghijklmnopqrstuvwxyz0123456789"]
    short = next(c for c in candidats if c not in shorts)
    couleur = next((c for c in PALETTE if c not in couleurs), None)
    if couleur is None:
        raise ValueError("palette épuisée : ajouter des couleurs à PALETTE")
    return short, couleur


def nouveau(slug: str, nom: str, famille: str, domaines: list, registre: Path = REGISTRE, jeux_dir: Path = JEUX_JS,
            preuve_url: str = None, preuve_titre: str = None) -> dict:
    """Ajoute le jeu au registre (texte ajouté en fin de fichier : commentaires gardés) et écrit jeux_dir/<slug>.js."""
    from datetime import date  # noqa: PLC0415
    reg = charger(registre)
    domaines = [d.lower().strip().removeprefix("https://").removeprefix("http://").removeprefix("www.").strip("/") for d in domaines]
    if not SLUG.match(slug):
        raise ValueError(f"slug invalide : {slug!r} (minuscules et chiffres)")
    if slug in {j["slug"] for j in reg["jeux"]}:
        raise ValueError(f"{slug} : déjà dans le registre")
    if famille not in FAMILLES:
        raise ValueError(f"famille inconnue {famille!r} : {sorted(FAMILLES)}")
    pris_d = {d: j["slug"] for j in reg["jeux"] for d in j["domaines"]}
    for d in domaines:
        if not DOMAINE.match(d):
            raise ValueError(f"domaine invalide : {d!r}")
        if d in pris_d:
            raise ValueError(f"domaine {d} déjà pris par {pris_d[d]}")
    if not domaines:
        raise ValueError("au moins un --domaine")
    pris = {marque(f) for f in Path(jeux_dir).glob("*.js")}
    short, couleur = choisir_marque(slug, nom, pris)
    entree = {"slug": slug, "nom": nom, "famille": famille, "niveau": "lite", "domaines": domaines,
              "domaine_preuve": {"url": preuve_url or f"https://{domaines[0]}/",
                                 "titre": preuve_titre or "domaine donné par l'utilisateur (titre non lu)",
                                 "lu_le": date.today().isoformat()},
              "rythme": [], "pages_regles": []}
    if valider({"jeux": reg["jeux"] + [entree]}):
        raise ValueError("; ".join(valider({"jeux": reg["jeux"] + [entree]})))
    texte = Path(registre).read_text(encoding="utf-8").rstrip("\n") + "\n"
    texte += yaml.safe_dump([entree], allow_unicode=True, sort_keys=False, default_flow_style=None, width=200)
    Path(registre).write_text(texte, encoding="utf-8")
    (Path(jeux_dir) / f"{slug}.js").write_text(gabarit_js(slug, nom, domaines, short, couleur), encoding="utf-8")
    return dict(entree, short=short, couleur=couleur)


def generer_manquants(reg: dict, jeux_dir: Path = JEUX_JS) -> list:
    """Écrit jeux_dir/<slug>.js pour chaque jeu lite au domaine prouvé qui n'en a pas (cas d'un domaine confirmé après coup)."""
    faits = []
    for j in reg["jeux"]:
        f = Path(jeux_dir) / f"{j['slug']}.js"
        if j["niveau"] != "lite" or not confirme(j) or f.exists():
            continue
        short, couleur = choisir_marque(j["slug"], j["nom"], {marque(x) for x in Path(jeux_dir).glob("*.js")})
        f.write_text(gabarit_js(j["slug"], j["nom"], j["domaines"], short, couleur), encoding="utf-8")
        faits.append(j["slug"])
    return faits


def texte_installer(reg: dict) -> str:
    lites = [j for j in reg["jeux"] if j["niveau"] == "lite"]
    t = ["# Installer le userscript d'un jeu lite",
         "",
         "Généré par `python -I pipelines/jeux_lite.py installer` depuis `docs/jeux-lite/registre.yaml` : ne pas modifier à la main.",
         "",
         "1. Clique sur le lien du jeu : Tampermonkey ouvre la page d'installation.",
         "2. Clique « Installer ».",
         "3. Sur une page du jeu, menu Tampermonkey → « Configurer Supabase » : les mêmes 3 valeurs que pour BasketVibe.",
         "4. Ouvre 3 pages du jeu : le bouton du script (en bas de page) doit montrer la file qui grossit puis se vide à l'envoi.",
         "",
         "Puis, une fois, script actif : ouvre chaque page de règles listée (le HTML des pages manuel, FAQ, guide, aide, règles est gardé).",
         "Vérifie avec `python -I pipelines/jeux_lite.py etat` (colonnes captures et pages de règles).",
         "",
         "| jeu | script | pages de règles à ouvrir une fois |",
         "|---|---|---|"]
    for j in lites:
        if not confirme(j):
            t.append(f"| {j['nom']} | adresse à confirmer : aucun script | — |")
            continue
        regles = " · ".join(f"<{u}>" for u in j.get("pages_regles") or []) or \
            "non trouvées sur l'accueil : ouvre « Help », « Rules », « FAQ » ou « Manual » du menu du jeu"
        t.append(f"| {j['nom']} | [{j['slug']}.user.js]({RAW.format(slug=j['slug'])}) | {regles} |")
    return "\n".join(t) + "\n"


def lancer_build() -> int:
    import subprocess  # noqa: PLC0415
    r = subprocess.run([sys.executable, "-I", str(RACINE / "pipelines" / "build_userscripts.py")], capture_output=True, text=True)
    print((r.stdout + r.stderr).strip())
    return r.returncode


# ---------- calendrier de la semaine ----------

SEMAINES = RACINE / "data" / "manual" / "semaine"


def semaine_de(d) -> str:
    a, s, _ = d.isocalendar()
    return f"{a}-W{s:02d}"


def lundi_de(semaine: str):
    from datetime import date  # noqa: PLC0415
    m = re.fullmatch(r"(\d{4})-W(\d{2})", semaine)
    if not m:
        raise ValueError(f"semaine invalide : {semaine!r} (AAAA-Wnn)")
    return date.fromisocalendar(int(m.group(1)), int(m.group(2)), 1)


def lire_semaine(fichier: Path) -> list:
    """Lignes {jeu, jour, heure, quoi, fait} de data/manual/semaine/AAAA-Wnn.yaml (liste vide si absent)."""
    f = Path(fichier)
    if not f.is_file():
        return []
    d = yaml.safe_load(f.read_text(encoding="utf-8")) or []
    return d.get("lignes", []) if isinstance(d, dict) else d


def ajouter_tache(fichier: Path, jeu: str, jour: str, heure: str, quoi: str, fait: bool = False) -> None:
    """Ajoute une ligne au fichier de la semaine (jour = lundi…dimanche ou AAAA-MM-JJ, heure HH:MM de Paris)."""
    if jour not in JOURS and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", jour):
        raise ValueError(f"jour invalide : {jour!r} (lundi…dimanche ou AAAA-MM-JJ)")
    if not re.fullmatch(r"\d{2}:\d{2}", heure):
        raise ValueError(f"heure invalide : {heure!r} (HH:MM)")
    lignes = lire_semaine(fichier) + [{"jeu": jeu, "jour": jour, "heure": heure, "quoi": quoi, "fait": fait}]
    Path(fichier).parent.mkdir(parents=True, exist_ok=True)
    Path(fichier).write_text(yaml.safe_dump(lignes, allow_unicode=True, sort_keys=False, width=200), encoding="utf-8")


def calendrier(reg: dict, manuelles: list, lundi, jeu: str = None, aujourdhui=None) -> str:
    """Lundi → dimanche en heure de Paris : rythme du registre (jour nommé ou « tous ») + lignes manuelles de la semaine."""
    from datetime import date, timedelta  # noqa: PLC0415
    jours = [lundi + timedelta(days=i) for i in range(7)]
    par_jour = {d: [] for d in jours}
    connus = {j["slug"]: j for j in reg["jeux"]}
    inconnus = set()
    for j in reg["jeux"]:
        if jeu and j["slug"] != jeu:
            continue
        for t in j.get("rythme") or []:
            for d in jours:
                dans = str(t.get("du") or "0000") <= d.isoformat() <= str(t.get("au") or "9999")  # saison : dates bornes
                if dans and (t["jour"] == "tous" or t["jour"] == JOURS[d.weekday()]):
                    src = f" (rythme : {t['source']})" if t.get("source") else " (rythme)"
                    par_jour[d].append((str(t["heure"]), f"{j['slug']}  {t['quoi']}{src}"))
    for l in manuelles:
        if jeu and l.get("jeu") != jeu:
            continue
        if l.get("jeu") not in connus:
            inconnus.add(str(l.get("jeu")))
        j = str(l.get("jour", ""))
        if j in JOURS:
            d = jours[JOURS.index(j)]
        else:
            try:
                d = date.fromisoformat(j)
            except ValueError:
                inconnus.add(f"{l.get('jeu')} (jour {j!r})")
                continue
            if d not in par_jour:
                continue
        par_jour[d].append((str(l.get("heure", "--:--")), f"{l.get('jeu')}  {l.get('quoi')}  {'✓ fait' if l.get('fait') else '☐'}"))
    t = [f"Semaine {semaine_de(lundi)} (lundi {jours[0]:%d/%m} → dimanche {jours[-1]:%d/%m}), heure de Paris"
         + (f", jeu {jeu}" if jeu else "")]
    for d in jours:
        t.append(f"{JOURS[d.weekday()]} {d:%d/%m}" + ("  ← aujourd'hui" if d == aujourdhui else ""))
        lignes = sorted(par_jour[d])
        t += [f"  {h}  {txt}" for h, txt in lignes] or ["  — rien"]
    if inconnus:
        t.append("jeu absent du registre : " + ", ".join(sorted(inconnus)))
    return "\n".join(t)


# ---------- fiches express ----------

SECTIONS_FICHE = ["1. Comment le jeu marche", "2. Caractéristiques qui comptent", "3. Conseils des joueurs", "4. À faire",
                  "5. À ne pas faire", "6. À améliorer en priorité", "7. Tactiques ou compositions à essayer",
                  "8. Rythme de la semaine", "9. Inconnu / à vérifier"]
TAG = re.compile(r"\[(M|D|O|\?)\]")
COMMENTAIRE = re.compile(r"<!--.*?-->", re.S)
ID_D = re.compile(r"\bD#(\d+)")


def _sans_commentaires(texte: str) -> str:
    return COMMENTAIRE.sub("", texte)


def ids_cites(texte: str) -> set:
    return {int(x) for x in ID_D.findall(_sans_commentaires(texte))}


def sections(texte: str) -> dict:
    """{titre: [lignes non vides]} des sections « ## … » (commentaires HTML retirés)."""
    res, cour = {}, None
    for l in _sans_commentaires(texte).splitlines():
        if l.startswith("## "):
            cour = l[3:].strip()
            res[cour] = []
        elif cour is not None and l.strip() and not l.lstrip().startswith("#") and not re.fullmatch(r"\|?[-| :]+\|?", l.strip()):
            res[cour].append(l.strip())
    return res


def ecarts_fiche(texte: str, messages) -> list:
    """Écarts d'une fiche express au gabarit. messages = {id: auteur} des D#id cités lus en base, ou None (pas de contrôle en base)."""
    ecarts, secs = [], sections(texte)
    for s in SECTIONS_FICHE:
        if s not in secs:
            ecarts.append(f"section absente : {s}")
    for titre, lignes in secs.items():
        if titre not in SECTIONS_FICHE:
            continue
        n = titre.split(".")[0]
        if n == "1" and len(lignes) > 10:
            ecarts.append(f"§1 : {len(lignes)} lignes, 10 lignes au plus")
        for l in lignes:
            tags = list(TAG.finditer(l))
            court = l[:70]
            if not tags:
                ecarts.append(f"§{n} sans source : {court}")
                continue
            tag, suite = tags[-1].group(1), l[tags[-1].end():]
            if tag == "?" and n != "9":
                ecarts.append(f"§{n} : [?] seulement en §9 : {court}")
            if tag == "M" and not re.search(r"https?://\S+", suite):
                ecarts.append(f"§{n} : [M] sans URL : {court}")
            if tag == "O" and not suite.strip():
                ecarts.append(f"§{n} : [O] sans page_id ni requête : {court}")
            if tag == "D":
                if not ID_D.search(suite):
                    ecarts.append(f"§{n} : [D] sans D#id : {court}")
                if not re.search(r"(?<![D\w])#[^\s,]+", suite):
                    ecarts.append(f"§{n} : [D] sans salon : {court}")
                if not re.search(r"\d{4}-\d{2}-\d{2}", suite):
                    ecarts.append(f"§{n} : [D] sans date : {court}")
                if not re.search(r"dit par \d+ joueurs?\b", suite):
                    ecarts.append(f"§{n} : [D] sans « dit par N joueurs » : {court}")
                if n == "1":
                    ecarts.append(f"§1 : règle tirée d'un avis ([D]), seules [M] et [O] : {court}")
                if n == "2" and "avis" not in l.lower():
                    ecarts.append(f"§2 : un avis de joueur [D] doit dire « avis » : {court}")
    if messages is not None:
        for i in sorted(ids_cites(texte)):
            if i not in messages:
                ecarts.append(f"D#{i} absent de bronze.discord_messages")
        corps = _sans_commentaires(texte)
        for a in sorted({str(a) for a in messages.values() if a and len(str(a).strip()) >= 3}):
            if re.search(rf"(?<!\w){re.escape(a.strip())}(?!\w)", corps, re.I):
                ecarts.append("pseudo Discord d'un auteur cité présent dans la fiche (dépôt public)")
    return ecarts


def _liste_ids(ids) -> str:
    return ",".join(str(int(i)) for i in ids)


def messages_en_base(ids) -> dict:
    """{id: auteur} des messages cités (une requête) ; l'auteur ne sert qu'au contrôle, jamais affiché."""
    if not ids:
        return {}
    import sql  # noqa: PLC0415
    _, lignes = sql.executer(f"select id, author from bronze.discord_messages where id in ({_liste_ids(ids)})")
    return {int(i): a for i, a in lignes}


def verifier_fiches(reg: dict, jeu: str = None, racine: Path = RACINE) -> list:
    """Écarts « <slug> : … » des fiches docs/fiches/<slug>/resume.md des jeux lite (ou du jeu demandé)."""
    res = []
    for j in reg["jeux"]:
        if (jeu and j["slug"] != jeu) or (not jeu and j["niveau"] != "lite"):
            continue
        f = racine / "docs" / "fiches" / j["slug"] / "resume.md"
        if not f.is_file():
            if jeu:
                res.append(f"{j['slug']} : pas de fiche")
            continue
        texte = f.read_text(encoding="utf-8")
        res += [f"{j['slug']} : {e}" for e in ecarts_fiche(texte, messages_en_base(ids_cites(texte)))]
    return res


def _jeu_sql(slug: str) -> str:
    if not SLUG.match(slug):
        raise ValueError(f"slug invalide : {slug!r}")
    return f"lower(game) = '{slug}'"


def volume(slug: str) -> str:
    """Messages et auteurs par salon, puis pages de règles : deux requêtes l'une après l'autre."""
    import sql  # noqa: PLC0415
    _, salons = sql.executer(
        "select coalesce(channel, '(sans salon)') as salon, count(*) as n, count(distinct author) as auteurs, "
        "min(posted_at)::date::text as du, max(posted_at)::date::text as au from bronze.discord_messages "
        f"where {_jeu_sql(slug)} group by 1 order by 2 desc")
    _, pages = sql.executer(
        "select id, page_type, page_url, captured_at::date::text as le from bronze.raw_pages "
        f"where {_jeu_sql(slug)} and page_type ~* '{REGLES_SQL}' order by captured_at desc limit 100")
    t = [f"{slug} : {sum(int(s[1]) for s in salons)} messages Discord, {len(salons)} salons, {len(pages)} pages de règles", "",
         "| salon | messages | auteurs | du | au |", "|---|---|---|---|---|"]
    t += [f"| {s} | {n} | {a} | {du} | {au} |" for s, n, a, du, au in salons]
    t += ["", "| page_id | page_type | url | capturée le |", "|---|---|---|---|"]
    t += [f"| {i} | {pt} | {u} | {le} |" for i, pt, u, le in pages]
    return "\n".join(t)


def lire_regles(slug: str, limite: int = 10, max_car: int = 6000) -> str:
    """Texte des dernières pages de règles distinctes (une requête pour la liste, puis une par page)."""
    import sql  # noqa: PLC0415
    _, pages = sql.executer(
        "select distinct on (page_url) id, page_type, page_url from bronze.raw_pages "
        f"where {_jeu_sql(slug)} and page_type ~* '{REGLES_SQL}' order by page_url, captured_at desc")
    t = []
    for i, pt, u in pages[:limite]:
        _, v = sql.executer(f"select bronze.payload_at({int(i)}, array['text']::text[]) as valeur")
        texte = str(v[0][0] or "") if v else ""
        t += [f"=== page_id {i} | {pt} | [M] {u}", texte[:max_car] + (" […]" if len(texte) > max_car else ""), ""]
    return "\n".join(t) or f"{slug} : aucune page de règles en base"


def lire_discord(slug: str, salon: str, avant_id: int = None, limite: int = 200) -> str:
    """Un lot de messages d'un salon, du plus récent au plus ancien ; jamais l'auteur."""
    import sql  # noqa: PLC0415
    limite = max(1, min(int(limite), 300))
    filtre = f" and id < {int(avant_id)}" if avant_id else ""
    _, lignes = sql.executer(
        "select id, posted_at::date::text as le, payload->>'content' as texte from bronze.discord_messages "
        f"where {_jeu_sql(slug)} and channel = {sql.litteral(salon)}{filtre} order by id desc limit {limite}")
    t = [f"D#{i} | {salon} | {le} | {(x or '').strip()}" for i, le, x in lignes]
    if lignes:
        t.append(f"-- {len(lignes)} messages ; lot suivant : --avant-id {lignes[-1][0]}")
    return "\n".join(t) or "aucun message"


def auteurs(ids) -> int:
    import sql  # noqa: PLC0415
    _, l = sql.executer(f"select count(distinct author) as n from bronze.discord_messages where id in ({_liste_ids(ids)})")
    return int(l[0][0]) if l else 0


# ---------- ligne de commande ----------

def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sous = p.add_subparsers(dest="cmd", required=True)
    sous.add_parser("etat")
    n = sous.add_parser("nouveau")
    n.add_argument("slug")
    n.add_argument("--nom", required=True)
    n.add_argument("--famille", required=True, choices=sorted(FAMILLES))
    n.add_argument("--domaine", action="append", required=True)
    n.add_argument("--preuve-url")
    n.add_argument("--preuve-titre")
    sous.add_parser("installer")
    sous.add_parser("generer")
    s = sous.add_parser("semaine")
    s.add_argument("--jeu")
    s.add_argument("--semaine", help="AAAA-Wnn (défaut : semaine en cours, heure de Paris)")
    t = sous.add_parser("ajouter", help="ajoute une ligne à data/manual/semaine/AAAA-Wnn.yaml")
    t.add_argument("jeu")
    t.add_argument("--jour", required=True, help="lundi…dimanche ou AAAA-MM-JJ")
    t.add_argument("--heure", required=True, help="HH:MM, heure de Paris")
    t.add_argument("--quoi", required=True)
    t.add_argument("--semaine", help="AAAA-Wnn (défaut : semaine de la date, sinon semaine en cours)")
    v = sous.add_parser("verifier-fiches")
    v.add_argument("--jeu")
    sous.add_parser("volume").add_argument("slug")
    r = sous.add_parser("lire-regles")
    r.add_argument("slug")
    r.add_argument("--limite", type=int, default=10)
    d = sous.add_parser("lire-discord")
    d.add_argument("slug")
    d.add_argument("--salon", required=True)
    d.add_argument("--avant-id", type=int)
    d.add_argument("--limite", type=int, default=200)
    sous.add_parser("auteurs").add_argument("ids", help="D#id séparés par des virgules")
    a = p.parse_args(argv)
    reg = charger()
    ecarts = valider(reg)
    if ecarts:
        print("Registre invalide :\n" + "\n".join(ecarts))
        return 1
    if a.cmd == "etat":
        captures, discord = lire_base()
        print(tableau_etat(*lignes_etat(reg, captures, discord)))
    elif a.cmd == "nouveau":
        try:
            e = nouveau(a.slug, a.nom, a.famille, a.domaine, preuve_url=a.preuve_url, preuve_titre=a.preuve_titre)
        except ValueError as err:
            print(f"Refusé : {err}")
            return 1
        print(f"registre : {a.slug} ajouté ({', '.join(e['domaines'])}, short {e['short']}, couleur {e['couleur']})")
        print(f"écrit userscripts/jeux/{a.slug}.js")
        code = lancer_build()
        INSTALLER.write_text(texte_installer(charger()), encoding="utf-8")
        print("écrit docs/jeux-lite/installer.md")
        print("Prochaines actions :")
        print(f"  1. installe {RAW.format(slug=a.slug)} (docs/jeux-lite/installer.md), configure-le, ouvre 3 pages du jeu")
        print("  2. ouvre le manuel, la FAQ, le guide du jeu, script actif")
        print(f"  3. exporte le Discord en .txt dans data/discord/{a.slug}/ puis python pipelines/import_discord.py {a.slug}")
        print("  4. python -I pipelines/jeux_lite.py etat")
        return code
    elif a.cmd == "installer":
        INSTALLER.write_text(texte_installer(reg), encoding="utf-8")
        print(f"écrit {INSTALLER.relative_to(RACINE)}")
    elif a.cmd in ("semaine", "ajouter"):
        from datetime import date  # noqa: PLC0415
        import heure_paris  # noqa: PLC0415
        auj = heure_paris.paris().date()
        if a.cmd == "ajouter":
            if a.jeu not in {j["slug"] for j in reg["jeux"]}:
                print(f"Refusé : {a.jeu} absent du registre")
                return 1
            sem = a.semaine or (semaine_de(date.fromisoformat(a.jour)) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", a.jour) else semaine_de(auj))
            try:
                ajouter_tache(SEMAINES / f"{sem}.yaml", a.jeu, a.jour, a.heure, a.quoi)
            except ValueError as err:
                print(f"Refusé : {err}")
                return 1
            print(f"ajouté à data/manual/semaine/{sem}.yaml")
        else:
            sem = a.semaine or semaine_de(auj)
        print(calendrier(reg, lire_semaine(SEMAINES / f"{sem}.yaml"), lundi_de(sem), jeu=getattr(a, "jeu", None) if a.cmd == "semaine" else None,
                         aujourdhui=auj))
    elif a.cmd == "verifier-fiches":
        ecarts = verifier_fiches(reg, a.jeu)
        print("\n".join(ecarts) if ecarts else "aucun écart")
        return 1 if ecarts else 0
    elif a.cmd in ("volume", "lire-regles", "lire-discord") and a.slug not in {j["slug"] for j in reg["jeux"]}:
        print(f"Refusé : {a.slug} absent du registre")
        return 1
    elif a.cmd == "volume":
        print(volume(a.slug))
    elif a.cmd == "lire-regles":
        print(lire_regles(a.slug, a.limite))
    elif a.cmd == "lire-discord":
        print(lire_discord(a.slug, a.salon, a.avant_id, a.limite))
    elif a.cmd == "auteurs":
        ids = [int(x) for x in re.findall(r"\d+", a.ids)]
        print(f"{auteurs(ids)} auteurs distincts pour {len(ids)} messages")
    elif a.cmd == "generer":
        faits = generer_manquants(reg)
        print(f"scripts écrits : {', '.join(faits) or 'aucun'}")
        code = lancer_build()
        INSTALLER.write_text(texte_installer(reg), encoding="utf-8")
        print(f"écrit {INSTALLER.relative_to(RACINE)}")
        return code
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.exit(main())
