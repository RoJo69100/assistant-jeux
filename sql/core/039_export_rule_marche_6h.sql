-- 01/12 : consigne de l'utilisateur — le Marché BasketVibe est périmé après 6 h (prix des enchères qui se terminent dans la journée).
update core.export_rule set max_age_h = 6
 where game = 'basketvibe' and ecran = 'Marché (enchères)';
