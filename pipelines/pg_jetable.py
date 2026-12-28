"""PostgreSQL jetable pour les tests « vrai SQL » (aucune base du projet n'est touchée).

Le paquet `pgserver` s'il est installé, sinon les binaires du système (présents sur la machine de GitHub Actions).
Sans serveur utilisable : jouer() dit « NON JOUÉ » et la raison, code 0 — une machine sans PostgreSQL ne bloque pas la porte.
"""
import contextlib
import glob
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
AMORCE = """
create schema if not exists bronze; create schema if not exists silver; create schema if not exists gold;
create table bronze.raw_pages (id bigint generated always as identity primary key, game text not null, page_type text not null,
  page_url text not null, source text not null, source_url text, captured_at timestamptz not null, payload jsonb not null,
  payload_sha256 text not null default '', client text, inserted_at timestamptz not null default now());
do $$ declare r text; begin foreach r in array array['anon','authenticated','service_role','assistant_ro'] loop
  if not exists (select 1 from pg_roles where rolname = r) then execute format('create role %I', r); end if; end loop; end $$;
"""


def demarrer(dossier):
    """(uri, arrêt) d'un serveur jetable. Lève une erreur quand la machine n'en permet pas."""
    try:
        import pgserver
    except ImportError:
        pgserver = None
    if pgserver:
        serveur = pgserver.get_server(dossier / "data", cleanup_mode="stop")
        return serveur.get_uri(), serveur.cleanup
    initdb = shutil.which("initdb") or next(iter(sorted(glob.glob("/usr/lib/postgresql/*/bin/initdb"), reverse=True)), None)
    if not initdb or os.name == "nt":
        raise RuntimeError("ni le paquet pgserver ni initdb (pip install pgserver)")
    bin_, data = Path(initdb).parent, dossier / "data"

    def lance(programme, *arguments):
        r = subprocess.run([str(bin_ / programme), *arguments], capture_output=True, text=True, timeout=120)
        if r.returncode:
            raise RuntimeError(f"{programme} a échoué ({r.returncode}) : {r.stderr.strip()[-300:]}")

    lance("initdb", "-D", str(data), "-U", "test", "-A", "trust", "-E", "UTF8")
    lance("pg_ctl", "-D", str(data), "-w", "-l", str(dossier / "log"), "-o", f"-k {dossier} -c listen_addresses=''", "start")
    return (f"postgresql://test@/postgres?host={dossier}",
            lambda: subprocess.run([str(bin_ / "pg_ctl"), "-D", str(data), "-w", "-m", "immediate", "stop"], capture_output=True))


@contextlib.contextmanager
def postgres():
    """(uri, None), ou (None, raison) : une machine sans PostgreSQL ne doit pas bloquer la porte des tests."""
    dossier = Path(tempfile.mkdtemp(prefix="ts_pg_"))
    arret = None
    try:
        try:
            import psycopg  # noqa: F401
            uri, arret = demarrer(dossier)
            raison = None
        except Exception as x:  # noqa: BLE001  (environnement, pas le code testé : root, binaires absents…)
            uri, raison = None, " ".join(f"{type(x).__name__} : {x}".split())[:200]
        yield uri, raison
    finally:
        if arret:
            arret()
        shutil.rmtree(dossier, ignore_errors=True)


# La base portable de pgserver n'a pas les fichiers de fuseaux : même règle d'heure d'été, écrite en toutes lettres.
FUSEAUX_EN_TOUTES_LETTRES = {"'Europe/Paris'": "'CET-1CEST,M3.5.0,M10.5.0/3'", "'Atlantic/Canary'": "'WET0WEST,M3.5.0/1,M10.5.0'"}


def adapter_a(connexion):
    """Fonction qui laisse le SQL tel quel, sauf si le serveur ignore les noms de fuseaux."""

    def traduire(sql):
        for nom, regle in FUSEAUX_EN_TOUTES_LETTRES.items():
            sql = sql.replace(nom, regle)
        return sql

    try:
        connexion.execute("select now() at time zone 'Europe/Paris'")
        return lambda sql: sql
    except Exception:
        return traduire


def executeur(connexion, adapter):
    def executer(sql):
        with connexion.cursor() as cur:
            cur.execute(adapter(sql))
            return [c.name for c in cur.description], cur.fetchall()
    return executer


def jouer(fichiers_sql, cas) -> int:
    """Charge les fichiers SQL du dépôt (ou des instructions écrites telles quelles), puis joue
    cas(connexion, executer) -> (nom, réussi, détail). Code 1 si un cas se trompe."""
    with postgres() as (uri, raison):
        if uri is None:
            print(f"NON JOUÉ (aucune vérification du SQL ici) : {raison}")
            return 0
        import psycopg
        ko = total = 0
        with psycopg.connect(uri, autocommit=True) as connexion:
            connexion.execute(AMORCE)
            adapter = adapter_a(connexion)
            for f in fichiers_sql:
                connexion.execute(adapter((RACINE / f).read_text(encoding="utf-8") if f.endswith(".sql") else f))
            for nom, ok, detail in cas(connexion, executeur(connexion, adapter)):
                total += 1
                ko += not ok
                print("OK   " if ok else "ECHEC", nom, "" if ok else f": {str(detail)[:900]}")
        print(f"{total - ko}/{total}")
        return 1 if ko else 0


def inserer(connexion, jeu: str, source: str, lignes):
    """Remplace bronze.raw_pages par les lignes (page_type, page_url, source_url, payload dict, capturé le)."""
    import json
    connexion.execute("truncate bronze.raw_pages restart identity")
    for page, url, source_url, payload, quand in lignes:
        connexion.execute("insert into bronze.raw_pages (game, page_type, page_url, source, source_url, captured_at, payload) "
                          "values (%s, %s, %s, %s, %s, %s, %s)", (jeu, page, url, source, source_url, quand, json.dumps(payload)))
