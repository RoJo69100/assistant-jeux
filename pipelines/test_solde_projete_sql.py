"""29/12 (utilisateur : « corrige-moi cette très vilaine erreur de BasketVibe ») : le solde projeté ne compte plus 0 de billetterie
quand le premier match à domicile est joué après le dernier export Finances. Vrai SQL (vue 067, vue 102, requête du plan) dans un
PostgreSQL jetable ; tables d'essai avec les montants du plan du 28/12.

  python -I pipelines/test_solde_projete_sql.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aujourdhui as auj  # noqa: E402
import pg_jetable  # noqa: E402

MOI = "5e6a3e53-8267-42eb-9f5b-255fd9ab6734"
AMORCE = f"""
alter table bronze.raw_pages add column path text;
create table silver.bv_my_team (team_id uuid, manager text); insert into silver.bv_my_team values ('{MOI}', 'x');
create table silver.bv_fixtures (fixture_id int, season_id int, match_day date, status text, home_team_id uuid, away_team_id uuid, is_mine boolean);
create table silver.bv_finance_weekly (team_id text, day date, balance numeric, weekly_salaries numeric, weekly_personnel numeric, weekly_academy numeric);
create table silver.bv_finance_seasons (team_id text, is_current boolean, league_tickets numeric, season_balance numeric);
create table silver.bv_sponsor_weekly (team_id text, week date, weekly_base numeric, remaining_guaranteed numeric);
create table silver.bv_finance_transactions (kind text, game_day date);
create table silver.bv_matches (competition text, my_side text, ticket_revenue numeric);
create table gold.bv_finance_health (ticket_home numeric);
insert into silver.bv_fixtures select 100 + i, 2, date '2026-11-02' + i, 'finished', '{MOI}', null, true from generate_series(1, 11) i;
insert into silver.bv_fixtures select i, 3, current_date - 1 + i * 5, 'scheduled', '{MOI}', null, true from generate_series(0, 10) i;
insert into silver.bv_matches select 'league', 'home', 256364 from generate_series(1, 3);
insert into silver.bv_matches values ('friendly', 'home', 1000), ('league', 'away', null);
insert into gold.bv_finance_health values (256364);
insert into silver.bv_finance_weekly values ('{MOI}', current_date - 2, 2096731, 255482, 110000, 50000);
insert into silver.bv_finance_seasons values ('{MOI}', false, 9999999, 0), ('{MOI}', true, 0, 0);
insert into silver.bv_sponsor_weekly values ('{MOI}', current_date - 2, 85000, 595000);
insert into silver.bv_finance_transactions values ('salary_weekly', current_date - 2);
insert into bronze.raw_pages (game, page_type, page_url, source, path, captured_at, payload)
  values ('basketvibe', 'finance', 'u', 'api', '/api/v1/teams/{MOI}/finance', now() - interval '2 days', '{{}}');
"""


def cas(cx, executer):
    vue = lambda c: cx.execute(f"select {c} from gold.bv_finance_projection").fetchone()  # noqa: E731

    def plan():
        cur = cx.execute(auj.SOLDE_PROJETE)
        noms = [x.name for x in cur.description]
        return dict(zip(noms, cur.fetchone()))
    avant = plan()
    yield "aucun match à domicile joué : 11 matchs à la moyenne mesurée", avant["tickets_left"] == 11 * 256364, avant
    yield "même solde que la vue avant le premier match", avant["balance_end_projected"] == vue("balance_end_projected")[0], avant
    cx.execute("update silver.bv_fixtures set status = 'finished' where fixture_id = 0")  # joué hier, après l'export d'avant-hier
    yield "le défaut est bien celui de la vue 067 : billets à 0", vue("tickets_left")[0] == 0, vue("tickets_left")
    apres = plan()
    yield "match joué après l'export Finances : le solde projeté ne bouge pas", apres == avant, (avant, apres)
    yield "le solde reste positif (la vue 067 le met dans le rouge)", apres["balance_end_projected"] > 0 > vue("balance_end_projected")[0], apres
    colonnes = lambda: [c.name for c in cx.execute("select * from gold.bv_finance_projection").description]  # noqa: E731
    c067 = colonnes()
    cx.execute((pg_jetable.RACINE / "sql" / "gold" / "102_bv_billetterie_projection.sql").read_text(encoding="utf-8"))
    yield "102 : mêmes colonnes que 067", colonnes() == c067, colonnes()
    yield "102 : la vue et le plan disent la même chose", vue("tickets_left, balance_end_projected") == (apres["tickets_left"], apres["balance_end_projected"]), apres
    cx.execute("update bronze.raw_pages set captured_at = now() + interval '1 day'")  # nouvel export : le match y est
    cx.execute("update silver.bv_finance_seasons set league_tickets = 300000 where is_current")
    neuf = plan()
    yield "export fait après le match : billet de la saison en cours, 10 matchs restants", neuf["tickets_left"] == 10 * 300000, neuf
    donnees, erreurs = {"gold.bv_finance_projection": None, "etat_match": None}, {"gold.bv_finance_projection": "timeout", "etat_match": "timeout"}

    def panne(sql):
        raise SystemExit("erreur SQL (https 500) : statement timeout")
    auj.relire_echecs(panne, donnees, erreurs, auj.REQUETES)
    yield "solde illisible : le plan n'est plus caché (sans enchère), une autre lecture en échec le cache toujours", \
        list(erreurs) == ["etat_match"] and donnees["gold.bv_finance_projection"] is None, erreurs
    yield "102 après le nouvel export : pareil", vue("tickets_left")[0] == 10 * 300000 and vue("ticket_source")[0] == "saison en cours", vue("ticket_source")


def main():
    return pg_jetable.jouer([AMORCE, "sql/gold/067_bv_finance_projection_saison.sql"], cas)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
