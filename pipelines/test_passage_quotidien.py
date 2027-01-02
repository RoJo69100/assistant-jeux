"""Tests de pipelines/passage_quotidien.py (P1, 17/11) : sans réseau, sans base, sans CLI claude ni git (exécuteurs simulés).
Lancer : python -I pipelines/test_passage_quotidien.py   (code 1 si un cas se trompe)"""
import datetime as dt
import os
import subprocess
import sys
import tempfile
import types
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
import amical_auto  # noqa: E402
amical_auto.actif = lambda: True  # 18/12 (étape 2) : ce test affirme le comportement d'avant, amical_auto vrai ; le mode faux est dans test_amical_auto
import passage_quotidien as pq  # noqa: E402
import etat_jour as ej  # noqa: E402
from test_ventes_a_valider import regle_validee  # noqa: E402

RACINE = ICI.parent

JOUR = dt.date(2026, 11, 17)


def entree(agent="tactique", statut="a_lancer", avant=None, raison=None, sortie="briefs/2026-11-17-tactique-adv-a-18-11.md"):
    return {"agent": agent, "id": "m1", "evenement": "ligue contre Adv A, 18/11", "sortie": sortie, "consigne": "fiche",
            "avant": avant, "statut": statut, "raison": raison}


def executeur(codes, ecrit=None):
    """Exécuteur simulé : rend les codes dans l'ordre ; `ecrit` (chemin, texte) est écrit au lancement de claude."""
    appels = []

    def run(cmd, **kw):
        appels.append(cmd)
        if cmd[0] == "claude" and ecrit:
            Path(ecrit[0]).parent.mkdir(parents=True, exist_ok=True)
            Path(ecrit[0]).write_text(ecrit[1], encoding="utf-8")
        return subprocess.CompletedProcess(cmd, codes.pop(0) if codes else 0, "", "erreur simulée\n")
    run.appels = appels
    return run


def cas_calendrier():
    import calendrier_basketvibe as cb
    appels, vrai = [], cb.ecrire

    def une_panne(*a):
        appels.append(1)
        if len(appels) == 1:
            raise TimeoutError("lecture trop longue")
    try:
        cb.ecrire = une_panne
        r = pq.ecrire_calendrier(lambda *a: None, None, None)
    finally:
        cb.ecrire = vrai
    yield "calendrier (31/12) : un TimeoutError est réessayé une fois, sans ligne rouge", r is None and len(appels) == 2


    jeudi = pq.avec_academie(["le Marché"], dt.datetime(2026, 12, 31, 0, 1))
    yield "31/12 jeudi à 00:01 : la page Académie est dans la liste des exports, après 09:00", \
        len(jeudi) == 2 and "page Académie" in jeudi[1] and "09:00" in jeudi[1]
    yield "31/12 mercredi, ou jeudi après 09:00, ou déjà demandée : liste inchangée", \
        pq.avec_academie([], dt.datetime(2026, 12, 30, 0, 1)) == [] and pq.avec_academie([], dt.datetime(2026, 12, 31, 11, 0)) == [] \
        and pq.avec_academie(["la page Académie"], dt.datetime(2026, 12, 31, 0, 1)) == ["la page Académie"]


def cas_garde_fous():
    s = pq.SEUIL
    yield "garde-fou : seuil lu dans police.SEUIL_GROS_MONTANT (250 000)", s == 250000
    yield "garde-fou : 300 000 sans police du jour → ligne police", any("police" in l for l in pq.garde_fous("enchère max 300 000", ""))
    yield "garde-fou : 300 000 avec police du jour → rien", pq.garde_fous("enchère max 300 000", "verdict police") == []
    yield "garde-fou : 75 000 → rien", pq.garde_fous("tester 3 prospects (75 000)", "") == []
    yield "garde-fou : une date ou une heure n'est pas une somme", pq.garde_fous("2026-11-17 20:00 m11", "") == []
    sommes = " ; ".join(f"enchère max {s}" for s in ("257 500", "302 500", "480 000", "803 750", "75 000", "302 500"))
    g = pq.garde_fous(sommes, "")
    yield "garde-fou 25/11 : plusieurs sommes → UNE seule ligne 🟥 (nombre, plus petite, plus grande)", len(g) == 1 \
        and "4 sommes (257 500 à 803 750)" in g[0] and g[0].startswith("🟥 Transferts")
    p = pq.consigne_agent(entree(), JOUR)
    yield "garde-fou : la consigne d'agent interdit achat, vente et enchère et donne l'horizon du jour", \
        "aucun achat" in p and "aucune enchère" in p and "2026-11-17" in p and "250 000" in p and "police" in p


def cas_lancement():
    with tempfile.TemporaryDirectory() as tmp:
        e = entree()
        ok, raison = pq.lancer_agent(e, JOUR, base=tmp, executer=executeur([]), claude=None)
        yield "lancement : CLI claude absente → raison, pas de silence", not ok and "claude" in raison
        ok, raison = pq.lancer_agent(entree(agent="police", avant="python -I pipelines/dossier.py basketvibe achat", sortie="police-2026-11-17.md"),
                                     JOUR, base=tmp, executer=executeur([1]), claude="claude")
        yield "lancement : commande préalable en échec (dossier) → police non lancée, raison donnée", not ok and "dossier.py" in raison
        ok, raison = pq.lancer_agent(e, JOUR, base=tmp, executer=executeur([2]), claude="claude")
        yield "lancement : code retour non nul → raison avec le code", not ok and "code 2" in raison
        ok, raison = pq.lancer_agent(e, JOUR, base=tmp, executer=executeur([0]), claude="claude")
        yield "lancement : sortie absente après l'exécution → raison", not ok and "sortie" in raison
        run = executeur([0], ecrit=(Path(tmp) / e["sortie"], "Ligue contre Adv A (18/11)\n"))
        ok, raison = pq.lancer_agent(e, JOUR, base=tmp, executer=run, claude="claude")
        yield "lancement : sortie écrite → lancé", ok and raison is None and run.appels[0][:2] == ["claude", "-p"] and "tactique" in run.appels[0]

        def lent(cmd, **kw):
            raise subprocess.TimeoutExpired(cmd, 60)
        ok, raison = pq.lancer_agent(e, JOUR, base=tmp, executer=lent, claude="claude", timeout_min=1)
        yield "lancement : délai dépassé → raison", not ok and "délai" in raison


def cas_rendu():
    res = [dict(entree(), lance=True, raison=None), dict(entree(agent="analyste", statut="deja_fait", raison="sortie déjà présente (x)")),
           dict(entree(agent="academie", statut="refus", raison="plafond de 3 agents d'analyse par passage atteint")),
           dict(entree(agent="police"), lance=False, raison="CLI claude introuvable")]
    st = pq.statut_agents(res)
    yield "rendu : une seule ligne de statut", "\n" not in st and st.startswith("Agents :")
    nl = pq.non_lances(res)
    yield "rendu : chaque échec donne « agent X non lancé : raison »", \
        nl == ["agent academie non lancé : plafond de 3 agents d'analyse par passage atteint", "agent police non lancé : CLI claude introuvable"]
    yield "rendu : sans agent prévu, la ligne de statut le dit", pq.statut_agents([]) == "Agents : aucun à lancer"
    t = pq.que_faire(JOUR, "## plan\n| a |", res, ["🟥 garde"], None)
    yield "rendu : le que-faire porte statut, non-lancés, garde-fous puis le plan", \
        t.index("Agents :") < t.index("agent academie non lancé") < t.index("🟥 garde") < t.index("## plan")
    yield "rendu : règle 2 rappelée en tête", "aucun achat, aucune vente, aucune enchère" in t
    yield "rendu : plan non fiable dit en clair", "plan non fiable" in pq.que_faire(JOUR, "", [], [], "plan non fiable : 9 requêtes sur 10 en échec")


def cas_git():
    import aujourdhui as auj  # 26/12 : « plan non fiable » après les étiquettes → tout outputs/ commité, rien de non suivi
    with tempfile.TemporaryDirectory() as t:
        vus = []
        remplace = {"BASE": Path(t), "sonde_base": lambda e: None,
                    "vues_en_attente": lambda e: None, "etiqueter_experiences": lambda: "",
                    "rejouer": lambda: (JOUR, dt.datetime(2026, 11, 17, 10, 40), "", [], {}, "plan non fiable", {}, None),
                    "commit_push": lambda fs, *a, **k: (vus.extend(fs), (True, "ok"))[1]}
        avant = {k: getattr(pq, k) for k in remplace}
        sql, argv = auj.charger_sql, sys.argv
        try:
            for k, v in remplace.items():
                setattr(pq, k, v)
            auj.charger_sql, sys.argv = (lambda: types.SimpleNamespace(executer=None)), ["passage_quotidien.py"]
            pq.main()
        finally:
            for k, v in avant.items():
                setattr(pq, k, v)
            auj.charger_sql, sys.argv = sql, argv
        yield "git 26/12 : « plan non fiable » commite outputs/ entier", vus == ["outputs"]
    with tempfile.TemporaryDirectory() as t:  # 26/12 : l'instantané non commité déclenchait le contrôle de fin de session
        vus = []
        pq.sortie_exports(JOUR, dt.datetime(2026, 11, 17, 10, 40), ["x"], [], base=t,
                          commit=lambda fs: (vus.extend(fs), (True, "ok"))[1])
        yield "git 26/12 : « exports d'abord » commite le dossier du jeu, instantané compris", vus == [str(Path(t))]
    run =executeur([0, 1, 0, 1, 0])  # add, diff (changements), commit, push en échec, push
    ok, msg = pq.commit_push(["outputs/basketvibe/que-faire-2026-11-17.md"], JOUR, executer=run, branche="b", attente=lambda s: None)
    cmds = [" ".join(c[:3]) for c in run.appels]
    yield "git : add, commit, push réessayé après un échec réseau", ok and cmds[0].startswith("git add") and cmds[2].startswith("git commit") \
        and cmds.count("git push origin") == 2 and "git pull --rebase" in cmds
    run = executeur([0, 0])  # add, diff (rien)
    ok, msg = pq.commit_push(["x"], JOUR, executer=run, branche="b", attente=lambda s: None)
    yield "git : rien à commiter → pas d'échec, pas de push", ok and not any(c[:2] == ["git", "push"] for c in run.appels)

    run = executeur([0, 1, 0, 0])
    ok, msg = pq.commit_push(["outputs"], JOUR, executer=run, attente=lambda s: None)
    push = next(c for c in run.appels if c[:2] == ["git", "push"])
    yield "git 28/12 : push sur main, aucune branche, aucun forçage", ok and msg == "poussé sur main" \
        and push == ["git", "push", "origin", "HEAD:refs/heads/main"]

    pushes = []

    def refus(c, **kw):  # add, diff (changements), commit : ok ; chaque push : 403
        push = c[:2] == ["git", "push"]
        pushes.append(push)
        code = 1 if push or c[:3] == ["git", "diff", "--cached"] else 0
        err = "remote: Permission denied\nfatal: unable to access 'https://github.com/x/y/': The requested URL returned error: 403" if push else ""
        return types.SimpleNamespace(returncode=code, stdout="", stderr=err)
    ok, msg = pq.commit_push(["x"], JOUR, executer=refus, attente=lambda s: None)
    yield "git : push refusé (403) → « 403 sur main — droits d'écriture… », sans nouvelle tentative", not ok \
        and msg == "403 sur main — droits d'écriture de l'application GitHub à donner" and sum(pushes) == 1


def _git(d, *a):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
    return subprocess.run(["git", *a], cwd=d, capture_output=True, text=True, env=env, check=True)


def cas_push_main():
    """28/12 : une autre session (Hockey Nation) a poussé main entre-temps : rebase et push ; conflit : rien de poussé, et c'est dit."""
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        _git(t, "init", "-q", "--bare", "-b", "main", "o.git")
        for n in ("a", "b"):
            _git(t, "clone", "-q", "o.git", n)
            for k, v in (("user.name", "t"), ("user.email", "t@t"), ("commit.gpgsign", "false")):
                _git(t / n, "config", k, v)
        a, b = t / "a", t / "b"
        _git(a, "checkout", "-q", "-B", "main")
        (a / "outputs").mkdir()
        (a / "outputs" / "commun.md").write_text("base", encoding="utf-8")
        _git(a, "add", ".")
        _git(a, "commit", "-q", "-m", "base")
        _git(a, "push", "-q", "origin", "main")
        _git(b, "pull", "-q", "origin", "main")

        def pousse(d, nom, texte):
            (d / "outputs" / nom).write_text(texte, encoding="utf-8")
            racine, pq.RACINE = pq.RACINE, d
            try:
                return pq.commit_push(["outputs"], JOUR, attente=lambda s: None)
            finally:
                pq.RACINE = racine
        ok_a, ok_b = pousse(a, "hn.md", "x")[0], pousse(b, "bv.md", "y")[0]
        fichiers = _git(t / "o.git", "ls-tree", "-r", "--name-only", "main").stdout
        branches = _git(t / "o.git", "branch", "--format=%(refname:short)").stdout.split()
        yield "main avancé par une autre session : les deux travaux sont sur main", ok_a and ok_b and "hn.md" in fichiers and "bv.md" in fichiers
        yield "aucune autre branche sur le dépôt distant", branches == ["main"]
        pousse(a, "commun.md", "a")  # a est en retard : rebase
        ok, msg = pousse(b, "commun.md", "b")
        yield "conflit : pas poussé, dit en clair, version distante gardée", not ok and "conflit avec main" in msg \
            and _git(t / "o.git", "show", "main:outputs/commun.md").stdout == "a"


def cas_etiquettes():
    """18/11 : l'étiquette d'expérience est écrite par la routine, sans intervention, avant le plan."""
    with tempfile.TemporaryDirectory() as t:
        f = Path(t) / "fait-2026-11-14.md"

        def run(cmd, **kw):
            run.cmd = cmd
            if "--ecrire" in cmd:
                f.write_text("- [clé=Artificial Instinct 14/11] [expérience=E1:A]\n", encoding="utf-8")
            return subprocess.CompletedProcess(cmd, 0, "1 amical(s) étiqueté(s)\n", "")
        msg = pq.etiqueter_experiences(run)
        yield "étiquettes : experiences_deduites.py --ecrire lancé, étiquette écrite sans intervention", \
            "experiences_deduites.py" in run.cmd[2] and "[expérience=E1:A]" in f.read_text(encoding="utf-8") \
            and msg == "étiquettes d'expérience : 1 amical(s) étiqueté(s)"
        echec = pq.etiqueter_experiences(lambda c, **k: subprocess.CompletedProcess(c, 1, "", "base injoignable\n"))
        yield "étiquettes : échec → une ligne, pas d'arrêt", echec.startswith("étiquettes d'expérience en échec (code 1")
    ordre = []
    # 02/12 : main() sondait la vraie base ; vues périmées → base-indisponible-*.md écrit dans outputs/ et test rouge.
    # Sondes neutralisées et BASE dans un dossier temporaire : le test n'écrit plus rien dans outputs/.
    sauve = (pq.etiqueter_experiences, pq.rejouer, sys.argv, pq.sonde_base, pq.vues_en_attente, pq.BASE)
    pq.etiqueter_experiences = lambda: ordre.append("etiquettes") or "ok"
    pq.sonde_base, pq.vues_en_attente = (lambda *a, **k: None), (lambda *a, **k: None)

    def rejouer():
        ordre.append("plan")
        raise RuntimeError("arrêt du test")
    pq.rejouer, sys.argv = rejouer, ["passage_quotidien.py", "--sans-git", "--sans-agents"]
    with tempfile.TemporaryDirectory() as tmp:
        pq.BASE = Path(tmp)
        try:
            pq.main()
        except RuntimeError:
            pass
        finally:
            pq.etiqueter_experiences, pq.rejouer, sys.argv, pq.sonde_base, pq.vues_en_attente, pq.BASE = sauve
        ecrit = list(Path(tmp).glob("base-indisponible-*.md"))
    yield "étiquettes : écrites avant le plan dans main()", ordre == ["etiquettes", "plan"]
    yield "étiquettes : main() en test n'écrit aucun base-indisponible-*.md", ecrit == []
    yield "étiquettes : fait-*.md dans outputs/, publié par commit_push(['outputs']) sur main", \
        "commit_push([\"outputs\", \"docs/etudes\", \"docs/fiches/basketvibe/resume.md\"]" in Path(pq.__file__).read_text(encoding="utf-8") \
        and pq.BRANCHE_PASSAGE == "main"  # 02/12 : l'étude du Match Engine et les acquis du resume.md sont publiés avec outputs/


def cas_police():
    """18/11 : police lancée par la routine pour toute enchère/achat de maximum > seuil finissant dans les 36 h, 3 au plus."""
    m = dt.datetime(2026, 11, 18, 14, 45)
    fin = m + dt.timedelta(hours=9)
    cibles = [{"nom": "Alan Szewczyk", "max": 550_000, "fin": fin}, {"nom": "Petit Prix", "max": 250_000, "fin": fin},
              {"nom": "Loin Loin", "max": 900_000, "fin": m + dt.timedelta(hours=40)}]
    # 09/12 (règle « Un seul calcul du prix d'achat, lu partout », docs/regles-utilisateur.md, 2026-12-09) : les candidats d'achat
    # viennent des décisions de etat_jour.decisions_achat (décision « acheter », plafond), plus de gold.bv_market_bargains
    decisions = {"z": {"nom": "Zoran Vujovic", "decision": "acheter", "plafond": 300_000, "fin": fin},
                 "i": {"nom": "Ivo Trois", "decision": "acheter", "plafond": 400_000, "fin": fin},
                 "q": {"nom": "Quatre Refus", "decision": "acheter", "plafond": 500_000, "fin": fin},
                 "t": {"nom": "Jeune Teste", "decision": "tester", "plafond": 900_000, "fin": fin},
                 "g": {"nom": "Ignore Gros", "decision": "ignorer", "plafond": 900_000, "fin": fin}}
    c = pq.candidats_police(cibles, decisions, m)
    noms = [x["nom"] for x in c]
    yield "police : > 250 000 et fin dans 36 h retenu", "Alan Szewczyk" in noms and "Zoran Vujovic" in noms
    yield "police : seules les décisions « acheter » du moteur", "Jeune Teste" not in noms and "Ignore Gros" not in noms
    yield "police : = 250 000 pas de police", "Petit Prix" not in noms
    yield "police : fin au-delà de 36 h exclue", "Loin Loin" not in noms
    with tempfile.TemporaryDirectory() as tmp:
        appels = []

        def run(cmd, **k):
            appels.append(cmd)
            if cmd[0] == "claude":
                nom = cmd[2].split("Joueur : ")[1].split(",")[0]
                f = Path(tmp) / "police-2026-11-18.md"
                verdict = "ne pas acheter " + nom if nom == "Zoran Vujovic" else f"enchère max 550 000 sur {nom}"
                with f.open("a", encoding="utf-8") as h:
                    h.write(f"\n## achat — {nom} — 14:50\n- Décision : {verdict}\n")
            return subprocess.CompletedProcess(cmd, 0, "", "")
        res = pq.lancer_polices(c, dt.date(2026, 11, 18), base=tmp, executer=run, claude="claude",
                                horloge=lambda: dt.datetime(2026, 11, 18, 14, 52))
        lances = [r for r in res if r["lance"]]
        refus = [r for r in res if not r["lance"]]
        yield "police : ligne > 250 000 → dossier.py puis claude -p --agent police", \
            appels[0][:5] == ["python", "-I", "pipelines/dossier.py", "basketvibe", "achat"] \
            and appels[1][0] == "claude" and appels[1][1] == "-p" and appels[1][3:5] == ["--agent", "police"]
        yield "police : 3 lancées au plus", len(lances) == 3 and sum(1 for a in appels if a[0] == "claude") == 3
        yield "police : 4e ligne refusée avec message", len(refus) == 1 and refus[0]["nom"] == "Quatre Refus" \
            and "plafond de 3 polices par passage" in refus[0]["raison"] \
            and any("Quatre Refus" in l and "plafond" in l for l in pq.polices_non_lancees(res))
        txt = (Path(tmp) / "police-2026-11-18.md").read_text(encoding="utf-8")
        rendu = ("| 🟥 URGENT | Transferts | Enchère sur Alan Szewczyk (SG) : maximum 550 000 |\n"
                 "- Enchère maximale 300 000 sur Zoran Vujovic (SF, PS 40.5)\n"
                 "| Alan Szewczyk | SG | 28 | 56,4 |\n- Enchère sur Petit Prix : maximum 250 000")
        frais = pq.annoter(rendu, res, txt, dt.datetime(2026, 11, 18, 14, 0), dt.datetime(2026, 11, 18, 14, 55))
        l = frais.splitlines()
        yield "plan : « police faite à HH:MM, prix de l'export de HH:MM » sur la ligne", \
            l[0].endswith("— police faite à 14:52, prix de l'export de 14:00 |") and "police faite" not in l[3]
        yield "plan : ligne de données du marché non annotée", "police" not in l[2]
        yield "plan : prix frais (< 2 h) sans « à relire »", "à relire" not in frais
        vieux = pq.annoter(rendu, res, txt, dt.datetime(2026, 11, 18, 11, 0), dt.datetime(2026, 11, 18, 14, 55))
        yield "plan : prix de plus de 2 h → « à relire en jeu avant d'enchérir »", \
            "prix de l'export de 11:00 — à relire en jeu avant d'enchérir" in vieux.splitlines()[0]
        yield "plan : « ne pas acheter » en premier sur la ligne", \
            l[1].startswith("- Police : ne pas acheter — Enchère maximale 300 000 sur Zoran Vujovic")
        yield "plan : la ligne reste une proposition (aucun ordre au jeu)", \
            all(a[0] in ("python", "claude") for a in appels) and "Interdit : aucun achat" in appels[1][2]
    yield "seuil inchangé : 250 000", pq.SEUIL == 250_000
    zero = pq.que_faire(JOUR, "", [], [], None, [{"nom": "X", "max": 300000, "lance": False, "raison": "r"}])
    yield "police 26/12 : 0 lancée → aucun fichier police cité (lien mort = fusion bloquée)", \
        "0 lancée" in zero and f"police-{JOUR.isoformat()}.md" not in zero


@regle_validee  # 10/12 : vente suspendue (test_ventes_a_valider) ; ce cas teste la règle une fois validée
def cas_police_plan():
    """19/11 : la police automatique couvre aussi les lignes d'offres et de vente du plan au-dessus de 250 000 (dossier puis police),
    plafond de 3 polices par passage inchangé."""
    import test_etat_jour as T
    m = dt.datetime(2026, 11, 19, 10, 0)
    ann = (T.ANN + ["height_cm", "best_slot", "best_fit"], [["g1", "Gros Gain", "SG", 24, 50, 260000, "2026-11-19T22:00:00", 10000, None, "SG", 58.1],
                                                               ["g2", "Petit Gain", "SG", 24, 50, 1000, "2026-11-19T22:00:00", 10000, None, "SG", 58.1]])
    cases = T._plan_19()["prix_cases_poste"]
    # 02/12 : enchère max = médiane de la case (et non plus le p75) ; médiane 300 000 pour garder un max au-dessus de 250 000
    cases = (cases[0], cases[1] + [["SG", 50, "22-25", 4, 100000, 300000, 400000, 90000, 500000]])
    # 09/12 : rouge depuis 4d2a718 (04/12, 47dbcce « jeunes d'abord ») : une amélioration n'est proposée que si son plafond est
    # ≤ 25 % de la capacité (offres.amelioration.part_capacite) et 1 par jour. À 900 000 de capacité (plafond 225 000), les deux
    # améliorations à 300 000 ne sont plus proposées, donc plus candidates à la police. Capacité portée à 1 300 000 (plafond
    # 325 000) : la règle de police (> 250 000 → dossier puis police) est testée telle quelle, sur l'unique amélioration du jour.
    S = {"cibles": [], "police": "", "refus_police": ""}
    d900 = dict(T.marche(**T._plan_19()), annonces_actives=ann, prix_cases_poste=cases, tolerance_vente=(["value"], [[1.0]]),
                **{"gold.finance_health": (["capacite_invest"], [[900000]])})
    # 09/12 (règle « Un seul calcul du prix d'achat, lu partout », 2026-12-09) : candidats_plan ne porte plus que les ventes ; les
    # achats passent par candidats_achat (etat_jour.decisions_achat à etat_jour.capacite_restante), la même décision que le plan
    # 22/12 (utilisateur) : plus de part de 25 % ; seule la capacité borne l'amélioration
    d900["gold.finance_health"] = (["capacite_invest"], [[290000]])
    yield "police du plan : amélioration à 300 000 au-dessus de la capacité 290 000 → non proposée, seule la vente reste candidate", \
        sorted((x["nom"], x["type"]) for x in pq.candidats_plan(d900, S, m) + pq.candidats_achat(d900, S, m)) == [("Nolan Baron", "vente")]
    d = dict(d900, **{"gold.finance_health": (["capacite_invest"], [[1300000]])})
    c = pq.candidats_achat(d, S, m) + pq.candidats_plan(d, S, m)
    achats = [x for x in c if x["type"] == "achat"]
    yield "police du plan : offre de max 300 000 (1 amélioration par jour) et vente de Baron à 400 000 retenues", \
        len(achats) == 1 and achats[0]["max"] == 300000 and achats[0]["nom"] in ("Gros Gain", "Petit Gain") \
        and [(x["nom"], x["type"]) for x in c if x["type"] == "vente"] == [("Nolan Baron", "vente")]
    import etat_jour as ej
    da = ej.decisions_achat(d, ej.capacite_restante(d, S, m), S, m)["decisions"]
    yield "police du plan : le candidat d'achat a la décision et le plafond du moteur unique", \
        all(any(x["nom"] == a["nom"] and x["decision"] == "acheter" and x["plafond"] == a["max"] for x in da.values()) for a in achats)
    yield "police du plan : refus « ne pas vendre » ou police déjà faite aujourd'hui → exclu", \
        "Nolan Baron" not in [x["nom"] for x in pq.candidats_plan(d, dict(S, refus_police="ne pas vendre nolan baron"), m)] \
        and achats[0]["nom"] not in [x["nom"] for x in pq.candidats_achat(d, dict(S, police=f"## achat — {achats[0]['nom'].lower()}"), m)]
    v = next(x for x in c if x["type"] == "vente")
    yield "police du plan : consigne et dossier de type vente, « ne pas vendre » si refus", "Type : vente" in pq.consigne_police(v, m.date()) \
        and "2026-11-19-vente.md" in pq.consigne_police(v, m.date()) and "ne pas vendre Nolan Baron" in pq.consigne_police(v, m.date())
    vus = []
    def lancer(cands, jour):
        vus.extend(cands)
        orig, pq.lancer_agent = pq.lancer_agent, lambda *a, **k: (False, "test")
        try:
            return pq.lancer_polices(cands, jour)
        finally:
            pq.lancer_agent = orig
    plus = [{"nom": f"N{i}", "max": 500000, "fin": None, "type": "vente"} for i in range(3)]
    _, res = pq.passage_police((d, {}, 1, ""), m.date(), m, S, "rendu", lancer=lancer, plan_cands=pq.candidats_plan(d, S, m) + plus)
    yield "police du plan : candidats du plan passés à la routine, plafond de 3 par passage", len(vus) == len(c) + 3 == 5 \
        and sum("plafond de 3 polices" in str(r["raison"]) for r in res) == len(vus) - 3


def cas_police_suivant():
    """30/12 (« Damiani à acheter mais pas contrôlé ? ») : le premier est refusé, le suivant prend sa place et passe devant la police dans le même
    passage ; 3 polices au plus ; rien de lancé : une seule tentative."""
    import datetime as dt
    from unittest import mock
    import aujourdhui as auj
    m = dt.datetime(2026, 12, 30, 11, 2)
    file = ["Filipović", "Damiani", "Trois", "Quatre"]
    for lance, attendu in ((True, ["Filipović", "Damiani", "Trois"]), (False, ["Filipović"])):
        faits = []

        def lancer(cands, jour):
            faits.extend(c["nom"] for c in cands)
            return [dict(c, lance=lance, raison=None if lance else "claude absent", heure="11:02") for c in cands]
        suivant = lambda *a: [{"nom": n, "max": 500000, "fin": None, "type": "achat"} for n in file if n not in faits][:1]  # noqa: E731
        with mock.patch.object(pq, "candidats_achat", suivant), mock.patch.object(pq, "annoter", lambda r, *a: r), \
                mock.patch.multiple(auj, lire_sources=lambda *a, **k: {}, plan=lambda *a, **k: [], rendre_jour=lambda *a, **k: ([], "rendu"),
                                    ecrire_instantane=lambda *a, **k: None, lignes_de=lambda *a, **k: []):
            _, res = pq.passage_police(({}, {}, 1, ""), m.date(), m, {}, "rendu", lancer=lancer, plan_cands=[])
        yield f"police du suivant : {'contrôlé dans le même passage, 3 au plus' if lance else 'rien de lancé, une seule tentative'}", \
            faits == attendu == [r["nom"] for r in res]


def cas_relance():
    import datetime as dt2
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        j = dt2.date(2026, 11, 23)
        yield "relance : sans instantané, pas d'heure de passage", pq.horodatage_passage(t, j) is None
        (Path(t) / "aujourdhui-2026-11-23.md").write_text("<!-- généré le 2026-11-23 10:40 -->\nplan\n", encoding="utf-8")
        depuis = pq.horodatage_passage(t, j)
        yield "relance : heure du dernier passage lue dans l'instantané", depuis == dt2.datetime(2026, 11, 23, 10, 40)
    prevus = [{"agent": "tactique", "id": "m-ligue", "statut": "a_lancer", "raison": None},
              {"agent": "academie", "id": "academie-1", "statut": "a_lancer", "raison": None},
              {"agent": "entrainement", "id": "entr-1", "statut": "deja_fait", "raison": "x"}]
    etats = [{"id": "m-ligue", "arrivee": dt2.datetime(2026, 11, 23, 15, 41)},
             {"id": "academie-1", "arrivee": dt2.datetime(2026, 11, 19, 9, 0)}, {"id": "entr-1", "arrivee": None}]
    res = {e["id"]: e for e in pq.filtrer_relance(prevus, etats, depuis)}
    yield "relance : l'aperçu exporté à 15:41 lance l'agent tactique", res["m-ligue"]["statut"] == "a_lancer"
    yield "relance : le rapport d'académie du 19/11 n'est pas nouveau", res["academie-1"]["statut"] == "inchange" and "10:40" in res["academie-1"]["raison"]
    yield "relance : un agent déjà fait reste « deja_fait »", res["entr-1"]["statut"] == "deja_fait"
    yield "relance : sans passage antérieur, rien n'est filtré", pq.filtrer_relance(prevus, etats, None) == prevus
    yield "relance : un agent « inchange » n'est jamais listé comme non lancé en échec", pq.non_lances([res["academie-1"], res["entr-1"]]) == []


def cas_ligne_rouge_15_12():
    """15/12 (utilisateur, ligne jugée inutile) : « 46 sommes de 275 000 à 4 409 999 » venaient de la table des prix et des prix
    actuels du Marché du détail (bloc 4), aucune n'était une proposition. La garde ne lit plus que les sorties des agents lancés
    par ce passage ; sa ligne dit en clair quoi, où, et l'action attendue."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        (base / "briefs").mkdir()
        (base / "briefs" / "vieux.md").write_text("enchère max 300 000", encoding="utf-8")
        (base / "briefs" / "neuf.md").write_text("enchère max 480 000 sur Zed", encoding="utf-8")
        res = [{"agent": "academie", "statut": "deja_fait", "sortie": "briefs/vieux.md"},
               {"agent": "transferts", "statut": "a_lancer", "lance": True, "sortie": "briefs/neuf.md"},
               {"agent": "analyste", "statut": "a_lancer", "lance": False, "sortie": "briefs/absent.md"}]
        texte, sources = pq.texte_garde(res, base)
        yield "15/12 : la garde ne lit pas un brief déjà fait (sortie d'un autre jour)", "300 000" not in texte
        yield "15/12 : la garde lit la sortie d'un agent lancé par ce passage", "480 000" in texte and sources == ["briefs/neuf.md"]
        g = pq.garde_fous(texte, "", sources)
        yield "15/12 : la ligne nomme la somme, le fichier et l'action, en clair", len(g) == 1 and "480 000" in g[0] \
            and "briefs/neuf.md" in g[0] and "n'enchéris pas" in g[0] and "sommes de" not in g[0]
        yield "15/12 : aucun agent lancé → aucune ligne rouge", pq.garde_fous(*pq.texte_garde(res[:1], base)[:1], "") == []


def cas_plan_22():
    import etat_jour as ej
    table = "| Nom | Prix attendu |\n|---|---|\n| Zed (PF) | 300 000 |"
    yield "garde-fou : une somme > 250 000 dans une sortie d'agent (table comprise) sans police -> ligne rouge", \
        any("300 000" in l for l in pq.garde_fous(table, ""))
    o = {"case_min_ventes": 3, "matchs_rotation": 4, "minutes_hors_rotation": 6, "vente_marge_profit": 0.1}
    x = {"type": "vente", "nom": "Zed", "poste": "PF", "age": 27, "note": 47.9, "prix": 5250.0, "mediane": 5250.0, "n_case": 4,
         "min_moy": 3.0, "mini": 350.0, "maxi": 65000.0, "remplacant": "Lef", "ecart": -15.1, "tolerance": 1.0, "prix_achat": None, "salaire": 12000.0}
    yield "vente : la ligne affiche le salaire hebdomadaire libéré", "libère 12 000 de salaire hebdomadaire" in ej.texte_transfert(x, o).replace(chr(160), " ").replace(chr(8239), " ")
    yield "vente : sans salaire connu, pas de mention inventée", "libère" not in ej.texte_transfert(dict(x, salaire=None), o)


FICHE_23 = """# Tactique — Wrzos 23/11
## À saisir
### Écran 1 — Composition
| | PG | SG | SF | PF | C |
|---|---|---|---|---|---|
| Q1 | Richard | Bonnet | Gimenez | Fournier | Lefebvre |
### Écran 2 — Consignes
| Joueur | Poste | Q1 | Q2 | Q3 | Q4 | Prol. | Min | Off. focus | Rôle | Tir | Agress. |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Richard | PG | PG | — | PG | PG | PG | 36 | 2 | 1 | 2 | 3 |
| Albano | PF | — | — | PF | — | — | 12 | 3 | 3 | 1 | 3 |
| Durand | SF | — | — | — | — | — | 0 | 3 | 3 | 3 | 3 |
### Écran 3 — Adversaires
| Adversaire | Poste | Focus défensif (1-5) | Zone |
|---|---|---|---|
| Mazur | PG | 3 | Perimeter (1) |
## Après sauvegarde, vérifie
secret
"""


def cas_fiches_23_11():
    """23/11 : lien sur chaque ligne Composition, écrans recopiés au que-faire, aucun joueur en vente dans une fiche."""
    import etat_jour as ej
    fiche = {"fichier": "briefs/2026-11-23-tactique-wrzos.md", "ok": True, "defauts": []}
    ev = {"genre": "ligue", "adversaire": "Wrzos", "jour": dt.date(2026, 11, 23), "verrou": dt.datetime(2026, 11, 23, 19, 45), "fiche": fiche}
    cfg = {"matchs": {"ligue": {"libelle": "match de ligue"}}}
    _, texte, _ = ej._match_gabarit(dict(ev, ecran={"defauts": [{"correction": "mets minutes de Richard à 36"}]}), "ecran", dt.datetime(2026, 11, 23, 17), cfg)
    yield "lien : la ligne « corrige l'écran » porte le lien GitHub complet du brief sur main", \
        "https://github.com/RoJo69100/assistant-jeux/blob/main/outputs/basketvibe/briefs/2026-11-23-tactique-wrzos.md" in texte
    rendu = "| 🟥 URGENT | Composition | corrige | x |\n| 🟧 IMPORTANT | Entraînement | y |\n| 🟧 IMPORTANT | Composition | saisis |"
    yield "lien : lignes_composition ne renvoie que les lignes Composition", len(pq.lignes_composition(rendu)) == 2
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "briefs").mkdir()
        (Path(t) / "briefs" / "2026-11-23-tactique-wrzos.md").write_text(FICHE_23, encoding="utf-8")
        (Path(t) / "briefs" / "2026-11-23-tactique-loin.md").write_text(FICHE_23.replace("Wrzos", "Loin"), encoding="utf-8")
        m = dt.datetime(2026, 11, 23, 17, 0)
        etats = [{"type": "match", "evenement": "ligue Wrzos", "fiche": "briefs/2026-11-23-tactique-wrzos.md", "echeance": dt.datetime(2026, 11, 23, 19, 45)},
                 {"type": "match", "evenement": "amical Loin", "fiche": "briefs/2026-11-23-tactique-loin.md", "echeance": dt.datetime(2026, 11, 25, 7, 45)}]
        s = pq.a_saisir(etats, m, base=t)
        yield "saisie : section « À saisir aujourd'hui » avec les écrans 1, 2 et 3 recopiés du brief dans les 24 h", \
            s.startswith("## À saisir aujourd'hui") and "### Écran 1" in s and "### Écran 2" in s and "### Écran 3" in s and "| Albano | PF |" in s
        yield "saisie : un brief à plus de 24 h et le reste du brief (annexe) n'y sont pas", "Loin" not in s and "secret" not in s
        yield "saisie : le que-faire contient la section", "## À saisir aujourd'hui" in pq.que_faire(dt.date(2026, 11, 23), "plan", [], [], None, saisie=s)
        v = pq.joueurs_en_vente("| 🟧 | Transferts | vente : Anselmo Albano (PF, 27 ans, note 48), prix attendu 6 000 |")
        yield "vente : le nom du joueur en vente est lu au plan", v == ["Anselmo Albano"]
        yield "vente : une fiche qui fait jouer un joueur en vente est signalée", \
            pq.fiches_avec_vendus(t, ["briefs/2026-11-23-tactique-wrzos.md"], v) == [("briefs/2026-11-23-tactique-wrzos.md", "Albano")]
        yield "vente : une fiche sans le joueur (ou à 0 minute) n'est pas signalée", \
            pq.fiches_avec_vendus(t, ["briefs/2026-11-23-tactique-wrzos.md"], ["Pierre Durand"]) == []
    yield "vente : la consigne de l'agent tactique interdit de faire jouer le joueur en vente", \
        "Anselmo Albano" in pq.consigne_agent(entree(), JOUR, ["Anselmo Albano"]) and "Ne fais jouer" not in pq.consigne_agent(entree(), JOUR)


def cas_plafonds_separes():
    """23/11 : trois fiches tactiques ne bloquent plus l'agent académie (tactique hors du plafond de 3 agents d'analyse)."""
    import etat_jour as ej
    cfg = {"agents_plafond": 3, "agents_hors_plafond": ["analyste", "police", "tactique"],
           "agents": [{"type": "match", "prochain": "fiche", "agent": "tactique", "sortie": "briefs/{jour}-t-{cle}.md"},
                      {"type": "academie", "prochain": "rapport", "agent": "academie", "sortie": "briefs/{jour}-academie.md"}]}
    etats = [{"type": "match", "prochain": "fiche", "action": True, "cle": f"m{i}", "id": f"m{i}", "evenement": f"match {i}"} for i in range(4)]
    etats.append({"type": "academie", "prochain": "rapport", "action": True, "cle": "a", "id": "a", "evenement": "académie"})
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "t").mkdir()
        for a in ("tactique", "academie"):
            (Path(t) / "t" / f"{a}.md").write_text("x", encoding="utf-8")
        res = ej.agents_a_lancer(etats, cfg, base=Path(t) / "b", jour=JOUR, dossier_agents=Path(t) / "t")
    yield "plafonds : 4 fiches tactiques puis l'académie → les 5 sont à lancer", [e["statut"] for e in res] == ["a_lancer"] * 5
    cfg2 = dict(cfg, agents_hors_plafond=["analyste", "police"])
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "t").mkdir()
        for a in ("tactique", "academie"):
            (Path(t) / "t" / f"{a}.md").write_text("x", encoding="utf-8")
        res2 = ej.agents_a_lancer(etats, cfg2, base=Path(t) / "b", jour=JOUR, dossier_agents=Path(t) / "t")
    yield "plafonds : contre-épreuve, tactique dans le plafond → l'académie est refusée", res2[-1]["statut"] == "refus"
    yield "plafonds : le yaml du jeu met tactique hors plafond", "tactique" in ej.charger_config()["agents_hors_plafond"]


def cas_base_indisponible():
    """24/11 : base saturée (66 requêtes sur 66 en échec) → rien n'est écrasé, ligne 🟥 dans un fichier à part, sortie."""
    def panne(sql):
        raise SystemExit("erreur SQL (https 503) : base simulée en échec")
    appels = []

    def une_sur_trois(sql):
        appels.append(sql)
        if len(appels) == 1:
            raise TimeoutError("lecture expirée")
        return [{"ok": 1}]
    yield "base : 3 sondes sur 3 en échec → panne", (pq.sonde_base(panne) or "").startswith("3 sondes sur 3 en échec")
    yield "base : 1 sonde sur 3 en échec → pas de panne", pq.sonde_base(une_sur_trois) is None

    import aujourdhui as auj
    with tempfile.TemporaryDirectory() as t:
        base = Path(t)
        qf = base / f"que-faire-{JOUR.isoformat()}.md"
        qf.write_text("plan du matin\n", encoding="utf-8")
        brief = base / "briefs" / "2026-11-17-tactique-adv-a-18-11.md"
        brief.parent.mkdir()
        brief.write_text("brief du matin\n", encoding="utf-8")
        avant = {p: p.read_text(encoding="utf-8") for p in (qf, brief)}
        engages = []
        anciens = (pq.BASE, auj.charger_sql, auj.heure_paris_naive, sys.argv, pq.etiqueter_experiences, pq.rejouer)
        pq.BASE = base
        auj.charger_sql = lambda: types.SimpleNamespace(executer=panne)
        auj.heure_paris_naive = lambda: dt.datetime(2026, 11, 17, 18, 30)
        sys.argv = ["passage_quotidien.py", "--relance", "--sans-git"]
        pq.etiqueter_experiences = lambda *a, **k: engages.append("etiquettes") or ""
        pq.rejouer = lambda: engages.append("rejouer")
        try:
            code = pq.main()
        finally:
            pq.BASE, auj.charger_sql, auj.heure_paris_naive, sys.argv, pq.etiqueter_experiences, pq.rejouer = anciens
        f = pq.fichier_indisponible(base, JOUR)
        lignes = f.read_text(encoding="utf-8").splitlines() if f.is_file() else [""]
        yield "base : passage en panne → code 2", code == 2
        yield "base : que-faire et brief du matin inchangés", all(p.read_text(encoding="utf-8") == v for p, v in avant.items())
        yield "base : aucun autre fichier écrit", sorted(p.name for p in base.iterdir()) == sorted(["briefs", qf.name, f.name])
        yield "base : ligne 🟥 « base indisponible » en tête du fichier à part", lignes[0].startswith("🟥 base indisponible : 3 sondes")
        yield "base : ni étiquettes, ni plan, ni agents après la sonde en échec", engages == []
        pousses = []
        pq.sortie_base_indisponible(JOUR, dt.datetime(2026, 11, 17, 18, 40), "plan non fiable : 66 requêtes sur 66 en échec",
                                    base=base, commit=lambda fs: pousses.append(fs) or (True, "poussé"))
        lignes = f.read_text(encoding="utf-8").splitlines()
        yield "base : deuxième panne en tête, la première reste dessous", "18:40" in lignes[0] and "18:30" in lignes[1]
        yield "base : seul ce fichier est commité", len(pousses) == 1 and len(pousses[0]) == 1 and pousses[0][0].endswith(f.name)


def cas_alerte_rafraichissement():
    """03/12 : dernière exécution de core.rafraichir_vues > 13 min (10 min jusqu'au 15/12) → 🟨 ; demande non suivie d'une exécution réussie → 🟥 ;
    illisible → rien (jamais de faux chiffre)."""
    def etat(debut, raf, duree, demande, maint="2026-12-03T15:00:00+00:00"):
        def run(sql):
            assert sql == pq.SQL_RAFRAICHI
            return (["debut_a", "rafraichi_a", "duree_ms", "demande_a", "maintenant"], [(debut, raf, duree, demande, maint)])
        return run
    ok = pq.alerte_rafraichissement(etat("2026-12-03T13:44:00+00:00", "2026-12-03T13:51:38+00:00", 457760, "2026-12-03T13:43:17+00:00"))
    yield "rafraîchissement : 7 min 38 s → aucune alerte", ok is None
    ok = pq.alerte_rafraichissement(etat("2026-12-03T13:44:00+00:00", "2026-12-03T13:54:52+00:00", 652000, None))
    yield "rafraîchissement : 10 min 52 s (plus longue réussite du 09-14/12) → aucune alerte (seuil 13 min, 15/12)", ok is None
    a = pq.alerte_rafraichissement(etat("2026-12-03T13:44:00+00:00", "2026-12-03T13:57:31+00:00", 811000, None)) or ""
    yield "rafraîchissement : 13 min 31 s → 🟨 avec la durée et le plafond", a.startswith("🟨") and "13 min 31 s" in a and "15 min" in a
    a = pq.alerte_rafraichissement(etat("2026-12-03T13:44:00+00:00", "2026-12-03T13:51:38+00:00", 457760, "2026-12-03T14:30:00+00:00")) or ""
    yield "rafraîchissement : demandé à 15:30, rien de réussi 30 min après → 🟥 coupé ou bloqué, heures de Paris", \
        a.startswith("🟥") and "15:30" in a and "14:51" in a and "coupé" in a
    a = pq.alerte_rafraichissement(etat("2026-12-03T13:44:00+00:00", "2026-12-03T13:51:38+00:00", 457760, "2026-12-03T14:50:00+00:00"))
    yield "rafraîchissement : demande de 10 min seulement (peut encore tourner) → rien", a is None
    a = pq.alerte_rafraichissement(etat("2026-12-02T20:00:00+00:00", "2026-12-02T20:07:00+00:00", 420000, "2026-12-02T23:01:00+00:00",
                                        maint="2026-12-03T00:45:00+00:00"))
    yield "rafraîchissement : demande de 00:01 (créneau du passage, docs/attentes/passages.yaml, bloquée par construction) → rien", a is None
    a = pq.alerte_rafraichissement(etat("2026-12-03T08:00:00+00:00", "2026-12-03T08:07:00+00:00", 420000, "2026-12-03T09:40:00+00:00",
                                        maint="2026-12-03T11:00:00+00:00"))
    yield "rafraîchissement : demande de 10:40 (plus un créneau depuis le 28/12), rien de réussi depuis → 🟥", (a or "").startswith("🟥")
    yield "rafraîchissement : durée illisible → rien", pq.alerte_rafraichissement(etat(None, None, None, None)) is None

    def casse(sql):
        raise SystemExit("sql_ro indisponible")
    yield "rafraîchissement : lecture impossible → rien", pq.alerte_rafraichissement(casse) is None


def cas_vues_perimees():
    """25/11 : vues_perimees(executer, seuil_h) — depuis le 15/12 utilisée par conseils_basketvibe.py seul (seuil_h=0) ; le passage
    lit vues_en_attente (cas_passage_fiable). Cas génériques avec un seuil de 3 h."""
    def vues(raf, last, maxp, maint="2026-11-17T17:30:00+00:00"):
        def run(sql):
            if sql == pq.SQL_FRAICHEUR:
                return (["rafraichi_a", "last_page_id", "max_page", "maintenant"], [(raf, last, maxp, maint)])
            return (["ok"], [(1,)])
        return run
    m = pq.vues_perimees(vues("2026-11-17T12:30:00+00:00", 100, 105), 3) or ""
    yield "vues : 5 h et des pages arrivées depuis → périmées", m.startswith("vues périmées")
    yield "vues : l'âge de chaque vue (8 vues, 5.0 h)", all(f"{v} 5.0 h" in m for v in pq.VUES_MAT) and len(pq.VUES_MAT) == 8
    yield "vues : heure de Paris du dernier rafraîchissement", "17/11 à 13:30" in m
    yield "vues : 2 h seulement → pas périmées", pq.vues_perimees(vues("2026-11-17T15:30:00+00:00", 100, 105), 3) is None
    yield "vues : 11 h mais aucune page depuis → pas périmées", pq.vues_perimees(vues("2026-11-17T06:30:00+00:00", 105, 105), 3) is None
    yield "vues : 3 h tout juste → pas périmées", pq.vues_perimees(vues("2026-11-17T14:30:00+00:00", 100, 105), 3) is None
    yield "vues : jamais rafraîchies → périmées, âge inconnu", "âge inconnu" in (pq.vues_perimees(vues(None, None, 105), 3) or "")

    def casse(sql):
        raise SystemExit("erreur SQL")
    yield "vues : lecture impossible → pas de blocage ici (la sonde couvre la panne)", pq.vues_perimees(casse, 3) is None


def cas_passage_fiable():
    """15/12 (correctif, points 1, 3, 4) : pour le passage, les vues sont périmées dès qu'une page d'un jeu de core.rafraichir_jeux()
    est en attente (id > last_page_id), quel que soit l'âge du dernier rafraîchissement ; le passage ne rafraîchit pas lui-même.
    (a) après la demande de l'étape 0 (pages de 10:22 servies à 10:50) → plan non refusé ; (d) rafraîchissement demandé à 10:40,
    échoué (pages encore en attente) → base-indisponible « rafraîchissement demandé à 10:40, non terminé » ; (e) aucune page en
    attente → rien, même 20 h après le dernier rafraîchissement."""
    sql = getattr(pq, "SQL_ATTENTE", None)

    def etat(n, raf, dem, debut, ancienne="2026-12-15T09:22:00+00:00", maint="2026-12-15T09:51:00+00:00", appels=None):
        def run(q):
            if appels is not None:
                appels.append(q)
            if q == sql:
                return (["rafraichi_a", "demande_passage_a", "debut_a", "maintenant", "en_attente", "plus_ancienne"],
                        [(raf, dem, debut, maint, n, ancienne if n else None)])
            return (["ok"], [(1,)])
        return run
    f = getattr(pq, "vues_en_attente", None)
    yield "passage : vues_en_attente existe, lit les pages BasketVibe en attente (id > last_page_id, 16/12)", \
        f is not None and sql is not None and "lower(p.game) = 'basketvibe'" in sql and "p.id > coalesce(e.last_page_id, 0)" in sql \
        and "demande_passage_a" in sql
    if f is None or sql is None:
        return
    veille = "2026-12-14T13:40:00+00:00"  # 14:40 Paris la veille : 20 h avant 10:40
    yield "(a) pages de 10:22 servies par le rafraîchissement demandé à 10:40 (fini à 10:50) → plan non refusé", \
        f(etat(0, "2026-12-15T09:50:00+00:00", "2026-12-15T09:40:00+00:00", "2026-12-15T09:41:00+00:00")) is None
    m = f(etat(30, veille, "2026-12-15T09:40:00+00:00", "2026-12-14T13:31:00+00:00")) or ""
    yield f"(d) demandé à 10:40, non terminé → raison exacte ({m[:80]}…)", \
        m.startswith("vues périmées : rafraîchissement demandé à 10:40, non terminé") and "30 page" in m and "10:22" in m \
        and "14/12 à 14:40" in m
    yield "(e) aucune page en attente, dernier rafraîchissement de 20 h → rien (aucun seuil d'âge)", \
        f(etat(0, veille, None, "2026-12-14T13:31:00+00:00")) is None
    m = f(etat(3, "2026-12-15T09:10:00+00:00", None, "2026-12-15T09:01:00+00:00")) or ""
    yield "critère : 3 pages en attente, rafraîchi il y a 41 min, aucune demande → périmées, l'étape 0 est nommée", \
        m.startswith("vues périmées : aucun rafraîchissement demandé par ce passage") and "--passage --attendre" in m
    m = f(etat(2, "2026-12-15T09:50:00+00:00", "2026-12-15T09:40:00+00:00", "2026-12-15T09:41:00+00:00",
               ancienne="2026-12-15T09:49:00+00:00")) or ""
    yield "critère : demande servie (fin 10:50), pages arrivées pendant le rafraîchissement → périmées, la raison le dit", \
        m.startswith("vues périmées : rafraîchissement demandé à 10:40, terminé à 10:50") and "10:49" in m
    appels = []
    f(etat(30, veille, "2026-12-15T09:40:00+00:00", None, appels=appels))
    yield "(d) le passage ne rafraîchit pas lui-même : une seule lecture, aucune demande", \
        appels == [sql] and not any("rafraichir_vues" in q or "rafraichir_pour_passage" in q for q in appels)

    def casse(q):
        raise SystemExit("erreur SQL")
    yield "lecture impossible → pas de blocage ici (la sonde couvre la panne)", f(casse) is None
    yield "PEREMPTION_H retiré (le seuil de 3 h ne sert plus au passage)", not hasattr(pq, "PEREMPTION_H")

    import aujourdhui as auj
    with tempfile.TemporaryDirectory() as t:
        base = Path(t)
        qf = base / f"que-faire-{dt.date(2026, 12, 15).isoformat()}.md"
        qf.write_text("plan de la veille\n", encoding="utf-8")
        engages = []
        anciens = (pq.BASE, auj.charger_sql, auj.heure_paris_naive, sys.argv, pq.etiqueter_experiences, pq.rejouer)
        pq.BASE = base
        auj.charger_sql = lambda: types.SimpleNamespace(
            executer=etat(30, veille, "2026-12-15T09:40:00+00:00", "2026-12-14T13:31:00+00:00"))
        auj.heure_paris_naive = lambda: dt.datetime(2026, 12, 15, 10, 51)
        sys.argv = ["passage_quotidien.py", "--sans-git"]
        pq.etiqueter_experiences = lambda *a, **k: engages.append("etiquettes") or ""
        pq.rejouer = lambda: engages.append("rejouer")
        try:
            code = pq.main()
        finally:
            pq.BASE, auj.charger_sql, auj.heure_paris_naive, sys.argv, pq.etiqueter_experiences, pq.rejouer = anciens
        fi = pq.fichier_indisponible(base, dt.date(2026, 12, 15))
        tete = fi.read_text(encoding="utf-8").splitlines()[0] if fi.is_file() else ""
        yield f"(d) passage → code 2, base-indisponible « rafraîchissement demandé à 10:40, non terminé » ({tete[:70]}…)", \
            code == 2 and tete.startswith("🟥 vues périmées : rafraîchissement demandé à 10:40, non terminé")
        yield "(d) que-faire inchangé, aucun autre fichier, ni étiquettes ni plan", engages == [] \
            and qf.read_text(encoding="utf-8") == "plan de la veille\n" and sorted(p.name for p in base.iterdir()) == sorted([qf.name, fi.name])


def cas_validation_fiche():
    """02/12 (étape 1a) : fiche tactique refusée par le validateur = ligne d'alerte et agent compté non lancé."""
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "briefs").mkdir()
        f = Path(tmp) / "briefs" / "2026-12-02-tactique-x.md"
        f.write_text("J14 : X (02/12)\n", encoding="utf-8")
        e = {"agent": "tactique", "type": "match", "statut": "a_lancer", "lance": True, "sortie": "briefs/2026-12-02-tactique-x.md"}
        refus = lambda p: (1, "FICHE REFUSÉE : x — 1 écart(s)\n- minutes_max — Écran 2 Bonnet Min : trouvé 48, attendu ≤ 36")  # noqa: E731
        res, al = pq.valider_fiches([e], base=tmp, valider=refus)
        yield "validation : fiche refusée → agent non lancé, raison avec l'écart", res[0]["lance"] is False and "minutes_max" in res[0]["raison"]
        yield "validation : fiche refusée → une ligne d'alerte 🟥, « ne pas la saisir »", len(al) == 1 and al[0].startswith("🟥") and "ne pas la saisir" in al[0]
        res, al = pq.valider_fiches([e], base=tmp, valider=lambda p: (0, "FICHE VALIDE : x"))
        yield "validation : fiche valide → inchangée, aucune alerte", res[0]["lance"] is True and al == []
        res, al = pq.valider_fiches([e], base=tmp, valider=lambda p: (2, "FICHE NON VALIDÉE : données du jour illisibles"))
        yield "validation : données illisibles → jamais présentée comme valide", res[0]["lance"] is False and "non validée" in al[0]
        vus = []
        pq.valider_fiches([dict(e, agent="academie"), dict(e, lance=False)], base=tmp, valider=lambda p: vus.append(p) or (0, ""))
        yield "validation : ni autre agent, ni agent non lancé", vus == []
        # 02/12 (étape 1b) : entrée réelle de etat_jour.agents_a_lancer (aucune clé « type » avant ce correctif) : validée quand même
        cfg = {"agents": [{"type": "match", "genre": "ligue", "prochain": "fiche", "agent": "tactique", "sortie": "briefs/{jour}-tactique-{cle}.md"}]}
        etats = [{"type": "match", "genre": "ligue", "prochain": "fiche", "action": True, "cle": "x", "id": "m1", "evenement": "ligue X"}]
        reel = ej.agents_a_lancer(etats, cfg, tmp, dt.date(2026, 12, 2), dossier_agents=RACINE / ".claude" / "agents")[0]
        vus = []
        pq.valider_fiches([dict(reel, lance=True, sortie="briefs/2026-12-02-tactique-x.md")], base=tmp, valider=lambda p: vus.append(p) or (0, ""))
        yield "validation : entrée réelle d'agents_a_lancer (type, genre) → fiche validée", len(vus) == 1 \
            and reel.get("type") == "match" and reel.get("genre") == "ligue"


def cas_amical_par_le_code():
    """02/12 (étape 1b) : l'amical passe par pipelines/fiche_amical_basketvibe.py, jamais par l'agent tactique ; sortie validée."""
    cfg = {"agents_par_le_code": ["tactique"], "agents": [  # 03/12 (1d-ii) : agent tactique archivé, fiches par le code
           {"type": "match", "genre": "amical", "prochain": "fiche", "agent": "tactique", "sortie": "briefs/{jour}-tactique-amical-{cle}.md"},
                      {"type": "match", "genre": "ligue", "prochain": "fiche", "agent": "tactique", "sortie": "briefs/{jour}-tactique-{cle}.md"}]}
    etats = [{"type": "match", "genre": "amical", "prochain": "fiche", "action": True, "cle": "hannover-gamblers-03-12", "id": "a1", "evenement": "amical"},
             {"type": "match", "genre": "ligue", "prochain": "fiche", "action": True, "cle": "povoa-riptide-02-12", "id": "l1", "evenement": "ligue"}]
    with tempfile.TemporaryDirectory() as tmp:
        prevus = ej.agents_a_lancer(etats, cfg, tmp, dt.date(2026, 12, 1), dossier_agents=RACINE / ".claude" / "agents")
        appels, agents = [], []
        gen = lambda e, jour: appels.append((jour.isoformat(), e["cle"])) or (True, None)  # noqa: E731
        orig = pq.lancer_agent
        pq.lancer_agent = lambda e, jour, **kw: agents.append(e["sortie"]) or (True, None)
        try:
            res = pq.lancer_tous(prevus, dt.date(2026, 12, 1), base=tmp, generer=gen)
        finally:
            pq.lancer_agent = orig
        yield "amical et ligue : générateurs appelés avec le jour et la clé, aucun agent tactique (étape 1c)", \
            appels == [("2026-12-01", "hannover-gamblers-03-12"), ("2026-12-01", "povoa-riptide-02-12")] and agents == []
        cmds = []
        fake = lambda cmd, **kw: cmds.append(cmd) or subprocess.CompletedProcess(cmd, 3, "Étape 0 : exporte l'aperçu\n", "")  # noqa: E731
        ok, raison = pq.generer_amical(prevus[1], dt.date(2026, 12, 1), executer=fake, base=tmp)
        yield "ligue : fiche_ligue_basketvibe.py avec --sortie = sortie prévue ; porte → Étape 0", \
            cmds[0][2].endswith("fiche_ligue_basketvibe.py") and cmds[0][-1].endswith(prevus[1]["sortie"]) and not ok \
            and raison.startswith("Étape 0")
        al = pq.alertes_amical(pq.lancer_tous(prevus[1:], dt.date(2026, 12, 1), base=tmp, generer=lambda e, j: (False, "2 emplacement(s)")))
        yield "ligue : échec du générateur → alerte 🟥 Tactique : fiche de ligue", len(al) == 1 and al[0].startswith("🟥 Tactique : fiche de ligue")
        f = Path(tmp) / res[0]["sortie"]
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("Amical contre Hannover Gamblers (03/12)\n", encoding="utf-8")
        vus = []
        pq.valider_fiches(res[:1], base=tmp, valider=lambda p: vus.append(p.name) or (0, ""))
        yield "amical : la fiche générée passe par valider_fiche_basketvibe (comme la ligue)", vus == [f.name]
        _, al = pq.valider_fiches(res[:1], base=tmp, valider=lambda p: (1, "FICHE REFUSÉE : x — 1 écart(s)\n- forme — x : trouvé a, attendu b"))
        yield "amical : fiche générée refusée par le validateur → alerte 🟥", len(al) == 1 and al[0].startswith("🟥 Tactique")
        ferme = pq.lancer_tous(prevus[:1], dt.date(2026, 12, 1), base=tmp,
                               generer=lambda e, j: (False, "Étape 0 : exporte la page de l'amical Cordoba Knicks (01/12)"))
        al = pq.alertes_amical(ferme)
        yield "amical : porte fermée → « Étape 0 : exporte la page de l'amical Cordoba Knicks (01/12) »", \
            al == ["Étape 0 : exporte la page de l'amical Cordoba Knicks (01/12)"]
        qf = pq.que_faire(dt.date(2026, 12, 1), "plan", ferme, al + ["🟥 autre"], None)
        lignes = qf.splitlines()
        yield "amical : l'Étape 0 est en tête du que-faire, avant le statut des agents", \
            lignes.index(al[0]) < next(i for i, l in enumerate(lignes) if l.startswith("Agents :")) and "🟥 autre" in lignes
        echec = pq.alertes_amical(pq.lancer_tous(prevus[:1], dt.date(2026, 12, 1), base=tmp,
                                                 generer=lambda e, j: (False, "fiche d'amical non générée : 2 emplacement(s) sans joueur")))
        yield "amical : génération impossible → alerte 🟥 Tactique", len(echec) == 1 and echec[0].startswith("🟥 Tactique : fiche d'amical")


def cas_rapport_match():
    """03/12 (étape 1d-i) : rapport d'après-match du code pour chaque match de ligue ou de coupe joué et exporté ; l'analyste en part."""
    import datetime as dt
    cols = ["fixture_id", "competition_kind", "day", "opponent", "played", "page_paris"]
    donnees = {"etat_match": (cols, [["a", "ligue", "2026-12-02", "Póvoa Riptide", True, "2026-12-02T21:10"],
                                     ["b", "amical", "2026-12-02", "Benyo Fighters", True, "2026-12-02T23:00"],
                                     ["c", "ligue", "2026-12-04", "Futur", False, None],
                                     ["d", "coupe", "2026-12-01", "Sans page", True, None]])}
    with tempfile.TemporaryDirectory() as d:
        appels = []

        def ex(cmd, **kw):
            appels.append(cmd)
            return types.SimpleNamespace(returncode=1, stdout="RAPPORT DE MATCH NON GÉNÉRÉ : x", stderr="")
        al = pq.rapports_match(donnees, dt.date(2026, 12, 3), executer=ex, base=Path(d))
        yield "rapport : matchs joués et exportés, amical compris", [c[-2:] for c in appels] == [["2026-12-02", "povoa-riptide-02-12"], ["2026-12-02", "benyo-fighters-02-12"]]
        yield "rapport : échec → alerte 🟥 Analyse", len(al) == 2 and al[0].startswith("🟥 Analyse : rapport du match Póvoa Riptide")
        (Path(d) / "briefs").mkdir()
        (Path(d) / "briefs" / "2026-12-02-match-povoa-riptide-02-12.md").write_text("x", encoding="utf-8")
        (Path(d) / "briefs" / "2026-12-02-match-benyo-fighters-02-12.md").write_text("x", encoding="utf-8")
        appels.clear()
        pq.rapports_match(donnees, dt.date(2026, 12, 3), executer=ex, base=Path(d))
        yield "rapport déjà présent : pas de relance", appels == []
        yield "analyste : rapport trouvé par sa clé", pq.rapport_de("povoa-riptide-02-12", Path(d)).name == "2026-12-02-match-povoa-riptide-02-12.md"
    c = pq.consigne_agent({"agent": "analyste", "cle": "cle-inexistante-01-01", "evenement": "défaite", "consigne": "analyse",
                           "sortie": "briefs/x.md"}, dt.date(2026, 12, 3))
    yield "analyste sans rapport : aucun chiffre de match", "rapport de match absent" in c


def cas_plan_court_09_12():
    """09/12 (utilisateur) : le que-faire de la routine portait le plan long (08/12 : 6 exports en rouge, aucune décision) ;
    il porte désormais le plan court de plan_court.construire, le détail restant l'instantané aujourdhui-<jour>.md."""
    jour, maintenant = dt.date(2026, 12, 9), dt.datetime(2026, 12, 9, 10, 41)
    res = {"actions": [(None, 2, "Vendre Baron : mise en vente à 400 000", "", "s"), (None, 3, "Exporter la page Finances", "", "s")]}
    court = pq.plan_court_du_passage(({}, {}, 0, {}), jour, maintenant, {}, plan=lambda *a: res)
    L = court.splitlines()
    yield "plan court : titre, exports, décisions", L[0] == "# BasketVibe — 09/12 10:41" and any(l.startswith("Exports à faire") for l in L) \
        and "Décisions :" in L and "- Vendre Baron : mise en vente à 400 000" in L
    yield "plan court : 40 lignes au plus, pas le plan long", len(L) <= 40 and "état par événement" not in court
    yield "plan court : détail = instantané du jour", any("aujourdhui-2026-12-09.md" in l for l in L if l.startswith("Détail"))
    qf = pq.que_faire(jour, court, [], [], None)
    yield "que-faire : porte le plan court", "Décisions :" in qf and qf.startswith("# Que faire — BasketVibe — 09/12/2026")
    src = Path(pq.__file__).read_text(encoding="utf-8")
    yield "main : que_faire reçoit le plan court, pas le rendu long", "que_faire(jour, court, res" in src and "que_faire(jour, rendu, res" not in src


def cas_ligne_en_double_13_12():
    """15/12 (point 3) : le que-faire du 13/12 écrivait deux fois « Étape 0 : exporte la page de l'amical MairenaBasket (13/12) »
    et deux fois « tactique non lancé » : deux amicaux à venir (deux entrées tactique de etat_jour.agents_a_lancer) fermés par la
    même porte (dernier amical joué sans page), une ligne par entrée. Règle N51 : chaque bloc qui rend cette décision dédoublonne."""
    import datetime as dt
    jour = dt.date(2026, 12, 13)
    raison = "Étape 0 : exporte la page de l'amical MairenaBasket (13/12)"
    prevus = [{"agent": "tactique", "id": f"m{i}", "type": "match", "genre": "amical", "cle": c, "evenement": ev,
               "sortie": f"briefs/2026-12-13-tactique-amical-{c}.md", "statut": "a_lancer", "raison": None}
              for i, (c, ev) in enumerate([("a-14-12", "amical contre A, 14/12"), ("b-15-12", "amical contre B, 15/12")])]
    prevus.append({"agent": "academie", "id": "ac", "type": "academie", "sortie": "briefs/2026-12-11-academie-academie-10-12.md",
                   "statut": "deja_fait", "raison": "x"})
    res = pq.lancer_tous(prevus, jour, generer=lambda e, j: (False, raison))
    al = pq.alertes_amical(res)
    yield "13/12 : deux amicaux fermés par la même porte → une seule alerte Étape 0", al == [raison]
    qf = pq.que_faire(jour, "plan", res, al + al, None)  # même doublon venu d'un autre bloc : rendu une fois
    L = qf.splitlines()
    yield "13/12 : la ligne Étape 0 est écrite une fois en tête", L.count(raison) == 1
    statut = next(l for l in L if l.startswith("Agents :"))
    yield "13/12 : le statut des agents cite « tactique non lancé » une fois, avec les 2 entrées comptées", \
        statut.count("tactique non lancé") == 1 and "0 lancé sur 3 prévus" in statut
    nl = [l for l in L if l.startswith("- agent tactique non lancé")]
    yield "13/12 : une seule ligne « agent tactique non lancé », qui nomme les deux amicaux", \
        len(nl) == 1 and "14/12" in nl[0] and "15/12" in nl[0] and raison in nl[0]
    yield "13/12 : un agent non lancé seul garde la forme « agent X non lancé : raison »", \
        pq.non_lances(res[:1]) == [f"agent tactique non lancé : {raison}"]


def cas_exports_dabord():
    """22/12 (règle de l'utilisateur du 21/12) : exports d'abord ; le plan seulement après « fait », ou tout de suite si rien ne manque."""
    import plan_court
    midi = dt.datetime(2026, 12, 22, 10, 40)
    ctx = ({}, {}, 1, "")
    garde = plan_court.liste_exports
    plan_court.liste_exports = lambda *a, **k: (["le Marché : export de 50 h"], ["la page Académie : rapport du jeudi", "le Classement"])
    try:
        avant, fac = pq.exports_a_faire(ctx, midi.date(), midi, {}, plan=lambda *a: {})
    finally:
        plan_court.liste_exports = garde
    yield "exports d'abord : portes du plan et rapport d'académie avant, le reste facultatif", \
        avant == ["le Marché : export de 50 h", "la page Académie : rapport du jeudi"] and fac == ["le Classement"]

    def passer(manque, *options):
        """(code, fichiers écrits, étapes atteintes après la porte, sortie) de main() sans base."""
        import contextlib
        import io
        import fraicheur
        import aujourdhui as auj
        atteint = []

        def stop(*a, **k):
            atteint.append("plan")
            raise RuntimeError("arrêt du test")
        noms = ("etiqueter_experiences", "rejouer", "sonde_base", "vues_en_attente", "exports_a_faire", "BASE")
        sauve, argv, ver, sql = {n: getattr(pq, n) for n in noms}, sys.argv, fraicheur.verifier, auj.charger_sql
        pq.etiqueter_experiences = lambda: "ok"
        pq.sonde_base = pq.vues_en_attente = lambda *a, **k: None
        pq.rejouer = lambda: (midi.date(), midi, "", [], {}, None, {}, ctx)
        pq.exports_a_faire = lambda *a, **k: (manque, ["le Classement"])
        auj.charger_sql = lambda: types.SimpleNamespace(executer=None)
        fraicheur.verifier, sys.argv = stop, ["passage_quotidien.py", "--sans-git", *options]
        code, s = None, io.StringIO()
        s.reconfigure = lambda **k: None
        with tempfile.TemporaryDirectory() as t:
            pq.BASE = Path(t)
            try:
                with contextlib.redirect_stdout(s):
                    code = pq.main()
            except RuntimeError:
                pass
            finally:
                for n, v in sauve.items():
                    setattr(pq, n, v)
                sys.argv, fraicheur.verifier, auj.charger_sql = argv, ver, sql
            return code, sorted(p.name for p in Path(t).iterdir()), atteint, s.getvalue()
    code, fichiers, atteint, sortie = passer(["le Marché : export de 50 h"])
    yield "exports d'abord : un export manque → la liste seule, code 0, ni plan ni agent ni que-faire", \
        code == 0 and fichiers == ["exports-2026-12-22.md"] and atteint == []
    yield "exports d'abord : la page porte la marque lue par la routine, 🟥 avant 🟩", \
        pq.MARQUE_EXPORTS in sortie and "| **Marché**" in sortie and "| **Classement" in sortie and "Quand tu as le temps" not in sortie
    # 28/12 (utilisateur) : le passage de 00:01 ne donne QUE la liste des exports, le Marché y est toujours ; le plan sort à « fait »
    yield "00:01 : passage en liste seule (passages.yaml, liste_seule)", pq.liste_seule() is True
    code, fichiers, atteint, sortie = passer([])
    yield "00:01 : rien ne manque → la liste seule quand même (le Marché y est toujours), ni plan ni agent ni que-faire", \
        code == 0 and fichiers == ["exports-2026-12-22.md"] and atteint == [] and "| **Marché**, toutes les pages | juste avant ton « fait »" in sortie
    yield "00:01 : la réponse finale suit la marque : le titre, le nombre de pages, le tableau, « fait »", \
        sortie.split(pq.MARQUE_EXPORTS)[1].index("## 🏀 BasketVibe · mardi 22 décembre") < sortie.split(pq.MARQUE_EXPORTS)[1].index(" à exporter**") \
        and sortie.rstrip().endswith(__import__("forme_commune").FIN_EXPORTS)
    code, fichiers, atteint, sortie = passer(["le Marché (toutes les pages) : export de 23 h (capture du 27/12 11:28), seuil 6 h"])
    yield "00:01 : le Marché déjà listé par la porte n'est pas répété", sortie.count("**Marché**") == 1
    yield "« fait » : le seuil du Marché reste 6 h et se vérifie à ce moment (5,9 h passe, 6,1 h refuse)", (lambda f: (
        f.porte("basketvibe", "transferts")["marche"]["max_h"] == 6 and not f.depasse(5.9, f.porte("basketvibe", "transferts")["marche"])
        and f.depasse(6.1, f.porte("basketvibe", "transferts")["marche"])))(__import__("fraicheur"))
    garde_ls = pq.liste_seule
    pq.liste_seule = lambda *a, **k: False
    try:
        yield "passage sans liste_seule (ancien comportement) : rien ne manque → le plan sort tout de suite", passer([])[1:3] == ([], ["plan"])
    finally:
        pq.liste_seule = garde_ls
    yield "exports d'abord : --apres-exports → le plan sort même s'il en manque", passer(["le Marché"], "--apres-exports")[1:3] == ([], ["plan"])
    routine = (pq.RACINE / "docs/routine-quotidienne.md").read_text(encoding="utf-8")
    yield "exports d'abord : le prompt de la routine lit la marque et lance la seconde étape", \
        pq.MARQUE_EXPORTS in routine and "passage_quotidien.py --apres-exports" in routine and "--passage --repli --attendre" in routine


def cas_attente_apres_exports():
    """23/12 (lot 5) : le 23/12, plan lancé 11 min trop tôt → code 2. Après les exports, le passage attend les vues lui-même."""
    f = getattr(pq, "attendre_rafraichissement", None)
    yield "attente : attendre_rafraichissement existe", f is not None
    if f is None:
        return

    def attendre(etats, appel=None, max_s=180):
        """(message restant, nombre de demandes) avec des états successifs de vues_en_attente, sans base ni pause."""
        import contextlib
        import io
        appels, garde, t = [], pq.vues_en_attente, [0]
        pq.vues_en_attente = lambda _: etats.pop(0) if len(etats) > 1 else etats[0]

        def demander():
            appels.append(1)
            return (appel or (lambda: "demandé"))()
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                reste = f(None, max_s=max_s, appel=demander, pause=lambda s: t.__setitem__(0, t[0] + s), horloge=lambda: t[0])
        finally:
            pq.vues_en_attente = garde
        return reste, len(appels)
    yield "attente : rien en attente → aucune demande", attendre([None]) == (None, 0)
    yield "attente : demande puis attend que plus aucune page ne reste", attendre(["vues périmées : x", "vues périmées : x", None]) == (None, 2)
    yield "attente : bornée ; le message « vues périmées » reste", attendre(["vues périmées : x"], max_s=20) == ("vues périmées : x", 4)

    def echec():
        raise SystemExit("SUPABASE_URL absent")
    yield "attente : demande impossible → pas de plantage, le message reste", attendre(["vues périmées : x"], appel=echec) == ("vues périmées : x", 1)

    def passer(*options):
        """(code de main(), attentes lancées, plan atteint) quand des pages sont en attente à l'arrivée."""
        import contextlib
        import io
        import aujourdhui as auj
        attentes, atteint = [], []

        def rejouer():
            atteint.append("plan")
            raise RuntimeError("arrêt du test")
        noms = ("etiqueter_experiences", "rejouer", "sonde_base", "vues_en_attente", "attendre_rafraichissement", "BASE")
        sauve, argv, sql = {n: getattr(pq, n) for n in noms}, sys.argv, auj.charger_sql
        pq.etiqueter_experiences, pq.rejouer, pq.sonde_base = (lambda: "ok"), rejouer, (lambda *a, **k: None)
        pq.vues_en_attente = lambda *a, **k: None if attentes else "vues périmées : x"  # l'attente vide la file
        pq.attendre_rafraichissement = lambda *a, **k: attentes.append(1)
        auj.charger_sql = lambda: types.SimpleNamespace(executer=None)
        sys.argv = ["passage_quotidien.py", "--sans-git", *options]
        code, s = None, io.StringIO()
        s.reconfigure = lambda **k: None
        with tempfile.TemporaryDirectory() as t:
            pq.BASE = Path(t)
            try:
                with contextlib.redirect_stdout(s):
                    code = pq.main()
            except RuntimeError:
                pass
            finally:
                for n, v in sauve.items():
                    setattr(pq, n, v)
                sys.argv, auj.charger_sql = argv, sql
        return code, len(attentes), atteint
    yield "attente : --apres-exports, vues périmées → attend puis le plan sort (plus de code 2)", passer("--apres-exports") == (None, 1, ["plan"])
    yield "attente : sans --apres-exports, comportement inchangé (code 2, aucune attente)", passer() == (2, 0, [])


CAS = [cas_attente_apres_exports, cas_exports_dabord,cas_passage_fiable, cas_ligne_rouge_15_12, cas_ligne_en_double_13_12, cas_plan_court_09_12, cas_rapport_match, cas_alerte_rafraichissement, cas_vues_perimees, cas_base_indisponible, cas_plafonds_separes, cas_fiches_23_11,cas_plan_22, cas_calendrier, cas_garde_fous, cas_lancement, cas_rendu, cas_git, cas_push_main, cas_etiquettes, cas_police, cas_police_plan, cas_police_suivant, cas_relance, cas_validation_fiche, cas_amical_par_le_code]

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    echecs = 0
    jeux = [r for c in CAS for r in c()]
    for nom, ok in jeux:
        echecs += not ok
        print(("OK " if ok else "ECHEC "), nom)
    print(f"{len(jeux) - echecs}/{len(jeux)}")
    sys.exit(1 if echecs else 0)
