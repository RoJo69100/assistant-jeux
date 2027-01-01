"""FMP — « que faire » : le plan du jour des deux clubs, à la forme commune de tous les jeux (31/12).

Les actions viennent de la fiche (tableaux « À faire », refaite à chaque passage) ; une action déclarée faite au registre
outputs/fmp/fait-<jour>.md ne revient pas. Résultats : page Accueil du club. Calendrier : registre des jeux et semaine saisie.

  python -I pipelines/aujourdhui_fmp.py              le plan (écrit outputs/fmp/que-faire-AAAA-MM-JJ.md)
  python -I pipelines/aujourdhui_fmp.py --exports    la liste des pages à ouvrir seule
"""
import argparse
import datetime as dt
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aujourdhui as auj  # noqa: E402
import fiche_fmp_club as club  # noqa: E402
import forme_commune  # noqa: E402
import plan_commun as pc  # noqa: E402

BASE = Path(__file__).resolve().parent.parent / "outputs" / "fmp"
BEN_AHMED = ("Ben Ahmed", "Donkey", "Filly")
EQUIPES = {"Chomelix": ("chomelix", "cows", "calf"), "Ben Ahmed": ("ben ahmed", "donkey", "filly")}  # mots du registre
# mot de l'action → mots d'une ligne de registre qui la dit faite ; le premier qui correspond l'emporte
DECLARE = (("kiné", ("kiné", "kine")), ("scouts du jour", ("scout",)), ("à régler", ("entraînement", "entrainement")),
           ("dans les 17", ("composition", "compo", "joueurs")), ("réglages ou remplacements", ("tactique", "compo")))
MOIS = {m: k for k, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}
ACCUEIL_PERIME_H = 48
# 01/01 : « les décisions pour transfert on en parle dimanche ou lundi »
TRANSFERTS_EN_PAUSE = (dt.date(2027, 1, 1), dt.date(2027, 1, 3))


def lignes_fiche(texte: str) -> list:
    """[(club, priorité, catégorie, action)] des tableaux « À faire » de la fiche."""
    out, nom, dans = [], "", False
    for ligne in texte.splitlines():
        if m := re.match(r"# FMP (.+?) — ", ligne):
            nom, dans = m[1], False
        elif ligne.startswith("## "):
            dans = ligne.strip() == "## À faire"
        elif dans and (m := re.match(r"\| (🟥[^|]*|🟧[^|]*|🟩[^|]*)\| ([^|]+) \| (.+) \|$", ligne)):
            out.append((nom, m[1].strip(), m[2].strip(), m[3].strip()))
    return out


def resultats(texte: str, jour: dt.date):
    """Dernier match officiel de la page Accueil, vu de notre côté ; D = domicile (notre score d'abord), E = extérieur."""
    t = [x.strip() for x in str(texte or "").splitlines() if x.strip()]
    matchs = []
    for k in range(len(t) - 5):
        adv, compet, lieu, date, _, score = t[k:k + 6]
        d, s = re.fullmatch(r"([A-Z][a-z]{2}) (\d{1,2})", date), re.fullmatch(r"(\d+)-(\d+)", score)
        if lieu in ("D", "E") and d and s and d[1].lower() in MOIS:
            mois = MOIS[d[1].lower()]
            quand = dt.date(jour.year - (mois > jour.month), mois, int(d[2]))
            nous, eux = (int(s[1]), int(s[2])) if lieu == "D" else (int(s[2]), int(s[1]))
            issue = "victoire" if nous > eux else "défaite" if nous < eux else "nul"
            matchs.append((quand, f"{issue} {nous}-{eux} contre {adv} le {quand:%d/%m} ({compet})"))
    return max(matchs)[1] if matchs else None


def _bloc_resultats(texte: str) -> str:
    return str(texte).split("Les 5 derniers Matchs Officiels")[-1].split("Infrastructures")[0].strip()


def accueils_surs(pages: dict) -> dict:
    """{équipe: [(heure, texte)]} → {équipe: (heure, texte) ou None}. Au changement de club, le jeu peut laisser à l'écran les
    résultats de l'autre : une liste vue d'abord sous l'autre club est écartée."""
    premier = {}
    for equipe, liste in pages.items():
        for le, texte in liste:
            bloc = _bloc_resultats(texte)
            if bloc not in premier or le < premier[bloc][0]:
                premier[bloc] = (le, equipe)
    return {equipe: max((p for p in liste if premier[_bloc_resultats(p[1])][1] == equipe), default=None)
            for equipe, liste in pages.items()}


def ensuite(calendrier: list, maintenant: dt.datetime) -> list:
    """[(« jeudi 31/12, 21:00 », quoi)] : les lignes du calendrier de la fiche qui ne sont pas passées."""
    out = []
    for ligne in calendrier:
        m = re.match(r"\| (\S+ (\d{2}/\d{2})) \| (\d{2}:\d{2}) \| (.+) \|$", ligne)
        if m and (m[2] != f"{maintenant:%d/%m}" or m[3] > f"{maintenant:%H:%M}"):
            out.append((f"{m[1].lower()}, {m[3]}", m[4]))
    return out


def perimes(fiche: str, jour: dt.date) -> list:
    """Pages relevées avant aujourd'hui dont la fiche tire encore des actions : sans relecture, ce qui est saisi revient."""
    lues, nom = {}, ""
    for ligne in fiche.splitlines():
        if m := re.match(r"# FMP (.+?) — ", ligne):
            nom = m[1]
        elif "Pages lues : " in ligne:
            for page, quand in re.findall(r"(entraînement|composition \w+) (\d{2}/\d{2})", ligne.split("Pages lues : ", 1)[1]):
                lues[(nom, page)] = quand
    actions = lignes_fiche(fiche)
    out = []
    for (nom, page), quand in lues.items():
        if quand == f"{jour:%d/%m}":
            continue
        if page == "entraînement":
            if any(c == nom and cat == "Entraînement" and "à régler" in a for c, _, cat, a in actions):
                out.append(("🟧", "Export", f"Entraînement, {nom} : relevé du {quand}, à relire"))
        else:
            equipe = page.split()[-1]
            if any(c == nom and cat in ("Composition", "Tactique") and a.startswith(f"{equipe} :") for c, _, cat, a in actions):
                out.append(("🟧", "Export", f"Composition, {nom} {equipe} : relevé du {quand}, à relire"))
    return sorted(out, key=lambda l: (int(any(n in l[2] for n in BEN_AHMED)), l[2]))


def _fait(nom: str, action: str, fait: str) -> bool:
    mots = next((m for cle, m in DECLARE if cle in action.lower()), None)
    return bool(mots) and pc.fait_pour(fait, mots, noms=EQUIPES, equipe=nom)


def construire_plan(lignes: list, fait: str, matchs, demain: list, maintenant, vieux: tuple = ()) -> dict:
    """lignes = lignes_fiche() ; matchs = texte du dernier match d'un club, ou {équipe: texte} ; vieux = clubs dont l'Accueil a plus de 48 h."""
    out = []
    for nom, prio, cat, action in lignes:
        if _fait(nom, action, fait) or re.search(r": 0 (joueurs|réglages)", action):
            continue
        if cat == "Transferts" and TRANSFERTS_EN_PAUSE[0] <= maintenant.date() < TRANSFERTS_EN_PAUSE[1]:
            continue
        if action.startswith("Engager : ") and pc.fait_pour(fait, ("engagé",), noms=EQUIPES, equipe=nom):
            action = "Jeunes engagés, à régler : " + action.removeprefix("Engager : ")
        if cat == "Export":
            page = re.sub(r"^Ouvre la page Composition de ", "", action)
            out.append((prio, cat, f"Composition, {page} : onze et tactique inconnus"))
        elif "Page des Scouts" in action:
            out.append(("🟩", "Export", f"Page des Scouts, {nom} : engager de nouveaux scouts (facultatif, pas l'académie)"))
        elif cat == "Transferts":
            out.append((prio, cat, f"{nom} : vendre ou non : {action.split(' : ', 1)[-1]}"))
        elif m := re.match(r"Académie : (\d+) jeunes proposés, aucun à engager \((.+)\)", action):
            out.append((prio, cat, f"{nom} : aucun jeune à engager ({m[1]} proposés, {m[2]})"))
        else:
            equipe = any(action.startswith(e) for e in ("Cows", "Calf", "Donkey", "Filly"))
            out.append((prio, cat, action if equipe else f"{nom}, s{action[1:]}" if action.startswith("Scouts du jour") else f"{nom} : {action}"))
    out += [("🟩", "Export", f"Accueil, {nom} : derniers résultats et agenda") for nom in vieux]
    if isinstance(matchs, dict):
        out += [("🟩", "Analyse", f"{equipe} : {texte}") for equipe, texte in matchs.items() if texte]
    elif matchs:
        out.append(("🟩", "Analyse", matchs))
    return {"lignes": out, "demain": demain, "ordre": lambda x: int(any(n in str(x) for n in BEN_AHMED))}


def lire_accueils(maintenant) -> tuple:
    """({équipe: dernier match}, clubs dont la page Accueil manque ou a plus de 48 h)."""
    import sql  # noqa: PLC0415
    equipes = ((club.CLUBS[0][0], "Cows"), (club.CLUBS[1][0], "Donkey"))
    pages = {}
    for nom, equipe in equipes:
        _, r = sql.executer("select id::text as id, extract(epoch from captured_at)::bigint::text as le from bronze.raw_pages "
                            f"where game='fmp' and page_type='team_home' and payload->>'text' like '%Clubhouse {nom}%' "
                            "and payload->>'text' like '%Les 5 derniers Matchs Officiels%' order by captured_at desc limit 12")
        pages[equipe] = [(int(le), sql.executer(f"select bronze.payload_at({int(i)}, array['text']::text[]) as valeur")[1][0][0])
                         for i, le in r]
    surs, matchs, vieux = accueils_surs(pages), {}, []
    for nom, equipe in equipes:
        page = surs[equipe]
        matchs[equipe] = resultats(page[1] if page else "", maintenant.date())
        if not page or (maintenant.timestamp() - page[0]) / 3600 > ACCUEIL_PERIME_H:
            vieux.append(nom.rsplit(" ", 1)[0])
    return matchs, tuple(vieux)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--exports", action="store_true", help="la liste des pages à ouvrir seule")
    a = p.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    import fiche_fmp  # noqa: PLC0415
    maintenant = dt.datetime.now(ZoneInfo("Europe/Paris"))
    fiche, lien, consigne = fiche_fmp.construire(maintenant)
    matchs, vieux = lire_accueils(maintenant)
    calendrier = fiche[fiche.index("## Calendrier"):].splitlines()
    plan = construire_plan(lignes_fiche(fiche), auj.lire_fait(maintenant.date(), BASE), matchs, ensuite(calendrier, maintenant),
                           maintenant, vieux)
    plan["lignes"] += perimes(fiche, maintenant.date())
    if a.exports:
        texte = pc.rendre(plan, maintenant, "FMP", "", exports_seuls=True)
        BASE.mkdir(parents=True, exist_ok=True)
        (BASE / f"exports-{maintenant.date().isoformat()}.md").write_text(texte, encoding="utf-8")  # lu par verifier_jeux.py
        print(texte, end="")
        if consigne:
            print(consigne, file=sys.stderr)
        return 0
    texte = pc.rendre(plan, maintenant, "FMP", "", lien)
    forme_commune.ecrire(BASE / f"que-faire-{maintenant.date().isoformat()}.md", texte,
                         forme_commune.details(pc.parties(plan, maintenant, "FMP")))
    print(texte, end="")
    if consigne:
        print(consigne, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
