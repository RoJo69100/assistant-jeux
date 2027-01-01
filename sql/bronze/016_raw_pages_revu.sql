-- 01/01/2027 : un export au contenu identique à un ancien était jeté (on conflict do nothing) : sa date n'avançait pas
-- et le même export était redemandé (Six Zero League, Équipe → Training). La clé d'unicité reçoit la tranche de 12 h
-- de captured_at (le plus court seuil de fraîcheur) : un renvoi de la même capture reste ignoré, un nouvel export
-- d'un contenu inchangé ajoute une ligne datée. Bronze reste immuable, aucune vue à modifier.
-- Test : 016_test_raw_pages_revu.sql.
begin;
set local lock_timeout = '10s';
create unique index raw_pages_dedup_12h on bronze.raw_pages
  (game, page_type, source, md5(coalesce(source_url, '')), payload_sha256,
   date_bin('12 hours', captured_at, timestamptz '2000-01-01 00:00+00'));
drop index bronze.raw_pages_dedup;
alter index bronze.raw_pages_dedup_12h rename to raw_pages_dedup;
commit;
