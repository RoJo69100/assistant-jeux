-- Coupure du rafraîchissement portée de 8 à 15 min (03/12/2026, accord écrit de l'utilisateur ; exécuté le même jour).
-- La coupure est le statement_timeout écrit dans la commande des deux jobs pg_cron qui lancent core.rafraichir_vues
-- (« rafraichir-vues » toutes les 10 min, « rafraichir-demande » chaque minute) ; ni la fonction ni public.rafraichir_avant_aujourdhui
-- ne fixent de délai (le rôle postgres du job n'en a pas). Une seule valeur changée, dans les deux commandes : '8min' → '15min'.
-- Constat : 457,8 s le 03/12 (14:44-14:51 Paris), 22 s de marge sous 8 min. Créneaux de 034 inchangés : un lancement de 08:24
-- finit au plus tard à 08:39, avant le passage de 08:40 (18:14 → 18:29, avant 18:30).
select cron.alter_job(jobid, command := replace(command, $$statement_timeout = '8min'$$, $$statement_timeout = '15min'$$))
  from cron.job where jobid in (1, 2) and command like $$set statement_timeout = '8min'; %$$;
-- Relu après : 1 « set statement_timeout = '15min'; select * from core.rafraichir_vues(false) » ;
--              2 « set statement_timeout = '15min'; select core.rafraichir_si_demande() ».
