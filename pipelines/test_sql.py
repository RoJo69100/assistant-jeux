"""Test de pipelines/sql.py : refus des écritures et du payload bronze entier (sans connexion à la base).

Lancer : python pipelines/test_sql.py   (code 1 si un cas se trompe)
"""
import importlib.util
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location("sqlmod", Path(__file__).resolve().parent / "sql.py")
sqlmod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sqlmod)
VIA_HTTPS = sqlmod.via_https  # 16/12 : la vraie fonction, avant les remplacements des cas de bascule

CAS = [
    ("select simple", "select 1", True),
    ("with", "with a as (select 1) select * from a", True),
    ("point-virgule final", "select 1;", True),
    ("sha256 bronze", "select id, payload_sha256 from bronze.raw_pages", True),
    ("mot d'écriture dans une chaîne", "select 'update' as x", True),
    ("update", "update gold.x set a = 1", False),
    ("delete", "delete from silver.x", False),
    ("deux instructions", "select 1; select 2", False),
    ("drop caché", "select 1 from t where a in (select 1) and drop", False),
    ("payload bronze", "select payload from bronze.raw_pages", False),
    ("content bronze", "select content from bronze.discord_messages", False),
    ("payload hors bronze", "select payload from silver.bv_x", True),
]

def bascule_https():
    """Postgres répond mais refuse l'authentification : la lecture passe en https ; autre erreur : relancée."""
    class Refus(Exception):
        pass

    vus = []
    sqlmod.via_pg = lambda sql, params: (_ for _ in ()).throw(Refus('FATAL: password authentication failed for user "postgres"'))
    sqlmod.via_https = lambda sql: vus.append(sql) or (["ok"], [(1,)])
    sqlmod.AUTH_REFUSEE.clear()
    r = sqlmod.lire_pg_ou_https("select 1")
    yield "auth refusée : bascule https", r == (["ok"], [(1,)]) and vus == ["select 1"]
    sqlmod.via_pg = lambda sql, params: (_ for _ in ()).throw(Refus("FATAL: (ECIRCUITBREAKER) too many authentication failures"))
    sqlmod.lire_pg_ou_https("select 2")
    yield "coupe-circuit : https aussi, sans réessayer pg", vus == ["select 1", "select 2"]
    sqlmod.AUTH_REFUSEE.clear()
    sqlmod.via_pg = lambda sql, params: (_ for _ in ()).throw(Refus("syntax error"))
    try:
        sqlmod.lire_pg_ou_https("select 1")
        yield "autre erreur : relancée", False
    except Refus:
        yield "autre erreur : relancée", len(vus) == 2


def temoin_partage():
    """Un refus d'authentification pose un témoin ; le processus suivant passe en https sans sonder Postgres."""
    import os
    import tempfile
    sqlmod.MARQUE_PG = Path(tempfile.mkdtemp()) / "claude-sql-pg-refuse"
    os.environ.pop("SQL_TRANSPORT", None)
    os.environ.pop("CLAUDE_CODE_REMOTE", None)
    yield "sans témoin : pas de bascule forcée", not sqlmod.pg_refuse_recemment()

    class Refus(Exception):
        pass

    sqlmod.via_pg = lambda sql, params: (_ for _ in ()).throw(Refus("FATAL: password authentication failed"))
    sqlmod.via_https = lambda sql: (["ok"], [(1,)])
    sqlmod.AUTH_REFUSEE.clear()
    sqlmod.lire_pg_ou_https("select 1")
    yield "refus : témoin posé", sqlmod.MARQUE_PG.exists()
    yield "témoin récent : transport https", sqlmod.transport() == "https"
    vieux = sqlmod.MARQUE_PG.stat().st_mtime - 13 * 3600
    os.utime(sqlmod.MARQUE_PG, (vieux, vieux))
    yield "témoin de plus de 12 h : ignoré", not sqlmod.pg_refuse_recemment()


def reponses_https():
    """Réponse sql_ro encodée deux fois (colonne jsonb) : décodée ; chaîne ordinaire (nom de joueur) : inchangée."""
    import json
    ligne = {"teams": {"away": {"id": "a"}}, "nom": "Jean {Dupont}"}
    double = json.dumps(json.dumps([ligne]))
    yield "jsonb reçu en chaîne : décodé", sqlmod.lignes_de(json.loads(double)) == [ligne]
    ordinaire = sqlmod.lignes_de([{"nom": "[Jean]", "n": 1}])
    yield "chaîne ordinaire inchangée", ordinaire == [{"nom": "[Jean]", "n": 1}] and isinstance(ordinaire[0]["nom"], str)
    for nom, brut, attendu in (("texte", "pas du json", "réponse inattendue de sql_ro : str : pas du json"),
                               ("objet d'erreur", {"message": "boom"}, "réponse inattendue de sql_ro : dict : {'message': 'boom'}")):
        try:
            sqlmod.lignes_de(brut)
            yield f"erreur lisible ({nom})", False
        except SystemExit as e:
            yield f"erreur lisible ({nom})", str(e) == attendu


def relances_https():
    """16/12 (défaut 3) : via_https relance au plus 2 fois par requête (2 s puis 5 s) une erreur transitoire (délai, coupure,
    HTTP 5xx, 429), jamais une erreur SQL (HTTP 400) ; 8 relances par processus, puis l'échec d'avant ; une ligne stderr par relance."""
    import io
    import json as js
    import urllib.error
    import contextlib

    class Rep(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def http(code, msg):
        return urllib.error.HTTPError("u", code, "x", {}, io.BytesIO(js.dumps({"message": msg}).encode()))

    def transport(suite):
        appels = []

        def ouvrir(req, timeout=None):
            appels.append(timeout)
            x = suite.pop(0)
            if isinstance(x, BaseException):
                raise x
            return Rep(js.dumps(x).encode())
        return ouvrir, appels

    sqlmod.lire_env = lambda n: {"SUPABASE_URL": "https://exemple", "SUPABASE_SECRET_KEY": "k"}.get(n)
    attentes = []
    dormir = attentes.append

    def lancer(suite, budget=8):
        sqlmod.RELANCES_RESTANTES[0] = budget
        ouvrir, appels = transport(list(suite))
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            try:
                res = VIA_HTTPS("select 1 as ok", ouvrir=ouvrir, dormir=dormir)
            except SystemExit as e:
                res = ("exit", str(e))
            except Exception as e:  # noqa: BLE001
                res = ("exc", type(e).__name__)
        return res, appels, err.getvalue().strip().splitlines()

    del attentes[:]
    res, appels, log = lancer([TimeoutError("timed out"), http(503, "indisponible"), [{"ok": 1}]])
    yield "deux coupures (délai, 503) puis succès : réponse rendue", res == (["ok"], [(1,)])
    yield "deux coupures : 3 essais, attentes 2 s puis 5 s, 2 lignes stderr", len(appels) == 3 and attentes == [2, 5] and len(log) == 2
    yield "délai par essai : DELAI_ESSAI_S", set(appels) == {sqlmod.DELAI_ESSAI_S}
    del attentes[:]
    res, appels, log = lancer([http(400, "syntax error at or near \"selec\"")])
    yield "erreur SQL (HTTP 400) : aucune relance, message d'avant", len(appels) == 1 and attentes == [] and log == [] \
        and res == ("exit", "erreur SQL (https 400) : syntax error at or near \"selec\"")
    del attentes[:]
    res, appels, log = lancer([http(500, "canceling statement due to statement timeout")] * 3)
    yield "trois 500 : 2 relances puis l'échec d'avant", len(appels) == 3 \
        and res == ("exit", "erreur SQL (https 500) : canceling statement due to statement timeout")
    del attentes[:]
    res, appels, log = lancer([http(429, "trop"), [{"ok": 1}]])
    yield "429 relancé", res == (["ok"], [(1,)]) and len(appels) == 2
    del attentes[:]
    res, appels, log = lancer([ConnectionResetError("reset"), [{"ok": 1}]], budget=0)
    yield "budget épuisé : aucune relance, échec d'avant (exception levée)", res == ("exc", "ConnectionResetError") and len(appels) == 1 and log == []
    del attentes[:]
    res, appels, log = lancer([TimeoutError("t"), TimeoutError("t"), [{"ok": 1}]], budget=1)
    yield "budget de 1 : une seule relance puis échec", res == ("exc", "TimeoutError") and len(appels) == 2 \
        and sqlmod.RELANCES_RESTANTES[0] == 0
    yield "budget par défaut : 8 relances par processus", sqlmod.BUDGET_RELANCES == 8 and sqlmod.ATTENTES_RELANCE == (2, 5)


if __name__ == "__main__":
    echecs = 0
    sqlmod.MARQUE_PG = Path(__import__("tempfile").mkdtemp()) / "claude-sql-pg-refuse"  # jamais le vrai témoin
    extra = list(bascule_https()) + list(temoin_partage()) + list(reponses_https()) + list(relances_https())
    for nom, ok in extra:
        echecs += not ok
        print(("OK " if ok else "ECHEC "), nom)
    total = len(CAS) + len(extra)
    for nom, q, attendu in CAS:
        try:
            sqlmod.verifie(q)
            accepte = True
        except SystemExit:
            accepte = False
        ok = accepte == attendu
        echecs += not ok
        print(("OK " if ok else "ECHEC "), nom)
    print(f"{total - echecs}/{total}")
    sys.exit(1 if echecs else 0)
