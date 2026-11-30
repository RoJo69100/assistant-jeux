-- 30/11 : règles d'export BasketVibe alignées sur les captures réelles (audit des 4 derniers jours, bronze.raw_pages).
-- Académie : le jeu ne recharge l'API /teams/<id>/academy qu'au premier affichage ; les visites suivantes n'envoient que la page
-- affichée (source dom, page_type academy). L'export de l'utilisateur du 30/11 19:32 n'était donc pas compté. La page affichée compte.
update core.export_rule set page_dom = 'academy'
 where game = 'basketvibe' and ecran = 'Académie';
-- Mes enchères : consigne de l'utilisateur du 30/11 (« on ne l'exporte pas ») ; la règle ne réclame plus rien.
update core.export_rule set actif = false
 where game = 'basketvibe' and ecran = 'Mes enchères';
