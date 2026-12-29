"""sql/core/053 (29/12, accord de l'utilisateur : « Préparer l'étape 1 ») : la copie des pages de match BasketVibe est permanente.
Vrai SQL dans un PostgreSQL jetable (pg_jetable ; « NON JOUÉ » sans serveur). Amorce réduite aux objets que lit la fonction."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pg_jetable  # noqa: E402

AMORCE = """
create schema if not exists core;
create table core.rafraichi_etat (id int primary key, debut_a timestamptz, last_page_id bigint);
insert into core.rafraichi_etat values (1, null, null);
create table core.rafraichi_journal (debut_a timestamptz, vue text, ms numeric, declencheur text);
create table core.extraction (nom text primary key, ordre int, motif text, lit_mon_club boolean);
create view silver.bv_fixture_api_src as select id as capture_id, payload as body from bronze.raw_pages;
create table silver.bv_fixture_api_t (capture_id bigint primary key, body jsonb);
"""
RAFRAICHIR = "select * from core.rafraichir_extractions(now(), 'auto')"


def cas(cx, executer):
    def page(n):
        cx.execute("insert into bronze.raw_pages (game, page_type, page_url, source, captured_at, payload) "
                   "values ('basketvibe', 'match', 'u', 'api', now(), jsonb_build_object('n', %s::int))", (n,))

    def copie():
        return [r[0] for r in cx.execute("select (body ->> 'n')::int from silver.bv_fixture_api_t order by 1").fetchall()]

    def refuse(sql):
        try:
            cx.execute(sql)
        except Exception as x:  # noqa: BLE001
            return "permanente" in str(x)
        return False

    page(1)
    page(2)
    cx.execute(RAFRAICHIR)
    yield "les captures sont copiées", copie() == [1, 2], copie()
    cx.execute("delete from bronze.raw_pages where payload ->> 'n' = '1'")
    page(3)
    cx.execute(RAFRAICHIR)
    yield "une capture purgée du bronze reste, la nouvelle arrive", copie() == [1, 2, 3], copie()
    yield "truncate refusé", refuse("truncate silver.bv_fixture_api_t"), copie()
    yield "delete refusé", refuse("delete from silver.bv_fixture_api_t"), copie()
    cx.execute("update silver.bv_fixture_api_t set body = body || '{\"x\": 1}'")
    yield "update sur place permis (changement de format)", copie() == [1, 2, 3], copie()


def main():
    return pg_jetable.jouer([AMORCE, "sql/core/053_matchs_permanents.sql"], cas)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
