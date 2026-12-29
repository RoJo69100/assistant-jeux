# Règles actives — remplace `regles-apprises.md` (archivé le 2026-11-03)
Format : `Quand <déclencheur> → <action>. Contrôle : <fichier>`. Une règle N ou K reste ici seulement si un test, une garde ou un hook la vérifie ; les autres : `docs/regles/archive/actives-2026-12-21.md` (texte d'origine des règles gardées compris). Classes : `docs/regles/triage.md`. Anciennes retraites : `docs/regles/archive/actives-2026-11-30.md`.
## N — avec contrôle
N55. Quand je rends le plan après un match → il s'ouvre sur le match du jour, son résultat et les réglages joués contre la fiche. Contrôle : `pipelines/test_matchs_joues.py`.
N52. Quand une page paraît à heure fixe (News, scouting) → demande d'export sur la `parution`, pas sur l'âge. Contrôle : `pipelines/test_aujourdhui_hockeynation.py`.
N53. Quand j'ajoute ou durcis une demande d'export → je vérifie d'abord que le plan lit cette page. Contrôle : `pipelines/test_aujourdhui_hockeynation.py` (Training).
N54. Quand je change un rendu de plan → `test_parite_moteur.py` et `test_moteur_etape2.py` lancés avant le commit. Contrôle : ces deux tests.
N4. Quand je rends une saisie de ligue BasketVibe → je demande d'abord l'aperçu du match (jamais déduit des confrontations passées) ; « pas de Preview » vaut pour les amicaux seulement. Contrôle : `pipelines/test_fraicheur.py` (porte aperçu adversaire de `fraicheur.py`).
N5. Quand je prépare le plan BasketVibe → `gold.bv_exports_state` lu avec l'agenda ; chaque « à refaire » = une ligne Export. Contrôle : `pipelines/test_coherence_exports.py`, `test_plan_court_exports.py`.
N24. Quand `fin_etape` imprime un échec → je lis la sortie complète avant de conclure. Contrôle : `pipelines/test_fin_etape.py` (test rouge = code non nul).
N26. Quand une ligne vendre/acheter dépasse 250 000 → `dossier.py` puis `police` avant la réponse, vente comprise. Contrôle : `pipelines/police.py` H1/H2, `test_police.py` (cas « vente reconnue »).
N42. Quand je fais le bloc 1 Hockey Nation → chaque match joué sans page (7 équipes, tournoi et Islande compris) et chaque calendrier de plus de 24 h = une ligne Export. Contrôle : `pipelines/test_aujourdhui_hockeynation.py`.
N45. Quand un générateur refuse pour un export « périmé » → je lis la date des DONNÉES, pas un page_type, avant de demander un export. Contrôle : `pipelines/test_portes_donnees_reelles.py`.
N47. Quand je rends le plan du jour → chaque match des 24 h (ligue, coupe, amical) a sa ligne : fiche ou export qui la bloque. Contrôle : `pipelines/test_plan_court_exports.py`, `test_horizon_saisie.py`.
N51. Quand je corrige un moteur de décision (achat, export) → je cherche tous les blocs qui produisent la même décision (plan court ET détail) dans le même tour. Contrôle : `pipelines/test_coherence_achats.py`, `test_coherence_exports.py`, `test_coherence_jeunes.py`.
## K, S, E — gardées en prose
E15. Quand l'utilisateur demande le que faire ou dit « fait » → je relance le plan et je rends toutes les catégories et toutes les fiches d'aujourd'hui et de demain, jamais la seule ligne « Exports ». (hook à écrire)
E16. Quand un test, une ligne ou un bloc ne peut pas être produit faute de donnée → le code le dit et demande l'export, jamais de retrait silencieux. Contrôle : `pipelines/test_exports_adversaire.py`, `test_fiche_perimee.py`.
E13. Quand je rends un calendrier → une colonne par famille (matchs, analyse, Marché, académie, entraînement, finances et personnel, veille), chaque export vérifié sur `bronze.raw_pages` le même tour. (hook à écrire)
E14. Quand je dis qu'une règle ne s'applique pas → je cite qui l'a retirée et quand (`docs/regles-utilisateur.md` lu). (hook à écrire)
E9. Quand je crée ou modifie une tâche planifiée → dépôt rattaché vérifié (`sources` d'un passage) avant de la dire faite. (hook à écrire)
E10. Quand je fusionne deux tâches → chaque tableau rendu par l'ancienne figure dans la réponse de la nouvelle. (hook à écrire)
E11. Quand je propose une préparation (fin de saison, draft) → `outputs/<jeu>/` (faits, décisions) lu dans le même tour. (`deja-fait` ; hook à écrire)
K7. Quand l'utilisateur donne une consigne → je l'applique ; je ne la refuse qu'avec une preuve citée (règle, source, chiffre). Contrôle : `pipelines/controle.py` g (« je ne peux pas » sans preuve).
K8. Quand j'attribue un seuil ou une règle à l'utilisateur → sa phrase citée le demande, sinon j'écris « choisi par Claude ». (hook à écrire)
S3. Défaite de ligue ou de coupe en base → `analyste` dans le même tour (hook à écrire) ; amical BasketVibe perdu = test jugé à son échéance (arbitrage 15).
S4. `police` > 3 min ou 12 appels → brouillon « police partielle » ; pas de 2e passe (`.claude/agents/police.md`, S1 du 2026-11-05 ; aucun hook).
S5. « Mon équipe » pour recrues ou scouts → cible = besoin de MON effectif.
E12. Quand l'utilisateur dit qu'il manque quelque chose → requête sur les matchs et les captures du jour avant de répondre. (hook à écrire)
E6. Quand je dis « absent » ou « aucune source » → d'abord une requête sur `bronze.raw_pages` et les sources Discord/chat du jeu. (`controle.py` j, `kb.py` 4.4)
E7. Quand je prépare un plan du jour → calendrier de moins de 12 h et registre `fait-…` lus dans le même tour, sinon première ligne « exporte le calendrier ». (`gold.agenda`, 1.4)
E8. Quand je propose un achat → `capacite_invest` moins les dépenses déjà décidées couvre le prix, sinon la cible est abandonnée. (`gold.buy_targets`, 2.4)
