-- 02/12 : consigne de l'utilisateur — « l'argent doit servir à acheter des jeunes » : réserve BasketVibe de 2 à 1 semaine de charges.
-- Guide 2026-10-16 §10 : solde à zéro = plus d'enchère tant qu'il n'est pas positif, les salaires tournent quand même ; aucune autre sanction écrite.
-- Flux net (gold.bv_finance_weekly_result, 12 semaines complètes) : pire semaine −81 792, loin sous 1 semaine de charges (408 430 au 01/12).
update core.game_params
   set value = '1'::jsonb,
       source = 'consigne de l''utilisateur du 02/12 (docs/regles-utilisateur.md) ; guide 2026-10-16 §10 ; gold.bv_finance_weekly_result',
       verified_on = '2026-12-02'
 where game = 'basketvibe' and key = 'reserve_periodes';
