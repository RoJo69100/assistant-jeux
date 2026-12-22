-- 22/12 : ménage approuvé (audit du 21/12, point 9) : vues sans lecteur et index en double.
drop view if exists gold.bv_match_engine_version, gold.calendrier_maitre, gold.dm_marche_cibles, gold.kpi_recidives;
drop index if exists bronze.raw_pages_game_idx1;
