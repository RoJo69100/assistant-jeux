"""30/12 : purge mensuelle des pages de match BasketVibe, après sauvegarde vérifiée (accord « oui prepare et fait »).
Vrai SQL sur une base jetable (sql/bronze/005 et 014), puis l'appel fait par le workflow de sauvegarde."""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pg_jetable  # noqa: E402
import sauvegarde_bronze as sb  # noqa: E402

M = "https://x/api/fixtures/00000000-0000-0000-0000-000000000001/"
AVANT = """
alter table bronze.raw_pages enable row level security;
create or replace function bronze.forbid_change() returns trigger language plpgsql as $$
begin raise exception 'écriture seule'; end $$;
create trigger raw_pages_immutable before update or delete on bronze.raw_pages for each row execute function bronze.forbid_change();
create table bronze.discord_messages (id bigint primary key, payload jsonb);
create table silver.bv_fixture_api_t (capture_id bigint primary key);
"""


def cas(cx, executer):
    vieux, neuf = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=40), dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=5)
    lignes = [("match", "u", M + "period-box", {}, vieux),        # 1 purgée
              ("match", "u", M + "play-by-play?a=1", {}, vieux),  # 2 purgée
              ("match", "u", M + "preview", {}, vieux),           # 3 gardée : lue par le calendrier
              ("match", "u", M + "match-tactics", {}, vieux),     # 4 gardée : lue par les saisies
              ("match", "u", M + "period-box", {}, neuf),         # 5 gardée : moins de 30 jours
              ("match", "u", M + "head-to-head", {}, vieux),      # 6 gardée : absente de la copie
              ("match", "u", M + "period-box", {}, vieux)]        # 7 gardée : pas encore sauvegardée
    pg_jetable.inserer(cx, "basketvibe", "api", lignes)
    cx.execute("insert into silver.bv_fixture_api_t select id from bronze.raw_pages where id <> 6")
    cx.execute("insert into bronze.export_tokens (token_sha256, label) values (encode(sha256('jeton'::bytea), 'hex'), 't')")

    def q(sql):
        return executer(sql)[1][0][0]

    def ids():
        return [l[0] for l in executer("select id from bronze.raw_pages order by id")[1]]

    r = q("select public.purger_pages_match('jeton', 6)")
    yield "à blanc par défaut : compte sans rien supprimer", r["lignes"] == 2 and len(ids()) == 7, (r, ids())
    try:
        q("select public.purger_pages_match('faux', 6, false)")
        yield "mauvais jeton refusé", False, "accepté"
    except Exception as e:  # noqa: BLE001
        yield "mauvais jeton refusé", "jeton invalide" in str(e), e
    r = q("select public.purger_pages_match('jeton', 6, false)")
    yield "seules les pages copiées, anciennes et sauvegardées partent", r["lignes"] == 2 and ids() == [3, 4, 5, 6, 7], (r, ids())
    r = q("select public.purger_pages_match('jeton', 7, false)")
    yield "une seule purge par mois", r["lignes"] == 0 and r["deja_ce_mois"] and len(ids()) == 5, (r, ids())
    r = q("select public.export_bronze('jeton', 'raw_pages', 7, 0)")[0]
    yield "le comptage de la sauvegarde connaît la purge", (r["n"], r["purgees"]) == (5, 2), r
    try:
        cx.execute("delete from bronze.raw_pages where id = 3")
        yield "bronze de nouveau immuable après la purge", False, "suppression acceptée"
    except Exception as e:  # noqa: BLE001
        yield "bronze de nouveau immuable après la purge", "écriture seule" in str(e), e

    # côté Python : ce que le workflow appelle, et la vérification de la semaine suivante
    garde = sb.config_rpc, sb.appel_rpc, sb.PURGES
    sb.config_rpc, sb.PURGES = lambda: ("u", "k", "jeton"), {}
    sb.appel_rpc = lambda cfg, table, apres, limite: [{"n": 5, "purgees": 2}]
    try:
        ok, msg = sb.verifier("raw_pages", "bronze.raw_pages", {"raw_pages": {"count": 7, "last_id": 7}})
        yield "vérification : la purge automatique est retranchée", ok, msg
    finally:
        sb.config_rpc, sb.appel_rpc, sb.PURGES = garde
    flux = (pg_jetable.RACINE / ".github/workflows/sauvegarde.yml").read_text(encoding="utf-8")
    yield "workflow : la purge vient après le push de la sauvegarde", 0 < flux.find("git push") < flux.find("--purger"), "ordre"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(pg_jetable.jouer([AVANT, "sql/bronze/005_export_bronze.sql", "sql/bronze/014_purge_mensuelle.sql"], cas))
