-- Derby Manager, 31/12/2026 (utilisateur : « Queen of the South (547) seulement ») : Marmandes (307) sort du plan, des exports et des
-- contrôles. Toutes les vues dm_* joignent silver.dm_clubs : la liste suffit. Aucune donnée effacée (bronze intact).
-- Retour en arrière : rejouer la définition de silver.dm_clubs de 047. Test : pipelines/test_derbymanager_sql.py.
create or replace view silver.dm_clubs with (security_invoker = true) as
select * from (values
  (547, 'Queen of the South', 'Écosse', 1, 'qos')) v(team_id, club, country, division, code);
