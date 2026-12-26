-- Purge du 26/12/2026, accord écrit de l'utilisateur (« Purge, j'accepte ») : captures d'avant le 26/11/2026 16:30 UTC des jeux
-- hors BasketVibe et Hockey Nation (6 083 lignes : teamsoccer 3 205, sixzeroleague 1 486, hardwood 929, derbymanager 463),
-- toutes dans la sauvegarde du 26/12 (run 51975877583, jusqu'à l'id 111853). Déjà appliqué : ne pas rejouer.
-- L'immuabilité est levée pour cette seule transaction ; un compte différent annule tout.
alter table bronze.raw_pages disable trigger raw_pages_immutable;

do $$
declare n bigint;
begin
  delete from bronze.raw_pages
  where game not in ('hockeynation', 'basketvibe') and captured_at < '2026-11-26T16:30:00Z' and id <= 111853;
  get diagnostics n = row_count;
  if n <> 6083 then raise exception 'purge annulée : % lignes au lieu de 6083', n; end if;
end $$;

alter table bronze.raw_pages enable trigger raw_pages_immutable;
