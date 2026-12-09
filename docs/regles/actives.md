# Règles actives (≤ 40 lignes) — remplace `regles-apprises.md` (archivé le 2026-11-03)
Format : `Quand <déclencheur> → <action vérifiable>`. Classes : `docs/regles/triage.md`. Retirées, corrigées en code et déjà bloquées par un hook : `docs/regles/archive/actives-2026-11-30.md`.
## Nouvelles (2026-12-09)
N49. Quand une commande peut durer plus de 2 min → `timeout` explicite (≤ 600000) en avant-plan ; jamais de passage en tâche de fond si l'utilisateur l'a interdit.
N50. Quand l'utilisateur exige « une requête à la fois » → lecture en série (`PARALLELE = 1`) ; `aujourdhui.py` n'a pas encore d'option : hook à écrire.
N51. Quand je corrige un moteur de décision (achat, export) → je cherche tous les blocs qui produisent la même décision (plan court ET détail) dans le même tour . Fait le 09/12 : un seul calcul du prix d'achat (etat_jour.decisions_achat) lu par le plan court, la table « Qui acheter », la section « Offres et ventes » du détail, la police du passage quotidien et la ligne 🟥 (test_coherence_achats.py, base réelle sans écart) ; Marché périmé dès 6 h partout ; page d'amical exportée seulement si quelque chose la lit. Reste : la ligne d'état « exporte la page du match amical » du détail (etat_jour, état « joue ») ignore encore lecteurs_page_amical ; la vente « remplaçable » reste proposée quand le Marché a plus de 6 h (règle du 02/12 : aucune ligne de vente) ; la vue gold.bv_market_bargains (bid_ceiling_resale) existe encore en base, plus lue par le code.
## Nouvelles (2026-12-05)
N45. Quand un générateur refuse pour un export « périmé » → je lis la date des DONNÉES (ex. `silver.bv_player_daily` de notre équipe), pas un page_type, avant de demander un export ; écart = bug à corriger, pas un export.
N46. Quand j'explique une cause → requête du même tour qui la prouve, sinon j'écris « cause inconnue ».
N47. Quand je rends le plan du jour → chaque match des 24 h (ligue, coupe, amical) a sa ligne : fiche ou export qui la bloque. Script à corriger (`plan_court.py`).
N48. Quand une fiche sort un écran entier au neutre → je le dis en tête et je propose les règles sourcées du skill tactique ; jamais une fiche de ligue « tout à 3 » sans l'annoncer.
## Nouvelles (2026-12-02)
N42. Quand je fais le bloc 1 Hockey Nation → chaque match joué sans page (toutes les 7 équipes, tournoi et Islande compris) et chaque calendrier de plus de 24 h = une ligne Export. Script à corriger (conception).
N43. Quand je propose un entraînement → comparé au réglage réel (bronze `training-settings`.trainingOn, `coach-pick-order`) lu dans le même tour ; seules les cases qui changent sont proposées.
N44. Quand je donne des actions à saisir → une page publiée ou un tableau, une ligne par joueur, changements en rouge, tout d'un coup ; jamais de liste en ligne. Hook à écrire (`forme.py`).
## Nouvelles (2026-12-01)
N38. Quand le plan (`aujourdhui.py`) annonce une requête en échec ou « plan non fiable » → je n'affiche aucune ligne de décision, seulement l'erreur ; jamais « absent » ou « aucun » tiré d'une requête expirée. RÉCIDIVE de N28/E6 (erreur 16) : monter dans `CLAUDE.md`, hook à écrire.
N39. Quand je cite un plafond de revente → comparables du même âge lus dans le même tour ; la case ≤21 ans mêle 16-17 et 19 ans (L-029), jamais relayée telle quelle. RÉCIDIVE de N29.
N40. Quand deux briefs se contredisent → je tranche par la base (`fait-…`, matchs) et je ne montre que la décision (R-6, R-8).
N41. Quand une enchère ou vente finit dans moins de 2 h → vérifiée au premier passage, capacité restante comprise (A-13), avant le reste du plan.
## Nouvelles (2026-11-30)
N34. Quand un export arrive après un brief ou un plan du jour → je relance l'agent concerné (entraînement, tactique) sans attendre la demande, et je compare `max(captured_at)` au brief (BasketVibe).
N37. Quand un agent n'a pas pu commiter (Bash limité) → la session principale commite ses fichiers avant la réponse.
## 2026-11-17
N25. Quand j'écris « lancé », « fait », « appliqué » dans un plan → l'outil a déjà rendu sa sortie dans le même tour, sinon « à lancer » (tous les jeux ; `etat_jour.py` pour l'état des événements).
N26. Quand une ligne vendre/acheter dépasse 250 000 → `dossier.py` puis `police` avant la réponse, vente comprise. RÉCIDIVE de l'erreur 10 : vérifier que `pipelines/police.py` bloque la vente, sinon `hook à écrire`.
N27. Quand je rends un verdict académie/draft → il cite la règle de l'utilisateur (`docs/attentes/`) ou le skill ; un seuil sans source n'est jamais inventé, j'écris « règle à confirmer » (BasketVibe).
N28. Quand je dis « fait / pas fait », ou cite un âge, un prix, un nom → `select max(captured_at)` par page_type et la valeur lues dans le même tour (BasketVibe). RÉCIDIVE (erreur 16) : `hook à écrire`.
N29. Quand je donne un plafond d'enchère → prix lu le jour même, requête datée citée dans la ligne, sinon « prix à relire ».
N30. Quand je cite un fichier ou dossier à l'utilisateur → je l'ai lu (Read) dans le même tour.
N31. Quand je lance l'agent tactique → brief avec « fatigue estimée > 22 : 0 min » (règle du 25/11) et « 20 lignes avant --- hors tableaux » ; le validateur `pipelines/valider_fiche_basketvibe.py` compte au retour.
N32. Quand je contredis une thèse → je relis qui l'a avancée et je la vérifie par requête ; vraie, je la confirme.
N33. Quand j'explique un transfert → joueur, prix en chiffres, geste à faire dans le jeu, 3 lignes, sans nom de règle.
## 2026-11-16 et avant
N19. Quand une invite d'autorisation revient → je lis la config réelle avant d'en nommer l'origine ; jamais d'élargissement de `.claude/settings.json` par moi.
N21. Quand je commite → message via `git commit -m` simple ou fichier écrit avec Write, jamais heredoc ; je lis la sortie d'un hook refusé avant de relancer. RÉCIDIVE de l'erreur 40 : `hook à écrire` (heredoc dans `git commit`, conception Opus).
N22. Quand je teste un plafond ou une RPC → `count(*)` lu avant ; un chiffre estimé n'est jamais présenté comme chiffre ; un YAML/JSON écrit est parsé avant « fait ».
N24. Quand `fin_etape` imprime un échec → je lis la sortie complète avant de conclure (`fin_etape.py` à corriger, Opus).
N15. Quand une vue gold dit « export à refaire » → `select max(captured_at)` sur `bronze.raw_pages` par page_type dans le même tour ; si l'export existe après le calendrier, aucune demande. RÉCIDIVE de l'erreur 83 : `hook à écrire`.
N17. Quand je cite une série → je la compte par requête.
N13. Quand un hook rejette une réponse → je corrige seulement la ligne ou le tableau fautif.
N4. Quand je rends une saisie de ligue BasketVibe → je demande d'abord l'aperçu du match (jamais déduit des confrontations passées) ; « pas de Preview » vaut pour les amicaux seulement.
N5. Quand je prépare le plan BasketVibe → `gold.bv_exports_state` lu dans le même tour que l'agenda ; chaque « à refaire » devient une ligne Export.
N6. Quand je propose une règle → « BasketVibe seulement » ou « tous les jeux » ; une action d'export = catégorie Export.
N8. Quand je lance un agent avec plafond d'appels → je le rappelle dans la demande ; quand j'écris un fichier → commit avant la réponse (N9, hook Stop).
## K, S, E — gardées en prose
K1. Quand je réponds → français, court ; une règle de jeu non sourcée n'est jamais affirmée : je cite le skill ou la source.
K5. Quand une tâche est commitée, que l'utilisateur change de jeu ou que le contexte atteint ~15 % → je dis `/clear` ou `/compact` en première ligne. RÉCIDIVE : `hook à écrire`.
K6. Quand une donnée est en base → je la lis et je nomme joueur par joueur ; une donnée absente = « il me manque X, fais l'export Y ».
K7. Quand l'utilisateur donne une consigne → je l'applique ; je ne la refuse qu'avec une preuve citée (règle, source, chiffre).
K10. Quand un conseil a échoué deux fois → je le réécris avec un nouveau levier nommé (jusqu'à `learn.lesson`, phase 3).
S3. Défaite de ligue ou de coupe en base → `analyste` dans le même tour (hook à écrire) ; amical BasketVibe perdu = test jugé à son échéance (arbitrage 15).
S4. `police` > 3 min ou 12 appels → brouillon « police partielle » ; pas de 2e passe (`.claude/agents/police.md`, S1 du 2026-11-05 ; aucun hook).
S5. « Mon équipe » pour recrues ou scouts → cible = besoin de MON effectif.
E6. Quand je dis « absent » ou « aucune source » → d'abord une requête sur `bronze.raw_pages` et les sources Discord/chat du jeu. (`controle.py` j, `kb.py` 4.4)
E7. Quand je prépare un plan du jour → calendrier de moins de 12 h et registre `fait-…` lus dans le même tour, sinon première ligne « exporte le calendrier ». (`gold.agenda`, 1.4)
E8. Quand je propose un achat → `capacite_invest` moins les dépenses déjà décidées couvre le prix, sinon la cible est abandonnée. (`gold.buy_targets`, 2.4)
